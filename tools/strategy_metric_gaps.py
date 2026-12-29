"""Audit the last published private leaderboard without refreshing it or opening a live DB.

Run from this checkout with the project interpreter, e.g.
python -I -B tools/strategy_metric_gaps.py
Use --folder with a fresh directory name under .agent-native for a second snapshot.
Rows are observations, including repeated strategies, control cases and subperiods.
Absent means unavailable on the board, not necessarily recoverable or applicable.
"""

import argparse
import csv
import gzip
import io
import json
import math
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(PROJECT))

from research.leaderboard import eligible, sort_key
from services.research_archive_files import INDEX_DIR, LOCAL, MAX_FILE, verified_bytes

CORE = ("net", "dd", "trades", "win", "ret", "sharpe", "mc", "pf")
FIELDS = CORE + tuple(
    "wins avg_win avg_loss day_dd profit_dd p05 dd95 loss joint cagr sortino calmar".split()
)
GROUPS = "gap-groups.csv"
SOURCES = "gap-unranked.csv"
PICKS = "gap-candidates.csv"
DETAIL = "gap-observations.csv.gz"


def references(project):
    """Read only the published file pointers, then release SQLite before streaming rows."""
    path = project / INDEX_DIR / "research.db"
    if path.resolve(strict=True) != path:
        raise ValueError("Unexpected archive path")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        entry = db.execute(
            "SELECT detail FROM research_archive_entries WHERE id = ? AND owner = ? "
            "AND source='local' AND key='derived:leaderboard:v1' AND current=0",
            ("strategy_leaderboard_v1", LOCAL),
        ).fetchone()
    if not entry:
        raise ValueError("No published leaderboard")
    return json.loads(entry[0])["files"]


def _read(project, ref):
    obj = json.loads(verified_bytes(project, ref))
    if obj["version"] != 1:
        raise ValueError("Unsupported leaderboard version")
    return obj


def _batches(project, manifest, refs):
    batches = defaultdict(dict)
    for group in manifest["cohorts"]:
        batches[int(group["file"])][group["id"]] = group
    if set(batches) != set(range(1, len(refs))):
        raise ValueError("Inconsistent file index")
    for index, groups in batches.items():
        payload = _read(project, refs[index])
        if payload["groups"].keys() != groups.keys():
            raise ValueError("Inconsistent comparison groups")
        for key, group in groups.items():
            rows = payload["groups"][key]
            if (
                group.get("generated", manifest["generated"]) != payload["generated"]
                or len(rows) != group["count"]
            ):
                raise ValueError("Inconsistent leaderboard generation or row count")
            yield group, rows
        del payload


def _cell(value):
    # Keep source labels inert in spreadsheets, including labels from user-provided files.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _write(folder, name, header, rows):
    with (folder / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows([_cell(v) for v in row] for row in rows)


def classify(group, row):
    """Conservative scope labels. Only shortlist source formats reviewed separately below."""
    path = row["file"].lower()
    label = group["label"].lower()
    if "no closed trades" in label:
        return "empty trial"
    if path.endswith(
        (
            "all-setups-by-dte.csv",
            "dte-comparison.csv",
            "dte-by-year.csv",
            "contributions.csv",
            "contribution.csv",
        )
    ):
        return "attribution"
    if path.endswith(".parquet") or path in (
        "nifty-1018/lab/trials.csv",
        "nifty-1018/lab/results.csv",
    ):
        return "signal"
    if "monte-carlo" in path or "simulat" in path or "simulated" in label or "block_tests" in path:
        return "simulation or diagnostic"
    if re.search("annual|yearly|monthly|resets|periods|segments|validation-folds", path):
        return "subperiod"
    if "development only" in label or "training" in label or path == "selection":
        return "selection or development"
    if group["id"].startswith("n1018-") or path.endswith(
        (
            "/full/portfolios.csv",
            "/full/option-sheets.csv",
            "all-backtests-common-period.csv",
            "saved account summary",
            "/dedup/trials.csv.gz",
        )
    ):
        return "historical account"
    if "full retrospective" in label:
        return "retrospective trial"
    return "other evidence (verify basis)"


def _plan(group, path):
    # Never sort performance across groups. Limit the queue to reviewed account formats.
    if path.endswith(("/full/portfolios.csv", "/full/option-sheets.csv")):
        return (
            1,
            "Check the one-year INR percentile, capital and matching DD horizon before scoring.",
        )
    if path.endswith("/dedup/trials.csv.gz") and " · common · " in group["label"]:
        return 2, "Match exact policies, window and sizing to simulated paths or rerun the account."
    if path.endswith("all-backtests-common-period.csv"):
        return (
            2,
            "Replay the exact BTST settings and starting cash. Recover daily equity before scoring.",
        )
    if (
        path.endswith("nifty-btst-vectorbt-indicators/optuna-trials.csv")
        and "Full retrospective" in group["label"]
    ):
        return (
            2,
            "Check family, trial and prior trade fingerprint against the common-period table. Verify development checks before review.",
        )
    if group["id"] == "n1018-common":
        return (
            3,
            "Check gross profit and loss on the closed ledger. Rounded averages cannot establish exact PF.",
        )
    return None


def candidates(group, rows, methods):
    """Within-group review priorities, never an investment rank or a fresh validation."""
    if not rows or not (plan := _plan(group, rows[0]["file"])):
        return
    priority, next_check = plan
    pool = [
        r
        for r in rows
        if (r.get("net") or 0) > 0
        and (r.get("dd") or 0) > 0
        and (r.get("trades") or 0) >= 30
        and any(r.get(f) is None for f in CORE)
    ]
    leaders = {}
    for key in ("profit_dd", "sharpe", "win", "net", "joint"):
        method = methods[key]
        best = min(eligible(pool, method), key=sort_key(method), default=None)
        if best:
            leaders.setdefault(best["id"], (best, []))[1].append(key)
        if rows[0]["file"].endswith("all-backtests-common-period.csv"):
            break  # One risk-adjusted example per shared-cash BTST family.
    for row, reasons in leaders.values():
        yield (
            priority,
            group["id"],
            group["label"],
            row["id"],
            row["name"],
            " ".join(reasons),
            len(pool),
            " ".join(f for f in CORE if row.get(f) is None),
            *(row.get(f) for f in CORE),
            row["source"],
            row["file"],
            row["line"],
            next_check,
        )


def _audit(project, manifest, refs, folder, writer):
    sources = {c["id"]: c for c in manifest["coverage"]}
    methods = {m["id"]: m for m in manifest["methods"]}
    totals, kinds = Counter(dict.fromkeys((*FIELDS, "complete"), 0)), Counter()
    picks, summaries = [], []
    writer.writerow(
        ("group_id", "candidate_key", "source_id", "source_table", "row_number", "missing_fields")
    )
    for group, rows in _batches(project, manifest, refs):
        counts = Counter()
        scope = classify(group, rows[0])
        kinds[scope] += len(rows)
        for row in rows:
            if row["source"] not in sources or not sources[row["source"]]["count"]:
                raise ValueError("Unlinked observation")
            missing = []
            for field in FIELDS:
                value = row.get(field)
                if value is None:
                    missing.append(field)
                elif type(value) in (int, float) and math.isfinite(value):
                    counts[field] += 1
                else:
                    raise ValueError(f"Invalid {field} in {group['id']}")
            if not set(missing).intersection(CORE):
                counts["complete"] += 1
            writer.writerow(
                (
                    group["id"],
                    _cell(row["id"]),
                    row["source"],
                    _cell(row["file"]),
                    row["line"],
                    " ".join(missing),
                )
            )
        totals.update(counts)
        summaries.append(
            (
                group["id"],
                group["label"],
                scope,
                len(rows),
                counts["complete"],
                *(counts[k] for k in FIELDS),
                group["description"],
            )
        )
        picks.extend(candidates(group, rows, methods))
    if sum(kinds.values()) != manifest["variants"] or len(summaries) != len(manifest["cohorts"]):
        raise ValueError("Inconsistent observation totals")
    unranked = [
        (k, c["source"], c["title"], c["reason"]) for k, c in sources.items() if not c["count"]
    ]
    if len(sources) != manifest["total"] or len(sources) - len(unranked) != manifest["covered"]:
        raise ValueError("Inconsistent coverage totals")
    _write(folder, SOURCES, ("source_id", "origin", "record_title", "exclusion_reason"), unranked)
    _write(
        folder,
        GROUPS,
        (
            "group_id",
            "group_label",
            "scope_hint",
            "observations",
            "complete_core",
            *("with_" + k for k in FIELDS),
            "basis_note",
        ),
        summaries,
    )
    _write(
        folder,
        PICKS,
        (
            "recovery_priority",
            "group_id",
            "group_label",
            "candidate_key",
            "candidate_name",
            "leads_eligible_by",
            "eligible_count",
            "missing_core",
            *("saved_" + k for k in CORE),
            "source_id",
            "source_table",
            "row_number",
            "limitations_and_next_check",
        ),
        sorted(picks),
    )
    return {
        "generated": manifest["generated"],
        "observations": manifest["variants"],
        "groups": len(summaries),
        "unranked": len(unranked),
        "candidates": len(picks),
        "core": CORE,
        "coverage": totals,
        "scope_hints": kinds,
    }


def export(project, name="metric-gaps"):
    """Publish an entire new directory or fail without altering earlier snapshots."""
    root = project / ".agent-native"
    if root.resolve(strict=True) != root or not re.fullmatch(r"metric-gaps(?:-[a-z0-9-]+)?", name):
        raise ValueError("Use a new metric-gaps directory in the private project workspace")
    dest = root / name
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    refs = references(project)
    board = _read(project, refs[0])
    with TemporaryDirectory(prefix=".gaps-", dir=root) as tmp:
        folder = Path(tmp)
        with gzip.GzipFile(folder / DETAIL, "wb", compresslevel=5, mtime=0) as raw:
            with io.TextIOWrapper(raw, encoding="utf-8", newline="") as stream:
                result = _audit(project, board, refs, folder, csv.writer(stream))
        if any(p.stat().st_size > MAX_FILE for p in folder.iterdir()):
            raise ValueError("An export exceeds the archive attachment limit")
        if references(project) != refs:
            raise ValueError(
                "Leaderboard changed during the audit. Retry against the new snapshot."
            )
        folder.rename(dest)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", default="metric-gaps")
    print(json.dumps(export(PROJECT, parser.parse_args().folder), indent=2))

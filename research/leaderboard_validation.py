"""Ex-post diagnostics for archived account curves. No market or order APIs."""

import csv
import gzip
import io
import json
import math
import re
from collections import defaultdict
from contextlib import ExitStack
from datetime import date
from pathlib import PurePosixPath
from statistics import StatisticsError, correlation

from services.research_archive_files import digest, verified_bytes

FILES = {"strategy-sessions.csv", "strategy-sessions.csv.gz", "strategy-validation.csv"}
LIMIT = 500_000
MIN_PAIRS = 60
KINDS = {
    "holdout": "oos_return_pct",
    "validation": "validation_return_pct",
    "retrospective": "later_return_pct",
}
RISK_METHODS = (*KINDS.values(), "recovery_sessions", "correlation", "abs_correlation")


def _day(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected an ISO session date")
    return value


def _number(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("Non-finite account metric")
    return n


def _fields(raw, path):
    with ExitStack() as stack:
        stream = stack.enter_context(io.BytesIO(raw))
        if path.endswith(".gz"):
            stream = stack.enter_context(gzip.GzipFile(fileobj=stream))
        reader = stack.enter_context(io.TextIOWrapper(stream, encoding="utf-8-sig", newline=""))
        table = csv.DictReader(reader)
        keys = table.fieldnames or []
        if len(keys) != len(set(keys)) or not {"cohort", "variant_id"}.issubset(keys):
            raise ValueError("Expected cohort and variant_id")
        for n, row in enumerate(table, 2):
            if (
                n > LIMIT + 1
                or None in row
                or None in row.values()
                or not row["variant_id"].strip()
            ):
                raise ValueError("Invalid or oversized diagnostic input")
            yield n, row


def _target(path, label):
    if not label or label.strip() != label:
        raise ValueError("An exact comparison group is required")
    if re.fullmatch(r"(?:n1018-[a-z-]+|local-[0-9a-f]{20}|native-[a-z0-9_-]+)", label):
        return label
    # A portable study uses its own metrics table's sole cohort label.
    metrics = str(PurePosixPath(path).with_name("strategy-metrics.csv"))
    return "local-" + digest(json.dumps([metrics, [label]]).encode())[:20]


def validation(row):
    train, start, end = (_day(row[k]) for k in ("train_end", "test_start", "test_end"))
    kind = row["validation_kind"]
    decision, evidence = row["decision"], row["evidence"].strip()
    if not train < start <= end or kind not in KINDS or not evidence:
        raise ValueError("Expected a separate dated test and documented evidence")
    if decision not in {"passed", "failed", "reviewed"}:
        raise ValueError("Unknown historical decision")
    if kind == "holdout" and not train <= _day(row.get("locked_on")) < start:
        raise ValueError("Holdouts require a recorded pre-test selection date")
    n = int(row["test_trades"])
    dd = _number(row["test_max_dd_pct"])
    if n < 0 or dd < 0:
        raise ValueError("Invalid trade count or drawdown magnitude")
    return {
        KINDS[kind]: _number(row["test_return_pct"]),
        "test_drawdown_pct": dd,
        "test_trades": n,
        "validation": {
            k: row[k]
            for k in (
                "train_end",
                "test_start",
                "test_end",
                "validation_kind",
                "decision",
                "evidence",
                "locked_on",
            )
            if k in row
        },
        **({"test_passed": int(decision == "passed")} if decision != "reviewed" else {}),
    }


def chart_series(initial, sessions):
    """Display-only samples. Compute drawdowns on every close before reducing the plot."""
    peak = initial
    points = []
    for day, equity, stale in sessions:
        peak = max(peak, equity)
        points.append((day, equity, round(100 * (equity / peak - 1), 8), int(stale)))
    if len(points) > 240:
        # Keep extrema and the endpoints. The plotted values are real observations.
        keep = {0, len(points) - 1}
        step = math.ceil(len(points) / 79)
        for start in range(0, len(points), step):
            window = range(start, min(start + step, len(points)))
            keep.add(min(window, key=lambda n: points[n][1]))
            keep.add(max(window, key=lambda n: points[n][1]))
            keep.add(min(window, key=lambda n: points[n][2]))
        samples = [points[n] for n in sorted(keep)]
    else:
        samples = points
    return {"initial": initial, "sessions": len(points), "points": samples}


def account(initial, sessions):
    """Worst closing DD. Time is in session intervals, including flat sessions."""
    if not sessions or initial <= 0 or not math.isfinite(initial):
        raise ValueError("Missing funded account")
    high, peak, worst, valley, peak_at_valley = initial, 0, 0.0, 0, 0
    target, recovered, previous, prev_date, stale_prev = initial, None, initial, "", False
    returns = {}
    stale_count = 0
    for i, (day, value, stale) in enumerate(sessions, 1):
        if day <= prev_date or not math.isfinite(value) or value < 0:
            raise ValueError("Expected increasing dates and nonnegative equity")
        if prev_date and previous > 0 and not (stale or stale_prev):
            change = value / previous - 1
            if not math.isfinite(change):
                raise ValueError("Non-finite return")
            returns[prev_date, day] = change
        if value >= high:
            peak, high = i, value
        depth = 1 - value / high
        if depth > worst:
            worst, valley, peak_at_valley, target, recovered = depth, i, peak, high, None
        if valley and recovered is None and value >= target:
            recovered = i
        stale_count += int(stale)
        previous, prev_date, stale_prev = value, day, stale
    facts = {
        "close_max_dd_pct": 100 * worst,
        "stale_closes": stale_count,
        "underwater_sessions": len(sessions) - peak,
    }
    if valley:
        if recovered is None:
            facts["recovery_pending_sessions"] = len(sessions) - valley
        else:
            facts["recovery_sessions"] = recovered - valley
            facts["peak_to_recovery_sessions"] = recovered - peak_at_valley
        facts["drawdown_dates"] = {
            "peak": sessions[peak_at_valley - 1][0] if peak_at_valley else "opening capital",
            "trough": sessions[valley - 1][0],
            "recovered": sessions[recovered - 1][0] if recovered else None,
        }
    return facts, returns


def pairs(values, reference):
    """Join by both endpoints so a multi-session change never matches a one-day change."""
    if reference not in values:
        raise ValueError("Reference has no verified daily curve in this group")
    right = values[reference]
    for key, left in values.items():
        data = {"correlation_reference": reference}
        if key != reference:
            overlap = sorted(left.keys() & right.keys())
            data["paired_sessions"] = len(overlap)
            if len(overlap) >= MIN_PAIRS:
                try:
                    value = correlation([left[d] for d in overlap], [right[d] for d in overlap])
                except StatisticsError:
                    value = None
                if value is not None and math.isfinite(value):
                    data["correlation"] = max(-1.0, min(1.0, value))
                    data["abs_correlation"] = abs(data["correlation"])
        yield key, data


def _read_set(project, refs):
    curves, tests, refs_by_group = {}, {}, defaultdict(list)
    total = 0
    for ref in refs:
        path = ref["path"]
        groups = set()
        for line, r in _fields(verified_bytes(project, ref), path):
            total += 1
            if total > LIMIT:
                raise ValueError("Too many session rows in one study")
            gid = _target(path, r["cohort"])
            groups.add(gid)
            key = gid, r["variant_id"]
            if path.endswith("strategy-validation.csv"):
                if key in tests:
                    raise ValueError("Duplicate validation")
                tests[key] = validation(r)
                tests[key]["validation"]["source_line"] = line
            else:
                start, anchor = _number(r["initial_equity"]), r["reference_id"]
                entry = curves.setdefault(key, (start, anchor, []))
                if entry[:2] != (start, anchor) or r.get("stale", "0") not in ("0", "1"):
                    raise ValueError("Inconsistent curve metadata")
                entry[2].append((_day(r["date"]), _number(r["equity"]), r.get("stale") == "1"))
        for gid in groups:
            refs_by_group[gid].append(ref)
    return curves, tests, refs_by_group


class Diagnostics:
    """One bounded, short-lived index per changed archive snapshot."""

    def __init__(self, project, records):
        folders = defaultdict(dict)
        for record in sorted(records, key=lambda r: not r["key"].startswith("note:")):
            for ref in record["_refs"]:
                p = PurePosixPath(ref["path"])
                if p.name in FILES:
                    folders[p.parent].setdefault(p.name, dict(ref, record_id=record["id"]))
        self.groups = {}
        self.problems = []
        self.used = set()
        self.conflicts = set()
        for directory, collection in folders.items():
            try:
                curves, tests, bindings = _read_set(project, collection.values())
                if not bindings:
                    raise ValueError("Empty input")
                for gid, refs in bindings.items():
                    if gid in self.groups or gid in self.conflicts:
                        self.conflicts.add(gid)
                        self.groups.pop(gid, None)
                        self.problems.append(f"Multiple diagnostic studies for {gid}")
                        continue
                    self.groups[gid] = (
                        refs,
                        {k: v for (g, k), v in curves.items() if g == gid},
                        {k: v for (g, k), v in tests.items() if g == gid},
                    )
            except (
                ValueError,
                TypeError,
                KeyError,
                LookupError,
                OSError,
                EOFError,
                csv.Error,
            ) as exc:
                self.problems.append(
                    f"Invalid strategy diagnostics in {directory.name} ({type(exc).__name__})"
                )

    def signature(self, ids):
        return sorted(
            (gid, r["path"], r["sha256"], r["record_id"])
            for gid in ids
            if gid in self.groups
            for r in self.groups[gid][0]
        )

    def attach(self, g):
        gid = g["id"]
        if gid not in self.groups:
            return
        self.used.add(gid)
        refs, curves, tests = self.groups[gid]
        try:
            description, updates = calculate(g["rows"], curves, tests)
        except (ValueError, OverflowError, StatisticsError) as exc:
            self.problems.append(f"{gid}: {exc}")
            return
        for row in g["rows"]:
            if update := updates.get(row["id"]):
                row.update(update)
                check = update.get("validation", {})
                decision = check.get("decision")
                if decision in {"passed", "failed"}:
                    stage = {
                        "retrospective": "Historical check",
                        "holdout": "Holdout",
                        "validation": "Validation",
                    }[check["validation_kind"]]
                    row["name"] = f"{stage} {decision} · {row['name']}"
        for key, (initial, _, series) in curves.items():
            g.setdefault("reviews", {}).setdefault(key, {})["curve"] = chart_series(initial, series)
        g["description"] += " " + description
        g.setdefault("supplements", []).extend(refs)
        g["diagnostic_sources"] = sorted({r["record_id"] for r in refs})


def calculate(rows, curves, tests, reference=None):
    by_id = {r["id"]: r for r in rows}
    if len(by_id) != len(rows) or (curves.keys() | tests.keys()) - by_id.keys():
        raise ValueError("Unknown or ambiguous diagnostic variant")
    updates = defaultdict(dict)
    desc = []
    if tests:
        windows = {
            tuple(x["validation"][k] for k in ("train_end", "test_start", "test_end"))
            for x in tests.values()
        }
        if len(windows) != 1:
            raise ValueError("Keep distinct test windows in separate groups")
        _, start, end = next(iter(windows))
        for k, v in tests.items():
            updates[k].update(v)
        for name, label in (
            ("holdout", "documented holdout"),
            ("validation", "validation"),
            ("retrospective", "retrospective, previously seen"),
        ):
            count = sum(x["validation"]["validation_kind"] == name for x in tests.values())
            if count:
                desc.append(f"{count} {label} · {start} to {end}.")
        passed = sum(x.get("test_passed") == 1 for x in tests.values())
        failed = sum(x.get("test_passed") == 0 for x in tests.values())
        if passed or failed:
            desc.append(
                f"Recorded test decisions · {passed} passed, {failed} failed. Test passed is 1 for pass and 0 for fail. Return alone does not determine the decision."
            )
    if curves:
        anchors = {a for _, a, _ in curves.values()}
        if len(anchors) != 1:
            raise ValueError("Use a single reference per comparison")
        ref = reference or next(iter(anchors))
        daily = {}
        for variant, (initial, _, series) in curves.items():
            facts, daily[variant] = account(initial, series)
            row = by_id[variant]
            if "net" in row:
                matches = math.isclose(
                    series[-1][1] - initial, row["net"], abs_tol=0.010001, rel_tol=0
                )
            else:
                matches = "ret" in row and math.isclose(
                    100 * (series[-1][1] / initial - 1), row["ret"], abs_tol=1e-5, rel_tol=0
                )
            if not matches:
                raise ValueError(f"Closing equity disagrees with {variant}")
            updates[variant].update(facts)
        desc.append(
            f"{len(curves)} verified closing curves. Recovery measures sessions from the worst closing trough back to the prior peak. Pending cases stay unranked."
        )
        if len(curves) > 1:
            for key, stats in pairs(daily, ref):
                updates[key].update(stats)
            desc.append(
                f"Correlation vs {ref} · at least {MIN_PAIRS} shared non-stale return intervals."
            )
        if any(x.get("stale_closes") for x in updates.values()):
            desc.append("Carried closing marks enter drawdown. Correlation excludes stale pairs.")
    return " ".join(desc), updates


def change_reference(project, g, rows, reference):
    refs = [
        r
        for r in g.get("supplements", [])
        if PurePosixPath(r["path"]).name.startswith("strategy-sessions.")
    ]
    if not refs:
        raise ValueError("This comparison has no saved daily reference curves")
    curves, _, _ = _read_set(project, refs)
    subset = {k: v for (gid, k), v in curves.items() if gid == g["id"]}
    if reference not in subset or len(subset) < 2:
        raise ValueError("Choose another verified reference in this group")
    desc, updates = calculate(rows, subset, {}, reference)
    for r in rows:
        for field in ("paired_sessions", "correlation_reference", "correlation", "abs_correlation"):
            r.pop(field, None)
        r.update(updates.get(r["id"], {}))
    return desc

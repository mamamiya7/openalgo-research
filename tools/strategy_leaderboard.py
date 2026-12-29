"""Incremental, private, owner-bound leaderboard. No imports of user strategies."""

import json
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode

from sqlalchemy import select

from database.research_db import ResearchArchiveEntry as Entry
from research.leaderboard import (
    BUILTINS,
    DEFINITIONS,
    FILTERS,
    TIES,
    eligible,
    prepare,
    registry,
    sort_key,
)
from research.leaderboard_local import local_batches
from research.leaderboard_validation import Diagnostics
from services.research_archive_files import (
    LOCAL,
    MAX_FILE,
    _content,
    canonical,
    digest,
    evidence_state,
    verified_bytes,
)

KEY = "strategy_leaderboard_v1"
FOLDER = ".agent-native/experiments/leaderboard-data"
URL = "http://127.0.0.1:5000/scanner-research?view=leaderboard"


def _entry(index):
    with index.sessions() as session:
        entry = session.get(Entry, KEY)
        if entry is None:
            return {}
        if (
            entry.owner != LOCAL
            or entry.source != "local"
            or entry.current
            or entry.key != "derived:leaderboard:v1"
        ):
            raise ValueError("Leaderboard record collision")
        return json.loads(entry.detail)


def _write(project, tag, old, data):
    # Alternate two bounded slots per source. Existing readers retain the prior generation.
    folder = project / FOLDER
    if folder.resolve() != folder or folder.is_symlink():
        raise ValueError("Unexpected leaderboard directory")
    folder.mkdir(parents=True, exist_ok=True)
    slot = int(old.get("path", "").endswith("-0.json"))
    path = folder / f"{tag}-{slot}.json"
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Unexpected leaderboard file")
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if len(raw) > MAX_FILE:
        raise ValueError("Leaderboard source exceeds file limit. Split the source into studies.")
    stream = NamedTemporaryFile(dir=folder, prefix=".leaderboard-", delete=False)
    tmp = Path(stream.name)
    try:
        with stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    rel = path.relative_to(project).as_posix()
    meta = _content(project, rel)[0]
    if meta["sha256"] != digest(raw):
        raise ValueError("Leaderboard verification failed")
    return dict(path=rel, label=path.name, **meta)


def _valid(project, ref, full=False):
    if (
        not ref
        or not ref.get("path", "").startswith(FOLDER + "/")
        or evidence_state(project, ref) != "available"
    ):
        return False
    return not full or _content(project, ref["path"])[0]["sha256"] == ref["sha256"]


def _native(store, owner, records, reasons):
    from research.leaderboard_native import native_groups

    by_id = {r["id"]: r for r in records}
    for source, groups, reason in native_groups(store.installation, store, owner, records):
        if reason:
            reasons[source] = reason
        for g in groups:
            g["label"] = by_id[source]["title"] + " · " + g["label"]
            yield g


def _group(g, diagnostics=None):
    rows = g["rows"]
    counts = Counter(x["id"] for x in rows)
    for i, row in enumerate(rows, 1):
        if counts[row["id"]] > 1:
            row["id"] += f" · #{i}"
    if len({x["id"] for x in rows}) != len(rows):
        raise ValueError("Duplicate variant ID")
    if diagnostics:
        diagnostics.attach(g)
    prepare(rows)
    metrics = sorted(
        {k for x in rows for k, v in x.items() if k != "line" and type(v) in (int, float)}
    )
    if not set(metrics).intersection(DEFINITIONS):
        return None
    sources = Counter(x["source"] for x in rows)
    info = {
        "id": g["id"],
        "label": g["label"],
        "description": g["description"],
        "metrics": metrics,
        "sources": sorted(sources),
        "count": len(rows),
    }
    if g.get("supplements"):
        info["supplements"] = g["supplements"]
    if g.get("diagnostic_sources"):
        info["diagnostic_sources"] = g["diagnostic_sources"]
    if g["id"].startswith("n1018-"):
        heads = {}
        for m in BUILTINS[:7]:
            first = min(eligible(rows, m), key=sort_key(m), default=None)
            if first:
                heads[m["id"]] = {
                    **first,
                    "ties": sum(x.get(m["metric"]) == first[m["metric"]] for x in rows),
                }
        info["leaders"] = heads
    return info, sources


def _reason(r):
    return {
        "lesson": "Research lesson, with no standalone return series.",
        "finding": "Narrative finding. Follow its evidence links.",
        "note": "Conclusion or reference to earlier work.",
        "periods": "Pairwise diagnostic, not a strategy result.",
        "series": "No comparable metric with a recognized unit in this table.",
        "group": "No qualifying rows in this catalog section.",
    }.get(
        r.get("key", "").partition(":")[0],
        "No supported strategy summary. Open the original evidence.",
    )


def _revision():
    base = Path(__file__).resolve().parents[1]
    return digest(
        b"".join(
            (base / p).read_bytes()
            for p in (
                "research/leaderboard.py",
                "research/leaderboard_local.py",
                "research/leaderboard_history.py",
                "research/leaderboard_parity.py",
                "research/leaderboard_validation.py",
                "research/leaderboard_native.py",
                "tools/strategy_leaderboard.py",
            )
        )
    )


def _read(project, ref):
    try:
        return json.loads(verified_bytes(project, ref))
    except LookupError as exc:
        raise ValueError("Leaderboard is stale. Refresh the index.") from exc


def load(project, index):
    entry = _entry(index)
    if not entry:
        raise ValueError("No published leaderboard for this archive")
    return _read(project, entry["files"][0]), entry["files"]


def _stats(board, changed):
    return {
        "status": "updated" if changed else "unchanged",
        "total": board["total"],
        "covered": board["covered"],
        "variants": board["variants"],
        "groups": len(board["cohorts"]),
        "methods": len(board["methods"]),
        "generated": board["generated"],
        "url": URL,
        **(
            {"diagnostic_warnings": board["diagnostic_warnings"]}
            if board.get("diagnostic_warnings")
            else {}
        ),
    }


def publish(project, index, store, owner, records, full=False):
    old = _entry(index)
    revision = _revision()
    checksum = digest(canonical([revision, records, owner]).encode())
    prior = old.get("files", [{}])
    if old.get("digest") == checksum and not full and all(_valid(project, f) for f in prior):
        board = _read(project, prior[0])
        return board, _stats(board, False)
    with index.sessions() as db:
        notes = db.scalars(
            select(Entry.detail).where(Entry.owner == LOCAL, Entry.key.startswith("note:"))
        )
        methods = registry(m for raw in notes for m in json.loads(raw).get("methods", []))
    generated = time.time()
    local = [r for r in records if r["source"] == "local"]
    native = [r for r in records if r["source"] != "local"]
    diagnostics = Diagnostics(project, local)
    batches = list(local_batches(project, local))
    reasons = {}
    if native:
        batches.append(("native", [owner, native], lambda: _native(store, owner, native, reasons)))
    data, groups = {}, []
    counts = Counter()
    files = [None]
    previous = defaultdict(list)
    if _valid(project, prior[0], full):
        for g in _read(project, prior[0])["cohorts"]:
            previous[g["file"]].append(g)
    for path, inputs, loader in batches:
        tag = "part-" + digest(path.encode())[:24]
        fp = digest(canonical([revision, inputs]).encode())
        cached = old.get("data", {}).get(tag, {})
        idx = cached.get("file")
        ref = prior[int(idx)] if idx else {}
        previous_ids = [g["id"] for g in previous[idx]] if idx else []
        extra_key = digest(canonical(diagnostics.signature(previous_ids)).encode())
        if (
            cached.get("digest") == fp
            and cached.get("diagnostics") == extra_key
            and not (full and path == "native")
            and (not idx or (previous[idx] and _valid(project, ref, full)))
        ):
            if idx:
                diagnostics.used.update(previous_ids)
                groups.extend(dict(g, file=str(len(files))) for g in previous[idx])
                files.append(ref)
            data[tag] = {**cached, "file": str(len(files) - 1) if idx else None}
            counts.update(cached.get("counts", {}))
            reasons.update(cached.get("reasons", {}))
            continue
        batch = {}
        reviews = {}
        direct = Counter()
        problems = len(diagnostics.problems)
        for group in loader():
            details = _group(group, diagnostics)
            if not details:
                continue
            info, sources = details
            groups.append(dict(info, file=str(len(files)), generated=generated))
            batch[info["id"]] = group["rows"]
            if group.get("reviews"):
                reviews[info["id"]] = group["reviews"]
            direct.update(sources)
        data[tag] = {"digest": fp}
        if len(diagnostics.problems) == problems:
            data[tag]["diagnostics"] = digest(canonical(diagnostics.signature(batch)).encode())
        if path == "native":
            data[tag]["reasons"] = reasons
        if batch:
            if len(files) >= 1000:
                raise ValueError("Too many leaderboard files")
            data[tag].update(file=str(len(files)), counts=dict(direct))
            counts.update(direct)
            files.append(
                _write(project, tag, ref, {"version": 1, "generated": generated, "groups": batch, "reviews": reviews})
            )
    if len({g["id"] for g in groups}) != len(groups) or set(counts) - {r["id"] for r in records}:
        raise ValueError("Leaderboard provenance check failed")
    # A study and a series may cite the very same saved table. Count it once globally.
    related = Counter()
    for g in groups:
        for link in g.get("supplements", []):
            if link.get("record_id"):
                related[link["path"], link["sha256"]] += 1
    for path, inputs, _ in batches:
        if path == "native":
            continue
        receipt = data["part-" + digest(path.encode())[:24]]
        if not receipt.get("file"):
            continue
        for p, sha, sources in inputs:
            n = sum(receipt["counts"].get(k, 0) for k in sources)
            if n:
                related[p, sha] += n
    coverage = []
    for r in records:
        count = counts[r["id"]]
        if r.get("key", "").startswith(("study:", "note:", "series:")):
            count = max(count, sum(related[f["path"], f.get("sha256")] for f in r["_refs"]))
        coverage.append(
            {
                "id": r["id"],
                "source": r["source"],
                "status": r.get("status", ""),
                "title": r["title"],
                "count": count,
                "reason": "" if count else reasons.get(r["id"], _reason(r)),
            }
        )
    groups.sort(
        key=lambda g: (
            0 if g["id"].startswith("n1018-") else 1 if g["count"] > 1 else 2,
            "" if g["id"].startswith("n1018-") else g["label"].lower(),
            g["id"],
        )
    )
    board = {
        "version": 1,
        "generated": generated,
        "total": len(records),
        "covered": sum(c["count"] > 0 for c in coverage),
        "variants": sum(g["count"] for g in groups),
        "default_cohort": groups[0]["id"] if groups else "",
        "methods": methods,
        "ties": TIES,
        "cohorts": groups,
        "coverage": coverage,
        "diagnostic_warnings": (
            diagnostics.problems
            + [
                f"Missing diagnostic comparison {k}"
                for k in sorted(diagnostics.groups.keys() - diagnostics.used)
            ]
        )[:40],
    }
    files[0] = _write(project, "board", prior[0], board)
    detail = canonical({"files": files, "data": data, "digest": checksum})
    with index.sessions.begin() as db:
        db.merge(
            Entry(
                id=KEY,
                key="derived:leaderboard:v1",
                owner=LOCAL,
                source="local",
                current=False,
                kind="comparison",
                title="Strategy Leaderboard",
                family="Research",
                status="Derived",
                terms="",
                scope="Private derived metrics",
                summary="Regenerated from saved evidence",
                detail=detail,
                updated_at=generated,
            )
        )
    return board, _stats(board, True)


def _compact(g):
    return {k: g[k] for k in ("id", "label", "count", "metrics")}


def matches(board, phrase):
    import re

    words = re.findall(r"[a-z0-9]+", phrase.lower())
    items = []
    for g in board["cohorts"]:
        title = g["label"].lower()
        text = " ".join([title, g["id"], g["description"]]).lower()
        if all(w in text for w in words):
            items.append((-sum(w in title for w in words), g))
    return [g for _, g in sorted(items, key=lambda v: v[0])]


def hints(board, phrase):
    groups = matches(board, phrase)
    result = {
        "methods": [m["id"] for m in board["methods"]],
        "matching_groups": [_compact(g) for g in groups[:4]],
    }
    import re

    if re.search(
        r"\b(leaderboard|highest|best|sharpe|win rate|profit.dd|profit.*drawdown|rankings?)\b",
        phrase,
        re.I,
    ):
        g = next((g for g in board["cohorts"] if g["id"] == board["default_cohort"]), None)
        if g and g.get("leaders"):
            result["reference"] = {
                **_compact(g),
                "scope": g["description"],
                "leaders": {
                    k: v for k, v in g["leaders"].items() if k in ("win", "profit_dd", "joint")
                },
            }
    return result


def lookup(project, index, args):
    board, files = load(project, index)
    offset = args.offset
    if offset < 0 or not 1 <= args.limit <= 200:
        raise ValueError("Use a nonnegative offset and a limit from 1 to 200")
    if args.command == "methods":
        return {"methods": board["methods"], "ties": TIES}
    if args.command == "cohorts":
        groups = matches(board, args.query)
        return {
            "total": len(groups),
            "groups": [_compact(g) for g in groups[offset : offset + args.limit]],
        }
    g = next(
        (g for g in board["cohorts"] if g["id"] == (args.cohort or board["default_cohort"])), None
    )
    m = next((m for m in board["methods"] if m["id"] == args.method), None)
    if not m or not g:
        raise ValueError("Unknown method or group. Use methods or cohorts first.")
    rows = _read(project, files[int(g["file"])])
    if rows["generated"] != g["generated"]:
        raise ValueError("Leaderboard changed. Refresh before comparing.")
    limits = {k: getattr(args, k) for k in FILTERS if getattr(args, k) is not None}
    data = rows["groups"][g["id"]]
    ranked = sorted(eligible(data, m, args.query, limits), key=sort_key(m))
    return {
        "group": _compact(g),
        "basis": g["description"],
        "method": m,
        "ties": TIES,
        "filters": {**m.get("filters", {}), **limits},
        "matching": len(ranked),
        "generated": board["generated"],
        "results": [
            dict(row, rank=i)
            for i, row in enumerate(ranked[offset : offset + args.limit], offset + 1)
        ],
        "url": URL + "&" + urlencode({"cohort": g["id"], "method": m["id"]}),
    }

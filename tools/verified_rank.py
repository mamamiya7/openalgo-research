"""Reusable verification of rankings over saved measurements. Never launches a strategy."""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import time
from pathlib import Path
from urllib.parse import urlencode

from sqlalchemy import select

from database.research_db import ResearchArchiveEntry as Entry
from research.leaderboard import FILTERS, TIES, eligible, sort_key
from research.leaderboard_local import GRID
from research.leaderboard_validation import RISK_METHODS, change_reference
from services.research_archive_files import (
    INDEX_DIR,
    LOCAL,
    _content,
    canonical,
    digest,
    verified_bytes,
)
from tools import research_archive_runtime as runtime
from tools import strategy_leaderboard as board

CACHE = "verified-ranks.json"
MAX_KEYS = 64
MAX_BYTES = 4 * 1024**2
ARCHIVE = "http://127.0.0.1:5000/scanner-research?view=archive&id="
RULES = (
    "research/leaderboard.py",
    "research/leaderboard_local.py",
    "research/leaderboard_history.py",
    "research/leaderboard_parity.py",
    "research/leaderboard_validation.py",
    "research/leaderboard_native.py",
    "tools/strategy_leaderboard.py",
    "tools/verified_rank.py",
    "tools/research_archive.py",
)
STRICT = {"dd_below": "dd", "mc_above": "mc"}


def _hash(value):
    return digest(canonical(value).encode())


def _recipe():
    repo = Path(__file__).resolve().parents[1]
    return _hash([digest((repo / k).read_bytes()) for k in RULES])


def _load_cache(path):
    if not path.is_file():
        return {}
    if path.resolve() != path:
        raise ValueError("Redirected verification cache")
    try:
        entries = json.loads(runtime._read(path, MAX_BYTES))
        if isinstance(entries, dict):
            return {
                k: v
                for k, v in entries.items()
                if isinstance(v, dict)
                and isinstance(v.get("data"), dict)
                and v.get("checksum") == _hash([k, v["data"]])
            }
    except (ValueError, RecursionError):
        pass
    return {}


def _save_cache(path, items, key, value):
    # Caller holds the archive writer lock. Retain bounded, self-checking receipts.
    items.pop(key, None)
    items[key] = {"data": value, "checksum": _hash([key, value])}
    while len(items) > MAX_KEYS or len(canonical(items).encode()) + 2 > MAX_BYTES:
        items.pop(min(items, key=lambda k: items[k]["data"].get("verified_at", 0)))
    runtime._write(path, items)


def _graph(project, group):
    raw = runtime._read(runtime.graph_root(project) / "graph.json", 64 * 1024**2)
    graph = json.loads(raw)
    node = "oa_lb:group:" + group["id"]
    edges = {
        e["target"]
        for e in graph["links"]
        if e["source"] == node and e["relation"] == "derived_from"
    }
    if edges != {"oa_archive:" + s for s in group["sources"]}:
        raise ValueError("Graphify and the selected comparison disagree. Run sync.")
    checks = {
        e["target"]
        for e in graph["links"]
        if e["source"] == node and e["relation"] == "validated_by"
    }
    if checks != {"oa_archive:" + s for s in group.get("diagnostic_sources", [])} - edges:
        raise ValueError("Graphify is missing validation evidence. Run sync.")
    return {"group": node, "linked_sources": len(edges), "diagnostic_links": len(checks)}


def _dependencies(project, index, groups, files):
    """Recheck bytes, not just times. Unrelated new archive records do not invalidate a rank."""
    sources = {s for g in groups for s in g["sources"]}
    ids = {s[6:] for s in sources if s.startswith("local_")}
    refs = {}
    with index.sessions() as db:
        rows = db.execute(
            select(Entry.id, Entry.detail).where(
                Entry.owner == LOCAL,
                Entry.source == "local",
                Entry.current.is_(True),
                Entry.id.in_(ids),
            )
        )
        for key, detail in rows:
            ids.discard(key)
            for ref in json.loads(detail)["files"]:
                if ref.get("sha256") != refs.setdefault(ref["path"], ref).get("sha256"):
                    raise ValueError("Conflicting evidence versions")
    if ids:
        raise ValueError("Source superseded. Refresh before using the ranking.")
    if groups[0]["id"].startswith("n1018-"):
        for directory in ("joint", "pyramid"):
            for name in ("hashes.json", "protocol.md"):
                path = GRID + directory + "/" + name
                refs[path] = {"path": path, **_content(project, path)[0]}
    snapshots = []
    for g in groups:
        for extra in g.get("supplements", []):
            refs[extra["path"]] = extra
        ref = files[int(g["file"])]
        snapshots.append(
            [
                g["id"],
                g["label"],
                g["description"],
                g["sources"],
                g.get("diagnostic_sources", []),
                g["count"],
                g["generated"],
                ref["sha256"],
            ]
        )
        refs[ref["path"]] = ref
    for path, ref in refs.items():
        if _content(project, path)[0]["sha256"] != ref.get("sha256"):
            raise ValueError("Evidence changed since indexing. Run sync before ranking.")
    binding = project / INDEX_DIR / runtime.SETTINGS
    binding_id = digest(runtime._read(binding, 8192)) if binding.is_file() else "local"
    stamp = _hash(
        [_recipe(), binding_id, snapshots, sorted((k, v["sha256"]) for k, v in refs.items())]
    )
    return stamp, refs, all(s.startswith("local_") for s in sources)


def _bounds(args, method):
    bounds = method.get("filters", {}).copy()
    for k in (*FILTERS, *STRICT):
        value = getattr(args, k, None)
        if value is None:
            continue
        if not math.isfinite(value):
            raise ValueError("Thresholds must be finite")
        bounds[k] = value
    return bounds


def _rank(rows, method, query, bounds):
    regular = {k: v for k, v in bounds.items() if k in FILTERS}
    candidates = eligible(rows, method, query, regular)
    ordered = sorted(
        (
            r
            for r in candidates
            if (
                "dd_below" not in bounds or r.get("dd") is not None and r["dd"] < bounds["dd_below"]
            )
            and (
                "mc_above" not in bounds or r.get("mc") is not None and r["mc"] > bounds["mc_above"]
            )
        ),
        key=sort_key(method),
    )
    # Independent comparison of the cutoff predicates, count and optimum against the snapshot.
    expected = 0
    optimum = None
    for r in rows:
        if r.get(method["metric"]) is None:
            continue
        if query and any(
            word not in f"{r['name']} {r['id']} {r['file']}".lower()
            for word in query.lower().split()
        ):
            continue
        for k, v in bounds.items():
            x = r.get(FILTERS.get(k, STRICT.get(k)))
            if (
                x is None
                or (k.startswith("min_") and x < v)
                or (k.startswith("max_") and x > v)
                or (k == "dd_below" and x >= v)
                or (k == "mc_above" and x <= v)
            ):
                break
        else:
            expected += 1
            value = r[method["metric"]]
            if optimum is None or (
                value > optimum if method["direction"] == "desc" else value < optimum
            ):
                optimum = value
    if len(ordered) != expected or (expected and optimum != ordered[0][method["metric"]]):
        raise ValueError("Ranking validation failed")
    return ordered


def _grid_rows(project, refs, group, data):
    """Reconcile the central grid inputs with original results once, including signed scores."""
    cols = {
        "net": "net",
        "dd": "dd_pct",
        "trades": "trades",
        "win": "win_pct",
        "sharpe": "sharpe",
        "mc": "score",
        "p05": "mc_ret05",
        "dd95": "mc_dd95",
        "loss": "mc_loss",
        "wins": "wins",
        "ret": "return_pct",
    }
    by_id = {r["id"]: r for r in data}
    period = group["id"].removeprefix("n1018-")
    for name in sorted({r["file"] for r in data}):
        path = ".agent-native/experiments/" + name
        with (
            io.BytesIO(verified_bytes(project, refs[path])) as stream,
            gzip.open(stream, "rt", encoding="utf-8-sig", newline="") as f,
        ):
            for line, r in enumerate(csv.DictReader(f), 2):
                if r["period"] != period:
                    continue
                dest = by_id.pop(r["key"], None)
                if not dest or dest["line"] != line or dest["file"] != name:
                    raise ValueError("Variant does not match its evidence row")
                for k, col in cols.items():
                    if r[col] and float(r[col]) != dest.get(k):
                        raise ValueError("Metric differs from saved measurement")
                dd = dest.get("dd95")
                if (
                    dd
                    and dest.get("mc") is not None
                    and not math.isclose(dest["mc"] * dd, dest["p05"], abs_tol=2e-7)
                ):
                    raise ValueError("Monte Carlo ratio does not reconcile")
    if by_id:
        raise ValueError("Unmatched ranked results")


def _rows(project, files, g):
    raw = board._read(project, files[int(g["file"])])
    rows = raw["groups"][g["id"]]
    if (
        raw["generated"] != g["generated"]
        or len(rows) != g["count"]
        or {r["source"] for r in rows} != set(g["sources"])
        or len({r["id"] for r in rows}) != len(rows)
    ):
        raise ValueError("Inconsistent leaderboard snapshot")
    return rows


def _verify(project, files, groups, refs, method, request, bounds):
    g = groups[0]
    data = _rows(project, files, g)
    grid = g["id"].startswith("n1018-")
    if grid:
        _grid_rows(project, refs, g, data)
    basis = g["description"]
    if request["reference"]:
        details = change_reference(project, g, data, request["reference"])
        basis = basis.split("Correlation vs ")[0].strip() + " Custom comparison. " + details
    ranked = _rank(data, method, request["query"], bounds)
    offset = request["offset"]
    results = [
        dict(r, rank=i, source_url=ARCHIVE + r["source"])
        for i, r in enumerate(ranked[offset : offset + request["limit"]], offset + 1)
    ]
    checks = []
    if results:
        for other in groups[1:]:
            peer = next(
                (r for r in _rows(project, files, other) if r["id"] == results[0]["id"]), None
            )
            if peer and peer["name"] == results[0]["name"]:
                checks.append(
                    {
                        "group": other["label"],
                        **{k: peer[k] for k in ("net", "dd", "mc", "trades", "source", "line")},
                    }
                )
    return {
        "basis": basis,
        "coverage": {
            k: sum(r.get(k) is not None for r in data)
            for k in (*RISK_METHODS, "recovery_pending_sessions")
        },
        "verified_at": time.time(),
        "matching": len(ranked),
        "results": results,
        "risk_checks_first_result": checks,
        "checks": "Original grid rows, reported scores, filters, count and optimum"
        if grid
        else "Indexed result integrity, filters, count and optimum",
    }


def lookup(project, index, args, *, force=False):
    """Called inside runtime.publishing immediately following a successful refresh."""
    manifest, files = board.load(project, index)
    group_id = args.cohort or manifest["default_cohort"]
    cohorts = {g["id"]: g for g in manifest["cohorts"]}
    g = cohorts.get(group_id)
    m = next((m for m in manifest["methods"] if m["id"] == args.method), None)
    if not g or not m:
        raise ValueError("Unknown method or comparison. Use methods or cohorts.")
    if not 1 <= args.limit <= 200 or args.offset < 0:
        raise ValueError("Use a nonnegative offset and a limit from 1 to 200")
    graph = _graph(project, g)
    bounds = _bounds(args, m)
    query = "" if args.command == "before" else " ".join(args.query.lower().split())
    request = {
        "group": group_id,
        "method": m,
        "query": query,
        "bounds": bounds,
        "limit": args.limit,
        "offset": args.offset,
        "reference": getattr(args, "reference", ""),
    }
    groups = [g]
    if group_id == "n1018-common":
        groups.extend(
            cohorts[k]
            for k in ("n1018-stress", "n1018-later", "n1018-later-stress")
            if k in cohorts
        )
    fingerprint, refs, cacheable = _dependencies(project, index, groups, files)
    path = project / INDEX_DIR / CACHE
    cache = _load_cache(path) if cacheable else {}
    key = _hash(request)
    saved = cache.get(key, {}).get("data", {})
    hit = not force and saved.get("fingerprint") == fingerprint
    if not hit:
        saved = _verify(project, files, groups, refs, m, request, bounds)
        saved["fingerprint"] = fingerprint
        if _dependencies(project, index, groups, files)[0] != fingerprint:
            raise ValueError("Evidence changed during verification")
        if cacheable:
            _save_cache(path, cache, key, saved)
    return {
        "group": board._compact(g),
        "basis": saved["basis"],
        "diagnostic_coverage": saved["coverage"],
        "diagnostic_evidence": [ARCHIVE + s for s in g.get("diagnostic_sources", [])],
        **(
            {
                "custom_reference": request["reference"],
                "reference_notice": "The browser uses the standard group reference.",
            }
            if request["reference"]
            else {}
        ),
        "method": m,
        "ties": TIES,
        "filters": bounds,
        "generated": manifest["generated"],
        "verification": {
            "status": "reused" if hit else "checked",
            "fingerprint": fingerprint,
            "verified_at": saved["verified_at"],
            "scope": saved["checks"],
            "graphify": graph,
            "cacheable": cacheable,
        },
        "matching": saved["matching"],
        "results": saved["results"],
        "risk_checks_first_result": saved["risk_checks_first_result"],
        "url": board.URL + "&" + urlencode({"cohort": g["id"], "method": m["id"]}),
    }

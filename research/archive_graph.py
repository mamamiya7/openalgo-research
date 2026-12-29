"""Offline projection of the current OpenAlgo archive into an existing Graphify graph.

The archive owns marked nodes, links, the collection index and report summaries.
No evidence or external URLs are opened. Only opt-in viewers are regenerated.
"""

import json
import os
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path, PureWindowsPath
from tempfile import NamedTemporaryFile
from urllib.parse import quote

from research import graph_collections, graph_lineage

ARCHIVE_LAYER = "openalgo-research-archive-v1"
_MARK = "_archive_projection"
_PREFIX = "oa_archive:"
_FILE = "oa_archive_file:"
_ROOT = "oa_archive_root"
_BOARD = "oa_lb:"
_BOARD_URL = "http://127.0.0.1:5000/scanner-research?view=leaderboard"
_URL = "http://127.0.0.1:5000/scanner-research?view=archive"
_TITLE = "OpenAlgo Research archive"
_GRAPH = "graph.json"
_SCOPE = "CURRENT_RUNTIME_SCOPE.json"
_REPORTS = ("GRAPH_REPORT.md", "GRAPH_HEALTH.md")
VIEW_MARK = b"<!-- openalgo-graphify-local-v1 -->"
_START = f"<!-- {ARCHIVE_LAYER} -->"
_END = f"<!-- end {ARCHIVE_LAYER} -->"


def _unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field in Graphify output")
    return obj


def _invalid_number(value):
    raise ValueError(f"Invalid JSON number in Graphify output: {value}")


def _read_object(raw):
    obj = json.loads(
        raw.decode("utf-8-sig"), object_pairs_hook=_unique_fields, parse_constant=_invalid_number
    )
    if not isinstance(obj, dict):
        raise ValueError("Graphify output must be a JSON object")
    return obj


def _encode(obj, *, pretty=False):
    return json.dumps(
        obj,
        ensure_ascii=False,
        allow_nan=False,
        indent=2 if pretty else None,
        separators=None if pretty else (",", ":"),
    ).encode("utf-8")


def _validate(graph):
    """Graphify's directed simple graph cannot express two links per ordered pair."""
    if (
        graph.get("directed") is not True
        or graph.get("multigraph") is not False
        or not isinstance(graph.get("graph", {}), dict)
        or not isinstance(graph.get("nodes"), list)
        or not isinstance(graph.get("links"), list)
    ):
        raise ValueError("Expected a directed Graphify graph with nodes and links")
    ids = set()
    for node in graph["nodes"]:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str) or not node["id"]:
            raise ValueError("Invalid Graphify node")
        if node["id"] in ids:
            raise ValueError("Duplicate Graphify node")
        if node.get(_MARK) == ARCHIVE_LAYER and not (
            node["id"] == _ROOT
            or node["id"].startswith((_PREFIX, _FILE, _BOARD, graph_lineage.PREFIX))
        ):
            raise ValueError("Invalid archive node ownership")
        ids.add(node["id"])
    pairs = set()
    for edge in graph["links"]:
        if not isinstance(edge, dict):
            raise ValueError("Invalid Graphify link")
        pair = edge.get("source"), edge.get("target")
        if not all(isinstance(i, str) and i in ids for i in pair):
            raise ValueError("Dangling Graphify link")
        if pair in pairs:
            raise ValueError("Duplicate directed Graphify link")
        pairs.add(pair)


def _paths(row):
    files = row.get("files", [])
    if not isinstance(files, list):
        raise ValueError("Expected project-relative archive files")
    for path in files:
        if (
            not isinstance(path, str)
            or not path
            or PureWindowsPath(path).anchor
            or ".." in PureWindowsPath(path).parts
        ):
            raise ValueError("Expected project-relative archive files")
    return sorted({path.replace("\\", "/") for path in files})


def _project(graph, records, board=None, *, collections=False):
    _validate(graph)
    old_nodes = {n["id"]: n for n in graph["nodes"] if n.get(_MARK) == ARCHIVE_LAYER}
    old_edges = {
        (e["source"], e["target"]): e for e in graph["links"] if e.get(_MARK) == ARCHIVE_LAYER
    }
    if any(source not in old_nodes for source, _ in old_edges):
        raise ValueError("Invalid archive link ownership")
    nodes = [n for n in graph["nodes"] if n.get(_MARK) != ARCHIVE_LAYER]
    edges = [e for e in graph["links"] if e.get(_MARK) != ARCHIVE_LAYER]
    evidence = defaultdict(list)
    communities = set()
    for node in nodes:
        if isinstance(node.get("community"), int):
            communities.add(node["community"])
        path = node.get("source_file")
        if isinstance(path, str) and path:
            evidence[path.replace("\\", "/")].append(node["id"])
    community = max(communities, default=-1) + 1
    common = {_MARK: ARCHIVE_LAYER, "_origin": "semantic"}
    metadata = {**common, "file_type": "document", "community": community, "community_name": _TITLE}
    rows = {}
    for row in records:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError("Missing archive ID")
        if row["id"] in rows:
            raise ValueError("Duplicate archive ID")
        rows[row["id"]] = row
    if rows:
        nodes.append(
            {
                **old_nodes.get(_ROOT, {}),
                **metadata,
                "id": _ROOT,
                "label": _TITLE,
                "norm_label": _TITLE.casefold(),
                "href": _URL,
                "source_file": "",
                "source_location": "Archive",
            }
        )
    by_relation = defaultdict(int)

    def link(source, target, relation, path, location):
        previous = old_edges.get((source, target), {})
        edges.append(
            {
                **{k: v for k, v in previous.items() if k not in ("lineage", "evidence")},
                **common,
                "source": source,
                "target": target,
                "relation": relation,
                "source_file": path,
                "source_location": location,
                "weight": 1.0,
                "confidence": "EXTRACTED",
                "confidence_score": 1.0,
            }
        )
        by_relation[relation] += 1

    # Many studies may cite the same ledger with hundreds of indexed entries.
    # Join through the source file when this needs fewer edges than all pairs.
    row_files = {identifier: _paths(row) for identifier, row in rows.items()}
    citations = Counter(path for files in row_files.values() for path in files)
    shared_files = {}
    for path, count in sorted(citations.items()):
        targets = evidence.get(path, ())
        if count * len(targets) <= count + len(targets):
            continue
        file_id = _FILE + quote(path, safe="")
        shared_files[path] = file_id
        label = f"Shared evidence · {path}"
        nodes.append(
            {
                **old_nodes.get(file_id, {}),
                **metadata,
                "id": file_id,
                "label": label,
                "norm_label": label.casefold(),
                "source_file": path,
                "source_location": "Archive evidence",
                "href": _URL,
            }
        )
        for target in sorted(targets):
            link(file_id, target, "indexes_evidence", path, "Archive evidence")

    for identifier, row in sorted(rows.items()):
        node_id = _PREFIX + identifier
        files = row_files[identifier]
        first = files[0] if files else ""
        related = row.get("related", [])
        if not isinstance(related, list) or not all(isinstance(x, str) for x in related):
            raise ValueError("Expected related archive IDs")
        fields = ("title", "family", "kind", "status", "key")
        # Retain the complete machine key in metadata without making every path
        # and hash a keyword on Graphify's substring-based search surface.
        terms = [str(row[k]) for k in ("title", "family", "kind", "status") if row.get(k)]
        label = " · ".join(dict.fromkeys(terms)) or row.get("key") or identifier
        notes = ("summary", "basis", "revisit")
        description = " ".join(str(row[k]) for k in notes if row.get(k))
        details = {k: row.get(k) for k in (*fields, *notes, "scope", "source", "updated_at")}
        nodes.append(
            {
                **old_nodes.get(node_id, {}),
                **metadata,
                "id": node_id,
                "label": label,
                "norm_label": label.casefold(),
                "description": description,
                "source_file": first,
                "source_location": identifier,
                "href": f"{_URL}&id={quote(identifier, safe='')}",
                "archive_id": identifier,
                "archive": {**details, "files": files, "related": sorted(set(related))},
            }
        )
        link(_ROOT, node_id, "contains_record", first, identifier)
        for target in sorted((set(related) & rows.keys()) - {identifier}):
            link(node_id, _PREFIX + target, "related_record", first, identifier)
        for path in files:
            if path in shared_files:
                link(node_id, shared_files[path], "cites_evidence", path, identifier)
            else:
                for target in sorted(evidence.get(path, ())):
                    link(node_id, target, "shared_evidence_file", path, identifier)

    if board and rows:

        def add(identifier, label, description, extra, **attrs):
            nodes.append(
                {
                    **metadata,
                    "id": _BOARD + identifier,
                    "label": label,
                    "norm_label": label.casefold(),
                    "description": description,
                    "source_location": "Strategy Leaderboard",
                    "source_file": "",
                    "href": _BOARD_URL + extra,
                    **attrs,
                }
            )

        add(
            "index",
            "Strategy Leaderboard",
            board["ties"],
            "",
            variants=board["variants"],
            covered=board["covered"],
        )
        link(_ROOT, _BOARD + "index", "has_leaderboard", "", "Leaderboard")
        for m in board["methods"]:
            key = "method:" + m["id"]
            add(
                key,
                f"{m['label']} · v{m['version']}",
                m["description"],
                "&method=" + quote(m["id"]),
                method=m,
            )
            link(_BOARD + "index", _BOARD + key, "uses_method", "", "Leaderboard")
            if m["id"] != m["metric"]:
                link(_BOARD + key, _BOARD + "method:" + m["metric"], "ranks_by", "", "Leaderboard")
            for r in records:
                if m in r.get("_methods", []):
                    link(_BOARD + key, _PREFIX + r["id"], "defined_in", "", "Leaderboard")
        for g in board["cohorts"]:
            key = "group:" + g["id"]
            extra = "&cohort=" + quote(g["id"])
            add(key, g["label"], g["description"], extra, metrics=g["metrics"], variants=g["count"])
            link(_BOARD + "index", _BOARD + key, "compares", "", "Leaderboard")
            for source in g["sources"]:
                link(_BOARD + key, _PREFIX + source, "derived_from", "", source)
            for source in set(g.get("diagnostic_sources", [])) - set(g["sources"]):
                link(_BOARD + key, _PREFIX + source, "validated_by", "", source)
            for metric in sorted(
                set(g["metrics"])
                & {
                    "oos_return_pct",
                    "validation_return_pct",
                    "later_return_pct",
                    "recovery_sessions",
                    "correlation",
                    "abs_correlation",
                }
            ):
                link(_BOARD + key, _BOARD + "method:" + metric, "measured_by", "", metric)
            for method, row in g.get("leaders", {}).items():
                winner = key + ":" + method
                add(
                    winner,
                    f"{g['label']} · {method} · {row['id']}",
                    row["name"],
                    extra + "&method=" + method,
                    metrics=row,
                )
                link(_BOARD + key, _BOARD + winner, "ranked_first", "", row["id"])
                link(_BOARD + winner, _BOARD + "method:" + method, "ranked_by", "", row["id"])
                link(_BOARD + winner, _PREFIX + row["source"], "derived_from", "", row["id"])

    # Join project documentation to generated records by stable keys. These edges
    # live on the replaceable layer so retired archive IDs never leave orphan links.
    if rows:
        ids = {n["id"] for n in nodes}
        pairs = {(edge["source"], edge["target"]) for edge in edges}
        notes = defaultdict(list)
        for key, record in rows.items():
            if (record.get("key") or "").startswith("note:"):
                notes[record["key"]].append(_PREFIX + key)
        for node in nodes:
            target = node.get("openalgo_topic")
            if not isinstance(target, str) or node.get(_MARK) == ARCHIVE_LAYER:
                continue
            source = {"archive": _ROOT, "leaderboard": _BOARD + "index"}.get(target)
            if target.startswith("record:") and target[7:] in rows:
                source = _PREFIX + target[7:]
            if len(notes.get(target, [])) == 1:
                source = notes[target][0]
            if source in ids and (source, node["id"]) not in pairs:
                link(
                    source,
                    node["id"],
                    "documented_by",
                    node["source_file"],
                    node.get("source_location", ""),
                )

    lineage = graph_lineage.project(rows, nodes, edges, metadata, link)
    # Never drop foreign links to a removed record, or overwrite unowned IDs.
    projected = {**graph, "nodes": nodes, "links": edges}
    _validate(projected)
    if rows:
        communities.add(community)
    stats = {
        "nodes": len(nodes),
        "edges": len(edges),
        "communities": len(communities),
        "records": len(rows),
        "lineage": lineage,
        "shared_files": len(shared_files),
        "evidence_links": sum(
            by_relation[k] for k in ("shared_evidence_file", "cites_evidence", "indexes_evidence")
        ),
        "related_links": by_relation["related_record"],
    }
    if board:
        stats.update(
            variants=board["variants"],
            covered=board["covered"],
            groups=len(board["cohorts"]),
            methods=len(board["methods"]),
        )
    # The index belongs to graph metadata. The source nodes and their technical
    # communities stay intact, including material maintained by other publishers.
    metadata = projected.get("graph", {})
    if collections or graph_collections.INDEX in metadata:
        index = graph_collections.build(nodes, edges)
        projected["graph"] = {**metadata, graph_collections.INDEX: index}
        stats["collections"] = {name: len(members) for name, members in index.items()}
    return projected, stats


def _report(raw, stats, current_viewer=False, software=None):
    text = raw.decode("utf-8")
    if _START in text or _END in text:
        if not text.startswith(_START) or text.count(_START) != 1 or text.count(_END) != 1:
            raise ValueError("Unexpected archive report markers")
        text = text.split(_END, 1)[1]
    else:
        text = "\n\n" + text
    overview = (
        f"{_START}\n# OpenAlgo Research archive\n\n"
        f"[Open archive]({_URL}) · [Query graph](graph.json)\n\n"
        f"{stats['nodes']:,} nodes, {stats['edges']:,} directed links and "
        f"{stats['communities']:,} communities. The archive includes "
        f"{stats['records']:,} records, {stats['related_links']:,} explicit relationships "
        f"and {stats['evidence_links']:,} shared evidence links. "
        "All link endpoints verified. Offline update with zero Graphify API tokens. "
        "The HTML viewer and earlier counts below describe the base snapshot.\n"
        f"{_END}"
    )
    if current_viewer:
        overview = overview.replace(
            "The HTML viewer and earlier counts below describe the base snapshot.",
            "[Browse the current graph](graph.html). Older sections retain their original counts.",
        )
    if "variants" in stats:
        overview = overview.replace(
            _END,
            f"\n[Strategy Leaderboard]({_BOARD_URL}) · {stats['variants']:,} result rows in {stats['groups']:,} groups · {stats['covered']:,} linked records · {stats['methods']:,} ranking methods.\n"
            + _END,
        )
    if stats.get("collections"):
        counts = " · ".join(f"{name} {count:,}" for name, count in stats["collections"].items())
        overview = overview.replace(_END, f"\n**All Knowledge** · {counts}\n" + _END)
    if stats.get("lineage"):
        info = stats["lineage"]
        overview = overview.replace(
            _END,
            f"\n**Research links** · {info.get('strategy', 0)} records with strategy references · "
            f"{info.get('strategy_set', 0)} with group scope only · "
            f"{info.get('supporting', 0)} supporting records · "
            f"{info.get('with_decision', 0)} with findings or decisions · "
            f"{info['warnings']} needing review.\n" + _END,
        )
    if software:
        overview = overview.replace(
            _END,
            "\n## Software and architecture\n\n"
            f"Last source update {software['updated_at']}. "
            f"{software['tracked']:,} watched files across the development and desktop roots. "
            f"{software['indexed']:,} files have entries from automatic updates. "
            "Search for Software architecture in the local viewer. Desktop paths start with "
            "`@desktop/`. Earlier snapshots below preserve their original counts. "
            "Local parsing used zero Graphify API tokens.\n" + _END,
        )
    return (overview + text).encode("utf-8")


def _read(path):
    if path.is_symlink() or path.is_junction():
        raise ValueError("Redirected Graphify file")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _publish(original, updates):
    """Stage on the same filesystem and check all inputs before atomic replacements."""
    with ExitStack() as cleanup:
        staged = {}
        for path, raw in updates.items():
            with NamedTemporaryFile(dir=path.parent, prefix=".archive-", delete=False) as stream:
                stage = Path(stream.name)
                cleanup.callback(stage.unlink, missing_ok=True)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
                staged[path] = stage
        for path, before in original.items():
            if _read(path) != before:
                raise RuntimeError(f"Concurrent Graphify change in {path.name}")
        for path, stage in staged.items():
            if _read(path) != original[path]:
                raise RuntimeError(f"Concurrent Graphify change in {path.name}")
            os.replace(stage, path)


def local_view(graph):
    """Create an offline snapshot without loading external scripts or interpreting saved text."""
    template = Path(__file__).with_name("graph_view.html").read_bytes()
    if not template.startswith(VIEW_MARK) or template.count(b"__GRAPH_DATA__") != 1:
        raise ValueError("Invalid graph viewer template")
    nodes = graph["nodes"]
    lookup = {node["id"]: i for i, node in enumerate(nodes)}
    index = graph.get("graph", {}).get(graph_collections.INDEX)
    if index is None:
        index = graph_collections.build(nodes, graph["links"])
    membership = graph_collections.memberships(index)
    fields = (
        "id",
        "label",
        "community_name",
        "source_file",
        "source_location",
        "description",
        "href",
    )
    data = {
        "collections": graph_collections.NAMES,
        "nodes": [
            [*(n.get(k) or "" for k in fields), membership[n["id"]], n.get("community")]
            for n in nodes
        ],
        "edges": [
            [
                lookup[e["source"]],
                lookup[e["target"]],
                e.get("relation", ""),
                e.get("confidence", ""),
            ]
            for e in sorted(
                graph["links"],
                key=lambda e: {"strategy": 0, "strategy_set": 0, "decision": 1, "source": 2}.get(
                    e.get("lineage"), 3
                ),
            )
        ],
    }
    # Even a literal closing script tag inside a study must stay inert.
    return template.replace(b"__GRAPH_DATA__", _encode(data).replace(b"<", b"\\u003c"))


def update_graph(graph_dir: Path, records: list[dict], board=None, *, software=None) -> dict:
    """Refresh the owned layer from *all* archive rows. Never create a new graph."""
    graph_dir = Path(graph_dir)
    if graph_dir.is_symlink() or graph_dir.is_junction():
        raise ValueError("Pass the resolved private graph directory")
    path = graph_dir / _GRAPH
    raw = _read(path)
    html = "base-only" if (graph_dir / "graph.html").is_file() else "missing"
    if raw is None:
        return {
            "status": "missing",
            "nodes": 0,
            "edges": 0,
            "communities": 0,
            "records": 0,
            "shared_files": 0,
            "evidence_links": 0,
            "related_links": 0,
            "html": html,
        }
    original = {path: raw}
    graph = _read_object(raw)
    scope_file = graph_dir / _SCOPE
    scope_raw = original[scope_file] = _read(scope_file)
    scope = _read_object(scope_raw) if scope_raw is not None else {}
    base = graph
    if software is not None:
        base, scope = software(graph, scope)
    updates = {}
    viewer = graph_dir / "graph.html"
    managed = False
    if html == "base-only" and not viewer.is_symlink() and not viewer.is_junction():
        with viewer.open("rb") as stream:
            managed = stream.read(len(VIEW_MARK)) == VIEW_MARK
    projected, stats = _project(base, records, board, collections=managed)
    if managed:
        original[viewer] = _read(viewer)
        new_view = local_view(projected)
        if original[viewer] != new_view:
            updates[viewer] = new_view
        html = "current"
    if graph != projected:
        updates[path] = _encode(projected)
    if scope_raw is not None:
        current = {
            **scope,
            "nodes": stats["nodes"],
            "edges": stats["edges"],
            ARCHIVE_LAYER: {**stats, "url": _URL, "html": html},
        }
        if software is not None or current != scope:
            updates[scope_file] = _encode(current, pretty=True)
    for name in _REPORTS:
        report = graph_dir / name
        before = original[report] = _read(report)
        after = _report(
            before or b"",
            stats,
            current_viewer=html == "current",
            software=scope.get("software_updates"),
        )
        if before != after:
            updates[report] = after
    if updates:
        _publish(original, updates)
    return {**stats, "html": html, "status": "updated" if updates else "unchanged"}

"""Incremental, private Graphify maintenance shared by all chats and the desktop timer.

Separate discovery from publication. Never hold the archive writer lock while
walking the source trees or waiting for a parser. Advance the private inventory
only after the corresponding graph, view and reports have been published.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import time
from datetime import datetime
from pathlib import Path

from research import archive_graph as graph
from services.research_archive_files import INDEX_DIR
from tools import research_archive_runtime as runtime
from tools import strategy_leaderboard

LAYER = "openalgo-software-v1"
MARK = "_software_projection"
DESKTOP = "@desktop/"
STATE = "software-index.json"
HEALTH = "software-health.json"
LIMIT = 48
MAX_BYTES = 2 * 1024**2
ROOTS = frozenset(
    "blueprints broker database docs events examples extensions frontend install mcp mcp_connectors "
    "openscript_host portfolio research restx_api sandbox scripts services sip strategies subscribers "
    "test tests tools upgrade utils websocket_proxy".split()
)
EXCLUDE = frozenset(
    "node_modules dist build coverage cache __pycache__ venv env vendor generated graphify-out "
    "keys credentials secrets logs log tmp data db backups artifacts reports fixtures snapshots".split()
)
SUFFIXES = frozenset(
    ".py .ts .tsx .jsx .js .mjs .cjs .css .scss .md .rst .mmd .puml .sql .toml .ps1 .sh "
    ".pine .yaml .yml .html .vue .svelte .go .rs".split()
)
PRIVATE = re.compile(
    r"(?i)(^|[._-])(secret[s]?|credentials?|tokens?|api[_-]?keys?|passwords?|private|"
    r"settings|config|local|production|backup|bundle|min|lock|generated|secrets?)([._-]|$)"
)
CLOUD_ONLY = 0x1000 | 0x40000 | 0x400000
HOME = "oa_software:home"


def _safe(info):
    # Allow nonredirecting OneDrive metadata, never symlinks, junctions or placeholders.
    return not (
        getattr(info, "st_reparse_tag", 0) & 0x20000000
        or getattr(info, "st_file_attributes", 0) & CLOUD_ONLY
        or stat.S_ISLNK(info.st_mode)
    )


def _walk(root, relative=Path()):
    with os.scandir(root / relative) as entries:
        for item in entries:
            name = item.name.casefold()
            if name.startswith(".") or name in EXCLUDE:
                continue
            rel = relative / item.name
            info = item.stat(follow_symlinks=False)
            if not _safe(info):
                continue
            if stat.S_ISDIR(info.st_mode):
                if not relative.parts and name not in ROOTS:
                    continue
                yield from _walk(root, rel)
            elif (
                stat.S_ISREG(info.st_mode)
                and rel.suffix.lower() in SUFFIXES
                and not PRIVATE.search(name)
                and info.st_size <= MAX_BYTES
            ):
                yield rel.as_posix(), info


def _inputs(root, desktop):
    yield from _walk(root)
    if desktop:
        return
    # Only research code and documentation in study folders with a saved note.
    for rel in (Path("workspace/backtests"), Path(".agent-native/experiments")):
        folder = root / rel
        if not folder.is_dir() or not _safe(folder.parent.lstat()) or not _safe(folder.lstat()):
            continue
        if rel.parts[0] == "workspace":
            yield from _walk(root, rel)
        else:
            for child in folder.iterdir():
                if (
                    _safe(child.lstat())
                    and child.is_dir()
                    and (child / "research-note.json").is_file()
                ):
                    for path, info in _walk(root, child.relative_to(root)):
                        if Path(path).suffix in {".py", ".js", ".cjs", ".pine", ".md"}:
                            yield path, info


def _digest(path):
    # Re-check the selected entry before opening it, even after metadata discovery.
    if not _safe(path.lstat()):
        raise RuntimeError("Source redirected or became cloud-only")
    with path.open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise RuntimeError("Source changed during discovery")
    return hashlib.sha256(data).hexdigest()


def _scan(roots, old, scope, now, scheduled):
    previous = old.get("files", {})
    first = not old
    cutoff = datetime.fromisoformat(scope["project_update"]["built_at"]).timestamp()
    daily = now - old.get("verified", 0) >= 86400
    files, changes, waiting = {}, [], []
    for prefix, root in roots.items():
        for rel, info in _inputs(root, bool(prefix)):
            key = prefix + rel
            prior = previous.get(key)
            stamp = [info.st_mtime_ns, info.st_size]
            if not daily and prior and prior[:2] == stamp:
                files[key] = prior
                continue
            digest = _digest(root / rel)
            files[key] = [*stamp, digest]
            if prior and prior[2] == digest:
                continue
            if first:
                known = scope["source_sha256"].get(key)
                if known == digest or (not known and info.st_mtime < cutoff):
                    continue
            if scheduled and 0 <= now - info.st_mtime < 20:
                waiting.append(key)
            else:
                changes.append(key)
    removed = set(previous) - files.keys()
    # A watched file might have become a cloud placeholder, oversized or redirected.
    # Don't treat inaccessible files as deletions or let one stop other changes.
    for key in list(removed):
        prefix = DESKTOP if key.startswith(DESKTOP) else ""
        if os.path.lexists(roots[prefix] / key.removeprefix(prefix)):
            files[key] = previous[key]
            removed.remove(key)
            waiting.append(key)
    if first:
        removed.update(
            k
            for k in scope["source_sha256"]
            if k not in files and k.split("/")[0] in ROOTS and not (roots[""] / k).exists()
        )
    return files, sorted(set(changes) | removed), waiting, daily


def _parse(python, root, paths):
    """Graphify runs headless with a timeout and no import path from the source tree."""
    command = [
        str(python),
        "-I",
        "-B",
        "-X",
        "utf8",
        str(Path(__file__).with_name("graphify_software_parse.py")),
    ]
    proc = subprocess.run(
        command,
        cwd=root,
        input=json.dumps(paths),
        capture_output=True,
        encoding="utf-8",
        timeout=35,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    result = json.loads(proc.stdout)
    if set(result) != set(paths):
        raise RuntimeError("Incomplete Graphify extraction")
    return result


def _edge(a, b, relation, path, location="L1", confidence="EXTRACTED"):
    return {
        "source": a,
        "target": b,
        "relation": relation,
        "source_file": path,
        "source_location": location,
        "weight": 1.0,
        "confidence": confidence,
        "confidence_score": 1.0 if confidence == "EXTRACTED" else 0.8,
        "_origin": "ast",
        MARK: LAYER,
    }


def _group(path):
    if path.startswith(DESKTOP):
        return "Desktop source"
    if path.endswith((".md", ".mmd", ".rst", ".puml")):
        return "Architecture documents"
    return "Development source"


def _merge(base, scope, changes, files, parsed, updated):
    """Replace only owned structural entries for these files. Preserve curated history."""
    graph._validate(base)
    old = {n["id"]: n for n in base["nodes"]}

    def revised(item):
        return item.get("source_file") in changes and (
            item.get(MARK) == LAYER or (item.get("_origin") == "ast" and not item.get(graph._MARK))
        )

    nodes = {k: n for k, n in old.items() if not revised(n)}
    communities = {
        n["community_name"]: n["community"] for n in old.values() if n.get(MARK) == LAYER
    }
    next_id = max((n.get("community", -1) for n in nodes.values()), default=-1) + 1
    candidates = []

    def node(key, label, path, loc="L1", description="", kind="code", **attributes):
        category = _group(path) if path else "Software architecture"
        if category not in communities:
            communities[category] = next_id + len(communities)
        if key in nodes:
            if nodes[key].get("source_file") != path or nodes[key].get(MARK) != LAYER:
                raise ValueError("Conflicting software graph ID")
            return
        nodes[key] = {
            "id": key,
            "label": label,
            "norm_label": label.casefold(),
            "file_type": kind,
            "community": communities[category],
            "community_name": category,
            "_origin": "ast",
            "source_file": path,
            "source_location": loc,
            "description": description,
            MARK: LAYER,
            **attributes,
        }

    node(
        HOME,
        "Software architecture · OpenAlgo changes",
        "",
        kind="document",
        description="Saved code, documentation and design changes. @desktop/ identifies installation files. Source edits do not establish deployment or activation.",
    )
    if "oa_work:overview" in nodes:
        candidates.append(_edge("oa_work:overview", HOME, "indexes", ""))
    for path, item in sorted(parsed.items()):
        prefix = "desktop:" if path.startswith(DESKTOP) else ""
        module = item.get("module", "oa_source:" + path)
        root = prefix + module
        if root in nodes or (root in old and old[root].get("source_file") != path):
            root = "oa_source:" + path
        aliases = {module: root}
        group = (
            path.removeprefix(DESKTOP).split("/")[0]
            if "/" in path.removeprefix(DESKTOP)
            else "root"
        )
        area = "oa_area:" + prefix + group
        node(area, ("Desktop · " if prefix else "Development · ") + group, "", kind="document")
        candidates.extend([_edge(HOME, area, "includes", ""), _edge(area, root, "contains", path)])
        node(
            root,
            Path(path).name,
            path,
            description="Saved source · " + path,
            software_file=True,
            kind="code" if "module" in item else "document",
            source_sha256=files[path][2],
        )
        curated = "oa_work:file:" + path
        if curated in nodes:
            candidates.append(_edge(curated, root, "current_structure", path))
        for key, label, loc in item.get("symbols", []):
            # Graphify flattens both module names and symbol names. Keep existing
            # identifiers for incoming references but namespace newly seen symbols.
            prior = old.get(prefix + key, {})
            identifier = (
                prefix + key
                if prior.get("source_file") == path and prefix + key not in nodes
                else "oa_symbol:" + path + ":" + key
            )
            aliases[key] = identifier
            node(identifier, label, path, loc)
        for a, b, relation, loc, confidence in item.get("links", []):
            candidates.append(
                _edge(
                    aliases.get(a, prefix + a),
                    aliases.get(b, prefix + b),
                    relation,
                    path,
                    loc,
                    confidence,
                )
            )
        for section in item.get("sections", []):
            loc = section["location"]
            key = root + ":" + loc
            node(key, section["label"], path, loc, section["description"], kind="document")
            candidates.append(_edge(root, key, "contains", path, loc))

    # Re-resolve local references on every delta, including when a target is renamed.
    roots = {n["source_file"]: k for k, n in nodes.items() if n.get("software_file")}
    for k, n in nodes.items():
        if (
            n.get("_origin") == "ast"
            and n.get("source_file")
            and n["label"] == Path(n["source_file"]).name
        ):
            roots.setdefault(n["source_file"], k)
    for key, n in nodes.items():
        path = n.get("source_file", "")
        if n.get(MARK) != LAYER or not path.endswith(".md") or n.get("software_file"):
            continue
        prefix = DESKTOP if path.startswith(DESKTOP) else ""
        for name in re.findall(r"`([\w./-]+)`|\]\(([\w./-]+)(?:#[^)]*)?\)", n["description"]):
            ref = name[0] or name[1]
            local = os.path.normpath(str(Path(path).parent / ref)).replace(chr(92), "/")
            target = roots.get(prefix + ref) or roots.get(local)
            if target and path != nodes[target]["source_file"]:
                candidates.append(_edge(key, target, "references", path, n["source_location"]))
    edges = {}
    for e in base["links"]:
        if revised(e) or (e.get(MARK) == LAYER and e.get("relation") == "references"):
            continue
        pair = e["source"], e["target"]
        missing = [k for k in pair if k not in nodes]
        if missing:
            if e.get(graph._MARK) or e.get(MARK) or e.get("_origin") == "ast":
                continue
            # A curated decision explicitly cites this symbol. Retain a historical
            # pointer without presenting the symbol as a current implementation.
            for k in missing:
                nodes[k] = {
                    **old[k],
                    MARK: LAYER,
                    "historical": True,
                    "software_file": False,
                    "label": "Historical · " + old[k]["label"],
                    "description": "Referenced by a prior decision. No longer in this source.",
                }
        edges[pair] = e
    for e in candidates:
        a, b = e["source"], e["target"]
        if a != b and a in nodes and b in nodes and not nodes[b].get("historical"):
            edges.setdefault((a, b), e)
    empty = {k for k in nodes if k.startswith("oa_area:") and nodes[k].get(MARK) == LAYER}
    empty.difference_update(a for a, b in edges)
    for k in empty:
        nodes.pop(k)
        edges.pop((HOME, k), None)
    merged = {**base, "nodes": list(nodes.values()), "links": list(edges.values())}
    graph._validate(merged)
    hashes = dict(scope["source_sha256"])
    for path in changes:
        if path.startswith(DESKTOP):
            continue
        if path in files:
            hashes[path] = files[path][2]
        else:
            hashes.pop(path, None)
    summary = {
        "updated_at": updated,
        "tracked": len(files),
        "indexed": sum(1 for n in nodes.values() if n.get("software_file")),
        "changed": sorted(parsed),
        "removed": sorted(changes - parsed.keys()),
    }
    return merged, {
        **scope,
        "files": len(hashes),
        "source_sha256": hashes,
        "software_updates": summary,
    }


def _run(project, index, folder, scheduled):
    scope = graph._read_object(graph._read(folder / graph._SCOPE))
    # The checked desktop binding is the only source permitted outside the project.
    roots = {"": project}
    with runtime.sources(project, index) as (source, _, only):
        if not only:
            roots[DESKTOP] = source.installation
    state_path = folder / STATE
    raw = graph._read(state_path)
    old = graph._read_object(raw) if raw is not None else {}
    if old and old.get("roots") != {p: str(v) for p, v in roots.items()}:
        raise ValueError("Software source binding changed")
    now = time.time()
    files, changes, waiting, daily = _scan(roots, old, scope, now, scheduled)
    previous = old.get("files", {})
    # A persistently malformed file should not starve the rest of the queue.
    retry = set(old.get("retry", []))
    changes.sort(key=lambda k: k in retry)
    deferred = waiting + changes[LIMIT:]
    changes = set(changes[:LIMIT])
    parsed, errors = {}, {}
    if changes:
        python = Path((folder / ".graphify_python").read_text("utf-8").strip())
        expected = Path.home() / "AppData/Roaming/uv/tools/graphifyy/Scripts/python.exe"
        if python.resolve() != expected.resolve() or not python.is_file():
            raise ValueError("Check the Graphify interpreter")
        for prefix, root in roots.items():
            paths = sorted(
                p.removeprefix(prefix)
                for p in changes
                if p in files and p.startswith(DESKTOP) == bool(prefix)
            )
            if not paths:
                continue
            for p, item in _parse(python, root, paths).items():
                if "error" in item:
                    errors[prefix + p] = item["error"]
                else:
                    parsed[prefix + p] = item
    changes -= errors.keys()
    # Leave each unprocessed entry at its last published fingerprint so it retries.
    for key in [*deferred, *errors]:
        if key in previous:
            files[key] = previous[key]
        else:
            files.pop(key, None)
    updated = datetime.now().astimezone().isoformat(timespec="seconds")
    result = {
        "status": "unchanged",
        "tracked": len(files),
        "updated": len(parsed),
        "removed": len(changes - parsed.keys()),
        "pending": len(deferred),
        "errors": errors,
    }
    if changes:

        def apply(base, current):
            for key in changes:
                prefix = DESKTOP if key.startswith(DESKTOP) else ""
                root = roots[prefix]
                path = root / key.removeprefix(prefix)
                if not path.resolve().is_relative_to(root):
                    raise ValueError("Source escaped monitored root")
                if key in files:
                    if _digest(path) != files[key][2]:
                        raise RuntimeError("Source changed during extraction")
                elif path.exists():
                    raise RuntimeError("Removed source reappeared")
            return _merge(base, current, changes, files, parsed, updated)

        with runtime.publishing(project / INDEX_DIR, timeout=15 if scheduled else 45):
            with runtime.sources(project, index) as (source, owner, only):
                if getattr(source, "installation", None) != roots.get(DESKTOP):
                    raise RuntimeError("Desktop changed during extraction")
                records = runtime._records(source, owner, only)
                runtime.native_sources(source, owner, records)
                runtime.report_findings(project, records)
                board = (
                    strategy_leaderboard.load(project, index)[0]
                    if getattr(source, "leaderboard", False)
                    else None
                )
            info = graph.update_graph(folder, records, board, software=apply)
            if info["status"] not in ("updated", "unchanged"):
                raise RuntimeError("Missing Graphify graph")
            result.update(
                status="updated", nodes=info["nodes"], edges=info["edges"], records=info["records"]
            )
    state = {
        "version": 1,
        "retry": sorted(errors),
        "roots": {p: str(v) for p, v in roots.items()},
        "files": files,
        "verified": now if daily else old.get("verified", 0),
        "published": updated if changes else old.get("published"),
    }
    if old != state:
        graph._publish({state_path: raw}, {state_path: graph._encode(state)})
    if errors:
        result["status"] = "incomplete"
    elif deferred:
        result["status"] = "pending"
    return {**result, "published": state["published"]}


def _locked_refresh(project, index, *, scheduled):
    """No browser, broker, running strategy or active application process is required."""
    folder = runtime.graph_root(project)
    if not (folder / graph._SCOPE).is_file() or not (folder / ".graphify_python").is_file():
        if scheduled and not (folder / STATE).exists():
            return {"status": "not configured"}
        raise ValueError("Missing project Graphify files")
    with runtime.publishing(folder, timeout=10 if scheduled else 45):
        try:
            result = _run(project, index, folder, scheduled)
        except runtime.PublisherBusy:
            # The published inventory is still intact. The next scan picks up
            # every pending edit, including edits made while the writer was busy.
            result = {
                "status": "pending",
                "reason": "Archive writer busy. Automatic retry on next check.",
            }
        except Exception as error:
            runtime._write(
                folder / HEALTH,
                {"time": time.time(), "status": "error", "reason": type(error).__name__},
            )
            raise
        runtime._write(folder / HEALTH, {"time": time.time(), **result})
        return result


def refresh(project, index, *, scheduled=False):
    """Coalesce overlapping refreshes without overwriting the active writer's health."""
    try:
        return _locked_refresh(project, index, scheduled=scheduled)
    except runtime.PublisherBusy:
        return {
            "status": "pending",
            "reason": "Software writer busy. Automatic retry on next check.",
        }

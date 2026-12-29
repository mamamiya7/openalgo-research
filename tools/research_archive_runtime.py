"""Private archive maintenance for the CLI. Never imports the application or starts a job."""

from __future__ import annotations

import json
import os
import re
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import column, select, table
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from database.engine_factory import create_db_engine
from database.research_db import ResearchArchiveEntry as Entry
from database.research_db import ResearchExperiment
from research.archive_import import inventory
from research.graph_lineage import VERSION as LINEAGE_VERSION
from services import research_archive as archive
from services.research_archive_files import INDEX_DIR, LOCAL, canonical, digest, sync
from tools.archive_lineage import native_sources, report_findings

STATE = "refresh-state.json"
SETTINGS = "automation.json"
MAX_RECORDS = 25000


class PublisherBusy(TimeoutError):
    """Another local writer still owns the publication lock."""


def _read(path, limit=262144):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f"{path.name} is too large")
    return raw


def _write(path, obj):
    pending = path.with_suffix(".pending")
    if pending.is_symlink() or path.is_symlink():
        raise ValueError("Unexpected archive metadata path")
    pending.write_text(canonical(obj) + "\n", encoding="utf-8")
    os.replace(pending, path)


@contextmanager
def publishing(root, timeout=60):
    """One local writer across chats and scheduled checks. The OS releases a dead writer."""
    with (root / "refresh.lock").open("a+b") as lock:
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            def acquire():
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

        limit = time.monotonic() + timeout
        while True:
            try:
                acquire()
                break
            except OSError:
                if time.monotonic() >= limit:
                    raise PublisherBusy("Another research refresh is active") from None
                time.sleep(0.25)
        yield


def _readonly(stack, path):
    if not path.is_file() or path.resolve() != path:
        raise ValueError("The configured research database is unavailable")
    engine = create_db_engine("sqlite:///" + path.as_uri() + "?mode=ro&uri=true")
    stack.callback(engine.dispose)
    return sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def sources(project, index):
    """Use only the pinned installation and username. All account connections are read-only."""
    index.archive_root = project
    index.archive_owner = LOCAL
    cfg = project / INDEX_DIR / SETTINGS
    if not cfg.exists():
        state = project / INDEX_DIR / STATE
        if state.exists() and json.loads(_read(state, 8 * 1024**2)).get("mounted"):
            raise ValueError("Desktop connection settings are missing")
        yield index, LOCAL, "local"
        return
    settings = json.loads(_read(cfg, 8192))
    installation = Path(settings["installation"])
    if not installation.is_absolute() or installation.resolve() != installation:
        raise ValueError("Check the private installation path")
    binding = _read(installation / ".agent-native" / "research-archive.json", 8192)
    if digest(binding) != settings["binding_sha256"]:
        raise ValueError("Desktop archive binding changed. Check the installation and account.")
    mount = json.loads(binding)
    owner = mount["owner"]
    if not owner or Path(mount["root"]).resolve() != project.resolve():
        raise ValueError("The desktop archive is bound to another project")
    # The model module creates an unused default engine on import. This offline
    # process supplies explicit read-only factories for all queries.
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
    with ExitStack() as stack:
        sessions = _readonly(stack, installation / "research_data/research.db")
        options = _readonly(stack, installation / "db/openalgo.db")
        account = table("users", column("username"))
        with options() as db:
            if db.scalar(select(account.c.username).where(account.c.username == owner)) != owner:
                raise ValueError("The bound OpenAlgo account is unavailable")
        store = SimpleNamespace(
            installation=installation,
            leaderboard=settings.get("leaderboard") is True,
            sessions=sessions,
            archive_options=True,
            archive_options_sessions=options,
            archive_owner=owner,
            archive_root=project,
        )
        yield store, owner, ""


def _records(store, owner, only):
    """Export titles and evidence references, never trading configurations or account keys."""
    result = []
    for source in (only,) if only else archive.SOURCES:
        with archive._session(store, owner, source) as db:
            if source in ("portfolio", "local"):
                entries = db.scalars(
                    select(Entry)
                    .where(
                        Entry.current.is_(True),
                        Entry.owner == (LOCAL if source == "local" else owner),
                        Entry.source == source,
                    )
                    .order_by(Entry.id)
                    .limit(MAX_RECORDS + 1)
                ).all()
                by_key = {r.key: source + "_" + r.id for r in entries}
                for entry in entries:
                    data = json.loads(entry.detail)
                    related = [by_key.get(k, k) for k in data.get("related", [])]
                    related.extend(m["id"] for m in data.get("prior", {}).get("matches", []))
                    result.append(
                        dict(
                            archive._summary(entry, source),
                            key=entry.key,
                            basis=data.get("basis", ""),
                            revisit=data.get("revisit", ""),
                            related=related,
                            files=[f["path"] for f in data.get("files", [])],
                            _refs=data.get("files", []),
                            _methods=data.get("methods", []),
                            **(
                                {"_strategy_ids": data["strategy_ids"]}
                                if data.get("strategy_ids")
                                else {}
                            ),
                        )
                    )
            else:
                query = archive._query(owner, source).subquery()
                fields = [query.c[k] for k in archive.FIELDS]
                if source == "research":
                    fields.append(ResearchExperiment.parent_job_id)
                page = select(*fields)
                if source == "research":
                    page = page.select_from(query).outerjoin(
                        ResearchExperiment, ResearchExperiment.job_id == query.c.id
                    )
                for row in db.execute(page.order_by(query.c.id).limit(MAX_RECORDS + 1)):
                    parent = getattr(row, "parent_job_id", None)
                    if source == "research" and row.id.startswith("mc-"):
                        parent = row.id[3:]
                    result.append(
                        dict(
                            archive._summary(row, source),
                            basis="",
                            revisit="",
                            files=[],
                            related=["research_" + parent] if parent else [],
                        )
                    )
            if len(result) > MAX_RECORDS:
                raise ValueError("Archive projection exceeds the record limit")
    valid = {r["id"] for r in result}
    if len(valid) != len(result):
        raise ValueError("Duplicate record ID in archive")
    for record in result:
        record["related"] = sorted(set(record["related"]) & valid - {record["id"]})
    return result


def _signature(project, paths):
    items = []
    for rel in paths:
        info = (project / rel).stat()
        items.append([rel, info.st_size, info.st_mtime_ns])
    return digest(canonical(items).encode()), max((i[2] for i in items), default=0) / 1e9


def _note(project, index, path):
    data = json.loads(_read(path).decode("utf-8-sig"))
    receipt = sync(index, project, note=data)
    saved = archive.detail(index, LOCAL, receipt["record_id"])
    receipt["verified"] = {
        "title": saved["title"],
        "status": saved["status"],
        "files": [item["state"] for item in saved["files"]],
    }
    return receipt


def graph_root(project):
    link = project / "graphify-out"
    path = link.resolve()
    if not path.is_relative_to(project.resolve()):
        raise ValueError("Graphify output is outside this project")
    return path


def _project_graph(project, records, state, force, board):
    from research.archive_graph import update_graph

    folder = graph_root(project)
    graph = folder / "graph.json"
    if not graph.is_file():
        return {"status": "missing"}
    checksum = digest(
        canonical([LINEAGE_VERSION, records, board["generated"] if board else None]).encode()
    )
    previous = state.get("graph", {})
    if (
        not force
        and previous.get("digest") == checksum
        and previous.get("modified") == graph.stat().st_mtime_ns
    ):
        return {
            "status": "unchanged",
            "records": len(records),
            "lineage": previous.get("lineage", {}),
        }
    report_findings(project, records)
    info = update_graph(folder, records, board)
    state["graph"] = {
        "digest": checksum,
        "modified": graph.stat().st_mtime_ns,
        "lineage": info.get("lineage", {}),
    }
    return info


def refresh(project, index, *, explicit=None, scheduled=False, full=False):
    """Reconcile stable evidence at research boundaries and after unattended output."""
    root = project / INDEX_DIR
    state_path = root / STATE
    state = json.loads(_read(state_path, 8 * 1024**2)) if state_path.exists() else {}
    now = time.time()
    files, notes = inventory(project)
    signature, newest = _signature(project, files + notes)
    if scheduled and 0 <= now - newest < 20:
        return {"sync": {"status": "waiting for files to settle"}}
    result = {}
    full = full or now - state.get("verified", 0) > 86400 or not state
    if full or signature != state.get("signature"):
        report = sync(index, project)
        result["sync"] = report
        if not report["discovered"]:
            report["warning"] = "No study files found. Existing entries were retained."
        if report["unavailable"]:
            state.pop("signature", None)
        else:
            state.update(signature=signature, verified=now, discovered=report["discovered"])
    else:
        result["sync"] = {"status": "unchanged", "discovered": state.get("discovered", 0)}

    fingerprints = state.get("notes", {})
    if fingerprints and full:
        # Recreate a rebuilt catalog, but don't silently attach new file contents
        # to an unchanged conclusion in an existing one.
        with index.sessions() as db:
            saved = db.scalar(
                select(Entry.id)
                .where(Entry.owner == LOCAL, Entry.key.startswith("note:"), Entry.current.is_(True))
                .limit(1)
            )
        if not saved:
            fingerprints = {}
    changed = {}
    issues = []
    manual = explicit.resolve() if explicit else None
    for rel in notes:
        path = project / rel
        try:
            fingerprint = digest(_read(path))
            if manual == path.resolve() or fingerprints.get(rel) != fingerprint:
                receipt = _note(project, index, path)
                if receipt["unavailable"]:
                    issues.append(rel)
                else:
                    changed[rel] = fingerprint
                if manual == path.resolve():
                    result["note"] = receipt
        except (ValueError, TypeError, KeyError, AttributeError, OSError):
            if manual == path.resolve():
                raise
            issues.append(rel)
    if manual and "note" not in result:
        result["note"] = _note(project, index, manual)
    if changed:
        result["notes_checked"] = len(changed)
    state["notes"] = {**fingerprints, **changed}
    if issues:
        result["notes_needing_review"] = issues
    try:
        with sources(project, index) as (store, owner, only):
            if not only:
                state["mounted"] = True
            records = _records(store, owner, only)
            board = None
            if getattr(store, "leaderboard", False):
                from tools.strategy_leaderboard import publish

                result["leaderboard"] = {"status": "unavailable"}
                board, result["leaderboard"] = publish(project, index, store, owner, records, full)
            native_sources(store, owner, records)
            result["graph"] = _project_graph(project, records, state, full, board)
    except (ImportError, OSError, RuntimeError, ValueError, LookupError, SQLAlchemyError) as error:
        result["graph"] = {"status": "unavailable", "reason": type(error).__name__}
    state["checked"] = now
    state["status"] = (
        "incomplete"
        if (
            issues
            or result["sync"].get("unavailable")
            or result["graph"]["status"] not in {"updated", "unchanged"}
        )
        else "ok"
    )
    _write(state_path, state)
    return result


def _paths(graph, record_ids, query=""):
    """Read saved edges, never infer a decision from nearby text or a common parent."""
    from collections import defaultdict

    from research import graph_collections as groups
    from research.graph_lineage import ARCHIVE

    if not record_ids:
        return []
    nodes = {n["id"]: n for n in graph["nodes"]}
    index = graph.get("graph", {}).get(groups.INDEX) or groups.build(graph["nodes"], graph["links"])
    membership = groups.memberships(index)
    outgoing = defaultdict(list)
    incoming = defaultdict(list)
    for edge in graph["links"]:
        if (
            edge.get("lineage")
            and edge.get("_archive_projection")
            and edge.get("confidence") == "EXTRACTED"
        ):
            outgoing[edge["source"]].append(edge)
            if edge["lineage"] == "source":
                incoming[edge["target"]].append(edge)
    words = set(re.findall(r"\w+", query.casefold()))

    def score(edge):
        label = nodes[edge["target"]]["label"].casefold()
        return (-sum(w in label for w in words), edge["target"])

    def describe(edge, *, reverse=False):
        target = edge["source" if reverse else "target"]
        node = nodes[target]
        return {
            "node": target,
            "collection": membership.get(target),
            "label": node["label"][:220],
            "relation": edge["relation"],
            "confidence": edge["confidence"],
            "evidence": edge["evidence"],
            "source_file": node.get("source_file"),
            "source_location": node.get("source_location"),
            **(
                {"excerpt": node.get("description", "")[:350]}
                if edge["lineage"] in {"decision", "context"}
                else {}
            ),
        }

    paths = []
    for record_id in record_ids:
        key = ARCHIVE + record_id
        if key not in nodes or not nodes[key].get("lineage"):
            continue
        node = nodes[key]
        route = {
            "node": key,
            "collection": membership[key],
            "label": node["label"][:220],
            **node["lineage"],
        }
        links = sorted(outgoing[key], key=score)
        route["strategies"] = [
            dict(describe(e), scope=e["lineage"])
            for e in links
            if e["lineage"] in ("strategy", "strategy_set")
        ]
        direct = [e for e in links if e["lineage"] == "decision"]
        route["findings"] = [describe(e) for e in direct[:4]]
        if not direct and membership[key] == groups.DECISIONS:
            route["finding_in_record"] = node.get("description", "")[:350]
        # Findings on the containing study are context, not verdicts on each variant.
        if not route["decisions"]:
            context = {e["target"]: e for e in links if e["lineage"] == "context"}
            for e in links:
                if e["lineage"] == "source":
                    for other in outgoing[e["target"]]:
                        if other["lineage"] in {"decision", "context"}:
                            context[other["target"]] = other
            if context:
                route["study_context_only"] = [
                    dict(describe(e), via=e["source"])
                    for e in sorted(context.values(), key=score)[:2]
                ]
        checks = [e for e in incoming[key] if membership.get(e["source"]) == groups.RISK]
        if checks:
            route["risk_records"] = len(checks)
            route["risk_examples"] = [describe(e, reverse=True) for e in checks[:2]]
        paths.append(route)
    return paths


def graph_connections(project, record_id):
    """Return verified archive neighbors directly from the saved Graphify projection."""
    graph = json.loads(_read(graph_root(project) / "graph.json", 64 * 1024**2))
    key = "oa_archive:" + record_id
    labels = {n["id"]: n.get("label", "") for n in graph["nodes"] if n.get("_archive_projection")}
    if key not in labels:
        raise ValueError("No current Graphify node for this record")
    links = []
    for e in graph["links"]:
        if e["source"] == key:
            peer, direction = e["target"], "out"
        elif e["target"] == key:
            peer, direction = e["source"], "in"
        else:
            continue
        if peer in labels and peer.startswith(("oa_archive:", "oa_lb:group:", "oa_lb:method:")):
            links.append(
                {
                    "node": peer,
                    "label": labels[peer][:220],
                    "relation": e.get("relation", ""),
                    "direction": direction,
                }
            )
    links.sort(
        key=lambda x: (
            x["relation"] != "validated_by",
            not x["node"].startswith("oa_archive:"),
            x["node"],
        )
    )
    paths = _paths(graph, [record_id])
    return {
        "node": key,
        "total": len(links),
        "neighbors": links[:30],
        "research_path": paths[0] if paths else None,
    }


def graph_matches(project, query, *, hits=(), paths=None):
    """Find existing curated evidence alongside run hits, keeping the original graph labels."""
    from research import graph_collections

    path = graph_root(project) / "graph.json"
    if not path.is_file():
        return []
    words = re.findall(r"[\w]+", query.casefold().replace("_", " "))
    if not words:
        return []
    items = []
    graph = json.loads(_read(path, 64 * 1024**2))
    if paths is not None:
        paths.extend(_paths(graph, [r["id"] for r in hits[:3]], query))
    index = graph.get("graph", {}).get(graph_collections.INDEX, {})
    membership = graph_collections.memberships(index)
    for node in graph["nodes"]:
        if node.get("_archive_projection") and not node["id"].startswith("oa_lb:"):
            continue
        label = node.get("label", "")
        fields = ("label", "description", "source_file", "source_location", "community_name")
        text = " ".join(str(node.get(k, "")) for k in fields).casefold()
        if all(w in text for w in words):
            score = sum(w in label.casefold() for w in words)
            item = {k: node.get(k, "") for k in fields}
            if node["id"] in membership:
                item["collection"] = membership[node["id"]]
            items.append((-score, label, item))
    results = []
    for _, _, item in sorted(items, key=lambda e: e[:2])[:5]:
        item["description"] = str(item["description"])[:450]
        results.append(item)
    return results

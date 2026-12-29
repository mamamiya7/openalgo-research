"""Read a single owner-scoped timeline without duplicating native backtest results."""

from __future__ import annotations

import heapq
import json
import os
import re
from collections import Counter
from contextlib import ExitStack, contextmanager
from itertools import islice
from pathlib import Path

from sqlalchemy import String, case, cast, func, literal, select
from sqlalchemy.exc import SQLAlchemyError

from database.research_db import (
    ResearchArchiveEntry as Entry,
)
from database.research_db import (
    ResearchDecision,
    ResearchDecisionEvent,
    ResearchExperiment,
    ResearchJob,
    ResearchJourney,
    ResearchSource,
    ResearchSourceReceipt,
    ResearchStore,
)
from database.research_db import (
    ResearchLibraryExperiment as Study,
)
from database.research_db import (
    ResearchLibraryJob as Link,
)
from services.research_archive_files import (
    INDEX_DIR,
    KINDS,
    LOCAL,
    evidence_state,
    verified_bytes,
)

SOURCES = ("research", "portfolio", "options", "local")
WORKSPACE_SOURCES = {
    "chartink": ("research", "local"),
    "python": ("local",),
    "patterns": ("local",),
}
MISSING = "Research record not found"
FIELDS = ("id", "title", "kind", "family", "status", "summary", "scope", "updated_at")


def _local_mount(project):
    """An optional private binding for desktop installs outside the research checkout."""
    binding = project / ".agent-native" / "research-archive.json"
    try:
        with binding.open("rb") as stream:
            data = json.loads(stream.read(8193))
        root, owner = data["root"], data["owner"]
        if (
            isinstance(root, str)
            and Path(root).is_absolute()
            and isinstance(owner, str)
            and owner.strip()
        ):
            return root, owner
    except FileNotFoundError:
        return project, None
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return None, None


def configure(store, app):
    """Only trust server configuration. Tests never inherit the private checkout."""
    root = app.config.get("RESEARCH_ARCHIVE_ROOT")
    owner = app.config.get("RESEARCH_ARCHIVE_OWNER")
    if not app.testing:
        root = root or os.environ.get("RESEARCH_ARCHIVE_ROOT")
        owner = owner or os.environ.get("RESEARCH_ARCHIVE_OWNER")
        if not root:
            root, bound_owner = _local_mount(Path(__file__).resolve().parents[1])
            owner = owner or bound_owner
    store.archive_root = Path(root).resolve() if root else None
    store.archive_owner = owner
    store.archive_options = "options_backtest_bp" in app.blueprints
    store.archive_single_user = not app.testing and store.archive_options


def _permitted(store, owner):
    configured = getattr(store, "archive_owner", None)
    if configured:
        return configured == owner
    if not getattr(store, "archive_single_user", False):
        return False
    # An unbound workspace is private to the sole administrator on a single-user host.
    from sqlalchemy.orm import Session

    from database.user_db import User, engine

    with Session(engine) as db:
        users = db.execute(select(User.username, User.is_admin).limit(2)).all()
    return len(users) == 1 and users[0].username == owner and users[0].is_admin


@contextmanager
def _session(store, owner, source):
    if source == "local":
        root = getattr(store, "archive_root", None)
        if (
            not root
            or not (root / INDEX_DIR / "research.db").is_file()
            or not _permitted(store, owner)
        ):
            raise LookupError(MISSING)
        index = ResearchStore(root / INDEX_DIR)
        try:
            with index.sessions() as db:
                yield db
        finally:
            index.close()
    elif source == "options":
        if not getattr(store, "archive_options", False):
            raise LookupError(MISSING)
        session_factory = getattr(store, "archive_options_sessions", None)
        if session_factory is None:
            from database.options_backtest_db import ensure_schema, session_factory

            ensure_schema()
        with session_factory() as db:
            yield db
    else:
        with store.sessions() as db:
            yield db


def _job_rows(owner):
    journey = (
        select(
            func.json_extract(ResearchJourney.state, "$.result.job_id").label("job_id"),
            func.min(func.json_extract(ResearchJourney.state, "$.result.headline")).label(
                "headline"
            ),
            func.min(func.json_extract(ResearchJourney.state, "$.result.trade_resampling")).label(
                "mc"
            ),
        )
        .where(ResearchJourney.owner == owner)
        .group_by(func.json_extract(ResearchJourney.state, "$.result.job_id"))
        .subquery()
    )
    names = (
        select(
            Link.job_id,
            func.min(Study.name).label("name"),
            func.min(Study.notes).label("notes"),
            func.min(Study.tags).label("tags"),
            func.min(Link.role).label("role"),
        )
        .join(Study, Study.id == Link.experiment_id)
        .where(Study.owner == owner)
        .group_by(Link.job_id)
        .subquery()
    )
    e, j = ResearchExperiment, ResearchJob
    title = func.coalesce(
        names.c.name,
        func.json_extract(e.specification, "$.portfolio.name"),
        func.json_extract(ResearchSourceReceipt.receipt, "$.receipt.name"),
        func.json_extract(ResearchSourceReceipt.receipt, "$.receipt.filename"),
        literal("Saved run ") + func.substr(j.id, 1, 8),
    )
    kind = case(
        (names.c.role == "validation", "validation"),
        (e.kind.in_(("portfolio_prepare", "acquire", "prepare", "portfolio_analysis")), "study"),
        (e.kind == "sensitivity", "what_if"),
        (e.kind == "research", "optimization"),
        (e.kind.contains("optim"), "optimization"),
        (e.kind.contains("valid"), "validation"),
        (e.kind.contains("compar"), "comparison"),
        else_="backtest",
    )
    verdict = (
        select(ResearchDecisionEvent.state + " · " + ResearchDecisionEvent.reason)
        .join(ResearchDecision, ResearchDecision.current_event_id == ResearchDecisionEvent.id)
        .where(
            ResearchDecision.owner == owner,
            ResearchDecisionEvent.owner == owner,
            ResearchDecision.source_job_id == j.id,
        )
        .order_by(ResearchDecision.updated_at.desc(), ResearchDecision.id)
        .limit(1)
        .correlate(j)
        .scalar_subquery()
    )
    mc = func.coalesce(func.json_extract(e.counts, "$.archive_resampling"), journey.c.mc)
    jobs = (
        select(
            j.id,
            title.label("title"),
            kind.label("kind"),
            literal("OpenAlgo Research").label("family"),
            j.status,
            func.coalesce(verdict, journey.c.headline, names.c.notes, "").label("summary"),
            func.coalesce(e.kind, "backtest").label("scope"),
            j.updated_at,
            (
                func.coalesce(names.c.tags, "")
                + " "
                + func.coalesce(names.c.notes, "")
                + " "
                + func.coalesce(e.specification, "")
                + " "
                + j.config
            ).label("terms"),
            mc.label("mc"),
        )
        .outerjoin(e, e.job_id == j.id)
        .outerjoin(names, names.c.job_id == j.id)
        .outerjoin(journey, journey.c.job_id == j.id)
        .outerjoin(
            ResearchSource, (ResearchSource.id == j.source_id) & (ResearchSource.owner == owner)
        )
        .outerjoin(ResearchSourceReceipt, ResearchSourceReceipt.source_id == ResearchSource.id)
        .where(j.owner == owner)
    )
    rows = jobs.cte("archive_jobs")
    return select(rows).union_all(
        select(
            (literal("mc-") + rows.c.id).label("id"),
            literal("Monte Carlo · ") + rows.c.title,
            literal("monte_carlo"),
            rows.c.family,
            literal("measured"),
            literal(
                "Fixed-rupee closed-trade resampling. This diagnostic does not validate a strategy."
            ),
            literal("Saved trade resampling"),
            rows.c.updated_at,
            rows.c.terms,
            rows.c.mc,
        ).where(func.json_extract(rows.c.mc, "$.status") == "measured")
    )


def _query(owner, source):
    if source == "research":
        return _job_rows(owner)
    if source == "options":
        from database.options_backtest_db import OptionsPlan as Plan
        from database.options_backtest_db import OptionsRun as Run

        return (
            select(
                Run.id,
                Run.name.label("title"),
                literal("backtest").label("kind"),
                literal("Options Backtester").label("family"),
                Run.status,
                Run.stage.label("summary"),
                (Plan.start_date + " – " + Plan.end_date).label("scope"),
                Run.updated_at,
                cast(Run.settings, String).label("terms"),
            )
            .outerjoin(Plan, (Plan.id == Run.plan_id) & (Plan.owner == owner))
            .where(Run.owner == owner)
        )
    return select(*(getattr(Entry, k) for k in FIELDS), Entry.terms, Entry.key).where(
        Entry.owner == (LOCAL if source == "local" else owner),
        Entry.source == source,
        Entry.current.is_(True),
    )


def _summary(row, source):
    item = {k: getattr(row, k) or "" for k in FIELDS}
    item["id"] = source + "_" + row.id
    item["updated_at"] = row.updated_at
    item["source"] = source
    return item


def _page_rows(db, source, query):
    # Bound Python-side memory even for a deep page spanning different databases.
    for row in db.execute(query.execution_options(yield_per=48)):
        yield row.priority, _summary(row, source)


def _filtered(query, q, *, prefer_title=False):
    data = query.subquery()
    priority = literal(0)
    if q and "key" in data.c:
        priority = case(
            (data.c.key.like("finding:%") | data.c.key.like("note:%"), 2),
            (data.c.key.like("lesson:%"), 1),
            else_=0,
        )
    conditions = []
    if q:
        haystack = func.lower(
            data.c.title
            + " "
            + data.c.family
            + " "
            + data.c.kind
            + " "
            + data.c.status
            + " "
            + func.coalesce(data.c.scope, "")
            + " "
            + data.c.summary
            + " "
            + func.coalesce(data.c.terms, "")
            + " "
            + data.c.id
        )
        # Delimiters in a file label and punctuation in a question are equivalent.
        tokens = re.findall(r"[\w]+(?::\d+)?", q.casefold().replace("_", " "))
        if len(tokens) > 24 or not tokens:
            raise ValueError("Enter one to 24 search terms")
        for term in dict.fromkeys(tokens):
            conditions.append(haystack.contains(term, autoescape=True))
            if prefer_title:
                # A number in a year or file digest isn't a matching threshold.
                # The existing note/lesson priority (0..2) breaks ties.
                term_match = func.lower(data.c.title).regexp_match(r"\b" + re.escape(term) + r"\b")
                priority = priority + case((term_match, 3), else_=0)
    return select(*(data.c[k] for k in FIELDS), priority.label("priority")).where(*conditions)


def _workspace_sources(workspace):
    if workspace not in WORKSPACE_SOURCES:
        raise ValueError("Choose a research workspace")
    return WORKSPACE_SOURCES[workspace]


def _local_workspace():
    # Classification uses provenance, never keywords found in a result or strategy title.
    family, key = func.lower(Entry.family), func.lower(Entry.key)
    return case(
        (family.startswith("visual patterns") | key.contains("/experiments/visual-"), "patterns"),
        (family.startswith("chartink") | key.contains("/experiments/chartink-"), "chartink"),
        else_="python",
    )


def workspace_board(store, owner, workspace):
    """Project the verified manifest without reranking or splitting a comparison group."""
    sources = _workspace_sources(workspace)
    _, payload = download(store, owner, "local_strategy_leaderboard_v1", "0")
    board = json.loads(payload)
    with _session(store, owner, "local") as db:
        local = set(
            db.scalars(
                select(Entry.id).where(
                    Entry.owner == LOCAL,
                    Entry.source == "local",
                    Entry.current.is_(True),
                    _local_workspace() == workspace,
                )
            )
        )
    coverage = [
        r
        for r in board["coverage"]
        if r["source"] in sources
        and (r["source"] != "local" or r["id"].removeprefix("local_") in local)
    ]
    allowed = {r["id"] for r in coverage}
    groups = [c for c in board["cohorts"] if c["sources"] and allowed.issuperset(c["sources"])]
    default = board["default_cohort"]
    if not any(g["id"] == default for g in groups):
        default = groups[0]["id"] if groups else ""
    return {
        "version": board["version"],
        "methods": board["methods"],
        "generated": board["generated"],
        "default_cohort": default,
        "cohorts": groups,
        "coverage": coverage,
        "total": len(coverage),
        "covered": sum(r["count"] > 0 for r in coverage),
        "variants": sum(g["count"] for g in groups),
    }


def search(
    store, owner, *, q="", kind="", source="", limit=30, offset=0, workspace="", prefer_title=False
):
    if not isinstance(q, str) or len(q) > 200 or len(q.split()) > 24:
        raise ValueError("Search with at most 200 characters and 24 words")
    if not isinstance(kind, str) or (kind and kind not in KINDS):
        raise ValueError("Choose a valid evidence type")
    if not isinstance(source, str) or (source and source not in SOURCES):
        raise ValueError("Choose a valid research source")
    if (
        type(limit) is not int
        or not 1 <= limit <= 100
        or type(offset) is not int
        or not 0 <= offset <= 10_000_000
    ):
        raise ValueError("Invalid archive page")
    counts, warnings, streams = Counter(), [], []
    sources = _workspace_sources(workspace) if workspace else SOURCES
    if source and source not in sources:
        raise ValueError("Source is outside this workspace")
    with ExitStack() as stack:
        for name in (source,) if source else sources:
            try:
                db = stack.enter_context(_session(store, owner, name))
                query = _query(owner, name)
                if name == "local" and workspace:
                    query = query.where(_local_workspace() == workspace)
                rows = _filtered(query, q.strip(), prefer_title=prefer_title).subquery()
                distribution = dict(
                    db.execute(select(rows.c.kind, func.count()).group_by(rows.c.kind)).all()
                )
                counts.update(distribution)
                if not distribution or (kind and kind not in distribution):
                    continue
                page = select(rows)
                if kind:
                    page = page.where(rows.c.kind == kind)
                page = page.order_by(
                    rows.c.priority.desc(), rows.c.updated_at.desc(), rows.c.id
                ).limit(offset + limit)
                streams.append(_page_rows(db, name, page))
            except LookupError:
                if source or name == "local":
                    warnings.append(f"The {name} archive is not connected for this account.")
            except (OSError, SQLAlchemyError):
                warnings.append(f"The {name} archive could not be read. Results may be incomplete.")
        merged = heapq.merge(
            *streams, key=lambda row: (-row[0], -row[1]["updated_at"], row[1]["id"])
        )
        items = [item for _, item in islice(merged, offset, offset + limit)]
    return {
        "items": items,
        "total": counts[kind] if kind else sum(counts.values()),
        "offset": offset,
        "limit": limit,
        "counts": dict(counts),
        "warnings": warnings,
    }


def _parse(archive_id):
    if not isinstance(archive_id, str) or not re.fullmatch(
        r"[a-z]+_[a-zA-Z0-9_-]{1,64}", archive_id
    ):
        raise LookupError(MISSING)
    source, key = archive_id.split("_", 1)
    if source not in SOURCES:
        raise LookupError(MISSING)
    return source, key


def prior_work(store, owner, title, *, exclude=""):
    """Advisory references only. Never admit previous results into a validation set."""
    words = re.findall(r"[\w]+(?::\d+)?", str(title).replace("_", " "))[:5]
    if not words:
        return {"matches": [], "warnings": ["No study name was available to match."]}
    terms = " ".join(words)[:180]
    page = search(store, owner, q=terms, limit=6)
    matches = [
        {
            "id": item["id"],
            "status": item["status"],
            "title": item["title"][:160],
            "path": "/scanner-research?view=archive&id=" + item["id"],
        }
        for item in page["items"]
        if item["id"] != exclude
    ]
    return {"query": terms, "matches": matches[:5], "warnings": page["warnings"]}


def prior_for_job(store, owner, job_id):
    rows = _job_rows(owner).subquery()
    with store.sessions() as db:
        title = db.scalar(select(rows.c.title).where(rows.c.id == job_id))
    return prior_work(store, owner, title or "", exclude=f"research_{job_id}")


def _saved(db, source, owner, key):
    result = db.scalar(
        select(Entry).where(
            Entry.owner == (LOCAL if source == "local" else owner),
            Entry.source == source,
            Entry.id == key,
        )
    )
    if result is None:
        raise LookupError(MISSING)
    return result, json.loads(result.detail)


def _native_detail(db, owner, source, key, result):
    rows = _query(owner, source).subquery()
    row = db.execute(select(*(rows.c[k] for k in FIELDS)).where(rows.c.id == key)).one_or_none()
    if row is None:
        raise LookupError(MISSING)
    result.update(_summary(row, source))
    if source == "research":
        simulation = key.startswith("mc-")
        key = key.removeprefix("mc-")
        job = db.get(ResearchExperiment, key)
        if job:
            result["table"] = _metrics(json.loads(job.counts))
            family = db.scalars(
                select(ResearchExperiment.job_id)
                .where(
                    (ResearchExperiment.parent_job_id == key)
                    | (ResearchExperiment.job_id == job.parent_job_id)
                )
                .order_by(ResearchExperiment.job_id)
                .limit(64)
            ).all()
            result["related"] = [
                _summary(r, source)
                for r in db.execute(
                    select(*(rows.c[k] for k in FIELDS)).where(rows.c.id.in_(family))
                )
            ]
        if simulation:
            mc = db.scalar(select(rows.c.mc).where(rows.c.id == "mc-" + key))
            result["table"] = _metrics(json.loads(mc))
        peer = key if simulation else "mc-" + key
        peer_row = db.execute(
            select(*(rows.c[k] for k in FIELDS)).where(rows.c.id == peer)
        ).one_or_none()
        if peer_row:
            result["related"].insert(0, _summary(peer_row, source))
        study_id = db.scalar(
            select(Study.id)
            .join(Link, Link.experiment_id == Study.id)
            .where(Study.owner == owner, Link.job_id == key)
            .order_by(Study.id)
        )
        if study_id:
            result["open_url"] = f"/scanner-research?experiment={study_id}&view=results&job={key}"
        elif row.scope not in ("portfolio_backtest", "portfolio_optimize"):
            result["open_url"] = f"/scanner-research?legacy=1&job={key}"
        else:
            result["open_url"] = f"/scanner-research?job={key}"
    else:
        from database.options_backtest_db import OptionsRun

        result["table"] = _metrics(
            db.scalar(
                select(OptionsRun.summary).where(OptionsRun.owner == owner, OptionsRun.id == key)
            )
        )
        if row.status == "completed":
            result["open_url"] = f"/options-backtest/runs/{key}/export/html"
    return result


def _metrics(mapping):
    rows = [
        [str(k).replace("_", " "), str(v)[:200]]
        for k, v in (mapping or {}).items()
        if isinstance(v, (int, str, float))
    ][:40]
    return [["Measure", "Saved value"], *rows] if rows else []


def detail(store, owner, archive_id, *, workspace=""):
    source, key = _parse(archive_id)
    if workspace and source not in _workspace_sources(workspace):
        raise LookupError(MISSING)
    result = {"open_url": None, "files": [], "basis": "", "revisit": "", "related": [], "table": []}
    with _session(store, owner, source) as db:
        if source in ("options", "research"):
            return _native_detail(db, owner, source, key, result)
        if (
            workspace
            and source == "local"
            and db.scalar(select(_local_workspace()).where(Entry.id == key, Entry.owner == LOCAL))
            != workspace
        ):
            raise LookupError(MISSING)
        entry, data = _saved(db, source, owner, key)
        result.update(_summary(entry, source))
        for field in ("basis", "revisit", "table"):
            result[field] = data.get(field, result[field])
        for idx, ref in enumerate(data.get("files", [])):
            result["files"].append(
                {
                    "id": str(idx),
                    "name": Path(ref["path"]).name,
                    "label": ref["label"],
                    "state": evidence_state(store.archive_root, ref),
                    "size": ref["size"],
                }
            )
        if data.get("payload"):
            result["files"].append(
                {
                    "id": "receipt",
                    "name": "portfolio.json",
                    "label": "Inputs and saved results",
                    "state": "available",
                    "size": data["size"],
                }
            )
        related = (
            select(*(getattr(Entry, k) for k in FIELDS), Entry.current)
            .where(
                Entry.owner == entry.owner,
                Entry.source == source,
                (Entry.current.is_(True) & Entry.key.in_(data.get("related", [])))
                | ((Entry.key == entry.key) & (Entry.id != entry.id)),
            )
            .order_by(Entry.updated_at.desc())
            .limit(64)
        )
        if workspace and source == "local":
            related = related.where(_local_workspace() == workspace)
        for row in db.execute(related):
            item = _summary(row, source)
            if not row.current:
                item["status"] = "Earlier version"
            result["related"].append(item)
        previous = data.get("prior", {}).get("matches", [])
        if previous and not workspace:
            # Reauthorize on every read, including after a local catalog is unmounted.
            for match in previous[:5]:
                other, identifier = _parse(match["id"])
                try:
                    with _session(store, owner, other) as prior_db:
                        rows = _query(owner, other).subquery()
                        record = prior_db.execute(
                            select(*(rows.c[k] for k in FIELDS)).where(rows.c.id == identifier)
                        ).one_or_none()
                        if record:
                            result["related"].append(_summary(record, other))
                except (SQLAlchemyError, LookupError, OSError):
                    continue
        if not entry.current:
            result["status"] = "Earlier version"
    return result


def download(store, owner, archive_id, file_id):
    source, key = _parse(archive_id)
    if source not in ("local", "portfolio"):
        raise LookupError(MISSING)
    with _session(store, owner, source) as db:
        _, data = _saved(db, source, owner, key)
        if source == "portfolio" and file_id == "receipt":
            from services.research_archive_portfolio import portfolio_bytes

            return "portfolio.json", portfolio_bytes(db, owner, data)
        files = data.get("files", [])
        if not re.fullmatch(r"[0-9]{1,3}", file_id) or int(file_id) >= len(files):
            raise LookupError(MISSING)
        ref = files[int(file_id)]
    return Path(ref["path"]).name, verified_bytes(store.archive_root, ref)

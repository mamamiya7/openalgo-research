"""Owner-scoped source identities for graph publication only. Never expose saved programs."""

import html
import json
import re

from sqlalchemy import func, select

from database.research_db import ResearchDecision as Decision
from database.research_db import ResearchDecisionEvent as Event
from database.research_db import ResearchExperiment as Experiment
from database.research_db import ResearchJob as Job
from services.research_archive_files import canonical, digest, verified_bytes


def report_findings(project, records):
    """Quote a saved recommendation or emphasized report lead. Never execute markup."""
    for row in records:
        if not (row.get("key") or "").startswith("study:"):
            continue
        for ref in row.get("_refs", ()):
            path = ref["path"]
            if (
                not path.endswith(("/report.html", "/report.md"))
                or not 0 < ref.get("size", 0) <= 512 * 1024
            ):
                continue
            try:
                text = verified_bytes(project, ref)[:32768].decode("utf-8-sig", errors="replace")
            except LookupError:
                continue
            if path.endswith(".html"):
                lead = re.search(
                    r"<h1>((?:Keep|Reject|Retain|Set aside|Do not) [^<]{1,200})</h1>\s*"
                    r"<p>([^<]{1,750})</p>",
                    text,
                    re.IGNORECASE,
                )
            else:
                lead = re.match(r"^# [^\n]+\n\s*\*\*([^*\n]{1,220})\*\*([^\n]{1,750})", text)
            if lead:
                heading, excerpt = (html.unescape(x).strip() for x in lead.groups())
                row["_report_finding"] = (
                    path,
                    "L" + str(text.count("\n", 0, lead.start(1)) + 1),
                    heading,
                    excerpt,
                )
                break


def native_sources(store, owner, records):
    """Attach exact program/definition fingerprints and current decisions after ranking."""
    rows = {r["id"]: r for r in records}
    if any(r["source"] == "options" for r in records):
        from database.options_backtest_db import OptionsRun

        with store.archive_options_sessions() as db:
            query = select(OptionsRun.id, OptionsRun.script).where(OptionsRun.owner == owner)
            for key, script in db.execute(query.execution_options(yield_per=16)):
                row = rows.get("options_" + key)
                if row and script:
                    row["_strategy"] = ("options script", digest(script.encode()))
    if not any(r["source"] == "research" for r in records):
        return
    with store.sessions() as db:
        # Match the source owner before looking up a job. Neither the configurations
        # nor their source identifiers are graph fields. Preserve the order of legs.
        jobs = (
            select(
                Job.id,
                Experiment.kind,
                Experiment.identity,
                func.json_extract(Experiment.specification, "$.portfolio.strategies"),
            )
            .join(Experiment, Experiment.job_id == Job.id)
            .where(Job.owner == owner)
        )
        for key, kind, identity, definitions in db.execute(jobs.execution_options(yield_per=32)):
            row = rows.get("research_" + key)
            if not row or kind in {"acquire", "prepare", "portfolio_analysis"}:
                continue
            if isinstance(definitions, str) and definitions.startswith("["):
                legs = json.loads(definitions)
                if legs:
                    row["_strategy"] = ("portfolio rules", digest(canonical(legs).encode()))
                    continue
            if identity and kind != "portfolio_prepare":
                row["_strategy"] = ("experiment", digest(identity.encode()))
        decisions = (
            select(
                Decision.source_job_id,
                Decision.id,
                Decision.config_id,
                Decision.period,
                Event.state,
                Event.reason,
            )
            .join(Event, Event.id == Decision.current_event_id)
            .where(Decision.owner == owner, Event.owner == owner, Event.decision_id == Decision.id)
            .order_by(Decision.id)
        )
        for job, key, config, period, state, reason in db.execute(decisions):
            row = rows.get("research_" + job)
            if row:
                row.setdefault("_decisions", []).append(
                    (key, f"{state} · {config} · {period}", reason)
                )

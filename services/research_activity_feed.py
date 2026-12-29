"""Small, read-only snapshot of the signed-in owner's scanner research queue."""

import time

from sqlalchemy import case, func, literal, select

from database.research_db import (
    ResearchExperiment,
    ResearchJob,
    ResearchLibraryExperiment,
    ResearchLibraryJob,
    ResearchPreparation,
    ResearchSource,
    ResearchSourceReceipt,
    ResearchWorker,
)
from services.research_storage import LEASE_SECONDS
from services.scanner_research_service import ACTIVE


def _name_field(column, path):
    # Older receipts may be absent or malformed. Never send entire receipt/config blobs.
    value = case((func.json_valid(column), func.json_extract(column, path)))
    return func.nullif(func.trim(value), "")


def active_jobs(store, owner):
    """Read the lease and jobs in one snapshot, without opening any saved artifacts."""
    job, worker = ResearchJob, ResearchWorker
    study, link = ResearchLibraryExperiment, ResearchLibraryJob
    spec, receipt = ResearchExperiment.specification, ResearchSourceReceipt.receipt
    # A job can belong to several studies. As in display_links, use a generic
    # job link rather than attributing a shared run to an arbitrary experiment.
    linked_id = (
        select(func.min(link.experiment_id))
        .join(study, study.id == link.experiment_id)
        .where(link.job_id == job.id, study.owner == owner)
        .having(func.count() == 1)
        .correlate(job)
        .scalar_subquery()
    )
    experiment_id = case(
        (ResearchExperiment.kind == "portfolio_prepare", ResearchPreparation.experiment_id),
        else_=linked_id,
    )
    title = func.coalesce(
        study.name,
        _name_field(spec, "$.portfolio.name"),
        _name_field(receipt, "$.receipt.chartink.title"),
        _name_field(receipt, "$.receipt.name"),
        _name_field(receipt, "$.receipt.filename"),
    )
    # The anchor keeps idle and missing-lease states distinguishable. The normal
    # admission limit is four; cap even an inconsistent database's response.
    anchor = select(literal(1).label("id")).subquery()
    query = (
        select(
            worker.token,
            worker.heartbeat,
            job.id,
            job.worker,
            study.id.label("experiment_id"),
            func.substr(title, 1, 160).label("name"),
            ResearchExperiment.kind,
            job.status,
            job.progress,
            job.updated_at,
            func.count(job.id).over().label("total"),
        )
        .select_from(anchor)
        .outerjoin(worker, worker.id == anchor.c.id)
        .outerjoin(job, (job.owner == owner) & job.status.in_(ACTIVE))
        .outerjoin(ResearchExperiment, ResearchExperiment.job_id == job.id)
        .outerjoin(
            ResearchPreparation,
            (ResearchPreparation.job_id == job.id) & (ResearchPreparation.owner == owner),
        )
        .outerjoin(study, (study.id == experiment_id) & (study.owner == owner))
        .outerjoin(
            ResearchSource, (ResearchSource.id == job.source_id) & (ResearchSource.owner == owner)
        )
        .outerjoin(ResearchSourceReceipt, ResearchSourceReceipt.source_id == ResearchSource.id)
        .order_by((job.status == "running").desc(), job.created_at, job.id)
        .limit(100)
    )
    with store.sessions() as db:
        rows = db.execute(query).all()
    lease = rows[0]
    online = bool(
        lease.token
        and not lease.token.startswith("maintenance:")
        and 0 <= time.time() - lease.heartbeat < LEASE_SECONDS
    )
    items = []
    for row in rows:
        if row.id is None:
            continue
        status = row.status
        if status != "queued" and (not online or row.worker != lease.token):
            status = "unconfirmed"
        items.append(
            {
                "id": row.id,
                "experiment_id": row.experiment_id,
                "name": row.name or f"Run {row.id[:8]}",
                "kind": row.kind or "backtest",
                "status": status,
                "progress": min(100, max(0, row.progress)),
                "updated_at": row.updated_at,
            }
        )
    return {"items": items, "total": lease.total, "worker_online": online}

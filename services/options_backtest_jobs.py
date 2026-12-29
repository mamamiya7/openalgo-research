"""Background historical replay and owner-scoped, immutable saved evidence."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import zlib
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from database.options_backtest_db import (
    OptionsPlan,
    OptionsRun,
    OptionsSnapshot,
    ensure_schema,
    session_factory,
)
from services import options_backtest_data as history
from services import options_backtest_engine as replay
from utils.logging import get_logger
from utils.real_threading import Thread
from utils.runtime import is_monkey_patched, original

logger = get_logger(__name__)
MAX_BODY = 16 * 1024 * 1024
WORKER_SECONDS = 900
ACTIVE_STATES = {"queued", "running", "cancelling"}
RESUME_STATES = {"paused", "cancelled"}


class OptionsRequestError(ValueError):
    """A safe message to send to the requesting account."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


class LeaseLost(Exception):
    pass


def _cache_root() -> Path:
    setting = os.getenv("OPTIONS_BACKTEST_CACHE_DIR")
    return Path(setting) if setting else Path("db") / "options-backtest-cache"


def _timestamp(value: float) -> str:
    return datetime.fromtimestamp(value, UTC).isoformat()


def _canonical(dataset: dict) -> bytes:
    return json.dumps(
        dataset, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode("utf-8")


def _save_snapshot(db, dataset: dict) -> str:
    encoded = _canonical(dataset)
    digest = hashlib.sha256(encoded).hexdigest()
    if db.get(OptionsSnapshot, digest) is None:
        try:
            with db.begin_nested():
                db.add(OptionsSnapshot(digest=digest, payload=zlib.compress(encoded, level=3)))
                db.flush()
        except IntegrityError:
            if db.get(OptionsSnapshot, digest) is None:
                raise
    return digest


def _read_snapshot(db, digest: str) -> dict:
    snapshot = db.get(OptionsSnapshot, digest)
    if snapshot is None:
        raise OptionsRequestError("The saved historical data snapshot is missing.", 409)
    encoded = zlib.decompress(snapshot.payload)
    if hashlib.sha256(encoded).hexdigest() != digest:
        raise OptionsRequestError(
            "The saved historical data snapshot failed its integrity check.", 409
        )
    return json.loads(encoded)


def _plan_view(row: OptionsPlan) -> dict:
    return {
        "id": row.id,
        "source": row.source,
        "coverage_mode": row.coverage_mode,
        "start_date": row.start_date,
        "end_date": row.end_date,
        "status": "ready" if row.digest else "pending",
        "coverage": row.coverage,
        "message": row.coverage.get("message")
        or (
            "Saved historical data is ready."
            if row.digest
            else "Start to check and prepare FYERS history."
        ),
    }


def _run_view(row: OptionsRun, detail: bool = False) -> dict:
    view = {
        "id": row.id,
        "name": row.name,
        "plan_id": row.plan_id,
        "status": row.status,
        "stage": row.stage,
        "message": row.message,
        "progress": row.progress,
        "summary": row.summary,
        "settings": row.settings,
        "created_at": _timestamp(row.created_at),
        "updated_at": _timestamp(row.updated_at),
    }
    if detail:
        view.update(script=row.script, result=row.result, data_digest=row.digest)
    return view


def _get_owned(db, model, item_id: str, owner: str):
    row = db.get(model, item_id)
    if row is None or row.owner != owner:
        raise OptionsRequestError("The requested options backtest item was not found.", 404)
    return row


def _date(value: object) -> date:
    if not isinstance(value, str) or len(value) != 10:
        raise OptionsRequestError("Choose a start and end date in YYYY-MM-DD format.")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise OptionsRequestError("Choose a valid historical date.") from exc


def create_plan(owner: str, body: dict) -> dict:
    start, end = _date(body.get("start_date")), _date(body.get("end_date"))
    source, mode = body.get("source"), body.get("coverage_mode")
    if source not in ("import", "fyers") or mode not in ("complete", "sample"):
        raise OptionsRequestError("Choose a data source and coverage mode.")
    max_days = history.MAX_LIVE_DAYS if source == "fyers" else 45
    if not 0 <= (end - start).days < max_days:
        raise OptionsRequestError(f"Choose an entry window of up to {max_days} calendar days.")
    manifest, dataset = None, None
    if source == "import":
        if mode != "sample":
            raise OptionsRequestError(
                "Use sample coverage for uploaded data. FYERS verifies complete coverage."
            )
        dataset = history.normalize_dataset(body.get("dataset"))
        dates = dataset["sessions"]
        exits = set(dataset.get("exit_only", []))
        entry_days = [date.fromisoformat(day) for day in dates if day not in exits]
        if not entry_days or any(day < start or day > end for day in entry_days):
            raise OptionsRequestError(
                "The entry date range must contain all entry sessions in the file."
            )
        coverage = dict(dataset["coverage"])
        coverage.update(
            cached=len(dataset["contracts"]),
            missing=0,
            estimated_calls=0,
            complete=False,
            sessions=dates,
            exit_only=dataset.get("exit_only", []),
            requests_cached=0,
            requests_pending=0,
            request_count_known=True,
        )
    else:
        manifest = history.OptionsHistory(_cache_root()).plan(
            start.isoformat(),
            end.isoformat(),
            mode="full" if mode == "complete" else "sample",
            selection_time=body.get("selection_time", "09:20"),
        )
        coverage = {
            key: manifest.get(key)
            for key in (
                "mode",
                "message",
                "request_count_known",
                "requests_total",
                "requests_cached",
                "requests_pending",
                "request_limit",
                "requests_used_today",
                "pending_expiries",
                "sessions",
                "exit_only",
                "selection_time",
            )
        }
        coverage.update(
            complete=False,
            cached=coverage["requests_cached"],
            missing=coverage["requests_pending"],
            estimated_calls=coverage["requests_pending"],
        )
    return _store_plan(
        owner, source, mode, start.isoformat(), end.isoformat(), coverage, manifest, dataset
    )


def plan_saved_weeks(owner: str, run_ids: list[str]) -> dict:
    if (
        not isinstance(run_ids, list)
        or not 2 <= len(run_ids) <= 6
        or any(not isinstance(item, str) or len(item) != 32 for item in run_ids)
        or len(set(run_ids)) != len(run_ids)
    ):
        raise OptionsRequestError("Choose two to six different saved runs from adjacent weeks.")
    ensure_schema()
    sources = []
    with session_factory() as db:
        for run_id in run_ids:
            run = _get_owned(db, OptionsRun, run_id, owner)
            if run.status != "completed" or not run.digest:
                raise OptionsRequestError(
                    "Each selected run must have completed with frozen data.", 409
                )
            plan = _get_owned(db, OptionsPlan, run.plan_id, owner)
            sources.append((plan.start_date, run.id, run.digest))
    sources.sort()

    def snapshots():
        for _, _, digest in sources:
            with session_factory() as db:
                dataset = _read_snapshot(db, digest)
            yield dataset

    dataset = history.combine_saved_weeks(snapshots())
    start, end = dataset["sessions"][0], dataset["sessions"][-len(dataset["exit_only"]) - 1]
    coverage = {
        **dataset["coverage"],
        "sessions": dataset["sessions"],
        "exit_only": dataset["exit_only"],
        "source_runs": [{"id": run_id, "data_digest": digest} for _, run_id, digest in sources],
        "message": "Cash and positions carry across the saved weeks in one replay.",
    }
    return _store_plan(owner, "saved", "sample", start, end, coverage, None, dataset)


def _store_plan(owner, source, mode, start, end, coverage, manifest, dataset):
    ensure_schema()
    with session_factory.begin() as db:
        plan = OptionsPlan(
            id=uuid4().hex,
            owner=owner,
            source=source,
            coverage_mode=mode,
            start_date=start,
            end_date=end,
            coverage=coverage,
            provider_plan=manifest,
            created_at=time.time(),
            digest=_save_snapshot(db, dataset) if dataset is not None else None,
        )
        db.add(plan)
        return _plan_view(plan)


def _expire(db) -> None:
    now = time.time()
    stale = OptionsRun.active_slot.is_not(None) & (
        OptionsRun.updated_at < now - WORKER_SECONDS - 30
    )
    if db.scalar(select(OptionsRun.id).where(stale)):
        db.execute(
            update(OptionsRun)
            .where(stale)
            .values(
                status="paused",
                active_slot=None,
                worker_token=None,
                updated_at=now,
                message="The previous worker stopped. Resume to reuse the saved historical data.",
            )
        )


def get_plan(owner: str, plan_id: str) -> dict:
    ensure_schema()
    with session_factory() as db:
        return _plan_view(_get_owned(db, OptionsPlan, plan_id, owner))


def _queue(row: OptionsRun, token: str) -> None:
    row.status = "queued"
    row.stage = "preparing"
    row.message = "Waiting for the historical worker."
    row.progress = {"percent": 0}
    row.worker_token = token
    row.active_slot = "historical"
    row.cancel_requested = False
    row.updated_at = time.time()


def start_run(owner: str, body: dict) -> dict:
    name = body.get("name")
    script, program = body.get("script"), body.get("program")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120:
        raise OptionsRequestError("Give this run a name of up to 120 characters.")
    settings = replay.normalize_settings(body.get("settings", {}))
    replay.validate_program(script, program, settings)
    plan_id = body.get("plan_id")
    if not isinstance(plan_id, str):
        raise OptionsRequestError("Review a data plan before you start a run.")
    ensure_schema()
    token = uuid4().hex
    try:
        with session_factory.begin() as db:
            _expire(db)
            plan = _get_owned(db, OptionsPlan, plan_id, owner)
            if plan.source == "fyers" and settings.get("selection_time", "09:20") != (
                plan.coverage.get("selection_time", "09:20")
            ):
                raise OptionsRequestError(
                    "Review a fresh FYERS data plan for the new selection time."
                )
            row = OptionsRun(
                id=uuid4().hex,
                plan_id=plan.id,
                owner=owner,
                name=name.strip(),
                script=script,
                program=program,
                settings=settings,
                created_at=time.time(),
                digest=plan.digest,
            )
            _queue(row, token)
            db.add(row)
            response = _run_view(row)
    except IntegrityError as exc:
        raise OptionsRequestError(
            "An options backtest is already running. Check it in Saved runs.", 409
        ) from exc
    _start_worker(response["id"], token)
    return response


def list_runs(owner: str) -> list[dict]:
    ensure_schema()
    with session_factory.begin() as db:
        _expire(db)
        query = (
            select(OptionsRun)
            .where(OptionsRun.owner == owner)
            .order_by(OptionsRun.created_at.desc())
        )
        return [_run_view(row) for row in db.scalars(query.limit(50))]


def get_run(owner: str, run_id: str) -> dict:
    ensure_schema()
    with session_factory.begin() as db:
        _expire(db)
        return _run_view(_get_owned(db, OptionsRun, run_id, owner), detail=True)


def saved_report_run(owner: str, run_id: str) -> dict:
    """Read immutable report evidence and its data plan in one scoped read."""
    ensure_schema()
    with session_factory() as db:
        row = _get_owned(db, OptionsRun, run_id, owner)
        if row.status != "completed" or row.result is None:
            raise OptionsRequestError("The options report is available once the run is saved.", 409)
        plan = _get_owned(db, OptionsPlan, row.plan_id, owner)
        return {
            **_run_view(row, detail=True),
            "start_date": plan.start_date,
            "end_date": plan.end_date,
            "coverage_mode": plan.coverage_mode,
        }


def compare_run(owner: str, run_id: str, name: str, changes: dict) -> dict:
    """Replay an approved settings variant against the original frozen data."""
    if not isinstance(changes, dict) or not changes:
        raise OptionsRequestError("Provide the settings you want to compare.")
    ensure_schema()
    with session_factory() as db:
        row = _get_owned(db, OptionsRun, run_id, owner)
        if row.status != "completed" or not row.digest:
            raise OptionsRequestError("Compare against a completed backtest.", 409)
        settings = {**row.settings, **changes}
        if isinstance(changes.get("inputs"), dict):
            settings["inputs"] = {**row.settings.get("inputs", {}), **changes["inputs"]}
        settings = replay.normalize_settings(settings)
        if settings == replay.normalize_settings(row.settings):
            raise OptionsRequestError("These settings match the saved backtest.")
        body = {
            "name": name,
            "plan_id": row.plan_id,
            "script": row.script,
            "program": row.program,
            "settings": settings,
        }
    return start_run(owner, body)


def resume_run(owner: str, run_id: str) -> dict:
    ensure_schema()
    token = uuid4().hex
    try:
        with session_factory.begin() as db:
            _expire(db)
            row = _get_owned(db, OptionsRun, run_id, owner)
            if row.status not in RESUME_STATES:
                raise OptionsRequestError("Only a paused or cancelled backtest can resume.", 409)
            match = db.execute(
                update(OptionsRun)
                .where(
                    OptionsRun.id == run_id,
                    OptionsRun.status.in_(RESUME_STATES),
                    OptionsRun.worker_token.is_(None),
                )
                .values(
                    status="queued",
                    stage="preparing",
                    message="Waiting for the historical worker.",
                    progress={"percent": 0},
                    worker_token=token,
                    active_slot="historical",
                    cancel_requested=False,
                    updated_at=time.time(),
                )
            )
            if match.rowcount != 1:
                raise OptionsRequestError("This backtest is already resuming.", 409)
            db.refresh(row)
            response = _run_view(row)
    except IntegrityError as exc:
        raise OptionsRequestError(
            "An options backtest is already running. Check it in Saved runs.", 409
        ) from exc
    _start_worker(run_id, token)
    return response


def cancel_run(owner: str, run_id: str) -> dict:
    ensure_schema()
    with session_factory.begin() as db:
        row = _get_owned(db, OptionsRun, run_id, owner)
        if row.status not in ACTIVE_STATES:
            raise OptionsRequestError("Only an active backtest can be cancelled.", 409)
        matched = db.execute(
            update(OptionsRun)
            .where(
                OptionsRun.id == run_id,
                OptionsRun.worker_token == row.worker_token,
                OptionsRun.active_slot.is_not(None),
            )
            .values(
                status="cancelling",
                cancel_requested=True,
                message="Stopping at the next safe point.",
                updated_at=time.time(),
            )
        )
        if matched.rowcount != 1:
            raise OptionsRequestError("The worker has already finished.", 409)
        db.refresh(row)
        return _run_view(row)


def get_contract(owner: str, run_id: str, symbol: str) -> dict:
    ensure_schema()
    with session_factory() as db:
        row = _get_owned(db, OptionsRun, run_id, owner)
        if row.status != "completed" or not row.digest:
            raise OptionsRequestError("The candle replay is available after the run is saved.", 409)
        dataset = _read_snapshot(db, row.digest)
    candles = dataset["candles"].get(symbol)
    if candles is None:
        raise OptionsRequestError("That contract is absent from the saved data.", 404)
    return {
        "symbol": symbol,
        "price_basis": dataset["coverage"].get("price_basis"),
        "candles": [{**candle, "time": candle["timestamp"]} for candle in candles],
    }


def _update_worker(run_id: str, token: str, **fields) -> None:
    fields["updated_at"] = time.time()
    with session_factory.begin() as db:
        match = db.execute(
            update(OptionsRun)
            .where(
                OptionsRun.id == run_id,
                OptionsRun.worker_token == token,
            )
            .values(**fields)
        )
        if match.rowcount != 1:
            raise LeaseLost


def _stop_worker(run_id: str, token: str, status: str, message: str) -> None:
    try:
        _update_worker(
            run_id, token, active_slot=None, worker_token=None, status=status, message=message
        )
    except LeaseLost:
        pass


def _watch_worker(run_id: str, token: str) -> None:
    process_api = original("subprocess") if is_monkey_patched("subprocess") else subprocess
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    command = [sys.executable, "-m", "services.options_backtest_jobs", run_id, token]
    try:
        with process_api.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        ) as process:
            try:
                process.wait(timeout=WORKER_SECONDS)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                _stop_worker(
                    run_id,
                    token,
                    "paused",
                    "The worker reached its time limit. Resume to reuse saved data.",
                )
                return
        _stop_worker(
            run_id, token, "paused", "The worker stopped before saving. Resume to reuse saved data."
        )
    except Exception:
        logger.exception("Options backtest worker launch failed for %s", run_id)
        _stop_worker(
            run_id,
            token,
            "paused",
            "The historical worker could not start. Check the app log and resume.",
        )


def _start_worker(run_id: str, token: str) -> None:
    try:
        Thread(
            target=_watch_worker, args=(run_id, token), name="options-backtest-worker", daemon=True
        ).start()
    except RuntimeError:
        logger.exception("Could not start options replay supervisor for %s", run_id)
        _stop_worker(run_id, token, "paused", "The worker could not start. Try resuming this run.")


def _fyers_token(owner: str) -> str | None:
    from database.auth_db import get_auth_token_fresh, get_broker_name_for_user
    from utils.db_sessions import remove_all_scoped_sessions

    try:
        if get_broker_name_for_user(owner) == "fyers":
            return get_auth_token_fresh(owner)
        return None
    finally:
        remove_all_scoped_sessions()


def execute_job(run_id: str, token: str) -> None:
    """Run in a short-lived process with no route or order API access."""
    ensure_schema()
    last_check = 0.0
    cancelled = False

    def should_cancel(force: bool = False) -> bool:
        nonlocal last_check, cancelled
        now = time.monotonic()
        if not force and now - last_check < 0.3:
            return cancelled
        with session_factory() as db:
            row = db.get(OptionsRun, run_id)
            if row is None or row.worker_token != token:
                raise LeaseLost
            cancelled = row.cancel_requested
        last_check = now
        return cancelled

    def progress(stage: str, receipt: dict) -> None:
        fields = {"stage": stage, "progress": receipt}
        if isinstance(receipt.get("message"), str):
            fields["message"] = receipt["message"][:500]
        _update_worker(run_id, token, **fields)

    try:
        if should_cancel(force=True):
            _stop_worker(
                run_id, token, "cancelled", "Cancelled. Resume to continue with any cached data."
            )
            return
        with session_factory() as db:
            run = db.get(OptionsRun, run_id)
            plan = db.get(OptionsPlan, run.plan_id)
            digest = run.digest or plan.digest
            dataset = _read_snapshot(db, digest) if digest else None
            script, program, settings = run.script, run.program, run.settings
        _update_worker(
            run_id, token, status="running", message="Preparing historical option candles."
        )
        if dataset is None:
            adapter = history.OptionsHistory(_cache_root(), _fyers_token(run.owner))
            dataset = adapter.prepare(
                plan.provider_plan,
                should_cancel=should_cancel,
                progress=lambda receipt: progress("preparing", receipt),
            )
            with session_factory.begin() as db:
                digest = _save_snapshot(db, dataset)
                db.execute(
                    update(OptionsPlan)
                    .where(
                        OptionsPlan.id == plan.id,
                        OptionsPlan.digest.is_(None),
                    )
                    .values(digest=digest, coverage={**plan.coverage, **dataset["coverage"]})
                )
        _update_worker(
            run_id,
            token,
            digest=digest,
            stage="replaying",
            message="Replaying OpenScript against the frozen candles.",
            progress={"percent": 0},
        )
        result = replay.replay_options(
            script,
            program,
            settings,
            dataset,
            should_cancel=should_cancel,
            progress=lambda done, total: progress(
                "replaying",
                {"percent": round(100 * done / max(total, 1)), "completed": done, "total": total},
            ),
        )
        with session_factory.begin() as db:
            published = db.execute(
                update(OptionsRun)
                .where(
                    OptionsRun.id == run_id,
                    OptionsRun.worker_token == token,
                    OptionsRun.cancel_requested.is_(False),
                )
                .values(
                    status="completed",
                    stage="saved",
                    message="Backtest saved.",
                    progress={"percent": 100},
                    summary=result["summary"],
                    result=result,
                    active_slot=None,
                    worker_token=None,
                    updated_at=time.time(),
                )
            )
            if published.rowcount != 1:
                raise replay.OptionsBacktestCancelled
    except LeaseLost:
        return
    except history.DataPending as exc:
        if should_cancel(force=True):
            _stop_worker(
                run_id, token, "cancelled", "Cancelled. History already downloaded remains cached."
            )
        else:
            _update_worker(
                run_id,
                token,
                status="paused",
                progress=exc.receipt,
                message=str(exc),
                worker_token=None,
                active_slot=None,
            )
    except (history.DataCancelled, replay.OptionsBacktestCancelled):
        _stop_worker(
            run_id, token, "cancelled", "Cancelled. Resume to reuse cached historical data."
        )
    except (ValueError, OptionsRequestError, replay.OptionsBacktestError) as exc:
        _stop_worker(run_id, token, "failed", str(exc))
    except Exception:
        logger.exception("Options historical replay failed for %s", run_id)
        _stop_worker(
            run_id, token, "failed", "Historical replay failed. Check the app log for details."
        )


if __name__ == "__main__" and len(sys.argv) == 3:
    execute_job(sys.argv[1], sys.argv[2])

"""Reviewed, persisted research journey over the ordinary bounded native worker.

HTTP only prepares/reviews/queues. Numerical work and configured-model decisions
belong to the existing worker; navigation or a disconnected browser owns no work.
"""

import json
import re
import time
from copy import deepcopy
from time import time as _deadline_clock

from sqlalchemy import select

from database.research_db import (
    ResearchExperiment,
    ResearchDecisionJob,
    ResearchJob,
    ResearchJourney,
    ResearchLibraryJob,
    ResearchLibraryRequest,
    ResearchPreparation,
    ResearchWorker,
)
from research.report_contract import fingerprint, settings_identity
from services import research_library as library
from services import research_preparation as preparation
from services import scanner_research_service as service

VERSION = "reviewed-research-journey-v1"
NO_RESULT = "None of the tested setups passed validation."
EXACT_SAVE_REQUIRED = (
    "Open an exact backtest of these settings before saving or comparing "
    "this automatic research choice."
)
ACTIVE_PHASES = ("preparing", "researching", "finalizing")
MAX_STATE_BYTES = 131072
HANDS_OFF_MODEL_ALLOWANCE = 24


def _continuation_model_budget(report, *, adaptive):
    from services import research_supervisor

    phase_limit = research_supervisor.ADAPTIVE_EXPERIMENT_LIMIT if adaptive else 3
    initial = report.get("hands_off_planning")
    if not initial:
        return phase_limit
    spent = initial.get("calls_spent")
    if type(spent) is not int or not 0 <= spent <= (14 if initial.get("recovery") else 12):
        raise ValueError("Invalid saved initial planning allowance")
    if initial.get("recovery"):
        from research.planning_recovery import accounting

        book = {
            "calls_spent": initial["normal_calls"],
            "records": {f"{r['fit']}:{r['index']}": r for r in initial["records"]},
        }
        if accounting(book, initial["recovery"])["spent"] != spent:
            raise ValueError("Saved correction allowance changed")
    return min(phase_limit, HANDS_OFF_MODEL_ALLOWANCE - spent)


def _put(row, state, phase=None):
    raw = service.encoded(state).decode()
    if len(raw.encode()) > MAX_STATE_BYTES:
        raise ValueError("Research journey metadata exceeds its supported size")
    row.state, row.updated_at = raw, time.time()
    if phase is not None:
        row.phase = phase


def _owned(db, owner, identifier):
    library._owned(db, owner, identifier)
    row = db.get(ResearchJourney, identifier)
    if row is None or row.owner != owner:
        raise LookupError("Research journey not found")
    return row, json.loads(row.state)


def _response(store, owner, identifier):
    return {
        **status(store, owner, identifier),
        "experiment": library.get_experiment(store, owner, identifier),
    }


def _duration(value):
    if type(value) is not int or not 1 <= value <= 1440:
        raise ValueError("Choose a whole number of minutes from 1 to 1440")
    return value


def _new_time_limit(minutes):
    return {"duration_minutes": minutes, "deadline_at": _deadline_clock() + 60 * minutes}


def deadline_elapsed(deadline):
    return deadline is not None and _deadline_clock() >= deadline


def _time_expired(state):
    deadline = (state.get("time_limit") or {}).get("deadline_at")
    return deadline_elapsed(deadline)


def timed_root(db, job):
    """Only the journey's own optimizer receives its wall-clock deadline."""
    rows = db.scalars(
        select(ResearchJourney)
        .join(ResearchLibraryJob, ResearchLibraryJob.experiment_id == ResearchJourney.experiment_id)
        .where(ResearchLibraryJob.job_id == job.id, ResearchJourney.owner == job.owner)
    )
    for row in rows:
        state = json.loads(row.state)
        if state.get("job_id") == job.id and state.get("time_limit"):
            return row, state["time_limit"]["deadline_at"]
    return None, None


def _park_time_limit(row, state):
    state["time_limit"]["deadline_at"] = None
    _put(row, state, "time_paused")


def _pause_due(store, owner, identifier, *, supervisor_id=None):
    with store.sessions.begin() as db:
        service.write_guard(db)
        row, state = _owned(db, owner, identifier)
        if row.phase != "researching" or not _time_expired(state):
            return False
        if supervisor_id:
            operation = db.get(ResearchDecisionJob, supervisor_id)
            if state.get("supervisor_id") != supervisor_id or not operation or operation.owner != owner:
                raise ValueError("Research continuation changed before its time pause")
            if operation.phase not in ("queued", "waiting", "applying", "deciding"):
                return False
            operation.phase, operation.claim_token, operation.claimed_at = "time_paused", None, None
            operation.updated_at = time.time()
        _park_time_limit(row, state)
        return True


def continuation_deadline(store, owner, study, supervisor_id):
    with store.sessions() as db:
        row = db.get(ResearchJourney, study)
        if row is None or row.owner != owner or row.phase != "researching":
            return None
        state = json.loads(row.state)
        if state.get("supervisor_id") == supervisor_id:
            return (state.get("time_limit") or {}).get("deadline_at")
    return None


def resume_time_limit(store, owner, identifier, data):
    library._object(data, {"duration_minutes", "request_id"}, "research time resume")
    minutes = _duration(data.get("duration_minutes"))
    token, request_hash = library._request({**data, "experiment_id": identifier}, "time_resume")

    def renew(db):
        row, state = _owned(db, owner, identifier)
        if library._previous(db, owner, token, request_hash):
            return
        if row.phase != "time_paused":
            raise ValueError("Only a time-paused study can be resumed here")
        if state.get("supervisor_id"):
            operation = db.get(ResearchDecisionJob, state["supervisor_id"])
            if not operation or operation.owner != owner or operation.phase != "time_paused":
                raise ValueError("The saved continuation is unavailable")
            operation.phase, operation.updated_at = "queued", time.time()
        state["time_limit"] = _new_time_limit(minutes)
        db.add(ResearchLibraryRequest(owner=owner, token=token, payload_hash=request_hash,
                                     experiment_id=identifier, kind="time_resume", job_id=state["job_id"]))
        _put(row, state, "researching")

    with store.sessions() as db:
        row, state = _owned(db, owner, identifier)
        repeated = bool(library._previous(db, owner, token, request_hash))
        if not repeated and row.phase != "time_paused":
            raise ValueError("Only a time-paused study can be resumed here")
        job = db.get(ResearchJob, state["job_id"])
        if not job or job.owner != owner:
            raise LookupError("The saved research run is unavailable")
    if not repeated:
        if job.status == "paused":
            service.resume(store, owner, job.id, timed_resume=renew)
        elif job.status == "completed":
            with store.sessions.begin() as db:
                service.write_guard(db)
                renew(db)
        else:
            raise ValueError("The saved research run has no time-pause checkpoint")
    return _response(store, owner, identifier)


def _style(portfolio):
    styles = {
        "intraday" if r["config"].get("trade_horizon") == "intraday" else "positional"
        for r in portfolio["strategies"]
    }
    if len(styles) != 1:
        raise ValueError("Choose one trading style for this study in Settings")
    return styles.pop()


def _guided_draft(draft):
    from research.execution_policy import normalize_limits, normalize_policy
    from services.research_playbook import intent

    result = deepcopy(draft)
    p = result["portfolio"]
    if not p.get("strategies") or any(r.get("type") != "signals" for r in p["strategies"]):
        raise ValueError("Choose saved scanner or CSV signals for automatic research")
    limits = normalize_limits({**p.get("risk_limits", {}), "version": "research-risk-limits-v3"})
    p["risk_limits"] = limits
    for row in p["strategies"]:
        policy = row.get("execution_policy", {})
        row["execution_policy"] = normalize_policy(
            {
                **policy,
                "version": "research-execution-aware-v5",
                "risk_limits": limits,
                "allocation_mode": policy.get("allocation_mode", "original"),
                "capacity_mode": policy.get("capacity_mode", "prior20_broker_reported"),
                "correlation_mode": policy.get("correlation_mode", "prior60_positive_080"),
            }
        )
    p["engine"] = "vectorbt"
    p["automatic_research"] = {
        "version": "automatic-hypotheses-v16",
        "history_policy": "available_history",
        "design_policy": "automatic_design_v1",
        "decision_policy": "automatic_decision_v1",
        "action_policy": "automatic_actions_v3",
        "planning_policy": "hands-off-fixed-signals-v1",
    }
    result["portfolio"] = intent(p, style=_style(p))
    result["optimizing"] = True
    # portfolio_payload owns the sampler/objective and recipe-derived full budget.
    result["optimization"] = deepcopy(
        result["portfolio"].get("optimization", result["optimization"])
    )
    return result


def _flow(value=None):
    from research.user_flow import normalize

    return normalize(value)


def _flow_draft(draft, flow):
    if flow["intent"] == "improve":
        return _guided_draft(draft)
    result = deepcopy(draft)
    portfolio = result["portfolio"]
    if portfolio.get("entry_conditions") or any(
        row.get("entry_condition") for row in portfolio["strategies"]
    ):
        raise ValueError("Replay starts from all original supplied scan signals")
    for key in ("automatic_research", "optimization", "validation"):
        portfolio.pop(key, None)
    for row in portfolio["strategies"]:
        row["search"] = {}
    result["optimizing"] = False
    return result


def prepare(store, owner, identifier, data):
    library._object(data, {"revision", "flow"}, "journey preparation")
    current = library.get_experiment(store, owner, identifier)
    if data.get("revision") != current["revision"]:
        raise library.RevisionConflict(current["revision"])
    with store.sessions() as db:
        prior = db.get(ResearchJourney, identifier)
        if prior and prior.owner != owner:
            raise LookupError("Research journey not found")
        running = bool(prior and prior.phase in ("researching", "finalizing", "awaiting_approval", "time_paused"))
        previous_flow = json.loads(prior.state).get("flow") if prior else None
    flow = _flow(data.get("flow", previous_flow))
    if running:
        return _response(store, owner, identifier)
    if (
        prior
        and prior.phase == "needs_action"
        and flow == _flow(previous_flow)
        and _resume_exact_search_save(store, owner, identifier)
    ):
        return _response(store, owner, identifier)
    if (
        prior
        and prior.phase == "needs_action"
        and (
            json.loads(prior.state).get("controller_update")
            or json.loads(prior.state).get("approved_plan", {}).get("controller_revision")
            == "research-controller-v2"
        )
    ):
        from services.research_hands_off import resume_updated_controller

        return resume_updated_controller(store, owner, identifier)
    draft = _flow_draft(current["draft"], flow)
    if draft != current["draft"]:
        # Preserve earlier user work before opting a pre-existing study in.
        if current["job_count"]:
            with store.sessions.begin() as db:
                parent = library._owned(db, owner, identifier)
                library._revision(parent, current["revision"])
                library._freeze(
                    db, parent, current["draft"], name="Before reviewed automatic research"
                )
        current = library.save_draft(
            store, owner, identifier, {"revision": current["revision"], "draft": draft}
        )
    draft_id = fingerprint(current["draft"])
    with store.sessions.begin() as db:
        service.write_guard(db)
        parent = library._owned(db, owner, identifier)
        library._revision(parent, current["revision"])
        row = db.get(ResearchJourney, identifier)
        same = False
        refresh_review = False
        history = []
        if row is not None:
            previous = json.loads(row.state)
            history = previous.get("history", [])[-24:]
            if previous.get("draft_id") == draft_id and (
                previous.get("flow") == flow
                or ("flow" not in data and previous.get("flow") is None)
            ):
                same = row.phase != "needs_action" or bool(previous.get("job_id"))
                if same and row.phase == "review" and not previous.get("job_id"):
                    plan = previous.get("plan") or {}
                    pointer = db.get(ResearchPreparation, identifier)
                    if pointer and pointer.owner != owner:
                        raise LookupError("Research preparation not found")
                    if (
                        plan.get("revision") != parent.revision
                        or (pointer and pointer.job_id != plan.get("preparation_job_id"))
                        or "readiness" not in plan.get("data", {})
                    ):
                        # A metadata edit or another native preparation can
                        # supersede a pre-Start review without changing its
                        # draft. Rebuild that review against the current pointer;
                        # never reacquire data or reset an admitted calculation.
                        previous.update(revision=parent.revision, plan=None, error=None)
                        _put(row, previous, "preparing")
                        refresh_review = True
        else:
            row = ResearchJourney(
                experiment_id=identifier,
                owner=owner,
                phase="preparing",
                state="{}",
                updated_at=time.time(),
            )
            db.add(row)
        if not same:
            _put(
                row,
                {
                    "version": VERSION,
                    "flow": flow,
                    "draft_id": draft_id,
                    "revision": parent.revision,
                    "plan": None,
                    "job_id": None,
                    "supervisor_id": None,
                    "result": None,
                    "error": None,
                    "retries": 0,
                    "history": history,
                },
                "preparing",
            )
    if same:
        if refresh_review:
            _review_ready(store, owner, identifier)
        return _response(store, owner, identifier)
    preparation.start(store, owner, identifier, {"revision": current["revision"]})
    _review_ready(store, owner, identifier)
    return _response(store, owner, identifier)


def edit_plan(store, owner, identifier, data):
    allowed = {
        "revision",
        "style",
        "capital",
        "order_size_pct",
        "hold_sessions",
        "stop_pct",
        "target_pct",
        "trailing_pct",
        "allocation_pct",
        "flow",
    }
    library._object(data, allowed, "research plan")
    current = library.get_experiment(store, owner, identifier)
    with store.sessions() as db:
        existing = db.get(ResearchJourney, identifier)
        if existing and existing.phase in ("researching", "finalizing", "awaiting_approval"):
            raise ValueError(
                "This run is already using its reviewed settings; edit the next version after it finishes"
            )
    draft = deepcopy(current["draft"])
    with store.sessions() as db:
        row = db.get(ResearchJourney, identifier)
        prior_flow = json.loads(row.state).get("flow") if row else None
    flow = _flow(data.get("flow", prior_flow))
    p = draft["portfolio"]
    style = data.get("style", _style(p))
    if style not in ("intraday", "positional"):
        raise ValueError("Choose intraday or positional in Settings")
    if "capital" in data:
        p["capital"] = data["capital"]
    for row in p["strategies"]:
        cfg = row["config"]
        for key in ("order_size_pct", "hold_sessions", "stop_pct", "target_pct", "trailing_pct"):
            if key in data:
                cfg[key] = data[key]
        if "allocation_pct" in data:
            row["allocation_pct"] = data["allocation_pct"]
        cfg["initial_capital"] = p["capital"]
        if style == "intraday":
            cfg.update(trade_horizon="intraday", exit_time=cfg.get("exit_time") or "15:15")
        else:
            for key in ("trade_horizon", "entry_time", "exit_time", "hold_minutes"):
                cfg.pop(key, None)
    saved = library.save_draft(
        store,
        owner,
        identifier,
        {"revision": data.get("revision"), "draft": _flow_draft(draft, flow)},
    )
    return prepare(store, owner, identifier, {"revision": saved["revision"], "flow": flow})


def _prepared(store, owner, identifier):
    p = preparation.status(store, owner, identifier)
    if not p["ready"]:
        return p, None, None
    job = service.get_job(store, owner, p["job_id"])
    bundle = service.read_artifact(store, job.result_artifact)
    return p, service.read_artifact(store, bundle["inputs_artifact"]), bundle["inputs_artifact"]


def _plan_readiness(evidence, contract, *, replay):
    """Describe frozen coverage and conservative limits before a calculation."""
    from research.portfolio_coverage import POLICY_VERSION
    from services.research_supervisor import fixed_signal_sample_bounds

    total = len(evidence["signals"])
    coverage = evidence.get("signal_coverage", {})
    counts = tuple(
        coverage.get(key) for key in ("eligible_signals", "pending_signals", "excluded_signals")
    )
    exclusions = coverage.get("exclusions")
    frozen_coverage = (
        evidence.get("frozen_prices") is True
        and coverage.get("policy_version") == POLICY_VERSION
        and all(type(count) is int and count >= 0 for count in counts)
        and sum(counts) == total
        and isinstance(exclusions, list)
        and counts[2] == len(exclusions)
        and all(isinstance(row, dict) and isinstance(row.get("symbol"), str) for row in exclusions)
    )
    eligible, pending, excluded = counts if frozen_coverage else (None, None, None)
    readiness = {
        "usable_signals": eligible,
        "pending_signals": pending,
        "stocks_with_excluded_signals": len({row["symbol"] for row in exclusions})
        if frozen_coverage
        else None,
        "minimum_sample": None,
        "independent_later_period_unavailable": False,
    }
    if replay or evidence.get("frozen_prices") is not True:
        return readiness

    recipe = evidence.get("automatic_recipe", {})
    bounds = fixed_signal_sample_bounds(recipe, {"contract": contract})
    if bounds is None or bounds[0] != total:
        return readiness

    # Pending rows are retained in the upper bound. Only the exact frozen
    # exclusions can take opportunities away before a candidate is run.
    maximum = total - excluded if excluded is not None else total
    if maximum < bounds[1]:
        readiness["minimum_sample"] = {"max_closed_trades": maximum, "required": bounds[1]}
    preflight = recipe["decision_preflight"]
    readiness["independent_later_period_unavailable"] = (
        preflight.get("validation_mode") == "exploratory_only"
        and preflight.get("independent_later_period_available") is False
    )
    return readiness


def _review_ready(store, owner, identifier):
    from services.research_memory import read as read_memory
    from services.research_playbook import describe

    with store.sessions() as db:
        row, state = _owned(db, owner, identifier)
        if row.phase != "preparing":
            return False
        current = library._owned(db, owner, identifier)
        if fingerprint(json.loads(current.draft)) != state["draft_id"]:
            return False
        revision = current.revision
    progress, evidence, inputs_id = _prepared(store, owner, identifier)
    if evidence is None:
        if progress["status"] in ("failed", "interrupted", "cancelled"):
            with store.sessions.begin() as db:
                row, current = _owned(db, owner, identifier)
                current["error"] = (
                    progress.get("error")
                    or "Preparation needs attention; saved progress is retained."
                )
                _put(row, current, "needs_action")
            return True
        return False
    p = evidence["portfolio"]
    flow = _flow(state.get("flow"))
    replay = flow["intent"] == "replay"
    if replay:
        body = {
            "version": "research-replay-contract-v1",
            "signal_policy": "fixed_signals",
            "settings_policy": "exact_reviewed_settings",
            "engine": p["engine"],
            "style": _style(p),
            "risk_limits": deepcopy(p.get("risk_limits", {})),
        }
        contract = {**body, "id": fingerprint(body)}
    else:
        contract = describe(p)
    coverage = evidence.get("signal_coverage", {})
    excluded = [
        {"symbol": r.get("symbol", ""), "reason": r.get("reason", "Unavailable price window")}
        for r in coverage.get("exclusions", [])[:100]
    ]
    dates = sorted({s["date"] for s in evidence["signals"]})
    cfg = p["strategies"][0]["config"]
    memory = read_memory(store, owner, identifier, inputs_artifact=inputs_id)
    plan = {
        "revision": revision,
        "style": _style(p),
        "contract": contract,
        "objective": {
            "id": "robust_improvement",
            "label": "Robust historical improvement",
            "reason": contract.get(
                "objective_reason",
                "Improve the supported account while retaining all risk, cost and stability checks.",
            ),
        },
        "engine": {
            "id": p["engine"],
            "label": "VectorBT",
            "reason": "Supports this signal, trading-style and full-validation programme; Optuna supplies the parameter search.",
        },
        "data": {
            "stocks": len({s["symbol"] for s in evidence["signals"]}),
            "signals": len(evidence["signals"]),
            "from": dates[0] if dates else None,
            "to": dates[-1] if dates else None,
            "eligible_signals": coverage.get("eligible_signals", len(evidence["signals"])),
            "excluded": excluded,
            "excluded_count": len(coverage.get("exclusions", [])),
            "readiness": _plan_readiness(evidence, contract, replay=replay),
        },
        "settings": {
            "capital": p["capital"],
            **{k: cfg[k] for k in ("order_size_pct", "hold_sessions", "stop_pct", "target_pct")},
        },
        "tests": [
            "Full supported parameter search",
            "Native affordability and risk checks",
            "Higher costs, nearby settings and chronological checks",
        ],
        "estimate": {
            "seconds": None,
            "label": "First matching run: a reliable time estimate is not available yet.",
        },
        "memory": {
            **memory,
            "considered": len(memory.get("entries", [])),
            "retest_reason": "New data requires fresh validation; previous findings guide the plan."
            if memory.get("entries")
            else "First research for this study.",
        },
        "inputs_artifact": inputs_id,
        "preparation_job_id": progress["job_id"],
        "draft_id": state["draft_id"],
        "budget": evidence.get("automatic_recipe", {}).get(
            "budget", {"proposals": 408, "max_simulations": 512}
        ),
    }
    if state.get("flow") is not None:
        plan["flow"] = flow
        plan["baseline_settings"] = deepcopy(p["strategies"])
    if replay:
        plan.update(
            objective={
                "id": "exact_replay",
                "label": "Replay all supplied signals",
                "reason": "Calculate the reviewed settings exactly once; no AI or parameter search.",
            },
            engine={
                "id": p["engine"],
                "label": p["engine"],
                "reason": "Run the selected engine with the exact reviewed settings.",
            },
            tests=["One exact native backtest", "Native affordability and risk checks"],
            budget={"proposals": 1, "max_simulations": 1},
        )
    if "flow" in state:
        plan["controller_revision"] = "research-controller-v2"
        if not replay and {"capital", "order_size_pct"}.intersection(flow["adjustable"]):
            plan["funding_phase"] = "initial-fit-funding-v1"
            plan["tests"][:2] = [
                "Native funding and trade sizing on the first training window",
                "Full supported parameter search",
            ]
        plan["model_allowance"] = {
            "normal_planning": 12,
            "known_rejection_corrections": 2,
            "total": 24,
        }
    plan["id"] = fingerprint(plan)
    with store.sessions.begin() as db:
        service.write_guard(db)
        row, current = _owned(db, owner, identifier)
        parent = library._owned(db, owner, identifier)
        if (
            row.phase != "preparing"
            or current["draft_id"] != state["draft_id"]
            or parent.revision != revision
        ):
            return False
        current.update(plan=plan, error=None)
        _put(row, current, "review")
    return True


def start(store, owner, identifier, data):
    from database import agent_db
    from services import research_notifications as notifications
    from services.agent import builder
    from services.research_portfolio import (
        resolve_inputs,
        validate_prepared_inputs,
        validate_submission,
    )

    library._object(
        data,
        {"revision", "plan_id", "request_id", "notification_channels", "duration_minutes"},
        "reviewed research start",
    )
    notification_channels = notifications.validate(data.get("notification_channels"))
    minutes = _duration(data["duration_minutes"]) if "duration_minutes" in data else None
    if not isinstance(data.get("request_id"), str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{8,128}", data["request_id"]
    ):
        raise ValueError("Supply a stable research request identity")
    with store.sessions() as db:
        row, state = _owned(db, owner, identifier)
        parent = library._owned(db, owner, identifier)
        repeated = (
            row.phase in ("researching", "finalizing", "awaiting_approval", "time_paused", "complete", "none")
            and state.get("start_request") == data["request_id"]
        )
        if repeated:
            if notification_channels != state.get("notification_channels", []):
                raise ValueError("This research request already has different notification choices")
            if minutes != state.get("start_duration_minutes"):
                raise ValueError("This research request already has a different duration")
            plan, draft = state["approved_plan"], json.loads(parent.draft)
        else:
            library._revision(parent, data.get("revision"))
            plan = state.get("plan")
            if (
                row.phase != "review"
                or not plan
                or plan["id"] != data.get("plan_id")
                or plan["revision"] != parent.revision
            ):
                raise ValueError("Review the current prepared plan before starting research")
            draft = json.loads(parent.draft)
            if fingerprint(draft) != plan["draft_id"]:
                raise ValueError("Settings changed; review the updated plan")
            pointer = db.get(ResearchPreparation, identifier)
            prepared_job = db.get(ResearchJob, pointer.job_id) if pointer else None
            if not prepared_job or prepared_job.status != "completed":
                raise ValueError("Data preparation must finish before research starts")
            if pointer.job_id != plan["preparation_job_id"]:
                raise ValueError("Prepared data changed; review the current plan")
    if repeated:
        return _response(store, owner, identifier)
    if any(not notifications.available(channel) for channel in notification_channels):
        raise ValueError("Enable the chosen notification channel in Alerts before starting")
    prepared = service.read_artifact(store, prepared_job.result_artifact)
    prepared_job_artifact = prepared_job.result_artifact
    if prepared.get("inputs_artifact") != plan["inputs_artifact"]:
        raise ValueError("Prepared data changed; review the current plan")
    replay = _flow(plan.get("flow"))["intent"] == "replay"
    if replay and minutes is not None:
        raise ValueError("Time limits are available for automatic research")
    model = None
    if not replay:
        try:
            model = builder.resolve_model()
        finally:
            agent_db.db_session.remove()
    evidence = resolve_inputs(store, owner, library.portfolio_payload(draft))
    spec = validate_submission(
        evidence,
        "portfolio_backtest" if replay else "portfolio_optimize",
        {"portfolio": evidence["portfolio"], "versions": evidence["versions"]},
    )
    approved_inputs = service.read_artifact(store, plan["inputs_artifact"])
    validate_prepared_inputs(store, approved_inputs, spec)
    if approved_inputs["signals"] != evidence["signals"]:
        raise ValueError("Signals changed; review the current data plan")
    # The reviewed snapshot is immutable. Pin it at admission, rather than let
    # a later cache/freshness miss silently acquire a different data set.
    checkpoint_state = {
        "phase": "calculation",
        "inputs_artifact": plan["inputs_artifact"],
        "calculation": None,
    }
    launch = {"revision": data["revision"], "request_id": data["request_id"]}
    request_body = {**launch, "experiment_id": identifier}
    if notification_channels:
        request_body["notification_channels"] = notification_channels
    if minutes is not None:
        request_body["duration_minutes"] = minutes
    token, request_hash = library._request(request_body, "run")

    def guard(db, parent):
        row, current = _owned(db, owner, identifier)
        if row.phase != "review" or current.get("plan", {}).get("id") != plan["id"]:
            raise ValueError("The reviewed plan changed before admission")
        pointer = db.get(ResearchPreparation, identifier)
        if not pointer or pointer.job_id != plan["preparation_job_id"]:
            raise ValueError("Prepared data changed before admission")
        prepared_job = db.get(ResearchJob, pointer.job_id)
        if not prepared_job or prepared_job.result_artifact != prepared_job_artifact:
            raise ValueError("Prepared evidence changed before admission")

    def publish(db, parent, version, job_id):
        row, current = _owned(db, owner, identifier)
        current.update(
            job_id=job_id,
            start_request=data["request_id"],
            approved_plan=deepcopy(plan),
            notification_channels=notification_channels,
            error=None,
        )
        if model is not None:
            current.update(model_id=model.id, model_name=model.litellm_id)
        else:
            current.pop("model_id", None)
            current.pop("model_name", None)
        if minutes is not None:
            current.update(time_limit=_new_time_limit(minutes), start_duration_minutes=minutes)
        _put(row, current, "researching")
        notifications.register(db, owner, identifier, data["request_id"], notification_channels)

    library._enqueue(
        store,
        owner,
        identifier,
        launch,
        token,
        request_hash,
        draft,
        evidence,
        admission_guard=guard,
        publication_hook=publish,
        initial_checkpoint_state=checkpoint_state,
    )
    return _response(store, owner, identifier)


def _decision_settings(report):
    """Small settings-only view; never promotes blocked-account performance."""
    values = {(None, "capital"): report.get("summary", {}).get("initial_capital")}
    for strategy in report.get("strategies", []):
        identifier = strategy["id"]
        config = strategy.get("config", {})
        policy = strategy.get("execution_policy", {})
        values[(identifier, "allocation_pct")] = strategy.get("allocation_pct")
        for key in (
            "order_size_pct",
            "hold_sessions",
            "hold_minutes",
            "stop_pct",
            "target_pct",
            "trailing_enabled",
            "trailing_pct",
        ):
            values[(identifier, key)] = config.get(key)
        for key in ("exit_mode", "allocation_mode", "atr_stop_multiple", "atr_target_multiple"):
            values[(identifier, key)] = policy.get(key)
    return values


def _decision_display(store, owner, current, decision, proposal):
    """Declare intent separately from settings bound to a completed native report."""
    from services import research_supervisor as supervisor
    from services.research_learning_feedback import decision_measurement

    experiment = proposal.get("experiment", proposal.get("playbook", {}))
    item = {**decision, **proposal, **experiment}
    if decision.get("stop_review") is not None:
        # Preserve partial-review progress on this exact decision. A later
        # completed aggregate must not make an earlier review look like a stop.
        item["stop_review"] = deepcopy(decision["stop_review"])
    if not proposal:
        return item
    item["settings_change"] = {"status": "proposed", "rows": []}
    if not proposal.get("job_id"):
        return item
    try:
        job = service.get_job(store, owner, proposal["job_id"])
        if job.status != "completed" or not job.result_artifact:
            return item
        bundle = service.read_artifact(store, job.result_artifact)
        if bundle.get("job_id") != job.id:
            raise ValueError("The saved research job binding changed")
        report = bundle["result"]
        conclusion = supervisor._verified_conclusion(
            report, current["id"], proposal["id"], current["root_job_id"], store, owner
        )
        diagnosis = proposal.get("decision_diagnosis")
        source_report = None
        if conclusion["outcome"] == "blocked":
            item["settings_change"]["status"] = "blocked"
        else:
            seed = service.get_job(store, owner, proposal["seed_job_id"])
            if seed.status != "completed" or seed.result_artifact != proposal["source_result_artifact"]:
                raise ValueError("The saved comparison source changed")
            source = service.read_artifact(store, seed.result_artifact)
            if source.get("job_id") != seed.id:
                raise ValueError("The saved comparison job binding changed")
            source_report = source["result"]
            if seed.id != current["root_job_id"]:
                prior = next(p for p in current["proposals"] if p.get("job_id") == seed.id)
                supervisor._verified_conclusion(
                    source_report, current["id"], prior["id"], current["root_job_id"], store, owner
                )
            before, after = _decision_settings(source_report), _decision_settings(report)
            names = {row["id"]: row.get("name") or row["id"] for row in report["strategies"]}
            item["settings_change"] = {
                "status": "verified",
                "rows": [
                    {
                        "strategy_id": identifier,
                        "strategy": names.get(identifier, "Account"),
                        "field": field,
                        "before": before.get((identifier, field)),
                        "after": value,
                    }
                    for (identifier, field), value in after.items()
                    if value != before.get((identifier, field))
                ],
            }
        if diagnosis and diagnosis.get("origin_job_id") == proposal.get("seed_job_id"):
            item["diagnosis"] = diagnosis
            measured = decision_measurement(report, diagnosis, source=source_report)
            if measured:
                item["measurement"] = measured
        if isinstance(bundle.get("trade_resampling"), dict):
            item["trade_resampling"] = bundle["trade_resampling"]
    except (ValueError, LookupError, KeyError, StopIteration, TypeError):
        # A stale/unbound report must never make intent look like a tested setting.
        item["settings_change"] = {"status": "unavailable", "rows": []}
    return item


def _link_measured_follow_ups(decisions):
    """Show only explicit source links to subsequently submitted diagnoses."""
    measured = {}
    for item in decisions:
        diagnosis = item.get("decision_diagnosis") or {}
        origin = diagnosis.get("origin_job_id")
        reference = diagnosis.get("target_ref")
        if (
            origin in measured and item.get("job_id") and item.get("seed_job_id") == origin
            and diagnosis.get("version") == "research-failure-diagnosis-v1"
            and isinstance(reference, str) and "/" in reference
        ):
            measured[origin].setdefault("follow_up_check", reference.split("/", 1)[1])
        if item.get("job_id") and item.get("measurement"):
            measured[item["job_id"]] = item["measurement"]


def status(store, owner, identifier):
    from services import research_notifications
    from services import research_supervisor as supervisor

    notification_status = []
    with store.sessions() as db:
        parent = library._owned(db, owner, identifier)
        row = db.get(ResearchJourney, identifier)
        if row is None:
            empty = {
                "version": VERSION,
                "phase": "preparing",
                "revision": parent.revision,
                "preparation": None,
                "plan": None,
                "run": None,
                "decisions": [],
                "result": None,
                "can_start": False,
                "error": None,
                "flow": _flow(),
                "pending_approval": None,
            }
        elif row.owner != owner:
            raise LookupError("Research journey not found")
        else:
            phase, state, revision = row.phase, json.loads(row.state), parent.revision
            if state.get("notification_channels"):
                notification_status = research_notifications.status(
                    db, owner, identifier, state.get("start_request")
                )
    if row is None:
        empty["preparation"] = preparation.status(store, owner, identifier)
        return empty
    run = None
    if state.get("job_id"):
        exact_job = state.get("exact_account", {}).get("job_id")
        job = service.get_job(store, owner, exact_job or state["job_id"])
        receipt = service.job_receipt(store, job, experiment_id=identifier)
        run = {
            "job_id": job.id,
            "status": job.status,
            "progress": job.progress,
            "stage": receipt.get("counts", {}).get("stage", "Researching"),
            "activity": receipt.get("activity"),
        }
    decisions = deepcopy(state.get("planning_decisions", []))
    stopping = None
    stop_review = None
    if state.get("supervisor_id"):
        current = supervisor.status(
            store, owner, state["supervisor_id"], conversation_id="journey:" + identifier
        )
        stopping = deepcopy(current.get("stopping"))
        stop_review = deepcopy(current.get("automation", {}).get("stop_review"))
        decisions += [
            _decision_display(store, owner, current, d, proposal)
            for d in current.get("automation", {}).get("decisions", [])
            for proposal in [
                next(
                    (
                        p
                        for p in current["proposals"]
                        if p["remedy"] == d.get("remedy")
                        and (
                            p.get("candidate", {}).get("id") == d.get("candidate_id")
                            if d.get("candidate_id")
                            else not p.get("candidate")
                        )
                    ),
                    {},
                )
            ]
        ]
        _link_measured_follow_ups(decisions)
        pending = next(
            (p for p in current["proposals"] if p.get("job_id") and not p.get("outcome")), None
        )
        if pending:
            job = service.get_job(store, owner, pending["job_id"])
            run = {
                "job_id": job.id,
                "status": job.status,
                "progress": job.progress,
                "stage": "Validating changed settings",
                "activity": None,
            }
    return {
        "version": VERSION,
        "phase": phase,
        "revision": revision,
        "preparation": preparation.status(store, owner, identifier),
        "plan": state.get("plan"),
        "run": run,
        "decisions": decisions,
        "result": state.get("result"),
        "stopping": stopping,
        "stop_review": stop_review,
        "can_start": phase == "review"
        and bool(state.get("plan"))
        and revision == state["plan"]["revision"],
        "error": state.get("error"),
        "notification_channels": state.get("notification_channels", []),
        "notifications": notification_status,
        "flow": _flow(state.get("flow") or state.get("approved_plan", {}).get("flow")),
        "pending_approval": state.get("pending_approval"),
        "time_limit": state.get("time_limit"),
    }


def approve_plan(store, owner, identifier, data):
    from services.research_hands_off import resolve_approval

    library._object(data, {"revision", "approval_id", "decision"}, "research approval")
    if data.get("decision") not in ("approve", "reject"):
        raise ValueError("Choose approve or reject for this research proposal")
    if not isinstance(data.get("approval_id"), str) or not re.fullmatch(
        r"[a-f0-9]{64}", data["approval_id"]
    ):
        raise ValueError("Choose the current research approval")
    with store.sessions() as db:
        row, state = _owned(db, owner, identifier)
        library._revision(library._owned(db, owner, identifier), data.get("revision"))
        pending = state.get("pending_approval")
        repeated = (
            pending is None
            and state.get("approval_decisions", {}).get(data["approval_id"]) == data["decision"]
        )
        if not repeated and (
            row.phase != "awaiting_approval"
            or not pending
            or pending.get("id") != data.get("approval_id")
            or pending.get("job_id") != state.get("job_id")
        ):
            raise ValueError("This research approval is stale; review the current request")
    resolve_approval(store, owner, identifier, data)
    return _response(store, owner, identifier)


def _finish(store, owner, identifier, result, *, accepted=False):
    replay = result.get("kind") == "replay"
    if replay and accepted:
        raise ValueError("An exact replay cannot be labelled a validated research winner")
    actual_inputs = None
    if result.get("job_id"):
        job = service.get_job(store, owner, result["job_id"])
        if job.result_artifact:
            bundle = service.read_artifact(store, job.result_artifact)
            actual_inputs = bundle.get("inputs_artifact")
            if bundle.get("job_id") == job.id and isinstance(bundle.get("trade_resampling"), dict):
                result = {**result, "trade_resampling": bundle["trade_resampling"]}
    with store.sessions.begin() as db:
        service.write_guard(db)
        row, state = _owned(db, owner, identifier)
        user_stopped = (
            not accepted
            and not replay
            and any(v == "reject" for v in state.get("approval_decisions", {}).values())
        )
        if user_stopped:
            result = {**result, "kind": "stopped"}
        state.update(
            result={
                **result,
                "accepted": accepted,
                "headline": "Exact replay saved"
                if replay
                else (
                    "You stopped research"
                    if user_stopped
                    else ("Historically validated research result" if accepted else NO_RESULT)
                ),
            },
            error=None,
        )
        plan = state.get("approved_plan") or state.get("plan") or {}
        record = {
            "job_id": result.get("job_id"),
            "inputs_artifact": actual_inputs or plan.get("inputs_artifact"),
            "prepared_inputs_artifact": plan.get("inputs_artifact"),
            "contract_id": plan.get("contract", {}).get("id"),
            "outcome": "replay"
            if replay
            else ("stopped" if user_stopped else ("validated" if accepted else "rejected")),
            "reasons": []
            if accepted or replay
            else (
                [result.get("stopping_reason", "You stopped research")]
                if user_stopped
                else [NO_RESULT]
            ),
            "updated_at": time.time(),
        }
        state["history"] = [
            r for r in state.get("history", []) if r.get("job_id") != record["job_id"]
        ][-23:] + [record]
        _put(row, state, "complete" if accepted or replay else "none")


def _link(store, owner, identifier, job_id):
    with store.sessions.begin() as db:
        service.write_guard(db)
        library._owned(db, owner, identifier)
        job = db.get(ResearchJob, job_id)
        if not job or job.owner != owner:
            raise LookupError("Research result not found")
        if db.get(ResearchLibraryJob, (identifier, job_id)) is None:
            db.add(
                ResearchLibraryJob(
                    experiment_id=identifier,
                    job_id=job_id,
                    role="automatic",
                    created_at=time.time(),
                )
            )


def _advance(store, owner, identifier):
    from services import research_supervisor as supervisor

    with store.sessions() as db:
        row, state = _owned(db, owner, identifier)
        phase = row.phase
        if phase not in ("preparing", "researching", "finalizing"):
            return False
    if phase == "preparing":
        return _review_ready(store, owner, identifier)
    if state.get("supervisor_id"):
        current = supervisor.status(
            store, owner, state["supervisor_id"], conversation_id="journey:" + identifier
        )
        for p in current["proposals"]:
            if p.get("job_id"):
                _link(store, owner, identifier, p["job_id"])
        if current["automatic_phase"] not in ("completed", "stopped", "cancelled"):
            if _time_expired(state) and current["status"] not in ("accepted", "saved"):
                pending = next(
                    (p["job_id"] for p in current["proposals"] if p.get("job_id") and not p.get("outcome")),
                    None,
                )
                # A continuation is an indivisible validation experiment. Its
                # admitted account runs to completion before the next decision.
                if not pending or service.get_job(store, owner, pending).status not in service.ACTIVE:
                    return _pause_due(store, owner, identifier, supervisor_id=state["supervisor_id"])
            return False
        if current.get("saved_result"):
            saved = current["saved_result"]
            opened = supervisor.reopen_result(
                store, owner, current["id"], conversation_id="journey:" + identifier
            )
            if not (
                opened["verification"]["matched"]
                and opened["verification"]["new_calculations"] == 0
            ):
                raise ValueError("Saved research result did not reopen exactly")
            _finish(
                store,
                owner,
                identifier,
                {
                    "job_id": current["accepted_job_id"],
                    "experiment_id": identifier,
                    "choice_id": saved["choice_id"],
                    "before": state.get("baseline", {}),
                    "after": opened["summary"],
                    "verification": opened["verification"],
                },
                accepted=True,
            )
        elif current.get("automation", {}).get("attention"):
            with store.sessions.begin() as db:
                row, fresh = _owned(db, owner, identifier)
                fresh["error"] = current["automation"]["attention"]
                _put(row, fresh, "needs_action")
        else:
            last = next(
                (p["job_id"] for p in reversed(current["proposals"]) if p.get("job_id")),
                state["job_id"],
            )
            job = service.get_job(store, owner, last)
            report = (
                service.read_artifact(store, job.result_artifact)["result"]
                if job.result_artifact
                else {}
            )
            _finish(
                store,
                owner,
                identifier,
                {
                    "job_id": job.id,
                    "experiment_id": identifier,
                    "before": state.get("baseline", {}),
                    "after": report.get("summary", {}),
                    "verification": _reopen_native(store, owner, job.id),
                    "stopping_reason": current.get("stopping_reason"),
                    "stopping": deepcopy(current.get("stopping")),
                },
            )
        return True
    job = service.get_job(store, owner, state["job_id"])
    if job.status in service.ACTIVE:
        return False
    if phase == "researching" and job.status in ("paused", "completed") and _time_expired(state):
        if _pause_due(store, owner, identifier):
            return True
    if job.status in ("failed", "interrupted") and state.get("retries", 0) < 1:
        try:
            service.resume(store, owner, job.id)
        except (ValueError, LookupError):
            pass
        else:
            with store.sessions.begin() as db:
                row, current = _owned(db, owner, identifier)
                current["retries"] = current.get("retries", 0) + 1
                _put(row, current)
            return True
    if job.status != "completed":
        with store.sessions.begin() as db:
            row, current = _owned(db, owner, identifier)
            current["error"] = (
                job.error or "Research stopped. Saved progress is retained; resume it from the run."
            )
            _put(row, current, "needs_action")
        return True
    bundle = service.read_artifact(store, job.result_artifact)
    report = bundle["result"]
    if _flow(state.get("approved_plan", {}).get("flow"))["intent"] == "replay":
        if bundle.get("kind") != "portfolio_backtest" or report.get("automatic_research"):
            raise ValueError("An exact replay must retain one native backtest without optimization")
        _finish(
            store,
            owner,
            identifier,
            {
                "kind": "replay",
                "job_id": job.id,
                "experiment_id": identifier,
                "before": {},
                "after": report["summary"],
                "verification": _reopen_native(store, owner, job.id),
            },
        )
        return True
    findings = report.get("automatic_research", {})
    if report.get("hands_off_planning"):
        with store.sessions.begin() as db:
            row, fresh = _owned(db, owner, identifier)
            for decision in fresh.get("planning_decisions", []):
                if not decision.get("planning"):
                    continue
                record = next(
                    (
                        r
                        for r in report["hands_off_planning"]["records"]
                        if r.get("plan", {}).get("id") == decision["planning"]["id"]
                    ),
                    {},
                )
                decision["settings_change"] = {
                    "status": "tested"
                    if decision["planning"]["action"] == "search"
                    and record.get("tested_proposals", 0)
                    else "proposed",
                    "rows": [],
                }
            _put(row, fresh)
    if findings.get("hands_off_stopped"):
        _finish(
            store,
            owner,
            identifier,
            {
                "job_id": job.id,
                "experiment_id": identifier,
                "before": findings.get("baseline", {}),
                "after": report["summary"],
                "verification": _reopen_native(store, owner, job.id),
                "stopping_reason": report["hands_off_planning"]["stop_reason"],
            },
        )
        return True
    if findings.get("operating_validation", {}).get("historically_validated"):
        return _save_search_result(store, owner, identifier, state, job, bundle)
    plan = state["approved_plan"]
    adaptive = findings.get("recipe", {}).get("validation_mode") == "exploratory_only"
    result = supervisor.start_automatic(
        store,
        owner,
        job.id,
        conversation_id="journey:" + identifier,
        request_id="journey_" + plan["id"][:48],
        max_experiments=supervisor.ADAPTIVE_EXPERIMENT_LIMIT
        if adaptive
        else supervisor.CONCRETE_EXPERIMENT_LIMIT,
        max_model_calls=_continuation_model_budget(report, adaptive=adaptive),
        model_id=state["model_id"],
        research_context={
            "experiment_id": identifier,
            "inputs_artifact": bundle["inputs_artifact"],
            "contract": plan["contract"],
            **(
                {"flow": plan["flow"], "baseline_settings": plan["baseline_settings"]}
                if "flow" in plan
                else {}
            ),
        },
        experiment_policy=supervisor.EXPERIMENT_POLICY,
        continuation_policy=supervisor.ADAPTIVE_POLICY if adaptive else None,
    )
    with store.sessions.begin() as db:
        row, fresh = _owned(db, owner, identifier)
        fresh.update(
            supervisor_id=result["id"], baseline=findings.get("baseline", report.get("summary", {}))
        )
        _put(row, fresh, "researching")
    return True


def _reopen_native(store, owner, job_id):
    """Reopen immutable saved evidence twice; never calculate to manufacture proof."""
    job = service.get_job(store, owner, job_id)
    if job.status != "completed" or not job.result_artifact:
        raise ValueError("A completed saved result is required")
    first = service.read_artifact(store, job.result_artifact)
    again = service.read_artifact(store, job.result_artifact)
    matched = fingerprint(first) == job.result_artifact == fingerprint(again)
    if not matched:
        raise ValueError("Saved research result changed during reopening")
    return {
        "matched": True,
        "new_calculations": 0,
        "result_artifact": job.result_artifact,
        "settings_id": settings_identity(again["result"]["strategies"]),
    }


def _reserve_exact_search_account(
    store, owner, identifier, job, bundle, validation, *, recover=False
):
    """Debit one durable reconstruction account without modifying search evidence."""
    if fingerprint(bundle) != job.result_artifact or bundle.get("job_id") != job.id:
        raise ValueError("The validated search artifact no longer matches its native job")
    findings = bundle["result"]["automatic_research"]
    counts = findings["counts"]
    pin = {
        "parent_job_id": job.id,
        "parent_result_artifact": job.result_artifact,
        "inputs_artifact": bundle["inputs_artifact"],
        "config_id": validation["config_id"],
        "validation_id": validation["id"],
        "parent_reserved": counts["attempts_reserved"],
        "parent_completed": counts["simulations"],
        "limit": 512,
    }
    with store.sessions.begin() as db:
        service.write_guard(db)
        row, fresh = _owned(db, owner, identifier)
        actual = db.get(ResearchJob, job.id)
        if (
            fresh.get("job_id") != job.id
            or not actual
            or actual.owner != owner
            or actual.status != "completed"
            or actual.result_artifact != job.result_artifact
        ):
            raise ValueError("The validated search changed before exact-account admission")
        if recover and (
            row.phase != "needs_action"
            or fresh.get("error") != EXACT_SAVE_REQUIRED
            or not fresh.get("start_request")
        ):
            raise ValueError("This research stop does not admit automatic exact-account recovery")
        prior = fresh.get("exact_account")
        if prior:
            if any(prior.get(key) != value for key, value in pin.items()):
                raise ValueError(
                    "The exact-account reservation no longer matches the validated search"
                )
            if (
                type(prior.get("reserved_accounts")) is not int
                or prior["reserved_accounts"] != 1
                or type(prior.get("completed_accounts")) is not int
                or prior["completed_accounts"] not in (0, 1)
                or prior["parent_reserved"] + prior["reserved_accounts"] > prior["limit"]
            ):
                raise ValueError("The exact-account reservation exceeds its recorded allowance")
        else:
            if counts["attempts_reserved"] + 1 > pin["limit"]:
                raise ValueError(
                    "The remaining 512-account allowance cannot fund an exact saved result"
                )
            fresh["exact_account"] = {
                **pin,
                "reserved_accounts": 1,
                "completed_accounts": 0,
                "job_id": None,
            }
        fresh["error"] = None
        _put(row, fresh, "finalizing")
        return deepcopy(fresh["exact_account"])


def _resume_exact_search_save(store, owner, identifier):
    """Recover only the previously admitted, fully validated missing-exact path."""
    from services.research_playbook import validate_full_search_result

    with store.sessions() as db:
        parent = library._owned(db, owner, identifier)
        row, state = _owned(db, owner, identifier)
        if (
            row.phase != "needs_action"
            or state.get("error") != EXACT_SAVE_REQUIRED
            or state.get("draft_id") != fingerprint(json.loads(parent.draft))
        ):
            return False
    job = service.get_job(store, owner, state["job_id"])
    if job.status != "completed" or not job.result_artifact:
        return False
    bundle = service.read_artifact(store, job.result_artifact)
    validation = validate_full_search_result(bundle["result"], state["approved_plan"]["contract"])
    _reserve_exact_search_account(store, owner, identifier, job, bundle, validation, recover=True)
    return True


def _exact_search_account(store, owner, identifier, job, bundle, validation):
    from services import research_candidates as candidates
    from services.research_validation import canonical_source

    reservation = _reserve_exact_search_account(store, owner, identifier, job, bundle, validation)
    # The native candidate link is unique per parent/settings/period. A crash
    # between its admission and the journey update reuses that same queued job.
    receipt = candidates.prepare(store, owner, job.id, validation["config_id"])
    exact_id = receipt.get("report_job_id")
    if not exact_id:
        raise ValueError(
            receipt.get("error") or "The validated candidate has no exact native report"
        )
    with store.sessions.begin() as db:
        row, fresh = _owned(db, owner, identifier)
        pin = fresh["exact_account"]
        if pin.get("job_id") not in (None, exact_id) or any(
            pin.get(key) != value for key, value in reservation.items() if key != "job_id"
        ):
            raise ValueError("The exact-account job changed during admission")
        pin["job_id"] = exact_id
        _put(row, fresh)
    exact = service.get_job(store, owner, exact_id)
    if exact.status in service.ACTIVE:
        return None
    if exact.status != "completed" or not exact.result_artifact:
        raise ValueError(
            exact.error
            or "The exact-account backtest did not finish; saved search evidence is retained"
        )
    source, config_id = canonical_source(store, owner, identifier, exact.id)
    if source.id != exact.id or config_id != validation["config_id"]:
        raise ValueError("The exact native report does not match the validated search settings")
    exact_bundle = service.read_artifact(store, exact.result_artifact)
    proof = exact_bundle["result"].get("candidate_report", {})
    if (
        exact_bundle.get("kind") != "portfolio_backtest"
        or exact_bundle["result"].get("automatic_research")
        or proof.get("study_job_id") != job.id
        or proof.get("parent_result_artifact") != job.result_artifact
        or proof.get("config_id") != validation["config_id"]
        or proof.get("verification", {}).get("summary") != "matched"
        or exact_bundle["result"]["summary"]["initial_capital"] != validation["capital"]
    ):
        raise ValueError(
            "The exact native account does not retain the validated capital and settings"
        )
    with store.sessions.begin() as db:
        row, fresh = _owned(db, owner, identifier)
        fresh["exact_account"]["completed_accounts"] = 1
        _put(row, fresh)
        accounting = deepcopy(fresh["exact_account"])
    return exact, exact_bundle, accounting


def _save_search_result(store, owner, identifier, state, job, bundle):
    """Use native Keep/choose gates; never forge a supervisor validation wrapper."""
    from database.research_db import ResearchChosenRequest, ResearchDecisionRequest
    from services import research_chosen_setups as chosen
    from services import research_decisions as decisions
    from services import research_mcp as mcp
    from services.research_playbook import validate_full_search_result

    report = bundle["result"]
    validation = validate_full_search_result(report, state["approved_plan"]["contract"])
    exact = _exact_search_account(store, owner, identifier, job, bundle, validation)
    if exact is None:
        return False
    saved_job, _, accounting = exact
    expected = {"result_artifact": saved_job.result_artifact, "analysis_artifact": None}
    context = decisions.direct_context(
        store, owner, identifier, saved_job.id, expected_report=expected
    )
    revision = (context.get("current") or {}).get("revision", 0)
    token = "journey_save_" + state["approved_plan"]["id"][:40]
    with store.sessions() as db:
        prior = db.get(ResearchDecisionRequest, (owner, token + "_keep"))
        if prior:
            revision = json.loads(prior.payload)["revision"]
    kept = decisions.save_direct_decision(
        store,
        owner,
        identifier,
        saved_job.id,
        {
            "request_id": token + "_keep",
            "revision": revision,
            "state": "keep",
            "reason": "Exact native operating account passed all historical validation; not independent market evidence.",
            "expected_report": expected,
        },
    )
    current = chosen.context(store, owner, identifier)
    revision = current["revision"]
    with store.sessions() as db:
        prior = db.get(ResearchChosenRequest, (owner, token + "_choose"))
        if prior:
            revision = json.loads(prior.payload)["revision"]
    saved = mcp.save_chosen_result(
        store,
        owner,
        identifier,
        decision_id=kept["decision"]["id"],
        event_id=kept["event"]["id"],
        name="Best validated research result",
        revision=revision,
        request_id=token + "_choose",
    )
    opened = mcp.reopen_chosen_result(store, owner, identifier, saved["choice"]["id"])
    if not opened["verification"]["matched"] or opened["verification"]["new_calculations"] != 0:
        raise ValueError("Saved research result did not reopen exactly")
    _finish(
        store,
        owner,
        identifier,
        {
            "job_id": saved_job.id,
            "experiment_id": identifier,
            "choice_id": saved["choice"]["id"],
            "before": report["automatic_research"].get("baseline", {}),
            "after": opened["summary"],
            "verification": opened["verification"],
            "validation": validation,
            "exact_account": accounting,
            **(
                {
                    "trade_resampling": bundle["trade_resampling"],
                    "trade_resampling_source": "initial_search",
                }
                if bundle.get("job_id") == job.id and isinstance(bundle.get("trade_resampling"), dict)
                else {}
            ),
        },
        accepted=True,
    )
    return True


def run_one(store, worker_token, *, stop_requested=None):
    if stop_requested and stop_requested():
        return False
    with store.sessions() as db:
        lease = db.get(ResearchWorker, 1)
        if lease is None or lease.token != worker_token or time.time() - lease.heartbeat > 120:
            raise ValueError("Research journey requires its active worker lease")
        rows = [
            (r.experiment_id, r.owner)
            for r in db.scalars(
                select(ResearchJourney)
                .where(ResearchJourney.phase.in_(ACTIVE_PHASES))
                .order_by(ResearchJourney.updated_at)
                .limit(16)
            )
        ]
    for identifier, owner in rows:
        try:
            if _advance(store, owner, identifier):
                return True
        except (ValueError, LookupError) as error:
            with store.sessions.begin() as db:
                row, state = _owned(db, owner, identifier)
                state["error"] = str(error)[:500]
                _put(row, state, "needs_action")
            return True
    return False

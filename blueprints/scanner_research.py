"""App-authenticated research routes, independent of broker-token validity."""

from flask import Blueprint, Response, current_app, jsonify, request, session
from sqlalchemy import func, select

from database.research_db import ResearchJob, ResearchStore, ResearchWorker
from services import research_archive as archive
from services import research_baselines as baselines
from services import research_candidates as candidates
from services import research_chartink as chartink
from services import research_chosen_setups as chosen_setups
from services import research_comparisons as comparisons
from services import research_decisions as decisions
from services import research_journey as journey
from services import research_library as library
from services import research_live_progress as live_progress
from services import research_method_coverage as method_coverage
from services import research_partial_study as partial_study
from services import research_preferences as preferences
from services import research_preparation as preparation
from services import research_shortlist as shortlist
from services import research_study_activity as study_activity
from services import research_tradeoffs as tradeoffs
from services import research_validation as validation
from services import scanner_research_service as service
from utils.logging import get_logger

logger = get_logger(__name__)
scanner_research_bp = Blueprint("scanner_research", __name__, url_prefix="/scanner-research/api")


@scanner_research_bp.record_once
def configure(state):
    store = ResearchStore(state.app.config.get("RESEARCH_DATA_DIR"))
    store.initialize()
    archive.configure(store, state.app)
    state.app.extensions["research_store"] = store


@scanner_research_bp.before_request
def authenticated():
    # Matches OpenAlgo app-account APIs; no broker check or token refresh.
    if not session.get("user"):
        return jsonify(message="Sign in to OpenAlgo to access research"), 401


@scanner_research_bp.errorhandler(ValueError)
def invalid(error):
    return jsonify(message=str(error)), 400


@scanner_research_bp.errorhandler(LookupError)
def missing(error):
    return jsonify(message=str(error)), 404


@scanner_research_bp.errorhandler(library.RevisionConflict)
def library_conflict(error):
    return jsonify(message=str(error), code="revision_conflict", revision=error.revision), 409


@scanner_research_bp.errorhandler(shortlist.ShortlistConflict)
def shortlist_conflict(error):
    return jsonify(
        message=str(error), code="shortlist_revision_conflict", current=error.current
    ), 409


@scanner_research_bp.errorhandler(comparisons.ComparisonConflict)
def comparison_conflict(error):
    return jsonify(
        message=str(error), code="comparison_revision_conflict", current=error.current
    ), 409


@scanner_research_bp.errorhandler(comparisons.ComparisonRequestConflict)
def comparison_request_conflict(error):
    return jsonify(message=str(error), code="comparison_request_conflict"), 409


@scanner_research_bp.errorhandler(preferences.PreferencesConflict)
def report_preferences_conflict(error):
    return jsonify(
        message=str(error), code="report_preferences_conflict", current=error.current
    ), 409


@scanner_research_bp.errorhandler(decisions.DecisionConflict)
def decision_revision_conflict(error):
    return jsonify(
        message=str(error), code="decision_revision_conflict", current=error.current
    ), 409


@scanner_research_bp.errorhandler(decisions.DecisionRequestConflict)
def decision_request_conflict(error):
    return jsonify(message=str(error), code="decision_request_conflict"), 409


@scanner_research_bp.errorhandler(decisions.DecisionEvidenceChanged)
def decision_evidence_changed(error):
    return jsonify(message=str(error), code="decision_evidence_changed"), 409


@scanner_research_bp.errorhandler(chartink.ImportConflict)
def chartink_conflict(error):
    return jsonify(message=str(error), code="chartink_import_conflict"), 409


@scanner_research_bp.errorhandler(chartink.ImportTooLarge)
def chartink_too_large(error):
    return jsonify(message=str(error)), 413


@scanner_research_bp.errorhandler(partial_study.CheckpointChanged)
def partial_study_changed(error):
    return jsonify(message=str(error), code="partial_study_checkpoint_changed"), 409


def store():
    return current_app.extensions["research_store"]


@scanner_research_bp.get("/library/activity")
def library_activity():
    from services.research_activity_feed import active_jobs

    return jsonify(active_jobs(store(), session["user"])), 200, {"Cache-Control": "private, no-store"}


@scanner_research_bp.get("/library/leaderboard")
def workspace_leaderboard():
    board = archive.workspace_board(store(), session["user"], request.args.get("workspace", ""))
    return jsonify(board), 200, {"Cache-Control": "private, no-store"}


@scanner_research_bp.get("/library/archive")
def archive_list():
    try:
        limit = int(request.args.get("limit", "30"))
        offset = int(request.args.get("offset", "0"))
    except ValueError:
        raise ValueError("Invalid archive page") from None
    page = archive.search(
        store(), session["user"], q=request.args.get("q", ""), kind=request.args.get("kind", ""),
        source=request.args.get("source", ""), limit=limit, offset=offset,
        workspace=request.args.get("workspace", ""),
    )
    return jsonify(page), 200, {"Cache-Control": "private, no-store"}


@scanner_research_bp.get("/library/archive/<archive_id>")
def archive_detail(archive_id):
    result = archive.detail(
        store(), session["user"], archive_id, workspace=request.args.get("workspace", "")
    )
    return jsonify(result), 200, {"Cache-Control": "private, no-store"}


@scanner_research_bp.get("/library/archive/<archive_id>/files/<file_id>")
def archive_file(archive_id, file_id):
    from werkzeug.utils import secure_filename

    name, data = archive.download(store(), session["user"], archive_id, file_id)
    preview = request.args.get("preview") == "1" and name.lower().endswith(".html")
    response = Response(data, mimetype="text/html" if preview else "application/octet-stream")
    response.headers.set("Content-Disposition", "inline" if preview else "attachment",
                         filename=secure_filename(name) or "evidence")
    response.headers.update({
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'",
    })
    return response


@scanner_research_bp.get("/patterns")
def pattern_workspace():
    from services import research_visual_workspace as workspace

    return jsonify(workspace.overview(store(), session["user"]))


@scanner_research_bp.get("/patterns/history")
def pattern_history():
    from services import research_visual_workspace as workspace

    data = workspace.history(store(), session["user"], before=request.args.get("before", ""))
    return jsonify(data), 200, {"Cache-Control": "private, no-store"}


@scanner_research_bp.get("/patterns/<run_id>")
def pattern_result(run_id):
    from services import research_visual_workspace as workspace

    return jsonify(workspace.reopen(store(), session["user"], run_id))


@scanner_research_bp.post("/patterns")
def pattern_search():
    from services import research_visual_workspace as workspace

    if not request.content_length or request.content_length > 16384:
        raise ValueError("Provide a pattern under 16 KB")
    return jsonify(workspace.run(store(), session["user"], request.get_json(silent=True)))


@scanner_research_bp.post("/patterns/recognise")
def pattern_recognise():
    from services.research_visual_patterns import recognise_shape

    if not request.content_length or request.content_length > 16384:
        raise ValueError("Provide a trace under 16 KB")
    return jsonify(recognise_shape(request.get_json(silent=True)))


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/studies/<job_id>/continue", methods=["GET", "POST"]
)
def continue_study(experiment_id, job_id):
    from services import research_study_continuation as continuation

    if request.method == "GET":
        if request.args:
            raise ValueError("Unexpected study continuation query")
        return jsonify(continuation.context(store(), session["user"], experiment_id, job_id))
    if (request.content_length or 0) > 2048:
        raise ValueError("Study continuation request exceeds its size limit")
    return jsonify(
        continuation.extend(
            store(), session["user"], experiment_id, job_id, request.get_json(silent=True)
        )
    )


@scanner_research_bp.get("/portfolio/jobs/<job_id>/activity")
def portfolio_study_activity(job_id):
    if set(request.args) - {"limit", "before", "execution"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid study activity query")
    return jsonify(
        study_activity.read(
            store(),
            session["user"],
            job_id,
            limit=request.args.get("limit"),
            before=request.args.get("before"),
            execution=request.args.get("execution"),
        )
    )


@scanner_research_bp.get("/portfolio/jobs/<job_id>/candidates")
def portfolio_candidate_reports(job_id):
    return jsonify(candidates.availability(store(), session["user"], job_id))


@scanner_research_bp.get("/portfolio/jobs/<job_id>/partial-study")
def portfolio_partial_study(job_id):
    if set(request.args) - {"offset", "limit", "expected_checkpoint"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid saved-trial query")
    response = jsonify(
        partial_study.read(
            store(),
            session["user"],
            job_id,
            offset=request.args.get("offset"),
            limit=request.args.get("limit"),
            expected_checkpoint=request.args.get("expected_checkpoint"),
        )
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


@scanner_research_bp.get("/portfolio/jobs/<job_id>/live-progress")
def portfolio_live_progress(job_id):
    if request.args:
        raise ValueError("Invalid live progress query")
    response = jsonify(live_progress.read(store(), session["user"], job_id))
    response.headers["Cache-Control"] = "private, no-store"
    return response


@scanner_research_bp.get("/portfolio/jobs/<job_id>/method-coverage")
def portfolio_method_coverage(job_id):
    if set(request.args) - {"expected_checkpoint"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid saved method query")
    try:
        response = jsonify(
            method_coverage.read(
                store(),
                session["user"],
                job_id,
                expected_checkpoint=request.args.get("expected_checkpoint"),
            )
        )
    except method_coverage.CoverageChanged as error:
        response = jsonify(message=str(error), code="method_coverage_changed")
        response.status_code = 409
    response.headers["Cache-Control"] = "private, no-store"
    return response


@scanner_research_bp.get("/portfolio/jobs/<job_id>/tradeoffs")
def portfolio_tradeoffs(job_id):
    if set(request.args) - {"expected_result"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid saved alternatives query")
    try:
        response = jsonify(
            tradeoffs.read(
                store(),
                session["user"],
                job_id,
                expected_result=request.args.get("expected_result"),
            )
        )
    except tradeoffs.TradeoffsChanged as error:
        response = jsonify(message=str(error), code="tradeoffs_changed")
        response.status_code = 409
    response.headers["Cache-Control"] = "private, no-store"
    return response


@scanner_research_bp.get("/portfolio/jobs/<job_id>/trades/<trade_index>/chart")
def portfolio_trade_chart(job_id, trade_index):
    from services import research_trade_chart

    if set(request.args) - {"expected_result_artifact", "period", "offset", "limit"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid saved trade chart query")
    response = jsonify(
        research_trade_chart.read(
            store(),
            session["user"],
            job_id,
            trade_index,
            expected_result_artifact=request.args.get("expected_result_artifact"),
            period=request.args.get("period"),
            offset=request.args.get("offset"),
            limit=request.args.get("limit"),
        )
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


@scanner_research_bp.post("/portfolio/jobs/<job_id>/candidates/<config_id>/report")
def prepare_candidate_report(job_id, config_id):
    if (request.content_length or 0) > 1024:
        raise ValueError("Candidate report request exceeds its size limit")
    if not request.is_json:
        raise ValueError("Supply an empty JSON object to prepare this exact candidate")
    raw = request.stream.read(1025)
    if len(raw) > 1024:
        raise ValueError("Candidate report request exceeds its size limit")
    try:
        data = current_app.json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise ValueError("Supply an empty JSON object to prepare this exact candidate") from None
    if data != {}:
        raise ValueError("Candidate reports use only their saved settings")
    result = candidates.prepare(store(), session["user"], job_id, config_id)
    return jsonify(result), 202 if result["status"] in ("queued", "running") else 200


@scanner_research_bp.get("/imports/chartink/capabilities")
def chartink_capabilities():
    return jsonify(chartink.capabilities())


@scanner_research_bp.post("/imports/chartink")
def chartink_import():
    if (request.content_length or 0) > chartink.MAX_BODY_BYTES:
        raise chartink.ImportTooLarge("Chartink import exceeds its transport size limit")
    if not request.is_json:
        raise ValueError("Supply a JSON Chartink history import")
    raw = request.stream.read(chartink.MAX_BODY_BYTES + 1)
    if len(raw) > chartink.MAX_BODY_BYTES:
        raise chartink.ImportTooLarge("Chartink import exceeds its transport size limit")
    try:
        data = current_app.json.loads(raw)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise ValueError("Supply a valid JSON Chartink history import") from None
    result = chartink.import_capture(store(), session["user"], data)
    return jsonify(result), 200 if result["reused"] else 201


def library_body():
    limit = library.MAX_DRAFT_BYTES + 65536
    if (request.content_length or 0) > limit:
        raise ValueError("Research request exceeds its size limit")
    if not request.is_json:
        raise ValueError("Supply a JSON research request")
    raw = request.stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Research request exceeds its size limit")
    try:
        data = current_app.json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise ValueError("Supply valid JSON research settings") from None
    if not isinstance(data, dict):
        raise ValueError("Supply a research request object")
    return data


def library_page():
    archived = request.args.get("archived", "false")
    if archived not in ("true", "false"):
        raise ValueError("Archived filter must be true or false")
    return {
        "search": request.args.get("search", ""),
        "archived": archived == "true",
        "limit": int(request.args.get("limit", "20")),
        "offset": int(request.args.get("offset", "0")),
    }


def shortlist_body():
    if (request.content_length or 0) > shortlist.MAX_BODY_BYTES:
        raise ValueError("Candidate bookmark request exceeds its size limit")
    if not request.is_json:
        raise ValueError("Supply a JSON candidate bookmark request")
    raw = request.stream.read(shortlist.MAX_BODY_BYTES + 1)
    if len(raw) > shortlist.MAX_BODY_BYTES:
        raise ValueError("Candidate bookmark request exceeds its size limit")
    try:
        return current_app.json.loads(raw)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise ValueError("Supply a valid JSON candidate bookmark request") from None


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/shortlist", methods=["GET", "POST"]
)
def library_shortlist(experiment_id):
    if request.method == "POST":
        result = shortlist.save_candidate(store(), session["user"], experiment_id, shortlist_body())
        return jsonify(result), 200 if result["reused"] else 201
    if set(request.args) - {"limit", "offset", "job_id", "config_id"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid shortlist query")
    return jsonify(
        shortlist.list_candidates(
            store(),
            session["user"],
            experiment_id,
            limit=int(request.args.get("limit", "20")),
            offset=int(request.args.get("offset", "0")),
            job_id=request.args.get("job_id"),
            config_id=request.args.get("config_id"),
        )
    )


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/shortlist/<candidate_id>",
    methods=["GET", "PATCH", "DELETE"],
)
def library_shortlist_candidate(experiment_id, candidate_id):
    if request.method == "GET":
        if request.args:
            raise ValueError("Invalid saved candidate query")
        return jsonify(
            shortlist.get_candidate(store(), session["user"], experiment_id, candidate_id)
        )
    operation = (
        shortlist.update_candidate if request.method == "PATCH" else shortlist.remove_candidate
    )
    return jsonify(
        operation(store(), session["user"], experiment_id, candidate_id, shortlist_body())
    )


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/comparisons", methods=["GET", "POST"]
)
def library_comparisons(experiment_id):
    if request.method == "POST":
        result = comparisons.create_comparison(
            store(), session["user"], experiment_id, shortlist_body()
        )
        return jsonify(result), 200 if result["reused"] else 201
    if set(request.args) - {"limit", "offset"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid saved comparison query")
    return jsonify(
        comparisons.list_comparisons(
            store(),
            session["user"],
            experiment_id,
            limit=int(request.args.get("limit", "20")),
            offset=int(request.args.get("offset", "0")),
        )
    )


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/comparisons/<comparison_id>", methods=["GET", "PATCH"]
)
def library_comparison(experiment_id, comparison_id):
    if request.args:
        raise ValueError("Invalid saved comparison query")
    if request.method == "GET":
        return jsonify(
            comparisons.get_comparison(store(), session["user"], experiment_id, comparison_id)
        )
    return jsonify(
        comparisons.update_comparison(
            store(), session["user"], experiment_id, comparison_id, shortlist_body()
        )
    )


@scanner_research_bp.get(
    "/library/experiments/<experiment_id>/comparisons/<comparison_id>/members/<member_id>"
)
def library_comparison_member(experiment_id, comparison_id, member_id):
    if request.args:
        raise ValueError("Invalid saved comparison member query")
    return jsonify(
        comparisons.get_member_report(
            store(), session["user"], experiment_id, comparison_id, member_id
        )
    )


@scanner_research_bp.get(
    "/library/experiments/<experiment_id>/comparisons/<comparison_id>/members/<member_id>/decision"
)
def library_decision_context(experiment_id, comparison_id, member_id):
    if set(request.args) - {"limit", "offset"}:
        raise ValueError("Invalid decision context query")
    return jsonify(
        decisions.decision_context(
            store(), session["user"], experiment_id, comparison_id, member_id, **decision_page()
        )
    )


def decision_page():
    if any(len(request.args.getlist(key)) != 1 for key in request.args):
        raise ValueError("Supply each decision query setting once")
    return {
        "limit": int(request.args.get("limit", "20")),
        "offset": int(request.args.get("offset", "0")),
    }


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/chosen-setup", methods=["GET", "POST"]
)
def library_chosen_setup(experiment_id):
    if request.method == "GET":
        if set(request.args) - {"decision_id", "event_id"} or any(
            len(request.args.getlist(key)) != 1 for key in request.args
        ):
            raise ValueError("Invalid chosen setup query")
        if bool(request.args.get("decision_id")) != bool(request.args.get("event_id")):
            raise ValueError("Supply the saved decision and its event together")
        if any(not request.args[key] for key in request.args):
            raise ValueError("Supply nonempty saved decision identifiers")
        return jsonify(
            chosen_setups.context(
                store(),
                session["user"],
                experiment_id,
                decision_id=request.args.get("decision_id"),
                event_id=request.args.get("event_id"),
            )
        )
    if request.args:
        raise ValueError("Invalid chosen setup query")
    result = chosen_setups.choose(store(), session["user"], experiment_id, shortlist_body())
    return jsonify(result), 200 if result["reused"] else 201


@scanner_research_bp.get("/library/experiments/<experiment_id>/chosen-setup/history")
def library_chosen_setup_history(experiment_id):
    if set(request.args) - {"limit", "offset"}:
        raise ValueError("Invalid chosen setup history query")
    return jsonify(
        chosen_setups.history(store(), session["user"], experiment_id, **decision_page())
    )


@scanner_research_bp.post("/library/experiments/<experiment_id>/chosen-setup/preview")
def library_chosen_setup_preview(experiment_id):
    if request.args:
        raise ValueError("Invalid chosen setup preview query")
    return jsonify(
        chosen_setups.preview_use(store(), session["user"], experiment_id, shortlist_body())
    )


@scanner_research_bp.post("/library/experiments/<experiment_id>/chosen-setup/use")
def library_chosen_setup_use(experiment_id):
    if request.args:
        raise ValueError("Invalid chosen setup reuse query")
    result = chosen_setups.use_choice(store(), session["user"], experiment_id, shortlist_body())
    return jsonify(result), 200 if result["reused"] else 201


@scanner_research_bp.post("/library/experiments/<experiment_id>/chosen-setup/replay")
def library_chosen_setup_replay(experiment_id):
    if request.args:
        raise ValueError("Invalid chosen setup replay query")
    result = chosen_setups.replay_choice(store(), session["user"], experiment_id, shortlist_body())
    return jsonify(result), 200 if result["reused"] else 201


def result_query(*, paged=False, expected=False):
    allowed = {"config_id", "limit", "offset"} if paged else {"config_id"}
    if expected:
        allowed |= {"expected_result_artifact", "expected_analysis_artifact"}
    if set(request.args) - allowed or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid saved result query")
    config_id = request.args.get("config_id")
    if config_id is not None and not config_id:
        raise ValueError("Supply a saved configuration identifier")
    return config_id


@scanner_research_bp.get("/library/experiments/<experiment_id>/results/<job_id>/decision")
def library_direct_decision_context(experiment_id, job_id):
    config_id = result_query(paged=True, expected=True)
    expected_report = None
    if "expected_result_artifact" in request.args:
        expected_report = {
            "result_artifact": request.args["expected_result_artifact"],
            "analysis_artifact": request.args.get("expected_analysis_artifact"),
        }
    elif "expected_analysis_artifact" in request.args:
        raise ValueError("Supply the displayed result with its analysis")
    return jsonify(
        decisions.direct_context(
            store(),
            session["user"],
            experiment_id,
            job_id,
            config_id=config_id,
            expected_report=expected_report,
            **decision_page(),
        )
    )


@scanner_research_bp.post("/library/experiments/<experiment_id>/results/<job_id>/decisions")
def library_save_direct_decision(experiment_id, job_id):
    config_id = result_query()
    result = decisions.save_direct_decision(
        store(), session["user"], experiment_id, job_id, shortlist_body(), config_id=config_id
    )
    return jsonify(result), 200 if result["reused"] else 201


@scanner_research_bp.get(
    "/library/experiments/<experiment_id>/results/<job_id>/decision/evaluations/<evaluation_id>"
)
def library_direct_decision_evaluation(experiment_id, job_id, evaluation_id):
    config_id = result_query()
    return jsonify(
        decisions.preview_direct_evaluation(
            store(), session["user"], experiment_id, job_id, evaluation_id, config_id=config_id
        )
    )


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/results/<job_id>/validation", methods=["GET", "POST"]
)
def library_result_validation(experiment_id, job_id):
    config_id = result_query()
    if request.method == "GET":
        return jsonify(
            validation.context(store(), session["user"], experiment_id, job_id, config_id=config_id)
        )
    data = shortlist_body()
    if not isinstance(data, dict):
        raise ValueError("Supply a JSON object for later evaluation")
    if config_id is not None:
        if "config_id" in data:
            raise ValueError("Supply the saved configuration identifier once")
        data["config_id"] = config_id
    result = validation.prepare(store(), session["user"], experiment_id, job_id, data)
    return jsonify(result), 200 if result["reused"] else 201


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/studies/<study_id>/baselines/<baseline_id>/match",
    methods=["GET", "POST"],
)
def library_matched_baseline(experiment_id, study_id, baseline_id):
    if request.args:
        raise ValueError("Invalid baseline matching query")
    if request.method == "GET":
        return jsonify(
            baselines.context(store(), session["user"], experiment_id, study_id, baseline_id)
        )
    result = baselines.prepare(
        store(), session["user"], experiment_id, study_id, baseline_id, shortlist_body()
    )
    return jsonify(result), 200 if result["reused"] else 201


@scanner_research_bp.post(
    "/library/experiments/<experiment_id>/comparisons/<comparison_id>/members/<member_id>/decisions"
)
def library_save_decision(experiment_id, comparison_id, member_id):
    if request.args:
        raise ValueError("Invalid decision query")
    result = decisions.save_decision(
        store(), session["user"], experiment_id, comparison_id, member_id, shortlist_body()
    )
    return jsonify(result), 200 if result["reused"] else 201


@scanner_research_bp.get(
    "/library/experiments/<experiment_id>/comparisons/<comparison_id>/members/<member_id>/decision/evaluations/<evaluation_id>"
)
def library_decision_evaluation(experiment_id, comparison_id, member_id, evaluation_id):
    if request.args:
        raise ValueError("Invalid later evidence query")
    return jsonify(
        decisions.preview_evaluation(
            store(), session["user"], experiment_id, comparison_id, member_id, evaluation_id
        )
    )


@scanner_research_bp.get("/library/experiments/<experiment_id>/decisions")
def library_decisions(experiment_id):
    if set(request.args) - {"state", "limit", "offset"}:
        raise ValueError("Invalid decisions query")
    return jsonify(
        decisions.list_decisions(
            store(),
            session["user"],
            experiment_id,
            state=request.args.get("state"),
            **decision_page(),
        )
    )


@scanner_research_bp.get("/library/experiments/<experiment_id>/decisions/<decision_id>/history")
def library_decision_history(experiment_id, decision_id):
    if set(request.args) - {"limit", "offset"}:
        raise ValueError("Invalid decision history query")
    return jsonify(
        decisions.decision_history(
            store(), session["user"], experiment_id, decision_id, **decision_page()
        )
    )


@scanner_research_bp.get(
    "/library/experiments/<experiment_id>/decisions/<decision_id>/events/<event_id>"
)
def library_decision_event(experiment_id, decision_id, event_id):
    if request.args:
        raise ValueError("Invalid decision entry query")
    return jsonify(
        decisions.get_event(store(), session["user"], experiment_id, decision_id, event_id)
    )


@scanner_research_bp.get(
    "/library/experiments/<experiment_id>/decisions/<decision_id>/events/<event_id>/report"
)
def library_decision_report(experiment_id, decision_id, event_id):
    if set(request.args) - {"evidence"} or any(
        len(request.args.getlist(key)) != 1 for key in request.args
    ):
        raise ValueError("Invalid decision report query")
    return jsonify(
        decisions.event_report(
            store(),
            session["user"],
            experiment_id,
            decision_id,
            event_id,
            evidence=request.args.get("evidence", "selection"),
        )
    )


@scanner_research_bp.post("/library/experiments/<experiment_id>/evidence/opened")
def library_evidence_opened(experiment_id):
    if request.args:
        raise ValueError("Invalid report opening query")
    return jsonify(
        decisions.acknowledge_open(store(), session["user"], experiment_id, shortlist_body())
    )


@scanner_research_bp.route("/library/report-preferences", methods=["GET", "PATCH"])
def report_preferences():
    if request.method == "GET":
        return jsonify(preferences.get_preferences(store(), session["user"]))
    if (request.content_length or 0) > preferences.MAX_BODY_BYTES:
        raise ValueError("Report preferences exceed their size limit")
    if not request.is_json:
        raise ValueError("Supply JSON report preferences")
    raw = request.stream.read(preferences.MAX_BODY_BYTES + 1)
    if len(raw) > preferences.MAX_BODY_BYTES:
        raise ValueError("Report preferences exceed their size limit")
    try:
        data = current_app.json.loads(raw)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise ValueError("Supply valid JSON report preferences") from None
    return jsonify(preferences.update_preferences(store(), session["user"], data))


@scanner_research_bp.route("/library/experiments", methods=["GET", "POST"])
def library_experiments():
    if request.method == "GET":
        return jsonify(library.list_experiments(store(), session["user"], **library_page()))
    return jsonify(library.create_experiment(store(), session["user"], library_body())), 201


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>", methods=["GET", "PATCH", "DELETE"]
)
def library_experiment(experiment_id):
    if request.method == "GET":
        return jsonify(
            library.get_experiment(
                store(),
                session["user"],
                experiment_id,
                jobs_offset=int(request.args.get("jobs_offset", "0")),
                versions_offset=int(request.args.get("versions_offset", "0")),
            )
        )
    if request.method == "DELETE":
        return jsonify(
            library.delete_experiment(store(), session["user"], experiment_id, library_body())
        )
    return jsonify(
        library.update_experiment(store(), session["user"], experiment_id, library_body())
    )


@scanner_research_bp.put("/library/experiments/<experiment_id>/draft")
def library_draft(experiment_id):
    return jsonify(library.save_draft(store(), session["user"], experiment_id, library_body()))


@scanner_research_bp.post("/library/experiments/<experiment_id>/versions")
def library_save_version(experiment_id):
    return jsonify(
        library.save_version(store(), session["user"], experiment_id, library_body())
    ), 201


@scanner_research_bp.get("/library/experiments/<experiment_id>/versions/<version_id>")
def library_version(experiment_id, version_id):
    return jsonify(library.get_version(store(), session["user"], experiment_id, version_id))


@scanner_research_bp.post("/library/experiments/<experiment_id>/versions/<version_id>/restore")
def library_restore_version(experiment_id, version_id):
    return jsonify(
        library.restore_version(store(), session["user"], experiment_id, version_id, library_body())
    )


@scanner_research_bp.post("/library/experiments/<experiment_id>/run")
def library_run(experiment_id):
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError(
            "Open your native OpenAlgo installation to run a portfolio with broker prices."
        )
    return jsonify(
        library.run_experiment(store(), session["user"], experiment_id, library_body())
    ), 202


@scanner_research_bp.route(
    "/library/experiments/<experiment_id>/preparation", methods=["GET", "POST"]
)
def library_preparation(experiment_id):
    if request.method == "GET":
        return jsonify(preparation.status(store(), session["user"], experiment_id))
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError("Open your native OpenAlgo installation to prepare broker prices.")
    return jsonify(preparation.start(store(), session["user"], experiment_id, library_body())), 202


@scanner_research_bp.post("/library/experiments/<experiment_id>/replay")
def library_replay(experiment_id):
    return jsonify(
        library.replay_experiment(store(), session["user"], experiment_id, library_body())
    ), 202


@scanner_research_bp.get("/library/experiments/<experiment_id>/journey")
def library_journey(experiment_id):
    return jsonify(journey.status(store(), session["user"], experiment_id))


@scanner_research_bp.post("/library/experiments/<experiment_id>/journey/prepare")
def library_journey_prepare(experiment_id):
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError("Open the installed app to prepare research data.")
    return jsonify(journey.prepare(store(), session["user"], experiment_id, library_body())), 202


@scanner_research_bp.put("/library/experiments/<experiment_id>/journey/plan")
def library_journey_plan(experiment_id):
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError("Open the installed app to edit the research plan.")
    return jsonify(journey.edit_plan(store(), session["user"], experiment_id, library_body()))


@scanner_research_bp.post("/library/experiments/<experiment_id>/journey/start")
def library_journey_start(experiment_id):
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError("Open the installed app to start research.")
    return jsonify(journey.start(store(), session["user"], experiment_id, library_body())), 202


@scanner_research_bp.post("/library/experiments/<experiment_id>/journey/approve")
def library_journey_approve(experiment_id):
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError("Open the installed app to approve a research proposal.")
    return jsonify(journey.approve_plan(store(), session["user"], experiment_id, library_body()))


@scanner_research_bp.post("/library/experiments/<experiment_id>/journey/resume")
def library_journey_resume(experiment_id):
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError("Open the installed app to resume research.")
    return jsonify(journey.resume_time_limit(store(), session["user"], experiment_id, library_body())), 202


@scanner_research_bp.post("/library/experiments/from-job")
def library_from_job():
    data = library_body()
    return jsonify(library.from_job(store(), session["user"], data)), 200 if data.get(
        "experiment_id"
    ) else 201


@scanner_research_bp.get("/library/studies")
def library_studies():
    return jsonify(library.list_studies(store(), session["user"], **library_page()))


@scanner_research_bp.get("/library/versions")
def library_versions():
    return jsonify(library.list_versions(store(), session["user"], **library_page()))


@scanner_research_bp.get("/portfolio/capabilities")
def portfolio_capabilities():
    from research.portfolio import capabilities

    return jsonify(capabilities())


@scanner_research_bp.post("/portfolio/inputs")
def portfolio_input():
    if request.content_length and request.content_length > 8 * 1024 * 1024 + 65536:
        return jsonify(message="CSV upload exceeds 8 MiB"), 413
    upload = request.files.get("file")
    if upload is None:
        raise ValueError("Upload a strategy's dated signal CSV")
    raw = upload.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        return jsonify(message="CSV upload exceeds 8 MiB"), 413
    return jsonify(
        service.create_source(
            store(),
            session["user"],
            raw,
            "broker",
            defer_preparation=True,
            filename=upload.filename,
        )
    ), 201


@scanner_research_bp.post("/portfolio/preflight")
def portfolio_preflight():
    from services.research_portfolio import preview

    return jsonify(preview(store(), session["user"], request.get_json()))


@scanner_research_bp.post("/portfolio/jobs")
def portfolio_submit():
    from services.research_portfolio import submit

    data = request.get_json()
    if not isinstance(data, dict) or set(data) - {"portfolio", "request_id"}:
        raise ValueError("Supply portfolio settings and a request identity")
    if current_app.config.get("RESEARCH_PREVIEW"):
        raise ValueError(
            "Open your native OpenAlgo installation to run a portfolio with broker prices."
        )
    return jsonify(
        submit(store(), session["user"], data.get("portfolio"), data.get("request_id"))
    ), 202


@scanner_research_bp.post("/portfolio/jobs/<job_id>/rerun")
def portfolio_rerun(job_id):
    from services.research_portfolio import rerun

    data = request.get_json()
    if not isinstance(data, dict) or set(data) - {"trial_id", "request_id", "period"}:
        raise ValueError("Supply a saved trial and request identity")
    return jsonify(
        rerun(
            store(),
            session["user"],
            job_id,
            trial_id=data.get("trial_id"),
            period=data.get("period", "selection"),
            request_id=data.get("request_id"),
        )
    ), 202


@scanner_research_bp.post("/portfolio/jobs/<job_id>/condition-replay")
def portfolio_condition_replay(job_id):
    from services.research_condition_replay import submit

    data = request.get_json()
    if not isinstance(data, dict) or set(data) - {
        "strategy_id",
        "dimension",
        "regime",
        "analysis_artifact",
        "period",
        "request_id",
        "experiment_id",
    }:
        raise ValueError("Choose a saved strategy and market condition")
    if request.args:
        raise ValueError("Invalid condition test query")
    result = submit(
        store(),
        session["user"],
        job_id,
        {key: value for key, value in data.items() if key != "request_id"},
        request_id=data.get("request_id"),
    )
    return jsonify(result), 202


@scanner_research_bp.route("/portfolio/jobs/<job_id>/analysis", methods=["GET", "POST"])
def portfolio_analysis(job_id):
    from services import research_analysis

    if request.method == "GET":
        return jsonify(research_analysis.status(store(), session["user"], job_id))
    data = request.get_json()
    if not isinstance(data, dict) or set(data) - {
        "parameters",
        "symbol",
        "period",
        "benchmark",
        "market_conditions",
    }:
        raise ValueError("Supply analysis parameters or an empty object")
    result = research_analysis.submit(
        store(),
        session["user"],
        job_id,
        data.get("parameters"),
        data.get("symbol"),
        data.get("period", "selection"),
        data.get("benchmark"),
        data.get("market_conditions"),
    )
    return jsonify(result), 200 if result["status"] == "complete" else 202


@scanner_research_bp.get("/portfolio/jobs/<job_id>/analysis/export")
def portfolio_analysis_export(job_id):
    from services.research_analysis import VERSION, latest_job

    parent = service.get_job(store(), session["user"], job_id)
    analysis_job = latest_job(store(), parent, completed=True)
    if analysis_job:
        artifact = analysis_job.result_artifact
        result = service.read_artifact(store(), artifact)
    else:
        if parent.status != "completed":
            raise ValueError("Prepare analysis before exporting it")
        artifact = parent.result_artifact
        original = service.read_artifact(store(), artifact)["result"]
        if not original.get("analysis"):
            raise ValueError("Prepare analysis before exporting it")
        result = {
            "version": VERSION,
            "parent_result_artifact": artifact,
            "analysis": original["analysis"],
            "study_analysis": original.get("experiment", {}).get("study_analysis"),
            "analysis_catalog": original.get("experiment", {}).get("analysis_catalog", []),
            "trial_analysis": [
                {key: row[key] for key in ("trial_number", "config_id", "analysis") if key in row}
                for row in original.get("experiment", {}).get("rows", [])
            ],
            "validation": original.get("validation", {}).get("result", {}).get("analysis"),
        }
    import hashlib

    raw = service.encoded(result)
    return Response(
        raw,
        mimetype="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="research-analysis-{parent.id}.json"',
            "X-Stored-Artifact-SHA256": artifact,
            "X-Parent-Artifact-SHA256": parent.result_artifact,
            "X-Evidence-SHA256": hashlib.sha256(raw).hexdigest(),
        },
    )


@scanner_research_bp.route("/sources", methods=["GET", "POST"])
def sources():
    if request.method == "GET":
        if request.args.get("portfolio_inputs") == "1":
            from services.research_portfolio import list_inputs

            return jsonify(
                list_inputs(
                    store(),
                    session["user"],
                    limit=int(request.args.get("limit", "20")),
                    offset=int(request.args.get("offset", "0")),
                )
            )
        return jsonify(service.list_sources(store(), session["user"]))
    if request.content_length and request.content_length > 8 * 1024 * 1024 + 65536:
        return jsonify(message="CSV upload exceeds 8 MiB"), 413
    upload = request.files.get("file")
    if upload is None:
        raise ValueError("Upload a dated scanner CSV")
    kind = request.form.get("source", "")
    if kind not in ("fixture", "public", "broker", "historify"):
        raise ValueError(
            "Choose a price source: OpenAlgo history, official evidence, "
            "a synthetic demo, or a configured Historify archive"
        )
    raw = upload.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        return jsonify(message="CSV upload exceeds 8 MiB"), 413
    import json

    try:
        requirements = (
            json.loads(request.form.get("requirements", "{}"))
            if kind in {"broker", "historify"}
            else None
        )
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid backtest settings") from exc
    return jsonify(
        service.create_source(
            store(), session["user"], raw, kind, requirements, filename=upload.filename
        )
    ), 201


@scanner_research_bp.get("/sources/<source_id>")
def source(source_id):
    return jsonify(service.source_receipt(store(), session["user"], source_id))


@scanner_research_bp.get("/source-capabilities")
def source_capabilities():
    from research.connectors.registry import catalog
    from services.research_sources import source_capabilities

    preview = bool(current_app.config.get("RESEARCH_PREVIEW", False))
    broker_session = bool(not preview and session.get("broker") and session.get("logged_in"))
    if broker_session:
        from utils.session import is_session_valid

        broker_session = is_session_valid()
    return jsonify(
        {
            **source_capabilities(
                store=store(),
                owner=session["user"],
                broker_session=broker_session,
                broker_name=session.get("broker"),
                preview=preview,
            ),
            "connectors": catalog(),
        }
    )


@scanner_research_bp.get("/connectors")
def connectors():
    from research.connectors.registry import catalog

    return jsonify(catalog())


@scanner_research_bp.post("/evidence-updates")
def evidence_update():
    data = request.get_json()
    if not isinstance(data, dict) or not isinstance(data.get("source_id"), str):
        raise ValueError("Choose an owner-visible saved CSV source for the evidence update")
    return jsonify(
        service.submit(
            store(),
            session["user"],
            data["source_id"],
            {},
            request_id=data.get("request_id"),
            kind="evidence_update",
            specification={"end_date": data.get("end_date")},
        )
    ), 202


@scanner_research_bp.route("/jobs", methods=["GET", "POST"])
def jobs():
    if request.method == "POST":
        data = request.get_json()
        if not isinstance(data, dict) or not isinstance(data.get("source_id"), str):
            raise ValueError("A saved source_id and configuration are required")
        return jsonify(
            service.submit(
                store(),
                session["user"],
                data["source_id"],
                data.get("config", {}),
                request_id=data.get("request_id"),
                kind=data.get("kind", "backtest"),
                specification=data.get("specification", {}),
            )
        ), 202
    if "page_size" in request.args:
        return jsonify(
            service.list_jobs(
                store(),
                session["user"],
                page_size=request.args["page_size"],
                cursor=request.args.get("cursor"),
                query=request.args.get("q", ""),
                kind=request.args.get("kind"),
                status=request.args.get("status"),
            )
        )
    with store().sessions() as db:
        rows = db.scalars(
            select(ResearchJob)
            .where(ResearchJob.owner == session["user"])
            .order_by(ResearchJob.created_at.desc())
            .limit(100)
        ).all()
        return jsonify([service.job_receipt(store(), job) for job in rows])


@scanner_research_bp.get("/jobs/<job_id>")
def job(job_id):
    return jsonify(
        service.job_receipt(store(), service.get_job(store(), session["user"], job_id), True)
    )


@scanner_research_bp.post("/jobs/<job_id>/cancel")
def cancel(job_id):
    return jsonify(service.cancel(store(), session["user"], job_id))


@scanner_research_bp.post("/jobs/<job_id>/pause")
def pause(job_id):
    return jsonify(service.pause(store(), session["user"], job_id))


@scanner_research_bp.get("/jobs/<job_id>/export")
def export(job_id):
    job = service.get_job(store(), session["user"], job_id)
    if job.status != "completed":
        raise ValueError("Only completed evidence can be exported")
    bundle = service.read_artifact(store(), job.result_artifact)
    if "inputs_artifact" in bundle:
        bundle = {**bundle, "inputs": service.read_artifact(store(), bundle["inputs_artifact"])}
    raw = service.encoded(bundle)
    import hashlib

    return Response(
        raw,
        mimetype="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="research-{job.id}.json"',
            "X-Evidence-SHA256": hashlib.sha256(raw).hexdigest(),
            "X-Stored-Artifact-SHA256": job.result_artifact,
        },
    )


@scanner_research_bp.post("/jobs/<job_id>/resume")
def resume(job_id):
    return jsonify(service.resume(store(), session["user"], job_id))


@scanner_research_bp.post("/jobs/<job_id>/retry")
def retry(job_id):
    data = request.get_json()
    if not isinstance(data, dict):
        raise ValueError("A request identity is required")
    return jsonify(
        service.retry_attempt(store(), session["user"], job_id, data.get("request_id"))
    ), 202


@scanner_research_bp.post("/preflight")
def preflight():
    data = request.get_json()
    if not isinstance(data, dict) or not isinstance(data.get("source_id"), str):
        raise ValueError("A saved source is required")
    if current_app.config.get("RESEARCH_PREVIEW"):
        evidence = service.source_for(store(), session["user"], data["source_id"])
        if service.data_preparation_needed(
            store(),
            evidence,
            data.get("config", {}),
            data.get("kind", "backtest"),
            data.get("specification", {}),
        ):
            raise ValueError("Open the native OpenAlgo app to prepare intraday broker prices.")
    return jsonify(
        service.preflight(
            store(),
            session["user"],
            data["source_id"],
            data.get("config", {}),
            data.get("kind", "backtest"),
            data.get("specification", {}),
        )
    )


@scanner_research_bp.get("/health")
def health():
    import time

    with store().sessions() as db:
        lease = db.get(ResearchWorker, 1)
        active = db.scalar(
            select(func.count())
            .select_from(ResearchJob)
            .where(ResearchJob.status.in_(service.ACTIVE))
        )
        fresh = bool(lease and lease.token and time.time() - lease.heartbeat < 120)
        maintenance = bool(lease and (lease.token or "").startswith("maintenance:"))
        state = (
            "maintenance"
            if fresh and maintenance
            else "online"
            if fresh
            else "stale"
            if lease and lease.token
            else "offline"
        )
        return jsonify(
            status="ok",
            active_jobs=active,
            worker_online=fresh and not maintenance,
            worker_state=state,
            maintenance=fresh and maintenance,
            last_heartbeat=lease.heartbeat if lease else None,
        )

"""Session-authenticated historical OpenScript replay routes."""

from flask import Blueprint, Response, jsonify, request, session
from werkzeug.exceptions import RequestEntityTooLarge

from services import options_backtest_jobs as jobs
from services.options_backtest_engine import FIA_SCRIPT, normalize_settings
from services.options_backtest_report import (
    build_options_tear_sheet,
    options_tear_sheet_html,
    options_trades_csv,
)
from utils.session import check_signed_in

options_backtest_bp = Blueprint("options_backtest_bp", __name__, url_prefix="/options-backtest")


@options_backtest_bp.errorhandler(ValueError)
def _invalid(exc):
    return jsonify(error=str(exc)), getattr(exc, "status", 400)


@options_backtest_bp.errorhandler(RequestEntityTooLarge)
def _large(_exc):
    return jsonify(error="Choose a smaller historical dataset for this backtest."), 413


def _body():
    request.max_content_length = jobs.MAX_BODY
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise jobs.OptionsRequestError("Send a JSON object with the backtest request.")
    return body


@options_backtest_bp.get("/template")
@check_signed_in
def template():
    return jsonify(
        name="NIFTY Weekly Premium Breakout", script=FIA_SCRIPT, settings=normalize_settings({})
    )


@options_backtest_bp.post("/plan")
@check_signed_in
def create_plan():
    return jsonify(jobs.create_plan(session["user"], _body())), 201


@options_backtest_bp.post("/plan/saved-weeks")
@check_signed_in
def saved_weeks():
    return jsonify(jobs.plan_saved_weeks(session["user"], _body().get("run_ids"))), 201


@options_backtest_bp.get("/plan/<plan_id>")
@check_signed_in
def get_plan(plan_id):
    return jsonify(jobs.get_plan(session["user"], plan_id))


@options_backtest_bp.get("/runs")
@check_signed_in
def list_runs():
    return jsonify(runs=jobs.list_runs(session["user"]))


@options_backtest_bp.post("/runs")
@check_signed_in
def start_run():
    return jsonify(jobs.start_run(session["user"], _body())), 202


@options_backtest_bp.get("/runs/<run_id>")
@check_signed_in
def get_run(run_id):
    return jsonify(jobs.get_run(session["user"], run_id))


@options_backtest_bp.get("/runs/<run_id>/tear-sheet")
@check_signed_in
def tear_sheet(run_id):
    return jsonify(build_options_tear_sheet(jobs.saved_report_run(session["user"], run_id)))


@options_backtest_bp.get("/runs/<run_id>/export/<format>")
@check_signed_in
def export(run_id, format):
    exporters = {
        "html": (options_tear_sheet_html, "text/html"),
        "csv": (options_trades_csv, "text/csv"),
    }
    if format not in exporters:
        raise jobs.OptionsRequestError("Choose HTML or CSV for the saved options report.", 404)
    renderer, mimetype = exporters[format]
    run = jobs.saved_report_run(session["user"], run_id)
    return Response(
        renderer(run),
        mimetype=mimetype,
        headers={
            "Content-Disposition": f'attachment; filename="options-backtest-{run["id"]}.{format}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@options_backtest_bp.post("/runs/<run_id>/compare")
@check_signed_in
def compare(run_id):
    body = _body()
    return jsonify(
        jobs.compare_run(session["user"], run_id, body.get("name"), body.get("changes"))
    ), 202


@options_backtest_bp.post("/runs/<run_id>/cancel")
@check_signed_in
def cancel(run_id):
    return jsonify(jobs.cancel_run(session["user"], run_id)), 202


@options_backtest_bp.post("/runs/<run_id>/resume")
@check_signed_in
def resume(run_id):
    return jsonify(jobs.resume_run(session["user"], run_id)), 202


@options_backtest_bp.get("/runs/<run_id>/contracts")
@check_signed_in
def contract(run_id):
    symbol = request.args.get("symbol", "")
    if not 1 <= len(symbol) <= 100:
        raise jobs.OptionsRequestError("Choose a contract from the saved backtest.")
    return jsonify(jobs.get_contract(session["user"], run_id, symbol))

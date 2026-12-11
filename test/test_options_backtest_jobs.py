import json
from datetime import UTC, datetime

import pytest
from flask import Flask

from blueprints.options_backtest import options_backtest_bp
from database import options_backtest_db as store
from database.engine_factory import create_db_engine
from services import options_backtest_jobs as jobs
from services.agent.tools import ToolContext
from services.agent.tools.options_backtest import OptionsBacktestToolkit


@pytest.fixture
def options_store(tmp_path, monkeypatch):
    engine = create_db_engine(f"sqlite:///{tmp_path / 'options.db'}")
    monkeypatch.setattr(store, "engine", engine)
    monkeypatch.setattr(store, "_schema_ready", False)
    monkeypatch.setattr(
        jobs, "session_factory", store.sessionmaker(bind=engine, expire_on_commit=False)
    )
    monkeypatch.setattr(jobs.replay, "validate_program", lambda *args: None)
    captured = []
    monkeypatch.setattr(jobs, "_start_worker", lambda *args: captured.append(args))
    stamp = 1796615400
    dataset = {
        "sessions": ["2026-12-07", "2026-12-08"],
        "exit_only": ["2026-12-08"],
        "coverage": {"mode": "sample", "price_basis": "minute_open_only"},
        "contracts": [{"symbol": "NIFTY_CE"}],
        "candles": {
            "NIFTY_CE": [
                {"timestamp": stamp, "open": 62, "high": 62, "low": 62, "close": 62, "volume": 0},
            ]
        },
    }
    monkeypatch.setattr(jobs.history, "normalize_dataset", lambda data: dataset)
    app = Flask(__name__)
    app.secret_key = "options test only"
    app.config["TESTING"] = True
    app.register_blueprint(options_backtest_bp)
    monkeypatch.setattr("utils.session.end_session_if_signed_out", lambda: False)
    with app.test_client() as client:
        with client.session_transaction() as session:
            session["user"] = "optionstrader"
            session["auth_at"] = datetime.now(UTC).isoformat()
        yield client, captured, dataset
    engine.dispose()


def post_plan(client):
    response = client.post(
        "/options-backtest/plan",
        json={
            "source": "import",
            "coverage_mode": "sample",
            "start_date": "2026-12-07",
            "end_date": "2026-12-07",
            "dataset": {},
        },
    )
    assert response.status_code == 201
    return response.json["id"]


def post_run(client, plan):
    return client.post(
        "/options-backtest/runs",
        json={
            "plan_id": plan,
            "name": "FIA replay",
            "script": "test OpenScript",
            "program": "test program",
        },
    )


def test_snapshot_and_result_reopen_without_replay(options_store, monkeypatch):
    client, captured, dataset = options_store
    plan = post_plan(client)
    response = post_run(client, plan)
    assert response.status_code == 202
    run = response.json["id"]
    assert post_run(client, plan).status_code == 409
    seen = []

    def replay(script, program, settings, data, **_):
        assert data == dataset
        seen.append(script)
        return {
            "summary": {"closed_trades": 1, "net_pnl": 320.20},
            "trades": [{"symbol": "NIFTY_CE"}],
        }

    monkeypatch.setattr(jobs.replay, "replay_options", replay)
    jobs.execute_job(*captured[0])
    endpoint = f"/options-backtest/runs/{run}"
    saved = client.get(endpoint)
    assert saved.json["status"] == "completed"
    assert saved.json["summary"]["net_pnl"] == 320.20
    assert saved.get_data() == client.get(endpoint).get_data()
    assert seen == ["test OpenScript"]
    assert (
        client.get(endpoint + "/contracts?symbol=NIFTY_CE").json["candles"][0]["time"] == 1796615400
    )
    assert client.get(f"/options-backtest/plan/{plan}").json["status"] == "ready"

    with client.session_transaction() as session:
        session["user"] = "another-trader"
    assert client.get(endpoint).status_code == 404
    assert client.get(f"/options-backtest/plan/{plan}").status_code == 404
    assert client.get("/options-backtest/runs").json == {"runs": []}


def test_cancel_resume_same_job_and_preserve_frozen_data(options_store, monkeypatch):
    client, captured, dataset = options_store
    run = post_run(client, post_plan(client)).json["id"]
    endpoint = f"/options-backtest/runs/{run}"
    assert client.post(endpoint + "/cancel").json["status"] == "cancelling"
    jobs.execute_job(*captured[0])
    assert client.get(endpoint).json["status"] == "cancelled"
    assert client.post(endpoint + "/resume").json["id"] == run

    def replay(_script, _program, _settings, data, **_):
        assert data == dataset
        return {"summary": {"closed_trades": 0}}

    monkeypatch.setattr(jobs.replay, "replay_options", replay)
    jobs.execute_job(*captured[1])
    assert client.get(endpoint).json["status"] == "completed"
    assert client.post(endpoint + "/resume").status_code == 409


def test_agent_compares_an_approved_change_on_same_snapshot(options_store, monkeypatch):
    client, captured, _ = options_store
    seen = []

    def replay(_script, _program, settings, dataset, **_):
        seen.append((settings["lots"], dataset))
        return {"summary": {"closed_trades": 1}, "coverage": dataset["coverage"]}

    monkeypatch.setattr(jobs.replay, "replay_options", replay)
    baseline_id = post_run(client, post_plan(client)).json["id"]
    jobs.execute_job(*captured[0])
    owner = OptionsBacktestToolkit(ToolContext(api_key="test", user_id="optionstrader"))
    other = OptionsBacktestToolkit(ToolContext(api_key="test", user_id="someone-else"))
    evidence = json.loads(owner.read_options_backtest(baseline_id).splitlines()[1])
    assert evidence["summary"]["closed_trades"] == 1
    assert "not found" in other.read_options_backtest(baseline_id)
    assert "changes match" not in owner.compare_options_backtest(
        baseline_id, "Variant", {"lots": 2}, "Test cash usage"
    )
    jobs.execute_job(*captured[1])
    assert [lots for lots, _ in seen] == [1, 2]
    assert seen[0][1] == seen[1][1]

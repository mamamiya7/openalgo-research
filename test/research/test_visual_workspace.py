"""Exercise the signed-in research routes with an isolated minute archive."""

import subprocess
from datetime import datetime

import duckdb
import pytest
from flask import Flask

from blueprints.scanner_research import scanner_research_bp
from services import research_visual_workspace as workspace
from services.research_historify import IST

API = "/scanner-research/api/patterns"
QUERY = {
    "symbol": "NIFTY",
    "exchange": "NSE_INDEX",
    "first": "2025-05-05",
    "last": "2025-05-05",
    "interval": 9,
    "window": 4,
    "horizon": 6,
    "threshold": 99,
    "pattern": "screenshot",
    "shape": [0, 0.33333333, 0.66666667, 1],
    "label": "Chart screenshot",
}


@pytest.fixture
def visual(tmp_path, monkeypatch):
    from database import historify_db

    db = tmp_path / "historify.duckdb"
    monkeypatch.setattr(historify_db, "HISTORIFY_DB_PATH", str(db))
    start = int(datetime(2025, 5, 5, 9, 15, tzinfo=IST).timestamp())
    with duckdb.connect(str(db)) as conn:
        conn.execute(
            """CREATE TABLE market_data AS SELECT 'NIFTY' AS symbol, 'NSE_INDEX' AS exchange,
            '1m' AS "interval", ?+60*i AS timestamp,100+i AS open,101+i AS high,99+i AS low,100+i AS close
            FROM range(375) AS t(i)""",
            [start],
        )
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY="test", RESEARCH_DATA_DIR=str(tmp_path / "research"))
    app.register_blueprint(scanner_research_bp)
    try:
        yield app.test_client(), db
    finally:
        app.extensions["research_store"].close()


def login(client, user="one"):
    with client.session_transaction() as s:
        s["user"] = user


def test_preview_is_private_and_never_starts_or_saves_a_search(visual, monkeypatch):
    client, _ = visual
    url = API + "/recognise"
    trace = [1, 0.05, 0.15, 0, 0.37]
    assert client.post(url, json=trace).status_code == 401
    login(client)
    monkeypatch.setattr(workspace, "_read", lambda *_: pytest.fail("read history"))
    [result] = client.post(url, json=trace).get_json()
    assert result["pattern"] == "screenshot-w" and result["pivots"] == [1, 2, 3]
    assert result["geometry"]["depths"] == pytest.approx([10, 15])
    for bad in ({"file": "private"}, [1, True], [0, 0], [0, 1] * 300):
        assert client.post(url, json=bad).status_code == 400
    assert client.get(API).get_json()["recent"] == []


def test_visual_snapshot_and_scope(visual):
    client, db = visual
    assert client.get(API).status_code == 401
    assert client.post(API, json=QUERY).status_code == 401
    login(client)
    assert client.get(API).json["series"][0]["first"] == QUERY["first"]
    response = client.post(API, json=QUERY)
    assert response.status_code == 200, response.json
    saved = response.json
    assert saved["results"]["count"] == 4
    first = saved["results"]["examples"][-1]
    assert first["time"] == "09:51" and first["entry"] == 136
    assert first["change_pct"] == pytest.approx((189 / 136 - 1) * 100)
    with duckdb.connect(str(db)) as conn:
        conn.execute("DELETE FROM market_data")
    url = API + "/" + saved["id"]
    assert client.get(url).json == saved
    assert client.post(API, json=QUERY).status_code == 400
    assert client.get(API).json["recent"][0]["id"] == saved["id"]
    login(client, "other")
    assert client.get(url).status_code == 404
    assert client.get(API).json["recent"] == []


def test_failed_worker_releases_gate_and_storage(visual, monkeypatch):
    client, db = visual
    login(client)

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 45)

    monkeypatch.setattr(workspace.subprocess, "run", timeout)
    for _ in range(2):
        response = client.post(API, json=QUERY)
        assert response.status_code == 400 and "45 seconds" in response.json["message"]
    assert not list((db.parent / "research").glob("visual-*"))
    assert client.get(API).json["recent"] == []


@pytest.mark.parametrize(
    "patch",
    [
        {"shape": [1, 1]},
        {"image": "no file"},
        {"horizon": 200},
        {"threshold": True},
        {"last": "2000-12-31"},
        {"interval": 0},
        {"w_filter": {"min_depth": 25, "angle_tolerance": 25}},
        {"pattern": "screenshot-w", "w_filter": {"min_depth": 101, "angle_tolerance": 25}},
        {"pattern": "screenshot-w", "w_filter": {"min_depth": 25, "angle_tolerance": -1}},
        {"pattern": "screenshot-w", "w_filter": {"min_depth": True, "angle_tolerance": 25}},
    ],
)
def test_invalid(patch):
    with pytest.raises(ValueError):
        workspace._validate(QUERY | patch)


def test_comparison_is_one_private_replay(visual):
    client, db = visual
    login(client)
    result = client.post(API, json=QUERY | {"mode": "compare"}).get_json()
    assert result["query"]["mode"] == "compare"
    assert result["results"]["mode"] == "line"
    assert set(result["results"]["alternatives"]) == {"candle", "hybrid"}
    assert len(client.get(API).get_json()["recent"]) == 1
    with duckdb.connect(str(db)) as conn:
        conn.execute("DELETE FROM market_data")
    assert client.get(API + "/" + result["id"]).get_json() == result
    assert client.post(API, json=QUERY | {"mode": "wrong"}).status_code == 400
    login(client, "other")
    assert client.get(API + "/" + result["id"]).status_code == 404

# ruff: noqa: F811 -- imported app and client are fixtures
"""All inputs and account databases in these tests are isolated and synthetic."""

import json
import os
import sys

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker
from test_jobs import app, client, source, submit  # noqa: F401

from database.research_db import ResearchArchiveEntry as Entry
from database.research_db import (
    ResearchArchivePayload,
    ResearchExperiment,
    ResearchJob,
    ResearchStore,
)
from services import research_archive as archive
from services import research_mcp
from services.research_archive_files import INDEX_DIR, sync
from services.research_archive_portfolio import retain

URL = "/scanner-research/api/library/archive"
OWNER = "research-test"


@pytest.fixture
def workspace(app, tmp_path):
    root = tmp_path / "project"
    folder = root / ".agent-native/experiments/exit-clock"
    folder.mkdir(parents=True)
    doc = folder / "report.html"
    doc.write_text("<title>Exit clock test</title><script>throw 1</script>", encoding="utf-8")
    index = ResearchStore(root / INDEX_DIR)
    index.initialize()
    store = app.extensions["research_store"]
    store.archive_root = root
    store.archive_owner = OWNER
    try:
        yield store, root, index, doc
    finally:
        index.close()


def note(doc, root, **extra):
    return {
        "title": "Does an earlier close help?",
        "kind": "what_if",
        "family": "Clock",
        "status": "Failed development",
        "key": "close",
        "summary": "No improvement",
        "files": [{"path": doc.relative_to(root).as_posix(), "label": "Evidence"}],
        **extra,
    }


def test_separate_desktop_binding_requires_absolute_root_and_named_owner(tmp_path):
    path = tmp_path / ".agent-native" / "research-archive.json"
    assert archive._local_mount(tmp_path) == (tmp_path, None)
    path.parent.mkdir()
    for invalid in ["{", "null", "{}", '{"root":".","owner":"a"}', '{"root":"/","owner":""}']:
        path.write_text(invalid)
        assert archive._local_mount(tmp_path) == (None, None)
    path.write_text(json.dumps({"root": str(tmp_path), "owner": "a"}))
    assert archive._local_mount(tmp_path) == (str(tmp_path), "a")


def test_before_after_and_reopen_across_sessions(workspace, monkeypatch, capsys):
    from tools import research_archive as cli

    _, root, _, doc = workspace
    monkeypatch.setattr(cli, "PROJECT", root)

    def call(*args):
        monkeypatch.setattr(sys, "argv", ["research_archive.py", *args])
        cli.main()
        return json.loads(capsys.readouterr().out)

    assert call("before", "clock")["sync"]["new"] == 1
    path = doc.with_name("research-note.json")
    path.write_text(json.dumps(note(doc, root)), encoding="utf-8")
    saved = call("after", "--record", str(path))["note"]
    assert saved["verified"]["files"] == ["available"]
    assert call("after", "--record", str(path))["note"]["unchanged"] == 1
    page = call("before", "earlier", "--kind", "what_if")
    assert page["total"] == 1 and page["items"][0]["id"] == saved["record_id"]
    item = call("show", saved["record_id"])
    assert item["key"] == "note:close" and item["summary"] == "No improvement"
    assert item["files"][0]["path"] == doc.relative_to(root).as_posix()
    path.write_text(json.dumps(note(doc, root, summary="New observation")), encoding="utf-8")
    revised = call("after", "--record", str(path))["note"]
    assert revised["revised"] == 1 and revised["record_id"] != saved["record_id"]
    assert call("show", saved["record_id"])["status"] == "Earlier version"


def test_private_readonly_archive_and_byte_exact_download(client, app, workspace):
    store, root, index, doc = workspace
    sync(index, root, note=note(doc, root))
    page = client.get(URL + "?q=earlier%20clock&kind=what_if").get_json()
    assert page["total"] == 1 and page["warnings"] == []
    key = page["items"][0]["id"]
    path = f"{URL}/{key}"
    row = client.get(path).get_json()
    assert row["files"][0]["state"] == "available"
    assert str(root) not in json.dumps(row)
    assert ".agent-native" not in json.dumps(row)
    file_url = path + "/files/0"
    response = client.get(file_url)
    assert response.data == doc.read_bytes()
    assert "attachment" in response.headers["Content-Disposition"]
    inline = client.get(file_url + "?preview=1")
    assert inline.mimetype == "text/html"
    assert "sandbox" in inline.headers["Content-Security-Policy"]
    assert "no-store" in inline.headers["Cache-Control"]
    assert client.get(path + "/files/987").status_code == 404
    assert app.test_client().get(URL).status_code == 401
    with client.session_transaction() as session:
        session["user"] = "other"
    assert client.get(URL + "?owner=research-test").json["total"] == 0
    assert client.get(path).status_code == client.get(file_url).status_code == 404
    with pytest.raises(LookupError):
        archive.detail(store, "other", key)


def test_reindex_pins_sources_detects_tamper_and_preserves_version(workspace):
    store, root, index, doc = workspace
    assert sync(index, root)["new"] == 1
    assert sync(index, root)["unchanged"] == 1
    saved = archive.search(store, OWNER)["items"][0]["id"]
    previous = doc.stat()
    doc.write_bytes(doc.read_bytes().replace(b"test", b"fake"))
    os.utime(doc, ns=(previous.st_atime_ns, previous.st_mtime_ns))
    with pytest.raises(LookupError):
        archive.download(store, OWNER, saved, "0")
    assert sync(index, root)["revised"] == 1
    current = archive.search(store, OWNER)
    assert current["total"] == 1
    latest = current["items"][0]["id"]
    assert latest != saved
    assert archive.detail(store, OWNER, latest)["related"][0]["status"] == "Earlier version"
    assert archive.detail(store, OWNER, saved)["status"] == "Earlier version"
    doc.write_text("short")
    assert archive.detail(store, OWNER, latest)["files"][0]["state"] == "changed"
    doc.unlink()
    assert archive.detail(store, OWNER, latest)["files"][0]["state"] == "missing"
    with pytest.raises(LookupError):
        archive.download(store, OWNER, latest, "0")


@pytest.mark.parametrize(
    "file",
    [
        "../outside.json",
        ".env",
        "db/openalgo.db",
        ".agent-native/experiments/../x.json",
        ".agent-native/experiments/a/credentials.json",
        "https://example.test/x.csv",
    ],
)
def test_reject_outside_files(workspace, file):
    store, root, index, doc = workspace
    with pytest.raises(ValueError):
        sync(index, root, note=note(doc, root, files=[{"label": "x", "path": file}]))
    assert not archive.search(store, OWNER)["items"]


def test_workspace_filters_precede_search_counts_detail_and_pages(client, workspace):
    store, root, index, doc = workspace
    for key, family in (("py", "Momentum"), ("vis", "Visual patterns · W"), ("csv", "Chartink")):
        sync(index, root, note=note(doc, root, key=key, family=family, title="Chartink and Python"))
    native = "research_" + submit(client, source(client))
    assert archive.search(store, OWNER)["total"] == 4
    chart = client.get(URL + "?workspace=chartink&limit=1").get_json()
    assert chart["counts"] == {"backtest": 1, "what_if": 1}
    assert chart["total"] == 2 and len(chart["items"]) == 1
    second = client.get(URL + "?workspace=chartink&limit=1&offset=1").get_json()
    assert {r["id"] for r in chart["items"] + second["items"]} == {
        native,
        archive.search(store, OWNER, workspace="chartink", source="local")["items"][0]["id"],
    }
    for scope, family in (("python", "Momentum"), ("patterns", "Visual patterns · W")):
        page = client.get(URL + f"?workspace={scope}&q=chartink").get_json()
        assert page["total"] == 1 and page["items"][0]["family"] == family
        path = URL + "/" + page["items"][0]["id"]
        assert client.get(path + f"?workspace={scope}").status_code == 200
        assert client.get(path + "?workspace=chartink").status_code == 404
    assert client.get(URL + "/" + native + "?workspace=python").status_code == 404
    assert client.get(URL + "?workspace=python&source=research").status_code == 400
    assert client.get(URL + "?workspace=invalid").status_code == 400


def test_board_selects_intact_groups_and_recomputes_coverage(client, workspace, monkeypatch):
    store, root, index, doc = workspace
    sync(index, root, note=note(doc, root))
    local = archive.search(store, OWNER)["items"][0]["id"]
    native = "research_" + submit(client, source(client))
    board = {
        "default_cohort": "py",
        "version": 1,
        "generated": 100,
        "methods": [],
        "coverage": [
            {"id": local, "source": "local", "count": 1},
            {"id": native, "source": "research", "count": 5},
            {"id": "options_sim", "source": "options", "count": 8},
        ],
        "cohorts": [
            {"id": "py", "sources": [local], "count": 1},
            {"id": "scan", "sources": [native], "count": 5},
            {"id": "mixed", "sources": [local, native], "count": 6},
            {"id": "other", "sources": ["options_sim"], "count": 8},
        ],
    }
    monkeypatch.setattr(archive, "download", lambda *_: ("manifest", json.dumps(board).encode()))
    url = "/scanner-research/api/library/leaderboard?workspace="
    for scope, group, count in (("chartink", "scan", 5), ("python", "py", 1)):
        response = client.get(url + scope)
        assert "no-store" in response.headers["Cache-Control"]
        data = response.get_json()
        assert [x["id"] for x in data["cohorts"]] == [group]
        assert data["total"] == data["covered"] == 1
        assert data["variants"] == count and data["default_cohort"] == group
    assert client.get(url + "unknown").status_code == 400


def test_archive_mcp_search_native_jobs_are_visible_and_account_scoped(client, workspace):
    store, root, index, doc = workspace
    sync(index, root, note=note(doc, root))
    job_id = submit(client, source(client))
    key = "research_" + job_id
    found = research_mcp.dispatch(store, OWNER, "research_search_archive", {"query": "earlier"})
    assert found["total"] == 1
    assert "view=archive" in found["items"][0]["path"]
    page = archive.search(store, OWNER)
    assert page["total"] == 2
    assert sorted(page["counts"]) == ["backtest", "what_if"]
    assert archive.search(store, OWNER, source="research")["items"][0]["id"] == key
    assert archive.search(store, OWNER, kind="what_if")["counts"] == page["counts"]
    assert archive.search(store, OWNER, offset=1, limit=1)["items"] == page["items"][1:]
    with store.sessions.begin() as db:
        db.get(ResearchJob, job_id).status = "failed"
    exact = research_mcp.dispatch(store, OWNER, "research_search_archive", {"record_id": key})
    assert exact["status"] == "failed" and exact["open_url"].endswith(job_id)
    assert archive.search(store, "other")["total"] == 0
    with pytest.raises(LookupError):
        research_mcp.dispatch(store, "other", "research_search_archive", {"record_id": key})
    with pytest.raises(ValueError):
        research_mcp.dispatch(store, OWNER, "research_search_archive", {"owner": "other"})
    for query in ("limit=101", "offset=-1", "limit=x", "kind=bad", "source=bad", "q=" + "z" * 201):
        assert client.get(f"{URL}?{query}").status_code == 400


def test_measured_diagnostic_links_to_native_parent_and_excludes_failed_measurement(
    client, workspace
):
    store, *_ = workspace
    job = submit(client, source(client))

    def status(value):
        with store.sessions.begin() as db:
            run = db.get(ResearchJob, job)
            run.status = "completed"
            counts = json.dumps({"archive_resampling": {"status": value, "paths": 200}})
            receipt = db.get(ResearchExperiment, job)
            if receipt:
                receipt.counts = counts
            else:
                db.add(
                    ResearchExperiment(
                        job_id=job,
                        kind="portfolio_backtest",
                        specification="{}",
                        counts=counts,
                        identity="x",
                    )
                )

    status("unavailable")
    assert archive.search(store, OWNER, kind="monte_carlo")["total"] == 0
    status("measured")
    page = archive.search(store, OWNER, kind="monte_carlo")
    assert page["total"] == 1
    simulation = archive.detail(store, OWNER, page["items"][0]["id"])
    assert simulation["related"][0]["id"] == "research_" + job
    assert ["paths", "200"] in simulation["table"]
    assert simulation["open_url"].endswith(job)
    assert archive.detail(store, OWNER, "research_" + job)["related"][0]["id"] == simulation["id"]
    assert archive.search(store, "other", kind="monte_carlo")["total"] == 0


def test_options_beyond_the_fifty_recent_runs_are_discoverable(workspace, monkeypatch):
    from database import options_backtest_db as opt

    store, _, _, _ = workspace
    opt.Base.metadata.create_all(store.engine)
    sessions = sessionmaker(bind=store.engine)
    monkeypatch.setattr(opt, "session_factory", sessions)
    monkeypatch.setattr(opt, "ensure_schema", lambda: None)
    store.archive_options = True
    with sessions.begin() as db:
        db.add(
            opt.OptionsPlan(
                id="plan",
                owner=OWNER,
                source="test",
                coverage_mode="all",
                start_date="2025-01-01",
                end_date="2025-02-02",
                coverage={},
                created_at=1,
            )
        )
        for i in range(55):
            db.add(
                opt.OptionsRun(
                    id=str(i),
                    owner=OWNER,
                    plan_id="plan",
                    name=f"Example {i}",
                    script="test",
                    program="test",
                    settings={},
                    status="completed",
                    stage="done",
                    message="",
                    progress={},
                    summary={"trades": 3},
                    created_at=i + 1,
                    updated_at=i + 1,
                )
            )
    assert archive.search(store, OWNER, source="options", offset=50)["total"] == 55
    assert (
        archive.search(store, OWNER, source="options", offset=50)["items"][-1]["title"]
        == "Example 0"
    )
    assert archive.detail(store, OWNER, "options_0")["open_url"].endswith("/0/export/html")
    assert archive.search(store, "other")["total"] == 0
    with pytest.raises(LookupError):
        archive.detail(store, "other", "options_0")


def test_portfolio_components_share_one_receipt_and_do_not_contain_keys(workspace):
    store, _, _, _ = workspace
    body = {
        "holdings": [{"symbol": "EXAMPLE"}],
        "start_date": "2025-01-01",
        "end_date": "2025-03-01",
        "api_key": "private",
        "apikey": "private",
        "auth_token": "private",
    }
    payload = {
        "metrics": {"sharpe": 1.1},
        "monte_carlo": {"paths": 100, "block": 20, "seed": 12, "total_return": {"p05": -0.23}},
        "rebalancing_sweep": [{"policy": "monthly"}],
    }
    key = retain(store, OWNER, body, payload)
    record = archive.detail(store, OWNER, key)
    assert len(record["related"]) == 2
    mc = archive.search(store, OWNER, kind="monte_carlo", q="EXAMPLE")["items"][0]
    assert "seed 12" in mc["summary"]
    raw = archive.download(store, OWNER, mc["id"], "receipt")[1]
    assert b"private" not in raw and json.loads(raw)["result"] == payload
    assert raw == archive.download(store, OWNER, key, "receipt")[1]
    with pytest.raises(LookupError):
        archive.download(store, "other", key, "receipt")
    with store.sessions() as db:
        assert db.scalar(select(func.count()).select_from(ResearchArchivePayload)) == 1
        assert db.scalar(select(func.count()).select_from(Entry)) == 3

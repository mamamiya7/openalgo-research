"""Maintenance has no credentials, server process, live account or external services."""

import json
import os
import sys
import time
from contextlib import ExitStack

import pytest
from sqlalchemy import Column, MetaData, String, Table, insert, select
from sqlalchemy.exc import OperationalError

from database.research_db import ResearchStore
from services import research_archive as archive
from services.research_archive_files import INDEX_DIR, LOCAL, digest
from tools import research_archive_runtime as runtime


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "lab"
    folder = root / ".agent-native/experiments/sweep"
    folder.mkdir(parents=True)
    graph = root / "graphify-out/graph.json"
    graph.parent.mkdir()
    graph.write_text(
        json.dumps(
            {
                "directed": True,
                "multigraph": False,
                "nodes": [
                    {
                        "id": "prior",
                        "label": "Exit clock",
                        "source_file": ".agent-native/experiments/sweep/results.csv",
                    }
                ],
                "links": [],
            }
        )
    )
    index = ResearchStore(root / INDEX_DIR)
    index.archive_root, index.archive_owner = root, LOCAL
    try:
        index.initialize()
        yield root, folder, graph, index
    finally:
        index.close()


def age(path):
    then = time.time() - 60
    os.utime(path, (then, then))


def test_background_discovers_completed_work_updates_graph_and_keeps_old_evidence(project):
    root, folder, graph, index = project
    results = folder / "results.csv"
    results.write_text("name,net\ncontrol,42\n")
    assert "settle" in runtime.refresh(root, index, scheduled=True)["sync"]["status"]
    age(results)
    note = folder / "research-note.json"
    data = {
        "title": "Exit clock check",
        "status": "Rejected",
        "kind": "what_if",
        "key": "clock",
        "summary": "Original result unchanged",
        "files": [{"path": results.relative_to(root).as_posix(), "label": "data"}],
    }
    note.write_text(json.dumps(data))
    age(note)
    first = runtime.refresh(root, index, scheduled=True)
    assert first["notes_checked"] == 1 and first["graph"]["records"] == 3
    assert runtime.graph_matches(root, "exit clock")[0]["label"] == "Exit clock"
    hit = archive.search(index, LOCAL, source="local", kind="what_if")["items"][0]
    assert "oa_archive:" + hit["id"] in graph.read_text(encoding="utf8")
    before = graph.stat().st_mtime_ns
    second = runtime.refresh(root, index, scheduled=True)
    assert second["sync"]["status"] == second["graph"]["status"] == "unchanged"
    assert before == graph.stat().st_mtime_ns
    results.write_text("name,net\ncontrol,12345\n")
    age(results)
    third = runtime.refresh(root, index, scheduled=True)
    assert third["sync"]["revised"] == 2
    assert "notes_checked" not in runtime.refresh(root, index, full=True)
    assert archive.detail(index, LOCAL, hit["id"])["files"][0]["state"] == "changed"
    data["summary"] = "Changed sample"
    note.write_text(json.dumps(data))
    age(note)
    change = runtime.refresh(root, index, scheduled=True)
    assert change["graph"]["records"] == 3 and change["notes_checked"] == 1
    assert archive.detail(index, LOCAL, hit["id"])["status"] == "Earlier version"
    assert "oa_archive:" + hit["id"] not in graph.read_text(encoding="utf8")
    assert json.loads(graph.read_text(encoding="utf8"))["nodes"][0]["id"] == "prior"


def test_note_only_and_invalid_note_do_not_hide_prior_work(project):
    root, folder, graph, index = project
    note = folder / "research-note.json"
    note.write_text(
        json.dumps(
            {
                "title": "Monte Carlo test",
                "key": "mc",
                "kind": "monte_carlo",
                "status": "Stopped",
                "summary": "Insufficient data",
            }
        )
    )
    assert runtime.refresh(root, index)["graph"]["records"] == 1
    note.write_text("not valid")
    assert runtime.refresh(root, index)["notes_needing_review"]
    assert runtime.refresh(root, index)["graph"]["records"] == 1


def test_mount_readonly_and_invalid_binding_preserves_graph(project, tmp_path):
    root, folder, graph, index = project
    (folder / "report.html").write_text("<title>Prototype</title>")
    runtime.refresh(root, index)
    old = graph.read_bytes()
    host = tmp_path / "app"
    with ExitStack() as stack:
        for name in ("research_data", "db"):
            local = ResearchStore(host / name)
            stack.callback(local.close)
            local.initialize()
        users = Table("users", MetaData(), Column("username", String))
        users.create(local.engine)
        with local.sessions.begin() as db:
            db.execute(insert(users), {"username": "owner"})
        local.close()
        (host / "db/research.db").rename(host / "db/openalgo.db")
        mount = host / ".agent-native/research-archive.json"
        mount.parent.mkdir()
        mount.write_text(json.dumps({"root": str(root), "owner": "owner"}))
        (root / INDEX_DIR / runtime.SETTINGS).write_text(
            json.dumps({"installation": str(host), "binding_sha256": digest(mount.read_bytes())})
        )
        with runtime.sources(root, index) as (store, owner, only):
            assert owner == "owner" and not only
            with store.archive_options_sessions.begin() as db:
                assert db.scalar(select(users.c.username)) == "owner"
                with pytest.raises(OperationalError, match="readonly"):
                    db.execute(insert(users), {"username": "forbidden"})
        mount.write_text("{}")
        assert runtime.refresh(root, index)["graph"]["status"] == "unavailable"
        assert graph.read_bytes() == old


def test_concurrent_refresh_and_failure_release_lock(project):
    root, _, _, _ = project
    with runtime.publishing(root / INDEX_DIR):
        with pytest.raises(TimeoutError), runtime.publishing(root / INDEX_DIR, timeout=0):
            pytest.fail("Second publisher acquired the lock")
    with runtime.publishing(root / INDEX_DIR, timeout=0):
        pass


def test_missing_desktop_settings_never_replaces_combined_graph(project):
    root, folder, graph, index = project
    original = graph.read_bytes()
    (folder / "results.csv").write_text("variant,trades\nA,2\n")
    (root / INDEX_DIR / runtime.STATE).write_text(json.dumps({"mounted": True}))
    assert runtime.refresh(root, index)["graph"]["status"] == "unavailable"
    assert graph.read_bytes() == original


def test_before_can_read_existing_results_if_scan_fails(project, monkeypatch, capsys):
    from tools import research_archive as cli

    root, folder, _, index = project
    (folder / "report.html").write_text("<title>Exit clock review</title>")
    runtime.refresh(root, index)
    monkeypatch.setattr(cli, "PROJECT", root)
    monkeypatch.setattr(sys, "argv", ["archive", "before", "exit"])

    def broken(*args):
        raise ValueError("Unrelated new study")

    monkeypatch.setattr(runtime, "inventory", broken)
    cli.main()
    result = json.loads(capsys.readouterr().out)
    assert result["items"] and result["graph_matches"]
    assert "out of date" in result["warnings"][-1]
    monkeypatch.setattr(sys, "argv", ["archive", "after"])
    with pytest.raises(ValueError):
        cli.main()


def test_automatic_and_explicit_completion_share_one_version(project, monkeypatch, capsys):
    from tools import research_archive as cli

    root, folder, graph, _ = project
    note = folder / "research-note.json"
    note.write_text(
        json.dumps(
            {
                "key": "vbt",
                "title": "VectorBT",
                "kind": "backtest",
                "status": "Stopped",
                "summary": "No usable trades",
            }
        )
    )
    age(note)
    monkeypatch.setattr(cli, "PROJECT", root)
    monkeypatch.setattr(sys, "argv", ["archive", "tick"])
    cli.main()
    assert json.loads((root / INDEX_DIR / "heartbeat.json").read_text())["status"] == "ok"
    monkeypatch.setattr(sys, "argv", ["archive", "after", "--record", str(note)])
    cli.main()
    result = json.loads(capsys.readouterr().out)
    assert result["note"]["unchanged"] == 1 and result["graph"]["records"] == 1
    assert result["note"]["verified"]["status"] == "Stopped"
    assert result["note"]["record_id"] in graph.read_text(encoding="utf8")

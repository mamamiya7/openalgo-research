"""Exercise the shared publisher against isolated graphs and source trees."""

import json
import os
import sys
import time
from pathlib import Path

import pytest

from database.research_db import ResearchStore
from research import archive_graph as graph
from services.research_archive_files import INDEX_DIR
from tools import graphify_software as sw
from tools import research_archive_runtime as runtime


def read(path):
    return json.loads(path.read_bytes())


def save(path, value, *, stable=True):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(value, encoding="utf8")
    if stable:
        stamp = time.time() - 90
        os.utime(path, (stamp, stamp))


@pytest.fixture
def lab(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    folder = root / "graphify-out"
    home = tmp_path / "home"
    python = home / "AppData/Roaming/uv/tools/graphifyy/Scripts/python.exe"
    save(python, "isolated")
    monkeypatch.setattr(Path, "home", lambda: home)
    save(folder / ".graphify_python", str(python))
    save(
        folder / graph._SCOPE,
        json.dumps(
            {
                "source_sha256": {},
                "project_update": {"built_at": "2025-01-01T00:00:00Z"},
                "curated": "keep",
            }
        ),
    )
    save(
        folder / "graph.json",
        json.dumps(
            {
                "directed": True,
                "multigraph": False,
                "nodes": [
                    {
                        "id": "oa_work:overview",
                        "label": "Curated",
                        "source_file": "audit.md",
                        "community": 5,
                    }
                ],
                "links": [],
            }
        ),
    )
    (folder / "graph.html").write_bytes(graph.VIEW_MARK)
    index = ResearchStore(root / INDEX_DIR)

    def parse(python, root, paths):
        out = {}
        for p in paths:
            value = (root / p).read_text()
            if value == "syntax":
                out[p] = {"error": "SyntaxError"}
            elif p.endswith(".md"):
                out[p] = {
                    "sections": [{"location": "L1", "label": "decision", "description": value}]
                }
            else:
                out[p] = {
                    "module": p,
                    "symbols": [(p + value, value, "L2")],
                    "links": [(p, p + value, "contains", "L2", "EXTRACTED")],
                }
        return out

    monkeypatch.setattr(sw, "_parse", parse)
    try:
        index.initialize()
        yield root, folder, index
    finally:
        index.close()


def test_refresh_add_edit_rename_remove_and_noop(lab, monkeypatch):
    root, folder, index = lab
    code = root / "services/reader.py"
    doc = root / "docs/decision.md"
    save(code, "reader")
    save(doc, "Use `services/reader.py` for this operation.")
    initial = sw.refresh(root, index, scheduled=True)
    assert initial["updated"] == 2
    data = read(folder / "graph.json")
    assert any(
        e["relation"] == "references" and e["target"] == "services/reader.py" for e in data["links"]
    )
    assert "reader" in (folder / "graph.html").read_text("utf8")
    assert read(folder / graph._SCOPE)["curated"] == "keep"
    assert "Software and architecture" in (folder / "GRAPH_REPORT.md").read_text("utf8")
    stamp = (folder / "graph.json").stat().st_mtime_ns
    with monkeypatch.context() as patch:
        patch.setattr(sw, "_parse", lambda *a: pytest.fail("reparsed"))
        assert sw.refresh(root, index, scheduled=True)["status"] == "unchanged"
        os.utime(code, None)
        assert sw.refresh(root, index)["status"] == "unchanged"
    assert (folder / "graph.json").stat().st_mtime_ns == stamp
    save(code, "new_symbol")
    sw.refresh(root, index)
    assert "new_symbol" in (folder / "graph.html").read_text("utf8")
    assert "services/reader.pyreader" not in (folder / "graph.json").read_text("utf8")
    renamed = code.with_name("renamed.py")
    code.rename(renamed)
    assert sw.refresh(root, index)["removed"] == 1
    renamed.unlink()
    assert sw.refresh(root, index)["removed"] == 1
    data = read(folder / "graph.json")
    graph._validate(data)
    assert not any(n.get("source_file", "").endswith(".py") for n in data["nodes"])
    assert data["nodes"][0]["label"] == "Curated"


def test_unsettled_bad_and_retry(lab):
    root, folder, index = lab
    path = root / "frontend/src/view.tsx"
    save(path, "valid")
    sw.refresh(root, index)
    save(path, "syntax", stable=False)
    assert sw.refresh(root, index, scheduled=True)["pending"] == 1
    assert sw.refresh(root, index)["errors"] == {"frontend/src/view.tsx": "SyntaxError"}
    assert "valid" in (folder / "graph.html").read_text("utf8")
    save(path, "corrected")
    assert sw.refresh(root, index)["updated"] == 1
    assert read(folder / sw.HEALTH)["errors"] == {}
    assert "corrected" in (folder / "graph.html").read_text("utf8")


def test_failed_publication_does_not_advance_inventory(lab, monkeypatch):
    root, folder, index = lab
    path = root / "tools/tool.py"
    save(path, "first")
    sw.refresh(root, index)
    prev = (folder / sw.STATE).read_bytes()
    save(path, "second")
    with monkeypatch.context() as patch:

        def fail(*a):
            raise OSError("busy")

        patch.setattr(graph, "_publish", fail)
        with pytest.raises(OSError):
            sw.refresh(root, index)
    assert prev == (folder / sw.STATE).read_bytes()
    assert read(folder / sw.HEALTH)["status"] == "error"
    assert sw.refresh(root, index)["updated"] == 1


def test_scope_exclusions_and_daily_hash(lab):
    root, folder, index = lab
    for p in [
        ".env",
        "db/users.py",
        "keys/private.py",
        "services/secret.py",
        "services/config.yml",
        "frontend/node_modules/pkg/start.ts",
        "frontend/dist/script.js",
        "graphify-out/out.md",
        "log/t.txt",
        ".agent-native/experiments/unreviewed/script.py",
    ]:
        save(root / p, "omit")
    p = root / "research/module.py"
    save(p, "v1")
    assert sw.refresh(root, index)["tracked"] == 1
    stamp = p.stat().st_mtime_ns
    save(p, "v2")
    os.utime(p, ns=(stamp, stamp))
    state = read(folder / sw.STATE)
    state["verified"] = 0
    save(folder / sw.STATE, json.dumps(state))
    assert sw.refresh(root, index, scheduled=True)["updated"] == 1


def test_concurrent_writer_and_parser_race(lab, monkeypatch):
    root, folder, index = lab
    p = root / "tools/check.py"
    save(p, "version1")
    original = sw._parse

    def racing(*args):
        with runtime.publishing(root / INDEX_DIR, timeout=0):
            data = read(folder / "graph.json")
            data["nodes"].append(
                {"id": "foreign", "label": "Concurrent decision", "source_file": "evidence.md"}
            )
            save(folder / "graph.json", json.dumps(data))
        return original(*args)

    with monkeypatch.context() as patch:
        patch.setattr(sw, "_parse", racing)
        sw.refresh(root, index)
    assert any(n["id"] == "foreign" for n in read(folder / "graph.json")["nodes"])

    def edited(*args):
        result = original(*args)
        save(p, "version3")
        return result

    save(p, "version2")
    with monkeypatch.context() as patch:
        patch.setattr(sw, "_parse", edited)
        with pytest.raises(RuntimeError, match="Source changed"):
            sw.refresh(root, index)
    assert sw.refresh(root, index)["updated"] == 1


def test_desktop_and_checkout_do_not_collide():
    development = "services/a.py"
    installed = sw.DESKTOP + development
    delta = {path: {"module": "services_a"} for path in [development, installed]}
    base = {"directed": True, "multigraph": False, "nodes": [], "links": []}
    result, scope = sw._merge(
        base,
        {"source_sha256": {}},
        set(delta),
        {k: [0, 0, "digest"] for k in delta},
        delta,
        "today",
    )
    assert {n["id"] for n in result["nodes"] if n.get("software_file")} == {
        "services_a",
        "desktop:services_a",
    }
    assert list(scope["source_sha256"]) == [development]


def test_flattened_module_and_symbol_names_remain_distinct():
    first = "tools/task.py"
    second = "tools/task_parse.py"
    delta = {
        first: {
            "module": "tools_task",
            "symbols": [("tools_task_parse", "_parse()", "L72")],
            "links": [("tools_task", "tools_task_parse", "contains", "L72", "EXTRACTED")],
        },
        second: {"module": "tools_task_parse"},
    }
    base = {"directed": True, "multigraph": False, "nodes": [], "links": []}
    scope = {"source_sha256": {}}
    for _ in range(2):
        base, scope = sw._merge(
            base, scope, set(delta), {k: [0, 0, "digest"] for k in delta}, delta, "today"
        )
        target = next(e["target"] for e in base["links"] if e["source"] == "tools_task")
        assert next(n["label"] for n in base["nodes"] if n["id"] == target) == "_parse()"
        assert (
            next(n["label"] for n in base["nodes"] if n["id"] == "tools_task_parse")
            == "task_parse.py"
        )


def test_scheduler_does_not_drop_archive_when_parser_fails(lab, monkeypatch):
    from tools import research_archive as cli

    root, folder, index = lab
    order = []

    def broken(*args, **kwargs):
        order.append("software")
        raise RuntimeError("offline")

    def archive(*args, **kwargs):
        order.append("archive")
        return {"sync": {"status": "unchanged"}}

    monkeypatch.setattr(cli, "PROJECT", root)
    monkeypatch.setattr(sys, "argv", ["archive", "tick"])
    monkeypatch.setattr(sw, "refresh", broken)
    monkeypatch.setattr(cli, "_refresh", archive)
    with pytest.raises(SystemExit) as status:
        cli.main()
    assert status.value.code == 1
    assert order == ["software", "archive"]


def test_pending_batch_resumes_without_starvation(lab, monkeypatch):
    root, folder, index = lab
    monkeypatch.setattr(sw, "LIMIT", 1)
    save(root / "tools/broken.py", "syntax")
    save(root / "tools/good.py", "ready")
    assert sw.refresh(root, index, scheduled=True)["pending"] == 1
    assert sw.refresh(root, index, scheduled=True)["updated"] == 1
    assert "ready" in (folder / "graph.html").read_text("utf8")
    save(root / "tools/broken.py", "recovered")
    assert sw.refresh(root, index, scheduled=True)["status"] == "updated"
    assert sw.refresh(root, index, scheduled=True)["status"] == "unchanged"


def test_overlapping_publications_keep_pending_edits(lab, monkeypatch):
    root, folder, index = lab
    path = root / "tools/saved.py"
    save(path, "first")
    sw.refresh(root, index)
    old = (folder / sw.STATE).read_bytes()
    save(path, "second")
    publish = runtime.publishing
    with monkeypatch.context() as patch:
        patch.setattr(runtime, "publishing", lambda root, timeout: publish(root, timeout=0))
        for lock in (folder, root / INDEX_DIR):
            with publish(lock):
                result = sw.refresh(root, index, scheduled=True)
                assert result["status"] == "pending"
                assert (folder / sw.STATE).read_bytes() == old
    assert sw.refresh(root, index, scheduled=True)["updated"] == 1
    assert "second" in (folder / "graph.html").read_text("utf8")

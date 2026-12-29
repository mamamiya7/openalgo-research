"""Offline Graphify projection against synthetic graph files only."""

import json

import pytest

from research import archive_graph as archive


def base():
    return {
        "directed": True,
        "multigraph": False,
        "graph": {"custom": "untouched"},
        "built_at_commit": "original",
        "nodes": [
            {"id": "one", "label": "A", "source_file": "a/data.csv", "community": 7},
            {"id": "two", "label": "B", "source_file": "b/data.csv", "community": 9},
        ],
        "links": [{"source": "one", "target": "two", "relation": "cites", "weight": 0.5}],
        "hyperedges": [],
    }


def rows():
    return [
        {
            "id": "local_X",
            "title": "Fixed-size Monte Carlo",
            "kind": "monte_carlo",
            "summary": "Drawdown",
            "basis": "Trade resampling",
            "key": "note:lesson",
            "related": ["research_42", "research_42", "deleted", "local_X"],
            "files": ["a/data.csv", "a\\data.csv", "copy/data.csv"],
        },
        {"id": "research_42", "title": "Test", "status": "Rejected", "family": "Day"},
        {"id": "options_123", "title": "Spread", "related": ["local_X"]},
    ]


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def read(path):
    return json.loads(path.read_bytes())


def test_exact_paths_relationships_native_links_and_repeat(tmp_path, monkeypatch):
    graph = tmp_path / "graph.json"
    scope = tmp_path / "CURRENT_RUNTIME_SCOPE.json"
    viewer = tmp_path / "graph.html"
    report = tmp_path / "GRAPH_REPORT.md"
    write(graph, base())
    original_scope = {"files": 8, "source_sha256": {"a/data.csv": "digest"}, "nested": [123]}
    write(scope, original_scope)
    report.write_bytes(b"# Prior counts\r\nOld report")
    viewer.write_bytes(b"<html>custom</html>")
    result = archive.update_graph(tmp_path, rows())
    assert result["status"] == "updated"
    assert (result["records"], result["nodes"], result["edges"]) == (3, 6, 7)
    assert (result["evidence_links"], result["related_links"]) == (1, 2)
    saved = read(graph)
    assert saved["nodes"][:2] == base()["nodes"]
    assert saved["links"][:1] == base()["links"]
    assert saved["graph"] == base()["graph"]
    assert saved["built_at_commit"] == "original"
    assert all(n["_archive_projection"] == archive.ARCHIVE_LAYER for n in saved["nodes"][2:])
    assert all(edge["confidence"] == "EXTRACTED" for edge in saved["links"][1:])
    assert any(e["source"] == "oa_archive:local_X" and e["target"] == "one" for e in saved["links"])
    records = {n["archive_id"]: n for n in saved["nodes"] if "archive_id" in n}
    for record in rows():
        node = records[record["id"]]
        assert node["href"] == (
            f"http://127.0.0.1:5000/scanner-research?view=archive&id={record['id']}"
        )
        assert record["title"] in node["label"]
    assert "Trade resampling" in records["local_X"]["description"]
    assert read(scope).items() >= original_scope.items()
    assert read(scope)["edges"] == len(saved["links"])
    assert report.read_bytes().endswith(b"# Prior counts\r\nOld report")
    assert "6 nodes, 7 directed links" in (tmp_path / "GRAPH_HEALTH.md").read_text("utf-8")
    assert viewer.read_bytes() == b"<html>custom</html>"
    monkeypatch.setattr(archive, "_publish", lambda *_: pytest.fail("unexpected write"))
    assert archive.update_graph(tmp_path, rows()[::-1])["status"] == "unchanged"


def test_opt_in_view_refreshes_links_and_escapes_saved_content(tmp_path):
    graph, view = tmp_path / "graph.json", tmp_path / "graph.html"
    data = base()
    data["nodes"][1]["openalgo_topic"] = "note:lesson"
    data["nodes"][0]["openalgo_topic"] = "record:research_42"
    write(graph, data)
    view.write_bytes(archive.VIEW_MARK)
    records = rows()
    records[0]["title"] = "</script><script>alert(1)</script>"
    assert archive.update_graph(tmp_path, records)["html"] == "current"
    html = view.read_bytes()
    assert records[0]["title"].encode() not in html
    assert b"alert(1)" in html
    assert b"__GRAPH_DATA__" not in html
    assert any(
        edge["target"] == "two" and edge["relation"] == "documented_by"
        for edge in read(graph)["links"]
    )
    assert archive.update_graph(tmp_path, records)["status"] == "unchanged"
    archive.update_graph(tmp_path, records[1:])
    assert b"alert(1)" not in view.read_bytes()
    assert any(
        edge["source"] == "oa_archive:research_42" and edge["relation"] == "documented_by"
        for edge in read(graph)["links"]
    )
    archive.update_graph(tmp_path, records[2:])
    assert not any(edge["relation"] == "documented_by" for edge in read(graph)["links"])


def test_modification_removal_and_foreign_dependency(tmp_path):
    graph = tmp_path / "graph.json"
    write(graph, base())
    archive.update_graph(tmp_path, rows())
    modified = read(graph)
    modified["nodes"][3]["annotation"] = "keep me"
    write(graph, modified)
    changed = [{**rows()[0], "title": "Revised", "related": []}]
    result = archive.update_graph(tmp_path, changed)
    assert result["records"] == 1 and result["related_links"] == 0
    saved = read(graph)
    assert saved["nodes"][-1]["annotation"] == "keep me"
    assert "Revised" in saved["nodes"][-1]["label"]
    saved["links"].append({"source": "two", "target": "oa_archive:local_X"})
    write(graph, saved)
    with pytest.raises(ValueError, match="Dangling"):
        archive.update_graph(tmp_path, [])
    assert read(graph) == saved
    saved["links"].pop()
    write(graph, saved)
    archive.update_graph(tmp_path, [])
    assert read(graph) == base()


def test_absent_graph_is_never_created(tmp_path):
    missing = tmp_path / "missing"
    assert archive.update_graph(missing, rows())["status"] == "missing"
    assert not missing.exists()


def test_many_to_many_paths_are_joined_through_one_source(tmp_path):
    graph = tmp_path / "graph.json"
    data = base()
    data["nodes"].extend({"id": f"item{i}", "source_file": "results.csv"} for i in range(40))
    write(graph, data)
    inputs = [{"id": f"study{i}", "files": ["results.csv"]} for i in range(50)]
    result = archive.update_graph(tmp_path, inputs)
    assert (result["evidence_links"], result["shared_files"]) == (90, 1)
    saved = read(graph)
    path_node = next(n for n in saved["nodes"] if n["id"].startswith("oa_archive_file:"))
    assert sum(e["target"] == path_node["id"] for e in saved["links"]) == 50
    assert sum(e["source"] == path_node["id"] for e in saved["links"]) == 40
    archive.update_graph(tmp_path, [])
    assert read(graph) == data


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "dangling",
        "collision",
        "row_duplicate",
        "file",
        "scope",
        "marker",
        "multigraph",
        "bad_json",
    ],
)
def test_invalid_projection_leaves_all_files_intact(tmp_path, fault):
    graph = tmp_path / "graph.json"
    data = base()
    records = rows()
    if fault == "duplicate":
        data["links"] *= 2
    elif fault == "dangling":
        data["links"][0]["target"] = "absent"
    elif fault == "collision":
        data["nodes"].append({"id": "oa_archive_root"})
    elif fault == "row_duplicate":
        records.append(records[0])
    elif fault == "file":
        records[0]["files"] = ["../outside"]
    elif fault == "scope":
        write(tmp_path / "CURRENT_RUNTIME_SCOPE.json", [])
    elif fault == "marker":
        (tmp_path / "GRAPH_HEALTH.md").write_text(archive._START)
    elif fault == "multigraph":
        data["multigraph"] = True
    write(graph, data)
    if fault == "bad_json":
        graph.write_bytes(b'{"nodes":[],"nodes":{}}')
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}
    with pytest.raises(ValueError):
        archive.update_graph(tmp_path, records)
    assert before == {p: p.read_bytes() for p in tmp_path.iterdir()}


def test_concurrent_edits_and_failed_staging_leave_no_temps(tmp_path, monkeypatch):
    graph = tmp_path / "graph.json"
    write(graph, base())
    publish = archive._publish

    def race(original, updates):
        graph.write_bytes(b"concurrent edit")
        publish(original, updates)

    monkeypatch.setattr(archive, "_publish", race)
    with pytest.raises(RuntimeError, match="Concurrent"):
        archive.update_graph(tmp_path, rows())
    assert graph.read_bytes() == b"concurrent edit"
    assert list(tmp_path.iterdir()) == [graph]
    write(graph, base())
    monkeypatch.setattr(archive, "_publish", publish)

    def failed_flush(_fd):
        raise OSError("write failed")

    monkeypatch.setattr(archive.os, "fsync", failed_flush)
    with pytest.raises(OSError, match="write failed"):
        archive.update_graph(tmp_path, rows())
    assert read(graph) == base()
    assert list(tmp_path.iterdir()) == [graph]

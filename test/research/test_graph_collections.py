"""Collection membership across archive, software and offline view publications."""

import json
from collections import Counter

import pytest

from research import archive_graph
from research import graph_collections as groups
from tools import research_archive_runtime as runtime


@pytest.mark.parametrize(
    ("node", "expected"),
    [
        ({"id": "new", "kind": "strategy"}, groups.STRATEGIES),
        (
            {"id": "new", "source_file": "@desktop/strategies/scripts/paper.py", "_origin": "ast"},
            groups.STRATEGIES,
        ),
        ({"id": "new", "source_file": "chart.pine"}, groups.STRATEGIES),
        ({"id": "new", "archive": {"kind": "backtest", "title": "BTST strategy"}}, groups.RESEARCH),
        ({"id": "new", "archive": {"kind": "monte_carlo", "title": "Best return"}}, groups.RISK),
        ({"id": "new", "archive": {"kind": "validation"}}, groups.RISK),
        ({"id": "oa_lb:method:correlation"}, groups.RISK),
        ({"id": "oa_lb:group:example", "label": "Risk adjusted performance"}, groups.PERFORMANCE),
        ({"id": "new", "source_file": "study/strategy-metrics.csv"}, groups.PERFORMANCE),
        (
            {
                "id": "new",
                "label": "Monte Carlo",
                "_origin": "ast",
                "source_file": "services/monte_carlo.py",
            },
            groups.SOFTWARE,
        ),
        ({"id": "new", "source_file": "docs/adr/0003.md", "_origin": "ast"}, groups.DECISIONS),
        ({"id": "new", "archive": {"kind": "finding", "title": "High Sharpe"}}, groups.DECISIONS),
        (
            {"id": "new", "openalgo_collection": "Strategies", "label": "High Sharpe"},
            groups.STRATEGIES,
        ),
        ({"id": "new", "openalgo_collection": "unexpected"}, groups.RESEARCH),
    ],
)
def test_primary_collection(node, expected):
    index = groups.build([node], [])
    assert list(index) == list(groups.NAMES)
    assert groups.memberships(index) == {node["id"]: expected}


def test_publish_reclassify_remove_and_query(tmp_path):
    folder = tmp_path / "graphify-out"
    folder.mkdir()
    path = folder / "graph.json"
    viewer = folder / "graph.html"
    viewer.write_bytes(archive_graph.VIEW_MARK)
    manual = [
        {
            "id": "rule",
            "label": "Trading strategy",
            "community": 0,
            "community_name": "Matching name",
            "source_file": "rules.md",
        },
        {
            "id": "oa_work:study:one",
            "label": "Saved study",
            "community": 2,
            "community_name": "Matching name",
            "source_file": "one.json",
            "openalgo_topic": "note:x",
        },
        {
            "id": "evidence",
            "label": "Related data",
            "community": 2,
            "community_name": "Study evidence",
            "source_file": "one.csv",
        },
    ]
    links = [
        {"source": "rule", "target": "oa_work:study:one", "relation": "tested_in"},
        {"source": "oa_work:study:one", "target": "evidence", "relation": "study_file"},
    ]
    base = {
        "directed": True,
        "multigraph": False,
        "graph": {"other": "retain"},
        "nodes": manual,
        "links": links,
    }
    path.write_text(json.dumps(base))
    record = {"id": "local_x", "key": "note:x", "kind": "monte_carlo", "title": "Saved study"}
    for kind, expected in [("monte_carlo", groups.RISK), ("finding", groups.DECISIONS)]:
        record["kind"] = kind
        result = archive_graph.update_graph(folder, [record])
        current = json.loads(path.read_bytes())
        assert current["nodes"][:3] == manual and current["links"][:2] == links
        assert current["graph"]["other"] == "retain"
        index = current["graph"][groups.INDEX]
        assert Counter(k for entries in index.values() for k in entries) == Counter(
            n["id"] for n in current["nodes"]
        )
        assert sum(result["collections"].values()) == len(current["nodes"])
        assert {"oa_work:study:one", "oa_archive:local_x", "evidence"} <= set(index[expected])
        data = json.loads(viewer.read_text("utf8").split('id="data">')[1].split("</script>")[0])
        assert data["collections"] == list(groups.NAMES)
        assert {n[0]: n[7] for n in data["nodes"]} == groups.memberships(index)
        assert [n[8] for n in data["nodes"][:2]] == [0, 2]
        assert runtime.graph_matches(tmp_path, "saved study")[0]["collection"] == expected
        assert archive_graph.update_graph(folder, [record])["status"] == "unchanged"
    archive_graph.update_graph(folder, [])
    assert "oa_archive:local_x" not in path.read_text("utf-8")

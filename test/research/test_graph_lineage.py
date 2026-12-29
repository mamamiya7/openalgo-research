"""Graph publication and retrieval against temporary, non-trading evidence."""

import json
import os
import sys
import time
from contextlib import closing

import pytest

from database.research_db import ResearchExperiment, ResearchJob, ResearchStore
from research import archive_graph
from research import graph_collections as groups
from research.archive_import import _key
from services.research_archive_files import INDEX_DIR, LOCAL, _content, sync
from tools import research_archive as cli
from tools import research_archive_runtime as runtime
from tools.archive_lineage import native_sources, report_findings


def graph(tmp_path, nodes=(), links=()):
    folder = tmp_path / "graphify-out"
    folder.mkdir()
    (folder / "graph.html").write_bytes(archive_graph.VIEW_MARK)
    (folder / "graph.json").write_text(
        json.dumps(
            {
                "directed": True,
                "multigraph": False,
                "nodes": list(nodes),
                "links": list(links),
            }
        )
    )
    return folder


def test_before_prefers_the_threshold_over_years_before_pagination(tmp_path):
    from services import research_archive

    with closing(ResearchStore(tmp_path / INDEX_DIR)) as store:
        store.initialize()
        store.archive_root, store.archive_owner = tmp_path, LOCAL
        for key, title in [("rule", "RSI above 20"), ("review", "RSI review 2026")]:
            sync(
                store,
                tmp_path,
                note={
                    "key": key,
                    "title": title,
                    "family": "Filter",
                    "status": "Inconclusive",
                    "kind": "monte_carlo",
                    "summary": "Previously tested",
                },
            )

        def lookup(offset):
            return research_archive.search(
                store, LOCAL, source="local", q="RSI 20", limit=1, offset=offset, prefer_title=True
            )

        assert lookup(0)["total"] == 2
        assert lookup(0)["items"][0]["title"] == "RSI above 20"
        assert lookup(1)["items"][0]["title"] == "RSI review 2026"


def test_tick_before_show_after_and_change(tmp_path, monkeypatch, capsys):
    folder = graph(
        tmp_path,
        [
            {
                "id": "rule",
                "kind": "strategy",
                "label": "Original rule",
                "source_file": "rules.md",
                "openalgo_families": ["Alpha"],
            },
            {
                "id": "unrelated",
                "kind": "strategy",
                "label": "Filter study",
                "source_file": "other.md",
            },
        ],
        [
            {
                "source": "unrelated",
                "target": "rule",
                "confidence": "INFERRED",
                "relation": "related_to",
            }
        ],
    )
    study = tmp_path / ".agent-native/experiments/example"
    study.mkdir(parents=True)
    table = study / "results.csv"
    table.write_text("name,net\nbaseline,10\n")
    note = study / "research-note.json"
    data = {
        "key": "check/v1",
        "title": "Filter study",
        "family": "Alpha",
        "kind": "monte_carlo",
        "summary": "Test missed winners",
        "status": "Set aside",
        "keywords": "unique phrase",
        "files": [{"label": "Results", "path": table.relative_to(tmp_path).as_posix()}],
    }
    note.write_text(json.dumps(data))
    for path in (table, note):
        old = time.time() - 90
        os.utime(path, (old, old))
    monkeypatch.setattr(cli, "PROJECT", tmp_path)

    def call(*args):
        monkeypatch.setattr(sys, "argv", ["archive", *args])
        cli.main()
        return json.loads(capsys.readouterr().out or "{}")

    call("tick")
    first = call("before", "unique phrase")
    assert first["graph"]["status"] == "unchanged"
    assert len(first["research_paths"]) == 1
    path = first["research_paths"][0]
    assert path["collection"] == groups.RISK
    assert [s["node"] for s in path["strategies"]] == ["rule"]
    assert path["strategies"][0]["collection"] == groups.STRATEGIES
    assert path["findings"][0]["collection"] == groups.DECISIONS
    assert path["findings"][0]["excerpt"] == "Test missed winners"
    key = first["items"][0]["id"]
    assert call("show", key)["graph_connections"]["research_path"] == path
    assert call("after", "--record", str(note))["graph_connections"]["research_path"] == path
    # Same file name with revised content must not inherit the old verdict.
    table.write_text("name,net\nbaseline,900\n")
    result = call("before", "unique phrase")
    assert result["graph"]["status"] == "updated"
    saved = json.loads((folder / "graph.json").read_bytes())
    raw = next(
        n for n in saved["nodes"] if (n.get("archive", {}).get("key") or "").startswith("study:")
    )
    assert raw["lineage"] == {"subject": "strategy_set", "decisions": 0}
    data.update(strategy_ids=["unrelated"], summary="Revised finding")
    note.write_text(json.dumps(data))
    changed = call("after", "--record", str(note))["graph_connections"]["research_path"]
    assert [s["node"] for s in changed["strategies"]] == ["unrelated"]
    assert changed["findings"][0]["excerpt"] == "Revised finding"
    assert key not in (folder / "graph.json").read_text("utf8")


def test_curated_topic_and_ambiguous_family(tmp_path):
    a = {"id": "a", "kind": "strategy", "label": "Rule A", "openalgo_families": ["Same"]}
    b = {**a, "id": "b", "label": "Rule B"}
    lesson = {
        "id": "l",
        "kind": "decision",
        "label": "Winner missed",
        "openalgo_topic": "note:x",
        "source_file": "lesson.md",
        "source_location": "L7",
    }
    folder = graph(tmp_path, [a, b, lesson])
    record = {
        "id": "local_x",
        "title": "Rule A",
        "family": "Same",
        "key": "note:x",
        "status": "Rejected",
        "summary": "Lost",
        "kind": "monte_carlo",
    }
    result = archive_graph.update_graph(folder, [record])
    assert result["lineage"]["warnings"] == 1
    path = runtime.graph_connections(tmp_path, "local_x")["research_path"]
    assert path["strategies"] == [] and "ambiguous" in path["warning"]
    assert [f["node"] for f in path["findings"]] == ["l"]
    record["_strategy_ids"] = ["a", "b", "l"]
    result = archive_graph.update_graph(folder, [record])
    assert result["lineage"]["warnings"] == 1
    path = runtime.graph_connections(tmp_path, "local_x")["research_path"]
    assert {s["node"] for s in path["strategies"]} == {"a", "b"}
    assert archive_graph.update_graph(folder, [record])["status"] == "unchanged"
    archive_graph.update_graph(folder, [])
    assert json.loads((folder / "graph.json").read_bytes())["nodes"] == [a, b, lesson]


def test_scope_and_parent_findings_do_not_become_variant_decisions(tmp_path):
    folder = graph(tmp_path)
    rows = [
        {"id": "a", "title": "Trial set", "key": "study:a", "files": ["trial/result.csv"]},
        {"id": "b", "title": "Other", "key": "study:b", "files": ["other/result.csv"]},
        {
            "id": "c",
            "key": "lesson:c",
            "kind": "finding",
            "title": "Stopped",
            "status": "Saved",
            "summary": "Check data",
            "related": ["a"],
        },
        {
            "id": "d",
            "key": "series:d",
            "kind": "monte_carlo",
            "title": "Trial set",
            "related": ["a"],
        },
        {
            "id": "e",
            "key": "series:e",
            "kind": "monte_carlo",
            "title": "Trial set",
            "related": ["b"],
        },
    ]
    archive_graph.update_graph(folder, rows)
    first, second = runtime._paths(json.loads((folder / "graph.json").read_bytes()), ["d", "e"])
    assert first["strategies"] != second["strategies"]
    assert first["subject"] == "strategy_set"
    assert first["findings"] == [] and "study_context_only" not in second
    assert first["study_context_only"][0]["node"] == "oa_archive:c"
    assert first["study_context_only"][0]["via"] == "oa_archive:a"
    assert archive_graph.update_graph(folder, rows[::-1])["status"] == "unchanged"


def test_partial_review_requires_citation_and_exact_pin(tmp_path):
    folder = graph(tmp_path)
    a = {"path": "lab/a.csv", "sha256": "a"}
    b = {"path": "lab/b.csv", "sha256": "b"}
    study = {
        "id": "s",
        "title": "Grid",
        "key": _key("study", "lab"),
        "files": [a["path"], b["path"]],
        "_refs": [a, b],
    }
    series = {
        "id": "v",
        "title": "Grid variant",
        "key": "series:x",
        "kind": "monte_carlo",
        "related": ["s"],
    }
    review = {
        "id": "r",
        "title": "Review",
        "key": "note:x",
        "family": "Test comparison",
        "status": "Set aside",
        "summary": "Limited comparison",
        "_refs": [a],
        "files": [a["path"]],
    }
    for links, pin, expected in [
        ([], a, False),
        (["s"], a, True),
        (["s"], {**a, "sha256": "changed"}, False),
    ]:
        archive_graph.update_graph(
            folder, [study, series, {**review, "related": links, "_refs": [pin]}]
        )
        path = runtime.graph_connections(tmp_path, "v")["research_path"]
        assert not path["findings"] and bool(path.get("study_context_only")) == expected
        assert path["strategies"][0]["label"] == "Study scope · Grid"


def test_native_fingerprints_owner_isolation_and_simulation(tmp_path):
    folder = graph(tmp_path)
    with closing(ResearchStore(tmp_path / INDEX_DIR)) as store:
        store.initialize()
        with store.sessions.begin() as db:
            for key, owner in [("one", "owner"), ("two", "owner"), ("foreign", "other")]:
                db.add(
                    ResearchJob(
                        id=key,
                        owner=owner,
                        source_id="source",
                        config="{}",
                        status="completed",
                        created_at=1,
                        updated_at=1,
                    )
                )
                db.add(
                    ResearchExperiment(
                        job_id=key,
                        kind="portfolio_backtest",
                        identity=key,
                        specification=json.dumps(
                            {"portfolio": {"strategies": [{"name": "private rule"}]}}
                        ),
                    )
                )
        rows = [
            {"source": "research", "id": "research_" + key, "title": "Backtest", "related": []}
            for key in ["one", "two", "foreign"]
        ]
        native_sources(store, "owner", rows)
        assert rows[0]["_strategy"] == rows[1]["_strategy"]
        assert "_strategy" not in rows[2] and "private rule" not in json.dumps(rows)
        with pytest.raises(ValueError, match="strategy IDs"):
            sync(store, tmp_path, note={"key": "x", "summary": "Result", "strategy_ids": "bad"})
    rows[0]["_decisions"] = [("d", "Watch", "Risk review")]
    mc = {
        "id": "research_mc-one",
        "source": "research",
        "kind": "monte_carlo",
        "related": ["research_one"],
        "title": "Stress",
    }
    archive_graph.update_graph(folder, [*rows[:2], mc])
    saved = json.loads((folder / "graph.json").read_bytes())
    a, b, risk = runtime._paths(saved, ["research_one", "research_two", "research_mc-one"])
    assert a["strategies"][0]["node"] == b["strategies"][0]["node"] == risk["strategies"][0]["node"]
    assert risk["findings"][0]["relation"] == "parent_decision"
    assert not b["findings"]
    assert "private rule" not in json.dumps(saved)


@pytest.mark.parametrize(
    ("filename", "body"),
    [
        ("report.html", "<h1>Keep the baseline.</h1><p>Check again later.</p>"),
        ("report.md", "# Results\n\n**Keep the baseline.** Check again later."),
    ],
)
def test_historical_report_lead_requires_original_bytes(tmp_path, filename, body):
    path = ".agent-native/experiments/example/" + filename
    file = tmp_path / path
    file.parent.mkdir(parents=True)
    file.write_text(body, encoding="utf-8")
    ref = {**_content(tmp_path, path)[0], "path": path}
    record = {
        "id": "study",
        "title": "Weekly study",
        "key": "study:x",
        "_refs": [ref],
        "files": [path],
    }
    original = dict(record)
    report_findings(tmp_path, [record])
    assert record["_report_finding"][2:] == ("Keep the baseline.", "Check again later.")
    folder = graph(tmp_path)
    archive_graph.update_graph(folder, [record])
    hit = runtime.graph_connections(tmp_path, "study")["research_path"]["findings"][0]
    assert hit["relation"] == "reports_finding" and hit["source_file"] == path
    file.write_text(body + "changed")
    report_findings(tmp_path, [original])
    assert "_report_finding" not in original


def test_explicit_resampling_path_excludes_inferred_runs(tmp_path):
    path = "lab/periods.json"
    rules = [
        {
            "id": uid,
            "label": uid,
            "source_file": "rules.py",
            "_origin": "semantic",
            "community_name": "N1018 strategies and sizing",
            "members": [uid],
            "sizing": "Fixed",
        }
        for uid in ("rule", "guess")
    ]
    run = {"id": "run", "label": "Trial", "source_file": "trial/results.csv"}
    mc = {"id": "mc", "label": "Risk", "source_file": path}
    folder = graph(
        tmp_path,
        [*rules, run, mc],
        [
            {
                "source": "rule",
                "target": "run",
                "confidence": "EXTRACTED",
                "relation": "evaluated_in",
            },
            {
                "source": "guess",
                "target": "run",
                "confidence": "INFERRED",
                "relation": "evaluated_in",
            },
            {
                "source": "run",
                "target": "mc",
                "confidence": "EXTRACTED",
                "relation": "resampled_as",
            },
        ],
    )
    archive_graph.update_graph(
        folder,
        [
            {
                "id": "v",
                "title": "Paths",
                "key": _key("periods", path + "/mc"),
                "files": [path],
                "kind": "monte_carlo",
            }
        ],
    )
    hit = runtime.graph_connections(tmp_path, "v")["research_path"]
    assert [s["node"] for s in hit["strategies"]] == ["rule"]
    assert not hit["findings"]

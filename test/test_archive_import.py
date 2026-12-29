"""Synthetic, entirely offline archive discovery and grouping."""

import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from research.archive_import import discover, discover_files, is_evidence_path

STUDIES = ".agent-native/experiments"


def save(root, path, content):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")
    return file


def embedded(key, data):
    return f'<script type="application/json" id="{key}">{json.dumps(data)}</script>'


def test_research_folder_does_not_imply_an_optimization(tmp_path):
    save(tmp_path, "workspace/research/control/report.html", "<title>Research review</title>")
    save(tmp_path, "workspace/research/control/search.csv", "name,net\ncontrol,7\n")
    rows = {r["title"]: r["kind"] for r in discover(tmp_path)}
    assert rows == {"Research review": "backtest", "Research review · search": "optimization"}


def test_stable_study_groups_preserve_duplicates_and_cover_late_trials(tmp_path):
    source = f"{STUDIES}/alpha/results.csv"
    save(tmp_path, source, "test,net_pnl\nControl,0.01000\n")
    save(tmp_path, f"{STUDIES}/alpha/report.html", "<title>Two &amp; three</title>")
    master = {
        "fields": ["study", "test", "trial", "settings", "source", "validation", "net_pnl"],
        "rows": [
            ["Cases", "baseline", i, {"period": i}, "../alpha/results.csv", "Failed", -1.50]
            for i in range(51)
        ],
    }
    save(tmp_path, f"{STUDIES}/overview/00-all-btst-tests.html", embedded("catalog-data", master))
    csv = "study,label,path,dd_pct95,source\n" + "".join(
        f"Group {i % 2},Var-{i},same,39.0,alpha/results.csv\n" for i in range(98)
    )
    save(tmp_path, f"{STUDIES}/monte-carlo/catalogue.csv", csv)
    save(
        tmp_path, f"{STUDIES}/monte-carlo/inputs.json", '{"seed":73,"draws":100,"method":"A test."}'
    )
    rows = list(discover(tmp_path))
    assert rows == list(discover(tmp_path))
    assert len({r["key"] for r in rows}) == len(rows)
    assert all(not r["key"].startswith("note:") for r in rows)
    assert {k for r in rows for k in r["related"]} <= {r["key"] for r in rows}
    assert any(r["title"] == "Two & three" for r in rows)
    assert any("0.01000" in row for r in rows for row in r.get("table", []))
    groups = [r for r in rows if r["key"].startswith("group:")]
    assert len(groups) == 3
    grid = next(r for r in groups if r["kind"] == "optimization")
    assert len(grid["table"]) == 25
    assert "51 saved rows" in grid["summary"] and '{"period":50}' in grid["terms"]
    assert source in {item["path"] for item in grid["files"]}
    mc = next(r for r in groups if "Var-97" in r["terms"])
    assert "49 saved rows" in mc["summary"] and "1 distinct recorded path" in mc["summary"]
    assert "Seed 73" in mc["scope"] and "Draws 100" in mc["scope"]
    assert "A test." in mc["basis"]


def test_nested_standalone_csv_and_compressed_ledger(tmp_path):
    file = save(tmp_path, "workspace/backtests/example/v1/trials.csv.gz", "")
    with gzip.open(file, "wt", encoding="utf-8") as f:
        f.write("trial,label,net\n1,entry,101.50\n")
    save(tmp_path, "workspace/research/demo/withdrawals.csv", "period,net\nMay,-10.0\n")
    save(tmp_path, f"{STUDIES}/new/run/monte-carlo.csv", "book,mc_paths,mc_dd_p95\nX,100,20.1\n")
    save(tmp_path, f"{STUDIES}/new/run/trades.csv", "name,qty\nA,10\n")
    save(tmp_path, f"{STUDIES}/new/run/spot-results.parquet", "data reference")
    rows = [r for r in discover(tmp_path) if r["key"].startswith("series:")]
    assert len(rows) == 3
    assert {x["kind"] for x in rows} == {"optimization", "what_if", "monte_carlo"}
    assert "entry" in next(x["terms"] for x in rows if x["kind"] == "optimization")
    assert len(list(discover_files(tmp_path))) == 5


def test_curated_finding_uses_only_independently_admitted_evidence(tmp_path):
    save(tmp_path, f"{STUDIES}/case/report.html", "report")
    save(tmp_path, f"{STUDIES}/case/trades.csv", "trade,net\nX,10.3\n")
    report = [["Study", "Test", "Historical", "case/report.html"]]
    notes = [
        {
            "id": "exit",
            "report": 0,
            "kind": "What-if",
            "question": "Use a later exit?",
            "family": "Cases",
            "status": "Rejected",
            "scope": "2020",
            "answer": "No",
            "basis": "Compared exits",
            "next": "New time range",
            "sources": [["Ledger", "trades.csv"], ["Private", "../../../../private.json"]],
        }
    ]
    save(
        tmp_path,
        f"{STUDIES}/00-research-inventory.html",
        embedded("report-index", report) + embedded("finding-index", notes),
    )
    item = next(r for r in discover(tmp_path) if r["key"].startswith("finding:"))
    assert [f["label"] for f in item["files"]] == ["report.html", "trades.csv"]
    assert item["kind"] == "what_if" and item["summary"] == "No"
    assert item["status"] == "Source unavailable"


def test_periods_and_lessons_keep_original_scope_without_runtime_notes(tmp_path):
    folder = f"{STUDIES}/example"
    save(tmp_path, f"{folder}/results.csv", "label,net\nA,-20\n")
    save(
        tmp_path,
        f"{folder}/graph/periods.json",
        json.dumps(
            {"meta": {"mc_seed": 112}, "mc": [{"name": "A", "paths": 100, "period": "test"}]}
        ),
    )
    save(
        tmp_path,
        f"{folder}/graph/lessons.json",
        json.dumps(
            [
                {
                    "id": "fail",
                    "title": "Rejected",
                    "summary": "Unstable",
                    "source": f"{folder}/results.csv",
                }
            ]
        ),
    )
    save(
        tmp_path,
        f"{folder}/graph/recent/portfolio_notes.json",
        json.dumps(
            [
                {
                    "id": "sensitive",
                    "label": "Private",
                    "description": "Skip",
                    "source_file": "runtime/record.json",
                }
            ]
        ),
    )
    rows = list(discover(tmp_path))
    assert any(x["kind"] == "monte_carlo" and "112" in x["basis"] for x in rows)
    assert any(x["summary"] == "Unstable" for x in rows)
    assert "Private" not in json.dumps(rows)


@pytest.mark.parametrize(
    "name",
    [
        "live-my-study/report.html",
        "demo/credentials.json",
        "demo/.env",
        "research.db",
        "demo/tokens.csv",
        "demo/strategy.py",
        "demo/../results.csv",
        "demo\\results.csv",
        "demo//results.csv",
        "demo/script.html:zone",
        "demo/log/orders.csv",
        "demo/auth.json",
        "demo/.venv/summary.csv",
        "controller/installed.json",
        "demo/sessions-cookie.csv",
        "demo/quotes.csv",
        "demo/secret.csv",
        "demo/market.parquet",
    ],
)
def test_unapproved_paths_rejected(name):
    assert not is_evidence_path(f"{STUDIES}/{name}")
    assert not is_evidence_path("workspace/execution/results.csv")


def test_skip_redirected_files_and_directories(tmp_path, monkeypatch):
    save(tmp_path, f"{STUDIES}/one/report.html", "safe")
    save(tmp_path, f"{STUDIES}/two/report.html", "skip")
    save(tmp_path, f"{STUDIES}/one/ledger.csv", "skip")
    original = Path.lstat

    def redirected(p):
        if p.name in {"two", "ledger.csv"}:
            return SimpleNamespace(st_file_attributes=0x400)
        return original(p)

    monkeypatch.setattr(Path, "lstat", redirected)
    assert list(discover_files(tmp_path)) == [f"{STUDIES}/one/report.html"]


def test_reject_oversized_summary_without_silent_partial_ingestion(tmp_path):
    save(tmp_path, f"{STUDIES}/test/results.csv", "name\n" + "X" * 270000)
    with pytest.raises(ValueError, match="preview budget"):
        list(discover(tmp_path))


def test_ledger_only_study_allows_no_credential_siblings(tmp_path):
    directory = "workspace/research/idea/"
    save(tmp_path, directory + "ledger.csv", "trade,net\nC,0.0300\n")
    save(tmp_path, directory + "accessToken.json", "sensitive")
    save(tmp_path, directory + "API keys.csv", "sensitive")
    save(tmp_path, directory + "db.backup.json", "sensitive")
    [item] = discover(tmp_path)
    assert item["files"] == [{"label": "ledger.csv", "path": directory + "ledger.csv"}]

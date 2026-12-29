"""Offline regression checks. The fixture has no desktop connection or broker configuration."""

import json
import os
import time
from types import SimpleNamespace

import pytest

from database.research_db import ResearchStore
from research.archive_import import inventory
from research.leaderboard import BUILTINS, FILTERS, eligible, methods_from_note, prepare, sort_key
from research.leaderboard_history import GRID, TRIALS, summaries, translate
from research.leaderboard_local import COLUMNS, _metrics
from services import research_archive as archive
from services.research_archive_files import INDEX_DIR, LOCAL
from tools import research_archive_runtime as rt
from tools import strategy_leaderboard as lb
from tools import verified_rank as vr


def test_reuse_only_when_request_inputs_and_rules_match(lab, monkeypatch):
    root, index, file, graph = lab
    rt.refresh(root, index)
    args = SimpleNamespace(
        command="before",
        method="net",
        query="prior search",
        limit=1,
        offset=0,
        cohort="",
        dd_below=15,
        mc_above=0,
        min_trades=20,
    )
    first = vr.lookup(root, index, args)
    assert first["matching"] == 1 and first["results"][0]["id"] == "Y"
    assert first["verification"]["status"] == "checked"
    args.query = "same filters, different search text"
    with monkeypatch.context() as ctx:
        ctx.setattr(vr, "_verify", lambda *a: pytest.fail("Unnecessary recalculation"))
        assert vr.lookup(root, index, args)["verification"]["status"] == "reused"
    args.dd_below = 4
    assert vr.lookup(root, index, args)["matching"] == 0
    args.dd_below, args.mc_above = 15, 1
    assert vr.lookup(root, index, args)["matching"] == 0
    args.mc_above = 0
    assert vr.lookup(root, index, args, force=True)["verification"]["status"] == "checked"
    cache = root / INDEX_DIR / vr.CACHE
    entries = json.loads(cache.read_bytes())
    for e in entries.values():
        e["data"]["matching"] = 900
    cache.write_text(json.dumps(entries))
    clean = vr.lookup(root, index, args)
    assert clean["verification"]["status"] == "checked" and clean["matching"] == 1
    monkeypatch.setattr(vr, "_recipe", lambda: "new version")
    assert vr.lookup(root, index, args)["verification"]["status"] == "checked"
    assert vr.lookup(root, index, args)["verification"]["status"] == "reused"
    original = file.stat()
    file.write_bytes(file.read_bytes().replace(b",300,", b",301,"))
    os.utime(file, ns=(original.st_atime_ns, original.st_mtime_ns))
    with pytest.raises(ValueError, match="Evidence changed"):
        vr.lookup(root, index, args)
    rt.refresh(root, index, full=True)
    new = vr.lookup(root, index, args)
    assert new["verification"]["status"] == "checked" and new["results"][0]["net"] == 301
    graph.write_text('{"links":[]}')
    with pytest.raises(ValueError, match="Graphify"):
        vr.lookup(root, index, args)


def test_signed_account_scores_and_profit_factor():
    from research.leaderboard_parity import _score, reconciled_factor

    fields = {"wins": 3, "trades": 5, "avg_win": 30.38 / 3, "avg_nonwin": -5.125, "net": 20.13}
    assert reconciled_factor(fields) == pytest.approx(3038 / 1025)
    assert reconciled_factor(dict(fields, net=20.12)) is None
    assert reconciled_factor(dict(fields, trades=3)) is None
    flat = {"trades": 5, "wins": 2, "avg_win": 30, "avg_loss": -20, "net": 20}
    assert reconciled_factor(flat) == 1.5
    assert reconciled_factor(dict(flat, net=19.99)) is None
    assert reconciled_factor(dict(flat, trades=3)) is None
    assert reconciled_factor(dict(flat, avg_nonwin=-20, avg_loss="")) is None
    row = {
        "net": 3000,
        "ending": 103000,
        "year_paths": 1000,
        "trades": 500,
        "year_dd_p95": 20,
        "year_net_p05": -10000,
        "year_loss_pct": 9,
        "missing": 12,
    }
    value = _score(row, 1000)
    assert value["mc"] == -0.5 and value["unpriced_tickets"] == 12
    assert "dd95" not in value and value["year_dd95_pct"] == 20
    assert _score(row, 2000) == {}
    for change in ({"trades": 0}, {"year_dd_p95": 0}, {"ending": 102000}):
        assert _score(row | change, 1000) == {}


def test_trial_backfill_rejects_mismatched_and_ambiguous_accounts():
    from research.leaderboard_parity import _trials

    row = {
        "family": "rsi",
        "trial": 12,
        "parameters": '{"n":12}',
        "matched_prior_trade_fingerprint": "True",
        "full_after_cost_net": 9000,
        "full_charges": 200,
        "full_closed_trades": 20,
        "full_return_pct": 10,
        "full_intraday_max_drawdown_pct": 5,
    }
    ref = {
        "id": "rsi-12",
        "settings": row["parameters"],
        "net_pnl": 9000,
        "charges": 200,
        "closed_trades": 20,
        "open_trades": 0,
        "return_pct": 10,
        "max_drawdown_pct": 5,
        "starting_cash": 90000,
        "wins": 15,
        "win_rate_pct": 75,
        "profit_factor": 2,
    }
    for year in range(2021, 2025):
        row[f"{year}_net_pnl"] = ref[f"{year}_net_pnl"] = 1500
        row[f"{year}_trades"] = ref[f"{year}_closed_trades"] = 3
    assert dict(_trials([row], [ref])) == {2: {"wins": 15, "win": 75, "pf": 2}}
    assert not list(_trials([row], [ref, ref]))
    for change in (
        {"2021_net_pnl": 1499},
        {"charges": 199},
        {"settings": "{}"},
        {"open_trades": 1},
    ):
        assert not list(_trials([row], [ref | change]))


def test_recovery_open_recovered_flat_and_matched_days():
    from research.leaderboard_validation import account, pairs

    def path(values):
        return [(f"2026-01-{i:02d}", x, False) for i, x in enumerate(values, 1)]

    row, _ = account(100, path([110, 100, 80, 80, 91, 110, 100]))
    assert row["recovery_sessions"] == 3
    assert row["peak_to_recovery_sessions"] == 5
    assert row["underwater_sessions"] == 1
    assert row["drawdown_dates"]["trough"] == "2026-01-03"
    row, _ = account(100, path([80, 100, 120, 70, 80]))
    assert row["recovery_pending_sessions"] == 1 and "recovery_sessions" not in row
    row, _ = account(100, path([95, 100, 105]))
    assert row["recovery_sessions"] == 1 and row["drawdown_dates"]["peak"] == "opening capital"
    row, _ = account(100, path([100, 100, 100]))
    assert "recovery_sessions" not in row and "recovery_pending_sessions" not in row
    with pytest.raises(ValueError):
        account(100, path([102]) + path([104]))
    p = path([102, 99, 104, 102])
    p[1] = p[1][:2] + (True,)
    _, returns = account(100, p)
    assert list(returns) == [("2026-01-03", "2026-01-04")]
    series = {i: (i % 3 - 1) * 0.02 for i in range(60)}
    outcomes = dict(
        pairs(
            {
                "a": series,
                "b": {k: -v for k, v in series.items()},
                "constant": dict.fromkeys(series, 0),
                "short": {i + 1: v for i, v in series.items()},
            },
            "a",
        )
    )
    assert "correlation" not in outcomes["a"]
    assert outcomes["b"]["correlation"] == pytest.approx(-1)
    assert outcomes["b"]["abs_correlation"] == pytest.approx(1)
    assert "correlation" not in outcomes["constant"] and "correlation" not in outcomes["short"]
    assert outcomes["short"]["paired_sessions"] == 59


def test_no_holdout_credit_for_reused_or_overlapping_dates():
    from research.leaderboard_validation import validation

    case = {
        "train_end": "2022-12-31",
        "test_start": "2023-01-05",
        "test_end": "2023-12-31",
        "test_return_pct": "100",
        "test_trades": "45",
        "test_max_dd_pct": "15",
        "validation_kind": "retrospective",
        "decision": "failed",
        "evidence": "Prior review",
    }
    data = validation(case)
    assert (
        "oos_return_pct" not in data
        and data["later_return_pct"] == 100
        and data["test_passed"] == 0
    )
    assert "oos_return_pct" not in validation({**case, "validation_kind": "validation"})
    for changes in (
        {"test_start": "2022-12-31"},
        {"test_end": "2023-01-03"},
        {"validation_kind": "holdout"},
        {"validation_kind": "holdout", "locked_on": "2023-02-01"},
        {"test_return_pct": "nan"},
        {"test_trades": "-1"},
        {"evidence": ""},
    ):
        with pytest.raises((TypeError, ValueError)):
            validation(case | changes)
    assert (
        validation(case | {"validation_kind": "holdout", "locked_on": "2023-01-01"})[
            "oos_return_pct"
        ]
        == 100
    )


def test_publication_with_incremental_curves_and_decisions(lab):
    import csv
    from datetime import date, timedelta

    root, index, file, graph = lab
    rt.refresh(root, index)
    sessions = file.parent / "strategy-sessions.csv"

    def write_curves(delta=0):
        with sessions.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow("cohort variant_id date equity initial_equity reference_id".split())
            for variant, net in (("X", 100), ("Y", 300)):
                for i in range(70):
                    close = 1000 + (net + delta if i == 69 else i - (20 if i == 5 else 0))
                    w.writerow(
                        ["A", variant, date(2025, 1, 1) + timedelta(days=i), close, 1000, "X"]
                    )

    write_curves()
    decisions = file.parent / "strategy-validation.csv"
    decisions.write_text(
        "cohort,variant_id,train_end,test_start,test_end,validation_kind,test_return_pct,test_max_dd_pct,test_trades,decision,evidence,locked_on\nA,Y,2024-12-29,2025-01-01,2025-03-11,holdout,30,5,20,passed,frozen test ledger,2024-12-31\n"
    )
    updated = rt.refresh(root, index)
    assert updated["graph"]["status"] == "updated"
    assert not updated["leaderboard"].get("diagnostic_warnings")
    assert "oa_lb:method:recovery_sessions" in graph.read_text(encoding="utf-8")
    assert updated["leaderboard"]["variants"] == 3
    args = SimpleNamespace(
        command="before",
        method="oos_return_pct",
        cohort="",
        query="",
        limit=1,
        offset=0,
        min_oos=30,
        max_recovery=1,
        max_abs_correlation=1,
    )
    ranked = vr.lookup(root, index, args)
    assert ranked["results"][0]["id"] == "Y" and ranked["results"][0]["paired_sessions"] == 69
    assert ranked["results"][0]["test_passed"] == 1
    assert "Holdout passed" in ranked["results"][0]["name"]
    connected = rt.graph_connections(root, ranked["results"][0]["source"])
    assert any(e["relation"] == "derived_from" for e in connected["neighbors"])
    assert vr.lookup(root, index, args)["verification"]["status"] == "reused"
    args.max_recovery = 0
    assert vr.lookup(root, index, args)["matching"] == 0
    args.max_recovery = 1
    args.method = "correlation"
    args.min_oos = None
    args.reference = "Y"
    item = vr.lookup(root, index, args)["results"][0]
    assert item["id"] == "X" and item["correlation_reference"] == "Y"
    args.reference = "Z"
    with pytest.raises(ValueError, match="reference"):
        vr.lookup(root, index, args)
    args.reference = ""
    write_curves(1)
    with pytest.raises(ValueError, match="Evidence changed"):
        vr.lookup(root, index, args)
    result = rt.refresh(root, index, full=True)
    assert result["leaderboard"]["diagnostic_warnings"]
    assert vr.lookup(root, index, args)["matching"] == 0
    write_curves()
    assert not rt.refresh(root, index, full=True)["leaderboard"].get("diagnostic_warnings")
    assert vr.lookup(root, index, args)["matching"] == 1


@pytest.fixture
def lab(tmp_path):
    folder = tmp_path / ".agent-native/experiments/test"
    folder.mkdir(parents=True)
    file = folder / "strategy-metrics.csv"
    file.write_text(
        "cohort,variant_id,trades,wins,net_inr,max_dd_pct,sharpe,mc_score\nA,X,10,8,100,2,1,-0.1\nA,Y,20,14,300,4,2,1\nB,Z,5,5,900,0,1,\n"
    )
    graph = tmp_path / "graphify-out/graph.json"
    graph.parent.mkdir()
    graph.write_text(
        json.dumps(
            {
                "directed": True,
                "multigraph": False,
                "nodes": [{"id": "base", "label": "Original"}],
                "links": [],
            }
        )
    )
    index = ResearchStore(tmp_path / INDEX_DIR)
    index.leaderboard = True
    index.archive_root, index.archive_owner = tmp_path, LOCAL
    try:
        index.initialize()
        yield tmp_path, index, file, graph
    finally:
        index.close()


def test_ranks():
    rows = [
        {"id": "a", "sharpe": 3, "mc": -1, "dd": 0, "net": 20},
        {"id": "b", "sharpe": 2, "mc": 2, "dd": 5, "net": 20},
        {"id": "c", "sharpe": 2, "mc": 3, "dd": 2, "net": 9},
        {"id": "d", "sharpe": 4, "dd": -1, "net": 4},
    ]
    prepare(rows)
    assert [r.get("joint") for r in rows] == [3, 2, 2, None]
    assert [r.get("sharpe_rank") for r in rows] == [1, 2, 2, None]
    assert [r.get("profit_dd") for r in rows] == [None, 4, 4.5, None]
    assert [r["id"] for r in sorted(eligible(rows, BUILTINS[2]), key=sort_key(BUILTINS[2]))] == [
        "c",
        "b",
        "a",
    ]
    assert list(eligible(rows, BUILTINS[2], filters={"min_sharpe": 3}))[0]["joint"] == 3
    assert _metrics(
        {"wins": "1", "trades": "2", "score": 2, "dd95": 12345, "sharpe": "inf", "dd_pct": -10},
        COLUMNS,
    ) == {"wins": 1, "trades": 2, "win": 50, "dd": 10}


def test_automatic_cycle(lab):
    root, index, file, graph = lab
    custom = {
        "id": "risk_cap",
        "label": "Risk budget",
        "description": "Net profit with a cap",
        "direction": "desc",
        "metric": "net",
        "filters": {"max_dd": 3},
        "version": 1,
    }
    note = file.parent / "research-note.json"
    data = {
        "title": "Offline study",
        "key": "custom",
        "summary": "A synthetic check",
        "kind": "comparison",
        "status": "Checked",
        "methods": [custom],
        "files": [{"path": file.relative_to(root).as_posix(), "label": "Results"}],
    }
    note.write_text(json.dumps(data))
    for f in (note, file):
        os.utime(f, (time.time() - 60,) * 2)
    result = rt.refresh(root, index, scheduled=True)
    assert result["graph"]["status"] == "updated"
    assert result["leaderboard"]["variants"] == 3
    assert result["leaderboard"]["covered"] == result["leaderboard"]["total"]
    manifest, refs = lb.load(root, index)
    assert len(manifest["cohorts"]) == 2
    assert len(refs) == 2
    assert archive.search(index, LOCAL, source="local")["total"] == manifest["total"]
    assert json.loads(archive.download(index, LOCAL, "local_" + lb.KEY, "0")[1]) == manifest
    assert [file.relative_to(root).as_posix()] == inventory(root)[0]
    args = SimpleNamespace(
        command="rank",
        method="risk_cap",
        query="",
        limit=10,
        offset=0,
        cohort="",
        **dict.fromkeys(FILTERS),
    )
    ranked = lb.lookup(root, index, args)
    assert ranked["matching"] == 1 and ranked["results"][0]["id"] == "X"
    assert ranked["results"][0]["win"] == 80
    assert json.loads(graph.read_text(encoding="utf-8"))["nodes"][0] == {
        "id": "base",
        "label": "Original",
    }
    assert "oa_lb:method:risk_cap" in graph.read_text(encoding="utf-8")
    assert rt.refresh(root, index)["leaderboard"]["status"] == "unchanged"
    assert lb.load(root, index)[1] == refs
    custom["filters"]["max_dd"] = 6
    note.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Conflicting"):
        rt.refresh(root, index, explicit=note)
    custom["version"] = 2
    note.write_text(json.dumps(data))
    assert rt.refresh(root, index, explicit=note)["leaderboard"]["status"] == "updated"
    assert lb.lookup(root, index, args)["results"][0]["id"] == "Y"
    assert lb.load(root, index)[1][1] == refs[1]
    (root / refs[1]["path"]).write_text("bad")
    with pytest.raises(LookupError):
        archive.download(index, LOCAL, "local_" + lb.KEY, "1")
    assert rt.refresh(root, index)["leaderboard"]["status"] == "updated"
    assert lb.lookup(root, index, args)["results"][0]["id"] == "Y"


@pytest.mark.parametrize("kind", ["win", "import os", "", None])
def test_reject_override(kind):
    with pytest.raises(ValueError):
        methods_from_note(
            [
                {
                    "id": kind,
                    "metric": "net",
                    "label": "bad",
                    "version": 1,
                    "description": "Unknown",
                    "direction": "desc",
                }
            ]
        )


def test_legacy_sources_separate_units_and_windows():
    setup = {
        "rule": "S01",
        "stage": "test",
        "symbol": "NIFTY",
        "n": 40,
        "win": 0.375,
        "net": 350,
        "dd": 220,
    }
    _, row = next(translate(GRID + "lab/results.csv", 2, setup))
    assert _metrics(row, COLUMNS) == {"trades": 40, "win": 37.5}
    trial = {
        "trial": 4,
        "development_net": 53,
        "full_after_cost_net": 61,
        "full_return_pct": 3,
        "full_closed_trades": 11,
        "full_intraday_max_drawdown_pct": 5,
    }
    tables = list(translate(next(iter(TRIALS)), 3, trial))
    assert [r["net_inr"] for _, r in tables] == [53, 61]
    assert [r["period"] for _, r in tables] == ["Development only", "Full retrospective"]
    assert tables[0][1]["trades"] is None
    raw = json.dumps({"summary": {"closed_trades": 10, "net_pnl": 55}, "performance": {"wins": 4}})
    assert _metrics(next(summaries(raw))[1], COLUMNS) == {
        "net": 55,
        "trades": 10,
        "wins": 4,
        "win": 40,
    }


def test_late_arrival_reuses_earlier_tables(lab):
    root, index, file, graph = lab
    os.utime(file, (time.time() - 60,) * 2)
    rt.refresh(root, index)
    old, refs = lb.load(root, index)
    other = file.parent.parent / "paired"
    other.mkdir()
    study = other / "results.csv"
    study.write_text(
        "arm,paths,net_inr_p50,max_dd_pct_p50,return_pct_p05,losing_paths\nbase,20,690,7,-2,3\n"
    )
    os.utime(study, (time.time() - 60,) * 2)
    result = rt.refresh(root, index, scheduled=True)
    assert result["leaderboard"]["variants"] == 4 and result["graph"]["status"] == "updated"
    board, now = lb.load(root, index)
    assert refs[1] in now and old["generated"] != board["generated"]
    cohort = next(g for g in board["cohorts"] if "paired" in g["label"])
    payload = json.loads(archive.download(index, LOCAL, "local_" + lb.KEY, cohort["file"])[1])
    row = payload["groups"][cohort["id"]][0]
    assert (row["net"], row["dd"], row["p05"], row["loss"]) == (690, 7, -2, 15)
    assert "mc" not in row and "win" not in row
    assert cohort["id"] in graph.read_text(encoding="utf8")

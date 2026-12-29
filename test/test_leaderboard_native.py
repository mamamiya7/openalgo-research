"""Tiny synthetic receipts and an isolated SQLAlchemy store. No app or worker."""

import hashlib
import json

import pytest
from sqlalchemy import JSON, Column, MetaData, String, Table

from database.research_db import ResearchExperiment, ResearchJob, ResearchStore
from research.evaluation_basis import IDENTITIES, VERSION
from research.leaderboard_native import _portfolio_groups, _research_groups, native_groups


@pytest.fixture
def store(tmp_path):
    item = ResearchStore(tmp_path / "research_data")
    try:
        item.initialize()
        item.archive_owner = "synthetic-owner"
        item.archive_options_sessions = item.sessions
        yield item
    finally:
        item.close()


def summary(**extra):
    return {
        "initial_capital": 1_000,
        "closed_trades": 4,
        "win_rate_pct": 25.0,
        "max_drawdown_pct": 2,
        "net_return_pct": -1,
        "net_pnl": -10,
        "profit_factor": None,
        **extra,
    }


def report():
    return {
        "summary": summary(),
        "coverage": {
            "date_from": "2026-01-01",
            "date_to": "2026-02-01",
            "status": "warning",
            "provenance": {
                "acquisition_mode": "historify-native-prices-v1",
                "acquisition_status": "complete",
                "provider": "OpenAlgo Historify",
                "synthetic": False,
            },
        },
        "metric_basis": "daily_marked",
        "config": {"private_setting": "secret"},
        "analysis": {
            "metrics": {
                "account_annualized_return_pct": 123,
                "account_sharpe_ratio": -0.3,
                "account_calmar_ratio": None,
                "account_sortino_ratio": False,
            }
        },
    }


def save_job(store, key, data, *, owner="synthetic-owner", kind="backtest", mismatch=False):
    raw = json.dumps(
        {"kind": kind, "job_id": "wrong" if mismatch else key, "schema_version": 2, "result": data}
    ).encode()
    digest = hashlib.sha256(raw).hexdigest()
    path = store.root / "artifacts" / f"{digest}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(raw)
    with store.sessions.begin() as db:
        db.add(
            ResearchJob(
                id=key,
                owner=owner,
                source_id="synthetic-source",
                config="{}",
                status="completed",
                created_at=1,
                updated_at=1,
                result_artifact=digest,
            )
        )
        db.add(ResearchExperiment(job_id=key, kind=kind, specification="{}", identity="test"))
    return path


def record(key, source="research", status="completed"):
    return {"id": f"{source}_{key}", "source": source, "status": status}


def test_owner_artifact_boundaries_and_one_coverage_per_record(tmp_path, store):
    save_job(store, "good", report())
    save_job(store, "foreign", report(), owner="different-account")
    save_job(store, "tamper", report()).write_bytes(b"{}")
    save_job(store, "unknown", {**report(), "synthetic": True})
    save_job(store, "mismatch", report(), mismatch=True)
    save_job(store, "analysis", {}, kind="portfolio_analysis")
    save_job(store, "prepare", {}, kind="portfolio_prepare")
    records = [
        record(k)
        for k in ("good", "foreign", "tamper", "unknown", "mismatch", "analysis", "prepare")
    ]
    records.extend([record("failed", status="failed"), record("paused", "options", "paused")])
    results = list(native_groups(tmp_path, store, "synthetic-owner", records))
    assert [r[0] for r in results] == [r["id"] for r in records]
    assert all(not groups and reason for _, groups, reason in results[1:])
    assert "secret" not in json.dumps(results)
    assert "synthetic-owner" not in json.dumps(results)
    group = results[0][1][0]
    assert "coverage warnings" in group["description"]
    row = group["rows"][0]
    assert (row["net"], row["ret"], row["dd"], row["sharpe"], row["trades"]) == (
        -10,
        -1,
        2,
        -0.3,
        4,
    )
    assert not {"cagr", "pf", "wins", "sortino", "calmar"} & row.keys()
    assert next(native_groups(tmp_path, store, "other", [record("good")]))[1] == []


def trial(index, **extra):
    return {
        "trial_number": index,
        "config_id": f"{index:064x}",
        "summary": summary(),
        "config": {"cost_bps": 1, "slippage_bps": 0},
        **extra,
    }


def test_selection_and_later_period_are_separate_and_comparison_is_strict():
    basis = {
        "version": VERSION,
        "status": "verified",
        "comparison": {"currency": "INR", "capital": 1000, "id": "cash"},
        **dict.fromkeys(IDENTITIES, "same"),
        "evidence_id": "same",
    }
    rows = [
        trial(0, evaluation_basis=basis),
        trial(1, evaluation_basis=basis),
        trial(2, evaluation_basis={**basis, "cohort_id": "changed"}),
        trial(3, evaluation_basis={**basis, "status": "unknown"}),
        trial(4, evaluation_basis=basis, summary=summary(closed_trades=0, win_rate_pct=None)),
        trial(5),
        trial(6),
        trial(7, config={"cost_bps": 3, "slippage_bps": 0}),
    ]
    result = report()
    result["experiment"] = {"rows": rows, "pass_rows": rows, "trials": rows + rows}
    result["validation"] = {"test_from": "2026-02-02", "test_to": "2026-03-01", "result": report()}
    groups = list(_research_groups("research_test", "portfolio_optimize", result))
    assert [len(g["rows"]) for g in groups] == [2, 1, 1, 1, 2, 1, 1]
    assert "No closed trades" in groups[3]["label"]
    assert groups[4]["rows"][1]["line"] == 7
    assert "Later period" in groups[-1]["label"]
    assert "2026-02-02" in groups[-1]["label"]
    assert len({g["id"] for g in groups}) == len(groups)
    assert groups == list(_research_groups("research_test", "portfolio_optimize", result))


def test_closing_recovery_and_chronological_native_validation():
    result = report()
    result["equity_curve"] = [
        {"date": "2026-01-01", "equity": 1010},
        {"date": "2026-01-01", "equity": 1000},
        {"date": "2026-01-02", "equity": 950},
        {"date": "2026-01-05", "equity": 1000},
        {"date": "2026-01-06", "equity": 990},
    ]
    row = list(_research_groups("research_test", "backtest", result))[0]["rows"][0]
    assert row["recovery_sessions"] == 1 and row["close_max_dd_pct"] == pytest.approx(5)
    assert row["dd"] == 2 and row["underwater_sessions"] == 1
    result["equity_curve"][-1]["equity"] = 995
    row = list(_research_groups("research_test", "backtest", result))[0]["rows"][0]
    assert "recovery_sessions" not in row
    result["experiment"] = {"rows": [trial(3)]}
    result["validation"] = {
        "train_to": "2026-02-01",
        "shared_positions_across_periods": False,
        "test_from": "2026-02-02",
        "test_to": "2026-03-01",
        "result": report(),
    }
    row = list(_research_groups("research_test", "optimize", result))[-1]["rows"][0]
    assert row["validation_return_pct"] == -1 and "oos_return_pct" not in row
    result["validation"]["shared_positions_across_periods"] = True
    assert (
        "validation_return_pct"
        not in list(_research_groups("research_test", "optimize", result))[-1]["rows"][0]
    )
    result["validation"]["shared_positions_across_periods"] = False
    result["validation"]["train_to"] = "2026-02-02"
    row = list(_research_groups("research_test", "optimize", result))[-1]["rows"][0]
    assert "validation_return_pct" not in row


def test_independent_fold_training_tests_and_scenarios():
    fold = {
        "window": {},
        "training_ranks": [trial(1), trial(2)],
        "test_report": report(),
        "sensitivities": [{"name": "Double fees", "report": report()}],
    }
    result = {
        **report(),
        "metric_basis": "independent_fold_daily_marked",
        "experiment": {"folds": [fold, fold]},
    }
    groups = list(_research_groups("research_test", "research", result))
    assert [len(g["rows"]) for g in groups] == [2, 1, 1, 2, 1, 1]
    assert len({g["id"] for g in groups}) == 6
    assert "Double fees" in groups[2]["label"]


def test_options_native_tear_sheet_uses_percentage_and_closed_net_trades(tmp_path, store):
    runs = Table(
        "options_bt_run",
        MetaData(),
        Column("id", String, primary_key=True),
        Column("owner", String),
        Column("status", String),
        Column("summary", JSON),
        Column("result", JSON),
    )
    runs.create(store.engine)
    saved = {
        "starting_cash": 1_000,
        "net_pnl": 10,
        "marked_pnl": 5,
        "closed_trades": 2,
        "max_drawdown": 110,
    }
    result = {
        "summary": saved,
        "equity": [{"time": 100, "equity": 1100}, {"time": 200, "equity": 990}],
        "trades": [{"net_pnl": 20}, {"net_pnl": -10}],
        "coverage": {"source": "imported historical data", "mode": "sample"},
    }
    with store.sessions.begin() as db:
        for key, stale in (("normal", False), ("stale", True)):
            result["equity"][-1]["stale_mark"] = stale
            db.execute(
                runs.insert().values(
                    id=key,
                    owner="synthetic-owner",
                    status="completed",
                    summary=saved,
                    result=result,
                )
            )
    receipts = list(
        native_groups(
            tmp_path,
            store,
            "synthetic-owner",
            [record("normal", "options"), record("stale", "options")],
        )
    )
    group = receipts[0][1][0]
    row = group["rows"][0]
    assert "Sampled strikes" in group["description"]
    assert (row["dd"], row["ret"], row["net"], row["win"], row["pf"]) == (10, 0.5, 10, 50, 2)
    assert (row["avg_win"], row["avg_loss"], row["wins"]) == (20, -10, 1)
    assert "ret" not in receipts[1][1][0]["rows"][0]


def test_bootstrap_tail_and_portfolio_units_are_not_trade_metrics():
    result = {
        "metrics": {"cagr": 0.2, "max_drawdown": -0.25, "win_rate": 0.7},
        "rebalancing_sweep": {"variants": [{"total_return": -0.04}]},
        "monte_carlo": {
            "paths": 200,
            "total_return": {"p05": -0.1},
            "max_drawdown": {"p05": -0.45, "p95": -0.05},
            "probability_of_loss": 0.33,
        },
    }

    def project(kind):
        return _portfolio_groups("portfolio_test", kind, result)[0]["rows"][0]

    mc = project("monte_carlo")
    assert (mc["p05"], mc["dd95"], mc["loss"]) == (-10, 45, 33)
    assert "mc" not in mc
    portfolio = project("backtest")
    assert portfolio["cagr"] == 20 and portfolio["dd"] == 25
    assert "win" not in portfolio
    assert project("what_if")["ret"] == -4


def test_portfolio_receipt_uses_bound_owner_and_payload_integrity(tmp_path, store):
    from database.research_db import ResearchArchivePayload
    from services.research_archive_portfolio import retain

    receipt = retain(
        store,
        "synthetic-owner",
        {"holdings": [{"symbol": "TEST"}], "start_date": "2025-01-01", "end_date": "2026-01-01"},
        {"status": "success", "metrics": {"cagr": 0.08}, "meta": {}},
    )
    records = [record(receipt.partition("_")[2], "portfolio")]
    assert (
        next(native_groups(tmp_path, store, "synthetic-owner", records))[1][0]["rows"][0]["cagr"]
        == 8
    )
    with store.sessions.begin() as db:
        db.query(ResearchArchivePayload).update({"payload": b"damaged"})
    _, groups, reason = next(native_groups(tmp_path, store, "synthetic-owner", records))
    assert groups == [] and reason

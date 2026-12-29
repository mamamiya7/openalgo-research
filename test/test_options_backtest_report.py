import csv
import io
from copy import deepcopy
from datetime import datetime

import pytest

from services.options_backtest_report import (
    IST,
    build_options_tear_sheet,
    options_tear_sheet_html,
    options_trades_csv,
)


def _time(value):
    return int(datetime.fromisoformat(value).replace(tzinfo=IST).timestamp())


@pytest.fixture
def run():
    monday = _time("2026-10-12T09:23:00")
    second_week = _time("2026-10-19T09:23:00")
    return {
        "id": "options-result",
        "name": "October <run>",
        "start_date": "2026-10-12",
        "end_date": "2026-10-20",
        "data_digest": "saved-source",
        "result": {
            "coverage": {"mode": "sample", "price_basis": "minute_open_only"},
            "assumptions": {
                "capital_model": "fixed_starting_cash",
                "settings": {"slippage_bps": 5},
            },
            "summary": {
                "starting_cash": 1000,
                "peak_cash_required": 500,
                "marked_pnl": 100,
                "marked_equity": 1100,
                "realized_charges": 30,
                "open_position_charges": 10,
                "slippage_cost": 8,
                "tick_rounding_cost": 2,
                "total_price_impact": 10,
                "charge_breakdown": {"brokerage": 30, "stt": 10, "total": 40},
                "charges": 40,
                "gross_pnl": 130,
                "net_pnl": 100,
                "open_trades": 0,
                "max_drawdown": 200,
            },
            "trades": [
                {
                    "symbol": "=UNTRUSTED()",
                    "side": "CE",
                    "entry_time": monday - 60,
                    "exit_time": monday,
                    "exit_reason": "next_session_square_off",
                    "net_pnl": 150,
                    "entry_fill": {
                        "reference_price": 100,
                        "basis": "minute_open",
                        "charges": {"brokerage": 15},
                    },
                },
                {
                    "symbol": "NSE:PE",
                    "side": "PE",
                    "entry_time": second_week - 60,
                    "exit_time": second_week,
                    "exit_reason": "stop_loss",
                    "net_pnl": -50,
                },
            ],
            "equity": [
                {"time": monday, "equity": 1200},
                {"time": second_week - 60, "equity": 1000},
                {"time": second_week, "equity": 1100},
            ],
            "gaps": [{"reason": "missing_monitored_prices"}],
        },
    }


def test_saved_metrics_use_marks_and_exit_week_without_mutating_evidence(run):
    before = deepcopy(run)
    report = build_options_tear_sheet(run)
    assert run == before
    assert report["quality"]["sampled_strikes"]
    assert report["quality"]["gap_count"] == 1
    assert report["quality"]["sessions"] == 2
    assert report["account"]["marked_return_pct"] == 10
    assert report["account"]["max_drawdown_pct"] == pytest.approx(-200 / 1200 * 100)
    assert report["costs"]["breakdown"]["stt"] == 10
    assert report["costs"]["total_price_impact"] == 10
    assert report["trade_stats"]["profit_factor"] == 3
    assert report["trade_stats"]["win_rate_pct"] == 50
    assert [group["net_pnl"] for group in report["trade_stats"]["by_side"]] == [150, -50]
    assert [row["week_start"] for row in report["weekly"]] == ["2026-10-12", "2026-10-19"]
    assert [row["equity_change"] for row in report["weekly"]] == [200, -100]
    assert [row["realized_pnl"] for row in report["weekly"]] == [150, -50]


def test_old_runs_and_stale_marks_preserve_unknowns(run):
    run["result"]["summary"] = {
        "charges": 45,
        "net_pnl": 120,
        "starting_cash": 1000,
        "marked_pnl": 120,
    }
    run["result"]["assumptions"] = ["Legacy saved fill basis"]
    run["result"]["equity"][-1]["stale_mark"] = True
    run["result"]["trades"].pop()
    report = build_options_tear_sheet(run)
    assert report["quality"]["stale_at_end"]
    assert report["account"]["marked_return_pct"] is None
    assert report["costs"]["slippage_cost"] is None
    assert report["costs"]["charges"] == 45
    assert report["trade_stats"]["profit_factor"] is None
    assert report["weekly"][-1]["equity_change"] is None


def test_exports_are_escaped_auditable_and_legacy_fill_fields_stay_blank(run):
    html = options_tear_sheet_html(run)
    assert "October &lt;run&gt;" in html
    assert "<run>" not in html
    assert "Drawdown from equity peak" in html
    assert "saved-source" in html
    rows = list(csv.DictReader(io.StringIO(options_trades_csv(run))))
    assert rows[0]["symbol"] == "'=UNTRUSTED()"
    assert rows[0]["entry_brokerage"] == "15"
    assert rows[0]["entry_time_ist"] == "2026-10-12T09:22:00+05:30"
    assert rows[1]["net_pnl"] == "-50"
    assert rows[1]["entry_reference"] == ""

import shutil
import subprocess
from datetime import date, datetime, time
from pathlib import Path

import pytest

from services.options_backtest_engine import (
    FIA_SCRIPT,
    IST,
    OptionsBacktestCancelled,
    OptionsBacktestError,
    replay_options,
    validate_program,
)

ROOT = Path(__file__).resolve().parents[1]
FROM = "2026-12-07"
EXPIRY = "2026-12-08"
TAIL = "2026-12-09"
NEXT_WEEK = "2026-12-15"


def compile_source(source):
    if not shutil.which("node") or not (ROOT / "frontend/node_modules/openalgo-script").is_dir():
        pytest.skip("OpenScript compiler is available after npm ci")
    runner = """
import fs from "node:fs";
import * as engine from "./frontend/node_modules/openalgo-script/dist/core/index.js";
const text = fs.readFileSync(0, "utf8");
const h = engine.sourceFile("fia.oscript", text);
const b = new engine.DiagnosticBag();
const t = engine.parseTokens(h, engine.lex(h, b), b);
const p = engine.emit(h, engine.check(h, t, b), b, {}).program;
const errors = b.ordered().filter((d) => d.severity === "error");
if (errors.length) { console.error(errors); process.exit(1); }
process.stdout.write(engine.canonicalise(p));
"""
    return subprocess.run(
        ["node", "--input-type=module", "-e", runner],
        cwd=ROOT,
        input=source,
        text=True,
        capture_output=True,
        check=True,
        timeout=20,
    ).stdout


@pytest.fixture(scope="module")
def compiled():
    return compile_source(FIA_SCRIPT)


def stamp(day, clock):
    return int(
        datetime.combine(date.fromisoformat(day), time.fromisoformat(clock), IST).timestamp()
    )


def dataset():
    sessions = [FROM, EXPIRY, TAIL]
    symbols = {
        "A-CE": (EXPIRY, "CE", 65),
        "B-CE": (EXPIRY, "CE", 65),
        "A-PE": (EXPIRY, "PE", 65),
        "NEXT-CE": (NEXT_WEEK, "CE", 75),
        "NEXT-PE": (NEXT_WEEK, "PE", 75),
    }
    available = {
        "A-CE": [
            (FROM, "09:20", 62),
            (FROM, "09:22", 119),
            (FROM, "09:23", 95),
            (FROM, "15:10", 90),
            (EXPIRY, "09:21", 47),
        ],
        "B-CE": [(FROM, "09:20", 61), (FROM, "09:23", 400)],
        "A-PE": [(FROM, "09:20", 64), (FROM, "09:23", 97), (EXPIRY, "09:23", 40)],
        "NEXT-CE": [(EXPIRY, "09:20", 60), (EXPIRY, "09:23", 90), (TAIL, "09:24", 99)],
        "NEXT-PE": [(EXPIRY, "09:20", 64), (EXPIRY, "09:23", 80), (EXPIRY, "15:00", 200)],
    }
    return {
        "sessions": sessions,
        "weekly_expiries": [EXPIRY, NEXT_WEEK],
        "exit_only": [TAIL],
        "session_hours": {day: {"open": "09:15", "close": "15:30"} for day in sessions},
        "contracts": [
            {"symbol": symbol, "expiry": expiry, "side": side, "lot_size": qty, "tick_size": 0.05}
            for symbol, (expiry, side, qty) in symbols.items()
        ],
        "candles": {
            symbol: [
                {
                    "timestamp": stamp(day, at),
                    "open": price,
                    "high": 500,
                    "low": 0.05,
                    "close": 499,
                    "volume": 10,
                }
                for day, at, price in prices
            ]
            for symbol, prices in available.items()
        },
        "coverage": {"mode": "sample", "source": "sparse synthetic verification"},
    }


def test_independent_entries_actual_fill_stop_and_expiry_roll(compiled):
    report = replay_options(FIA_SCRIPT, compiled, {"slippage_bps": 100}, dataset())
    assert report["summary"]["closed_trades"] == 3
    ce, pe, rollover = report["trades"]
    assert ce["symbol"] == "A-CE"
    assert ce["entry_time"] == stamp(FROM, "09:23")
    assert ce["entry_price"] == 95.95
    assert ce["stop_price"] == 47.975
    assert ce["exit_time"] == stamp(EXPIRY, "09:21")
    assert ce["exit_reason"] == "stop_loss"
    assert pe["entry_time"] == stamp(FROM, "09:23")
    assert pe["exit_reason"] == "next_session_square_off"
    assert pe["exit_time"] == stamp(EXPIRY, "09:23")
    assert rollover["symbol"] == "NEXT-CE"
    assert rollover["entry_time"] == stamp(EXPIRY, "09:23")
    assert rollover["quantity"] == 75
    assert report["summary"]["open_trades"] == 0
    assert report["summary"]["charges"] > 0
    assert report["summary"]["starting_cash"] == report["summary"]["peak_cash_required"]
    assert report["summary"]["net_pnl"] < report["summary"]["gross_pnl"]
    assert any(gap["reason"] == "square_off_delayed_to_first_quote" for gap in report["gaps"])


@pytest.mark.parametrize("stopped_side, opposite_side", [("CE", "PE"), ("PE", "CE")])
def test_same_minute_stop_releases_cash_for_opposite_side(compiled, stopped_side, opposite_side):
    stopped_symbol, opposite_symbol = f"A-{stopped_side}", f"A-{opposite_side}"
    case = dataset()
    case["sessions"] = [FROM, EXPIRY]
    case["exit_only"] = [EXPIRY]
    case["weekly_expiries"] = [EXPIRY]
    case["session_hours"].pop(TAIL)
    case["contracts"] = [
        contract
        for contract in case["contracts"]
        if contract["symbol"] in (stopped_symbol, opposite_symbol)
    ]
    prices = {
        stopped_symbol: [
            (FROM, "09:20", 62),
            (FROM, "09:23", 100),
            (FROM, "09:30", 350),
            (FROM, "10:00", 50),
            (FROM, "10:01", 120),
        ],
        opposite_symbol: [
            (FROM, "09:20", 62),
            (FROM, "09:23", 80),
            (FROM, "10:00", 93),
            (EXPIRY, "09:20", 120),
            (EXPIRY, "09:23", 110),
        ],
    }
    case["candles"] = {
        symbol: [
            {"timestamp": stamp(day, clock), "open": price} for day, clock, price in observations
        ]
        for symbol, observations in prices.items()
    }

    report = replay_options(FIA_SCRIPT, compiled, {"capital": 10_000}, case)

    assert report["summary"]["closed_trades"] == 2
    assert report["summary"]["open_trades"] == 0
    stopped, opposite = report["trades"]
    assert stopped["side"] == stopped_side
    assert stopped["entry_price"] == 100
    assert stopped["exit_price"] == stopped["stop_price"] == 50
    assert stopped["exit_reason"] == "stop_loss"
    assert stopped["exit_time"] == opposite["entry_time"] == stamp(FROM, "10:00")
    assert opposite["side"] == opposite_side
    assert opposite["entry_price"] == 93
    assert opposite["exit_time"] == stamp(EXPIRY, "09:23")
    assert opposite["exit_reason"] == "next_session_square_off"
    orders_at_flip = [
        (event["side"], event["kind"])
        for event in report["events"]
        if event["time"] == stamp(FROM, "10:00")
    ]
    assert orders_at_flip == [(stopped_side, "exit"), (opposite_side, "entry")]


def test_script_settings_change_fills_and_ohlc_rows_do_not_leak(compiled):
    tightened = replay_options(FIA_SCRIPT, compiled, {"inputs": {"triggerMultiple": 2}}, dataset())
    assert tightened["summary"]["closed_trades"] == 0
    assert tightened["summary"]["open_trades"] == 0
    assert tightened["selections"][0]["status"] == "no_signal"
    assert tightened["selections"][0]["trigger_price"] == 124
    scarce = replay_options(FIA_SCRIPT, compiled, {"capital": 50}, dataset())
    assert scarce["summary"]["closed_trades"] == 0
    assert scarce["summary"]["ending_cash"] == 50
    assert scarce["summary"]["peak_cash_required"] > 50
    assert any(item["reason"] == "insufficient_cash" for item in scarce["events"])


def test_source_identity_and_cancellation(compiled):
    with pytest.raises(OptionsBacktestError, match="does not match"):
        validate_program(FIA_SCRIPT + "\n", compiled)
    with pytest.raises(OptionsBacktestCancelled):
        replay_options(FIA_SCRIPT, compiled, {}, dataset(), should_cancel=lambda: True)


def test_script_session_window_uses_ist_and_restores_engine_clock():
    from openscript import dates

    original = dates.fields_in, dates.instant_of
    source = FIA_SCRIPT.replace(
        "if pos.size == 0 and open >= trigger",
        'if pos.size == 0 and open >= trigger and session.isIn("0923-0924")',
    )
    program = compile_source(source)
    events = replay_options(source, program, {}, dataset())["events"]
    entries = [event for event in events if event["kind"] == "entry"]
    assert [event["time"] for event in entries] == [
        stamp(FROM, "09:23"),
        stamp(FROM, "09:23"),
        stamp(EXPIRY, "09:23"),
    ]
    assert (dates.fields_in, dates.instant_of) == original

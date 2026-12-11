"""Read-only OpenScript replay for long NIFTY weekly options."""

import hashlib
import math
from bisect import bisect_left
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, InvalidOperation
from importlib.metadata import version
from itertools import pairwise
from operator import itemgetter

from sandbox.charges import NO_CHARGES, Charges, compute_charges
from services.openscript_store import source_hash

FIA_SCRIPT = """version 1
strategy("NIFTY Weekly Premium Breakout", overlay = true, product = "overnight")

// Options backtest template. Each instance starts with its frozen contract at 09:20 IST.
// The historical host owns contract selection, lots, entry hours and morning square-off.
triggerMultiple = input(1.5, "Entry premium multiple", min = 1.0, max = 5.0)
stopFraction = input(0.5, "Stop price fraction", min = 0.01, max = 0.99)

var reference = open
trigger = round(reference * triggerMultiple, 8)
stop = round(pos.avgPrice * stopFraction, 8)

if pos.size == 0 and open >= trigger
    buy(tag = "FIA")
if pos.size > 0 and open <= stop
    close("FIA")

plot(trigger, "FIA trigger")
plot(stop, "FIA stop")
"""

IST = timezone(timedelta(hours=5, minutes=30))
SIDES = ("CE", "PE")
FREEZE = time(9, 20)
SQUARE_OFF = time(9, 23)
CUTOFF = time(15)
MARKET_OPEN = time(9, 15)
MARKET_CLOSE = time(15, 30)
DEFAULT_CLOCKS = {
    "selection_time": "09:20",
    "entry_start": "09:23",
    "entry_cutoff": "15:00",
    "carry_exit_time": "09:23",
}
FILL_MODELS = ("minute_open", "ohlc_protective_stop")
ZERO = Decimal(0)
MAX_SESSIONS = 32
MAX_CANDLES = 1_500_000
MAX_SOURCE_BYTES = 16 * 1024
MAX_PROGRAM_BYTES = 128 * 1024
ENGINE_CAPABILITIES = ("core.1", "orders", "functions")
MARKET_ZONE = "Asia/Kolkata"


class OptionsBacktestError(ValueError):
    """Input, supported execution or replay error suitable for the job review."""


class OptionsBacktestCancelled(OptionsBacktestError):
    """Replay cancelled before the next batch of observed minutes."""


def _money(value, label, low, high):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise OptionsBacktestError(f"{label} must be a number.") from exc
    if not amount.is_finite() or not low <= amount <= high:
        raise OptionsBacktestError(f"{label} must be between {low} and {high}.")
    return amount


def normalize_market_clock(value, label):
    """Validate a minute-aligned clock value in the regular NSE session."""
    try:
        clock = time.fromisoformat(value)
    except (TypeError, ValueError):
        clock = None
    if (
        clock is None
        or clock.tzinfo is not None
        or value != clock.strftime("%H:%M")
        or not MARKET_OPEN <= clock <= MARKET_CLOSE
    ):
        raise OptionsBacktestError(f"{label} must be an IST time from 09:15 to 15:30 (HH:MM).")
    return value


def normalize_settings(settings=None):
    """Return settings in the public JSON shape, with validated knobs and defaults."""
    if settings is not None and not isinstance(settings, dict):
        raise OptionsBacktestError("Options settings must be an object.")
    settings = settings or {}
    fields = {
        "premium_min": (50, 0.01, 100000),
        "premium_target": (62, 0.01, 100000),
        "premium_max": (75, 0.01, 100000),
        "lots": (1, 1, 100),
        "brokerage_flat": (20, 0, 10000),
        "brokerage_percent": (0, 0, 100),
        "slippage_bps": (0, 0, 1000),
    }
    extra = (
        settings.keys()
        - fields.keys()
        - DEFAULT_CLOCKS.keys()
        - {
            "capital",
            "inputs",
            "fill_model",
        }
    )
    if extra:
        raise OptionsBacktestError("Unknown options backtest setting.")
    normalized = {
        key: _money(settings.get(key, default), key.replace("_", " "), low, high)
        for key, (default, low, high) in fields.items()
    }
    if not normalized["premium_min"] <= normalized["premium_target"] <= normalized["premium_max"]:
        raise OptionsBacktestError("Target premium must be within the premium range.")
    lots = normalized["lots"]
    if lots != lots.to_integral_value():
        raise OptionsBacktestError("Lots must be a whole number.")
    clocks = {
        key: normalize_market_clock(settings.get(key, default), key.replace("_", " ").capitalize())
        for key, default in DEFAULT_CLOCKS.items()
    }
    if not clocks["selection_time"] <= clocks["entry_start"] < clocks["entry_cutoff"]:
        raise OptionsBacktestError(
            "Choose selection at or before entry start and before the entry cutoff."
        )
    if clocks["carry_exit_time"] == "15:30":
        raise OptionsBacktestError("The next-session exit must be before the 15:30 market close.")
    fill_model = settings.get("fill_model", "minute_open")
    if fill_model not in FILL_MODELS:
        raise OptionsBacktestError("Choose minute-open fills or OHLC protective stops.")
    capital = settings.get("capital")
    overrides = settings.get("inputs", {})
    if not isinstance(overrides, dict) or len(overrides) > 40:
        raise OptionsBacktestError("OpenScript inputs must be an object with up to 40 values.")
    for name, value in overrides.items():
        if (
            not isinstance(name, str)
            or len(name) > 100
            or type(value) not in (bool, int, float, str)
            or (isinstance(value, str) and len(value) > 1024)
            or (type(value) is float and not math.isfinite(value))
            or (type(value) is int and abs(value) > 2**53 - 1)
        ):
            raise OptionsBacktestError("Invalid OpenScript input value.")
    return {
        **{name: float(value) for name, value in normalized.items()},
        "lots": int(lots),
        "capital": float(_money(capital, "Starting capital", 0.01, 1_000_000_000))
        if capital is not None
        else None,
        "inputs": dict(overrides),
        **clocks,
        "fill_model": fill_model,
    }


def validate_program(source, program, settings=None):
    """Verify canonical program, source identity and supported historical capabilities."""
    from openscript.adapter.serving import Serving
    from openscript.budget import EngineLimits
    from openscript.canonical import parse
    from openscript.run import load
    from openscript.strategy import Ledger

    if (
        not isinstance(source, str)
        or not 0 < len(source.encode("utf-8")) <= MAX_SOURCE_BYTES
        or not isinstance(program, str)
        or not 0 < len(program.encode("utf-8")) <= MAX_PROGRAM_BYTES
    ):
        raise OptionsBacktestError(
            "Supply an OpenScript strategy and its compiled program within the size limits."
        )
    try:
        raw, refusal = parse(program)
    except (RecursionError, ValueError, OverflowError) as exc:
        raise OptionsBacktestError("Invalid compiled OpenScript program.") from exc
    if refusal is not None:
        raise OptionsBacktestError(_diagnostic(refusal))
    normalized = normalize_settings(settings)
    if normalized["fill_model"] == "ohlc_protective_stop" and source != FIA_SCRIPT:
        raise OptionsBacktestError("OHLC protective stops require the unchanged FIA template.")
    limits = EngineLimits(
        frames=12, instructions=2400, states=48, requests=0, drawing_objects=32, string_length=2048
    )
    verified = load(
        raw,
        normalized["inputs"],
        Serving(Ledger()),
        limits=limits,
        capabilities=ENGINE_CAPABILITIES,
        read_time=_clock_adapter()[2],
    )
    if verified.diagnostic is not None:
        raise OptionsBacktestError(_diagnostic(verified.diagnostic))
    if raw["source"]["hash"] != source_hash(source):
        raise OptionsBacktestError("The compiled program does not match this OpenScript source.")
    if raw["meta"]["kind"] != "strategy":
        raise OptionsBacktestError(
            "Options backtesting requires an OpenScript strategy() declaration."
        )
    if raw["meta"].get("onUnconfirmed"):
        raise OptionsBacktestError(
            "Options replay evaluates one observed opening price per minute."
        )
    if any(
        call["effect"] == "order" and call["name"] not in {"buy", "close"}
        for call in raw["lib"]["functions"]
    ):
        raise OptionsBacktestError(
            "Options replay supports long market buy() and full market close() orders."
        )
    known = {item["key"] for item in raw["inputs"]}
    if normalized["inputs"].keys() - known:
        raise OptionsBacktestError(
            "An OpenScript input key does not exist in this script revision."
        )
    return raw


def _diagnostic(diagnostic):
    return f"{diagnostic.code} at line {diagnostic.line}, column {diagnostic.column}: {diagnostic.message}"


def _clock_adapter():
    from openscript import dates
    from openscript.civil import MAX_INSTANT, fields_at, instant_at, whole_instant
    from openscript.inputs import utc_time
    from openscript.zones import READABLE, named

    from openscript_host.calendar_reader import CalendarReader

    reader = CalendarReader(
        dates, named, READABLE, fields_at, instant_at, whole_instant, MAX_INSTANT
    )
    return dates, reader, reader.time_reader(MARKET_ZONE, utc_time)


@contextmanager
def _market_calendar():
    """Reuse OpenAlgo's named-zone adapter inside the separate historical worker."""
    dates, reader, read_time = _clock_adapter()
    old_fields, old_instant = dates.fields_in, dates.instant_of
    if not reader.install(MARKET_ZONE):
        raise OptionsBacktestError("OpenScript could not read the Asia/Kolkata trading clock.")
    try:
        yield read_time
    finally:
        reader.uninstall()
        dates.fields_in, dates.instant_of = old_fields, old_instant


@dataclass(frozen=True)
class Contract:
    symbol: str
    expiry: date
    side: str
    lot: int
    quantity: int
    tick: Decimal


def _stamp(day, clock):
    return int(datetime.combine(day, clock, IST).timestamp())


_TIMESTAMP = itemgetter("timestamp")


def _candle_at(candles, stamp):
    index = bisect_left(candles, stamp, key=_TIMESTAMP)
    if index < len(candles) and candles[index]["timestamp"] == stamp:
        return candles[index]
    return None


def _at(candles, stamp):
    candle = _candle_at(candles, stamp)
    return Decimal(str(candle["open"])) if candle is not None else None


class _Market:
    def __init__(self, dataset, lots, fill_model, should_cancel):
        try:
            self.sessions = [date.fromisoformat(day) for day in dataset["sessions"]]
            self.expiries = [date.fromisoformat(day) for day in dataset["weekly_expiries"]]
            self.exit_only = {date.fromisoformat(day) for day in dataset["exit_only"]}
            self.coverage = dataset["coverage"]
            hours = dataset["session_hours"]
            self.hours = {
                day: (
                    time.fromisoformat(hours[day.isoformat()]["open"]),
                    time.fromisoformat(hours[day.isoformat()]["close"]),
                )
                for day in self.sessions
            }
            self.candles = dataset["candles"]
            rows = dataset["contracts"]
            if len(self.sessions) > MAX_SESSIONS or len(rows) > 3000:
                raise OptionsBacktestError("Options replay exceeds the session or contract limit.")
            if sum(map(len, self.candles.values())) > MAX_CANDLES:
                raise OptionsBacktestError("Options replay exceeds the candle limit.")
            self.contracts = {}
            self.by_expiry = {}
            for row in rows:
                expiry = date.fromisoformat(row["expiry"])
                lot = row["lot_size"]
                tick = _money(row["tick_size"], "Tick size", 0.0001, 100)
                symbol, side = row["symbol"], row["side"]
                if (
                    not isinstance(symbol, str)
                    or not 0 < len(symbol) <= 100
                    or symbol in self.contracts
                    or side not in SIDES
                    or type(lot) is not int
                    or not 1 <= lot <= 100000
                ):
                    raise OptionsBacktestError("Invalid or duplicate option contract metadata.")
                contract = Contract(symbol, expiry, side, lot, lot * lots, tick)
                self.contracts[symbol] = contract
                self.by_expiry.setdefault((expiry, side), []).append(contract)
        except OptionsBacktestError:
            raise
        except (KeyError, TypeError, AttributeError, ValueError, OverflowError) as exc:
            raise OptionsBacktestError("Invalid historical option dataset.") from exc
        if (
            not self.sessions
            or self.sessions != sorted(set(self.sessions))
            or self.expiries != sorted(set(self.expiries))
            or not self.exit_only.issubset(self.sessions)
            or set(self.candles) - self.contracts.keys()
            or not isinstance(self.coverage, dict)
            or self.coverage.get("mode") not in ("full", "sample")
        ):
            raise OptionsBacktestError("Invalid session, expiry or data coverage metadata.")
        if (
            fill_model == "ohlc_protective_stop"
            and self.coverage.get("price_basis") != "one_minute_ohlcv"
        ):
            raise OptionsBacktestError(
                "OHLC protective stops require one-minute OHLC data. Use minute-open fills here."
            )
        for opening, closing in self.hours.values():
            if (
                opening >= closing
                or opening.tzinfo
                or closing.tzinfo
                or any((opening.second, closing.second, opening.microsecond, closing.microsecond))
            ):
                raise OptionsBacktestError(
                    "Session hours must use local minute-aligned opening and closing times."
                )
        for index, rows in enumerate(self.candles.values()):
            if index % 24 == 0 and should_cancel is not None and should_cancel():
                raise OptionsBacktestCancelled("Options backtest cancelled.")
            previous = 0
            for row in rows:
                try:
                    stamp, price = row["timestamp"], row["open"]
                    if type(stamp) is not int or stamp <= previous or stamp % 60:
                        raise OptionsBacktestError(
                            "Option candles must be ordered, unique and minute-aligned."
                        )
                    opening = _money(price, "Observed opening price", 0.0001, 1000000)
                    if fill_model == "ohlc_protective_stop":
                        low = _money(row.get("low"), "Observed low price", 0.0001, 1000000)
                        high = _money(row.get("high"), "Observed high price", 0.0001, 1000000)
                        close = _money(row.get("close"), "Observed close price", 0.0001, 1000000)
                        if not low <= min(opening, close) <= max(opening, close) <= high:
                            raise OptionsBacktestError("Invalid OHLC prices for a protective stop.")
                except (TypeError, KeyError) as exc:
                    raise OptionsBacktestError(
                        "An option candle is missing its timestamp or open price."
                    ) from exc
                previous = stamp

    def pick(self, day, side, settings, stamp):
        index = bisect_left(self.expiries, day)
        if index < len(self.expiries) and self.expiries[index] == day:
            index += 1
        if index == len(self.expiries):
            return None, "weekly_expiry_missing"
        contracts = self.by_expiry.get((self.expiries[index], side), [])
        observed = 0
        eligible = []
        for contract in contracts:
            price = _at(self.candles.get(contract.symbol, ()), stamp)
            if price is None:
                continue
            observed += 1
            if settings["premium_min"] <= price <= settings["premium_max"]:
                eligible.append((contract, price))
        if not eligible:
            return None, "no_eligible_premium" if observed else "selection_prices_missing"
        best = min(
            eligible, key=lambda item: (abs(item[1] - settings["premium_target"]), item[0].symbol)
        )
        return best, None


class _OpenScriptLeg:
    """Real OpenScript instruction engine and order ledger for one selected contract."""

    def __init__(self, raw, inputs, contract, read_time):
        from openscript.adapter.serving import Serving
        from openscript.run import load
        from openscript.strategy import Identity, Ledger, LedgerOptions

        self.instrument = {
            "symbol": contract.symbol,
            "exchange": "NFO",
            "interval": "1",
            "timezone": MARKET_ZONE,
            "currency": "INR",
            "lotSize": float(contract.lot),
            "tickSize": float(contract.tick),
            "instrumentType": "option",
            "hasVolume": False,
        }
        self.ledger = Ledger(
            LedgerOptions(
                instrument=Identity(contract.symbol, "NFO"),
                product="NRML",
                declared_qty=float(contract.quantity),
                tick_size=float(contract.tick),
            )
        )
        self.serving = Serving(self.ledger)
        loaded = load(
            raw,
            inputs,
            self.serving,
            capabilities=ENGINE_CAPABILITIES,
            instrument=self.instrument,
            read_time=read_time,
        )
        if loaded.diagnostic is not None:
            raise OptionsBacktestError(_diagnostic(loaded.diagnostic))
        self.run = loaded.run
        self.index = 0
        self.channels = {
            item["title"]: item["channel"]
            for item in raw["outputs"]["plots"]
            if item["offset"] == 0
        }

    def evaluate(self, stamp, price, accepted_order, starts_session, ends_session):
        from openscript.contracts import Bar
        from openscript.strategy import IntentBar
        from openscript.values import ABSENT

        previous = self.ledger.settle()
        if any(outcome.refused for outcome in previous):
            raise OptionsBacktestError("OpenScript could not account for a simulated fill.")
        # Only the minute's observed first trade is available. High, low, close
        # and volume from that minute are intentionally absent in strategy code.
        millis = float(stamp * 1000)
        self.serving.at_bar(
            {"time": millis, "isSessionFirst": starts_session, "isSessionLast": ends_session},
            self.index == 0,
        )
        result = self.run.execute_bar(
            self.index,
            Bar(millis, float(price), ABSENT, ABSENT, ABSENT),
            instrument=self.instrument,
            now=millis,
        )
        if result.diagnostic is not None:
            raise OptionsBacktestError(_diagnostic(result.diagnostic))
        levels = {}
        for name, channel in self.channels.items():
            value = result.columns[channel]
            if type(value) in (int, float) and math.isfinite(value) and value > 0:
                levels[name] = Decimal(str(value))
        effects = [effect for effect in result.applied if effect.name == accepted_order]
        if len(effects) > 1:
            raise OptionsBacktestError(
                "OpenScript emitted more than one accepted order on a single contract and minute."
            )
        intent = None
        if effects:
            effect = effects[0]
            placed = self.ledger.place(
                effect.name, effect.arguments, IntentBar(self.index, millis), effect.position
            )
            if placed.refusal is not None:
                raise OptionsBacktestError(_diagnostic(placed.refusal))
            if len(placed.intents) != 1:
                raise OptionsBacktestError(
                    "An options signal must create exactly one market order."
                )
            intent = placed.intents[0]
            if (
                intent.kind != "place"
                or intent.order_type != "market"
                or intent.qty_type != "units"
                or intent.qty != self.ledger.options.declared_qty
                or intent.side != ("buy" if accepted_order == "buy" else "sell")
            ):
                raise OptionsBacktestError(
                    "Use a market buy or full close. Set the number of lots in the backtest plan."
                )
        self.index += 1
        return intent, levels, any(effect.name == "buy" for effect in result.applied)

    def fill(self, intent, price, stamp):
        from openscript.strategy import OrderFrame

        self.ledger.deliver(
            OrderFrame(
                intent.intent_id,
                "filled",
                float(intent.qty),
                float(price),
                time=float(stamp * 1000),
            )
        )

    def reject(self, intent, stamp):
        from openscript.strategy import OrderFrame

        self.ledger.deliver(
            OrderFrame(
                intent.intent_id,
                "rejected",
                0.0,
                time=float(stamp * 1000),
                text="insufficient_cash",
            )
        )


@dataclass
class _Selection:
    contract: Contract
    runtime: _OpenScriptLeg
    evidence: dict


@dataclass
class _Position:
    selected: _Selection
    session: date
    trade: dict
    fill: Decimal
    entry_fee: Decimal
    last_open: Decimal
    last_time: int
    scheduled_exit: int | None


def _charge_breakdown(charges):
    components = charges.as_columns()
    components["total"] = components.pop("total_charges")
    return {key: float(value) for key, value in components.items()}


@dataclass(frozen=True)
class _Fill:
    reference: Decimal
    slipped: Decimal
    price: Decimal
    slippage_cost: Decimal
    tick_rounding_cost: Decimal
    charges: Charges
    basis: str
    bar_time: int

    def receipt(self):
        return {
            "reference_price": float(self.reference),
            "slipped_price": float(self.slipped),
            "price": float(self.price),
            "slippage_cost": float(self.slippage_cost),
            "tick_rounding_cost": float(self.tick_rounding_cost),
            "total_price_impact": float(self.slippage_cost + self.tick_rounding_cost),
            "charges": _charge_breakdown(self.charges),
            "basis": self.basis,
            "bar_time": self.bar_time,
        }


class _Replay:
    def __init__(self, market, raw, settings, should_cancel, read_time):
        self.market = market
        self.raw = raw
        self.inputs = settings["inputs"]
        self.settings = {
            key: Decimal(str(value))
            for key, value in settings.items()
            if key
            in (
                "premium_min",
                "premium_target",
                "premium_max",
                "brokerage_flat",
                "brokerage_percent",
                "capital",
                "slippage_bps",
            )
            and value is not None
        }
        self.clocks = {key: time.fromisoformat(settings[key]) for key in DEFAULT_CLOCKS}
        self.carry_deadlines = {
            day: _stamp(next_day, self.clocks["carry_exit_time"])
            for day, next_day in pairwise(market.sessions)
        }
        self.intrabar_stop = settings["fill_model"] == "ohlc_protective_stop"
        self.should_cancel = should_cancel
        self.read_time = read_time
        self.capital = self.settings.get("capital")
        self.positions = {}
        self.gaps = []
        self.selections = []
        self.trades = []
        self.events = []
        self.equity = []
        self.flow = self.need = self.gross = self.net = self.high = self.drawdown = ZERO
        self.slippage_cost = self.tick_rounding_cost = self.realized_charges = ZERO
        self.charges = NO_CHARGES

    def event(self, selected, stamp, kind, price, reason=None, trade_id=None, phase=None):
        item = {
            "time": stamp,
            "symbol": selected.contract.symbol,
            "side": selected.contract.side,
            "kind": kind,
            "price": float(price),
            "reason": reason,
            "trade_id": trade_id,
        }
        if phase is not None:
            item["phase"] = phase
        self.events.append(item)

    def make_fill(self, contract, reference, stamp, buying, basis="minute_open"):
        slippage = self.settings["slippage_bps"] / 10000
        direction = 1 if buying else -1
        slipped = reference * (1 + direction * slippage)
        rounding = ROUND_CEILING if buying else ROUND_FLOOR
        price = max(
            contract.tick,
            (slipped / contract.tick).to_integral_value(rounding=rounding) * contract.tick,
        )
        charges = compute_charges(
            "fno_options",
            "NFO",
            "BUY" if buying else "SELL",
            contract.quantity * price,
            self.settings["brokerage_flat"],
            self.settings["brokerage_percent"],
        )
        return _Fill(
            reference,
            slipped,
            price,
            direction * (slipped - reference) * contract.quantity,
            direction * (price - slipped) * contract.quantity,
            charges,
            basis,
            stamp,
        )

    def book_costs(self, fill):
        self.slippage_cost += fill.slippage_cost
        self.tick_rounding_cost += fill.tick_rounding_cost
        self.charges += fill.charges

    def close(self, side, stamp, price, why, intent=None, *, basis="minute_open"):
        position = self.positions.pop(side)
        selected = position.selected
        contract = selected.contract
        fill = self.make_fill(contract, price, stamp, buying=False, basis=basis)
        fee = fill.charges.total
        gross = (fill.price - position.fill) * contract.quantity
        net = gross - position.entry_fee - fee
        self.flow += fill.price * contract.quantity - fee
        self.book_costs(fill)
        self.realized_charges += position.entry_fee + fee
        self.gross += gross
        self.net += net
        if intent is not None:
            selected.runtime.fill(intent, fill.price, stamp)
        trade = {
            **position.trade,
            "exit_time": stamp,
            "exit_price": float(fill.price),
            "exit_fill": fill.receipt(),
            "exit_reason": why,
            "gross_pnl": float(gross),
            "net_pnl": float(net),
            "charges": float(position.entry_fee + fee),
        }
        self.trades.append(trade)
        self.event(selected, stamp, "exit", fill.price, why, trade["id"], phase=basis)

    def enter(self, picked, day, stamp, price, intent):
        contract = picked.contract
        fill = self.make_fill(contract, price, stamp, buying=True)
        fee = fill.charges.total
        debit = fill.price * contract.quantity + fee
        self.need = max(self.need, debit - self.flow)
        if self.capital is not None and self.flow + self.capital < debit:
            if picked.evidence["status"] != "insufficient_cash":
                self.event(picked, stamp, "rejected", fill.price, "insufficient_cash")
            picked.evidence["status"] = "insufficient_cash"
            picked.runtime.reject(intent, stamp)
            return
        self.flow -= debit
        self.book_costs(fill)
        scheduled_exit = self.carry_deadlines.get(day)
        trade = {
            "id": f"{day}-{contract.side}",
            "symbol": contract.symbol,
            "side": contract.side,
            "expiry": contract.expiry.isoformat(),
            "quantity": contract.quantity,
            "entry_time": stamp,
            "entry_price": float(fill.price),
            "entry_fill": fill.receipt(),
            "entry_fee": float(fee),
            "scheduled_exit_time": scheduled_exit,
        }
        self.positions[contract.side] = _Position(
            picked, day, trade, fill.price, fee, price, stamp, scheduled_exit
        )
        picked.evidence["status"] = "entered"
        picked.runtime.fill(intent, fill.price, stamp)
        self.event(
            picked, stamp, "entry", fill.price, "script_buy", trade["id"], phase="minute_open"
        )
        if self.intrabar_stop:
            stop = Decimal(str(round(float(fill.price) * self.inputs.get("stopFraction", 0.5), 8)))
            self.record_stop(self.positions[contract.side], stamp, stop)

    def record_stop(self, position, stamp, stop):
        if stop is not None and "stop_price" not in position.trade:
            position.trade["stop_price"] = float(stop)
            self.event(position.selected, stamp, "stop", stop, trade_id=position.trade["id"])

    def prepare(self, day, stamp):
        selected = {}
        for side in SIDES:
            evidence = {
                "date": day.isoformat(),
                "side": side,
                "status": "no_signal",
                "highest_entry_window_open": None,
            }
            self.selections.append(evidence)
            pick, reason = self.market.pick(day, side, self.settings, stamp)
            if pick is None:
                evidence["status"] = reason
                if reason != "no_eligible_premium":
                    self.gaps.append({"date": day.isoformat(), "side": side, "reason": reason})
                continue
            contract, reference = pick
            evidence.update(
                symbol=contract.symbol,
                expiry=contract.expiry.isoformat(),
                reference_price=float(reference),
                selected_at=stamp,
            )
            runtime = _OpenScriptLeg(self.raw, self.inputs, contract, self.read_time)
            selected[side] = _Selection(contract, runtime, evidence)
            self.event(selected[side], stamp, "selection", reference)
        return selected

    def mark(self, stamp):
        value = self.flow + sum(
            (p.last_open * p.selected.contract.quantity for p in self.positions.values()), ZERO
        )
        self.high = max(self.high, value)
        self.drawdown = max(self.drawdown, self.high - value)
        stale = any(position.last_time != stamp for position in self.positions.values())
        self.equity.append({"time": stamp, "cash": self.flow, "equity": value, "stale_mark": stale})

    def stop_within_bar(self, stamp):
        # Open actions are already complete. The range confirms a touch, but
        # cannot fund an opposite-side opening fill earlier in the same minute.
        for side, position in list(self.positions.items()):
            stop_price = position.trade.get("stop_price")
            if position.last_time != stamp or stop_price is None:
                continue
            candle = _candle_at(self.market.candles[position.selected.contract.symbol], stamp)
            stop = Decimal(str(stop_price))
            if Decimal(str(candle["low"])) <= stop:
                self.close(
                    side, stamp, min(stop, position.last_open), "stop_loss", basis="intrabar_stop"
                )

    def session(self, day):
        open_clock, close_clock = self.market.hours[day]
        first, last = _stamp(day, open_clock), _stamp(day, close_clock)
        freeze = _stamp(day, self.clocks["selection_time"])
        start = _stamp(day, self.clocks["entry_start"])
        cutoff = _stamp(day, self.clocks["entry_cutoff"])
        entry_session = day not in self.market.exit_only and first <= freeze < last
        selected = self.prepare(day, freeze) if entry_session else {}
        if not entry_session and day not in self.market.exit_only:
            self.gaps.append(
                {"date": day.isoformat(), "reason": "session_does_not_include_selection_time"}
            )
        elif entry_session and start >= last:
            self.gaps.append(
                {"date": day.isoformat(), "reason": "session_does_not_include_entry_window"}
            )
        missing = {}
        for side, position in self.positions.items():
            if position.selected.contract.expiry < day:
                self.gaps.append(
                    {
                        "date": day.isoformat(),
                        "side": side,
                        "symbol": position.selected.contract.symbol,
                        "reason": "expired_open_unpriced",
                    }
                )
        for stamp in range(first, last, 60):
            if stamp % 900 == 0 and self.should_cancel is not None and self.should_cancel():
                raise OptionsBacktestCancelled("Options backtest cancelled.")
            # All carry and script exits precede any new entries at this minute.
            for side, position in list(self.positions.items()):
                picked = position.selected
                contract = picked.contract
                price = (
                    _at(self.market.candles.get(contract.symbol, ()), stamp)
                    if day <= contract.expiry
                    else None
                )
                if price is None:
                    missing[contract.symbol] = missing.get(contract.symbol, 0) + 1
                    continue
                starts = position.last_time < first or stamp == first
                position.last_open, position.last_time = price, stamp
                planned_time = position.scheduled_exit
                if planned_time is not None and stamp >= planned_time:
                    self.close(side, stamp, price, "next_session_square_off")
                    if stamp != planned_time:
                        self.gaps.append(
                            {
                                "date": day.isoformat(),
                                "symbol": contract.symbol,
                                "reason": "square_off_delayed_to_first_quote",
                                "scheduled_time": planned_time,
                                "actual_time": stamp,
                            }
                        )
                    continue
                intent, levels, _ = picked.runtime.evaluate(
                    stamp, price, "close", starts, stamp == last - 60
                )
                stop = levels.get("FIA stop")
                self.record_stop(position, stamp, stop)
                if intent is not None:
                    reason = "stop_loss" if stop is not None and price <= stop else "script_close"
                    self.close(side, stamp, price, reason, intent)
            blocked = any(position.session < day for position in self.positions.values())
            for side, picked in selected.items():
                if stamp < freeze or stamp >= cutoff:
                    continue
                price = _at(self.market.candles.get(picked.contract.symbol, ()), stamp)
                entered = picked.evidence["status"] == "entered"
                if price is None:
                    if not entered:
                        missing[picked.contract.symbol] = missing.get(picked.contract.symbol, 0) + 1
                    continue
                entry_window = start <= stamp < cutoff
                if entry_window:
                    highest = picked.evidence["highest_entry_window_open"]
                    picked.evidence["highest_entry_window_open"] = max(float(price), highest or 0)
                if entered:
                    continue
                accept_buy = entry_window and not blocked and side not in self.positions
                intent, levels, requested_buy = picked.runtime.evaluate(
                    stamp,
                    price,
                    "buy" if accept_buy else None,
                    stamp == first,
                    stamp == last - 60,
                )
                trigger = levels.get("FIA trigger")
                if trigger is not None and "trigger_price" not in picked.evidence:
                    picked.evidence["trigger_price"] = float(trigger)
                    self.event(picked, stamp, "trigger", trigger)
                if (
                    entry_window
                    and requested_buy
                    and blocked
                    and picked.evidence["status"] == "no_signal"
                ):
                    picked.evidence["status"] = "blocked_by_carried_position"
                if intent is not None:
                    self.enter(picked, day, stamp, price, intent)
            if self.intrabar_stop:
                self.stop_within_bar(stamp)
            self.mark(stamp)
        for symbol, minutes in sorted(missing.items()):
            self.gaps.append(
                {
                    "date": day.isoformat(),
                    "symbol": symbol,
                    "reason": "missing_monitored_prices",
                    "minutes": minutes,
                }
            )

    def report(self, source, program, settings):
        capital = self.capital if self.capital is not None else self.need
        ending = self.equity[-1]["equity"] if self.equity else ZERO
        for point in self.equity:
            point["cash"] = float(point["cash"] + capital)
            point["equity"] = float(point["equity"] + capital)
        return {
            "engine": {
                "name": "OpenScript",
                "version": version("openscript"),
                "simulation_version": 2,
                "source_hash": source_hash(source),
                "program_hash": "sha256:" + hashlib.sha256(program.encode()).hexdigest(),
            },
            "assumptions": {
                "price_basis": "opens with OHLC-confirmed FIA protective stop touches"
                if self.intrabar_stop
                else "observed_one_minute_open_only",
                "entry_window": f"{settings['entry_start']}–{settings['entry_cutoff']} IST, cutoff excluded",
                "selection_time": f"{settings['selection_time']} IST",
                "carry_exit": f"{settings['carry_exit_time']} IST on next listed session, at the first available open",
                "same_minute_priority": "scheduled exits, script exits, CE and PE entries, then range stops"
                if self.intrabar_stop
                else "scheduled exits, script exits, then CE and PE entries",
                "tick_rounding": "buy up, sell down, all prices floored at one tick",
                "charge_model": "openalgo_sandbox_fno_options_current_schedule_v1",
                "brokerage_rule": "Flat per order, percentage of turnover, or the lower when both are set.",
                "capital_model": "automatic_cover_observed_cash_deficit"
                if self.capital is None
                else "fixed_starting_cash",
                "settings": settings,
                **(
                    {
                        "intrabar_stop_fill": "A low at or below the known stop confirms a touch. "
                        "Fill at the stop minus slippage if the open was above it. "
                        "An opening gap uses the observed open. The minute is known, and the "
                        "ordering of individual trades within it is unknown."
                    }
                    if self.intrabar_stop
                    else {}
                ),
            },
            "coverage": self.market.coverage,
            "summary": {
                "closed_trades": len(self.trades),
                "open_trades": len(self.positions),
                "gross_pnl": float(self.gross),
                "net_pnl": float(self.net),
                "charges": float(self.charges.total),
                "charge_breakdown": _charge_breakdown(self.charges),
                "realized_charges": float(self.realized_charges),
                "open_position_charges": float(self.charges.total - self.realized_charges),
                "slippage_cost": float(self.slippage_cost),
                "tick_rounding_cost": float(self.tick_rounding_cost),
                "total_price_impact": float(self.slippage_cost + self.tick_rounding_cost),
                "max_drawdown": float(self.drawdown),
                "peak_cash_required": float(self.need),
                "starting_cash": float(capital),
                "ending_cash": float(self.flow + capital),
                "marked_equity": float(ending + capital),
                "marked_pnl": float(ending),
            },
            "selections": self.selections,
            "trades": self.trades,
            "open_positions": [
                {
                    **position.trade,
                    "last_observed_open": float(position.last_open),
                    "last_observed_time": position.last_time,
                }
                for position in self.positions.values()
            ],
            "events": sorted(self.events, key=lambda event: event["time"]),
            "equity": self.equity,
            "gaps": self.gaps,
        }


def replay_options(source, program, settings, dataset, *, should_cancel=None, progress=None):
    """Run a reviewed dataset through the script with a shared historical account."""
    settings = normalize_settings(settings)
    raw = validate_program(source, program, settings)
    market = _Market(dataset, settings["lots"], settings["fill_model"], should_cancel)
    with _market_calendar() as read_time:
        replay = _Replay(market, raw, settings, should_cancel, read_time)
        total = len(market.sessions)
        for index, day in enumerate(market.sessions):
            if should_cancel is not None and should_cancel():
                raise OptionsBacktestCancelled("Options backtest cancelled.")
            replay.session(day)
            if progress is not None:
                progress(index + 1, total)
    return replay.report(source, program, settings)

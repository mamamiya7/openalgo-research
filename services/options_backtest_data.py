"""Historical NIFTY option data and exact acquisition receipts for OpenScript replay."""

import hashlib
import json
import math
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
SCHEMA_VERSION = 1
MAX_LIVE_DAYS = 7
MAX_SESSIONS = 31
MAX_CONTRACTS = 1600
MAX_ROWS = 1_250_000
MAX_ROWS_PER_CONTRACT = 15_000
REQUEST_LIMIT = 10  # Conservative FYERS Standard account admission limit.
SAMPLE_PER_SIDE = 5
FYERS_ORIGIN = "https://api-t1.fyers.in"
FYERS_HISTORY = "/data/history"
EXPIRED = FYERS_HISTORY + "/fno/expired"
UNDERLYING = "NSE:NIFTY50-INDEX"
CANDLE_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")
SIDE = ("CE", "PE")
SYMBOL = re.compile(r"(?:NSE:)?NIFTY[A-Z0-9]{5,24}(?:CE|PE)")
PRICE_LIMIT = 10_000_000
LOT_SOURCE = "NSE/FAOP/64672 and NSE/FAOP/70616; weekly-cycle contracts by expiry"
TICK_SOURCE = "NSE NIFTY 50 index option contract specification (₹0.05)"


class DataPending(ValueError):
    """A data request can be resumed with its completed work intact."""

    def __init__(self, reason, message, **receipt):
        super().__init__(message)
        self.receipt = {**receipt, "reason": reason, "message": message}


class DataCancelled(Exception):
    """Preparation was cancelled at a resource boundary."""


def _date(value):
    try:
        result = date.fromisoformat(value)
        if result.isoformat() == value:
            return result
    except (TypeError, ValueError):
        pass
    raise ValueError("Options history needs a YYYY-MM-DD date")


def _clock(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Session hours must use HH:MM in IST")
    return time.fromisoformat(value)


def _timestamp(value):
    if type(value) is int:
        stamp = value
    elif isinstance(value, str) and len(value) <= 32:
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.utcoffset() is None or parsed.microsecond:
                raise ValueError
            stamp = int(parsed.timestamp())
        except (ValueError, OverflowError, OSError):
            raise ValueError(
                "Candle timestamps must be epoch seconds or timezone-aware ISO minutes"
            ) from None
    else:
        raise ValueError("Candle timestamps must be epoch seconds or timezone-aware ISO minutes")
    if not 1_577_836_800 <= stamp <= 4_102_444_800 or stamp % 60:
        raise ValueError("Candle timestamp is outside the supported one-minute range")
    return stamp


def _number(value, name, *, minimum=0, maximum=PRICE_LIMIT):
    if not isinstance(value, (str, float, int)) or type(value) is bool:
        raise ValueError(f"Invalid candle or contract {name}")
    if isinstance(value, str) and not 0 < len(value) <= 32:
        raise ValueError(f"Invalid candle or contract {name}")
    try:
        number = float(value)
    except (ValueError, OverflowError):
        raise ValueError(f"Invalid candle or contract {name}") from None
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise ValueError(f"Invalid candle or contract {name}")
    return number


def _contract(value, expiries):
    if not isinstance(value, dict):
        raise ValueError("Each option contract must be an object")
    symbol, expiry, side = (value.get(key) for key in ("symbol", "expiry", "side"))
    if (
        not isinstance(symbol, str)
        or not SYMBOL.fullmatch(symbol)
        or not isinstance(expiry, str)
        or expiry not in expiries
        or side not in SIDE
        or not symbol.endswith(side)
    ):
        raise ValueError("Every contract needs a NIFTY option symbol, a listed expiry and CE or PE")
    lot = _number(value.get("lot_size"), "lot size", minimum=1, maximum=10_000)
    if not lot.is_integer():
        raise ValueError("Contract lot size must be a whole number")
    return {
        "symbol": symbol,
        "expiry": expiry,
        "side": side,
        "strike": _number(value.get("strike"), "strike", minimum=0.05),
        "lot_size": int(lot),
        "tick_size": _number(value.get("tick_size"), "tick size", minimum=0.001, maximum=10),
    }


def _candle(value):
    if isinstance(value, dict):
        values = tuple(value.get(key) for key in CANDLE_COLUMNS)
    elif isinstance(value, (tuple, list)) and 6 <= len(value) <= 12:
        values = value[:6]
    else:
        raise ValueError("Each candle must provide timestamp, OHLC and volume")
    stamp = _timestamp(values[0])
    open_, high, low, close = (
        _number(value, name, minimum=0.001)
        for value, name in zip(values[1:5], CANDLE_COLUMNS[1:5], strict=True)
    )
    volume = _number(values[5], "volume", maximum=1_000_000_000_000)
    if high < max(open_, close) or low > min(open_, close):
        raise ValueError("Candle OHLC prices contradict each other")
    if not volume.is_integer():
        raise ValueError("Candle volume must be a whole number")
    return dict(zip(CANDLE_COLUMNS, (stamp, open_, high, low, close, int(volume)), strict=True))


def _ordered_dates(values, maximum, label):
    if not isinstance(values, list) or not 1 <= len(values) <= maximum:
        raise ValueError(f"Provide a bounded {label} list")
    days = [_date(value).isoformat() for value in values]
    if days != sorted(set(days)):
        raise ValueError(f"The {label} list must have unique dates in chronological order")
    return days


def normalize_dataset(payload):
    """Validate uploaded/recovered data. Uploaded source claims do not prove full coverage."""
    return _normalize_dataset(payload)


def combine_saved_weeks(datasets):
    """Join adjacent frozen entry periods, preserving the last exit-only session."""
    sessions, expiries, contracts, candles = {}, set(), {}, {}
    price_basis, exit_only, rows = "one_minute_ohlcv", None, 0
    for dataset in datasets:
        days, tail = dataset["sessions"], dataset["exit_only"]
        entry_days = days[: -len(tail)]
        if exit_only is not None and exit_only != entry_days[: len(exit_only)]:
            raise ValueError(
                "Choose adjacent saved entry periods with no overlap or missing sessions."
            )
        if any(day in sessions and day not in (exit_only or ()) for day in entry_days):
            raise ValueError("The selected saved entry periods overlap.")
        exit_only = tail
        expiries.update(dataset["weekly_expiries"])
        for day, hours in dataset["session_hours"].items():
            if sessions.setdefault(day, hours) != hours:
                raise ValueError("The saved datasets disagree about session hours.")
        if len(sessions) > MAX_SESSIONS:
            raise ValueError(f"Combine at most {MAX_SESSIONS} trading sessions.")
        if dataset["coverage"].get("price_basis") != "one_minute_ohlcv":
            price_basis = "minute_open_only"
        for contract in dataset["contracts"]:
            symbol = contract["symbol"]
            if contracts.setdefault(symbol, contract) != contract:
                raise ValueError("The saved datasets disagree about contract metadata.")
            if len(contracts) > MAX_CONTRACTS:
                raise ValueError("The combined datasets exceed the contract limit.")
            merged = candles.setdefault(symbol, {})
            for candle in dataset["candles"][symbol]:
                stamp = candle["timestamp"]
                if stamp in merged:
                    if merged[stamp] != candle:
                        raise ValueError("The saved datasets disagree about a shared candle.")
                    continue
                rows += 1
                if rows > MAX_ROWS or len(merged) >= MAX_ROWS_PER_CONTRACT:
                    raise ValueError("The combined datasets exceed the candle limit.")
                merged[stamp] = candle
    return normalize_dataset(
        {
            "sessions": sorted(sessions),
            "weekly_expiries": sorted(expiries),
            "exit_only": exit_only,
            "session_hours": sessions,
            "contracts": list(contracts.values()),
            "candles": {symbol: list(series.values()) for symbol, series in candles.items()},
            "coverage": {"source": "Combined saved options weeks", "price_basis": price_basis},
        }
    )


def _normalize_dataset(payload, provider_coverage=None):
    if not isinstance(payload, dict):
        raise ValueError("Choose an options dataset JSON object")
    sessions = _ordered_dates(payload.get("sessions"), MAX_SESSIONS, "session")
    expiries = _ordered_dates(payload.get("weekly_expiries"), MAX_SESSIONS, "expiry")
    exit_only = _ordered_dates(payload.get("exit_only"), MAX_SESSIONS, "exit session")
    if len(sessions) <= len(exit_only) or sessions[-len(exit_only) :] != exit_only:
        raise ValueError(
            "The study needs entry sessions followed by at least one exit-only session"
        )
    supplied_hours = payload.get("session_hours")
    if not isinstance(supplied_hours, dict) or set(supplied_hours) != set(sessions):
        raise ValueError("Every session needs explicit open and close times in IST")
    hours = {}
    bounds = {}
    for day in sessions:
        value = supplied_hours[day]
        if not isinstance(value, dict):
            raise ValueError("Every session needs explicit open and close times in IST")
        start, end = _clock(value.get("open")), _clock(value.get("close"))
        if start >= end:
            raise ValueError("Session close must follow the session open")
        hours[day] = {
            "open": start.isoformat(timespec="minutes"),
            "close": end.isoformat(timespec="minutes"),
        }
        bounds[day] = (_epoch(day, start), _epoch(day, end))

    values = payload.get("contracts")
    if not isinstance(values, list) or not 1 <= len(values) <= MAX_CONTRACTS:
        raise ValueError(f"Provide between 1 and {MAX_CONTRACTS} NIFTY contracts")
    contracts = {}
    identities = set()
    for value in values:
        item = _contract(value, expiries)
        identity = (item["expiry"], item["side"], item["strike"])
        if item["symbol"] in contracts or identity in identities:
            raise ValueError("Duplicate contract symbols or strikes make selection ambiguous")
        identities.add(identity)
        contracts[item["symbol"]] = item
    raw_candles = payload.get("candles")
    if not isinstance(raw_candles, dict) or set(raw_candles) - contracts.keys():
        raise ValueError("Candles may only reference the declared option contracts")

    count = 0
    candles = {}
    for symbol in sorted(contracts):
        values = raw_candles.get(symbol, [])
        if not isinstance(values, list) or len(values) > MAX_ROWS_PER_CONTRACT:
            raise ValueError("Option data exceeds the one-minute candle limit per contract")
        count += len(values)
        if count > MAX_ROWS:
            raise ValueError(
                "Option data is too large for a single replay. Choose fewer entry dates."
            )
        parsed = [_candle(value) for value in values]
        parsed.sort(key=lambda row: row["timestamp"])
        previous = None
        for row in parsed:
            stamp = row["timestamp"]
            day = datetime.fromtimestamp(stamp, IST).date().isoformat()
            if day not in bounds or not bounds[day][0] <= stamp < bounds[day][1]:
                raise ValueError(f"Candle for {symbol} is outside the declared session on {day}")
            if day > contracts[symbol]["expiry"] or stamp == previous:
                raise ValueError(f"Candle for {symbol} repeats a minute or occurs after expiry")
            previous = stamp
        candles[symbol] = parsed

    if not count:
        raise ValueError("The options dataset has no valid one-minute candles")
    coverage = (
        dict(provider_coverage) if provider_coverage is not None else _import_coverage(payload)
    )
    coverage.update({"contracts": len(contracts), "candles": count})
    return {
        "version": SCHEMA_VERSION,
        "sessions": sessions,
        "weekly_expiries": expiries,
        "exit_only": exit_only,
        "session_hours": hours,
        "contracts": [contracts[symbol] for symbol in sorted(contracts)],
        "candles": candles,
        "coverage": coverage,
    }


def _import_coverage(payload):
    supplied = payload.get("coverage", {})
    if not isinstance(supplied, dict):
        raise ValueError("Dataset coverage must be an object")
    basis = supplied.get("price_basis", "one_minute_ohlcv")
    if basis not in ("one_minute_ohlcv", "minute_open_only"):
        raise ValueError("Dataset price basis must describe minute opens or one-minute OHLCV")
    coverage = {
        "mode": "sample",
        "source": "imported historical data",
        "price_basis": basis,
        "metadata_source": "Provided contract metadata; expiry-universe coverage is unverified",
    }
    source = supplied.get("source")
    if isinstance(source, str) and re.fullmatch(r"[\w .():/-]{1,80}", source):
        coverage["import_source"] = source
    for name in ("listed_contracts", "downloaded_contracts"):
        value = supplied.get(name)
        if type(value) is int and 0 <= value <= 10_000:
            coverage[name] = value
    return coverage


def _epoch(day, clock):
    return int(datetime.combine(_date(day), clock, IST).timestamp())


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def _calendar_plan(date_from, date_to, now, reader=None):
    from contextlib import nullcontext

    from research.calendar_coverage import require_covered_day
    from services.research_native_calendar import _native_reader

    start, end = _date(date_from), _date(date_to)
    if not 0 <= (end - start).days < MAX_LIVE_DAYS or end >= now.date():
        raise ValueError(f"Choose up to {MAX_LIVE_DAYS} calendar days ending before today in IST")
    require_covered_day(start)
    require_covered_day(end)
    with _native_reader() if reader is None else nullcontext(reader) as calendar:
        hours = {}

        def session(day):
            if day not in hours:
                require_covered_day(day)
                window = calendar(day, "NSE")
                hours[day] = _option_hours(day, window, reader)
            return hours[day]

        entry_days = [
            day
            for offset in range((end - start).days + 1)
            if session(day := start + timedelta(days=offset)) is not None
        ]
        if not entry_days:
            raise ValueError("The selected period contains no NSE options trading sessions")
        tail = next(
            (
                day
                for offset in range(1, 11)
                if session(day := entry_days[-1] + timedelta(days=offset)) is not None
            ),
            None,
        )
        if tail is None or datetime.combine(tail, _clock(session(tail)["close"]), IST) > now:
            raise DataPending(
                "session_pending",
                "Wait for the next NSE session to finish or choose an earlier end date.",
            )
        expiry_by_day = {
            day.isoformat(): _next_expiry(day, session).isoformat() for day in entry_days
        }
        sessions = entry_days + [tail]
        return {
            "sessions": [day.isoformat() for day in sessions],
            "session_hours": {day.isoformat(): session(day) for day in sessions},
            "exit_only": [tail.isoformat()],
            "weekly_expiries": sorted(set(expiry_by_day.values())),
            "expiry_by_day": expiry_by_day,
        }


def _option_hours(day, cash_window, reader):
    if cash_window is None:
        return None
    if reader is not None:
        window = reader(day, "NFO")
    else:
        from database.market_calendar_db import get_effective_session_window

        window = get_effective_session_window(day, "NFO")
    if window is None:
        if cash_window.get("is_special"):
            return None
        raise ValueError(f"NSE has no derivatives session hours for {day.isoformat()}")
    start = datetime.fromtimestamp(window["start_ms"] / 1000, IST)
    close = datetime.fromtimestamp(window["end_ms"] / 1000, IST)
    if start.date() != day or close.date() != day or close <= start:
        raise ValueError(f"NSE has invalid derivatives session hours for {day.isoformat()}")
    closing_clock = close.time()
    if not window.get("is_special") and closing_clock in (time(15, 30), time(15, 40), time(15, 45)):
        # The native calendar stores the current regular close. Replay requires the
        # close effective on the observation date (NSE/FAOP/74467 and CAS 2.0).
        if day >= date(2026, 12, 7):
            closing_clock = time(15, 45)
        elif day >= date(2026, 8, 3):
            closing_clock = time(15, 40)
        else:
            closing_clock = time(15, 30)
    return {"open": start.strftime("%H:%M"), "close": closing_clock.isoformat(timespec="minutes")}


def _next_expiry(day, session):
    # NSE/FAOP/68747: August 2025 retained Thursday weeklies; September
    # onward uses Tuesday, moved to the previous trading day on holidays.
    for offset in range(1, 15):
        nominal = day + timedelta(days=offset)
        weekday = 1 if nominal >= date(2025, 9, 1) else 3
        if nominal.weekday() != weekday:
            continue
        for shift in range(6):
            candidate = nominal - timedelta(days=shift)
            if session(candidate) is not None:
                if candidate > day:
                    return candidate
                break
    raise ValueError(f"NSE has no reviewed next expiry after {day.isoformat()}")


def _contracts_for_expiry(symbols, expiry):
    if not isinstance(symbols, list) or not 1 <= len(symbols) <= MAX_CONTRACTS:
        raise ValueError(f"FYERS returned an empty or oversized options catalogue for {expiry}")
    day = _date(expiry)
    weekly_prefix = f"NSE:NIFTY{day.year % 100:02d}{'123456789OND'[day.month - 1]}{day.day:02d}"
    month = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")[
        day.month - 1
    ]
    monthly_prefix = f"NSE:NIFTY{day.year % 100:02d}{month}"
    pattern = re.compile(rf"(?:{weekly_prefix}|{monthly_prefix})(\d{{3,7}})(CE|PE)")
    result = []
    for symbol in symbols:
        match = pattern.fullmatch(symbol) if isinstance(symbol, str) else None
        if not match:
            raise ValueError(f"FYERS returned an unrecognized NIFTY option symbol for {expiry}")
        result.append(
            {
                "symbol": symbol,
                "expiry": expiry,
                "side": match[2],
                "strike": int(match[1]),
                "lot_size": 65 if day.year >= 2026 else 75,
                "tick_size": 0.05,
            }
        )
    if {item["side"] for item in result} != set(SIDE) or len(
        {item["symbol"] for item in result}
    ) != len(result):
        raise ValueError(f"FYERS returned ambiguous or one-sided NIFTY contracts for {expiry}")
    return sorted(result, key=lambda item: item["symbol"])


class _Receipts:
    """Durable request receipts; candle rows stay in the existing Historify archive."""

    def __init__(self, path, *, create=True):
        from sqlalchemy import URL

        from database.engine_factory import create_db_engine

        self.engine = create_db_engine(
            URL.create("sqlite", database=str(path)).render_as_string(hide_password=False)
        )
        if create:
            path.parent.mkdir(parents=True, exist_ok=True)
            with self.engine.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE TABLE IF NOT EXISTS options_requests (key TEXT PRIMARY KEY, receipt TEXT NOT NULL)"
                )
                connection.exec_driver_sql(
                    "CREATE TABLE IF NOT EXISTS options_quota (day TEXT PRIMARY KEY, used INTEGER NOT NULL)"
                )

    def get(self, key):
        with self.engine.connect() as connection:
            value = connection.exec_driver_sql(
                "SELECT receipt FROM options_requests WHERE key = ?", (key,)
            ).scalar_one_or_none()
        return json.loads(value) if value is not None else None

    def put(self, key, value):
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO options_requests (key, receipt) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET receipt = excluded.receipt",
                (key, json.dumps(value)),
            )

    def used(self, day):
        with self.engine.connect() as connection:
            return (
                connection.exec_driver_sql(
                    "SELECT used FROM options_quota WHERE day = ?", (day,)
                ).scalar_one_or_none()
                or 0
            )

    def reserve(self, day):
        with self.engine.begin() as connection:
            cursor = connection.exec_driver_sql(
                "INSERT INTO options_quota (day, used) VALUES (?, 1) "
                "ON CONFLICT(day) DO UPDATE SET used = used + 1 WHERE used < ?",
                (day, REQUEST_LIMIT),
            )
            return bool(cursor.rowcount)


class _Historify:
    """Bounded NFO requests use the ordinary one-minute Historify storage."""

    def __init__(self):
        self.initialized = False

    def read(self, symbol, start, end):
        from database import historify_db

        data = historify_db.get_ohlcv(symbol.removeprefix("NSE:"), "NFO", "1m", start, end)
        return [
            _candle(row)
            for row in data.reindex(columns=CANDLE_COLUMNS).itertuples(index=False, name=None)
        ]

    def write(self, symbol, rows):
        import pandas as pd

        from database import historify_db

        if not rows:
            return
        if not self.initialized:
            historify_db.init_database()
            self.initialized = True
        stored = historify_db.upsert_market_data(
            pd.DataFrame.from_records(rows, columns=CANDLE_COLUMNS),
            symbol.removeprefix("NSE:"),
            "NFO",
            "1m",
        )
        if stored != len(rows):
            raise ValueError("Historify did not save every downloaded option candle")


def _request_key(kind, *parts):
    return f"{kind}-v{SCHEMA_VERSION}:{':'.join(parts)}"


def _window_key(symbol, first, last):
    return _request_key("fyers-1m", symbol, first, last)


def _requested_candles(payload, symbol, allow_omitted_identity=False):
    fields = payload.get("columns")
    if fields is not None and (not isinstance(fields, list) or tuple(fields[:6]) != CANDLE_COLUMNS):
        raise ValueError("FYERS returned unfamiliar candle columns")
    actual_symbol, resolution = payload.get("symbol"), payload.get("resolution")
    if (actual_symbol != symbol if actual_symbol is not None else not allow_omitted_identity) or (
        str(resolution) != "1" if resolution is not None else not allow_omitted_identity
    ):
        raise ValueError("FYERS returned candles for a different contract or resolution")
    raw = payload.get("candles")
    if not isinstance(raw, list) or len(raw) > MAX_ROWS_PER_CONTRACT:
        raise ValueError("FYERS returned malformed or oversized minute candles")
    if payload.get("s") == "no_data" and raw:
        raise ValueError("FYERS returned contradictory empty-history evidence")
    return raw


def _minute_params(symbol, first, last):
    return {
        "symbol": symbol,
        "resolution": "1",
        "date_format": 1,
        "range_from": first,
        "range_to": last,
    }


def _windows(plan, contracts):
    days_by_expiry = {expiry: [] for expiry in plan["weekly_expiries"]}
    for day, expiry in plan["expiry_by_day"].items():
        days_by_expiry[expiry].append(day)
    sessions = plan["sessions"]
    for item in contracts:
        expiry = item["expiry"]
        days = days_by_expiry[expiry]
        exit_day = sessions[sessions.index(days[-1]) + 1]
        yield item, days[0], min(expiry, exit_day), days


def _progress(done, total, cached, fresh, message=None):
    return {
        "phase": "downloading",
        "requests_total": total,
        "requests_cached": cached,
        "requests_pending": total - done,
        "requests_downloaded": fresh,
        "request_count_known": True,
        "percent": round(100 * done / total),
        "message": message or f"Prepared {done} of {total} FYERS contract windows",
    }


class OptionsHistory:
    """Plan offline. Acquire through FYERS with cached exact receipts and bounded demand."""

    def __init__(
        self,
        cache_root,
        auth_token=None,
        *,
        now=None,
        calendar_reader=None,
        request=None,
        archive=None,
    ):
        self.cache_path = Path(cache_root) / "fyers-options-receipts.sqlite3"
        self.auth_token = auth_token
        self._now = now or (lambda: datetime.now(IST))
        self._calendar_reader = calendar_reader
        self._request = request or self._fyers_request
        self._archive = archive or _Historify()

    def plan(self, date_from, date_to, mode="full", selection_time="09:20"):
        if mode == "complete":
            mode = "full"
        if mode not in ("full", "sample"):
            raise ValueError(
                "Choose complete FYERS coverage or the explicitly limited contract sample"
            )
        now = self._now().astimezone(IST)
        plan = _calendar_plan(date_from, date_to, now, self._calendar_reader)
        clock = _clock(selection_time)
        if any(
            not (
                _clock(plan["session_hours"][day]["open"])
                <= clock
                < _clock(plan["session_hours"][day]["close"])
            )
            for day in plan["expiry_by_day"]
        ):
            raise ValueError("The selection time must fall inside each reviewed entry session.")
        cache = _Receipts(self.cache_path, create=False) if self.cache_path.is_file() else None
        cached_plan = (
            cache.get(self._discovery_key(date_from, date_to, mode, selection_time))
            if cache
            else None
        )
        known_contracts = cached_plan["contracts"] if cached_plan else None
        total = len(known_contracts) if known_contracts else None
        cached = (
            sum(
                cache.get(_window_key(item["symbol"], first, last)) is not None
                for item, first, last, _ in _windows(plan, known_contracts)
            )
            if total is not None
            else None
        )
        expiry_wait = [expiry for expiry in plan["weekly_expiries"] if _date(expiry) >= now.date()]
        message = (
            "Check the cached FYERS windows; live downloads only start when you run the plan."
            if total is not None
            else "FYERS will confirm the exact contract request count at the start of preparation."
        )
        if expiry_wait:
            message = f"FYERS expired data requires the {expiry_wait[-1]} expiry to finish. Choose older entry dates or use a saved dataset."
        return {
            **plan,
            "date_from": date_from,
            "date_to": date_to,
            "mode": mode,
            "source": "fyers",
            "selection_time": selection_time,
            "message": message,
            "request_count_known": total is not None,
            "requests_total": total,
            "requests_cached": cached,
            "requests_pending": (total - cached) if total is not None else None,
            "request_limit": REQUEST_LIMIT,
            "requests_used_today": cache.used(now.date().isoformat()) if cache else 0,
            "sample_contracts_per_entry_date": 2 * SAMPLE_PER_SIDE if mode == "sample" else None,
            "pending_expiries": expiry_wait,
        }

    def prepare(self, plan, should_cancel=None, progress=None):
        if not isinstance(plan, dict):
            raise ValueError("Review an options data plan before starting")
        checked = self.plan(
            plan.get("date_from"),
            plan.get("date_to"),
            plan.get("mode", "full"),
            plan.get("selection_time", "09:20"),
        )
        selection_time = checked["selection_time"]
        selection_clock = _clock(selection_time)
        if any(
            key in plan and plan[key] != checked[key]
            for key in ("sessions", "session_hours", "expiry_by_day")
        ):
            raise ValueError(
                "NSE session or expiry information changed. Review a fresh plan before resuming."
            )
        if checked["pending_expiries"]:
            raise DataPending(
                "expiry_pending", checked["message"], pending_expiries=checked["pending_expiries"]
            )
        stop = should_cancel or (lambda: False)
        update = progress or (lambda _: None)
        self._check_cancel(stop)
        cache = _Receipts(self.cache_path)
        update(
            {
                "phase": "discovery",
                "message": "Discovering contracts for the reviewed NIFTY expiries",
                "percent": 0,
            }
        )
        batches = self._discover(checked, cache, stop)
        contracts = batches["contracts"]
        total = len(contracts)
        if not 1 <= total <= MAX_CONTRACTS:
            raise ValueError(
                f"The planned options universe exceeds {MAX_CONTRACTS} contracts. Choose a shorter period."
            )

        candles, gaps = {}, []
        cached = fresh = count = 0
        update(_progress(0, total, cached, fresh))
        for index, (item, first, last, days) in enumerate(_windows(checked, contracts)):
            self._check_cancel(stop)
            try:
                rows, from_cache = self._acquire(
                    cache, item, first, last, checked["session_hours"], stop
                )
            except DataPending as exc:
                current = _progress(index, total, cached, fresh, str(exc))
                raise DataPending(
                    exc.receipt["reason"],
                    str(exc),
                    **{
                        **{
                            key: value
                            for key, value in exc.receipt.items()
                            if key not in ("reason", "message")
                        },
                        **{key: value for key, value in current.items() if key != "message"},
                    },
                ) from None
            self._check_cancel(stop)
            cached += int(from_cache)
            fresh += int(not from_cache)
            count += len(rows)
            if count > MAX_ROWS:
                raise ValueError(
                    "The data exceeds the candle limit for one replay. Choose fewer entry dates."
                )
            symbol = item["symbol"]
            candles[symbol] = rows
            stamps = {row["timestamp"] for row in rows}
            gaps.extend((day, symbol) for day in days if _epoch(day, selection_clock) not in stamps)
            if index + 1 == total or not from_cache or (index + 1) % 20 == 0:
                update(_progress(index + 1, total, cached, fresh))

        if gaps and checked["mode"] == "full":
            receipt = _progress(total, total, cached, fresh)
            del receipt["message"]
            raise DataPending(
                "selection_gaps",
                f"Every catalogue contract was checked, but some {selection_time} prices are missing. "
                "Use a labelled sample or supply a dataset with the missing observations.",
                **receipt,
                missing_reference_count=len(gaps),
                missing_reference_examples=[
                    {"date": day, "symbol": symbol} for day, symbol in gaps[:20]
                ],
            )
        coverage = {
            "mode": checked["mode"],
            "source": "fyers",
            "price_basis": "one_minute_ohlcv",
            "listed_contracts": batches["listed_contracts"],
            "requested_contracts": total,
            "cached_requests": cached,
            "fresh_requests": fresh,
            "missing_reference_count": len(gaps),
            "selection_time": selection_time,
            "selection_basis": f"Exact {selection_time} IST minute open"
            if not gaps
            else f"Some {selection_time} minute opens are unavailable",
            "lot_size_source": LOT_SOURCE,
            "tick_size_source": TICK_SOURCE,
            "calendar_source": "OpenAlgo native NSE and NFO sessions with historical CAS cutoffs",
        }
        return _normalize_dataset({**checked, "contracts": contracts, "candles": candles}, coverage)

    @staticmethod
    def _check_cancel(should_cancel):
        if should_cancel():
            raise DataCancelled("Options data preparation was cancelled")

    @staticmethod
    def _discovery_key(first, last, mode, selection_time):
        args = (first, last, mode)
        if mode == "sample" and selection_time != "09:20":
            args += (selection_time,)
        return _request_key("fyers-window-discovery", *args)

    def _discover(self, plan, cache, check):
        key = self._discovery_key(
            plan["date_from"], plan["date_to"], plan["mode"], plan["selection_time"]
        )
        previous = cache.get(key)
        if previous is not None:
            return previous
        expiries = plan["weekly_expiries"]
        missing = [
            expiry for expiry in expiries if not cache.get(_request_key("fyers-expiry", expiry))
        ]
        if missing:
            self._check_cancel(check)
            response = self._request(
                EXPIRED + "/expiry-dates",
                {
                    "symbol": UNDERLYING,
                    "date_format": 1,
                    "range_from": missing[0],
                    "range_to": missing[-1],
                },
            )
            try:
                offered = response["data"]["expiry_dates"]["options"]
                if not isinstance(offered, list) or len(offered) > 100:
                    raise ValueError
                available = {_date(value).isoformat() for value in offered}
            except (KeyError, ValueError, TypeError):
                raise DataPending(
                    "expiry_catalogue",
                    "FYERS has yet to confirm the required expired NIFTY series.",
                ) from None
            for expiry in missing:
                if expiry not in available:
                    raise DataPending(
                        "expiry_catalogue", f"FYERS has yet to confirm the {expiry} NIFTY expiry."
                    )
                cache.put(_request_key("fyers-expiry", expiry), True)

        catalogue = {}
        for expiry in expiries:
            self._check_cancel(check)
            catalogue_key = _request_key("fyers-contracts", expiry)
            symbols = cache.get(catalogue_key)
            if symbols is None:
                response = self._request(
                    EXPIRED + "/underlying-symbols", {"symbol": UNDERLYING, "expiry_date": expiry}
                )
                try:
                    symbols = response["data"]["contracts"]["options"]
                except (KeyError, TypeError):
                    raise DataPending(
                        "contract_catalogue", f"FYERS has yet to publish contracts for {expiry}."
                    ) from None
                result = _contracts_for_expiry(symbols, expiry)
                cache.put(catalogue_key, symbols)
            else:
                result = _contracts_for_expiry(symbols, expiry)
            catalogue[expiry] = result

        listed = sum(len(items) for items in catalogue.values())
        if plan["mode"] == "sample":
            contracts = self._sample_contracts(plan, cache, catalogue, check)
        else:
            contracts = [item for expiry in expiries for item in catalogue[expiry]]
        result = {"contracts": contracts, "listed_contracts": listed}
        cache.put(key, result)
        return result

    def _sample_contracts(self, plan, cache, catalogue, check):
        days = list(plan["expiry_by_day"])
        selection_time = plan["selection_time"]
        key = _request_key(f"fyers-spot-{selection_time.replace(':', '')}", days[0], days[-1])
        spot = cache.get(key)
        if spot is None:
            self._check_cancel(check)
            response = self._request(
                FYERS_HISTORY, {**_minute_params(UNDERLYING, days[0], days[-1]), "cont_flag": 0}
            )
            raw = _requested_candles(response, UNDERLYING, allow_omitted_identity=True)
            clock = _clock(selection_time)
            references = {_epoch(day, clock): day for day in days}
            spot = {}
            for value in raw:
                row = _candle(value)
                day = references.get(row["timestamp"])
                if day is not None:
                    if day in spot:
                        raise ValueError(
                            f"FYERS returned duplicate {selection_time} NIFTY index observations for {day}"
                        )
                    spot[day] = row["open"]
            if set(days) - spot.keys():
                raise DataPending(
                    "spot_missing",
                    f"The labelled FYERS sample requires the NIFTY index open at {selection_time} on each entry date.",
                )
            cache.put(key, spot)

        picks = {}
        for day in days:
            expiry = plan["expiry_by_day"][day]
            index_open = spot[day]
            for side, direction in (("CE", 1), ("PE", -1)):
                target_strike = index_open + direction * 150
                candidates = sorted(
                    (
                        item
                        for item in catalogue[expiry]
                        if item["side"] == side and direction * (item["strike"] - index_open) >= 0
                    ),
                    key=lambda item: (abs(item["strike"] - target_strike), item["symbol"]),
                )
                for item in candidates[:SAMPLE_PER_SIDE]:
                    picks[item["symbol"]] = item
        if not picks:
            raise DataPending(
                "sample_empty",
                "FYERS returned no NIFTY option contracts in the labelled sample near the index.",
            )
        return [picks[symbol] for symbol in sorted(picks)]

    def _acquire(self, cache, item, first, last, hours, check):
        symbol = item["symbol"]
        key = _window_key(symbol, first, last)
        receipt = cache.get(key)
        if receipt:
            archived = (
                self._archive.read(symbol, _epoch(first, time.min), _epoch(last, time(23, 59)))
                if receipt["count"]
                else []
            )
            rows = _session_rows(archived, first, last, item["expiry"], hours)
            if len(rows) == receipt["count"] and _digest(rows) == receipt["hash"]:
                return rows, True

        self._check_cancel(check)
        if not self.auth_token and self._request == self._fyers_request:
            raise DataPending(
                "fyers_sign_in", "Connect FYERS in OpenAlgo to download missing option candles."
            )
        today = self._now().astimezone(IST).date()
        if not cache.reserve(today.isoformat()):
            raise DataPending(
                "daily_quota",
                "The FYERS Standard daily allowance for expired option candles is used. Resume after the next IST date boundary.",
                resume_after=datetime.combine(today + timedelta(days=1), time.min, IST).isoformat(),
                request_limit=REQUEST_LIMIT,
            )
        payload = self._request(EXPIRED + "/historical-data", _minute_params(symbol, first, last))
        # Pre-schema provider replies can omit identity fields. This request's
        # authenticated URL still asks for one exact symbol and resolution.
        candles = _requested_candles(payload, symbol, allow_omitted_identity=True)
        rows = _session_rows(
            (_candle(value) for value in candles), first, last, item["expiry"], hours
        )
        self._archive.write(symbol, rows)
        cache.put(key, {"count": len(rows), "hash": _digest(rows)})
        return rows, False

    def _fyers_request(self, path, params):
        import httpx

        from broker.fyers.api.rate_limiter import apply_rate_limit
        from utils.broker_backpressure import BrokerBusyError
        from utils.broker_keys import resolve
        from utils.httpx_client import get_httpx_client

        keys = resolve("fyers") if self.auth_token else None
        if keys is None or not keys.api_key:
            raise DataPending(
                "fyers_sign_in", "Connect FYERS in OpenAlgo to download missing historical data."
            )
        client = get_httpx_client()
        try:
            apply_rate_limit()
            with client.stream(
                "GET",
                FYERS_ORIGIN + path,
                params=params,
                headers={"Authorization": f"{keys.api_key}:{self.auth_token}"},
                follow_redirects=False,
                timeout=12.0,
            ) as response:
                status = response.status_code
                if status in (401, 403):
                    raise DataPending(
                        "fyers_sign_in",
                        "FYERS did not accept the market-data session. Reconnect in OpenAlgo and resume.",
                    )
                if status == 429:
                    raise DataPending(
                        "provider_quota",
                        "FYERS is rate-limiting expired data. Resume after the provider allowance resets.",
                    )
                raw = bytearray()
                for chunk in response.iter_bytes():
                    if len(raw) + len(chunk) > 3 * 1024 * 1024:
                        raise ValueError("FYERS returned an oversized historical-data response")
                    raw.extend(chunk)
                payload = json.loads(raw)
        except (httpx.HTTPError, BrokerBusyError, json.JSONDecodeError, UnicodeDecodeError):
            raise DataPending(
                "provider_unavailable",
                "FYERS historical data is temporarily unavailable. Resume to retry the missing request.",
            ) from None
        if not isinstance(payload, dict):
            raise DataPending(
                "provider_unavailable",
                "FYERS returned an unexpected historical-data response. Resume to retry.",
            )
        if status >= 400 or payload.get("s") not in ("ok", "no_data"):
            code = payload.get("code")
            message = str(payload.get("message", "")).lower()
            if any(
                word in message for word in ("rate limit", "quota", "request limit", "daily limit")
            ):
                raise DataPending(
                    "provider_quota",
                    "FYERS is rate-limiting expired data. Resume after the provider allowance resets.",
                )
            if code in (-8, -15, -16, -17) or "token" in message:
                raise DataPending(
                    "fyers_sign_in",
                    "Reconnect FYERS in OpenAlgo to restore historical-data access.",
                )
            raise DataPending(
                "provider_error", f"FYERS could not provide the requested data (HTTP {status})."
            )
        return payload


def _session_rows(candles, first, last, expiry, hours):
    bounds = {}
    for day, info in hours.items():
        if first <= day <= last and day <= expiry:
            close = _clock(info["close"])
            if day == expiry and day >= "2026-12-07":
                close = min(time(15, 30), close)
            bounds[day] = (_epoch(day, _clock(info["open"])), _epoch(day, close))

    result = {}
    for row in candles:
        stamp = row["timestamp"]
        day = datetime.fromtimestamp(stamp, IST).date().isoformat()
        if day not in bounds or not bounds[day][0] <= stamp < bounds[day][1]:
            continue
        if stamp in result:
            raise ValueError("FYERS returned duplicate option minute candles")
        result[stamp] = row
    return [result[stamp] for stamp in sorted(result)]

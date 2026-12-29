from copy import deepcopy
from datetime import date, datetime, time, timedelta

import pytest

from services.options_backtest_data import (
    CANDLE_COLUMNS,
    IST,
    DataCancelled,
    DataPending,
    OptionsHistory,
    combine_saved_weeks,
    normalize_dataset,
)

FIRST = "2026-12-07"
EXPIRY = "2026-12-08"


def stamp(day, hour=9, minute=20):
    return int(datetime.combine(date.fromisoformat(day), time(hour, minute), IST).timestamp())


def day_window(day, exchange):
    if day.weekday() > 4 or day == date(2026, 11, 24):
        return None
    opening = datetime.combine(day, time(9, 15), IST)
    close = datetime.combine(day, time(15, 40 if exchange == "NFO" else 30), IST)
    return {"start_ms": int(opening.timestamp() * 1000), "end_ms": int(close.timestamp() * 1000)}


class Archive:
    def __init__(self):
        self.candles = {}

    def read(self, symbol, first, last):
        return [row for row in self.candles[symbol] if first <= row["timestamp"] <= last]

    def write(self, symbol, rows):
        self.candles[symbol] = deepcopy(rows)


class Provider:
    def __init__(self, side_count=2):
        self.calls = []
        self.symbols = [
            f"NSE:NIFTY26D08{25_000 + direction * 50 * index}{side}"
            for side, direction in (("CE", 1), ("PE", -1))
            for index in range(1, side_count + 1)
        ]
        self.gaps = set()

    def __call__(self, path, params):
        self.calls.append((path, params))
        if path.endswith("expiry-dates"):
            return {"data": {"expiry_dates": {"options": [EXPIRY]}}}
        if path.endswith("underlying-symbols"):
            return {"data": {"contracts": {"options": self.symbols}}}
        if path.endswith("historical-data"):
            rows = [
                [stamp(EXPIRY, 15, 29), 90, 90, 90, 90, 65],
                [stamp(EXPIRY, 15, 30), 90, 90, 90, 90, 65],
            ]
            if params["symbol"] not in self.gaps:
                rows.append([stamp(FIRST), 62, 62, 62, 62, 65])
            return {
                "s": "ok",
                "columns": list(CANDLE_COLUMNS),
                "symbol": params["symbol"],
                "resolution": "1",
                "candles": rows,
            }
        return {"candles": [[stamp(FIRST), 25_000, 25_000, 25_000, 25_000, 0]]}

    @property
    def downloads(self):
        return [params for path, params in self.calls if path.endswith("historical-data")]


def history(tmp_path, provider, archive, *, day=11):
    return OptionsHistory(
        tmp_path,
        calendar_reader=day_window,
        request=provider,
        archive=archive,
        now=lambda: datetime(2026, 12, day, 19, tzinfo=IST),
    )


def imported():
    return {
        "sessions": [FIRST, EXPIRY],
        "weekly_expiries": [EXPIRY],
        "exit_only": [EXPIRY],
        "session_hours": {day: {"open": "09:15", "close": "15:40"} for day in (FIRST, EXPIRY)},
        "coverage": {"mode": "full", "source": "FYERS pilot", "price_basis": "minute_open_only"},
        "contracts": [
            {
                "symbol": "NSE:NIFTY26D0825000CE",
                "expiry": EXPIRY,
                "side": "CE",
                "strike": 25000,
                "lot_size": 65,
                "tick_size": 0.05,
            }
        ],
        "candles": {"NSE:NIFTY26D0825000CE": [[stamp(FIRST), 62, 62, 62, 62, 0]]},
    }


def test_import_preserves_explicit_price_basis_without_promoting_coverage():
    data = normalize_dataset(imported())
    assert data["coverage"]["mode"] == "sample"
    assert data["coverage"]["import_source"] == "FYERS pilot"
    assert data["coverage"]["price_basis"] == "minute_open_only"
    assert data["candles"][data["contracts"][0]["symbol"]][0]["open"] == 62


def test_connected_snapshots_keep_prior_contract_bars_for_carry():
    first = imported()
    next_exit = "2026-12-09"
    shared = stamp(EXPIRY, 9, 23)
    parent_symbol = first["contracts"][0]["symbol"]
    first["candles"][parent_symbol].append([shared, 62, 62, 62, 62, 0])
    second = deepcopy(first)
    second.update(
        sessions=[EXPIRY, next_exit],
        exit_only=[next_exit],
        session_hours=dict.fromkeys((EXPIRY, next_exit), first["session_hours"][EXPIRY]),
    )
    second["candles"][parent_symbol] = [[shared, 62, 62, 62, 62, 0]]
    snapshots = [normalize_dataset(first), normalize_dataset(second)]
    combined = combine_saved_weeks(snapshots)
    assert combined["sessions"] == [FIRST, EXPIRY, next_exit]
    assert combined["exit_only"] == [next_exit]
    assert [bar["timestamp"] for bar in combined["candles"][parent_symbol]] == [stamp(FIRST), shared]
    assert snapshots[0]["exit_only"] == [EXPIRY]
    assert combine_saved_weeks(snapshots)["coverage"]["price_basis"] == "minute_open_only"
    with pytest.raises(ValueError, match="adjacent"):
        combine_saved_weeks([snapshots[0], snapshots[0]])
    conflicting = deepcopy(snapshots[1])
    conflicting["candles"][parent_symbol][0]["open"] += 1
    with pytest.raises(ValueError, match="shared candle"):
        combine_saved_weeks([snapshots[0], conflicting])


@pytest.mark.parametrize(
    "value, error",
    [
        ([stamp(FIRST), float("inf"), 62, 62, 62, 0], "open"),
        ([stamp(FIRST), 62, 61, 60, 62, 0], "contradict"),
        ([stamp(FIRST, 15, 40), 62, 62, 62, 62, 0], "outside"),
        ([stamp(FIRST) + 5, 62, 62, 62, 62, 0], "one-minute"),
    ],
)
def test_import_rejects_invalid_candles(value, error):
    payload = imported()
    payload["candles"][payload["contracts"][0]["symbol"]][0] = value
    with pytest.raises(ValueError, match=error):
        normalize_dataset(payload)


def test_full_history_offline_plan_exact_cache_and_per_contract_expiry_close(tmp_path):
    provider, archive = Provider(), Archive()
    service = history(tmp_path, provider, archive)
    plan = service.plan(FIRST, FIRST, "complete")
    assert plan["session_hours"] == {
        day: {"open": "09:15", "close": "15:45"} for day in (FIRST, EXPIRY)
    }
    assert plan["exit_only"] == [EXPIRY]
    assert plan["mode"] == "full"
    assert not provider.calls and not service.cache_path.exists()
    first = service.prepare(plan)
    assert first["coverage"]["mode"] == "full"
    assert first["coverage"]["fresh_requests"] == 4
    assert len(provider.calls) == 6
    assert all(item["lot_size"] == 65 for item in first["contracts"])
    assert all(rows[-1]["timestamp"] == stamp(EXPIRY, 15, 29) for rows in first["candles"].values())

    reopened = history(tmp_path, provider, archive)
    plan = reopened.plan(FIRST, FIRST)
    assert plan["requests_total"] == plan["requests_cached"] == 4
    second = reopened.prepare(plan)
    assert first["candles"] == second["candles"]
    assert second["coverage"]["cached_requests"] == 4
    assert len(provider.calls) == 6


def test_changing_selection_time_rechecks_cached_history(tmp_path):
    provider, archive = Provider(), Archive()
    service = history(tmp_path, provider, archive)
    service.prepare(service.plan(FIRST, FIRST))
    plan = service.plan(FIRST, FIRST, selection_time="09:21")
    assert plan["selection_time"] == "09:21"
    assert plan["requests_cached"] == 4
    with pytest.raises(DataPending, match="09:21 prices are missing"):
        service.prepare(plan)
    assert len(provider.downloads) == 4
    with pytest.raises(ValueError, match="fall inside"):
        service.plan(FIRST, FIRST, selection_time="09:10")


def test_expired_quota_pauses_and_resume_uses_original_windows(tmp_path):
    provider, archive = Provider(side_count=6), Archive()
    service = history(tmp_path, provider, archive)
    plan = service.plan(FIRST, FIRST)
    with pytest.raises(DataPending) as pause:
        service.prepare(plan)
    receipt = pause.value.receipt
    assert receipt["reason"] == "daily_quota"
    assert receipt["requests_pending"] == 2
    assert len(provider.downloads) == 10
    assert history(tmp_path, provider, archive).plan(FIRST, FIRST)["requests_cached"] == 10

    result = history(tmp_path, provider, archive, day=12).prepare(plan)
    assert len(provider.downloads) == len({row["symbol"] for row in provider.downloads}) == 12
    assert result["coverage"]["cached_requests"] == 10
    assert result["coverage"]["fresh_requests"] == 2


def test_full_missing_references_can_reuse_data_in_explicit_sample(tmp_path):
    provider, archive = Provider(), Archive()
    provider.gaps = {provider.symbols[0]}
    service = history(tmp_path, provider, archive)
    with pytest.raises(DataPending) as pause:
        service.prepare(service.plan(FIRST, FIRST))
    assert pause.value.receipt["reason"] == "selection_gaps"
    assert pause.value.receipt["missing_reference_count"] == 1
    result = service.prepare(service.plan(FIRST, FIRST, "sample"))
    assert result["coverage"]["mode"] == "sample"
    assert result["coverage"]["missing_reference_count"] == 1
    assert result["coverage"]["cached_requests"] == 4
    assert len(provider.downloads) == 4


def test_cancellation_stops_between_contracts_and_preserves_download(tmp_path):
    provider, archive = Provider(), Archive()
    service = history(tmp_path, provider, archive)
    plan = service.plan(FIRST, FIRST)
    with pytest.raises(DataCancelled):
        service.prepare(plan, should_cancel=lambda: len(provider.downloads) == 1)
    assert len(provider.downloads) == 1
    result = service.prepare(plan)
    assert len(provider.downloads) == 4
    assert result["coverage"]["cached_requests"] == 1


def test_calendar_rolls_holiday_expiry_back_and_rolls_new_trades_forward(tmp_path):
    service = history(tmp_path, Provider(), Archive())
    before = "2026-11-20"
    shifted_expiry = "2026-11-23"
    result = service.plan(before, shifted_expiry)
    assert result["expiry_by_day"] == {before: shifted_expiry, shifted_expiry: "2026-12-01"}
    assert result["exit_only"] == ["2026-11-25"]


def test_recent_expiry_day_does_not_silently_switch_to_a_different_contract(tmp_path):
    provider = Provider()
    service = history(tmp_path, provider, Archive())
    plan = service.plan(EXPIRY, EXPIRY)
    assert plan["pending_expiries"] == ["2026-12-15"]
    with pytest.raises(DataPending) as pending:
        service.prepare(plan)
    assert pending.value.receipt["reason"] == "expiry_pending"
    assert not provider.calls


def test_historify_archive_reads_back_exact_option_windows(tmp_path, monkeypatch):
    from database import historify_db

    monkeypatch.setattr(historify_db, "HISTORIFY_DB_PATH", str(tmp_path / "historify.duckdb"))
    provider = Provider()

    def service():
        return OptionsHistory(
            tmp_path,
            calendar_reader=day_window,
            request=provider,
            now=lambda: datetime(2026, 12, 11, 19, tzinfo=IST),
        )

    plan = service().plan(FIRST, FIRST)
    initial = service().prepare(plan)
    reopened = service().prepare(plan)
    assert reopened["candles"] == initial["candles"]
    assert reopened["coverage"]["cached_requests"] == len(provider.symbols)
    assert len(provider.downloads) == len(provider.symbols)


def test_modified_historify_rows_cannot_satisfy_an_exact_receipt(tmp_path):
    provider, archive = Provider(), Archive()
    service = history(tmp_path, provider, archive)
    plan = service.plan(FIRST, FIRST)
    service.prepare(plan)
    row = archive.candles[provider.symbols[0]][0]
    row.update(open=25, high=25, low=25, close=25)
    verified = service.prepare(plan)
    assert verified["coverage"]["fresh_requests"] == 1
    assert verified["candles"][provider.symbols[0]][0]["open"] == 62

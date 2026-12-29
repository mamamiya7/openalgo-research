"""Read saved native evidence through the archive CLI's owner-bound read-only sessions."""

from __future__ import annotations

import json
import math
import re
import zlib
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import JSON, column, func, select, table
from sqlalchemy.exc import SQLAlchemyError

from database.research_db import (
    ResearchArchiveEntry,
    ResearchArchivePayload,
    ResearchExperiment,
    ResearchJob,
)
from research.evaluation_basis import comparison_status
from research.leaderboard_validation import _day, account, chart_series
from services.scanner_research_service import read_artifact

_MAX_BYTES = 64 * 1024**2
_MAX_ROWS = 25_000
_SKIP = {
    "acquire": "Price acquisition has no simulated account.",
    "prepare": "Data preparation has no simulated account.",
    "portfolio_prepare": "Data preparation has no simulated account.",
    "portfolio_analysis": "Supplemental analysis of an existing backtest.",
}
_SUMMARY = {
    "closed_trades": "trades",
    "win_rate_pct": "win",
    "max_drawdown_pct": "dd",
    "net_return_pct": "ret",
    "net_pnl": "net",
    "profit_factor": "pf",
}


class _Unavailable(ValueError):
    """Only messages authored here may appear in coverage notes."""


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _row(source, variant, name, file, line=0, **values):
    metrics = {key: value for key, value in values.items() if _number(value)}
    for key in ("trades", "wins"):
        if key in metrics and (metrics[key] < 0 or int(metrics[key]) != metrics[key]):
            raise ValueError("Invalid trade count")
    if any(not 0 <= metrics.get(key, 0) <= 100 for key in ("win", "loss")):
        raise ValueError("Invalid percentage")
    if metrics.get("dd", 0) < 0 or metrics.get("dd95", 0) < 0:
        raise ValueError("Invalid drawdown")
    if not metrics:
        raise _Unavailable("No supported numerical measures in the saved result.")
    return dict(id=variant, name=name, source=source, file=file, line=line, **metrics)


def _group(source, key, label, description, rows):
    if not rows or len(rows) > _MAX_ROWS:
        raise _Unavailable("No candidates or too many candidates for one native table.")
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Ambiguous candidate identity")
    return {
        "id": f"native-{source}-{key}",
        "label": f"{label} · {source.partition('_')[2][:8]}",
        "description": description,
        "rows": rows,
    }


def _metrics(report):
    summary = report["summary"]
    result = {short: summary.get(name) for name, short in _SUMMARY.items()}
    # Annualized session return is not calendar CAGR. Component attribution is
    # not a standalone result. Only account-level measures belong in this table.
    analysis = (report.get("analysis") or {}).get("metrics", {})
    result["fees"] = analysis.get("account_recorded_fees")
    for key in ("sharpe", "sortino", "calmar"):
        result[key] = analysis.get(f"account_{key}_ratio")
    return result


def _period(start, end):
    dates = (start, end)
    if all(isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) for x in dates):
        return f" · {start} – {end}"
    return ""


def _single(source, key, title, report, period, description, window=None):
    row = _row(source, key, title, "Saved account summary", **_metrics(report))
    reviews = {}
    curve = report.get("equity_curve")
    initial = report["summary"].get("initial_capital")
    if curve and _number(initial) and initial > 0:
        try:
            daily = {}
            previous = ""
            for point in curve:
                day = _day(point["date"])
                if day < previous or not _number(point["equity"]):
                    raise ValueError("Invalid native curve")
                daily[day] = (day, point["equity"], bool(point.get("stale", False)))
                previous = day
            if "net" in row and math.isclose(
                daily[previous][1] - initial, row["net"], abs_tol=0.010001, rel_tol=0
            ):
                facts, _ = account(initial, list(daily.values()))
                row.update(facts)
                reviews[key] = {"curve": chart_series(initial, list(daily.values()))}
                description += " Recovery uses session closes from the deepest trough until the previous peak is regained."
        except (KeyError, ValueError, TypeError):
            description += " Unable to reconcile the closing curve."
    if window and "ret" in row and not window.get("shared_positions_across_periods"):
        try:
            train = _day(window.get("train_end", window.get("train_to")))
            start = _day(window["test_from"])
            end = _day(window.get("test_end", window.get("test_to")))
        except (ValueError, KeyError, TypeError):
            pass
        else:
            if train < start <= end:
                row.update(
                    validation_return_pct=row["ret"],
                    validation={
                        "validation_kind": "validation",
                        "train_end": train,
                        "test_start": start,
                        "test_end": end,
                        "decision": "reviewed",
                        "evidence": "Native chronological test",
                    },
                )
                if "dd" in row:
                    row["test_drawdown_pct"] = row["dd"]
                if "trades" in row:
                    row["test_trades"] = row["trades"]
    return {**_group(source, key, title + period, description, [row]), "reviews": reviews}


def _scenarios(source, key, variants, period, description):
    # A change to charges is a scenario, never a peer in the baseline ranking.
    for number, variant in enumerate(variants, 1):
        name = variant.get("name")
        if name not in ("Double fees", "Higher slippage", "Reverse signal priority"):
            name = f"Scenario {number}"
        yield _single(
            source,
            f"{key}-scenario-{number}",
            name,
            variant["report"],
            period,
            description + " This sensitivity run changes assumptions.",
        )


def _basis(row, line):
    """Use the native comparison boundary. Old runs only have one shared job input."""
    basis = row.get("evaluation_basis")
    summary = row["summary"]
    capital = summary.get("initial_capital")
    if not _number(capital) or capital <= 0:
        return ("isolated", line)
    closed = bool(summary.get("closed_trades"))
    if basis is not None:
        if not comparison_status(basis, basis)["compatible"]:
            return ("isolated", line)
        context = basis["comparison"]
        if context.get("currency") != "INR" or context.get("capital") != capital:
            raise ValueError("Unsupported account basis")
        return ("verified", json.dumps(basis, sort_keys=True, allow_nan=False), closed)
    # Earlier optimizers used frozen prices shared by the search. Separate any
    # difference in capital, fees or slippage rather than ranking across them.
    strategies = row.get("strategies", [row])
    rates = []
    for strategy in strategies:
        config = strategy.get("config", {})
        fee, slip = config.get("cost_bps"), config.get("slippage_bps")
        if not _number(fee) or not _number(slip):
            return ("isolated", line)
        rates.append((strategy.get("id"), fee, slip))
    if not rates or "automatic_stock_condition" in row:
        return ("isolated", line)
    return ("legacy", capital, tuple(rates), closed)


def _trials(source, key, title, rows, period, description):
    if not isinstance(rows, list) or not 0 < len(rows) <= _MAX_ROWS:
        raise _Unavailable("The saved candidate table is empty or exceeds the row limit.")
    tables = defaultdict(list)
    for line, trial in enumerate(rows, 1):
        identity = trial["config_id"]
        if not isinstance(identity, str) or not re.fullmatch(r"[a-f0-9]{64}", identity):
            raise ValueError("Unexpected candidate ID")
        if type(trial.get("trial_number")) is int:
            name = f"Trial {trial['trial_number']}"
        elif type(trial.get("grid_index")) is int:
            name = f"Grid index {trial['grid_index']}"
        else:
            name = f"Candidate {line}"
        tables[_basis(trial, line)].append(
            _row(source, identity, name, title, line, **_metrics(trial))
        )
    for index, (basis, items) in enumerate(tables.items(), 1):
        note = {
            "verified": "Only identical saved evaluation and comparison conditions are grouped.",
            "legacy": "Legacy search within one input, window, starting capital and fee schedule.",
            "isolated": "Insufficient comparison metadata. This result stands alone.",
        }[basis[0]]
        suffix = f" · Set {index}" if len(tables) > 1 else ""
        if items[0].get("trades") == 0:
            suffix += " · No closed trades"
        yield _group(
            source,
            f"{key}-{index}",
            title + period + suffix,
            f"{description} {note} Each saved configuration appears once.",
            items,
        )


def _research_groups(source, kind, result):
    coverage = result["coverage"]
    provenance = coverage.get("provenance") or {}
    if (
        provenance.get("acquisition_mode") != "historify-native-prices-v1"
        or provenance.get("provider") != "OpenAlgo Historify"
        or provenance.get("synthetic") is not False
        or provenance.get("acquisition_status") not in ("complete", "partial")
        or result.get("synthetic")
    ):
        raise _Unavailable("Missing or unsupported historical price provenance.")
    basis = result["metric_basis"]
    if basis not in ("daily_marked", "minute_marked", "independent_fold_daily_marked"):
        raise _Unavailable("Unknown saved account valuation method.")
    period = _period(coverage.get("date_from"), coverage.get("date_to"))
    marks = "Minute" if basis == "minute_marked" else "Daily"
    description = (
        f"{marks} marked equity from saved Historify data. "
        "Win rate and profit factor cover closed trades."
    )
    if provenance["acquisition_status"] == "partial":
        description += " Price coverage was partial. Check exclusions."
    elif coverage.get("status") != "ready":
        description += " Review original coverage warnings."
    experiment = result.get("experiment", {})
    if kind in ("backtest", "portfolio_backtest", "sensitivity"):
        yield _single(source, "base", "Backtest", result, period, description)
        if kind == "sensitivity":
            yield from _scenarios(source, "base", experiment["variants"], period, description)
    elif kind in ("portfolio_optimize", "optimize"):
        yield from _trials(source, "search", "Selection", experiment["rows"], period, description)
        validation = result.get("validation")
        if validation and validation.get("result"):
            later = _period(validation.get("test_from"), validation.get("test_to"))
            yield _single(
                source,
                "later",
                "Later period",
                validation["result"],
                later,
                description + " Separate evaluation. No independent validation implied.",
                window=validation,
            )
    elif kind == "research":
        for index, fold in enumerate(experiment["folds"], 1):
            window = fold["window"]
            key = f"fold-{index}"
            if fold.get("training_ranks"):
                train = _period(window.get("train_from"), window.get("train_end"))
                yield from _trials(
                    source,
                    key,
                    f"Fold {index} training",
                    fold["training_ranks"],
                    train,
                    description,
                )
            if fold.get("test_report"):
                test = _period(window.get("test_from"), window.get("test_end"))
                yield _single(
                    source,
                    f"{key}-test",
                    f"Fold {index} test",
                    fold["test_report"],
                    test,
                    description,
                    window=window,
                )
                yield from _scenarios(source, key, fold.get("sensitivities", []), test, description)
    else:
        raise _Unavailable("Unsupported native research format.")


def _research(installation, store, owner, source, key):
    if key.startswith("mc-"):
        from services.research_archive import _job_rows

        jobs = _job_rows(owner).subquery()
        with store.sessions() as db:
            raw = db.scalar(
                select(jobs.c.mc).where(jobs.c.id == key, func.length(jobs.c.mc) <= 65536)
            )
        receipt = json.loads(raw)
        if receipt.get("status") != "measured":
            raise _Unavailable("No measured trade resampling receipt.")
        return [
            _group(
                source,
                "mc",
                "Trade resampling",
                "Fixed-rupee closed-trade resampling.",
                [
                    _row(
                        source,
                        "mc",
                        "Resampled returns",
                        "Saved diagnostic",
                        p05=receipt.get("return_p05_pct"),
                    )
                ],
            )
        ]
    with store.sessions() as db:
        job = db.execute(
            select(ResearchJob.status, ResearchJob.result_artifact, ResearchExperiment.kind)
            .outerjoin(ResearchExperiment, ResearchJob.id == ResearchExperiment.job_id)
            .where(ResearchJob.owner == owner, ResearchJob.id == key)
        ).one_or_none()
    if not job or job.status != "completed":
        raise _Unavailable("No completed result for this research job.")
    if job.kind in _SKIP:
        raise _Unavailable(_SKIP[job.kind])
    root = installation / "research_data"
    if root.resolve() != root or (root / "artifacts").resolve() != root / "artifacts":
        raise ValueError("Unexpected redirection")
    report = read_artifact(SimpleNamespace(root=root), job.result_artifact, max_bytes=_MAX_BYTES)
    if (
        report.get("job_id") != key
        or report.get("kind") != job.kind
        or report.get("schema_version") != 2
    ):
        raise _Unavailable("Saved report identity or schema could not be verified.")
    return list(_research_groups(source, job.kind, report["result"]))


def _options(store, owner, source, key):
    from services.options_backtest_report import build_options_tear_sheet

    # Avoid the global default engine in the runtime model. This projection
    # has no business loading the strategy program, script or broker settings.
    run = table(
        "options_bt_run",
        column("owner"),
        column("id"),
        column("status"),
        column("summary", JSON),
        column("result", JSON),
    ).c
    with store.archive_options_sessions() as db:
        saved = db.execute(
            select(run.summary, run.result).where(
                run.owner == owner,
                run.id == key,
                run.status == "completed",
                func.length(run.summary) <= 65536,
                func.length(run.result) <= _MAX_BYTES,
            )
        ).one_or_none()
    if not saved or not saved.result or saved.result["summary"] != saved.summary:
        raise _Unavailable("No matching completed options replay and summary.")
    result = saved.result
    if result.get("synthetic") or result.get("coverage", {}).get("source") not in (
        "imported historical data",
        "fyers",
        "Combined saved options weeks",
    ):
        raise _Unavailable("Options data provenance is unsupported.")
    # The stored max_drawdown value is in rupees. Use the same complete marked
    # equity curve and net closed-trade calculations as the native tear sheet.
    sheet = build_options_tear_sheet({"result": result, "id": key, "name": "Options"})
    trades, account, quality = sheet["trade_stats"], sheet["account"], sheet["quality"]
    if trades["sample"] != saved.summary["closed_trades"]:
        raise _Unavailable("The options ledger is incomplete.")
    dd = account["max_drawdown_pct"]
    row = _row(
        source,
        "options",
        "Options replay",
        "Saved options tear sheet",
        trades=trades["sample"],
        wins=trades["wins"],
        win=trades["win_rate_pct"],
        pf=trades["profit_factor"],
        avg_win=trades["average_win"],
        avg_loss=trades["average_loss"],
        net=account["realized_net_pnl"],
        ret=account["marked_return_pct"],
        dd=-dd if _number(dd) else None,
    )
    text = "Realized net P&L. Return and drawdown use marked equity."
    if result["coverage"]["source"] == "imported historical data":
        text += " Imported history."
    if quality["sampled_strikes"]:
        text += " Sampled strikes."
    if quality["gap_count"] or quality["stale_at_end"]:
        text += " See original replay for gaps or stale marks."
    return [
        _group(
            source,
            "options",
            "Options replay" + _period(sheet["period_start"], sheet["period_end"]),
            text,
            [row],
        )
    ]


def _portfolio(store, owner, source, key):
    from services.research_archive_portfolio import portfolio_bytes

    entry, payload = ResearchArchiveEntry, ResearchArchivePayload
    with store.sessions() as db:
        saved = db.execute(
            select(entry.detail, entry.kind).where(
                entry.id == key,
                entry.owner == owner,
                entry.source == "portfolio",
                entry.current.is_(True),
                entry.status == "Completed",
                func.length(entry.detail) <= 2**20,
            )
        ).one_or_none()
        if not saved:
            raise _Unavailable("No completed portfolio receipt.")
        meta = json.loads(saved.detail)
        if not db.scalar(
            select(payload.id).where(
                payload.owner == owner,
                payload.id == meta["payload"],
                func.length(payload.payload) <= _MAX_BYTES,
            )
        ):
            raise ValueError("Missing receipt")
        receipt = json.loads(portfolio_bytes(db, owner, meta))
    if receipt["version"] != 1 or receipt["result"]["status"] != "success":
        raise ValueError("Unsupported portfolio")
    return _portfolio_groups(source, saved.kind, receipt["result"])


def _portfolio_groups(source, kind, result):
    def pct(number):
        return number * 100 if _number(number) else None

    label = "Portfolio"
    rows = []
    if kind == "monte_carlo":
        label = "Return block bootstrap"
        mc = result["monte_carlo"]
        if mc["paths"] > 0:
            # Drawdown is signed. Its worst 5% is the 95th percentile of loss magnitude.
            rows.append(
                _row(
                    source,
                    "mc",
                    label,
                    "Saved simulations",
                    p05=pct(mc["total_return"]["p05"]),
                    dd95=-pct(mc["max_drawdown"]["p05"]),
                    loss=pct(mc["probability_of_loss"]),
                )
            )
    elif kind in ("backtest", "what_if"):
        candidates = [result["metrics"]] if kind == "backtest" else []
        if kind == "what_if":
            label = "Rebalancing scenarios"
            sweep = result["rebalancing_sweep"]
            candidates = sweep["variants"] if isinstance(sweep, dict) else sweep
        for i, item in enumerate(candidates, 1):
            dd = pct(item.get("max_drawdown"))
            rows.append(
                _row(
                    source,
                    str(i),
                    f"Scenario {i}" if kind == "what_if" else label,
                    "Portfolio receipt",
                    i,
                    ret=pct(item.get("total_return")),
                    cagr=pct(item.get("cagr")),
                    dd=-dd if dd is not None else None,
                    sharpe=item.get("sharpe"),
                    sortino=item.get("sortino"),
                    calmar=item.get("calmar"),
                )
            )
    return [
        _group(source, kind, label, "Saved portfolio response. Original feed was not frozen.", rows)
    ]


def native_groups(installation: Path, store, owner: str, records: list[dict]):
    """Yield one receipt per native source. Never start, replay or modify a job."""
    for record in records:
        source = record["id"]
        prefix, _, key = source.partition("_")
        try:
            if not owner or owner != store.archive_owner or record["source"] != prefix:
                raise _Unavailable("The bound record is unavailable.")
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", key):
                raise _Unavailable("Unknown native record identity.")
            if str(record["status"]).casefold() not in ("completed", "measured"):
                raise _Unavailable("No completed result for this record.")
            if prefix == "research":
                groups = _research(Path(installation), store, owner, source, key)
            elif prefix == "options":
                groups = _options(store, owner, source, key)
            elif prefix == "portfolio":
                groups = _portfolio(store, owner, source, key)
            else:
                raise _Unavailable("Unsupported archive source.")
            reason = "" if groups else "No eligible candidate in this report."
        except _Unavailable as exc:
            groups, reason = [], str(exc)
        except (
            ValueError,
            TypeError,
            LookupError,
            AttributeError,
            OverflowError,
            OSError,
            RecursionError,
            zlib.error,
            SQLAlchemyError,
        ):
            groups, reason = [], "Evidence unavailable, damaged, unsupported or too large."
        yield source, groups, reason

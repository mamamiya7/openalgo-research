"""Recover omitted fields only for identical historical accounts and horizons."""

import csv
import io
import json
import math

from services.research_archive_files import verified_bytes

FULL = ".agent-native/experiments/nifty-1018/lab/exits/full/"
PORT = FULL + "portfolios.csv"
SINGLE = FULL + "option-sheets.csv"
SHEETS = FULL + "portfolio-sheets.parquet"
AUDIT = FULL + "verified.json"
TRIAL = ".agent-native/experiments/nifty-btst-vectorbt-indicators/optuna-trials.csv"
COMMON = ".agent-native/options-backtest/public-nifty-1m/btst-common-period-comparison/all-backtests-common-period.csv"
JOINS = {TRIAL: (COMMON,), PORT: (SHEETS, AUDIT), SINGLE: (AUDIT,)}


def reconciled_factor(row):
    """Rebuild after-cost win/loss sums in paise only when their net agrees."""
    wins = int(row["wins"])
    other = int(row["trades"]) - wins
    if wins <= 0 or other <= 0 or not row.get("avg_win"):
        return None
    mean_loss = row.get("avg_loss") or row.get("avg_nonwin")
    if not mean_loss:
        return None
    positive = round(float(row["avg_win"]) * wins * 100)
    net = round(float(row["net"]) * 100)
    loss_paise = -float(mean_loss) * 100
    if loss_paise <= 0 or not math.isfinite(loss_paise):
        return None
    if row.get("avg_loss"):
        # The joint grid averages strictly negative outcomes. A flat ticket
        # is neither a win nor a loss. Require a feasible integer count and
        # reconcile both sums at the reported money precision.
        count = round((positive - net) / loss_paise)
        if not 1 <= count <= other:
            return None
    else:
        count = other  # avg_nonwin includes flat tickets
    negative = round(loss_paise * count)
    if min(positive, negative) > 0 and positive - negative == net:
        return positive / negative
    return None


def _same(a, b, tol=1e-5):
    return math.isclose(float(a), float(b), rel_tol=0, abs_tol=tol)


def _trials(raw, common):
    accounts = {}
    for ref in common:
        key = ref["id"]
        # No ambiguous duplicates.
        accounts[key] = None if key in accounts else ref
    for n, row in enumerate(raw, 2):
        k = f"{row['family']}-{row['trial']}"
        ref = accounts.get(k)
        if not ref or row.get("matched_prior_trade_fingerprint") != "True":
            continue
        settings = json.loads(ref["settings"])
        if not all(
            p in settings and settings[p] == v for p, v in json.loads(row["parameters"]).items()
        ):
            continue
        pairs = [
            ("full_after_cost_net", "net_pnl"),
            ("full_charges", "charges"),
            ("full_closed_trades", "closed_trades"),
            ("full_return_pct", "return_pct"),
            ("full_intraday_max_drawdown_pct", "max_drawdown_pct"),
        ]
        for year in range(2021, 2025):
            pairs.extend(
                [
                    (f"{year}_net_pnl", f"{year}_net_pnl"),
                    (f"{year}_trades", f"{year}_closed_trades"),
                ]
            )
        if not all(_same(row[a], ref[b]) for a, b in pairs) or not _same(
            ref["starting_cash"], 90000
        ):
            continue
        if int(ref["open_trades"]) or not int(ref["closed_trades"]):
            continue
        if not _same(float(ref["wins"]) * 100 / int(ref["closed_trades"]), ref["win_rate_pct"]):
            continue
        yield (
            n,
            {
                k: float(ref[c])
                for k, c in [
                    ("wins", "wins"),
                    ("win", "win_rate_pct"),
                    ("pf", "profit_factor"),
                    ("avg_win", "avg_win"),
                    ("avg_loss", "avg_loss"),
                    ("cagr", "cagr_pct"),
                    ("sortino", "sortino"),
                    ("calmar", "calmar"),
                ]
                if ref.get(c) and math.isfinite(float(ref[c]))
            },
        )


def _score(r, paths):
    capital = float(r["ending"]) - float(r["net"])
    if not _same(capital, 100000) or int(r["year_paths"]) != paths or float(r["trades"]) <= 0:
        return {}
    dd = float(r["year_dd_p95"])
    p05 = float(r["year_net_p05"]) * 100 / 100000
    if dd <= 0 or not math.isfinite(p05) or not math.isfinite(dd):
        return {}
    result = {
        "mc": p05 / dd,
        "year_p05_pct": p05,
        "year_dd95_pct": dd,
        "year_loss_pct": float(r["year_loss_pct"]),
        "unpriced_tickets": int(r["missing"]),
    }
    for key in ("avg_win", "avg_loss", "calmar"):
        if r.get(key) is not None and r[key] != "" and math.isfinite(float(r[key])):
            result[key] = float(r[key])
    return result


def _table(raw):
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline="") as text:
        yield from csv.DictReader(text)


def _portfolio(raw, sheets):
    import pyarrow.parquet as pq

    fields = "symbol book group trades wins net ending maxdd_pct stress_net year_net_p05 year_dd_p95 year_loss_pct year_paths missing avg_win avg_loss calmar".split()
    with io.BytesIO(sheets) as stream, pq.ParquetFile(stream) as f:
        if f.metadata.num_rows > 100000:
            raise ValueError("Unexpected portfolio table size")
        precise = (
            r
            for batch in f.iter_batches(columns=fields, batch_size=2048, use_threads=False)
            for r in batch.to_pylist()
        )
        for n, (row, r) in enumerate(zip(raw, precise, strict=True), 2):
            if not all(row[key] == r[key] for key in ("symbol", "book", "group")) or not all(
                _same(row[key], r[key], 0.00005001)
                for key in (
                    "trades",
                    "wins",
                    "net",
                    "stress_net",
                    "maxdd_pct",
                    "year_net_p05",
                    "year_dd_p95",
                    "year_loss_pct",
                    "missing",
                )
            ):
                raise ValueError("Portfolio and source sheet disagree")
            yield n, _score(r, 1000)


def enhance(project, path, refs, groups):
    """Join by exact source line. Development and retrospective observations share line numbers."""
    from contextlib import closing

    def read(p):
        return verified_bytes(project, refs[p])

    if path == TRIAL:
        with closing(_table(read(TRIAL))) as trials, closing(_table(read(COMMON))) as common:
            extras = dict(_trials(trials, common))
        note = "Full retrospective only. Additional trade statistics use the matching BTST account, verified by parameters, prior fingerprint, charges, trades, annual P&L and drawdown. Development may have failed."
    else:
        audit = json.loads(read(AUDIT))["hash"]
        exact = SHEETS if path == PORT else SINGLE
        if audit[exact.split("/")[-1]] != refs[exact]["sha256"]:
            raise ValueError("Original Monte Carlo sheet no longer matches its audit")
        with closing(_table(read(path))) as src:
            extras = (
                dict(_portfolio(src, read(SHEETS)))
                if path == PORT
                else {n: _score(r, 2000) for n, r in enumerate(src, 2)}
            )
        paths = "1,000" if path == PORT else "2,000"
        note = f"₹1,00,000 start. Daily equity, partial pricing possible. MC score = year P05 return % / year P95 drawdown %, {paths} paths of 252 sessions in 21-session circular blocks, with a funding stop. DD95 and loss retain the original full horizon. Compare only within this group."
    for g in groups:
        if path == TRIAL and "Full retrospective" not in g["label"]:
            yield g
            continue
        applied = 0
        for row in g["rows"]:
            vals = extras.get(row["line"])
            if vals:
                for key, value in vals.items():
                    row.setdefault(key, value)
                applied += 1
        if applied:
            g["description"] += f" {note} {applied:,} rows enriched."
            g["supplements"] = [{k: refs[p][k] for k in ("path", "sha256")} for p in JOINS[path]]
        yield g

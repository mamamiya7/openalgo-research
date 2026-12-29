"""Explicit translations of legacy study columns into the leaderboard's public units."""

import json
from pathlib import PurePosixPath

GRID = ".agent-native/experiments/nifty-1018/"
BASE = ".agent-native/experiments/"
OPTIONS = ".agent-native/options-backtest/public-nifty-1m/"
TRIALS = {
    BASE + "nifty-btst-vectorbt-indicators/optuna-trials.csv": "development_net",
    BASE + "nifty-btst-vectorbt-optimize/optuna-trials.csv": "training_net",
    OPTIONS + "btst-indicators-4000/trials.csv": "net_pnl_2021_2024",
    OPTIONS + "btst-optuna-1000/trials.csv": "development_net_total",
}


def supported_json(path):
    return (
        path.startswith(BASE + "nifty-btst-")
        and PurePosixPath(path).name
        in ("result.json", "optimization-result.json", "replay-evidence.json")
        or path.startswith(OPTIONS + "weekly-fia-")
        and path.endswith("/summary.json")
        or path == ".agent-native/options-backtest/fia-october/results.json"
    )


def summaries(raw):
    data = json.loads(raw)
    if not isinstance(data, dict):
        return
    for field in (
        "full",
        "summary_by_name",
        "results",
        "summary",
        "continuous_summary",
        "trials",
        "rows",
    ):
        values = data.get(field)
        if not isinstance(values, (dict, list)):
            continue
        if isinstance(values, dict) and "net_pnl" in values:
            perf = data.get("performance", {})
            values = {"Account": {**values, **(perf if isinstance(perf, dict) else {})}}
        if len(values) > 25000:
            raise ValueError("Historical summary exceeds the import budget")
        found = False
        for n, (label, row) in enumerate(
            values.items() if isinstance(values, dict) else enumerate(values, 1), 1
        ):
            if isinstance(row, dict) and "net_pnl" in row and "closed_trades" in row:
                found = True
                yield (
                    n,
                    {
                        **row,
                        "name": row.get("name") or str(label),
                        "section": field,
                        "net_inr": row["net_pnl"],
                    },
                )
        if found:
            return


def _pct(value):
    try:
        return float(value) * 100
    except (ValueError, TypeError):
        return None


def translate(path, n, row):
    """Retain the saved row number and separate every development or validation window."""
    if path in TRIALS:
        train = TRIALS[path]
        yield (
            n,
            {
                "trial": row["trial"],
                "name": row.get("family", ""),
                "period": "Development only",
                "net_inr": row[train],
                "sharpe": row.get("training_sharpe"),
                "trades": row.get("trades"),
                "basis": row.get("development_passed", row.get("passed", row.get("eligible", ""))),
            },
        )
        if "full_after_cost_net" in row:
            yield (
                n,
                {
                    "trial": row["trial"],
                    "name": row.get("family", ""),
                    "period": "Full retrospective",
                    "net_inr": row["full_after_cost_net"],
                    "return_pct": row["full_return_pct"],
                    "trades": row["full_closed_trades"],
                    "max_dd_pct": row["full_intraday_max_drawdown_pct"],
                },
            )
        return
    if path == GRID + "lab/trials.csv":
        if row["eligible"].lower() in ("true", "1"):
            for prefix, label in (("tr", "Training"), ("va", "Validation")):
                yield (
                    n,
                    {
                        "name": " · ".join(
                            row[k] for k in ("family", "condition", "direction", "exit_rule")
                        ),
                        "period": label,
                        "trades": row[prefix + "_n"],
                        "win_pct": _pct(row[prefix + "_win"]),
                    },
                )
        return
    if path == GRID + "lab/results.csv":
        yield (
            n,
            {k: row[k] for k in ("symbol", "stage", "rule")}
            | {"trades": row["n"], "win_pct": _pct(row["win"])},
        )
        return
    if path == GRID + "dedup/monte-carlo.csv":
        row.update(
            mc_return_p05_pct=row["return_p05"], mc_dd_p95_pct=row["dd_p95"], basis=row["mode"]
        )
    elif path == GRID + "joint/resize.csv":
        row.update(
            mc_score=row["new_score"],
            mc_return_p05_pct=row["ret05"],
            mc_dd_p95_pct=row["dd95"],
            loss_pct=row["loss"],
        )
    elif (
        path.startswith(GRID + "lab/overlap/")
        and {"kept", "winners", "net", "variant"} <= row.keys()
    ):
        row.update(
            trades=row["kept"], wins=row["winners"], net_inr=row["net"], basis=row.get("mode", "")
        )
    elif (
        path.startswith(GRID + "lab/exits/")
        and "net" in row
        and "strategy" in row
        and "date" not in row
    ):
        row.update(net_inr=row["net"], variant_id=row.get("policy", ""))
    elif (
        path.startswith(BASE + "nifty-btst-")
        and path.endswith("/yearly-comparison.csv")
        and "calendar_return_pct" in row
    ):
        # Calendar equity change and entry-year P&L have different clocks.
        yield (
            n,
            {
                "name": row["name"],
                "year": row["year"],
                "return_pct": row["calendar_return_pct"],
                "day_dd_pct": row.get("calendar_daily_dd_pct"),
                "basis": "Calendar equity",
            },
        )
        return
    elif path == BASE + "nifty-btst-dte-trigger/dte-comparison.csv":
        row.update(net_inr=row["net_pnl"], basis="Trading DTE " + row["trading_dte"])
    elif path == BASE + "nifty-btst-yearly-diagnostics/annual-results.csv":
        row.update(net_inr=row["pnl"], day_dd_pct=row["daily_drawdown_pct"])
    elif path == BASE + "nifty-btst-alpha-review/alpha-review.csv":
        row.update(net_inr=row["net_pnl"], win_pct=row["gain_pct_of_trades"])
    elif path == BASE + "nifty-btst-hm-recovery/results.csv":
        row.update(
            net_inr=row["net"],
            cagr_pct=row["wealth_cagr"],
            max_dd_pct=row["wealth_dd"],
            basis="Total wealth including withdrawals",
        )
    elif path == BASE + "nifty-staged-reverse-sizing/sizing.csv":
        row.update(
            max_dd_pct=row["sized_mdd_pct"],
            return_pct=row["total_return"],
            cagr_pct=row["cagr"],
            basis="Risk " + row["risk_pct"] + "%",
        )
    elif path == BASE + "definedge-d9d1a435/training.csv":
        yield (
            n,
            {
                "cohort": f"Training {row['start']}–{row['end']}",
                "bps": row["bps"],
                "name": " · ".join(row[k] for k in ("type", "k", "weak", "size")),
                "trades": row["count"],
                "wins": row["win"],
                "cagr_pct": row["cagr"],
                "max_dd_pct": row["dd"],
            },
        )
        return
    elif path == BASE + "definedge-d9d1a435/results.csv":
        yield (
            n,
            {
                "name": "Simulated paths",
                "year": row["year"],
                "horizon": row["horizon"],
                "bps": row["bps"],
                "block": row["block"],
                "cagr_pct": row["histCagr"],
                "mc_dd_p95_pct": row["dd95"],
                "basis": "Historical CAGR and simulated drawdown",
            },
        )
        return
    yield n, row

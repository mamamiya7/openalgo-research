"""Reusable ranking definitions. Inputs are saved measurements, never expressions or code."""

import math
import re

# Lower is better only where explicitly defined. Monetary fields in INR, rates in points.
DEFINITIONS = {
    "win": (
        "Win rate",
        "Percentage of winning trades. Use the saved rate, or 100 × wins / trades. Check the sample size.",
    ),
    "profit_dd": (
        "Profit per drawdown point",
        "Net profit in ₹ divided by positive maximum drawdown in percentage points. Zero and unknown drawdown are excluded.",
    ),
    "joint": (
        "Sharpe + Monte Carlo",
        "For rows with both values, rank each descending with shared ties (1, 1, 3). Minimize the worse rank, then their sum. Filters preserve the original ranks.",
    ),
    "net": (
        "Net profit",
        "Highest recorded net P&L in ₹. Use a maximum DD filter to constrain risk. Costs and periods follow the source.",
    ),
    "dd": (
        "Lowest drawdown",
        "Smallest maximum drawdown magnitude in percentage points. Inspect profit and trade count alongside this.",
    ),
    "sharpe": (
        "Sharpe ratio",
        "Reported Sharpe ratio. Return frequency and annualization follow the source.",
    ),
    "mc": (
        "Monte Carlo score",
        "Signed score from saved simulations. The 10:18 grids use 5th percentile one-year return (%) divided by 95th percentile maximum drawdown (%). Mark frequency, funding rules and sampling differ by group.",
    ),
    "ret": (
        "Return",
        "Reported return in percentage points over the group’s historical or simulated horizon.",
    ),
    "p05": (
        "Downside return",
        "Highest 5th percentile simulated return in percentage points. Rupee percentiles are excluded.",
    ),
    "dd95": (
        "Stress drawdown",
        "Lowest 95th percentile simulated maximum drawdown in percentage points.",
    ),
    "loss": ("Loss frequency", "Lowest percentage of simulated paths ending at a loss."),
    "pf": (
        "Profit factor",
        "Sum of positive trade results divided by absolute losses. In the 10:18 grids both sums are reconstructed from the reported means and counts only when net P&L reconciles to the paise.",
    ),
    "cagr": ("CAGR", "Reported compounded annual growth in percentage points."),
    "sortino": ("Sortino ratio", "Reported return relative to downside volatility."),
    "calmar": ("Calmar ratio", "Reported annual return relative to maximum drawdown."),
    "day_dd": (
        "Daily drawdown",
        "Smallest reported daily drawdown magnitude in percentage points.",
    ),
    "oos_return_pct": (
        "Out-of-sample · locked holdout return (%)",
        "Return on a documented, previously untouched holdout following a dated rule lock. Check the recorded decision and sample size.",
    ),
    "validation_return_pct": (
        "Out-of-sample · validation return (%)",
        "Separate chronological validation used for selection. Includes failed checks. This period is no longer an untouched holdout.",
    ),
    "later_return_pct": (
        "Later return (%) · retrospective",
        "Return on dates already examined. This is a historical check only. Compare the reported test drawdown and trade count.",
    ),
    "recovery_sessions": (
        "Drawdown recovery · sessions",
        "Trading sessions from the deepest closing-equity trough until its prior peak is regained. Unrecovered and flat paths have no recovery rank.",
    ),
    "correlation": (
        "Strategy correlation · signed",
        "Pearson correlation of daily returns against the group reference. Lower values favor inverse exposure. The reference itself is omitted.",
    ),
    "abs_correlation": (
        "Strategy correlation · nearest zero",
        "Smallest absolute correlation to the group reference. Requires 60 matching close-to-close return intervals, including flat sessions. Check paired sessions.",
    ),
}
FILTERS = {
    "min_win": "win",
    "min_trades": "trades",
    "min_sharpe": "sharpe",
    "max_dd": "dd",
    "min_mc": "mc",
    "min_oos": "oos_return_pct",
    "max_recovery": "recovery_sessions",
    "max_abs_correlation": "abs_correlation",
}
BUILTINS = [
    {
        "id": k,
        "label": v[0],
        "description": v[1],
        "metric": k,
        "direction": "asc"
        if k
        in (
            "dd",
            "joint",
            "day_dd",
            "loss",
            "dd95",
            "recovery_sessions",
            "correlation",
            "abs_correlation",
        )
        else "desc",
        "version": 1,
    }
    for k, v in DEFINITIONS.items()
]
TIES = "Remaining ties use higher Monte Carlo score, win rate and net profit, then lower drawdown and ascending variant ID. Missing values sort last."


def methods_from_note(items):
    if not isinstance(items, list) or len(items) > 20:
        raise ValueError("Expected at most 20 ranking methods")
    seen = set()
    for m in items:
        if (
            not isinstance(m, dict)
            or set(m) - {"id", "label", "description", "metric", "direction", "version", "filters"}
            or not all(
                isinstance(m.get(k), str) and m[k].strip() and len(m[k]) <= n
                for k, n in (("id", 60), ("label", 96), ("description", 800), ("metric", 24))
            )
            or not re.fullmatch(r"[a-z][a-z0-9_-]*", m["id"])
            or m["id"] in DEFINITIONS
            or m["id"] in seen
            or m["metric"] not in DEFINITIONS
            or m.get("direction") not in ("asc", "desc")
            or type(m.get("version")) is not int
            or not 1 <= m["version"] <= 100000
        ):
            raise ValueError("Invalid or reserved leaderboard method")
        seen.add(m["id"])
        spec = m.get("filters", {})
        if not isinstance(spec, dict) or any(
            k not in FILTERS or type(v) not in (int, float) or not math.isfinite(v)
            for k, v in spec.items()
        ):
            raise ValueError("Invalid leaderboard thresholds")
    return items


def registry(custom):
    versions = {}
    for m in custom:
        key = m["id"], m["version"]
        if versions.setdefault(key, m) != m:
            raise ValueError(f"Conflicting method version for {key[0]}")
    return [*BUILTINS, *{k: versions[(k, v)] for k, v in sorted(versions)}.values()]


def prepare(rows):
    both = []
    for row in rows:
        if row.get("dd") and row.get("net") is not None and row["dd"] > 0:
            ratio = row["net"] / row["dd"]
            if math.isfinite(ratio):
                row["profit_dd"] = ratio
        if row.get("sharpe") is not None and row.get("mc") is not None:
            both.append(row)
    for metric in ("sharpe", "mc"):
        ordered = sorted((r[metric] for r in both), reverse=True)
        ranks = {v: i + 1 for i, v in reversed(list(enumerate(ordered)))}
        for r in both:
            r[metric + "_rank"] = ranks[r[metric]]
    for r in both:
        a, b = r["sharpe_rank"], r["mc_rank"]
        r.update(joint=max(a, b), sum_rank=a + b)


def sort_key(method):
    metric = method["metric"]
    sign = 1 if method["direction"] == "asc" else -1

    def key(r):
        return (
            sign * r[metric],
            r.get("sum_rank", 0) if metric == "joint" else 0,
            -r["mc"] if r.get("mc") is not None else math.inf,
            -r["win"] if r.get("win") is not None else math.inf,
            -r["net"] if r.get("net") is not None else math.inf,
            r["dd"] if r.get("dd") is not None else math.inf,
            r["id"],
        )

    return key


def eligible(rows, method, query="", filters=None):
    terms = query.lower().split()
    limits = {**method.get("filters", {}), **(filters or {})}
    if any(not math.isfinite(v) for v in limits.values()):
        raise ValueError("Thresholds must be finite")
    for row in rows:
        if row.get(method["metric"]) is None:
            continue
        if terms:
            text = " ".join(row[k] for k in ("name", "id", "file")).lower()
            if not all(t in text for t in terms):
                continue
        if all(
            (v := row.get(FILTERS[k])) is not None
            and (v <= limit if k.startswith("max_") else v >= limit)
            for k, limit in limits.items()
        ):
            yield row

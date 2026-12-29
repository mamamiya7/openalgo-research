"""Read-only options tear sheets and exports from completed replay evidence."""

import csv
import io
import math
from collections import defaultdict
from datetime import datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

CHARGE_LABELS = {
    "brokerage": "Brokerage",
    "stt": "STT",
    "exchange_charges": "Exchange charges",
    "sebi_charges": "SEBI charges",
    "stamp_duty": "Stamp duty",
    "gst": "GST",
}


def _result(run):
    result = run.get("result")
    if not isinstance(result, dict) or not isinstance(result.get("summary"), dict):
        raise ValueError("Open a completed options backtest to view its tear sheet.")
    return result


def _number(value):
    if isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value):
        return value
    return None


def _timestamp(value):
    value = _number(value)
    if value is not None and 0 <= value <= 253402214399:
        return datetime.fromtimestamp(value, IST)
    return None


def _group(label, pnl):
    return {
        "label": label,
        "trades": len(pnl),
        "wins": sum(value > 0 for value in pnl),
        "net_pnl": round(math.fsum(pnl), 2),
    }


def _trade_stats(trades):
    returns = []
    sides, reasons = defaultdict(list), defaultdict(list)
    for trade in trades:
        pnl = _number(trade.get("net_pnl"))
        if pnl is not None:
            returns.append(pnl)
            sides[trade.get("side") or "Unknown"].append(pnl)
            reasons[trade.get("exit_reason") or "unknown"].append(pnl)
    wins = [pnl for pnl in returns if pnl > 0]
    losses = [pnl for pnl in returns if pnl < 0]
    profit = math.fsum(wins)
    loss = math.fsum(losses)
    return {
        "sample": len(returns),
        "wins": len(wins),
        "losses": len(losses),
        "breakeven": len(returns) - len(wins) - len(losses),
        "win_rate_pct": 100 * len(wins) / len(returns) if returns else None,
        "profit_factor": abs(profit / loss) if loss else None,
        "average_win": round(profit / len(wins), 2) if wins else None,
        "average_loss": round(loss / len(losses), 2) if losses else None,
        "average_trade": round(math.fsum(returns) / len(returns), 2) if returns else None,
        "best_trade": max(returns, default=None),
        "worst_trade": min(returns, default=None),
        "by_side": [_group(side, pnl) for side, pnl in sorted(sides.items())],
        "by_exit": [_group(reason, pnl) for reason, pnl in sorted(reasons.items())],
    }


def _account_curve(equity, starting_cash):
    marks = []
    sessions = {}
    peak = starting_cash
    for point in equity:
        value = _number(point.get("equity"))
        when = _timestamp(point.get("time"))
        if value is None or when is None:
            continue
        peak = max(peak, value) if peak is not None else value
        drawdown = value - peak
        stale = point.get("stale_mark") is True
        marks.append(
            {
                "time": int(when.timestamp()),
                "equity": value,
                "drawdown": round(drawdown, 2),
                "drawdown_pct": 100 * drawdown / peak if peak > 0 else None,
                "stale": stale,
            }
        )
        sessions[when.date()] = (value, stale)
    return marks, sessions


def _week(day):
    return day - timedelta(days=day.weekday())


def _chart_points(marks):
    """Cap report size while keeping the first and last mark and intraday extremes."""
    if len(marks) <= 600:
        return marks
    step = math.ceil(len(marks) / 150)
    selected = {0, len(marks) - 1}
    for start in range(0, len(marks), step):
        indices = range(start, min(start + step, len(marks)))
        selected.add(min(indices, key=lambda index: marks[index]["equity"]))
        selected.add(max(indices, key=lambda index: marks[index]["equity"]))
        selected.add(min(indices, key=lambda index: marks[index]["drawdown"]))
        selected.add(min(indices, key=lambda index: marks[index]["drawdown_pct"] or 0))
    return [marks[index] for index in sorted(selected)]


def _weeks(sessions, trades, starting_cash):
    daily = defaultdict(list)
    realized = defaultdict(list)
    for day, mark in sessions.items():
        daily[_week(day)].append((day, mark))
    for trade in trades:
        when = _timestamp(trade.get("exit_time"))
        pnl = _number(trade.get("net_pnl"))
        if when is not None and pnl is not None:
            realized[_week(when.date())].append(pnl)
    rows = []
    opening = starting_cash
    for week in sorted(daily.keys() | realized.keys()):
        marks = sorted(daily.get(week, []))
        final, stale = marks[-1][1] if marks else (None, False)
        reliable_close = final if not stale else None
        closed = realized.get(week, [])
        rows.append(
            {
                "week_start": week.isoformat(),
                "sessions": len(marks),
                "trades": len(closed),
                "realized_pnl": round(math.fsum(closed), 2),
                "equity_change": round(reliable_close - opening, 2)
                if reliable_close is not None and opening is not None
                else None,
            }
        )
        opening = reliable_close
    return rows


def build_options_tear_sheet(run):
    """Derive display metrics without changing prices, fill evidence or run storage."""
    result = _result(run)
    summary = result["summary"]
    coverage = result.get("coverage") or {}
    assumptions = result.get("assumptions")
    assumptions = assumptions if isinstance(assumptions, dict) else {}
    trades = result.get("trades", [])
    starting_cash = _number(summary.get("starting_cash"))
    marked_pnl = _number(summary.get("marked_pnl"))
    marks, sessions = _account_curve(result.get("equity", []), starting_cash)
    stale_at_end = bool(marks and marks[-1]["stale"])
    charge_detail = summary.get("charge_breakdown")
    breakdown = charge_detail if isinstance(charge_detail, dict) else {}
    entry_dates = sorted(
        {item["date"] for item in result.get("selections", []) if item.get("date")}
    )
    return {
        "run_id": run["id"],
        "name": run["name"],
        "period_start": run.get("start_date") or next(iter(entry_dates), None),
        "period_end": run.get("end_date") or next(reversed(entry_dates), None),
        "data_digest": run.get("data_digest"),
        "quality": {
            "sampled_strikes": coverage.get("mode") == "sample"
            or run.get("coverage_mode") == "sample",
            "price_basis": coverage.get("price_basis") or assumptions.get("price_basis"),
            "execution_basis": assumptions.get("price_basis"),
            "gap_count": len(result.get("gaps", [])),
            "stale_at_end": stale_at_end,
            "sessions": len(sessions),
        },
        "account": {
            "starting_cash": starting_cash,
            "funding_basis": assumptions.get("capital_model"),
            "peak_cash_required": _number(summary.get("peak_cash_required")),
            "ending_cash": _number(summary.get("ending_cash")),
            "marked_equity": _number(summary.get("marked_equity")),
            "marked_pnl": marked_pnl,
            "marked_return_pct": 100 * marked_pnl / starting_cash
            if marked_pnl is not None
            and starting_cash
            and starting_cash > 0
            and marks
            and not stale_at_end
            else None,
            "realized_gross_pnl": _number(summary.get("gross_pnl")),
            "realized_net_pnl": _number(summary.get("net_pnl")),
            "open_positions": summary.get("open_trades"),
            "max_drawdown": _number(summary.get("max_drawdown")),
            "max_drawdown_pct": min(
                (point["drawdown_pct"] for point in marks if point["drawdown_pct"] is not None),
                default=None,
            ),
        },
        "trade_stats": _trade_stats(trades),
        "costs": {
            "charges": _number(summary.get("charges")),
            "realized_charges": _number(summary.get("realized_charges")),
            "open_position_charges": _number(summary.get("open_position_charges")),
            "slippage_cost": _number(summary.get("slippage_cost")),
            "tick_rounding_cost": _number(summary.get("tick_rounding_cost")),
            "total_price_impact": _number(summary.get("total_price_impact")),
            "breakdown": {label: _number(breakdown.get(label)) for label in CHARGE_LABELS},
        },
        "weekly": _weeks(sessions, trades, starting_cash),
        "curve": _chart_points(marks),
    }


def _result_csv_row(trade):
    entry = trade.get("entry_fill") or {}
    exit_fill = trade.get("exit_fill") or {}
    row = {
        key: trade.get(key)
        for key in (
            "id",
            "symbol",
            "side",
            "expiry",
            "quantity",
            "exit_reason",
            "gross_pnl",
            "charges",
            "net_pnl",
        )
    }
    for side, fill in (("entry", entry), ("exit", exit_fill)):
        when = _timestamp(trade.get(f"{side}_time"))
        row.update(
            {
                f"{side}_time_ist": when.isoformat() if when else None,
                f"{side}_price": trade.get(f"{side}_price"),
                f"{side}_reference": fill.get("reference_price"),
                f"{side}_basis": fill.get("basis"),
                f"{side}_slippage": fill.get("slippage_cost"),
                f"{side}_tick_rounding": fill.get("tick_rounding_cost"),
            }
        )
        charges = fill.get("charges") or {}
        row.update({f"{side}_{key}": charges.get(key) for key in CHARGE_LABELS})
    return row


def _safe_csv_cell(value):
    if isinstance(value, str) and value.lstrip()[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def options_trades_csv(run):
    """Export the closed-trade ledger, with saved details when available."""
    result = _result(run)
    fields = list(_result_csv_row({}))
    with io.StringIO(newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for trade in result.get("trades", []):
            row = _result_csv_row(trade)
            writer.writerow({key: _safe_csv_cell(value) for key, value in row.items()})
        return output.getvalue()


def _money(value):
    return f"₹{value:,.2f}" if _number(value) is not None else "—"


def _ratio(value, suffix=""):
    return f"{value:.2f}{suffix}" if _number(value) is not None else "—"


def _table(title, headings, rows):
    head = "".join(f'<th scope="col">{escape(str(heading))}</th>' for heading in headings)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>" for row in rows
    )
    if not body:
        body = f'<tr><td colspan="{len(headings)}">No saved observations.</td></tr>'
    return f"<section><h2>{escape(title)}</h2><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section>"


def _curve_svg(title, curve, field):
    points = [(row["time"], row[field]) for row in curve if row[field] is not None]
    if len(points) < 2:
        return ""
    first = points[0][0]
    elapsed = max(1, points[-1][0] - first)
    low = min(value for _, value in points)
    high = max(value for _, value in points)
    span = high - low or 1
    interval = max(1, math.ceil(len(points) / 160))
    coords = []
    for offset in range(0, len(points), interval):
        subset = points[offset : offset + interval]
        ends = {
            subset[0],
            subset[-1],
            min(subset, key=lambda pair: pair[1]),
            max(subset, key=lambda pair: pair[1]),
        }
        coords.extend(
            f"{8 + 624 * (when - first) / elapsed:.2f},{8 + 124 * (high - value) / span:.2f}"
            for when, value in sorted(ends)
        )
    return (
        f"<figure><figcaption>{escape(title)}</figcaption>"
        f'<svg role="img" aria-label="{escape(title)}" viewBox="0 0 640 140">'
        f'<polyline fill="none" stroke="currentColor" stroke-width="2" points="{" ".join(coords)}"/>'
        "</svg></figure>"
    )


def options_tear_sheet_html(run):
    """Build a standalone, print-friendly export of the same saved tear sheet."""
    report = build_options_tear_sheet(run)
    account, stats, costs, quality = (
        report["account"],
        report["trade_stats"],
        report["costs"],
        report["quality"],
    )
    account_rows = [
        ("Realized net P&L", _money(account["realized_net_pnl"])),
        ("Realized gross P&L", _money(account["realized_gross_pnl"])),
        ("Marked equity", _money(account["marked_equity"])),
        ("Marked P&L", _money(account["marked_pnl"])),
        ("Marked return over starting cash", _ratio(account["marked_return_pct"], "%")),
        ("Maximum drawdown", _money(account["max_drawdown"])),
        ("Maximum drawdown %", _ratio(account["max_drawdown_pct"], "%")),
        ("Starting cash", _money(account["starting_cash"])),
        ("Funding basis", str(account["funding_basis"] or "Unrecorded").replace("_", " ")),
        ("Ending cash", _money(account["ending_cash"])),
        ("Peak cash required", _money(account["peak_cash_required"])),
        ("Positions open at end", account["open_positions"]),
    ]
    stat_rows = [
        ("Trades with net P&L", stats["sample"]),
        (
            "Wins / losses / break-even",
            f"{stats['wins']} / {stats['losses']} / {stats['breakeven']}",
        ),
        ("Win rate", _ratio(stats["win_rate_pct"], "%")),
        ("Profit factor", _ratio(stats["profit_factor"])),
        ("Average win", _money(stats["average_win"])),
        ("Average loss", _money(stats["average_loss"])),
        ("Average trade", _money(stats["average_trade"])),
        ("Best trade", _money(stats["best_trade"])),
        ("Worst trade", _money(stats["worst_trade"])),
    ]
    cost_rows = [
        ("Charges on all fills", _money(costs["charges"])),
        ("Charges on closed trades", _money(costs["realized_charges"])),
        ("Charges paid on open positions", _money(costs["open_position_charges"])),
        ("Slippage", _money(costs["slippage_cost"])),
        ("Tick rounding", _money(costs["tick_rounding_cost"])),
        ("Total price impact already reflected in fills", _money(costs["total_price_impact"])),
        *((label, _money(costs["breakdown"][key])) for key, label in CHARGE_LABELS.items()),
    ]
    groups = ("Group", "Trades", "Wins", "Net P&L")
    side_rows, exit_rows = (
        [
            (row["label"].replace("_", " "), row["trades"], row["wins"], _money(row["net_pnl"]))
            for row in stats[key]
        ]
        for key in ("by_side", "by_exit")
    )
    week_rows = [
        (
            row["week_start"],
            row["sessions"],
            row["trades"],
            _money(row["realized_pnl"]),
            _money(row["equity_change"]),
        )
        for row in report["weekly"]
    ]
    result = _result(run)
    trade_rows = [
        (
            trade.get("symbol") or "—",
            trade.get("side") or "—",
            trade.get("quantity") or "—",
            row["entry_time_ist"] or "—",
            _money(row["entry_price"]),
            row["exit_time_ist"] or "—",
            _money(row["exit_price"]),
            _money(row["charges"]),
            _money(row["net_pnl"]),
        )
        for trade in result.get("trades", [])
        for row in [_result_csv_row(trade)]
    ]
    open_rows = [
        (
            trade.get("symbol") or "—",
            trade.get("side") or "—",
            trade.get("quantity") or "—",
            _money(trade.get("entry_price")),
            _money(trade.get("last_observed_open")),
        )
        for trade in result.get("open_positions", [])
    ]
    price_basis = (quality["price_basis"] or "Unrecorded").replace("_", " ")
    evidence_rows = [
        ("Entry period", f"{report['period_start'] or '—'} to {report['period_end'] or '—'}"),
        ("Sessions with equity marks", quality["sessions"]),
        ("Option strikes", "Sampled" if quality["sampled_strikes"] else "See saved coverage"),
        ("Price basis", price_basis),
        (
            "Execution price basis",
            str(quality["execution_basis"] or "Unrecorded").replace("_", " "),
        ),
        ("Recorded data gaps", quality["gap_count"]),
        (
            "Ending mark stale",
            "Yes" if quality["stale_at_end"] else "No stale ending mark recorded",
        ),
        ("Run ID", report["run_id"]),
        ("Data snapshot", report["data_digest"] or "Unrecorded"),
    ]
    assumptions = result.get("assumptions", [])
    setting_rows = []
    if isinstance(assumptions, dict):
        for key, value in assumptions.items():
            if key == "settings" and isinstance(value, dict):
                for setting, saved_value in value.items():
                    if setting == "inputs" and isinstance(saved_value, dict):
                        setting_rows.extend((str(name), item) for name, item in saved_value.items())
                    else:
                        setting_rows.append((setting.replace("_", " "), saved_value))
            else:
                setting_rows.append((key.replace("_", " "), value))
    elif isinstance(assumptions, list):
        setting_rows.extend(("Assumption", value) for value in assumptions)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        f"<title>{escape(report['name'])} · Options tear sheet</title>"
        "<style>body{font:14px system-ui;max-width:72rem;margin:2rem auto;padding:0 1rem;color:#182035}"
        "section{overflow-x:auto;margin-block:1.5rem}table{width:100%;border-collapse:collapse}"
        "td,th{padding:.5rem;text-align:left;border-bottom:1px solid #d8dee9;overflow-wrap:anywhere}"
        "figure{margin:1rem 0}svg{color:#205ad0;width:100%;max-height:220px;background:#f2f6fd}"
        "@media print{tr,figure{break-inside:avoid}body{margin:0}}</style></head><body>"
        f"<h1>{escape(report['name'])}</h1><p>Options tear sheet · Saved simulation evidence</p>"
        "<p>Statistics describe this saved run. Annualized statistics are excluded. "
        "Out-of-sample validation requires a separate test period.</p>"
        + _table("Data and evidence", ("Field", "Value"), evidence_rows)
        + _table("Saved execution settings", ("Field", "Value"), setting_rows)
        + _table("Performance and capital", ("Metric", "Value"), account_rows)
        + _curve_svg("Equity curve", report["curve"], "equity")
        + _curve_svg("Drawdown from equity peak", report["curve"], "drawdown_pct")
        + _table("Trade statistics", ("Metric", "Value"), stat_rows)
        + _table("Execution costs", ("Metric", "Value"), cost_rows)
        + _table(
            "Weekly results",
            ("Week starting", "Sessions", "Closed trades", "Realized P&L", "Equity change"),
            week_rows,
        )
        + _table("Calls and puts", groups, side_rows)
        + _table("Exit reasons", groups, exit_rows)
        + (
            _table("Open positions", ("Contract", "Side", "Units", "Buy", "Last mark"), open_rows)
            if open_rows
            else ""
        )
        + _table(
            "Closed trades",
            (
                "Contract",
                "Side",
                "Units",
                "Entry (IST)",
                "Buy",
                "Exit (IST)",
                "Sell",
                "Charges",
                "Net P&L",
            ),
            trade_rows,
        )
        + "</body></html>"
    )

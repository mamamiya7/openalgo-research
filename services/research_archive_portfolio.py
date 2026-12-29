"""Retain the previously ephemeral Portfolio Backtester response exactly once per run."""

from __future__ import annotations

import time
import zlib
from uuid import uuid4

from database.research_db import ResearchArchivePayload as Payload
from services.research_archive_files import MAX_FILE, _make_entry, canonical, digest


def _table(metrics):
    if not isinstance(metrics, dict):
        return []
    result = []
    for name, value in metrics.items():
        if isinstance(value, dict):
            for label, number in value.items():
                if isinstance(number, (float, int)):
                    result.append([f"{name} · {label}", str(number)])
        elif isinstance(value, (int, float, str)):
            result.append([name, str(value)[:240]])
    return [["Original measure", "Saved value"], *result[:49]] if result else []


def portfolio_bytes(db, owner, meta):
    payload = db.get(Payload, meta["payload"])
    if not payload or payload.owner != owner:
        raise LookupError("Portfolio receipt not found")
    decoder = zlib.decompressobj()
    raw = decoder.decompress(payload.payload, MAX_FILE + 1)
    if not decoder.eof or len(raw) != meta["size"] or digest(raw) != meta["sha256"]:
        raise LookupError("Portfolio evidence has changed")
    return raw


def _scenarios(sweep):
    rows = sweep.get("variants", []) if isinstance(sweep, dict) else sweep
    columns = ["label", "total_return", "cagr", "max_drawdown", "turnover", "rebalances"]
    if not isinstance(rows, list) or not rows:
        return []
    return [columns, *[[str(row.get(c, "")) for c in columns] for row in rows[:49]]]


def retain(store, owner, inputs, result, *, success=True, prior=None):
    """Only accept the validated PortfolioBacktestSchema body after key removal."""
    if not isinstance(owner, str) or not owner:
        raise ValueError("Missing portfolio owner")
    settings = {
        k: inputs[k]
        for k in (
            "holdings",
            "start_date",
            "end_date",
            "benchmark",
            "benchmark_exchange",
            "rebalance",
            "drift_band",
            "cost_model",
            "brokerage_pct",
            "cost_exchange",
            "charges",
            "gst_rate",
            "cost_bps",
            "slippage",
            "initial_capital",
            "risk_free_rate",
            "source",
        )
        if k in inputs
    }
    receipt = {"version": 1, "inputs": settings, "result": result if success else None}
    raw = canonical(receipt).encode()
    if len(raw) > MAX_FILE:
        raise ValueError("Portfolio receipt exceeds the archive limit")
    uid, now = uuid4().hex, time.time()
    symbols = ", ".join(row["symbol"] for row in settings["holdings"])
    dates = f"{settings['start_date']} – {settings['end_date']}"
    status = "Completed" if success else "Failed"
    views = {
        "backtest": (
            "Portfolio",
            result.get("metrics"),
            status,
            "The receipt contains the submitted settings and the saved output. "
            "The original price feed is not frozen in this receipt."
            if success
            else "Calculation failed. No completed result was recorded.",
        )
    }
    mc = result.get("monte_carlo")
    if success and isinstance(mc, dict):
        views["monte_carlo"] = (
            "Monte Carlo",
            mc,
            status if mc.get("paths") else "Insufficient history",
            mc.get("note")
            or f"Return block bootstrap · {mc.get('paths')} paths · "
            f"{mc.get('block')} sessions per block · seed {mc.get('seed')}.",
        )
    if success and result.get("rebalancing_sweep"):
        views["what_if"] = (
            "Rebalancing scenarios",
            None,
            status,
            "Alternative rebalancing policies using the same portfolio and window.",
        )
    keys = {k: f"portfolio:{uid}:{k}" for k in views}
    common = {"payload": uid, "size": len(raw), "sha256": digest(raw)}
    entries = []
    for kind, (title, metrics, state, summary) in views.items():
        record = {
            "key": keys[kind],
            "kind": kind,
            "family": "Portfolio Backtester",
            "title": f"{title} · {symbols}"[:240],
            "status": state,
            "scope": dates,
            "summary": summary[:3000],
            "keywords": symbols,
        }
        table = _scenarios(result["rebalancing_sweep"]) if kind == "what_if" else _table(metrics)
        detail = {
            **common,
            "table": table,
            "prior": prior or {},
            "basis": f"Initial capital {settings.get('initial_capital')} · "
            f"cost model {settings.get('cost_model')} · "
            f"rebalancing {settings.get('rebalance')}. Values use source units.",
            "related": [v for k, v in keys.items() if k != kind],
        }
        entries.append(_make_entry(owner, "portfolio", record, detail, now))
    with store.sessions.begin() as db:
        db.add(Payload(id=uid, owner=owner, payload=zlib.compress(raw, level=3)))
        db.add_all(entries)
    return "portfolio_" + entries[0].id

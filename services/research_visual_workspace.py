"""Private visual research snapshots. Matching runs outside the web process."""

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import numpy as np
from sqlalchemy import func, select

from database.research_db import VisualPatternRun
from services.research_historify import IST
from services.research_visual_patterns import SCREENSHOT_RULES, validate_w_filter
from utils.real_threading import Lock

_GATE = Lock()
_MAX_ROWS = 1_000_000
_WORKER = Path(__file__).resolve().parents[1] / "tools" / "research_visual_worker.py"
_PATTERNS = {
    "inverse-head-shoulders",
    "head-shoulders",
    "double-bottom",
    "double-top",
    "breakout-retest",
    "cup-handle",
    "custom",
    "screenshot",
    *SCREENSHOT_RULES,
}


def _series():
    from database import historify_db

    if not Path(historify_db.get_db_path()).is_file():
        return []
    with historify_db.get_connection() as conn:
        if not conn.execute(
            "SELECT 1 FROM information_schema.tables WHERE table_name='market_data'"
        ).fetchone():
            return []
        rows = conn.execute(
            """SELECT exchange, symbol, min(timestamp), max(timestamp)
            FROM market_data WHERE interval='1m'
            AND exchange IN ('NSE_INDEX','BSE_INDEX','NSE','BSE')
            GROUP BY exchange,symbol
            ORDER BY CASE WHEN exchange IN ('NSE_INDEX','BSE_INDEX') THEN 0 ELSE 1 END,
            exchange DESC, symbol LIMIT 5000"""
        ).fetchall()

    def day(ts):
        return datetime.fromtimestamp(ts, IST).date().isoformat()

    return [{"exchange": e, "symbol": s, "first": day(a), "last": day(b)} for e, s, a, b in rows]


def overview(store, owner):
    with store.sessions() as db:
        rows = db.execute(
            select(VisualPatternRun.id, VisualPatternRun.label, VisualPatternRun.created_at)
            .where(VisualPatternRun.owner == owner)
            .order_by(VisualPatternRun.created_at.desc())
            .limit(50)
        ).all()
    return {
        "series": _series(),
        "recent": [dict(row._mapping) for row in rows],
        "source": "Historify",
    }


def history(store, owner, *, before=""):
    """Page saved summaries without opening Historify or materialising replay arrays."""
    run = VisualPatternRun
    page_size = 100
    fields = ("version", "input_sha256", "source")
    settings = ("exchange", "symbol", "first", "last", "interval", "horizon", "pattern", "mode")
    metrics = ("mode", "count", "up_pct", "mean_pct", "median_pct", "baseline_pct")
    modes = ("", "candle", "hybrid")
    paths = [f"$.{key}" for key in fields] + [f"$.query.{key}" for key in settings]
    for mode in modes:
        prefix = f"$.results.alternatives.{mode}" if mode else "$.results"
        paths.extend(f"{prefix}.{key}" for key in metrics)
    query = select(run.id, run.label, run.created_at, func.json_extract(run.result, *paths)).where(
        run.owner == owner
    )
    with store.sessions() as db:
        if before:
            if not isinstance(before, str) or len(before) > 64:
                raise ValueError("Invalid pattern history cursor")
            stamp = db.scalar(select(run.created_at).where(run.owner == owner, run.id == before))
            if stamp is None:
                raise ValueError("Invalid pattern history cursor")
            query = query.where(
                (run.created_at < stamp) | ((run.created_at == stamp) & (run.id < before))
            )
        rows = db.execute(
            query.order_by(run.created_at.desc(), run.id.desc()).limit(page_size + 1)
        ).all()
    items = []
    for identifier, label, created, summary in rows[:page_size]:
        values = iter(json.loads(summary))
        item = {name: next(values) for name in fields}
        params = {name: next(values) for name in settings}
        outcomes = []
        for mode in modes:
            outcome = {name: next(values) for name in metrics}
            if mode and outcome["count"] is None:
                continue
            # Older searches predate explicit recognition modes. Match the replay editor.
            if not outcome["mode"]:
                default = "candle" if params["pattern"] == "inverse-head-shoulders" else "line"
                saved = params["mode"]
                outcome["mode"] = mode or ("line" if saved == "compare" else saved or default)
            outcomes.append(outcome)
        items.append(
            dict(
                item,
                id=identifier,
                label=label,
                created_at=created,
                query=params,
                outcomes=outcomes,
            )
        )
    return {"items": items, "next": items[-1]["id"] if len(rows) > page_size else None}


def reopen(store, owner, run_id):
    with store.sessions() as db:
        data = db.scalar(
            select(VisualPatternRun.result).where(
                VisualPatternRun.owner == owner, VisualPatternRun.id == run_id
            )
        )
    if data is None:
        raise LookupError("No saved pattern study found")
    return json.loads(data)


def _validate(q):
    keys = {
        "symbol",
        "exchange",
        "first",
        "last",
        "pattern",
        "shape",
        "label",
        "window",
        "interval",
        "horizon",
        "threshold",
    }
    if not isinstance(q, dict) or set(q) - {"mode", "w_filter"} != keys:
        raise ValueError("Check the pattern and history settings")
    if "w_filter" in q:
        validate_w_filter(q["pattern"], q["w_filter"])
    if "mode" in q and q["mode"] not in ("line", "candle", "hybrid", "compare"):
        raise ValueError("Choose a supported recognition mode")
    for k in ["symbol", "exchange", "first", "last", "pattern", "label"]:
        if not isinstance(q[k], str) or not 1 <= len(q[k].strip()) <= 80 or not q[k].isprintable():
            raise ValueError(f"Check {k}")
    if (
        q["exchange"] not in {"NSE_INDEX", "BSE_INDEX", "NSE", "BSE"}
        or q["pattern"] not in _PATTERNS
    ):
        raise ValueError("Choose a supported market and pattern")
    for k, low, high in [
        ("interval", 1, 75),
        ("window", 4, 180),
        ("horizon", 1, 120),
        ("threshold", 0, 100),
    ]:
        if type(q[k]) is not int or not low <= q[k] <= high:
            raise ValueError(f"Choose {k} between {low} and {high}")
    if (q["horizon"] + (13 if q["pattern"] == "inverse-head-shoulders" else q["window"])) * q[
        "interval"
    ] > 375:
        raise ValueError("Choose fewer candles to fit one market session")
    a = q["shape"]
    if (
        not isinstance(a, list)
        or not 2 <= len(a) <= 512
        or any(type(x) not in (float, int) or not 0 <= x <= 1 or not math.isfinite(x) for x in a)
        or max(a) == min(a)
    ):
        raise ValueError("Provide a non-flat normalised shape")
    try:
        first, last = (date.fromisoformat(q[k]) for k in ("first", "last"))
        if first > last or (last - first).days > 3652 or first.year < 1970 or last.year > 2100:
            raise ValueError
    except ValueError:
        raise ValueError("Choose an ordered date range of at most ten years") from None
    return [
        int(datetime.combine(d, datetime.min.time(), IST).timestamp())
        for d in (first, last + timedelta(days=1))
    ]


def _read(q, bounds):
    from database import historify_db

    if not Path(historify_db.get_db_path()).is_file():
        raise ValueError("Import one-minute candles in Historify first")
    with historify_db.get_connection() as conn:
        df = conn.execute(
            """SELECT timestamp,open,high,low,close FROM market_data
            WHERE interval='1m' AND exchange=? AND symbol=? AND timestamp>=? AND timestamp<?
            ORDER BY timestamp LIMIT ?""",
            [q["exchange"], q["symbol"], *bounds, _MAX_ROWS + 1],
        ).fetchdf()
    if df.empty:
        raise ValueError("No one-minute candles in that range. Check Historify coverage.")
    if len(df) > _MAX_ROWS:
        raise ValueError("Narrow the date range to at most one million candles")
    return np.ascontiguousarray(df.to_numpy(dtype="<f8"))


def _calculate(root, q, values):
    with tempfile.TemporaryDirectory(dir=root, prefix="visual-") as folder:
        work = Path(folder)
        np.save(work / "prices.npy", values, allow_pickle=False)
        (work / "query.json").write_text(json.dumps(q), encoding="utf8")
        env = {
            k: os.environ[k]
            for k in ("SYSTEMROOT", "PATH", "WINDIR", "TEMP", "TMP", "LANG", "HOME", "USERPROFILE")
            if k in os.environ
        }
        env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
        try:
            with (work / "worker.log").open("wb") as log:
                proc = subprocess.run(
                    [sys.executable, "-I", "-B", str(_WORKER)],
                    cwd=work,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=log,
                    timeout=45,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    check=False,
                )
        except subprocess.TimeoutExpired:
            raise ValueError("Search exceeded 45 seconds. Shorten the date range.") from None
        result = work / "result.json"
        if proc.returncode or not result.exists() or result.stat().st_size > 10_000_000:
            raise ValueError("The pattern worker failed. Check the research installation.")
        data = json.loads(result.read_text(encoding="utf8"))
        if "error" in data:
            raise ValueError(data["error"])
        return data


def run(store, owner, q):
    bounds = _validate(q)
    if not _GATE.acquire(blocking=False):
        raise ValueError("A visual search is already running. Try again shortly.")
    try:
        values = _read(q, bounds)
        results = _calculate(store.root, q, values)
        run_id = uuid4().hex
        label = f"{q['symbol']} · {q['interval']}m · {q['label']}"[:160]
        if settings := q.get("w_filter"):
            label = (
                f"{label[:110]} · ±{settings['angle_tolerance']}° · Depth ≥{settings['min_depth']}%"
            )
        if "mode" in q:
            label = f"{label[:140]} · {q['mode'].title()}"
        data = {
            "id": run_id,
            "query": q,
            "results": results,
            "created_at": time.time(),
            "label": label,
            "source": "Historify",
            "rows": len(values),
            "input_sha256": hashlib.sha256(values).hexdigest(),
            "version": 5,
        }
        with store.sessions.begin() as db:
            db.add(
                VisualPatternRun(
                    id=run_id,
                    owner=owner,
                    label=label,
                    created_at=data["created_at"],
                    result=json.dumps(data, allow_nan=False, separators=(",", ":")),
                )
            )
        return data
    finally:
        _GATE.release()

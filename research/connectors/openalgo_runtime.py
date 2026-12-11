"""Credential-free SDK overlay in a bounded, reaped local worker process."""

import os
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from importlib import metadata
from pathlib import Path

from research.connectors.openalgo_portfolio import TESTED_VERSION, validate
from tools.research_engine_worker import clean_environment, read_json, write_json

ROOT = Path(__file__).resolve().parents[2]
MAX_BYTES = 128 * 1024 * 1024
MAX_SECONDS = 1800
PROBE_SECONDS = 10
PROBE_CACHE_SECONDS = 60
MIN_RESAMPLING_TRADES = 30
MAX_RESAMPLING_TRADES = 2000
RESAMPLING_PATHS = 200


def sdk_path():
    return ROOT / "research_data" / f"openalgo-backtest-sdk-{TESTED_VERSION}"


@lru_cache(maxsize=1)
def _native_load_error(_files, _time_slot):
    # Cache a single load check, refreshed on a file change or after one minute.
    # The probe uses the same offline worker as an account, without a simulation.
    try:
        _run({"operation": "probe"}, timeout=PROBE_SECONDS)
    except (OSError, ValueError) as exc:
        return f"OpenAlgo SDK {TESTED_VERSION} cannot load: {exc}"
    return None


def status():
    installed = None
    path = sdk_path()
    try:
        distributions = metadata.distributions(path=[str(path)])
        installed = next(
            (d.version for d in distributions if d.metadata["Name"] == "openalgo"), None
        )
    except (OSError, ValueError):
        pass
    reason = "Install the optional OpenAlgo backtest SDK with tools/install_openalgo_backtest.py"
    if installed == TESTED_VERSION:
        package = path / "openalgo"
        entry = package / "backtest/run.py"
        native_files = sorted(
            file for file in (*package.glob("_oaindicators*.pyd"), *package.glob("_oaindicators*.so"))
            if file.is_file()
        )
        if native_files and entry.is_file():
            try:
                identities = []
                for file in (*native_files, entry):
                    fingerprint = file.stat()
                    identities.append((file, fingerprint.st_mtime_ns, fingerprint.st_size))
            except OSError:
                pass
            else:
                time_slot = int(time.monotonic()) // PROBE_CACHE_SECONDS
                reason = _native_load_error(tuple(identities), time_slot)
    return {
        "available": reason is None,
        "installed_version": installed,
        "tested_version": TESTED_VERSION,
        **({"reason": reason} if reason else {}),
    }


def evaluate(strategies, snapshot, capital, *, progress=None):
    validate(strategies, snapshot, capital)
    state = status()
    if not state["available"]:
        raise ValueError(state["reason"])
    return _run(
        {"strategies": strategies, "snapshot": snapshot, "capital": capital},
        timeout=MAX_SECONDS,
        progress=progress,
    )


def trade_resampling(report, *, check_cancelled=None):
    """Summarize fixed-size closed-trade outcomes without rerunning the account."""
    summary = report.get("summary") or {}
    count = summary.get("closed_trades")
    if type(count) is not int or count < 0:
        return None
    receipt = {"closed_trades": count, "minimum_trades": MIN_RESAMPLING_TRADES}
    if count < MIN_RESAMPLING_TRADES:
        return {**receipt, "status": "insufficient_trades"}
    if count > MAX_RESAMPLING_TRADES or report.get("execution", {}).get("engine") not in (
        "vectorbt",
        "openalgo",
    ):
        return {**receipt, "status": "unsupported_sample"}
    if not status()["available"]:
        return {**receipt, "status": "unavailable"}

    trades = [
        {
            "entry_time": row.get("entry_timestamp") or row.get("entry_date"),
            "exit_time": row.get("exit_timestamp") or row.get("exit_date"),
            "side": "BUY",
            "quantity": row.get("quantity"),
            "entry_price": row.get("entry_price"),
            "exit_price": row.get("exit_price"),
            "net_pnl": row.get("pnl"),
            "costs": row.get("fees"),
        }
        for row in report.get("ledger", [])
        if row.get("status") == "closed"
    ]
    if len(trades) != count:
        return {**receipt, "status": "unsupported_sample"}
    curve = report.get("equity_curve") or []
    if len(curve) < 2:
        return {**receipt, "status": "unsupported_sample"}
    try:
        result = _run(
            {
                "operation": "trade_resampling",
                "trades": trades,
                "capital": summary.get("initial_capital"),
                "start": curve[0].get("date"),
                "end": curve[-1].get("date"),
                "final_equity": curve[-1].get("equity"),
            },
            timeout=15,
            check_cancelled=check_cancelled,
        )
    except (OSError, ValueError):
        return {**receipt, "status": "unavailable"}
    return {**receipt, "status": "measured", "sdk_version": TESTED_VERSION, **result}


def _run(payload, *, timeout, progress=None, check_cancelled=None):
    parent = ROOT / ".agent-native/runtime-jobs"
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="openalgo-", dir=parent) as temp:
        directory = Path(temp)
        write_json(
            directory / "input.json",
            payload,
            MAX_BYTES,
        )
        with (directory / "worker.log").open("wb") as log:
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    str(ROOT / "tools/openalgo_backtest_worker.py"),
                    str(directory),
                ],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                env=clean_environment(),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            began = time.monotonic()
            try:
                while process.poll() is None:
                    if time.monotonic() - began > timeout:
                        raise ValueError(
                            f"OpenAlgo worker exceeded its {timeout}-second runtime bound"
                        )
                    if check_cancelled:
                        check_cancelled()
                    if progress:
                        # Lease renewal/cancellation remains owned by the existing job.
                        progress(0, 1)
                    time.sleep(0.1)
                process.wait()
                output = directory / "output.json"
                if not output.is_file():
                    raise ValueError(
                        "Optional OpenAlgo worker could not finish; check its SDK installation"
                    )
                result = read_json(output, MAX_BYTES)
                if not isinstance(result, dict) or result.get("version") != TESTED_VERSION:
                    raise ValueError("Optional OpenAlgo worker version mismatch")
                if result.get("error"):
                    raise ValueError(str(result["error"])[:2000])
                if process.returncode or not isinstance(result.get("result"), dict):
                    raise ValueError("Invalid optional OpenAlgo calculation result")
                if progress:
                    progress(1, 1)
                return result["result"]
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=10)

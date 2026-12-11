"""Offline optional-engine entry point; no account, app or environment imports."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _probe(version):
    from importlib import metadata

    from openalgo.backtest import calendar

    if metadata.version("openalgo") != version:
        raise ValueError("Optional SDK version mismatch")
    calendar.Calendar(builtin=False)
    return {}


def _resampling(value):
    from importlib import metadata

    import pandas as pd
    from openalgo.backtest import metrics

    from research.connectors.openalgo_runtime import (
        MAX_RESAMPLING_TRADES,
        MIN_RESAMPLING_TRADES,
        RESAMPLING_PATHS,
        TESTED_VERSION,
    )

    if metadata.version("openalgo") != TESTED_VERSION:
        raise ValueError("Optional SDK version mismatch")
    if not MIN_RESAMPLING_TRADES <= len(value["trades"]) <= MAX_RESAMPLING_TRADES:
        raise ValueError("Trade sample outside the diagnostic limit")
    trades = pd.DataFrame(value["trades"])
    trades["gross_pnl"] = trades["net_pnl"] + trades["costs"]
    for field in ("entry_time", "exit_time"):
        trades[field] = pd.to_datetime(trades[field], format="mixed", utc=True)
    equity = pd.Series(
        [value["capital"], value["final_equity"]],
        index=pd.to_datetime([value["start"], value["end"]], utc=True),
    )
    # Only the starting capital, elapsed horizon and closed trades feed this SDK mode.
    performance = metrics.analyse(equity, exchanges="NSE", trades=trades)
    study = metrics.monte_carlo(
        performance, simulations=RESAMPLING_PATHS, seed=42, resample="trades"
    )
    returns = study.runs["final_return"]
    return {
        "simulations": RESAMPLING_PATHS,
        "profitable_paths_pct": round(float((returns > 0).mean()) * 100, 2),
        "return_p05_pct": round(float(returns.quantile(0.05)) * 100, 2),
    }


def main():
    from research.connectors.openalgo_portfolio import TESTED_VERSION, evaluate
    from research.connectors.openalgo_runtime import sdk_path
    from tools.research_engine_worker import read_json, write_json

    sys.path.insert(0, str(sdk_path()))

    def offline(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "subprocess.Popen"}:
            raise RuntimeError("Optional OpenAlgo calculation is saved-data only")

    sys.addaudithook(offline)
    if sys.argv[1:] == ["--probe"]:
        _probe(TESTED_VERSION)
        print(f"OpenAlgo SDK {TESTED_VERSION}: native Rust kernel available; network disabled")
        return 0

    directory = Path(sys.argv[1]).resolve()
    # The worker is private and accepts only the parent's owned scratch boundary.
    parent = (ROOT / ".agent-native/runtime-jobs").resolve()
    if directory.parent != parent or not directory.name.startswith("openalgo-"):
        raise ValueError("Invalid optional-engine scratch directory")
    try:
        # Supplied bars are the only permitted market input. Block all network
        # connections, even if future SDK defaults attempt history or telemetry.
        value = read_json(directory / "input.json")
        if value.get("operation") == "probe":
            result = _probe(TESTED_VERSION)
        elif value.get("operation") == "trade_resampling":
            result = _resampling(value)
        else:
            result = evaluate(value["strategies"], value["snapshot"], value["capital"])
        write_json(directory / "output.json", {"version": TESTED_VERSION, "result": result})
    except Exception as exc:
        write_json(directory / "output.json", {"version": TESTED_VERSION, "error": str(exc)[:2000]})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

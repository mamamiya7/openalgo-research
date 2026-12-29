"""Single visual search. All paths refer to the job's private temporary directory."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.research_visual_patterns import search_patterns


def main():
    q = json.loads(Path("query.json").read_text(encoding="utf8"))
    a = np.load("prices.npy", allow_pickle=False)
    idx = pd.to_datetime(a[:, 0], unit="s", utc=True).tz_convert("Asia/Kolkata")
    frame = pd.DataFrame(a[:, 1:], index=idx, columns=["open", "high", "low", "close"])
    try:
        data = search_patterns(
            frame,
            mode=q.get("mode"),
            w_filter=q.get("w_filter"),
            **{k: q[k] for k in ("pattern", "shape", "interval", "window", "horizon", "threshold")},
        )
    except ValueError as exc:
        data = {"error": str(exc)}
    Path("result.json").write_text(json.dumps(data, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    main()

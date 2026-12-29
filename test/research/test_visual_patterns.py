"""Synthetic offline tests for visual discovery and fixed-horizon follow-through."""

import json

import numpy as np
import pandas as pd
import pytest

from services.research_visual_patterns import recognise_shape, search_patterns


def session(values, day="2025-01-02", interval=9):
    index = pd.date_range(day + " 09:15", periods=375, freq="min", tz="Asia/Kolkata")
    values = np.repeat(values, interval)
    prices = np.pad(values, (0, len(index) - len(values)), mode="edge").astype(float)
    return pd.DataFrame(dict.fromkeys(("open", "high", "low", "close"), prices), index=index)


def scan(frame, **overrides):
    options = {
        "interval": 9,
        "shape": [3, 1, 2, 0],
        "window": 4,
        "horizon": 2,
        "threshold": 100,
        "pattern": "trace",
    }
    return search_patterns(frame, **(options | overrides))


@pytest.mark.parametrize(
    ("pattern", "shape", "pivots"),
    [
        ("w", [100, 65, 37, 10, 5, 13, 15, 8, 0, 2, 23, 37], [4, 6, 8]),
        ("m", [0, 60, 100, 70, 38, 65, 95, 62, 18], [2, 4, 6]),
        ("ihs", [100, 28, 68, 0, 70, 30, 86], [1, 2, 3, 4, 5]),
        ("hs", [0, 72, 32, 100, 30, 70, 14], [1, 2, 3, 4, 5]),
        ("cup", [80, 50, 18, 7, 0, 12, 46, 81, 55, 71, 100], [4, 7, 8]),
        ("retest", [0, 44, 20, 46, 29, 45, 90, 66, 48, 68, 100], [3, 6, 8]),
    ],
)
def test_recognition_and_history_agree_on_exact_trace(pattern, shape, pivots):
    name = "screenshot-" + pattern
    prices = [x / 100 for x in shape]
    [match] = recognise_shape(prices)
    assert match["pattern"] == name and match["pivots"] == pivots
    result = scan(
        session([v + 100 for v in shape] + [250, 230]),
        pattern=name,
        shape=prices,
        window=len(prices),
        mode="compare",
    )
    assert result["examples"][0]["pivots"] == pivots
    assert result["examples"][0]["split"] == len(shape)


def test_incomplete_or_unclear_shape_stays_unnamed():
    for shape in ([1, 0.2, 0, 0.2, 1], [1, 0.1, 0.6, 0, 0.5], [0, 0.1, 0.2, 0.3, 1]):
        assert recognise_shape(shape) == []


def test_w_angles_and_depth_filter_independently_before_outcome():
    shape = [100, 55, 0, 15, 30, 17, 5, 30, 55]
    opts = {"pattern": "screenshot-w", "window": 9, "threshold": 80, "shape": shape}

    def matches(values, angle=0, depth=25, future=220):
        return scan(
            session([500 + 3 * x for x in values] + [200, future]),
            w_filter={"angle_tolerance": angle, "min_depth": depth},
            **opts,
        )

    original = matches(shape)
    assert original["count"] == 1
    ref = original["w_reference"]
    assert ref["angles"] == pytest.approx(np.degrees(np.arctan([-4, 1.2, -1, 2])))
    assert ref["depths"] == pytest.approx([30, 25])
    assert (
        original["examples"][0]["w_geometry"]
        == matches(shape, future=170)["examples"][0]["w_geometry"]
    )
    assert matches(shape, angle=90, depth=26)["count"] == 0
    # Same depths, shifted middle bounce changes the slopes.
    shifted = [100, 55, 0, 30, 24, 17, 5, 30, 55]
    assert matches(shifted, angle=25)["count"] == 1
    assert matches(shifted, angle=10)["count"] == 0
    assert matches([100, 55, 0, 10, 18, 12, 5, 30, 55], angle=90)["count"] == 0
    with pytest.raises(ValueError, match="No clear W"):
        scan(
            session(shape),
            **(opts | {"shape": [1, 2, 3, 4, 5]}),
            w_filter={"min_depth": 25, "angle_tolerance": 25},
        )


def test_w_filter_rejects_lookalike_despite_high_trace_score():
    # A steep drop followed by a small W. The drop dominates overall similarity.
    shape = [100, 65, 37, 10, 5, 13, 15, 8, 0, 2, 23, 37]
    opts = {"shape": shape, "window": 16, "threshold": 80}
    weak = [100, 77, 48, 28, 27, 37, 5, 10, 12, 11, 0, 6, 15, 17, 22, 30]
    frame = session([v + 100 for v in weak] + [300, 300])
    loose = scan(frame, pattern="screenshot", **opts)
    assert loose["examples"][0]["score"] > 89
    assert scan(frame, pattern="screenshot-w", **opts)["count"] == 0
    prices = 100 + np.interp(np.linspace(0, 11, 16), np.arange(12), shape)
    for outcome in ([130, 120], [135, 150]):
        matched = scan(session([*prices, *outcome]), pattern="screenshot-w", **opts)
        assert matched["examples"][0]["pivots"] == [5, 8, 11]
        assert matched["examples"][0]["time"] == "11:39"


def test_w_requires_recovery_above_the_bounce_and_uses_mode_specific_prices():
    opts = {"pattern": "double-bottom", "shape": [10, 0, 6, 1, 8], "window": 5, "threshold": 75}
    frame = session([110, 100, 106, 101, 108, 140, 140])
    for i, previous in enumerate([110, 100, 106, 101], 1):
        frame.iloc[i * 9, [0, 1 if i % 2 else 2]] = previous
    result = scan(frame, mode="compare", **opts)
    assert result["examples"][0]["pivots"] == [1, 2, 3]
    assert result["alternatives"]["hybrid"]["count"] == 1
    assert result["alternatives"]["candle"]["count"] == 1
    frame.iloc[2 * 9, 1] = 109
    assert scan(frame, mode="candle", **opts)["count"] == 0
    assert scan(frame, mode="line", **opts)["count"] == 1
    assert scan(session([110, 100, 106, 101, 106, 140, 140]), **opts)["count"] == 0
    with pytest.raises(ValueError, match="five candles"):
        scan(frame, pattern="screenshot-w")


def test_scale_independent_trace_uses_next_open_and_same_clock_baseline():
    match = session([115, 105, 110, 100, 200, 220])
    control = session([100, 100, 100, 100, 80, 64], day="2025-01-03")
    result = scan(pd.concat([match, control]).tz_convert("UTC"))
    json.dumps(result, allow_nan=False)
    assert result["count"] == result["up"] == 1
    assert result["mean_path_pct"] == pytest.approx([0, 10])
    assert result["mean_pct"] == pytest.approx(10)
    assert result["baseline_pct"] == pytest.approx(-5)
    assert result["baseline_up_pct"] == 50
    hit = result["examples"][0]
    assert (hit["date"], hit["start"], hit["time"]) == ("2025-01-02", "09:15", "09:51")
    assert hit["score"] == 100 and hit["entry"] == 200
    assert hit["high_pct"] == pytest.approx(10)
    assert hit["low_pct"] == 0
    assert hit["split"] == 4 and len(hit["candles"]) == 6
    assert hit["pivots"] == []


def test_normalized_shape_is_causal_and_never_crosses_session_boundaries():
    values = [115, 105, 110, 100]
    initial = scan(session(values + [30, 10]))
    revised = scan(session(values + [10, 30]))
    assert initial["up"] == 0 and revised["up"] == 1
    before, after = initial["examples"][0], revised["examples"][0]
    for key in ("date", "time", "start", "score", "split"):
        assert before[key] == after[key]
    late = session([120] * 37 + values)
    out = scan(pd.concat([late, session([110, 125], day="2025-01-03")]))
    assert out["matches"] == 1 and out["count"] == 0
    assert out["examples"] == [] and out["mean_path_pct"] == []
    assert out["baseline_pct"] is None and out["up_pct"] is None


def test_first_match_wins_and_samples_do_not_overlap():
    result = scan(session(range(1, 42)), shape=[0, 1])
    assert result["matches"] == 7 and result["count"] == 6
    assert [x["start"] for x in result["examples"]][-2:] == ["10:09", "09:15"]


def test_bounded_examples_do_not_truncate_metrics():
    frame = pd.concat([session(range(1, 376), day, 1) for day in ["2025-01-02", "2025-01-03"]])
    result = scan(frame, shape=[0, 1], interval=1)
    assert len(result["examples"]) == 100
    assert result["count"] == 124
    assert result["up_pct"] == 100


def test_confirmed_inverse_head_and_shoulders_with_relative_pivot_indices():
    # Four bars into this prefix is the left shoulder. Confirm only after two
    # closed bars to the right of the final trough and a close above 100.
    prefix = [106, 102, 97, 93, 90, 96, 100, 89, 80, 89, 100, 96, 90, 96, 101]

    def find(values):
        return scan(session([110, 108] + values), pattern="inverse-head-shoulders", shape=[])

    a = find(prefix + [104, 110])
    b = find(prefix + [90, 80])
    assert a["up"] == 1 and b["up"] == 0
    for result in [a, b]:
        h = result["examples"][0]
        assert h["pivots"] == [4, 6, 8, 10, 12]
        assert h["split"] == 15 and h["score"] == 100
        assert h["start"] == "09:33" and h["time"] == "11:48"
    assert not find(prefix[:-1] + [99])["matches"]
    assert not find(prefix[:-2] + [101, 102])["matches"]


def test_incomplete_or_corrupt_sessions_excluded_and_final_stub_ignored():
    data = session([115, 105, 110, 100, 200, 220])
    assert scan(data.iloc[:369])["bars"] == 41
    assert scan(data.iloc[:368])["excluded_sessions"] == 1
    assert scan(data.iloc[:0])["sessions"] == 0
    data.iloc[8, 1] = np.nan
    assert scan(data)["excluded_sessions"] == 1


@pytest.mark.parametrize(
    "options",
    [
        {"interval": 0},
        {"threshold": True},
        {"window": 40},
        {"horizon": 0},
        {"shape": [4, 4]},
        {"shape": [0, np.nan]},
        {"shape": [1] * 513},
    ],
)
def test_invalid_or_unbounded_request(options):
    with pytest.raises(ValueError):
        scan(session([100]), **options)


def test_duplicate_or_ambiguous_input_rejected():
    frame = session([100])
    for x in (frame.tz_localize(None), frame.iloc[::-1], pd.concat([frame, frame.tail(1)])):
        with pytest.raises(ValueError):
            scan(x)


def test_compare_matches_three_independent_runs_and_preserves_legacy():
    prefix = [106, 102, 97, 93, 90, 96, 100, 89, 80, 89, 100, 96, 90, 96, 101]
    frame = session(prefix + [104, 110])
    # The confirmation candle opens at 96 and closes above the preceding high.
    frame.iloc[14 * 9, [0, 2]] = 96
    opts = {"pattern": "inverse-head-shoulders", "shape": []}
    comp = scan(frame, mode="compare", **opts)
    others = comp.pop("alternatives")
    assert comp == scan(frame, mode="line", **opts)
    assert others["candle"] == scan(frame, **opts) == scan(frame, mode="candle", **opts)
    assert others["hybrid"] == scan(frame, mode="hybrid", **opts)
    assert others["hybrid"]["count"] == 1
    # A wick at the second peak spoils symmetry. A later wick prevents confirmation,
    # while the close-only signal and its follow-through stay identical.
    frame.iloc[10 * 9, 1] = 160
    frame.iloc[13 * 9, 1] = 160
    changed = scan(frame, mode="line", **opts)
    # Saved raw evidence still includes the changed wick.
    assert changed["examples"][0]["candles"][13][1] == 160
    for sample in [changed, comp]:
        sample["examples"][0].pop("candles")
    assert changed == comp
    assert scan(frame, mode="candle", **opts)["count"] == 0
    assert scan(frame, mode="hybrid", **opts)["count"] == 0


def test_trace_candle_envelope_and_bearish_confirmation():
    f = session([115, 105, 110, 100, 200, 220])
    for bar, previous in enumerate([115, 115, 105, 110]):
        c = f.iloc[bar * 9, 3]
        f.iloc[bar * 9, :3] = [previous, max(previous, c), min(previous, c)]
    comp = scan(f, mode="compare")
    assert comp["count"] == 1
    assert comp["alternatives"]["hybrid"]["count"] == 1
    assert comp["alternatives"]["candle"]["count"] == 1
    f.iloc[3 * 9, 0] = 100
    assert scan(f, mode="hybrid")["count"] == 0
    assert scan(f, mode="candle")["count"] == 0
    assert scan(f, mode="line")["count"] == 1
    with pytest.raises(ValueError):
        scan(f, mode="other")

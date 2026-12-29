"""Offline, same-session event study for visual price patterns.

All discovery uses completed bars only. Outcomes start at the following open.
A score describes geometric resemblance, never a probability of making money.
"""

import heapq

import numpy as np
import pandas as pd

_OPEN = 9 * 60 + 15
_MINUTES = 375
_MAX_ROWS = 1_000_000
_MAX_EXAMPLES = 100
_INVERSE = "inverse-head-shoulders"
MODES = ("line", "candle", "hybrid")
SCREENSHOT_RULES = {
    "screenshot-w": 5,
    "screenshot-m": 5,
    "screenshot-ihs": 7,
    "screenshot-hs": 7,
    "screenshot-cup": 7,
    "screenshot-retest": 6,
}


def _confirmed(bars, end, direction):
    """Require a directional body and a close outside the previous candle's range."""
    o, h, low, c = bars[end]
    if direction > 0:
        return c > o and c > bars[end - 1, 1] and c >= (low + h) / 2
    return c < o and c < bars[end - 1, 2] and c <= (low + h) / 2


def _clock(bar, interval):
    hour, minute = divmod(_OPEN + bar * interval, 60)
    return f"{hour:02d}:{minute:02d}"


def _sessions(frame, interval):
    if len(frame) > _MAX_ROWS:
        raise ValueError("Use a shorter date range (at most one million source rows).")
    index = frame.index
    if not isinstance(index, pd.DatetimeIndex) or index.tz is None:
        raise ValueError("Minute bars must include a time zone.")
    if not index.is_monotonic_increasing or not index.is_unique:
        raise ValueError("Minute bars must be chronological without duplicate timestamps.")
    if not index.equals(index.floor("min")):
        raise ValueError("Minute bars must be timestamped at the start of a minute.")
    local = index.tz_convert("Asia/Kolkata").tz_localize(None)
    offset = local.hour * 60 + local.minute - _OPEN
    length = _MINUTES // interval
    required = length * interval
    regular = (offset >= 0) & (offset < required)
    codes, dates = pd.factorize(local[regular].normalize())
    ohlc = frame.loc[regular, ["open", "high", "low", "close"]].to_numpy(dtype=float)
    # Uniqueness + exact minute boundaries + count guarantees an unbroken session.
    good = np.isfinite(ohlc).all(axis=1) & (ohlc > 0).all(axis=1)
    good &= (ohlc[:, 1] >= ohlc.max(axis=1)) & (ohlc[:, 2] <= ohlc.min(axis=1))
    full = np.bincount(codes[good], minlength=len(dates)) == required
    minutes = ohlc[full[codes]].reshape(-1, length, interval, 4)
    bars = np.stack(
        (
            minutes[:, :, 0, 0],
            minutes[:, :, :, 1].max(axis=2),
            minutes[:, :, :, 2].min(axis=2),
            minutes[:, :, -1, 3],
        ),
        axis=-1,
    )
    return dates[full], bars, int((~full).sum())


def _template(shape, window):
    if not isinstance(shape, list) or not 2 <= len(shape) <= 512:
        raise ValueError("Supply between 2 and 512 price points.")
    if any(type(x) not in (float, int) or not -1e12 < x < 1e12 for x in shape):
        raise ValueError("Use finite numeric price points.")
    points = np.interp(np.linspace(0, len(shape) - 1, window), np.arange(len(shape)), shape)
    if np.ptp(points) == 0:
        raise ValueError("The pattern is flat at this window length. Try a longer window.")
    return (points - points.min()) / np.ptp(points)


def _w_pivots(bars, mode):
    """Confirm two distinct troughs and a closing recovery inside the match only."""
    close = bars[:, 3]
    high, low = (bars[:, 1], bars[:, 2]) if mode == "candle" else (close, close)
    n = len(close)
    half = n // 2
    left = int(low[:half].argmin())
    right = n - half + int(low[-half:].argmin())
    if left == 0 or right == n - 1 or right - left < max(2, n // 4):
        return []
    mid = left + 1 + int(high[left + 1 : right].argmax())
    if low[:mid].min() < low[left] or low[mid + 1 :].min() < low[right]:
        return []
    depth = high[mid] - min(low[left], low[right])
    if depth <= 0 or depth < 0.12 * (high.max() - low.min()):
        return []
    if abs(low[left] - low[right]) > 0.5 * depth:
        return []
    if close[0] < high[mid] or close[-1] <= high[mid]:
        return []
    # Reject another large swing on any leg. Wick extrema define the pivots
    # for candle mode, but a wick alone cannot confirm a closing breakout.
    for a, b, sign in ((0, left, -1), (left, mid, 1), (mid, right, -1), (right, n - 1, 1)):
        leg = sign * close[a : b + 1]
        if (np.maximum.accumulate(leg) - leg).max() > depth * 0.5:
            return []
    return [left, mid, right]


def _w_geometry(bars, pivots, mode):
    """Measure the four legs in a unit square, independent of zoom and price level."""
    close = bars[:, 3]
    high, low = (bars[:, 1], bars[:, 2]) if mode == "candle" else (close, close)
    left, mid, right = pivots
    xs = np.array([0, left, mid, right, len(close) - 1]) / (len(close) - 1)
    ys = np.array([close[0], low[left], high[mid], low[right], close[-1]])
    ys = (ys - low.min()) / (high.max() - low.min())
    dy = np.diff(ys)
    return {
        "angles": np.degrees(np.arctan2(dy, np.diff(xs))).tolist(),
        "depths": (100 * np.abs(dy[1:3])).tolist(),
        "points": np.column_stack((xs, ys)).tolist(),
    }


def w_reference(shape):
    bars = np.repeat(np.asarray(shape, dtype=float)[:, None], 4, axis=1)
    pivots = _w_pivots(bars, "line") if len(shape) >= 5 else []
    return _w_geometry(bars, pivots, "line") if pivots else None


def validate_w_filter(pattern, settings):
    if (
        pattern not in ("screenshot-w", "double-bottom")
        or not isinstance(settings, dict)
        or set(settings) != {"angle_tolerance", "min_depth"}
        or type(settings["angle_tolerance"]) is not int
        or not 0 <= settings["angle_tolerance"] <= 90
        or type(settings["min_depth"]) is not int
        or not 0 <= settings["min_depth"] <= 100
    ):
        raise ValueError("Choose a W angle tolerance of 0–90° and depth of 0–100%.")


def _fits_w(actual, reference, settings):
    return min(actual["depths"]) + 1e-9 >= settings["min_depth"] and all(
        abs(a - b) <= settings["angle_tolerance"] + 1e-9
        for a, b in zip(actual["angles"], reference["angles"], strict=True)
    )


def _turns(prices):
    """Interior extrema. Ignore reversals smaller than 12% of the crop's range."""
    turns = []
    direction = 0
    extreme = 0
    for i, value in enumerate(prices):
        if direction == 0:
            if abs(value - prices[0]) >= 0.12:
                direction = 1 if value > prices[0] else -1
                extreme = i
        elif direction * (value - prices[extreme]) > 0:
            extreme = i
        elif direction * (value - prices[extreme]) <= -0.12:
            turns.append(extreme)
            direction *= -1
            extreme = i
    return turns


def _structure_points(bars, mode, rule):
    """Use the same geometry to recognise a screenshot and check historical windows."""
    if len(bars) < SCREENSHOT_RULES[rule]:
        return []
    if rule == "screenshot-w":
        return _w_pivots(bars, mode)
    if rule == "screenshot-m":
        return _w_pivots(-bars[:, [0, 2, 1, 3]], mode)

    # For the other families the close trace defines the structure. Candle
    # scoring additionally compares the entire OHLC envelope in _shape_matches.
    close = bars[:, 3]
    span = np.ptp(close)
    if not span:
        return []
    p = (close - close.min()) / span
    if rule == "screenshot-hs":
        p = 1 - p
    turns = _turns(p)
    if rule in ("screenshot-ihs", "screenshot-hs") and len(turns) == 5:
        left, a, head, b, right = turns
        slope = (p[b] - p[a]) / (b - a)
        depth = p[a] + slope * (head - a) - p[head]
        if (
            depth >= 0.35
            and p[0] > p[left]
            and min(p[left], p[right]) - p[head] >= 0.15 * depth
            and abs(p[left] - p[right]) <= 0.3 * depth
            and abs(p[a] - p[b]) <= 0.4 * depth
            and 0.4 <= (head - left) / (right - head) <= 2.5
            and p[-1] > p[a] + slope * (len(p) - 1 - a)
        ):
            return turns
    elif rule == "screenshot-cup" and len(turns) == 3:
        base, rim, handle = turns
        if (
            p[base] == 0
            and p[0] >= 0.55
            and abs(p[0] - p[rim]) <= 0.25
            and rim >= (len(p) - 1) * 0.5
            and np.count_nonzero(p[:rim] < p[rim] * 0.35) >= max(2, rim // 4)
            and p[handle] > p[rim] * 0.55
            and p[-1] > p[rim]
        ):
            return turns
    elif rule == "screenshot-retest" and len(turns) >= 4:
        breakout, retest = turns[-2:]
        level = max(turns[:-2], key=lambda i: p[i])
        if (
            p[level] > p[0]
            and p[breakout] - p[level] >= 0.2
            and abs(p[retest] - p[level]) <= 0.12
            and p[-1] >= p[breakout]
        ):
            return [level, breakout, retest]
    return []


def recognise_shape(shape):
    """Classify a single normalised trace without reading history or saving a run."""
    if (
        not isinstance(shape, list)
        or not 2 <= len(shape) <= 512
        or any(type(x) not in (float, int) or not 0 <= x <= 1 for x in shape)
        or min(shape) == max(shape)
    ):
        raise ValueError("Provide a non-flat normalised trace.")
    bars = np.repeat(np.asarray(shape, dtype=float)[:, None], 4, axis=1)
    matches = []
    for rule in SCREENSHOT_RULES:
        if pivots := _structure_points(bars, "line", rule):
            match = {"pattern": rule, "pivots": pivots}
            if rule == "screenshot-w":
                match["geometry"] = _w_geometry(bars, pivots, "line")
            matches.append(match)
    return matches


def _shape_matches(bars, template, threshold, horizon, mode, rule=None, geometry=None):
    width = len(template)
    windows = np.lib.stride_tricks.sliding_window_view(bars, width, axis=0)
    closes = windows[:, 3]
    span = np.ptp(closes, axis=1)
    if mode == "candle":
        # A trace supplies one point per bar. Its consecutive points imply
        # open/close endpoints and a high/low envelope, not observed source OHLC.
        previous = np.r_[template[0], template[:-1]]
        expected = np.stack(
            (previous, np.maximum(previous, template), np.minimum(previous, template), template)
        )
        bottom = windows[:, 2].min(axis=1)
        extent = windows[:, 1].max(axis=1) - bottom
        scaled = (windows - bottom[:, None, None]) / np.where(extent > 0, extent, 1)[:, None, None]
        error = np.mean(np.square(scaled - expected), axis=(1, 2))
    else:
        scaled = (closes - closes.min(axis=1)[:, None]) / np.where(span > 0, span, 1)[:, None]
        error = np.mean(np.square(scaled - template), axis=1)
    scores = 100 * (1 - np.sqrt(error))
    # A flat ending inherits the last non-flat leg of the requested trace.
    legs = np.diff(template)
    direction = legs[legs != 0][-1]
    if rule:
        direction = -1 if rule in ("screenshot-m", "screenshot-hs") else 1
    # First qualifying close wins. A later, better match cannot replace the earlier signal.
    available = 0
    for start in np.flatnonzero((span > 0) & (scores >= threshold - 1e-9)):
        if start >= available:
            end = int(start) + width - 1
            if mode == "hybrid" and not _confirmed(bars, end, direction):
                continue
            pivots = _structure_points(bars[start : end + 1], mode, rule) if rule else []
            if rule and not pivots:
                continue
            if geometry:
                reference, settings = geometry
                actual = _w_geometry(bars[start : end + 1], pivots, mode)
                if not _fits_w(actual, reference, settings):
                    continue
            yield int(start), end, float(scores[start]), pivots
            available = end + 1 + horizon


def _inverse_matches(bars, threshold, mode):
    """Price-only definition from the nine-minute inverse head and shoulders study."""
    _, high, low, close = bars.T
    if mode != "candle":
        high = low = close
    lows = [
        i
        for i in range(2, len(bars) - 2)
        if low[i] < min(low[i - 2], low[i - 1], low[i + 1], low[i + 2])
    ]
    candidates = []
    for left, head, right in zip(lows[:-2], lows[1:-1], lows[2:], strict=True):
        if left < 4:
            continue
        short, long = sorted((head - left, right - head))
        if long > 12 or long > 2.5 * short:
            continue
        a = left + 1 + np.argmax(high[left + 1 : head])
        b = head + 1 + np.argmax(high[head + 1 : right])
        slope = (high[b] - high[a]) / (b - a)
        neckline = high[a] + (np.arange(len(bars)) - a) * slope
        depth = neckline[head] - low[head]
        if depth <= 0 or abs(high[a] - high[b]) > 0.4 * depth:
            continue
        if min(low[left], low[right]) - low[head] < 0.15 * depth:
            continue
        if abs(low[left] - low[right]) > 0.3 * depth:
            continue
        if min(high[a] - low[left], high[b] - low[right]) < 0.25 * depth:
            continue
        if close[left - 4] - low[left] < 0.5 * depth or close[left - 4] <= close[left]:
            continue
        # Right trough needs two subsequent closes to be knowable.
        if np.any(close[b + 1 : right + 2] > neckline[b + 1 : right + 2]):
            continue
        # Equal weights for shoulder alignment, peak alignment and spacing symmetry.
        score = 100 * (
            1
            - (
                abs(low[left] - low[right]) / depth
                + abs(high[a] - high[b]) / depth
                + 1
                - short / long
            )
            / 3
        )
        if score < threshold - 1e-9:
            continue
        for i in range(right + 2, min(right + 9, len(bars))):
            if low[i] <= low[head]:
                break
            if close[i] > neckline[i]:
                if mode == "hybrid" and not _confirmed(bars, i, 1):
                    break
                start = left - 4
                pivots = [int(j - start) for j in (left, a, head, b, right)]
                candidates.append((start, i, float(score), pivots))
                break
    if candidates:
        yield min(candidates, key=lambda match: match[1])


def search_patterns(
    frame,
    *,
    interval: int,
    shape: list[float],
    window: int,
    horizon: int,
    threshold: int,
    pattern: str,
    mode: str | None = None,
    w_filter: dict | None = None,
) -> dict:
    """Compute index moves in percent, including same-clock unconditional comparisons."""
    for label, value, lower, upper in (
        ("Interval", interval, 1, 75),
        ("Window", window, 4, 180),
        ("Horizon", horizon, 1, 120),
        ("Similarity", threshold, 0, 100),
    ):
        if type(value) is not int or not lower <= value <= upper:
            raise ValueError(f"{label} must be a whole number from {lower} to {upper}.")
    structural = pattern == _INVERSE
    rule = "screenshot-w" if pattern == "double-bottom" else pattern
    if rule not in SCREENSHOT_RULES:
        rule = None
    elif window < SCREENSHOT_RULES[rule]:
        if rule == "screenshot-w":
            raise ValueError("A W needs at least five candles.")
        raise ValueError(f"This pattern needs at least {SCREENSHOT_RULES[rule]} candles.")
    if mode is None:
        mode = "candle" if structural else "line"
    if mode not in (*MODES, "compare"):
        raise ValueError("Choose a supported recognition mode.")
    if (13 if structural else window) + horizon > _MINUTES // interval:
        raise ValueError("The pattern and follow-through must fit in one regular session.")
    template = None if structural else _template(shape, window)
    geometry = None
    if w_filter is not None:
        validate_w_filter(pattern, w_filter)
        reference = w_reference(shape)
        if not reference:
            raise ValueError(
                "No clear W in the reference. Adjust the crop or disable angle matching."
            )
        geometry = reference, w_filter
    dates, sessions, excluded = _sessions(frame, interval)

    def evaluate(selected):
        return _evaluate(
            dates,
            sessions,
            excluded,
            template,
            threshold,
            horizon,
            interval,
            selected,
            rule,
            geometry,
        )

    if mode == "compare":
        result = evaluate("line")
        result["alternatives"] = {key: evaluate(key) for key in ("candle", "hybrid")}
        return result
    return evaluate(mode)


def _evaluate(
    dates, sessions, excluded, template, threshold, horizon, interval, mode, rule, geometry
):
    examples = []
    returns = []
    path = np.zeros(horizon)
    matches = 0
    # Count occurrences per clock slot so the baseline is weighted like the signals.
    slots = np.zeros(sessions.shape[1] - horizon, dtype=int)
    for date, bars in zip(dates, sessions, strict=True):
        signals = (
            _inverse_matches(bars, threshold, mode)
            if template is None
            else _shape_matches(bars, template, threshold, horizon, mode, rule, geometry)
        )
        for start, end, score, pivots in signals:
            matches += 1
            if end + horizon >= len(bars):
                continue
            slots[end] += 1
            future = bars[end + 1 : end + 1 + horizon]
            entry = float(future[0, 0])
            changes = (future[:, 3] / entry - 1) * 100
            path += changes
            returns.append(float(changes[-1]))
            # Rank only for display. Every eligible match contributes to the statistics.
            if len(examples) == _MAX_EXAMPLES and score < examples[0][0]:
                continue
            example = {
                "date": date.date().isoformat(),
                "start": _clock(start, interval),
                "time": _clock(end + 1, interval),
                "score": round(score, 2),
                "pivots": pivots,
                "split": end + 1 - start,
                "entry": entry,
                "change_pct": returns[-1],
                "high_pct": float((future[:, 1].max() / entry - 1) * 100),
                "low_pct": float((future[:, 2].min() / entry - 1) * 100),
                "candles": bars[start : end + 1 + horizon].tolist(),
            }
            if geometry:
                example["w_geometry"] = _w_geometry(bars[start : end + 1], pivots, mode)
            item = (score, matches, example)
            if len(examples) < _MAX_EXAMPLES:
                heapq.heappush(examples, item)
            else:
                heapq.heapreplace(examples, item)
    count = len(returns)
    up = sum(move > 0 for move in returns)
    baseline = baseline_up = None
    if count:
        moves = (sessions[:, horizon:, 3] / sessions[:, 1 : len(slots) + 1, 0] - 1) * 100
        baseline = float(np.average(moves.mean(axis=0), weights=slots))
        baseline_up = float(np.average((moves > 0).mean(axis=0), weights=slots) * 100)
    return {
        "mode": mode,
        **({"w_reference": geometry[0]} if geometry else {}),
        "sessions": len(dates),
        "excluded_sessions": excluded,
        "first_date": dates[0].date().isoformat() if len(dates) else None,
        "last_date": dates[-1].date().isoformat() if len(dates) else None,
        "bars": len(dates) * sessions.shape[1],
        "matches": matches,
        "count": count,
        "up": up,
        "up_pct": 100 * up / count if count else None,
        "mean_pct": float(np.mean(returns)) if count else None,
        "median_pct": float(np.median(returns)) if count else None,
        "baseline_pct": baseline,
        "baseline_up_pct": baseline_up,
        "mean_path_pct": (path / count).tolist() if count else [],
        "examples": [item[2] for item in sorted(examples, key=lambda e: -e[1])],
    }

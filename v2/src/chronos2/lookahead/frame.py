"""What the look-ahead tests run on, and what they read from a strategy (B44).

A ``Frame`` is a bar frame plus where it came from: its snapshot hash and its
window ``[start, end)``, both recorded in every report. Its bars are the ones
the door (B14) returns: an ``open_time`` column, tz-aware UTC and strictly
increasing. Warm-up bars before the window are allowed; a bar at or after the
window's end is refused, because the frame would then hold the future.

From a strategy (B43's ``ScreeningStrategy``) the tests read its signals --
the four boolean columns and the stop -- and, if it has one, the
``indicators(bars, params)`` method: the indicator columns it exposes, as a
mapping from name to a Series with one value per bar. A strategy without the
method exposes none.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

SIGNAL_COLUMNS = ("long_entries", "long_exits", "short_entries", "short_exits")


def check_window(window) -> tuple[datetime, datetime]:
    start, end = window
    for t in (start, end):
        if not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() != timedelta(0):
            raise ValueError("the window's ends must be tz-aware UTC datetimes")
    if not start < end:
        raise ValueError("the window must be [start, end) with start before end")
    return start, end


@dataclass(frozen=True, eq=False)
class Frame:
    bars: pd.DataFrame
    snapshot_hash: str
    window: tuple[datetime, datetime]

    def __post_init__(self) -> None:
        if not isinstance(self.snapshot_hash, str) or not self.snapshot_hash:
            raise ValueError("the frame needs its snapshot hash")
        start, end = check_window(self.window)
        object.__setattr__(self, "window", (start, end))
        if "open_time" not in self.bars or "close" not in self.bars:
            raise ValueError("the bars need open_time and close columns")
        times = pd.DatetimeIndex(self.bars["open_time"])
        if times.tz is None or str(times.tz) != "UTC":
            raise ValueError("open_time must be tz-aware UTC")
        if len(times) == 0 or not times.is_monotonic_increasing or not times.is_unique:
            raise ValueError("the bars must be non-empty and strictly increasing in time")
        if times[-1] >= end:
            raise ValueError(f"a bar at {times[-1]} is at or after the window's end {end}")

    def bar(self, position: int) -> datetime:
        return self.bars["open_time"].iloc[position].to_pydatetime()

    def in_window(self) -> np.ndarray:
        times = self.bars["open_time"]
        return ((times >= self.window[0]) & (times < self.window[1])).to_numpy()


@dataclass(frozen=True)
class Evaluated:
    """One run of a strategy: its signal columns, its stop, its indicators."""

    signals: dict[str, np.ndarray]
    stop: float | None
    indicators: dict[str, np.ndarray]

    def fired(self) -> np.ndarray:
        out = np.zeros(len(next(iter(self.signals.values()))), dtype=bool)
        for column in self.signals.values():
            out |= column
        return out

    def entries(self) -> np.ndarray:
        return np.flatnonzero(self.signals["long_entries"] | self.signals["short_entries"])


def _series(value, what: str, n: int) -> pd.Series:
    if not isinstance(value, pd.Series) or len(value) != n:
        raise ValueError(f"{what} must be a Series with one value per bar")
    return value


def evaluate(strategy, bars: pd.DataFrame, params: Mapping) -> Evaluated:
    """Run the strategy on ``bars`` and read everything the tests compare."""
    n = len(bars)
    s = strategy.signals(bars, params)
    signals = {}
    for name in SIGNAL_COLUMNS:
        col = _series(getattr(s, name), f"signals.{name}", n)
        if col.isna().any():
            raise ValueError(f"signals.{name} has missing values: refused")
        signals[name] = col.to_numpy(dtype=bool)
    stop = None if s.stop is None else float(s.stop)
    return Evaluated(signals, stop, indicators_of(strategy, bars, params))


def has_indicators(strategy) -> bool:
    return getattr(strategy, "indicators", None) is not None


def indicators_of(strategy, bars: pd.DataFrame, params: Mapping) -> dict[str, np.ndarray]:
    """The indicator columns the strategy exposes on ``bars`` (none without
    an ``indicators`` method)."""
    if not has_indicators(strategy):
        return {}
    out = {}
    for name, col in dict(strategy.indicators(bars, params)).items():
        out[str(name)] = _series(col, f"indicator {name}", len(bars)).to_numpy(dtype=np.float64)
    return out


def rel_diff(value: float, reference: float) -> float:
    """``|value - reference| / |reference|``; two missing values agree, one
    missing value never does, and against a reference of 0 the difference is
    absolute. Equal infinities agree; any other infinity is an infinite
    difference (``inf / inf`` would be NaN, which every tolerance comparison
    lets through: Codex P1, review round 1)."""
    a, b = float(value), float(reference)
    if np.isnan(a) or np.isnan(b):
        return 0.0 if np.isnan(a) and np.isnan(b) else float("inf")
    if a == b:
        return 0.0
    if np.isinf(a) or np.isinf(b):
        return float("inf")
    return abs(a - b) / abs(b) if b != 0 else abs(a - b)


def plain(value):
    """A value as a report stores it: no NaN (``None`` instead), plain Python."""
    if value is None:
        return None
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    value = float(value)
    return None if np.isnan(value) or np.isinf(value) else value

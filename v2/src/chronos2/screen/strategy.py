"""What a strategy is, for screening (B43), and two examples.

A screening strategy is a pure function ``signals(bars, params) -> Signals``
plus ``warmup_bars(params)`` and an optional ``trading_hours`` (the UTC hours
in which it may open a trade; ``None`` = all). It sees only the bars it is
given: the warm-up bars and the window, nothing after the window's last bar.
The look-ahead kit (B44) tests exactly this function; the null benchmark (B45)
reads ``warmup_bars`` and ``trading_hours``.

``Signals`` are decided on a bar's close; the wrapper fills them at the next
bar's open (``chronos2.screen.run``). Each column is boolean, one value per
bar, with no missing value: the wrapper refuses anything else.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar

import pandas as pd


@dataclass(frozen=True, eq=False)
class Signals:
    long_entries: pd.Series
    long_exits: pd.Series
    short_entries: pd.Series
    short_exits: pd.Series
    stop: float | None = None  # a stop-loss as a fraction of the entry price


class ScreeningStrategy(ABC):
    """``name`` is the strategy class recorded on every trial."""

    name: ClassVar[str]
    trading_hours: ClassVar[frozenset[int] | None] = None

    @abstractmethod
    def signals(self, bars: pd.DataFrame, params: Mapping) -> Signals: ...

    @abstractmethod
    def warmup_bars(self, params: Mapping) -> int: ...


def _never(bars: pd.DataFrame) -> pd.Series:
    return pd.Series(False, index=bars.index)


def _stop(params: Mapping) -> float | None:
    stop = params.get("stop")
    return None if stop is None else float(stop)


class MovingAverageCross(ScreeningStrategy):
    """Long while the fast average of closes is above the slow one, short
    while below. Params ``fast``, ``slow`` (bars) and optional ``stop``."""

    name = "screen.ma_cross"

    def signals(self, bars: pd.DataFrame, params: Mapping) -> Signals:
        close = bars["close"]
        fast = close.rolling(int(params["fast"])).mean()
        slow = close.rolling(int(params["slow"])).mean()
        above = (fast > slow) & slow.notna()
        below = (fast < slow) & slow.notna()
        up = above & ~above.shift(1, fill_value=False)
        down = below & ~below.shift(1, fill_value=False)
        return Signals(up, down, down, up, _stop(params))

    def warmup_bars(self, params: Mapping) -> int:
        # slow + 1: a cross at the window's first bar compares two bars on
        # which the slow average exists, so a point trades the same alone and
        # inside a grid that reads more warm-up (Codex P2, hand round).
        return int(params["slow"]) + 1


class Breakout(ScreeningStrategy):
    """Long when the close breaks above the highest high of the previous
    ``lookback`` bars; out when it breaks below their lowest low, or at the
    stop. Long only. Params ``lookback`` and ``stop``."""

    name = "screen.breakout"

    def signals(self, bars: pd.DataFrame, params: Mapping) -> Signals:
        n = int(params["lookback"])
        high = bars["high"].rolling(n).max().shift(1)
        low = bars["low"].rolling(n).min().shift(1)
        entries = (bars["close"] > high) & high.notna()
        exits = (bars["close"] < low) & low.notna()
        return Signals(entries, exits, _never(bars), _never(bars), _stop(params))

    def warmup_bars(self, params: Mapping) -> int:
        return int(params["lookback"]) + 1

"""Fixture strategies and bars for the look-ahead kit (B44).

Each fixture is a ``ScreeningStrategy`` (B43). The look-ahead tests read two
more things from a strategy, both optional: ``indicators(bars, params)``, the
indicator columns it exposes, and nothing else. Entries and exits are the
first bar of each run of ``True`` (the spec's convention).

* ``Clean`` -- long when the close is above its 20-bar average, out when below.
* ``Peek`` -- long when tomorrow's close is above today's (a one-bar peek).
* ``WholeMean`` -- long when the close is above the mean of the whole series.
* ``ExitPeek`` -- ``Clean``'s entries; out when tomorrow's close is below today's.
* ``Ema200``, ``Sma200`` -- the indicator only, for the warm-up test.

The bars: 3,000 closes, ``100 * exp(cumsum(0.01 * N(0, 1)))`` from
``numpy.random.default_rng(44001)``, hourly from 1 Jan 2024 00:00 UTC.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd
from chronos2.lookahead.frame import Frame

from chronos2.screen.strategy import ScreeningStrategy, Signals

BARS_SEED = 44001
NUDGE_SEED = 44003
N_BARS = 3000
START = datetime(2024, 1, 1, tzinfo=UTC)
STEP = timedelta(hours=1)
SNAPSHOT = "fixture-snapshot-44001"


def closes(n: int = N_BARS) -> np.ndarray:
    rng = np.random.default_rng(BARS_SEED)
    return (100 * np.exp(np.cumsum(0.01 * rng.standard_normal(N_BARS))))[:n]


def bars(n: int = N_BARS) -> pd.DataFrame:
    c = closes(n)
    times = pd.date_range(START, periods=n, freq="h", tz="UTC")
    return pd.DataFrame(
        {"open_time": times, "open": c, "high": c, "low": c, "close": c, "volume": 1.0}
    )


def frame(n: int = N_BARS, snapshot: str = SNAPSHOT) -> Frame:
    """The first ``n`` bars, with the window ``[first bar, last bar + 1h)``."""
    return Frame(bars=bars(n), snapshot_hash=snapshot, window=(START, START + n * STEP))


def _edge(state: pd.Series) -> pd.Series:
    state = state.astype(bool)
    return state & ~state.shift(1, fill_value=False)


def _never(b: pd.DataFrame) -> pd.Series:
    return pd.Series(False, index=b.index)


class Clean(ScreeningStrategy):
    name = "lookahead.fixture.clean"

    def indicators(self, b: pd.DataFrame, params: Mapping) -> dict[str, pd.Series]:
        return {"sma20": b["close"].rolling(20).mean()}

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        close = b["close"]
        sma = close.rolling(20).mean()
        entries = _edge((close > sma) & sma.notna())
        exits = _edge((close < sma) & sma.notna())
        return Signals(entries, exits, _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 20


class Peek(ScreeningStrategy):
    name = "lookahead.fixture.peek"

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        close = b["close"]
        return Signals(_edge(close.shift(-1) > close), _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 1


class WholeMean(ScreeningStrategy):
    name = "lookahead.fixture.whole_mean"

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        close = b["close"]
        return Signals(_edge(close > close.mean()), _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 1


class ExitPeek(Clean):
    name = "lookahead.fixture.exit_peek"

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        clean = super().signals(b, params)
        close = b["close"]
        exits = _edge(close.shift(-1) < close)
        return Signals(clean.long_entries, exits, _never(b), _never(b))


class Ema200(ScreeningStrategy):
    """Span 200, no adjustment. Declares 250 bars of warm-up unless told otherwise."""

    name = "lookahead.fixture.ema200"

    def __init__(self, warmup: int = 250) -> None:
        self.warmup = warmup

    def indicators(self, b: pd.DataFrame, params: Mapping) -> dict[str, pd.Series]:
        return {"ema200": b["close"].ewm(span=200, adjust=False).mean()}

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        return Signals(_never(b), _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return self.warmup


class Sma200(ScreeningStrategy):
    name = "lookahead.fixture.sma200"

    def indicators(self, b: pd.DataFrame, params: Mapping) -> dict[str, pd.Series]:
        return {"sma200": b["close"].rolling(200).mean()}

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        return Signals(_never(b), _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 200

"""The bar schema: the one definition of what a bar is, and of a series.

A "bar" (or candle) summarises trading over one time window: the price it
opened at, the highest and lowest prices reached, the price it closed at, and
how much was traded (volume).

Ported from v1 ``chronos.oceanus.model`` (B12): ``Timeframe``, ``BAR_COLUMNS``
and ``Bar`` are v1's. New in v2: ``SeriesKey``, the identity of a series
(master doc §4: ``instrument_id``, ``source``, ``asset_class``), and
``validate_frame_shape``. Prices are float64, not Decimal (v1's decision,
kept: float64 for series maths, Decimal for the money ledger).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

import numpy as np
import pandas as pd


class Timeframe(str, Enum):
    """The fixed set of bar sizes Oceanus supports (v1's)."""

    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"

    @property
    def duration(self) -> timedelta:
        """How long one bar of this timeframe lasts."""
        return _DURATIONS[self]


_DURATIONS = {
    Timeframe.M1: timedelta(minutes=1),
    Timeframe.M5: timedelta(minutes=5),
    Timeframe.M15: timedelta(minutes=15),
    Timeframe.H1: timedelta(hours=1),
    Timeframe.H4: timedelta(hours=4),
    Timeframe.D1: timedelta(days=1),
}


# Column names for a table (DataFrame) of bars, in canonical order. The
# series' identity is not a column: a table always holds bars for exactly one
# series, named by the SeriesKey carried alongside it.
BAR_COLUMNS = ["open_time", "open", "high", "low", "close", "volume", "is_final"]
FLOAT_COLUMNS = ("open", "high", "low", "close", "volume")


@dataclass(frozen=True)
class Bar:
    """One completed or still-forming price bar (v1's, unchanged).

    Raises ValueError at creation time if the data is impossible, so an
    invalid Bar simply cannot exist.
    """

    symbol: str
    timeframe: Timeframe
    open_time: datetime  # when the bar's window OPENED; timezone-aware UTC
    open: float
    high: float
    low: float
    close: float
    volume: float
    is_final: bool  # False = the bar's window hasn't closed yet (still forming)

    def __post_init__(self) -> None:
        if self.open_time.tzinfo is None:
            raise ValueError(f"open_time is naive (no timezone): {self.open_time}")
        if self.open_time.utcoffset() != timedelta(0):
            raise ValueError(f"open_time is not UTC: {self.open_time}")
        for name in ("open", "high", "low", "close"):
            price = getattr(self, name)
            if not price > 0:
                raise ValueError(f"{name} must be > 0, got {price}")
        if self.low > self.high:
            raise ValueError(f"low ({self.low}) > high ({self.high})")
        if not (self.low <= self.open <= self.high):
            raise ValueError(
                f"open ({self.open}) outside [low, high] = [{self.low}, {self.high}]"
            )
        if not (self.low <= self.close <= self.high):
            raise ValueError(
                f"close ({self.close}) outside [low, high] = [{self.low}, {self.high}]"
            )
        if self.volume < 0:
            raise ValueError(f"volume must be >= 0, got {self.volume}")

    @property
    def close_time(self) -> datetime:
        """When this bar's window ends (open_time + timeframe duration)."""
        return self.open_time + self.timeframe.duration


@dataclass(frozen=True)
class SeriesKey:
    """The v2 identity of one series of bars.

    ``source`` and ``instrument_id`` each name one folder of the store, so
    neither may be empty, ``.`` or ``..``, or contain a backslash or a NUL;
    ``source`` may not contain ``/`` either. (``instrument_id`` may: the store
    writes it as ``-``, as v1 did, so ``BTC/USD`` lives in ``BTC-USD``.)
    """

    instrument_id: str
    source: str
    asset_class: str
    timeframe: Timeframe

    def __post_init__(self) -> None:
        for name in ("instrument_id", "source", "asset_class"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"SeriesKey.{name} must be a non-empty string, got {value!r}")
        for name, banned in (("instrument_id", "\\\0"), ("source", "/\\\0")):
            value = getattr(self, name)
            if value in (".", "..") or any(ch in value for ch in banned):
                raise ValueError(
                    f"SeriesKey.{name} {value!r} cannot name a folder of the store "
                    f"(no '.', '..', or any of {banned!r})"
                )
        if not isinstance(self.timeframe, Timeframe):
            raise TypeError(
                f"SeriesKey.timeframe must be a Timeframe, got {type(self.timeframe).__name__}"
            )


def is_utc_dtype(dtype: object) -> bool:
    """True for a tz-aware datetime column whose zone is UTC, at any unit."""
    return isinstance(dtype, pd.DatetimeTZDtype) and str(dtype.tz) == "UTC"


def validate_frame_shape(frame: pd.DataFrame) -> None:
    """Raise ``ValueError`` unless ``frame`` has the shape of a table of bars.

    Exactly ``BAR_COLUMNS`` in that order; ``open_time`` tz-aware UTC (any
    unit), with no missing values, sorted and unique; the five numbers
    float64; ``is_final`` bool. Shape only: whether the values make sense is
    validation's job (B13).
    """
    columns = list(frame.columns)
    if columns != BAR_COLUMNS:
        raise ValueError(f"columns must be exactly {BAR_COLUMNS}, got {columns}")
    times = frame["open_time"]
    if not is_utc_dtype(times.dtype):
        raise ValueError(f"open_time must be tz-aware UTC, got dtype {times.dtype}")
    for name in FLOAT_COLUMNS:
        if frame[name].dtype != np.float64:
            raise ValueError(f"{name} must be float64, got {frame[name].dtype}")
    if frame["is_final"].dtype != np.bool_:
        raise ValueError(f"is_final must be bool, got {frame['is_final'].dtype}")
    if times.isna().any():
        raise ValueError("open_time has missing values")
    if not times.is_monotonic_increasing:
        raise ValueError("open_time must be sorted ascending")
    if not times.is_unique:
        raise ValueError("open_time must be unique: one bar per time")

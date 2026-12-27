"""Preserve each trade at its own precision and arrival position."""

from datetime import datetime
from decimal import Decimal, InvalidOperation

import pandas as pd


def _positive(value) -> Decimal:
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("expected a decimal amount") from exc
    if not number.is_finite() or number <= 0:
        raise ValueError("expected a finite positive amount")
    return number


class Tape:
    """Snapshot of UTC prints. Never sort or collapse tied timestamps."""

    def __init__(self, frame: pd.DataFrame):
        if not frame.columns.is_unique or not {
            "at",
            "price",
            "size",
            "aggressor",
        } <= set(frame):
            raise ValueError("expected at, price, size and aggressor")
        times = frame["at"]
        if str(getattr(times.dtype, "tz", None)) != "UTC" or times.isna().any():
            raise ValueError("expected UTC trade timestamps")
        if not frame["aggressor"].isin(["buy", "sell"]).all():
            raise ValueError("invalid aggressor")
        self._times = pd.DatetimeIndex(times.copy())
        self._ordered = self._times.is_monotonic_increasing
        self._prints = tuple(
            zip(
                frame["aggressor"],
                map(_positive, frame["price"]),
                map(_positive, frame["size"]),
            )
        )

    def prints(self, start: datetime, end: datetime):
        """Use binary search on chronological tapes, retaining arrival order otherwise."""
        for boundary in (start, end):
            if not isinstance(boundary, datetime) or str(boundary.tzinfo) != "UTC":
                raise ValueError("expected UTC window endpoints")
        if start >= end:
            raise ValueError("empty or reversed window")
        if self._ordered:
            indices = range(
                self._times.searchsorted(start), self._times.searchsorted(end)
            )
        else:
            indices = ((self._times >= start) & (self._times < end)).nonzero()[0]
        return (self._prints[i] for i in indices)

"""The one shape every engine hands its results over in (B11, V2-D48).

A ``TrialResult`` is what one trial produced: its daily net returns on a
calendar, its trades with every cost kept apart, and its **footprint** -- what
data it actually read (V2-D42). The checks built later read this shape and
don't care which engine made it.

Money is ``Decimal``; returns are float64. A positive cost reduces P&L;
``funding`` and ``basis`` may be negative (income). Each trade states its
``net_pnl`` so the store can check ``net = gross - all seven costs`` rather than
compute it (B11 spec, "Net P&L identity"). Nothing here validates: the store
does, at ``store_result``.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import datetime, timedelta
from decimal import Decimal

import numpy as np

COST_FIELDS = (
    "commission", "exchange_fee", "regulatory_fee", "spread", "slippage", "funding", "basis",
)


@dataclass(frozen=True)
class Trade:
    entry_at: datetime
    exit_at: datetime
    side: str  # "long" | "short"
    contracts: int
    entry_price: Decimal
    exit_price: Decimal
    gross_pnl: Decimal
    commission: Decimal
    exchange_fee: Decimal
    regulatory_fee: Decimal
    spread: Decimal
    slippage: Decimal
    funding: Decimal
    basis: Decimal
    net_pnl: Decimal

    @property
    def costs(self) -> Decimal:
        return sum((getattr(self, name) for name in COST_FIELDS), Decimal(0))


@dataclass(frozen=True)
class Calendar:
    """``n`` bars of length ``step`` from ``start``: the half-open range
    ``[start, end)``."""

    start: datetime
    step: timedelta
    n: int

    @property
    def end(self) -> datetime:
        return self.start + self.n * self.step


@dataclass(frozen=True)
class Footprint:
    assets: tuple[str, ...]  # the seal assets whose data was read; never empty
    max_timestamp_read: datetime  # of the rows actually read, not the window asked for
    snapshot_hashes: tuple[str, ...]
    code_coordinate: dict
    partial: bool
    gaps: tuple[tuple[datetime, datetime], ...] = ()  # each a half-open [start, end)
    series: str | None = None  # V2-D46
    look_id: str | None = None  # the sealed look this read was taken under (B46)


@dataclass(frozen=True, eq=False)
class TrialResult:
    trial_id: str
    calendar: Calendar
    net_returns: np.ndarray  # float64, length calendar.n; a read-only copy
    trades: tuple[Trade, ...]
    footprint: Footprint

    def __post_init__(self) -> None:
        returns = np.array(self.net_returns, dtype=np.float64)
        returns.setflags(write=False)
        object.__setattr__(self, "net_returns", returns)

    def __eq__(self, other: object) -> bool:
        """Field by field; returns bit for bit."""
        if not isinstance(other, TrialResult):
            return NotImplemented
        return all(
            self.net_returns.tobytes() == other.net_returns.tobytes()
            if f.name == "net_returns"
            else getattr(self, f.name) == getattr(other, f.name)
            for f in fields(self)
        ) and self.net_returns.shape == other.net_returns.shape

    __hash__ = None  # type: ignore[assignment]

"""Additive net returns of a screening run (B43).

Each bar's net return is that bar's mark-to-market P&L, net of costs, divided
by the configured capital: no compounding. A trade's P&L is marked from its
entry price to the bar's close, close to close while it is held, and from the
last close to its exit price on the bar it exits in. Its entry-side costs are
booked on the entry bar, its exit-side costs, funding and basis on the exit
bar. So ``sum(net_returns) * capital == sum(trade.net_pnl)``, up to float
rounding, which the tests check to 1e-9 relative.

The calendar is the whole window, one slot per bar period; a bar missing from
the data (a gap) gets a return of zero, and the next bar present is marked
from the last close seen.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import numpy as np

from chronos2.mnemosyne.result import Trade
from chronos2.screen.reprice import entry_side_costs


@dataclass(frozen=True)
class Booked:
    """A trade with where it sits in the window's bars."""

    trade: Trade
    entry_i: int  # the bar it opened in (at that bar's open)
    exit_i: int  # the bar it closed in
    quantity: float  # units of the underlying: notional / entry price


def bar_pnl(booked: list[Booked], closes: np.ndarray) -> np.ndarray:
    """Net P&L per bar of the window's bars, in money."""
    pnl = np.zeros(len(closes), dtype=np.float64)
    for b in booked:
        t, e, x = b.trade, b.entry_i, b.exit_i
        d = b.quantity * (1.0 if t.side == "long" else -1.0)
        entry, exit_ = float(t.entry_price), float(t.exit_price)
        if e == x:
            pnl[e] += d * (exit_ - entry)
        else:
            pnl[e] += d * (closes[e] - entry)
            pnl[e + 1 : x] += d * np.diff(closes[e:x])
            pnl[x] += d * (exit_ - closes[x - 1])
        first = entry_side_costs(t)
        pnl[e] -= float(first)
        pnl[x] -= float(t.costs - first)
    return pnl


def net_returns(
    booked: list[Booked], closes: np.ndarray, slots: np.ndarray, n: int, capital: Decimal
) -> np.ndarray:
    """The calendar's ``n`` additive net returns. ``slots[i]`` is the calendar
    position of the window's ``i``-th bar."""
    if capital <= 0:
        raise ValueError("capital must be positive")
    returns = np.zeros(n, dtype=np.float64)
    returns[slots] = bar_pnl(booked, closes) / float(capital)
    return returns

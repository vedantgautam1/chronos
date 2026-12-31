"""Trade shuffle and maximum drawdown, ported from v1 (B50).

From v1 ``src/chronos/moirai/stages/trade_shuffle.py`` (``max_drawdown``,
``equity_path``, and the shuffle loop of stage 4.4), same maths. In v1 the
shuffled drawdown was a reject gate (4.4); in v2 drawdown is a sizing input
(V2-D08), so only the numbers are ported: no threshold, no verdict.

Terminal equity is order-invariant under proportional reinvestment (the product
of the factors commutes), so a shuffle says nothing about returns: it is a
path-risk diagnostic only. The seed comes from the call; there is no global RNG.
"""

from __future__ import annotations

import numpy as np


def max_drawdown(equity) -> float:
    """Largest peak-to-trough fractional decline of an equity path, in [0, 1]."""
    equity = np.asarray(equity, dtype=float)
    running_peak = np.maximum.accumulate(equity)
    drawdowns = 1.0 - equity / running_peak
    return float(drawdowns.max()) if len(drawdowns) else 0.0


def equity_path(factors) -> np.ndarray:
    """Proportional-reinvestment equity from a unit start: the cumulative product."""
    return np.cumprod(np.concatenate([[1.0], np.asarray(factors, dtype=float)]))


def trade_shuffle(factors, *, n_shuffles: int, seed) -> np.ndarray:
    """The maximum drawdown of ``n_shuffles`` random orderings of the trade factors."""
    factors = np.asarray(factors, dtype=float)
    rng = np.random.default_rng(seed)
    out = np.empty(n_shuffles, dtype=float)
    for i in range(n_shuffles):
        out[i] = max_drawdown(equity_path(factors[rng.permutation(len(factors))]))
    return out

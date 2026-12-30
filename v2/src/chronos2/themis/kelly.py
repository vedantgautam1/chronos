"""The Kelly bet and the quarter-Kelly cap (B50; master doc §2-§3: never above
a quarter of Kelly).

``f_kelly`` maximises ``E[ln(1 + f X)]`` with X in R; ``r_kelly_cap = f_kelly / 4``.
The maximum is where the derivative ``E[X / (1 + f X)]`` crosses zero: positive
at f = 0 (the mean is positive), falling, and unbounded below as f approaches
``1 / |worst loss|``, where one worst loss would take everything.
"""

from __future__ import annotations

from scipy.optimize import brentq

from chronos2.themis.ruin import check_sizable

KELLY_DIVISOR = 4


def kelly_fraction(results, probs=None) -> float:
    x, p = check_sizable(results, probs)

    def slope(f):
        return float(p @ (x / (1 + f * x)))

    edge = 1 / float(-x[p > 0].min())  # 1 + f X > 0 for every X that can happen
    return float(brentq(slope, 0, edge * (1 - 1e-12), xtol=1e-12 * 1e-6))


def r_kelly_cap(results, probs=None) -> float:
    return kelly_fraction(results, probs) / KELLY_DIVISOR

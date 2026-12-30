"""The ruin formula, corrected (B50; master doc §6, BUILD_NOTES §3).

A trade's result X is in R: its net P&L divided by the amount it risked. For a
trade distribution with positive mean, theta is the positive root of
``E[exp(-theta X)] = 1``, and the chance of ever falling D R below the start is
about ``exp(-theta D)``. **Not** ``exp(-theta D L)``: theta is already in R
units, and the extra L is the bug in S2's ``mathlab`` (it understates ruin about
2x once costs are charged).

Results come either as a sample (each trade weighted equally) or as outcomes
with probabilities.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq


class SizingRefused(ValueError):
    """The strategy can't be sized; the message says why."""


def _distribution(results, probs=None) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(results, dtype=float)
    if x.ndim != 1 or x.size == 0 or not np.all(np.isfinite(x)):
        raise SizingRefused("results must be a non-empty one-dimensional array of finite R values")
    if probs is None:
        p = np.full(x.size, 1.0 / x.size)
    else:
        p = np.asarray(probs, dtype=float)
        if p.shape != x.shape or np.any(p < 0) or not math.isclose(p.sum(), 1.0, abs_tol=1e-12):
            raise SizingRefused("probabilities must match the results, be non-negative and sum to 1")
    # theta and Kelly depend on the distribution, not the order of the trades:
    # sorting makes them exactly order-invariant (no summation-order rounding).
    order = np.argsort(x, kind="stable")
    return x[order], p[order]


def check_sizable(results, probs=None) -> tuple[np.ndarray, np.ndarray]:
    """The distribution, or ``SizingRefused`` with the reason: a strategy with
    a non-positive mean R has no theta and no size; one that never loses has no
    theta either (and no finite Kelly bet)."""
    x, p = _distribution(results, probs)
    mean = float(p @ x)
    if not mean > 0:
        raise SizingRefused(f"mean R is {mean!r}, not positive: no theta, so no size")
    if not np.any((x < 0) & (p > 0)):
        raise SizingRefused("no losing trade: theta does not exist, so no size")
    return x, p


def theta(results, probs=None) -> float:
    """The positive root of ``E[exp(-theta X)] = 1``."""
    x, p = check_sizable(results, probs)

    def g(t):
        return float(p @ np.exp(-t * x)) - 1.0

    # g(0) = 0, g'(0) = -mean < 0 and g is convex and grows without bound
    # (some X < 0), so one positive root; double until it is bracketed.
    hi = 1.0
    while g(hi) <= 0:
        hi *= 2
    lo = hi / 2
    while g(lo) >= 0:  # move off the root at 0
        lo /= 2
    return float(brentq(g, lo, hi, xtol=1e-12))


def ruin_formula(theta_value: float, depth_r: float) -> float:
    """The chance of ever falling ``depth_r`` R below the start: ``exp(-theta D)``."""
    return math.exp(-theta_value * depth_r)


def r_formula(theta_value: float, *, cushion: float, epsilon: float) -> float:
    """The largest risk per trade whose ruin chance is at most epsilon.

    ``exp(-theta cushion / r) <= epsilon``  ⇔  ``r <= theta cushion / ln(1/epsilon)``.
    """
    if not 0 < epsilon < 1:
        raise ValueError("epsilon must be in (0, 1)")
    if not cushion > 0:
        raise ValueError("cushion must be positive")
    return theta_value * cushion / math.log(1 / epsilon)

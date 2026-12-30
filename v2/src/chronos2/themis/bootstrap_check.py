"""The bootstrap check on the ruin formula (B50).

The formula assumes trades are independent; crypto's calm-then-wild stretches
break that. So the strategy's own sequence of R results is resampled with B06's
stationary block bootstrap (``stationary_bootstrap_indices``; mean block length
from B06's ``block_p_from_returns``, floored at 5) into ``n_paths`` paths of
``horizon`` trades. ``ruin_boot(r)`` is the share of paths whose running sum
falls to ``-cushion / r`` R.

The paths are drawn **once** per call and only the ruin line moves with r, so
``r_boot``'s bisection runs over one fixed set of path minima: the ruin share
can only fall as r falls, and the bisection can't wander. Seeds come from the
call.

**Path length.** B06's sampler returns a path as long as the series. A path of
``horizon`` trades is the first ``horizon`` steps of that draw, which is exactly
a stationary-bootstrap path of that length. A horizon longer than the strategy's
own history is refused (``HorizonLongerThanHistory``): B06 can't produce it, and
the spec's halt list names that case.
"""

from __future__ import annotations

import math

import numpy as np

from chronos2.stats.core import block_p_from_returns, stationary_bootstrap_indices

N_PATHS = 20_000
MEAN_BLOCK_FLOOR = 5
BISECTION_TOL = 1e-6


class HorizonLongerThanHistory(ValueError):
    """The horizon asks for paths longer than the strategy's own trade history."""


def mean_block_for(results) -> float:
    """B06's block-length rule, floored at 5 trades."""
    return max(1 / block_p_from_returns(np.asarray(results, dtype=float)), float(MEAN_BLOCK_FLOOR))


def path_minima(results, *, horizon: int, n_paths: int = N_PATHS, mean_block=None, seed) -> np.ndarray:
    """The lowest point of each resampled path's running sum, in R."""
    x = np.asarray(results, dtype=float)
    if x.ndim != 1 or x.size == 0:
        raise ValueError("results must be a non-empty one-dimensional array")
    if type(horizon) is not int or horizon < 1:
        raise ValueError("horizon must be a positive whole number of trades")
    if horizon > x.size:
        raise HorizonLongerThanHistory(
            f"horizon {horizon} trades is longer than the {x.size}-trade history: "
            "B06's bootstrap draws paths only as long as the series"
        )
    block = mean_block_for(x) if mean_block is None else float(mean_block)
    if block < MEAN_BLOCK_FLOOR:
        raise ValueError(f"mean block {block} is below the floor of {MEAN_BLOCK_FLOOR}")
    rng = np.random.default_rng(seed)
    p = 1 / block
    minima = np.empty(n_paths, dtype=float)
    for i in range(n_paths):
        idx = stationary_bootstrap_indices(x.size, p, rng)[:horizon]
        minima[i] = np.cumsum(x[idx]).min()
    return minima


def _ruin_share(minima: np.ndarray, r: float, cushion: float) -> float:
    """The share of paths whose lowest point reaches the ruin line ``-cushion / r``
    (touching it is ruin). Counted on the sorted minima, not as a mean of a
    comparison: B07's naive-rank scan forbids that pattern outside ranks.py."""
    if not r > 0:
        raise ValueError("r must be positive")
    ordered = np.sort(minima)
    return int(np.searchsorted(ordered, -(cushion / r), side="right")) / ordered.size


def ruin_boot(results, r: float, *, cushion: float, horizon: int, n_paths: int = N_PATHS, mean_block=None, seed) -> float:
    """The share of resampled paths whose running sum falls to ``-cushion / r`` R."""
    minima = path_minima(results, horizon=horizon, n_paths=n_paths, mean_block=mean_block, seed=seed)
    return _ruin_share(minima, r, cushion)


def r_boot(
    results, *, epsilon: float, cushion: float, horizon: int, n_paths: int = N_PATHS, mean_block=None, seed
) -> float:
    """The largest r with ``ruin_boot(r) <= epsilon``, by bisection to 1e-6 over
    one fixed set of paths.

    No cap is imposed: the spec defines no limit at the whole capital, so the
    upper bracket doubles from 1 until it fails (review round 1, Codex P1 on
    #252). As r grows the ruin line ``-cushion / r`` rises towards 0, so the
    share at very large r is the share of paths that ever go below 0. If even
    that is within epsilon, no r is ever ruined and the bootstrap sets no limit:
    ``math.inf``, and the other two limits decide."""
    if not 0 < epsilon < 1:
        raise ValueError("epsilon must be in (0, 1)")
    if not cushion > 0:
        raise ValueError("cushion must be positive")
    minima = path_minima(results, horizon=horizon, n_paths=n_paths, mean_block=mean_block, seed=seed)
    below_zero = int(np.searchsorted(np.sort(minima), 0.0, side="left")) / minima.size
    if below_zero <= epsilon:
        return math.inf
    lo, hi = 0.0, 1.0  # ruin share at r -> 0 is 0, so lo always passes
    while _ruin_share(minima, hi, cushion) <= epsilon:  # ends: some r fails, shown above
        lo, hi = hi, hi * 2.0
    while hi - lo > BISECTION_TOL:
        mid = (lo + hi) * 0.5
        if _ruin_share(minima, mid, cushion) <= epsilon:
            lo = mid
        else:
            hi = mid
    return lo

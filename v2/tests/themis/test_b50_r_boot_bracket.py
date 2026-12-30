"""Review round 1 (Codex P1 on #252): ``r_boot`` brackets the bootstrap's own
limit instead of stopping at r = 1.

The spec defines ``r_boot`` as the largest r with ``ruin_boot(r) <= epsilon``
and the size as ``min(r_formula, r_boot, r_kelly_cap)``. It names no cap at the
whole capital, so a cap at 1 would be an extra risk limit the spec does not
define, and would wrongly report the bootstrap as binding.
"""

from __future__ import annotations

import math

import numpy as np

from chronos2.core.protected import RiskLimits
from chronos2.themis.bootstrap_check import _ruin_share, path_minima, r_boot
from chronos2.themis.size import size_strategy

# Codex's example: tiny trades, a short horizon, so the bootstrap allows r far above 1.
SMALL = np.array([0.001] * 11 + [-0.001] * 9)
KW = {"cushion": 0.20, "horizon": 2, "n_paths": 2000, "mean_block": 5, "seed": 50004}


def test_r_boot_above_one_is_found_not_capped():
    rb = r_boot(SMALL, epsilon=0.05, **KW)
    minima = path_minima(SMALL, horizon=2, n_paths=2000, mean_block=5, seed=50004)
    assert rb > 1.0
    assert _ruin_share(minima, rb, 0.20) <= 0.05  # it passes
    assert _ruin_share(minima, rb + 1e-6, 0.20) > 0.05  # and is the largest that does, to 1e-6


def test_size_strategy_is_not_bound_by_a_cap_at_one():
    limits = RiskLimits(
        accepted_ruin_probability=0.05, cushion=0.20, horizon_trades=2, annual_vol_target=0.20, sha256="test"
    )
    size = size_strategy(SMALL, limits=limits, seed=50004, n_paths=2000, mean_block=5)
    assert size.r_boot > 1.0
    assert size.binding == "formula"
    assert size.r == size.r_formula > 1.0


def test_no_ruin_at_any_r_means_no_bootstrap_limit():
    """Every path's lowest point is above zero: no r is ever ruined, so the
    bootstrap imposes no limit (infinity) and the other two decide."""
    gains = np.array([0.001] * 20)
    assert r_boot(gains, epsilon=0.05, **KW) == math.inf

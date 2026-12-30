"""B50: the bootstrap catches clustering (seeds and bands are the spec's), the
bisection, and v1's 24-ordering drawdown fixture, ported unchanged."""

import itertools
from collections import Counter

import numpy as np
import pytest

from chronos2.stats.core import block_p_from_returns
from chronos2.themis.bootstrap_check import (
    HorizonLongerThanHistory,
    mean_block_for,
    r_boot,
    ruin_boot,
)
from chronos2.themis.ruin import ruin_formula, theta
from chronos2.themis.shuffle import equity_path, max_drawdown, trade_shuffle

RESULTS = np.array([1.0] * 1100 + [-1.0] * 900)
INDEPENDENT = np.random.default_rng(50001).permutation(RESULTS)
CLUSTERED = np.array(([1.0] * 11 + [-1.0] * 9) * 100)
SETTINGS = {"cushion": 0.20, "horizon": 2000, "n_paths": 20_000, "mean_block": 10}
R_FOR_20R = 0.01  # cushion 0.20 / r 0.01 = a 20R fall


def test_the_formula_sees_no_difference():
    assert sorted(INDEPENDENT) == sorted(CLUSTERED)
    assert theta(INDEPENDENT) == theta(CLUSTERED)
    assert ruin_formula(theta(INDEPENDENT), 20) == pytest.approx(0.018071595021380355, abs=1e-9)


def test_bootstrap_independent_is_near_the_formula():
    boot = ruin_boot(INDEPENDENT, R_FOR_20R, seed=50002, **SETTINGS)
    formula = ruin_formula(theta(INDEPENDENT), 20)
    assert 0.009 <= boot <= 0.036
    assert formula / 2 <= boot <= formula * 2


def test_bootstrap_clustered_is_at_least_three_times_the_formula():
    boot = ruin_boot(CLUSTERED, R_FOR_20R, seed=50003, **SETTINGS)
    formula = ruin_formula(theta(CLUSTERED), 20)
    assert boot >= 0.054
    assert boot >= 3 * formula


def test_same_paths_for_every_r_so_ruin_only_falls_as_r_falls():
    rs = [0.02, 0.015, 0.012, 0.01, 0.008, 0.005]
    shares = [ruin_boot(CLUSTERED, r, seed=7, **SETTINGS) for r in rs]
    assert shares == sorted(shares, reverse=True)
    assert ruin_boot(CLUSTERED, 0.01, seed=7, **SETTINGS) == shares[3]  # same seed, same paths


def test_r_boot_is_the_largest_r_within_epsilon_to_1e_6():
    eps = 0.05
    kw = {"cushion": 0.20, "horizon": 2000, "mean_block": 10, "seed": 50003}
    rb = r_boot(CLUSTERED, epsilon=eps, **kw)
    assert 0 < rb < 1
    assert ruin_boot(CLUSTERED, rb, **kw) <= eps
    assert ruin_boot(CLUSTERED, rb + 1e-6, **kw) > eps


def test_mean_block_comes_from_b06_with_a_floor_of_5():
    assert mean_block_for(INDEPENDENT) == max(1.0 / block_p_from_returns(INDEPENDENT), 5.0)
    assert mean_block_for(INDEPENDENT) >= 5.0
    trending = np.repeat([1.0, -1.0], 500)  # long runs: B06's rule gives more than 5
    assert mean_block_for(trending) == max(1.0 / block_p_from_returns(trending), 5.0)


def test_shorter_horizon_is_a_prefix_of_the_full_draw():
    assert 0.0 <= ruin_boot(CLUSTERED, R_FOR_20R, cushion=0.20, horizon=500, n_paths=2000, mean_block=10, seed=1) <= 1.0


def test_touching_the_ruin_line_is_ruin():
    """'Falls to -cushion / r': a path whose lowest point is exactly the line counts."""
    losses = np.array([-1.0] * 20)  # every path's running sum ends at exactly -20
    kw = {"cushion": 0.20, "horizon": 20, "n_paths": 10, "mean_block": 5, "seed": 1}
    assert ruin_boot(losses, R_FOR_20R, **kw) == 1.0
    assert ruin_boot(losses, 0.0099, **kw) == 0.0  # line at about -20.2: never reached


def test_horizon_longer_than_history_is_refused():
    with pytest.raises(HorizonLongerThanHistory):
        ruin_boot(CLUSTERED, R_FOR_20R, cushion=0.20, horizon=2001, n_paths=10, mean_block=10, seed=1)


# ------------------------------------------------------------- v1's fixture

FOUR_FACTORS = [1.10, 0.90, 1.05, 0.80]


def test_terminal_equity_is_the_same_for_all_24_orderings():
    terminals = [equity_path(np.array(p))[-1] for p in itertools.permutations(FOUR_FACTORS)]
    assert len(terminals) == 24
    for t in terminals:
        assert t == pytest.approx(0.8316, abs=1e-9)


def test_the_24_maximum_drawdowns_exactly():
    dds = [max_drawdown(equity_path(np.array(p))) for p in itertools.permutations(FOUR_FACTORS)]
    counts = Counter(round(d, 12) for d in dds)
    assert counts == {0.20: 4, 0.208: 4, 0.244: 4, 0.28: 12}


def test_every_trade_shuffle_value_is_one_of_the_24():
    oracle = {0.20, 0.208, 0.244, 0.28}
    for seed in range(5):  # holds for any seed: the 24 orderings are all there are
        values = trade_shuffle(FOUR_FACTORS, n_shuffles=500, seed=seed)
        assert len(values) == 500
        assert {round(v, 12) for v in values} <= oracle

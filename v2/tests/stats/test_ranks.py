"""B07 known answers for the mid-rank counters in ``chronos2.stats.ranks``.

The definitions are fixed in the B07 spec, before any code (V2-D25 rule 2).
With ``G`` / ``L`` / ``E`` the counts of null values strictly greater than /
strictly less than / exactly equal to ``obs`` and ``B`` the null size:

* upper-tail p-value  ``(1 + G + 0.5*E) / (1 + B)``
* lower-tail p-value  ``(1 + L + 0.5*E) / (1 + B)``
* percentile rank     ``100 * (L + 0.5*E) / B``
* strict rank         ``100 * L / B`` (the artefact; never for decisions)

Ties are exact float64 equality, no tolerance. NaN anywhere raises; B == 0
raises.
"""

import math
from fractions import Fraction

import numpy as np
import pytest
from scipy.stats import kstest

from chronos2.stats.ranks import (
    p_lower,
    p_upper,
    percentile_rank,
    strict_percentile_rank,
)

# --------------------------------------------------------------- by hand


def test_no_ties_obs_between():
    # null = [1,2,3,4], obs = 2.5 -> G=2, L=2, E=0
    null = [1.0, 2.0, 3.0, 4.0]
    assert p_upper(null, 2.5) == 3 / 5
    assert p_upper(null, 2.5) == 0.6
    assert percentile_rank(null, 2.5) == 50.0


def test_ties_in_the_middle():
    # null = [1,2,2,3], obs = 2 -> G=1, L=1, E=2
    null = [1.0, 2.0, 2.0, 3.0]
    assert p_upper(null, 2.0) == (1 + 1 + 1) / 5
    assert p_upper(null, 2.0) == 0.6
    assert percentile_rank(null, 2.0) == 50.0
    assert strict_percentile_rank(null, 2.0) == 25.0


def test_everything_tied_is_about_one_half():
    # null = [5]*999, obs = 5 -> p_upper = (1 + 0 + 499.5) / 1000
    null = [5.0] * 999
    assert p_upper(null, 5.0) == (1 + 0 + 499.5) / 1000
    assert p_upper(null, 5.0) == 0.5005


def test_never_zero():
    # null = [0]*999, obs = 1 -> p_upper = 1/1000
    null = [0.0] * 999
    assert p_upper(null, 1.0) == 1 / 1000
    assert p_upper(null, 1.0) == 0.001
    assert p_upper(null, 1.0) > 0


def test_lower_tail_mirrors_upper_by_hand():
    # Derived from the definitions: L takes the place of G.
    assert p_lower([1.0, 2.0, 3.0, 4.0], 2.5) == 0.6
    assert p_lower([1.0, 2.0, 2.0, 3.0], 2.0) == 0.6
    assert p_lower([0.0] * 999, 1.0) == (1 + 999) / 1000
    assert p_lower([0.0] * 999, -1.0) == 0.001


def _exact(p: float, b: int) -> Fraction:
    """The exact rational a returned p-value stands for, with no tolerance.

    Every p-value here is ``k / (2 * (1 + B))`` for an integer ``k``. Recover
    the nearest such rational, then require ``p`` to be *exactly* its
    correctly rounded float, so an implementation off by even one unit in the
    last place fails.
    """
    q = Fraction(p).limit_denominator(2 * (1 + b))
    assert (2 * (1 + b)) % q.denominator == 0
    assert p == float(q)
    return q


def test_upper_plus_lower_identity_on_200_tied_draws():
    # p_upper + p_lower == (2 + B) / (1 + B) for any input: 200 random
    # integer-valued draws with heavy ties, seed 7.
    #
    # The identity is exact arithmetic, so it is checked in exact arithmetic.
    # Adding the two rounded floats can miss (2 + B) / (1 + B) by one unit in
    # the last place (B = 41: 0.13095238095238096 + 0.8928571428571429), which
    # no correctly rounded implementation can avoid; see the B07 report.
    rng = np.random.default_rng(7)
    for _ in range(200):
        b = int(rng.integers(1, 50))
        null = rng.integers(0, 4, size=b).astype(np.float64)
        obs = float(rng.integers(0, 4))
        up = _exact(p_upper(null, obs), b)
        lo = _exact(p_lower(null, obs), b)
        assert up + lo == Fraction(2 + b, 1 + b)


# --------------------------------------------------------------- errors


def test_nan_in_null_raises():
    with pytest.raises(ValueError, match="NaN"):
        p_upper([1.0, math.nan, 3.0], 2.0)
    for fn in (p_lower, percentile_rank, strict_percentile_rank):
        with pytest.raises(ValueError, match="NaN"):
            fn([1.0, math.nan, 3.0], 2.0)


def test_nan_obs_raises():
    for fn in (p_upper, p_lower, percentile_rank, strict_percentile_rank):
        with pytest.raises(ValueError, match="NaN"):
            fn([1.0, 2.0, 3.0], math.nan)


def test_empty_null_raises():
    for fn in (p_upper, p_lower, percentile_rank, strict_percentile_rank):
        with pytest.raises(ValueError, match="empty"):
            fn([], 1.0)


# --------------------------------------------------------------- uniformity


def test_uniform_under_the_null_seed_11():
    # 5,000 worlds from one default_rng(11); in each, null = 999 standard
    # normals, then obs = 1 standard normal. Mean in [0.484, 0.517] and KS
    # distance from uniform below 0.03.
    rng = np.random.default_rng(11)
    ps = np.empty(5000)
    for i in range(5000):
        null = rng.standard_normal(999)
        obs = float(rng.standard_normal())
        ps[i] = p_upper(null, obs)
    assert 0.484 <= ps.mean() <= 0.517
    assert kstest(ps, "uniform").statistic < 0.03

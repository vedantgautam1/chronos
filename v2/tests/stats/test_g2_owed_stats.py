"""B22B: the `stats` survivors G2's sabotage run marked "test owed" (11 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change; where the line has moved
since, the current line too). Every test fails with its rows' change applied
and passes on the real code, except the one row shown to be an equivalent
change, which ``docs/v2/build/sabotage/G2-owed-closed.md`` lists with its reason.
The known answers below are arithmetic, worked in each docstring.
"""

from __future__ import annotations

import numpy as np
import pytest

from chronos2.stats.core import (
    block_p_from_returns,
    psr,
    sample_kurtosis,
    sample_skewness,
)
from chronos2.stats.ranks import percentile_rank


def test_psr_defaults_are_the_normal_baseline():
    """Closes `core.py:163`, increment: `0.0` -> `1.0` (default skew),
    and `core.py:163`, increment: `3.0` -> `4.0` (default kurtosis).

    The defaults must equal skew 0 and raw kurtosis 3. With them the
    denominator is sqrt(1 + 0.5 x 0.1^2) = sqrt(1.005), so at T = 101 the
    statistic is 0.1 x 10 / sqrt(1.005); the same call with skew 1 or
    kurtosis 4 gives a different number.
    """
    assert psr(0.1, 0.0, 101) == psr(0.1, 0.0, 101, skew=0.0, kurt=3.0)
    assert psr(0.1, 0.0, 101) != psr(0.1, 0.0, 101, skew=1.0)
    assert psr(0.1, 0.0, 101) != psr(0.1, 0.0, 101, kurt=4.0)


def test_block_p_of_an_empty_series_is_one():
    """Closes `core.py:132`, negate: `3` -> `-3` (`T < 3` -> `T < -3`).

    Too short to estimate dependence: p = 1. With the guard gone the empty
    series reaches ``circ_autocov``, which has no lag 0 to read."""
    assert block_p_from_returns([]) == 1.0


def test_block_p_cap_floor_is_one():
    """Closes `core.py:140`, increment: `1.0` -> `2.0` (`cap = max(1.0, T / cap_divisor)`).

    A sine of period 60 sampled 60 times: its autocorrelations sit outside the
    white-noise band at lag 1, so the mean block is clamped by the cap. With
    ``cap_divisor = 60`` the cap is max(1, 60/60) = 1, so p = 1/1 = 1. A floor
    of 2 would make it 1/2.
    """
    x = np.sin(2 * np.pi * np.arange(60) / 60)
    assert block_p_from_returns(x, cap_divisor=60) == 1.0


def test_kurtosis_of_two_points():
    """Closes `core.py:211` (now 213), comparison 1: `r.size < 2` -> `r.size <= 2`,
    and `core.py:211` (now 213), increment: `2` -> `3`.

    Two points 0 and 1: deviations +-0.5, m2 = 0.25, m4 = 0.0625, raw kurtosis
    m4 / m2^2 = 1.0 (not the normal default 3.0)."""
    assert sample_kurtosis([0.0, 1.0]) == pytest.approx(1.0, abs=1e-12)


def test_kurtosis_of_an_empty_series_is_the_normal_default():
    """Closes `core.py:211` (now 213), negate: `2` -> `-2` (`r.size < -2`).
    An empty series has no kurtosis to measure: the normal 3.0."""
    assert sample_kurtosis([]) == 3.0


def test_kurtosis_of_a_constant_series_is_the_normal_default():
    """Closes `core.py:212` (now 214), return None: `return 3.0` -> `return None`."""
    assert sample_kurtosis([2.0, 2.0, 2.0]) == 3.0


@pytest.mark.parametrize("series", [[2.0, 2.0, 2.0], []])
def test_skewness_of_a_flat_or_empty_series_is_zero(series):
    """Closes `core.py:199` (now 201), Or: `r.size < 2 or r.std() == 0` -> `... and ...`."""
    assert sample_skewness(series) == 0.0


def test_a_two_dimensional_null_is_refused():
    """Closes `ranks.py:34`, remove raise:
    `raise ValueError(f"null must be one-dimensional, got shape {values.shape}")`."""
    with pytest.raises(ValueError, match=r"null must be one-dimensional, got shape \(2, 2\)"):
        percentile_rank(np.zeros((2, 2)), 0.0)

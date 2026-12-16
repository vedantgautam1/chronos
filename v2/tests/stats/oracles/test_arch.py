"""B08 — our Newey–West and stationary bootstrap against Kevin Sheppard's ``arch``.

``arch`` is a test-only oracle (the ``oracles`` dependency group); nothing
under ``v2/src/`` may import it (``tests/test_oracles_are_test_only.py``).

Convention mapping, Newey–West (sorted out before the tolerance, as the spec
asks; read in ``arch/covariance/kernel.py``, arch 9.0.0):

* **Mean removed: yes, on both sides.** ``arch.covariance.kernel.Bartlett``
  defaults to ``center=True`` (``x - x.mean(0)``); our ``newey_west`` demeans
  inside as well. The spec feeds ours ``B - mean(B)``, and arch gets B itself
  and centres it. Demeaning twice changes nothing but rounding.
* **Scaling: population, divide by T.** arch divides every autocovariance by
  ``nobs - df_adjust`` with ``df_adjust=0`` by default, i.e. T; ours divides by
  T (Newey & West 1987 Eq 5). Neither uses T - 1 or T - j.
* **Weights: the same Bartlett kernel.** arch's bounded-support kernels give lag
  j the weight ``1 - j/(bandwidth + 1)``; ours is ``1 - j/(m + 1)``. So arch's
  ``bandwidth`` is our lag ``m``, and ``bandwidth=0`` is the plain variance.
* **The number compared:** arch's ``cov.long_run`` (short-run plus both
  one-sided sums), a 1x1 matrix for one series.

Stationary bootstrap: arch's ``StationaryBootstrap(block_size, x, seed=...)``
takes the **mean block length** and uses ``p = 1/block_size``, so it gets
``1/p`` with p from our ``block_p_from_returns(B)``. Variance of the mean is
measured as v1's probe does (``tests/stats/test_politis_romano_1994.py``):
``N * mean((mean* - mean(B))**2)``, the scale of ``var(sqrt(N) * Xbar*)`` that
``pr_lemma1_variance`` returns. "Agree within 6% of each other" is checked
against the smaller of the two, the stricter reading.
"""

import numpy as np
import pytest
from _series import series_b
from arch.bootstrap import StationaryBootstrap
from arch.covariance.kernel import Bartlett

from chronos2.stats.core import (
    block_p_from_returns,
    newey_west,
    pr_lemma1_variance,
    stationary_bootstrap_indices,
)

RESAMPLES = 40_000
BAND = 0.06


@pytest.mark.parametrize("m", [0, 4, 12])
def test_newey_west_equals_arch_bartlett_long_run_variance(m):
    b = series_b()
    ours = newey_west(b - b.mean(), m)
    theirs = float(np.squeeze(Bartlett(b, bandwidth=m).cov.long_run))
    assert abs(ours - theirs) <= 1e-10 * abs(theirs), (m, ours, theirs)


def _ours_bootstrap_variance(b, p):
    rng = np.random.default_rng(301)
    n = b.size
    means = np.empty(RESAMPLES)
    for r in range(RESAMPLES):
        means[r] = b[stationary_bootstrap_indices(n, p, rng)].mean()
    return n * np.mean((means - b.mean()) ** 2)


def _arch_bootstrap_variance(b, p):
    bs = StationaryBootstrap(1.0 / p, b, seed=302)
    means = np.empty(RESAMPLES)
    for r, (pos, _kw) in enumerate(bs.bootstrap(RESAMPLES)):
        means[r] = pos[0].mean()
    return b.size * np.mean((means - b.mean()) ** 2)


def test_stationary_bootstrap_variance_agrees_with_arch_and_lemma1():
    b = series_b()
    p = block_p_from_returns(b)
    want = pr_lemma1_variance(b, p)
    ours = _ours_bootstrap_variance(b, p)
    theirs = _arch_bootstrap_variance(b, p)
    assert abs(ours - theirs) <= BAND * min(ours, theirs), (ours, theirs)
    assert abs(ours - want) <= BAND * want, (ours, want)
    assert abs(theirs - want) <= BAND * want, (theirs, want)

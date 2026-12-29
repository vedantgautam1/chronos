"""B07: the floating-point tie case (V2-D21 known answer (a)).

Re-implemented from scratch from the idea in the published reproducer. Every
null sum is the same number mathematically -- a re-ordering of the same 60
trade returns -- so the true rank of ``obs`` is exactly the middle. Floating-
point summation makes some orderings land a hair above or below, and a strict
``<`` count reads that rounding noise as a signal; exact mid-rank does not.

The construction is frozen by the spec (sizes, seed, ``numpy.sum``): one
``numpy.random.default_rng(23)``; 2,000 worlds; ``x`` = 60 normals (mean 0,
sd 0.01); ``obs = float(numpy.sum(x))``; null = ``float(numpy.sum(x[perm]))``
for 500 permutations from the same generator. The bounds were written before
the construction was first run.
"""

import numpy as np
import pytest

from chronos2.stats.ranks import percentile_rank, strict_percentile_rank

WORLDS = 2000
TRADES = 60
PERMS = 500


@pytest.fixture(scope="module")
def tie_case():
    rng = np.random.default_rng(23)
    strict = np.empty(WORLDS)
    mid = np.empty(WORLDS)
    equal_share = np.empty(WORLDS)
    for w in range(WORLDS):
        x = rng.normal(0.0, 0.01, TRADES)
        obs = float(np.sum(x))
        null = np.empty(PERMS)
        for k in range(PERMS):
            perm = rng.permutation(TRADES)
            null[k] = float(np.sum(x[perm]))
        strict[w] = strict_percentile_rank(null, obs)
        mid[w] = percentile_rank(null, obs)
        equal_share[w] = np.count_nonzero(null == obs) / PERMS
    return strict.mean(), mid.mean(), equal_share.mean()


def test_strict_rank_shows_the_artefact(tie_case):
    strict_mean, _, _ = tie_case
    assert strict_mean < 45


def test_mid_rank_is_centred(tie_case):
    _, mid_mean, _ = tie_case
    assert 49 <= mid_mean <= 51


def test_enough_exact_ties(tie_case):
    _, _, equal_mean = tie_case
    assert equal_mean >= 0.05

"""B20: touchstone T-e, the laundering demo -- the one touchstone that runs now.

It is pure arithmetic on v1's committed returns of the 280-point sweep's
winner, with B06's functions. The numbers are B20's spec's known answers
(computed from v1's file with v1's functions on 16 Nov), each to 1e-12.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

import chronos2.fixtures as fixtures_package
from chronos2.stats.core import dsr, per_bar_sharpe, sample_kurtosis, sample_skewness

FIXTURE = Path(fixtures_package.__file__).resolve().parent / "touchstones" / "te_laundering_winner.json"

V = 8.659587301602424e-05
N_NAIVE = 1.0001
N_HONEST = 280
TOL = 1e-12


@pytest.fixture(scope="module")
def returns() -> np.ndarray:
    return np.asarray(json.loads(FIXTURE.read_text(encoding="utf-8"))["returns"], dtype=float)


def test_the_returns_and_their_moments(returns):
    assert returns.size == 4344
    assert per_bar_sharpe(returns) == pytest.approx(0.0024061391952578497, abs=TOL, rel=0)
    assert sample_skewness(returns) == pytest.approx(0.7203182819604969, abs=TOL, rel=0)
    # raw kurtosis, not excess
    assert sample_kurtosis(returns) == pytest.approx(16.842229132109118, abs=TOL, rel=0)


def test_the_two_laundering_numbers(returns):
    sharpe, skew, kurt = per_bar_sharpe(returns), sample_skewness(returns), sample_kurtosis(returns)
    one_try = dsr(sharpe, T=returns.size, V=V, N=N_NAIVE, skew=skew, kurt=kurt)
    honest = dsr(sharpe, T=returns.size, V=V, N=N_HONEST, skew=skew, kurt=kurt)
    assert one_try == pytest.approx(0.563048882547666, abs=TOL, rel=0)
    assert honest == pytest.approx(0.05423064441493044, abs=TOL, rel=0)
    # the point of the demo, in v1's honest two-part form
    assert one_try > honest
    assert honest < 0.95


def test_default_skew_and_kurtosis_give_a_different_answer(returns):
    """So the test above cannot pass on the wrong call."""
    sharpe = per_bar_sharpe(returns)
    one_try = dsr(sharpe, T=returns.size, V=V, N=N_NAIVE)
    honest = dsr(sharpe, T=returns.size, V=V, N=N_HONEST)
    assert round(float(one_try), 5) == 0.56300
    assert round(float(honest), 5) == 0.05438
    assert abs(one_try - 0.563048882547666) > 1e-6
    assert abs(honest - 0.05423064441493044) > 1e-6

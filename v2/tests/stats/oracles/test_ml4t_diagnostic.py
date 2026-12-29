"""B08 — our PSR/DSR against ``ml4t-diagnostic``'s deflated Sharpe ratio.

``ml4t-diagnostic`` is a test-only oracle; nothing under ``v2/src/`` may
import it.

The four checks, and their expected results, are the spec's (amended 16 Dec
2026, the founder's decision on B08's halt, option (a)); none is derived here.

Convention mapping (read in ``ml4t/diagnostic/evaluation/stats/``,
ml4t-diagnostic 0.2.1, ``deflated_sharpe_ratio.py``, ``sharpe_inference.py``,
``moments.py``):

* Its Sharpe is ``mean / std(ddof=1)``, the same as our ``per_bar_sharpe``.
  Its skewness and Pearson kurtosis use the population second moment, the
  same as our ``sample_skewness`` / ``sample_kurtosis`` (scipy, ``bias=True``).
* Its z-score is ``(SR - SR0) / sigma``, with
  ``sigma**2 = [a - b*g3*SR0 + c*(g4 - 1)/4*SR0**2] / T``: **T, not T - 1**,
  and the moments are evaluated at the **threshold** SR0 (benchmark plus
  expected maximum), not at the observed SR. Ours is
  ``Phi((SR - SR0) * sqrt(T - 1) / sqrt(1 - g3*SR + (g4 - 1)/4*SR**2))``.
* ``a, b, c`` are 1 when the lag-1 autocorrelation rho is 0; otherwise
  ``a = (1 + rho)/(1 - rho)``. **Its raw-returns default takes rho from the
  series** (``np.corrcoef(r[:-1], r[1:])``); pass ``autocorrelation=0.0`` for
  the i.i.d. form, the one comparable with ours (checks 1-3). Check 4 pins
  the default as the trap on record (BUILD_NOTES §2).
* With N > 1 its threshold is ``sqrt(V) * E[max of N normals]``, the same
  formula as our ``sr_star``, computed from N with no cap; the variance is
  multiplied by the square of a shrink factor read from a table that stops at
  N = 100 (``get_variance_rescaling_factor``). Only the factor is capped
  (check 2).
"""

import numpy as np
import pytest
from ml4t.diagnostic.evaluation.stats.deflated_sharpe_ratio import (
    deflated_sharpe_ratio,
    deflated_sharpe_ratio_from_statistics,
)
from ml4t.diagnostic.evaluation.stats.sharpe_inference import (
    get_variance_rescaling_factor,
)
from scipy.stats import norm

from chronos2.stats.core import (
    per_bar_sharpe,
    psr,
    sample_kurtosis,
    sample_skewness,
    sr_star,
)

V = 1e-4


def series_a() -> np.ndarray:
    """The spec's series A: 2,000 normals, mean 2e-4, sd 1e-2, seed 101."""
    return np.random.default_rng(101).normal(2e-4, 1e-2, 2000)


def _skewed_variant(a: np.ndarray) -> np.ndarray:
    """A with its largest 1% of values doubled, then rescaled to A's mean and
    standard deviation: same mean, sd and length, different skew and kurtosis.
    Rescaling with ddof=1 also matches the ddof=0 sd, as the length is equal."""
    x = a.copy()
    top = np.argsort(x)[-(x.size // 100):]
    x[top] *= 2.0
    return (x - x.mean()) / x.std(ddof=1) * a.std(ddof=1) + a.mean()


def _ours_at_n1(r: np.ndarray) -> float:
    """Our DSR at N = 1 against zero: PSR with the series' own skew and kurtosis."""
    return float(psr(per_bar_sharpe(r), 0.0, r.size, sample_skewness(r), sample_kurtosis(r)))


def _ml4t_iid(r: np.ndarray) -> float:
    return deflated_sharpe_ratio(r, benchmark_sharpe=0.0, autocorrelation=0.0).probability


# ---------------------------------------------------------------------------
# Check 1: it ignores skew and kurtosis when testing against zero.
# ---------------------------------------------------------------------------


def test_check1_ml4t_ignores_skew_and_kurtosis_at_zero_ours_does_not():
    a = series_a()
    m = _skewed_variant(a)
    # The two series really differ only in their higher moments.
    assert m.size == a.size
    assert abs(m.mean() - a.mean()) <= 1e-15
    assert abs(m.std(ddof=1) - a.std(ddof=1)) <= 1e-15
    assert abs(sample_skewness(m) - sample_skewness(a)) > 0.1
    assert abs(sample_kurtosis(m) - sample_kurtosis(a)) > 0.1

    theirs_a, theirs_m = _ml4t_iid(a), _ml4t_iid(m)
    assert abs(theirs_a - theirs_m) <= 1e-12, (theirs_a, theirs_m)
    assert abs(theirs_a - 0.3785060954502793) <= 1e-12, theirs_a  # tick 1's measurement

    ours_a, ours_m = _ours_at_n1(a), _ours_at_n1(m)
    # "Ours differ": far outside the 1e-12 within which ml4t's two agree.
    assert abs(ours_a - ours_m) > 1e-6, (ours_a, ours_m)


# ---------------------------------------------------------------------------
# Check 2: its table stops at N = 100, for the variance-shrink factor only.
# ---------------------------------------------------------------------------


# Check 2 is run with the function that takes statistics (V is given, not
# measured), SR and T from series A. The spec does not say which skew and
# kurtosis go with them, and away from zero they move the value, so both
# readings are checked: the function's defaults (skew 0, kurtosis 3 -- the
# form tick 1's quoted numbers come from) and A's own moments.
MOMENTS = ("defaults", "series_a")


def _moments(which: str) -> tuple[float, float]:
    if which == "defaults":
        return 0.0, 3.0
    a = series_a()
    return sample_skewness(a), sample_kurtosis(a)


def _ml4t_from_stats_on_a(n: int, which: str) -> float:
    a = series_a()
    g3, g4 = _moments(which)
    return deflated_sharpe_ratio_from_statistics(
        observed_sharpe=per_bar_sharpe(a),
        n_samples=a.size,
        n_trials=n,
        variance_trials=V,
        benchmark_sharpe=0.0,
        skewness=g3,
        excess_kurtosis=g4 - 3.0,
        autocorrelation=0.0,
    ).probability


def test_check2_shrink_factor_is_capped_at_n100():
    f100 = get_variance_rescaling_factor(100)
    f1000 = get_variance_rescaling_factor(1000)
    assert abs(f1000 - f100) <= 1e-12, (f100, f1000)
    assert abs(f100 - 0.42942) <= 5e-6, f100  # tick 1: 0.42942 at both


@pytest.mark.parametrize("which", MOMENTS)
def test_check2_dsr_at_n1000_rebuilds_from_n1000_threshold_and_n100_factor(which):
    a = series_a()
    sr, T = per_bar_sharpe(a), a.size
    g3, g4 = _moments(which)
    # N = 1,000's expected maximum: sqrt(V) * E[max of 1,000 normals] (our sr_star).
    thr = float(sr_star(V, 1000))
    # N = 100's factor.
    f100 = get_variance_rescaling_factor(100)
    var = (1.0 - g3 * thr + (g4 - 1.0) / 4.0 * thr**2) / T * f100**2
    rebuilt = float(norm.cdf((sr - thr) / np.sqrt(var)))

    theirs = _ml4t_from_stats_on_a(1000, which)
    assert abs(theirs - rebuilt) <= 1e-12, (theirs, rebuilt)


@pytest.mark.parametrize("which", MOMENTS)
def test_check2_dsr_at_n1000_is_not_dsr_at_n100_why_the_original_check_was_wrong(which):
    at_100 = _ml4t_from_stats_on_a(100, which)
    at_1000 = _ml4t_from_stats_on_a(1000, which)
    assert abs(at_1000 - at_100) > 1e-12, (at_100, at_1000)
    if which == "defaults":
        # Tick 1: 3.96e-4 at N = 100 against 1.98e-5 at N = 1,000.
        assert abs(at_100 - 3.96e-4) <= 0.005e-4, at_100
        assert abs(at_1000 - 1.98e-5) <= 0.005e-5, at_1000


# ---------------------------------------------------------------------------
# Check 3: T, not T - 1, and variance at the threshold.
# ---------------------------------------------------------------------------


def test_check3_ml4t_at_n1_is_phi_sr_sqrt_t_ours_is_the_psr_form():
    a = series_a()
    sr, T = per_bar_sharpe(a), a.size
    g3, g4 = sample_skewness(a), sample_kurtosis(a)

    theirs = _ml4t_iid(a)
    assert abs(theirs - norm.cdf(sr * np.sqrt(T))) <= 1e-9, theirs
    assert abs(theirs - 0.378506) <= 5e-7, theirs  # tick 1

    ours = _ours_at_n1(a)
    ours_formula = norm.cdf(sr * np.sqrt(T - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr**2))
    assert abs(ours - ours_formula) <= 1e-12, (ours, ours_formula)
    assert abs(ours - theirs) > 1e-9, (ours, theirs)


# ---------------------------------------------------------------------------
# Check 4: the trap on record, its default corrects for autocorrelation.
# ---------------------------------------------------------------------------


def test_check4_ml4t_default_scales_by_lag1_autocorrelation_the_trap():
    a = series_a()
    sr, T = per_bar_sharpe(a), a.size
    rho = float(np.corrcoef(a[:-1], a[1:])[0, 1])

    theirs = deflated_sharpe_ratio(a, benchmark_sharpe=0.0).probability  # no autocorrelation=
    expected = norm.cdf(sr * np.sqrt(T) * np.sqrt((1 - rho) / (1 + rho)))
    assert abs(theirs - expected) <= 1e-9, (theirs, expected)
    assert abs(theirs - 0.382813) <= 5e-7, theirs  # the spec's value on series A

    # Neither check 3's value nor ours.
    assert abs(theirs - _ml4t_iid(a)) > 1e-9
    ours = _ours_at_n1(a)
    assert abs(ours - 0.378527) <= 5e-7, ours
    assert abs(theirs - ours) > 1e-9

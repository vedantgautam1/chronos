"""B08 — our per-bar Sharpe against ``quantstats``.

``quantstats`` is a test-only oracle; nothing under ``v2/src/`` may import it.

Convention mapping (read in ``quantstats/stats.py``, quantstats 0.0.86):
``sharpe(returns, rf=0, periods=252)`` is ``mean / std(ddof=1) * sqrt(periods)``
on the prepared returns. With rf = 0 nothing is subtracted; our
``per_bar_sharpe`` is ``mean / std(ddof=1)``, so the two differ only by the
annualisation factor. Series A is passed as a pandas Series on a daily UTC
index, the shape quantstats expects.

The trap on record (BUILD_NOTES §2): every quantstats function defaults to a
252-day year. Called without ``periods``, its Sharpe is ours times sqrt(252),
i.e. ``sqrt(252/365)`` of the crypto-correct value.
"""

import numpy as np
import pandas as pd
import quantstats as qs

from chronos2.stats.core import per_bar_sharpe


def series_a() -> np.ndarray:
    """The spec's series A: 2,000 normals, mean 2e-4, sd 1e-2, seed 101."""
    return np.random.default_rng(101).normal(2e-4, 1e-2, 2000)


def _series():
    a = series_a()
    idx = pd.date_range("2020-01-01", periods=a.size, freq="D", tz="UTC")
    return a, pd.Series(a, index=idx)


def test_quantstats_sharpe_with_periods_365_equals_ours_annualised():
    a, s = _series()
    ours = per_bar_sharpe(a) * np.sqrt(365)
    theirs = qs.stats.sharpe(s, periods=365)
    assert abs(theirs - ours) <= 1e-9, (theirs, ours)


def test_quantstats_default_periods_is_252_the_trap_on_record():
    _, s = _series()
    with_365 = qs.stats.sharpe(s, periods=365)
    default = qs.stats.sharpe(s)
    assert abs(default - with_365 * np.sqrt(252 / 365)) <= 1e-9, (default, with_365)

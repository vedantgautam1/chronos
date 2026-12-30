"""B22A: a constant return series has Sharpe 0 (V2-D66, G2 "Smaller things").

Rounding leaves a constant series a standard deviation of about 1e-19, not
exactly 0, so a "zero std" test never fired and the Sharpe came out near
6e15. The v1 comparison tests (``test_v1_parity.py``) are unchanged: their
inputs are random, never constant.
"""

from __future__ import annotations

import math

from chronos2.stats.core import per_bar_sharpe


def test_a_constant_nonzero_series_has_sharpe_zero():
    assert per_bar_sharpe([0.001] * 1000) == 0.0


def test_a_constant_zero_series_has_sharpe_zero():
    assert per_bar_sharpe([0.0] * 10) == 0.0


def test_a_nearly_constant_series_is_not_zero():
    got = per_bar_sharpe([0.001] * 999 + [0.0011])
    assert math.isfinite(got)
    assert got > 0.0

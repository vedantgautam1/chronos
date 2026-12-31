"""Volatility targeting, Carver's method (B50; BUILD_NOTES §3).

``contracts = forecast / 10 x cash_vol_target / contract_vol``, with
``cash_vol_target = capital x annual_vol_target / sqrt(bars per year)``.

**Divide by the square root of the number of bars per year:** sqrt(365) for
daily crypto bars, sqrt(8,760) for hourly ones (and then the target and the
contract's volatility are both per hour). Never Carver's 16 (sqrt(256)), which
is right only for business days and oversizes daily crypto by 19.4%. Only the
two crypto bar sizes are accepted, so 16 can't be passed in.
"""

from __future__ import annotations

import math

BARS_PER_YEAR = {"daily": 365, "hourly": 8760}
FORECAST_SCALE = 10  # Carver: an average absolute forecast of 10


def cash_vol_target(capital, annual_vol_target: float, bars: str) -> float:
    """The cash volatility to target per bar. ``capital`` comes from configuration."""
    if not isinstance(bars, str) or bars not in BARS_PER_YEAR:
        raise ValueError(f"bars must be one of {sorted(BARS_PER_YEAR)}, not {bars!r}")
    if not annual_vol_target > 0:
        raise ValueError("annual_vol_target must be positive")
    return float(capital) * annual_vol_target / math.sqrt(BARS_PER_YEAR[bars])


def voltarget_contracts(forecast: float, cash_vol_target_value: float, contract_vol: float) -> float:
    """Contracts (unrounded) for a forecast, given one contract's value volatility
    per bar, in the same bar unit as the target."""
    if not contract_vol > 0:
        raise ValueError("contract_vol must be positive")
    return forecast / FORECAST_SCALE * cash_vol_target_value / contract_vol

"""The size: the smallest of three limits, then contracts (B50).

``r = min(r_formula, r_boot, r_kelly_cap)``, and the result names which one
bound. A strategy with non-positive mean R has no theta and no size: refused.
The risk limits come from the protected file and real sizing refuses while any
is null (``RiskLimitNotSet``); tests pass their own.

To contracts: ``floor(r x capital / risk_per_contract)``, where
``risk_per_contract`` = stop distance x contract multiplier + round-trip costs
per contract (B16's venue schedule supplies the multiplier and fees). Zero
contracts: the trade is **skipped** and counted (P-14(a) is still open; "skip" is
v0's answer and is reported, not hidden). Above the venue's maximum order:
refused. Money is ``Decimal`` and always comes from configuration.

This module returns numbers. It never places an order (hard rule 1).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, Decimal

from chronos2.core.protected import RiskLimits, load_risk
from chronos2.themis.bootstrap_check import N_PATHS, r_boot
from chronos2.themis.kelly import r_kelly_cap
from chronos2.themis.ruin import check_sizable, r_formula, theta


@dataclass(frozen=True)
class Size:
    r: float  # the fraction of capital risked per trade
    binding: str  # "formula", "bootstrap" or "kelly"
    r_formula: float
    r_boot: float
    r_kelly_cap: float


def choose_size(r_formula_value: float, r_boot_value: float, r_kelly_cap_value: float) -> Size:
    """The smallest of the three; on a tie the first named binds."""
    named = [("formula", r_formula_value), ("bootstrap", r_boot_value), ("kelly", r_kelly_cap_value)]
    binding, r = min(named, key=lambda item: item[1])
    return Size(r, binding, r_formula_value, r_boot_value, r_kelly_cap_value)


def size_strategy(
    results, *, seed, limits: RiskLimits | None = None, n_paths: int = N_PATHS, mean_block=None
) -> Size:
    """The risk per trade for a strategy's own R results, under the protected
    risk limits (or the ``limits`` given)."""
    limits = (load_risk() if limits is None else limits).require()
    check_sizable(results)  # refuses a non-positive mean, with the reason
    eps, cushion = limits.accepted_ruin_probability, limits.cushion
    return choose_size(
        r_formula(theta(results), cushion=cushion, epsilon=eps),
        r_boot(
            results,
            epsilon=eps,
            cushion=cushion,
            horizon=limits.horizon_trades,
            n_paths=n_paths,
            mean_block=mean_block,
            seed=seed,
        ),
        r_kelly_cap(results),
    )


class OrderTooLarge(ValueError):
    """More contracts than the venue's maximum order."""


@dataclass
class Skips:
    """Trades skipped because the size came to zero contracts."""

    count: int = 0
    reasons: list[str] = field(default_factory=list)

    def add(self, reason: str) -> None:
        self.count += 1
        self.reasons.append(reason)


def _money(name: str, value) -> Decimal:
    if not isinstance(value, Decimal):
        raise TypeError(f"{name} is money and must be a Decimal from configuration")
    return value


def risk_per_contract(stop_distance: Decimal, multiplier: Decimal, round_trip_cost: Decimal) -> Decimal:
    """Stop distance x contract multiplier + round-trip costs, per contract."""
    _money("stop_distance", stop_distance)
    _money("multiplier", multiplier)
    _money("round_trip_cost", round_trip_cost)
    return stop_distance * multiplier + round_trip_cost


def contracts_for(r: float, *, capital: Decimal, risk_per_contract: Decimal, max_contracts: int, skips: Skips) -> int:
    """``floor(r x capital / risk_per_contract)``; zero is a counted skip; above
    ``max_contracts`` (the venue's maximum order) is refused."""
    capital = _money("capital", capital)
    per = _money("risk_per_contract", risk_per_contract)
    if not (r > 0 and capital > 0 and per > 0):
        raise ValueError("r, capital and risk per contract must be positive")
    at_risk = Decimal(repr(r)) * capital
    n = int((at_risk / per).to_integral_value(rounding=ROUND_FLOOR))
    if n == 0:
        skips.add(f"{at_risk} at risk is less than one contract's {per}")
        return 0
    if n > max_contracts:
        raise OrderTooLarge(f"{n} contracts is above the venue's maximum order of {max_contracts}")
    return n

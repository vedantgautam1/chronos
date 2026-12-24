"""Positive components are expenses. Negative funding or basis is income."""

from collections.abc import Sequence
from dataclasses import InitVar, dataclass
from decimal import Decimal

from .venue import Venue, _check_count


@dataclass(frozen=True)
class _Exposure:
    venue: Venue
    notional_hours: Decimal


@dataclass(frozen=True)
class CostBreakdown:
    commission: Decimal
    exchange_fee: Decimal
    regulatory_fee: Decimal
    spread: Decimal
    slippage: Decimal
    funding: Decimal
    basis: Decimal
    # Stress needs exposure even when the observed rates sum to zero.
    # Keep it out of the seven ledger columns and their totals.
    exposure: InitVar[_Exposure | None] = None

    def __post_init__(self, exposure):
        object.__setattr__(self, "_exposure", exposure)


def price_trade(
    venue: Venue,
    side: str,
    contracts: int,
    entry_price: Decimal,
    exit_price: Decimal,
    hours_held: int,
    half_spread: Decimal,
    slippage_per_side: Decimal,
    funding_rate_path: Sequence[Decimal],
    basis_at_entry: Decimal,
    basis_at_exit: Decimal,
) -> CostBreakdown:
    """Price a round trip against spot. Basis is futures minus spot in price
    units. Each hourly rate is a signed fraction of entry notional paid by
    longs. Supply an empty path for a contract without funding.
    """
    _check_count(contracts)
    if side not in ("long", "short"):
        raise ValueError("expected long or short")
    if type(hours_held) is not int or hours_held < 0:
        raise ValueError("hours_held must count hourly accruals")
    expected = hours_held if venue.funding == "hourly" else 0
    if len(funding_rate_path) != expected:
        raise ValueError(f"expected {expected} funding rates")
    for amount in (
        entry_price,
        exit_price,
        half_spread,
        slippage_per_side,
        basis_at_entry,
        basis_at_exit,
        *funding_rate_path,
    ):
        if not isinstance(amount, Decimal) or not amount.is_finite():
            raise ValueError("prices, costs and rates must be finite Decimals")
    if min(entry_price, exit_price) <= 0 or min(half_spread, slippage_per_side) < 0:
        raise ValueError("expected positive prices and nonnegative execution costs")

    direction = 1 if side == "long" else -1
    quantity = contracts * venue.multiplier
    notional = quantity * entry_price
    return CostBreakdown(
        commission=2 * contracts * venue.commission,
        exchange_fee=2 * contracts * venue.exchange_fee,
        regulatory_fee=2 * contracts * venue.regulatory_fee,
        spread=2 * quantity * half_spread,
        slippage=2 * quantity * slippage_per_side,
        funding=direction * notional * sum(funding_rate_path, Decimal(0)),
        basis=direction * quantity * (basis_at_entry - basis_at_exit),
        exposure=_Exposure(venue, notional * hours_held),
    )

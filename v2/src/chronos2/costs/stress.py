"""Apply one V2-D35 scenario to the original trade."""

import logging
from dataclasses import replace
from decimal import Decimal, InvalidOperation

from chronos2.core.protected import Validation

from .model import CostBreakdown


class FundingLevelNotSet(ValueError):
    """The contract has no usable protected adverse rate."""


def stress(breakdown: CostBreakdown, mode: str, config: Validation) -> CostBreakdown:
    """Pass core.protected.load_validation() for the protected settings."""
    if mode == "x1":
        return breakdown
    exposure = breakdown._exposure
    if mode == "x2_frictions":
        factor = Decimal(str(config.stress_friction_multiplier))
        if not factor.is_finite() or factor < 1:
            raise ValueError("invalid friction multiplier")
        return replace(
            breakdown,
            commission=breakdown.commission * factor,
            exchange_fee=breakdown.exchange_fee * factor,
            regulatory_fee=breakdown.regulatory_fee * factor,
            spread=breakdown.spread * factor,
            slippage=breakdown.slippage * factor,
            exposure=exposure,
        )
    if mode != "adverse_funding":
        raise ValueError(f"unknown stress mode {mode}")
    if exposure is None:
        raise ValueError("adverse funding requires a priced trade")
    venue = exposure.venue
    if venue.funding == "none":
        logging.getLogger(__name__).info("%s has no funding, returning x1", venue.name)
        return breakdown
    try:
        rate = Decimal(str(config.adverse_funding_hourly_rate[venue.name]))
    except (KeyError, InvalidOperation) as exc:
        raise FundingLevelNotSet(venue.name) from exc
    if not rate.is_finite() or rate < 0:
        raise FundingLevelNotSet(venue.name)
    return replace(breakdown, funding=exposure.notional_hours * rate, exposure=exposure)

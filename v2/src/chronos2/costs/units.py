"""Convert fixed round-trip fees to basis points of entry notional."""

from decimal import Decimal

from .venue import Venue


def fees_in_bps(venue: Venue, price: Decimal) -> Decimal:
    if not Decimal(price).is_finite() or price <= 0:
        raise ValueError("price must be finite and positive")
    return 2 * venue.fees_per_side(1) * 10000 / (venue.multiplier * price)

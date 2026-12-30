"""VectorBT's trades, re-priced with every cost by B16's ``price_trade`` (B43).

VectorBT decides when positions open and close; it never prices costs (every
run has ``fees=0`` and ``slippage=0``). Each trade it reports becomes a B11
``Trade`` here, priced by ``chronos2.costs.price_trade``, so the screen, the
null benchmark and the engine path all agree on what a trade cost.

**Fixed notional, fractional contracts.** A screening trade is one unit of the
configured notional at its entry price: ``q = notional / (multiplier x
entry)`` venue contracts, usually fractional (whole-contract sizing is B50's
job). B11's ``Trade.contracts`` and B16's ``price_trade`` take whole
contracts, and every B16 cost is linear in the count, so the trade is priced
as **one contract of a venue scaled by q** (multiplier and the three per-
contract fees times q; the name kept, so the adverse funding rate is found).
``Trade.contracts`` is therefore 1 = one screening unit, and every trial's
note says so (``chronos2.screen.run``).

**Spread and slippage** are fractions of price per side. The entry side pays
them at the entry price, the exit side at the exit price; ``price_trade``
takes one half-spread in price units for both sides, so it is given the
fraction times the mean of the two prices, which sums to the same.

**Funding** is charged from the trade's own hours: one hourly rate for every
hour mark ``h`` with ``entry_at <= h < exit_at``; a contract without funding
gets none. **A stop the price gapped through fills at the open**, never at the
stop (fix 2): ``exit_fill`` caps it.

Money is quantised to 1e-10 USD so that the store's exact identity ``net =
gross - seven costs`` holds in the database's numeric arithmetic too.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal

from chronos2.core.protected import Validation
from chronos2.costs.model import CostBreakdown, price_trade
from chronos2.costs.stress import stress
from chronos2.costs.venue import Venue
from chronos2.mnemosyne.result import COST_FIELDS, Trade

QUANTUM = Decimal("1e-10")
HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class CostInputs:
    """The market costs a screen charges, besides the venue's fixed fees."""

    half_spread: Decimal  # fraction of price, per side
    slippage: Decimal  # fraction of price, per side
    funding_hourly: Decimal | Mapping[datetime, Decimal]  # signed, paid by longs; per hour mark
    basis: Decimal | Mapping[datetime, Decimal] = Decimal(0)  # futures minus spot, price units
    stress: str = "x1"  # B16's mode: x1, x2_frictions, adverse_funding
    validation: Validation | None = None  # the protected settings a stress reads, passed in

    def describe(self) -> dict:
        """What enters the cost-config hash."""

        def text(value):
            if isinstance(value, Mapping):
                return {k.isoformat(): str(v) for k, v in sorted(value.items())}
            return str(value)

        return {
            "half_spread": str(self.half_spread),
            "slippage": str(self.slippage),
            "funding_hourly": text(self.funding_hourly),
            "basis": text(self.basis),
            "stress": self.stress,
            "validation_sha256": None if self.validation is None else self.validation.sha256,
        }


def money(value: Decimal) -> Decimal:
    """Quantised to 1e-10, no exponent, no signed zero."""
    return value.quantize(QUANTUM) + Decimal(0)


def to_decimal(price: float) -> Decimal:
    return Decimal(repr(float(price)))


def exit_fill(side: str, reported: float, bar_open: float) -> float:
    """A stop the price gapped through fills at the bar's open: at most the
    open for a long, at least the open for a short."""
    return min(reported, bar_open) if side == "long" else max(reported, bar_open)


def funding_path(rates, venue: Venue, entry_at: datetime, exit_at: datetime) -> list[Decimal]:
    """One hourly rate per hour mark in ``[entry_at, exit_at)``; none for a
    contract without funding. A missing hour is an error, never zero."""
    if venue.funding != "hourly":
        return []
    first = entry_at.replace(minute=0, second=0, microsecond=0)
    if first < entry_at:
        first += HOUR
    marks = []
    while first < exit_at:
        marks.append(first)
        first += HOUR
    if isinstance(rates, Mapping):
        missing = [m for m in marks if m not in rates]
        if missing:
            raise ValueError(f"no funding rate for {missing[0].isoformat()}")
        return [rates[m] for m in marks]
    return [rates] * len(marks)


def _at(value, when: datetime) -> Decimal:
    if isinstance(value, Mapping):
        if when not in value:
            raise ValueError(f"no basis for {when.isoformat()}")
        return value[when]
    return value


def scaled(venue: Venue, q: Decimal) -> Venue:
    """``venue`` with ``q`` contracts as one: B16's costs are linear in the count."""
    return replace(
        venue,
        multiplier=venue.multiplier * q,
        commission=venue.commission * q,
        exchange_fee=venue.exchange_fee * q,
        regulatory_fee=venue.regulatory_fee * q,
    )


def price_screen_trade(
    *,
    venue: Venue,
    side: str,
    notional: Decimal,
    entry_at: datetime,
    exit_at: datetime,
    entry_price: Decimal,
    exit_price: Decimal,
    exit_bar_at: datetime,
    costs: CostInputs,
) -> Trade:
    """One screening trade as a B11 ``Trade``, every cost from ``price_trade``.
    ``exit_bar_at`` is the open time of the bar the exit happened in (the
    basis is read there)."""
    q = notional / (venue.multiplier * entry_price)
    unit = scaled(venue, q)
    path = funding_path(costs.funding_hourly, venue, entry_at, exit_at)
    mean = (entry_price + exit_price) / 2
    breakdown: CostBreakdown = price_trade(
        unit, side, 1, entry_price, exit_price, len(path),
        costs.half_spread * mean, costs.slippage * mean, path,
        _at(costs.basis, entry_at), _at(costs.basis, exit_bar_at),
    )
    if costs.stress != "x1":
        if costs.validation is None:
            raise ValueError(f"stress {costs.stress!r} needs the protected settings passed in")
        breakdown = stress(breakdown, costs.stress, costs.validation)
    direction = 1 if side == "long" else -1
    parts = {name: money(getattr(breakdown, name)) for name in COST_FIELDS}
    gross = money(direction * unit.multiplier * (exit_price - entry_price))
    trade = Trade(
        entry_at=entry_at, exit_at=exit_at, side=side, contracts=1,
        entry_price=entry_price, exit_price=exit_price, gross_pnl=gross,
        **parts, net_pnl=Decimal(0),
    )
    return replace(trade, net_pnl=gross - trade.costs)


def entry_side_costs(trade: Trade) -> Decimal:
    """The part of a trade's costs paid when it opens: half the fixed fees,
    and the entry price's share of spread and slippage (each side pays them
    in proportion to its price). The rest -- the exit side, funding and
    basis -- is paid when it closes."""
    fees = (trade.commission + trade.exchange_fee + trade.regulatory_fee) / 2
    share = trade.entry_price / (trade.entry_price + trade.exit_price)
    return fees + (trade.spread + trade.slippage) * share

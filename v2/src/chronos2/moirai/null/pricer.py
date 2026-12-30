"""One open-to-open fill convention for candidate and random entries."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from chronos2.costs.model import price_trade
from chronos2.costs.venue import Venue
from chronos2.mnemosyne.result import COST_FIELDS, Trade
from chronos2.oceanus.schema import Bar
from chronos2.screen.reprice import CostInputs, _at, funding_path, to_decimal


class Pricer(Protocol):
    def price(
        self, entry_bar: int, exit_bar: int, side: str, contracts: int
    ) -> Trade: ...


@dataclass(frozen=True)
class OpenToOpenPricer:
    bars: Sequence[Bar]
    venue: Venue
    cost_inputs: CostInputs

    def __post_init__(self):
        if self.cost_inputs.stress != "x1":
            raise ValueError("B45 requires x1 costs")

    def price(self, entry_bar: int, exit_bar: int, side: str, contracts: int) -> Trade:
        if not 0 <= entry_bar < exit_bar < len(self.bars):
            raise ValueError("invalid entry or exit bar")
        first, last = self.bars[entry_bar], self.bars[exit_bar]
        a, b = first.open_time, last.open_time
        entry, exit_price = to_decimal(first.open), to_decimal(last.open)
        c = self.cost_inputs
        path = funding_path(c.funding_hourly, self.venue, a, b)
        mean = (entry + exit_price) / 2
        costs = price_trade(
            self.venue,
            side,
            contracts,
            entry,
            exit_price,
            len(path),
            c.half_spread * mean,
            c.slippage * mean,
            path,
            _at(c.basis, a),
            _at(c.basis, b),
        )
        parts = {name: getattr(costs, name) for name in COST_FIELDS}
        gross = (exit_price - entry) * self.venue.multiplier * contracts
        if side == "short":
            gross = -gross
        return Trade(
            a,
            b,
            side,
            contracts,
            entry,
            exit_price,
            gross,
            **parts,
            net_pnl=gross - sum(parts.values()),
        )

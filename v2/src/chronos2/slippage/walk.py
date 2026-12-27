"""Measure signed market impact against the first same-side trade."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, localcontext

from .tape import Tape, _positive


@dataclass(frozen=True)
class WalkResult:
    filled: bool
    size: Decimal | None = None
    vwap: Decimal | None = None
    reference: Decimal | None = None
    slippage: Decimal | None = None
    bps: Decimal | None = None


def walk_cost(
    tape: Tape,
    side: str,
    notional: Decimal,
    window_start: datetime,
    window_end: datetime,
) -> WalkResult:
    """Take only the necessary fraction of the last print. Positive cost is adverse."""
    if side not in ("buy", "sell"):
        raise ValueError("expected buy or sell")
    with localcontext() as context:
        context.prec = 50
        remaining = target = _positive(notional)
        quantity = Decimal(0)
        reference = None
        for aggressor, price, size in tape.prints(window_start, window_end):
            if aggressor != side:
                continue
            if reference is None:
                reference = price
            available = price * size
            if available < remaining:
                quantity += size
                remaining -= available
                continue
            quantity += remaining / price
            vwap = target / quantity
            cost = vwap - reference if side == "buy" else reference - vwap
            return WalkResult(
                True, quantity, vwap, reference, cost, cost * 10000 / reference
            )
    return WalkResult(False)

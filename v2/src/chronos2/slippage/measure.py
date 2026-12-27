"""Tape-only spread and impact estimates."""

from datetime import datetime
from decimal import Decimal, localcontext
from itertools import pairwise, product

import numpy as np
import pandas as pd

from .tape import Tape
from .walk import WalkResult, walk_cost

__all__ = ["Tape", "WalkResult", "effective_half_spread", "impact_curve", "walk_cost"]


def effective_half_spread(tape: Tape, window: tuple[datetime, datetime]) -> Decimal:
    """Tape-only estimate using combined base volume of adjacent opposite prints."""
    with localcontext() as context:
        context.prec = 50
        weighted = volume = Decimal(0)
        for (side, price, size), (other, next_price, next_size) in pairwise(
            tape.prints(*window)
        ):
            if side != other:
                weight = size + next_size
                weighted += abs(next_price - price) * weight
                volume += weight
        if not volume:
            raise ValueError("no adjacent opposite-aggressor trades in window")
        return weighted / (2 * volume)


def impact_curve(tape: Tape, sides, notionals, windows) -> pd.DataFrame:
    """Pool filled walks across sides and windows per notional. Count misses separately."""
    trials = list(product(sides, windows))
    rows = []
    for notional in notionals:
        samples = []
        for side, window in trials:
            walk = walk_cost(tape, side, notional, *window)
            if walk.filled:
                samples.append(float(walk.bps))
        median, p90 = np.percentile(samples, [50, 90]) if samples else (np.nan, np.nan)
        rows.append((notional, median, p90, len(trials) - len(samples)))
    return pd.DataFrame(rows, columns=["notional", "median_bps", "p90_bps", "unfilled"])

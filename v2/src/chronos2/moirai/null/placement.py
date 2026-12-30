"""Price-blind placement of half-open intervals, indexed in input order."""

from operator import index

import numpy as np


class PlacementInfeasible(ValueError):
    """No legal placement found within the retry budget."""


def place(n_bars, durations, eligible, rng):
    """Return one start per supplied duration. The last bar is exit-only."""
    return _placement(n_bars, durations, eligible, rng)[0]


def _placement(n_bars, durations, eligible, rng):
    ds = list(map(index, durations))
    mask = np.asarray(eligible, dtype=bool)
    if mask.shape != (n_bars,) or not ds or min(ds) <= 0:
        raise ValueError("expected one eligibility flag per bar and positive durations")
    slack = n_bars - 1 - sum(ds)
    if slack < 0:
        raise PlacementInfeasible("durations leave no room for the final exit")
    order = sorted(range(len(ds)), key=ds.__getitem__, reverse=True)
    for restarts in range(201):
        if 5 * sum(ds) <= 3 * n_bars:
            starts = _sparse(ds, order, mask, rng)
        else:
            starts = _dense(ds, slack, mask, rng)
        if starts is not None:
            return starts, restarts
    raise PlacementInfeasible("no legal placement after 200 restarts")


def _sparse(ds, order, mask, rng):
    # For a new duration d, an occupied [a,b) blocks starts [a-d+1,b).
    # Keep a start mask for each remaining length, updating it after each pick.
    available = {d: mask[:-d].copy() for d in set(ds)}
    starts = [0] * len(ds)
    for k in order:
        d = ds[k]
        choices = np.flatnonzero(available[d])
        if not choices.size:
            return None
        a = starts[k] = int(choices[rng.integers(choices.size)])
        for length, valid in available.items():
            valid[max(0, a - length + 1) : a + d] = False
    return starts


def _dense(ds, slack, mask, rng):
    # Sorted dividers split slack as in v1. Equal dividers allow adjacent trades.
    dividers = sorted(rng.integers(slack + 1, size=len(ds)).tolist())
    starts = [0] * len(ds)
    held = 0
    for k, gap_total in zip(rng.permutation(len(ds)).tolist(), dividers):
        start = held + gap_total
        if not mask[start]:
            return None
        starts[k] = start
        held += ds[k]
    return starts

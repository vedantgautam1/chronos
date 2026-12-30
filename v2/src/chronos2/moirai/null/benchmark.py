"""B45 matched-exposure null. The caller owns the pass decision."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from operator import index

import numpy as np

from chronos2.mnemosyne.result import Trade
from chronos2.stats import ranks

from .placement import _placement
from .pricer import Pricer


@dataclass(frozen=True)
class NullResult:
    seed: int
    n_draws: int
    stopped_on_hits: bool
    candidate_stat: Decimal
    greater: int
    equal: int
    p_upper: float
    percentile_rank: float
    strict_percentile_rank: float  # diagnostic only
    summary: tuple[float, ...]  # min, p05, p25, median, p75, p95, max
    restarts: int


def null_benchmark(
    candidate_trades: Sequence[Trade],
    n_bars: int,
    bar_of: Callable[[datetime], int],
    eligible: Sequence[bool],
    pricer: Pricer,
    n_draws: int,
    seed: int,
    min_draws: int = 1000,
    stop_after_hits: int | None = None,
    max_draws: int | None = None,
    *,
    test_only: bool = False,
    sizing_rule=None,
) -> NullResult:
    """Reprice both populations. Only synthetic tests may bypass the draw floor."""
    if sizing_rule is not None:
        raise NotImplementedError("B45 supports realised contract counts only")
    if not candidate_trades:
        raise ValueError("no candidate trades")
    seed = index(seed)
    cap = index(n_draws if max_draws is None else max_draws)
    floor = max(1000, index(min_draws))
    if cap < 1 or (test_only is not True and cap < floor):
        raise ValueError("draw cap below minimum")
    if stop_after_hits is not None and index(stop_after_hits) < 1:
        raise ValueError("stop_after_hits must be positive")

    intervals = [
        (index(bar_of(t.entry_at)), index(bar_of(t.exit_at))) for t in candidate_trades
    ]
    durations = [b - a for a, b in intervals]
    if any(not 0 <= a < b < n_bars for a, b in intervals) or sum(durations) >= n_bars:
        raise ValueError("candidate durations must fit inside the bars")
    sides = [t.side for t in candidate_trades]
    sizes = [t.contracts for t in candidate_trades]
    candidate = sum(
        pricer.price(a, b, t.side, t.contracts).net_pnl
        for (a, b), t in zip(intervals, candidate_trades)
    )

    rng = np.random.default_rng(seed)
    count = len(durations)
    mask = np.asarray(eligible, dtype=bool)
    values = []
    restarts = hits = 0
    stopped = False
    for _ in range(cap):
        while True:
            ds = [durations[k] for k in rng.integers(count, size=count).tolist()]
            if sum(ds) < n_bars:
                break
            restarts += 1
        starts, retries = _placement(n_bars, ds, mask, rng)
        restarts += retries
        rng.shuffle(sides)
        rng.shuffle(sizes)
        total = sum(
            pricer.price(i, i + d, s, q).net_pnl
            for i, d, s, q in zip(starts, ds, sides, sizes)
        )
        values.append(float(total))
        if stop_after_hits is not None:
            g, _, e, _ = ranks._counts([total], candidate)
            hits += g + e / 2
            if hits >= stop_after_hits:
                stopped = True
                break

    null = np.asarray(values)
    greater, _, equal, made = ranks._counts(null, candidate)
    return NullResult(
        seed,
        made,
        stopped,
        candidate,
        greater,
        equal,
        ranks.p_upper(null, candidate),
        ranks.percentile_rank(null, candidate),
        ranks.strict_percentile_rank(null, candidate),
        tuple(np.percentile(null, [0, 5, 25, 50, 75, 95, 100]).tolist()),
        restarts,
    )

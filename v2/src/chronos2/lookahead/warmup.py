"""Rule 2, the warm-up test (B44; method from freqtrade's, no code copied).

For each indicator column, at the frame's last bar, compute it with ``h`` bars
of history before that bar (the frame ``bars[n - 1 - h:]``) for every ``h``
from the strategy's ``warmup_bars`` to all available (``n - 1``). The largest
relative difference from the all-available value must be at most 1e-6.

A failure doesn't mean the strategy cheats: it means a backtest and live
trading compute different values unless live trading loads the same history.
The report states the **history needed**: the smallest ``h`` such that every
longer history is within 1e-6, found bar by bar over every ``h`` from 0,
because the difference doesn't shrink steadily (red team F3). The strategy
passes only if it declares at least that much warm-up.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

import numpy as np

from chronos2.lookahead.frame import (
    Frame,
    has_indicators,
    indicators_of,
    plain,
    rel_diff,
)

TOLERANCE = 1e-6


@dataclass(frozen=True)
class WarmupFailure:
    column: str
    history: int  # h, the bars of history before the last bar
    value: float | None  # the indicator at the last bar with h bars of history
    full: float | None  # with all available history
    rel_diff: float


@dataclass(frozen=True)
class WarmupReport:
    passed: bool
    snapshot_hash: str
    window: tuple[datetime, datetime]
    warmup_bars: int
    history_needed: int
    max_rel_diff: float  # over every h from warmup_bars to all available
    rel_diff_at_warmup: float | None  # at h = warmup_bars
    failures: tuple[WarmupFailure, ...]
    reason: str | None
    diffs: tuple[float, ...]  # diffs[h]: the largest relative difference over columns

    def rel_diff(self, history: int) -> float:
        return self.diffs[history]


def warmup_test(strategy, params: Mapping, frame: Frame) -> WarmupReport:
    bars = frame.bars
    n = len(bars)
    most = n - 1  # all available history before the last bar
    declared = int(strategy.warmup_bars(params))
    reason = None
    if declared < 0:
        reason = f"warmup_bars is negative ({declared})"
    elif declared > most:
        reason = (f"the strategy declares {declared} bars of warm-up; the frame holds "
                  f"{most} before its last bar")

    if not has_indicators(strategy):
        diffs = (0.0,) * (most + 1)
        return _report(frame, declared, diffs, (), reason)

    full = {k: v[-1] for k, v in indicators_of(strategy, bars, params).items()}
    diffs = np.zeros(most + 1)
    failures: list[WarmupFailure] = []
    for h in range(most + 1):
        sub = bars.iloc[n - 1 - h:]
        if h < declared:
            try:
                got = indicators_of(strategy, sub, params)
            except Exception:  # noqa: BLE001 -- below its own warm-up a strategy may refuse
                got = {}
        else:
            got = indicators_of(strategy, sub, params)
        worst = 0.0
        for name, reference in full.items():
            value = got[name][-1] if name in got else float("nan")
            d = rel_diff(value, reference)
            worst = max(worst, d)
            if h >= declared and d > TOLERANCE:
                failures.append(WarmupFailure(name, h, plain(value), plain(reference), d))
        diffs[h] = worst
    return _report(frame, declared, tuple(float(d) for d in diffs), tuple(failures), reason)


def _report(frame, declared, diffs, failures, reason) -> WarmupReport:
    bad = [h for h, d in enumerate(diffs) if d > TOLERANCE]
    needed = bad[-1] + 1 if bad else 0
    inside = diffs[declared:] if 0 <= declared < len(diffs) else ()
    return WarmupReport(
        passed=reason is None and not failures,
        snapshot_hash=frame.snapshot_hash,
        window=frame.window,
        warmup_bars=declared,
        history_needed=needed,
        max_rel_diff=max(inside, default=0.0),
        rel_diff_at_warmup=inside[0] if inside else None,
        failures=failures,
        reason=reason,
        diffs=diffs,
    )

"""Rule 3, the nudge probe (B44; S11's ``causality_ok``, sharpened).

Pick 30 entries at random **with replacement** (seed from the call), so a
strategy with fewer than 30 entries still gets 30 picks. For each, multiply
the close of the bar **after** the entry by 1.05 and recompute, then by 0.95
and recompute. If any signal column (entries, exits, the stop) changes at any
bar at or before the entry, the pick fails, and one failed pick fails the
strategy. The bar after an entry is the point: a strategy that reads one bar
ahead decides that bar's signals from exactly the nudged bar (a random bar
caught a one-bar peek 16 of 30 times in the prototype; this, 30 of 30).

Entries are bars where a long or a short entry fires; only entries with a bar
after them in the frame can be nudged, so the last bar is never picked.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

import numpy as np

from chronos2.lookahead.frame import SIGNAL_COLUMNS, Frame, evaluate

PICKS = 30
FACTORS = (1.05, 0.95)


@dataclass(frozen=True)
class NudgeFailure:
    entry: int  # the picked entry's place in the frame
    entry_bar: datetime
    nudged: int  # entry + 1
    factor: float
    column: str  # a signal column or "stop"
    changed_at: int  # the first bar at or before the entry that changed


@dataclass(frozen=True)
class NudgeReport:
    passed: bool
    snapshot_hash: str
    window: tuple[datetime, datetime]
    seed: int
    picks: tuple[int, ...]  # entry positions, in the order drawn
    nudged: tuple[int, ...]  # the bar nudged for each pick
    failures: tuple[NudgeFailure, ...]

    @property
    def failed_picks(self) -> int:
        """Picks with any change (a pick drawn twice counts twice)."""
        failed = {f.entry for f in self.failures}
        return sum(1 for p in self.picks if p in failed)


def nudge_probe(strategy, params: Mapping, frame: Frame, *, seed: int) -> NudgeReport:
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise TypeError("the seed must be an integer, given by the caller")
    bars = frame.bars
    n = len(bars)
    full = evaluate(strategy, bars, params)
    candidates = full.entries()
    candidates = candidates[candidates + 1 < n]
    if len(candidates) == 0:
        return NudgeReport(True, frame.snapshot_hash, frame.window, int(seed), (), (), ())
    rng = np.random.default_rng(int(seed))
    picks = tuple(int(p) for p in rng.choice(candidates, size=PICKS, replace=True))
    close = bars.columns.get_loc("close")
    failures: list[NudgeFailure] = []
    for entry in sorted(set(picks)):
        for factor in FACTORS:
            nudged = bars.copy()
            nudged.iloc[entry + 1, close] = bars.iloc[entry + 1, close] * factor
            after = evaluate(strategy, nudged, params)
            for name in SIGNAL_COLUMNS:
                changed = np.flatnonzero(after.signals[name][: entry + 1] != full.signals[name][: entry + 1])
                if len(changed):
                    failures.append(NudgeFailure(entry, frame.bar(entry), entry + 1, factor, name,
                                                 int(changed[0])))
            if after.stop != full.stop:
                failures.append(NudgeFailure(entry, frame.bar(entry), entry + 1, factor, "stop", 0))
    return NudgeReport(
        passed=not failures,
        snapshot_hash=frame.snapshot_hash,
        window=frame.window,
        seed=int(seed),
        picks=picks,
        nudged=tuple(p + 1 for p in picks),
        failures=tuple(failures),
    )

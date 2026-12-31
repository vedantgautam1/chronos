"""Rule 1, the slice test (B44; method from freqtrade's, no code copied).

Compute every signal on the full frame: long and short entries and exits, and
the stop. Then, at every bar ``i`` where any of the four columns fires,
recompute on the frame cut just after it, ``bars[: i + 1]``, and compare at
``i``: every signal column must have the same value, the stop must be the
same, and every indicator column the strategy exposes must agree to 1e-12
relative. One mismatch fails the strategy. Deterministic.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from chronos2.lookahead.frame import SIGNAL_COLUMNS, Frame, evaluate, plain, rel_diff

INDICATOR_TOLERANCE = 1e-12


@dataclass(frozen=True)
class Mismatch:
    position: int  # the bar's place in the frame
    bar: datetime  # its open_time
    column: str  # a signal column, "stop", or "indicator:<name>"
    full: object  # the value on the full frame
    cut: object  # the value on bars[: position + 1]


@dataclass(frozen=True)
class SliceReport:
    passed: bool
    snapshot_hash: str
    window: tuple[datetime, datetime]
    signal_bars: int  # bars where any signal column fires
    mismatches: tuple[Mismatch, ...]

    @property
    def mismatched_bars(self) -> int:
        return len({m.position for m in self.mismatches})


def slice_test(strategy, params: Mapping, frame: Frame) -> SliceReport:
    full = evaluate(strategy, frame.bars, params)
    positions = full.fired().nonzero()[0]
    found: list[Mismatch] = []
    for i in (int(p) for p in positions):
        cut = evaluate(strategy, frame.bars.iloc[: i + 1], params)
        bar = frame.bar(i)
        for name in SIGNAL_COLUMNS:
            if bool(cut.signals[name][i]) != bool(full.signals[name][i]):
                found.append(Mismatch(i, bar, name, bool(full.signals[name][i]),
                                      bool(cut.signals[name][i])))
        if cut.stop != full.stop:
            found.append(Mismatch(i, bar, "stop", full.stop, cut.stop))
        for name, column in full.indicators.items():
            got = cut.indicators.get(name)
            value = float("nan") if got is None else got[i]
            if got is None or rel_diff(value, column[i]) > INDICATOR_TOLERANCE:
                found.append(Mismatch(i, bar, f"indicator:{name}", plain(column[i]), plain(value)))
    return SliceReport(
        passed=not found,
        snapshot_hash=frame.snapshot_hash,
        window=frame.window,
        signal_bars=len(positions),
        mismatches=tuple(found),
    )

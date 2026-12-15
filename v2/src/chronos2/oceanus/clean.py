"""Apply an explicit, documented cleaning policy.

Ported from v1 ``chronos.oceanus.clean`` (B13). What it keeps, drops and
sorts, and the text of every action, are v1's. New in v2:

* ``clean`` is handed the ``ValidationReport`` of the same frame, and
  refuses one that does not describe it (a different length, or an issue
  whose row holds a different time);
* the result lists every dropped row with its reason (``dropped``), every
  hole left in the output as a half-open ``[start, end)`` UTC range
  (``gaps``, which later becomes ``Footprint.gaps``), and the report's
  per-bar problems on bars that were kept (``flagged``).

clean() is validation's counterpart: validate() only *reports*, clean()
is the only place data may be *changed* -- and every change it makes is
listed in its result, never silent.

THE POLICY (v1's, chosen by the founder 2026-07-08):
- Gaps:      LEAVE AND FLAG. Never invent bars to bridge a hole; a gap
             stays visible and validation keeps reporting it. Asking for
             gap-filling raises an error rather than inventing prices.
- Outliers:  FLAG ONLY (default). A real crash looks exactly like a data
             error; deleting it could erase the most important bar in the
             dataset. (drop_outliers=True exists but is off by default.)
- Unambiguous garbage: DROP AND REPORT. Exact-duplicate timestamps
             (first copy kept) and physically impossible rows (high < low,
             open/close outside [low, high], non-positive prices, negative
             volume) are removed. Each removal is reported; any hole left
             behind shows up as an honest gap in the result and in the next
             validation.
- Ordering:  rows are sorted by open_time (non-destructive; reported).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from itertools import pairwise

from pandas import DataFrame

from chronos2.core.timeutil import HalfOpen
from chronos2.oceanus.validate import OUTLIER_THRESHOLD, ValidationReport, as_utc

# Why a row may be dropped. Nothing else removes a row.
DROP_REASONS = ("duplicate", "impossible", "outlier")

# The report's per-bar problems that are carried onto a bar clean() keeps.
FLAG_KINDS = ("outlier", "naive_timestamp", "ohlc", "impossible_value")


@dataclass(frozen=True)
class CleaningPolicy:
    """What clean() is allowed to do. The defaults are the founder's policy."""

    drop_broken_rows: bool = True  # duplicates + impossible rows
    drop_outliers: bool = False  # founder chose flag-only
    fill_gaps: bool = False  # must stay False; True raises (no invented bars)
    outlier_threshold: float = OUTLIER_THRESHOLD


DEFAULT_POLICY = CleaningPolicy()


@dataclass(frozen=True)
class Dropped:
    """One row clean() removed: its open time (read as UTC), why, and how."""

    at: datetime
    reason: str  # one of DROP_REASONS
    message: str


@dataclass(frozen=True)
class Flag:
    """One problem the report found on a bar that is still in the output."""

    at: datetime
    kind: str  # one of FLAG_KINDS
    message: str


@dataclass
class CleaningResult:
    """The cleaned table plus a full account of what was done to it."""

    frame: DataFrame
    actions: list[str] = field(default_factory=list)
    dropped: list[Dropped] = field(default_factory=list)
    gaps: list[HalfOpen] = field(default_factory=list)
    flagged: list[Flag] = field(default_factory=list)

    def summary(self) -> str:
        lines = [f"Cleaning report — {len(self.frame)} bars out"]
        if not self.actions:
            lines.append("  ✓ no changes were needed")
        else:
            lines.append(f"  {len(self.actions)} change(s) made:")
            for action in self.actions:
                lines.append(f"    - {action}")
        if self.gaps:
            lines.append(f"  {len(self.gaps)} gap(s) left as they are (never filled):")
            for gap in self.gaps:
                lines.append(f"    [{gap.start.isoformat()}, {gap.end.isoformat()})")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.summary()


def clean(
    frame: DataFrame,
    report: ValidationReport,
    policy: CleaningPolicy = DEFAULT_POLICY,
) -> CleaningResult:
    """Apply the policy to a copy of ``frame``; report every change made.

    ``report`` must be ``validate(frame, key)`` of this same frame. The input
    frame is never modified. Gaps are NEVER filled -- that would fabricate a
    price path that never happened.
    """
    if policy.fill_gaps:
        raise ValueError(
            "Gap-filling is not supported: the chosen policy is leave-and-flag. "
            "Inventing bars fabricates a price path that never existed."
        )
    _check_report(frame, report)

    # The index is each row's position in the input, so the report's rows
    # can be followed through the sort and the drops below.
    result = frame.copy(deep=True).reset_index(drop=True)
    actions: list[str] = []
    dropped: list[Dropped] = []

    # Sortable timestamps even if some rows are naive (naive treated as
    # UTC for ordering only -- the rows themselves are left as they are).
    keys = result["open_time"].map(as_utc)
    if not keys.is_monotonic_increasing:
        order = keys.sort_values(kind="stable").index
        result = result.loc[order]
        actions.append("rows were out of time order — sorted by open_time (no data altered)")

    if policy.drop_broken_rows:
        # Exact duplicate timestamps: keep the first copy, drop the rest.
        dup_mask = result["open_time"].map(as_utc).duplicated(keep="first")
        for t in result.loc[dup_mask, "open_time"]:
            text = f"dropped duplicate bar at {t} (first copy kept)"
            actions.append(text)
            dropped.append(Dropped(as_utc(t), "duplicate", text))
        result = result[~dup_mask]

        # Physically impossible rows: meaningless as prices, so removed.
        o, h, lo, c, v = (result[col] for col in ["open", "high", "low", "close", "volume"])
        impossible = (
            (h < lo)
            | (o < lo)
            | (o > h)
            | (c < lo)
            | (c > h)
            | (o <= 0)
            | (h <= 0)
            | (lo <= 0)
            | (c <= 0)
            | (v < 0)
        )
        for row in result[impossible].itertuples(index=False):
            text = (
                f"dropped impossible bar at {row.open_time} "
                f"(O={row.open} H={row.high} L={row.low} C={row.close} V={row.volume})"
            )
            actions.append(text)
            dropped.append(Dropped(as_utc(row.open_time), "impossible", text))
        result = result[~impossible]

    if policy.drop_outliers:
        closes = result["close"].astype(float)
        moves = (closes / closes.shift(1) - 1).abs()
        outlier_mask = moves > policy.outlier_threshold
        for t, move in zip(result.loc[outlier_mask, "open_time"], moves[outlier_mask], strict=True):
            text = f"dropped outlier bar at {t} ({move:.1%} single-bar move)"
            actions.append(text)
            dropped.append(Dropped(as_utc(t), "outlier", text))
        result = result[~outlier_mask]

    kept = set(result.index)
    flagged = [
        Flag(issue.at, issue.kind, issue.message)
        for issue in report.issues
        if issue.kind in FLAG_KINDS and issue.row is not None and issue.row in kept
    ]

    return CleaningResult(
        frame=result.reset_index(drop=True),
        actions=actions,
        dropped=dropped,
        gaps=_gaps(result, report),
        flagged=flagged,
    )


def _check_report(frame: DataFrame, report: ValidationReport) -> None:
    """Refuse a report that is not ``validate`` of this frame."""
    if not isinstance(report, ValidationReport):
        raise TypeError(f"report must be a ValidationReport, got {type(report).__name__}")
    if report.key is None:
        raise ValueError("the report names no series (key), so the bar step is unknown")
    if report.n_bars != len(frame):
        raise ValueError(
            f"the report does not describe this frame: it checked {report.n_bars} bars, "
            f"the frame has {len(frame)}"
        )
    times = list(frame["open_time"])
    for issue in report.issues:
        if issue.row is not None and as_utc(times[issue.row]) != issue.at:
            raise ValueError(
                f"the report does not describe this frame: its row {issue.row} is at "
                f"{issue.at}, the frame's is at {times[issue.row]}"
            )


def _gaps(result: DataFrame, report: ValidationReport) -> list[HalfOpen]:
    """Every hole in the output, as ``[first missing open, next bar's open)``."""
    step = report.key.timeframe.duration
    ordered = sorted(set(result["open_time"].map(as_utc)))
    return [HalfOpen(prev + step, cur) for prev, cur in pairwise(ordered) if cur - prev > step]

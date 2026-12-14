"""Detect data problems and report them (never fix them here).

Ported from v1 ``chronos.oceanus.validate`` (B13). The checks, their order,
their thresholds and their messages are v1's. Two things are new in v2:

* the series is named by its ``SeriesKey`` (B12), whose ``timeframe`` sets
  the expected step between bars, instead of by a bare ``Timeframe``;
* each ``Issue`` that belongs to one bar carries that bar's position in the
  frame (``row``) and its open time (``at``, tz-aware UTC), so ``clean`` can
  act on the report by row rather than by re-reading the message text.

validate() is a PURE function: it reads a table of bars and returns a
report of every integrity problem it finds. It never modifies the data,
never fills a gap, never drops a row. Detection and repair are kept
strictly separate so nothing is ever "fixed" silently -- repair happens
in clean.py, explicitly and on the record.

Outlier definition (v1's documented threshold): a bar whose close is more
than OUTLIER_THRESHOLD (default 25%) away from the previous bar's close.
Crypto is volatile, but a >25% move within a single bar is rare enough to
deserve a human look. Outliers are FLAGGED, never removed -- a real crash
looks like an outlier too.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from itertools import pairwise

from pandas import DataFrame

from chronos2.oceanus.schema import SeriesKey

OUTLIER_THRESHOLD = 0.25  # 25% single-bar close-to-close move

# Every kind of problem validate() can report (v1's seven).
ISSUE_KINDS = (
    "naive_timestamp",
    "duplicate",
    "out_of_order",
    "gap",
    "impossible_value",
    "ohlc",
    "outlier",
)


@dataclass(frozen=True)
class Issue:
    """One problem found in the data: what kind, and where.

    ``row`` is the bar's position in the frame that was validated (0 for the
    first row), and ``at`` its open time read as UTC (a naive time is read as
    UTC, as v1 did for its checks). A gap belongs to no single row: its
    ``row`` is ``None`` and its ``at`` is the open time of the first missing
    bar. v1's "...and N more" summary line has neither.
    """

    kind: str  # one of ISSUE_KINDS
    message: str  # plain-English description with the location
    row: int | None = None
    at: datetime | None = None


@dataclass
class ValidationReport:
    """Everything validate() found, in a form a person can read.

    ``key`` (new in v2) is the series the frame was checked as; ``clean``
    reads the bar step from it to list the gaps left in its output.
    """

    n_bars: int
    issues: list[Issue] = field(default_factory=list)
    key: SeriesKey | None = None

    @property
    def ok(self) -> bool:
        return not self.issues

    def kinds(self) -> set[str]:
        return {issue.kind for issue in self.issues}

    def summary(self) -> str:
        lines = [f"Validation report — {self.n_bars} bars checked"]
        if self.ok:
            lines.append("  ✓ no problems found")
        else:
            lines.append(f"  ✗ {len(self.issues)} problem(s) found:")
            for issue in self.issues:
                lines.append(f"    [{issue.kind}] {issue.message}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.summary()


def as_utc(t: datetime) -> datetime:
    """``t`` if it carries a zone, else ``t`` read as UTC (comparison only)."""
    return t if t.tzinfo is not None else t.replace(tzinfo=UTC)


def validate(
    frame: DataFrame,
    key: SeriesKey,
    outlier_threshold: float = OUTLIER_THRESHOLD,
) -> ValidationReport:
    """Inspect a table of bars for the series ``key``; report every problem;
    change nothing."""
    if not isinstance(key, SeriesKey):
        raise TypeError(f"key must be a SeriesKey, got {type(key).__name__}")
    issues: list[Issue] = []
    if frame.empty:
        return ValidationReport(n_bars=0, key=key)

    times = list(frame["open_time"])

    # For every check below, naive timestamps are TREATED AS UTC so the
    # checks can still run. That's a comparison convenience only -- the
    # naive rows are reported first.
    keys = [as_utc(t) for t in times]

    # --- timezone problems: a naive timestamp is ambiguous, hence invalid.
    naive_rows = [i for i, t in enumerate(times) if t.tzinfo is None]
    for i in naive_rows[:5]:  # list the first few, count the rest
        issues.append(
            Issue("naive_timestamp", f"row {i}: {times[i]} has no timezone", i, keys[i])
        )
    if len(naive_rows) > 5:
        issues.append(
            Issue("naive_timestamp", f"...and {len(naive_rows) - 5} more naive timestamps")
        )

    # --- duplicates: the same open_time appearing more than once.
    seen: dict = {}
    for i, when in enumerate(keys):
        if when in seen:
            issues.append(
                Issue(
                    "duplicate",
                    f"row {i}: open_time {when} already appeared at row {seen[when]}",
                    i,
                    when,
                )
            )
        else:
            seen[when] = i

    # --- non-monotonic order: time must strictly increase down the table.
    for i in range(1, len(keys)):
        if keys[i] < keys[i - 1]:
            issues.append(
                Issue(
                    "out_of_order",
                    f"row {i}: {keys[i]} comes after {keys[i - 1]} but is earlier",
                    i,
                    keys[i],
                )
            )

    # --- gaps: with a fixed timeframe, consecutive bars must be exactly
    # one duration apart. A bigger step means bars are missing.
    step: timedelta = key.timeframe.duration
    ordered = sorted(set(keys))
    for prev, cur in pairwise(ordered):
        hole = cur - prev
        if hole > step:
            n_missing = int(hole / step) - 1
            issues.append(
                Issue(
                    "gap",
                    f"{n_missing} bar(s) missing between {prev} and {cur}",
                    None,
                    prev + step,
                )
            )

    # --- OHLC violations and impossible values, row by row.
    for i, row in enumerate(frame.itertuples(index=False)):
        o, h, lo, c, v = (
            float(row.open),
            float(row.high),
            float(row.low),
            float(row.close),
            float(row.volume),
        )
        when = keys[i]
        if min(o, h, lo, c) <= 0:
            issues.append(
                Issue(
                    "impossible_value",
                    f"row {i} ({when}): non-positive price (O={o} H={h} L={lo} C={c})",
                    i,
                    when,
                )
            )
        if v < 0:
            issues.append(
                Issue("impossible_value", f"row {i} ({when}): negative volume ({v})", i, when)
            )
        if h < lo:
            issues.append(Issue("ohlc", f"row {i} ({when}): high ({h}) < low ({lo})", i, when))
        else:
            if not (lo <= o <= h):
                issues.append(
                    Issue(
                        "ohlc",
                        f"row {i} ({when}): open ({o}) outside [low, high] = [{lo}, {h}]",
                        i,
                        when,
                    )
                )
            if not (lo <= c <= h):
                issues.append(
                    Issue(
                        "ohlc",
                        f"row {i} ({when}): close ({c}) outside [low, high] = [{lo}, {h}]",
                        i,
                        when,
                    )
                )

    # --- outliers: implausibly large single-bar moves. Flagged only.
    closes = [float(c) for c in frame["close"]]
    for i in range(1, len(closes)):
        if closes[i - 1] > 0:
            move = abs(closes[i] / closes[i - 1] - 1)
            if move > outlier_threshold:
                issues.append(
                    Issue(
                        "outlier",
                        f"row {i} ({keys[i]}): close moved {move:.1%} vs previous bar "
                        f"({closes[i - 1]} → {closes[i]}); threshold is "
                        f"{outlier_threshold:.0%} — flagged for a human look, not removed",
                        i,
                        keys[i],
                    )
                )

    return ValidationReport(n_bars=len(frame), issues=issues, key=key)

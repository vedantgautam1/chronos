"""Joining prices to a data series that begins after the seal (B46, V2-D46).

Recorded trades or news start after the seal date, so research on them needs
prices from inside the sealed block. A series registers its window first
(``mnemosyne.looks.register_series_window``: the asset, ``research_start`` and
X, where its own sealed block starts). Inside ``[seal, X)`` that asset's prices
are read **only** through ``join_prices_to_series``:

* it takes **event ids**, never times: the times come from the series' own
  registered event source (a ``SeriesEvents``; collectors provide one in
  phase 3, tests an in-memory one). Red team F7: with caller-chosen times, one
  "event" per bar rebuilt the sealed price path;
* it refuses unknown ids, an event outside ``[research_start, X)``, a horizon
  above ``MAX_HORIZON_BARS`` (24) or one reaching X, and a request whose event
  windows together cover more than ``MAX_COVERAGE`` (25%) of the bars in its
  range (from the first event's entry bar to the last event's exit). The 25% is
  a guard rail against reconstruction set by B46, not a research rule. A
  request of one event covers its whole range and is refused: ask for the
  events together;
* each event's return is from the open of the first bar opening **after** the
  event to the close of the bar ``horizon_bars - 1`` later. An event exactly on
  a bar boundary enters at the next bar: the stricter reading.

The answer is a ``BarsResult`` whose frame holds one row per event (in the
order asked) and whose footprint is tagged with the series. Refusals raise
``SealedDataError``. Oceanus imports nothing from Mnemosyne, so the window is
read with plain SQL over the ``chronos_app`` connection passed in.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol, runtime_checkable

import pandas as pd

from chronos2.core.timeutil import require_utc
from chronos2.oceanus import door
from chronos2.oceanus.door import BarsResult, SealedDataError
from chronos2.oceanus.instruments import seal_asset
from chronos2.oceanus.schema import SeriesKey

MAX_HORIZON_BARS = 24
MAX_COVERAGE = 0.25
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
WINDOW = "SELECT asset, research_start, x_at FROM mnemosyne.series_window WHERE series_key = %s"


@runtime_checkable
class SeriesEvents(Protocol):
    """A series' own record of its events: id -> the time it happened (UTC).
    Ids it doesn't know are left out of the answer."""

    def times_of(self, event_ids: Sequence[str]) -> Mapping[str, datetime]: ...


_SOURCES: dict[str, SeriesEvents] = {}


def register_event_source(series_key: str, source: SeriesEvents) -> None:
    """The event source the join reads ``series_key``'s event times from."""
    if not isinstance(series_key, str) or not series_key:
        raise ValueError("series_key must be a non-empty string")
    if not isinstance(source, SeriesEvents):
        raise TypeError("an event source must provide times_of(event_ids)")
    _SOURCES[series_key] = source


def join_prices_to_series(
    series_key: str,
    event_ids: Sequence[str],
    horizon_bars: int,
    *,
    prices: SeriesKey,
    conn,
    root: Path,
) -> BarsResult:
    """Returns of ``prices`` over ``horizon_bars`` bars from each event's next
    bar open, one row per event id. See the module docstring for every
    refusal (``SealedDataError``)."""
    ids = list(event_ids)
    refuse = _refuser(series_key)
    if type(horizon_bars) is not int or not 1 <= horizon_bars <= MAX_HORIZON_BARS:
        refuse(f"horizon must be 1 to {MAX_HORIZON_BARS} bars, got {horizon_bars!r}")
    if not ids or not all(isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
        refuse("event ids must be a non-empty list of distinct strings")
    source = _SOURCES.get(series_key)
    if source is None:
        refuse("no event source is registered for it")
    window = conn.execute(WINDOW, (series_key,)).fetchone()
    if window is None:
        refuse("no window is registered for it")
    asset, research_start, x = window
    if seal_asset(prices.instrument_id) != asset:
        refuse(f"its window is on {asset}, not on {prices.instrument_id}")

    times = source.times_of(ids)
    unknown = [i for i in ids if i not in times]
    if unknown:
        refuse(f"unknown event ids {unknown[:5]}")
    bar = prices.timeframe.duration
    spans = []
    for i in ids:
        at = require_utc(times[i])
        if not research_start <= at < x:
            refuse(f"event {i} at {at} lies outside [{research_start}, {x})")
        entry = at - (at - EPOCH) % bar + bar
        exit_ = entry + horizon_bars * bar
        if exit_ > x:
            refuse(f"event {i}: its horizon reaches past X {x}")
        spans.append((entry, exit_))

    first, last = min(s for s, _ in spans), max(e for _, e in spans)
    covered = {s + k * bar for s, _ in spans for k in range(horizon_bars)}
    share = len(covered) / ((last - first) / bar)
    if share > MAX_COVERAGE:
        refuse(f"its event windows cover {share:.0%} of the bars in its range, above the"
               f" {MAX_COVERAGE:.0%} limit")

    read = door._read_spans(prices, spans, root=root, series=series_key, bars_each=horizon_bars)
    bars = read.frame.set_index("open_time")
    rows = []
    for i, (entry, exit_) in zip(ids, spans, strict=True):
        span = bars.loc[(bars.index >= entry) & (bars.index < exit_)]
        rows.append({
            "event_id": i,
            "event_at": times[i],
            "entry_at": entry,
            "exit_at": exit_,
            "return": float(span["close"].iloc[-1]) / float(span["open"].iloc[0]) - 1.0,
        })
    frame = pd.DataFrame(rows, columns=["event_id", "event_at", "entry_at", "exit_at", "return"])
    return BarsResult(frame=frame, footprint=read.footprint)


def _refuser(series_key: str):
    def refuse(why: str):
        raise SealedDataError(f"Refusing the join for series {series_key!r}: {why}.")
    return refuse

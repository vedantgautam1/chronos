"""The data door: the one way research reads bars (B14).

``get_bars(key, start, end, *, purpose, root)`` is the research read, and
``get_sealed_bars(key, start, end, *, look_id, trial_id, conn, root)`` the one
sealed read (B46). Every other module under ``v2/src/`` reaches the store
through the door (the boundary test, ``tests/oceanus/test_boundary.py``,
checks the imports).

What it guarantees, in the order it checks:

1. ``purpose`` is ``"research"`` or ``"sealed_look"``, and ``[start, end)`` is
   a half-open range of tz-aware UTC datetimes; a bare ``date`` raises.
2. **``get_bars`` refuses every sealed look:** ``purpose="sealed_look"``
   needs a look id and its bound reader's trial id, and ``get_bars`` takes
   neither (B14's signature is kept). The sealed read is ``get_sealed_bars``
   (B46, below).
3. The instrument maps to a seal asset (``instruments.py``) and that asset has
   a seal date in the protected file (``core.protected.load_validation``,
   B11). Otherwise the read is refused.
4. **A research read is refused if ``end`` is later than the seal date.**
   Refused means ``SealedDataError``, never a silently shortened answer, and
   it happens before the store is touched.
5. The bars come from B12's store and pass B13's validation: corrupt data
   (duplicates, high < low, impossible values, naive or out-of-order times)
   raises ``DataIntegrityError``. Gaps are served as they are, never filled,
   and recorded in the footprint with ``partial = True``. A window whose
   data begins after its start or ends before its end has a gap at that edge
   too (B22A): a short read is partial. Outliers are served.

**Bars are stamped by their open time.** A read is legal exactly when every
bar returned opens before the seal date, which ``end <= seal`` ensures for a
half-open range (and the door checks again on the bars it returns). The
footprint's ``max_timestamp_read`` is the open time of the last bar actually
returned, taken from the data, not from the request; B11's ``audit_seal``
treats ``max_timestamp_read >= seal`` as a breach, so the two rules agree.

The footprint is this module's ``Footprint``: B11's ``Footprint``
(``mnemosyne.result``) field for field, less ``code_coordinate``. Oceanus
imports nothing from Mnemosyne (B12's boundary test), and the door doesn't
know which code is reading, so the caller that stores a trial builds B11's
record from it: ``result.Footprint(**asdict(fp), code_coordinate=...)``.

No argument takes a number of bars: callers ask for explicit ranges, so a
rolling window can't pull a bar from beyond the range it asked for.

**The sealed read (B46, red team F5).** ``get_sealed_bars`` is
``purpose="sealed_look"`` with the two ids it needs. It serves bars only if
``trial_id`` is the look's bound reader (Mnemosyne's ``sealed_look_reader``,
read here with plain SQL over the connection passed in: Oceanus imports
nothing from Mnemosyne), the instrument's asset is the look's asset, and
``[start, end)`` lies inside the look's range. Any other request raises
``SealedDataError`` before the store is touched. The footprint carries the
look id; a research read leaves it ``None``. The bound reader may read again
(a resumed run); no other trial can.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from chronos2.core.protected import load_validation
from chronos2.core.timeutil import HalfOpen
from chronos2.oceanus.instruments import seal_asset
from chronos2.oceanus.schema import SeriesKey
from chronos2.oceanus.store import get_range, load_stored, snapshot_hash
from chronos2.oceanus.validate import validate

PURPOSES = ("research", "sealed_look")
# Validation issue kinds that mean "corrupt data": the door refuses (v1's set).
HARD_FAILURES = frozenset({"duplicate", "out_of_order", "ohlc", "impossible_value", "naive_timestamp"})


class DataIntegrityError(Exception):
    """The requested range holds data that failed validation, or no data."""


class SealedDataError(DataIntegrityError):
    """The read would reach sealed data, or no seal date guards it."""


@dataclass(frozen=True)
class Footprint:
    """What one read actually read (V2-D42): B11's ``Footprint`` fields less
    ``code_coordinate``, with the same names and meanings."""

    assets: tuple[str, ...]  # the seal asset of the instrument read
    max_timestamp_read: datetime  # open time of the last bar returned
    snapshot_hashes: tuple[str, ...]  # snapshot_hash (B12) of the frame returned
    partial: bool  # True exactly when gaps is not empty
    gaps: tuple[tuple[datetime, datetime], ...] = ()  # each a half-open [start, end)
    series: str | None = None  # V2-D46 post-seal series windows: B46
    look_id: str | None = None  # the sealed look a sealed_look read was taken under (B46)


@dataclass(frozen=True, eq=False)
class BarsResult:
    """What a read returns: the bars, and the footprint of exactly those bars."""

    frame: pd.DataFrame
    footprint: Footprint


def get_bars(key: SeriesKey, start: datetime, end: datetime, *, purpose: str, root: Path) -> BarsResult:
    """Validated, completed bars of ``key`` whose open time lies in
    ``[start, end)``, read from the store at ``root``, with their footprint.

    Raises ``SealedDataError`` for any read the seal forbids (see the module
    docstring), ``UnknownInstrumentError`` for an instrument with no mapping,
    ``DataIntegrityError`` for corrupt or absent data, ``TypeError`` or
    ``ValueError`` for a malformed request.
    """
    window = _request(key, start, end, purpose)
    asset = seal_asset(key.instrument_id)
    validation = load_validation()
    return _read_checked(key, window, purpose, root, asset, validation.seal, validation.sha256)


def available_range(key: SeriesKey, *, root: Path) -> tuple[datetime, datetime] | None:
    """The half-open span ``[first open, last open + one bar)`` of the
    completed bars stored for ``key``, or ``None`` if nothing is stored.

    Read-only, and it reports what is stored (v1's ``available_range``): it
    applies no seal, so its end can lie past the seal date, and a research
    read up to it is then refused by ``get_bars``. It returns two times and no
    data.
    """
    stored = load_stored(root, key)
    stored = stored.loc[stored["is_final"].to_numpy()]
    if stored.empty:
        return None
    times = stored["open_time"]
    return times.iloc[0].to_pydatetime(), (times.iloc[-1] + key.timeframe.duration).to_pydatetime()


# ------------------------------------------------------------------ helpers


def _read(
    key: SeriesKey,
    start: datetime,
    end: datetime,
    *,
    purpose: str,
    root: Path,
    seal: Mapping[str, datetime],
) -> BarsResult:
    """``get_bars`` against a given seal table, for the tests of an asset the
    protected file doesn't seal. Not a way around the seal: it applies every
    check ``get_bars`` does, to the table it is given."""
    window = _request(key, start, end, purpose)
    return _read_checked(key, window, purpose, root, seal_asset(key.instrument_id), seal, None)


def _request(key: SeriesKey, start: datetime, end: datetime, purpose: str) -> HalfOpen:
    if not isinstance(key, SeriesKey):
        raise TypeError(f"key must be a SeriesKey, got {type(key).__name__}")
    if purpose not in PURPOSES:
        raise ValueError(f"purpose must be one of {PURPOSES}, got {purpose!r}")
    return HalfOpen(start, end)  # tz-aware UTC datetimes, start < end; a bare date raises


def _read_checked(
    key: SeriesKey,
    window: HalfOpen,
    purpose: str,
    root: Path,
    asset: str,
    seals: Mapping[str, datetime],
    validation_sha256: str | None,
) -> BarsResult:
    what = f"{key.source} {key.instrument_id} {key.timeframe.value} [{window.start}, {window.end})"
    judged = f" (protected file sha256 {validation_sha256})" if validation_sha256 else ""
    if purpose == "sealed_look":
        raise SealedDataError(
            f"Refusing {what}: a sealed look needs a look id and its bound reader's "
            "trial id, and get_bars takes neither (there were no sealed looks before B46; "
            "the one sealed read is get_sealed_bars)."
        )
    seal = seals.get(asset)
    if seal is None:
        raise SealedDataError(
            f"Refusing {what}: its asset {asset!r} has no seal date{judged}, so it "
            "can't be read at all."
        )
    if window.end > seal:
        raise SealedDataError(
            f"Refusing {what}: the range ends after {asset}'s seal date {seal.isoformat()}"
            f"{judged}. Research reads stop at the seal; nothing was returned."
        )

    bars, report = _validated(key, window, root, what)
    times = bars["open_time"]
    last = times.iloc[-1].to_pydatetime()
    if last >= seal:  # cannot happen when end <= seal; checked on the data all the same
        raise SealedDataError(f"Refusing {what}: a bar opens at {last}, at or after the seal.")
    return BarsResult(frame=bars, footprint=_footprint(key, window, asset, bars, report))


def _validated(key: SeriesKey, window: HalfOpen, root: Path, what: str):
    """The completed bars of ``key`` opening in ``window`` and their
    validation report; raises ``DataIntegrityError`` for none or corrupt.
    Every check on what may be read is the caller's, made before this."""
    bars = get_range(root, key, window.start, window.end)
    bars = bars.loc[bars["is_final"].to_numpy()].reset_index(drop=True)
    if bars.empty:
        raise DataIntegrityError(f"Refusing {what}: no stored bars in that range.")
    report = validate(bars, key)
    hard = [issue for issue in report.issues if issue.kind in HARD_FAILURES]
    if hard:
        details = "; ".join(f"[{issue.kind}] {issue.message}" for issue in hard)
        raise DataIntegrityError(
            f"Refusing {what}: the stored data has {len(hard)} integrity problem(s): {details}. "
            "Nothing was returned; repair the stored data with clean() first."
        )
    return bars, report


def _footprint(key, window, asset, bars, report, *, series=None, look_id=None) -> Footprint:
    times = bars["open_time"]
    interior = [_gap(times, issue.at) for issue in report.issues if issue.kind == "gap"]
    gaps = tuple(_edge_gaps(window, times, key.timeframe.duration, interior))
    return Footprint(
        assets=(asset,),
        max_timestamp_read=times.iloc[-1].to_pydatetime(),
        snapshot_hashes=(snapshot_hash(bars),),
        partial=bool(gaps),
        gaps=gaps,
        series=series,
        look_id=look_id,
    )


# ------------------------------------------------------------ sealed read (B46)

BOUND_READER = (
    "SELECT l.asset, l.series_key, l.look_start, l.look_end"
    " FROM mnemosyne.sealed_look l JOIN mnemosyne.sealed_look_reader r USING (look_id)"
    " WHERE l.look_id = %s AND r.trial_id = %s"
)


def get_sealed_bars(
    key: SeriesKey,
    start: datetime,
    end: datetime,
    *,
    look_id: str | None,
    trial_id: str | None,
    conn,
    root: Path,
) -> BarsResult:
    """The sealed look's bars of ``key`` opening in ``[start, end)``, for the
    look's bound reader only, with a footprint naming the look.

    ``conn`` is a Mnemosyne connection (``chronos_app``). Raises
    ``SealedDataError`` when ``look_id`` or ``trial_id`` is missing, when the
    trial isn't the look's bound reader (or the look doesn't exist), when the
    asset isn't the look's, or when the range isn't inside the look's;
    ``DataIntegrityError`` for corrupt or absent data.
    """
    window = _request(key, start, end, "sealed_look")
    asset = seal_asset(key.instrument_id)
    what = f"{key.source} {key.instrument_id} {key.timeframe.value} [{window.start}, {window.end})"
    if not look_id or not trial_id:
        raise SealedDataError(
            f"Refusing {what}: a sealed look needs both a look id and the trial id of its "
            "bound reader."
        )
    row = conn.execute(BOUND_READER, (look_id, trial_id)).fetchone()
    if row is None:
        raise SealedDataError(
            f"Refusing {what}: trial {trial_id} is not the bound reader of look {look_id} "
            "(or no such look, or no reader is bound yet)."
        )
    look_asset, series_key, look_start, look_end = row
    if asset != look_asset:
        raise SealedDataError(f"Refusing {what}: look {look_id} is a look at {look_asset}, not {asset}.")
    if window.start < look_start or window.end > look_end:
        raise SealedDataError(
            f"Refusing {what}: the range is not inside look {look_id}'s range "
            f"[{look_start.isoformat()}, {look_end.isoformat()})."
        )
    bars, report = _validated(key, window, root, what)
    times = bars["open_time"]
    if times.iloc[0] < look_start or times.iloc[-1] >= look_end:  # checked on the data too
        raise SealedDataError(f"Refusing {what}: a bar lies outside look {look_id}'s range.")
    footprint = _footprint(key, window, asset, bars, report,
                           series=series_key or None, look_id=look_id)
    return BarsResult(frame=bars, footprint=footprint)


def _edge_gaps(
    window: HalfOpen,
    times: pd.Series,
    bar: timedelta,
    interior: list[tuple[datetime, datetime]],
) -> list[tuple[datetime, datetime]]:
    """The gaps between bars plus the window's missing edges, in time order
    (B22A). With ``bar`` the series' bar duration and the bars returned opening
    at ``first`` ... ``last``: a start gap ``[window.start, first)`` when a bar
    could have opened inside the window before ``first`` (``first - bar >=
    window.start``), and an end gap ``[last + bar, window.end)`` when ``last +
    bar < window.end``. Crypto's rule: every bar period is a bar, no calendar."""
    first = times.iloc[0].to_pydatetime()
    last = times.iloc[-1].to_pydatetime()
    gaps = list(interior)
    if first - bar >= window.start:
        gaps.insert(0, (window.start, first))
    if last + bar < window.end:
        gaps.append((last + bar, window.end))
    return gaps


def _gap(times: pd.Series, first_missing: datetime) -> tuple[datetime, datetime]:
    """The half-open range ``[first missing open, next bar's open)``."""
    after = times[times > first_missing]
    return first_missing, after.iloc[0].to_pydatetime()


# ------------------------------------------------- series join reads (B46)


def _read_spans(
    key: SeriesKey,
    spans: list[tuple[datetime, datetime]],
    *,
    root: Path,
    series: str,
    bars_each: int,
) -> BarsResult:
    """The bars of ``key`` opening inside each half-open span, for
    ``series_join.join_prices_to_series`` only, which has already checked
    every span against the series' registered window. Each span must hold
    exactly ``bars_each`` bars (gaps are never filled: ``DataIntegrityError``).
    The frame holds only the bars inside the spans; the footprint is theirs,
    tagged with the series.

    Only the bars inside the spans are validated, and a refusal names each
    problem's kind and bar time, never its message: B13's messages carry
    prices, and this path may give back returns only (V2-D46; review round 1,
    Codex P1 on #251). A bar between the spans is never read or reported."""
    hull = HalfOpen(min(s for s, _ in spans), max(e for _, e in spans))
    asset = seal_asset(key.instrument_id)
    what = f"{key.source} {key.instrument_id} {key.timeframe.value} for series {series}"
    bars = get_range(root, key, hull.start, hull.end)
    bars = bars.loc[bars["is_final"].to_numpy()].reset_index(drop=True)
    times = bars["open_time"]
    keep = np.zeros(len(bars), dtype=bool)
    for start, end in spans:
        inside = ((times >= start) & (times < end)).to_numpy()
        if int(inside.sum()) != bars_each:
            raise DataIntegrityError(
                f"Refusing {what}: [{start}, {end}) holds {int(inside.sum())} bars, not "
                f"{bars_each}; gaps are never filled."
            )
        keep |= inside
    used = bars.loc[keep].reset_index(drop=True)
    hard = [issue for issue in validate(used, key).issues if issue.kind in HARD_FAILURES]
    if hard:
        where = "; ".join(
            f"[{issue.kind}] at {issue.at.isoformat() if isinstance(issue.at, datetime) else 'an unknown time'}"
            for issue in hard
        )
        raise DataIntegrityError(
            f"Refusing {what}: the stored data inside its event windows has {len(hard)} "
            f"integrity problem(s): {where}. Nothing was returned; prices are not shown on "
            "this path. Repair the stored data with clean() first."
        )
    footprint = Footprint(
        assets=(asset,),
        max_timestamp_read=used["open_time"].iloc[-1].to_pydatetime(),
        snapshot_hashes=(snapshot_hash(used),),
        partial=False,
        series=series,
    )
    return BarsResult(frame=used, footprint=footprint)

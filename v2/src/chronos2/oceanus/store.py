"""Parquet storage, one series per folder, and the snapshot hash.

Layout on disk, one folder per series, ``/`` in an instrument written ``-``:

    <root>/kraken/BTC-USD/1h/v0001.parquet
    <root>/kraken/BTC-USD/1h/v0002.parquet   <- newer version, older kept forever

Ported from v1 ``chronos.oceanus.store`` (B12). Versioning is v1's: every
write that changes anything produces a NEW numbered file holding the complete
current view; existing files are never modified or deleted, and loading reads
the highest version. Only completed bars (``is_final``) are ever stored.

New in v2: a series is named by a ``SeriesKey``; a folder never holds two
series (each file records the key it was written for, and a different key is
refused) and a frame never holds two instruments (``store_bars`` refuses a
stacked multi-asset frame, BUILD_NOTES §4); ``get_range`` takes a half-open
``[start, end)`` of tz-aware UTC timestamps and refuses bare dates; nothing
is fetched from an exchange.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from chronos2.core.canonical import canonical_json
from chronos2.core.timeutil import HalfOpen
from chronos2.oceanus.schema import (
    BAR_COLUMNS,
    FLOAT_COLUMNS,
    SeriesKey,
    is_utc_dtype,
    validate_frame_shape,
)

KEY_METADATA = b"chronos2.series_key"
# Columns (or index levels) that name an instrument in a stacked frame.
INSTRUMENT_COLUMNS = ("instrument_id", "symbol", "ticker", "tic")
_VERSION = re.compile(r"v(\d+)\.parquet")
_HEADER = "|".join(BAR_COLUMNS).encode()
_ROWS_PER_CHUNK = 1 << 16  # bounds memory; SHA-256 of the pieces = SHA-256 of the whole
_TRUE_FALSE = np.array(["False", "True"], dtype=object)
# Whole-second times inside this window are formatted in bulk; any other time
# (a fraction of a second, NaT, or outside it) goes through pandas'
# Timestamp.isoformat one by one, exactly as v1 formatted it.
_BULK_TIMES = (np.datetime64("1970-01-01T00:00:00", "s"), np.datetime64("2200-01-01T00:00:00", "s"))


def store_dir(root: Path, key: SeriesKey) -> Path:
    """The folder holding every version of one series."""
    return Path(root) / key.source / key.instrument_id.replace("/", "-") / key.timeframe.value


def load_stored(root: Path, key: SeriesKey) -> pd.DataFrame:
    """The latest stored version, or an empty frame if nothing is stored."""
    versions = _versions(store_dir(root, key))
    if not versions:
        return _empty_frame()
    table = pq.read_table(versions[-1])
    _check_key(table.schema.metadata, key, versions[-1])
    frame = table.to_pandas()
    validate_frame_shape(frame)
    return frame


def store_bars(root: Path, key: SeriesKey, frame: pd.DataFrame) -> Path | None:
    """Merge ``frame``'s completed bars into what is stored, as a new version.

    Never edits existing files. If the merge changes nothing (the same data
    again), no version is written and None is returned. Where a time exists in
    both, the new values win in the new version; the old version keeps the old
    ones. Returns the path written.
    """
    _refuse_stacked(frame)
    validate_frame_shape(frame)
    final_only = frame.loc[frame["is_final"].to_numpy(), BAR_COLUMNS]
    stored = load_stored(root, key)
    if stored.empty:
        merged = final_only.reset_index(drop=True)
    else:
        merged = (
            pd.concat([stored, final_only])
            .drop_duplicates(subset="open_time", keep="last")  # restatement: new wins
            .sort_values("open_time", kind="stable")
            .reset_index(drop=True)
        )
    if snapshot_hash(merged) == snapshot_hash(stored):
        return None  # nothing new and nothing restated -> no new version

    folder = store_dir(root, key)
    folder.mkdir(parents=True, exist_ok=True)
    versions = _versions(folder)
    number = _number(versions[-1]) + 1 if versions else 1
    path = folder / f"v{number:04d}.parquet"
    if path.exists():
        raise FileExistsError(f"{path} already exists; versions are never overwritten")
    table = pa.Table.from_pandas(merged, preserve_index=False)
    metadata = {**(table.schema.metadata or {}), KEY_METADATA: _key_text(key).encode()}
    partial = folder / f".{path.name}.partial"
    pq.write_table(table.replace_schema_metadata(metadata), partial)
    partial.rename(path)
    return path


def get_range(root: Path, key: SeriesKey, start: datetime, end: datetime) -> pd.DataFrame:
    """Stored bars whose ``open_time`` lies in ``[start, end)``.

    ``start`` and ``end`` must be tz-aware UTC datetimes: a bare ``date``, a
    naive datetime or another zone raises, so a range end can never be read
    as a midnight nobody meant (BUILD_NOTES §1).
    """
    window = HalfOpen(start, end)
    bars = load_stored(root, key)
    times = bars["open_time"]
    inside = (times >= window.start) & (times < window.end)
    return bars.loc[inside.to_numpy()].reset_index(drop=True)


def snapshot_hash(frame: pd.DataFrame) -> str:
    """Content hash (SHA-256) of a table of bars, exactly v1's.

    Built from a canonical text form of the data itself, not from Parquet
    bytes, so the same bars give the same hash on any machine. Rows are
    sorted by ``open_time`` first, so their order does not matter.

    The text is v1's, byte for byte: one line per bar,
    ``<open_time.isoformat()>|<repr(open)>|...|<repr(volume)>|<is_final>``,
    after the header line of column names. It is built a column at a time
    instead of a row at a time. Each number still goes through Python's own
    ``float.__repr__`` -- the formatter that *defines* v1's hash -- because a
    faster formatter is not the same function: Arrow's, measured during B12,
    writes ``1.0`` as ``1`` and ``1e-05`` as ``0.00001``. ``open_time``
    needs one bulk format for whole seconds and falls back, time by time, to
    ``Timestamp.isoformat`` for anything else. A stable sort replaces v1's
    default one; the two order rows alike whenever times are unique, as
    ``validate_frame_shape`` requires of every stored frame.
    """
    _check_hashable(frame)
    hasher = hashlib.sha256(_HEADER)
    if not len(frame):
        return hasher.hexdigest()
    ordered = frame.sort_values("open_time", kind="stable")
    times = ordered["open_time"]
    wall = times.dt.tz_localize(None).to_numpy()  # UTC clock time, no zone
    numbers = [ordered[name].to_numpy(dtype=np.float64) for name in FLOAT_COLUMNS]
    finals = ordered["is_final"].to_numpy().astype(bool)
    for start in range(0, len(ordered), _ROWS_PER_CHUNK):
        stop = start + _ROWS_PER_CHUNK
        columns = [_isoformat_utc(times, wall, start, stop)]
        columns += [list(map(float.__repr__, values[start:stop].tolist())) for values in numbers]
        columns.append(_TRUE_FALSE[finals[start:stop].astype(np.intp)].tolist())
        hasher.update(("\n".join(map("|".join, zip(*columns, strict=True))) + "\n").encode())
    return hasher.hexdigest()


def snapshot_hash_rowwise(frame: pd.DataFrame) -> str:
    """v1's ``snapshot_hash``, row by row: the definition, kept as the
    reference the fast version is tested against. Slow on large frames."""
    _check_hashable(frame)
    hasher = hashlib.sha256()
    hasher.update(_HEADER)
    ordered = frame.sort_values("open_time") if len(frame) else frame
    for row in ordered.itertuples(index=False):
        # repr() of a Python float is exact (shortest round-trip form),
        # so no precision is lost and no platform formatting sneaks in.
        line = (
            f"{row.open_time.isoformat()}|{float(row.open)!r}|{float(row.high)!r}"
            f"|{float(row.low)!r}|{float(row.close)!r}|{float(row.volume)!r}"
            f"|{bool(row.is_final)}\n"
        )
        hasher.update(line.encode())
    return hasher.hexdigest()


# ------------------------------------------------------------------ helpers


def _isoformat_utc(times: pd.Series, wall: np.ndarray, start: int, stop: int) -> list[str]:
    """``Timestamp.isoformat()`` of ``times[start:stop]``, as v1 wrote it."""
    chunk = wall[start:stop]
    seconds = chunk.astype("datetime64[s]")
    text = np.char.add(np.datetime_as_string(seconds, unit="s"), "+00:00").tolist()
    one_by_one = (chunk != seconds) | (chunk < _BULK_TIMES[0]) | (chunk >= _BULK_TIMES[1])
    for k in np.flatnonzero(one_by_one):
        text[k] = times.iloc[start + k].isoformat()
    return text


def _check_hashable(frame: pd.DataFrame) -> None:
    missing = [name for name in BAR_COLUMNS if name not in frame.columns]
    if missing:
        raise ValueError(f"cannot hash a frame without {missing}")
    if len(frame) and not is_utc_dtype(frame["open_time"].dtype):
        raise ValueError(
            f"open_time must be tz-aware UTC to be hashed, got dtype {frame['open_time'].dtype}"
        )


def _refuse_stacked(frame: pd.DataFrame) -> None:
    """A store call takes one series. A frame naming two or more instruments
    -- in a column, an index level, or the outer level of wide columns -- is
    refused before anything is read or written."""
    named: dict[str, list] = {}
    for name in INSTRUMENT_COLUMNS:
        if name in frame.columns:
            named[name] = frame[name].dropna().unique().tolist()
        elif name in (frame.index.names or []):
            named[name] = frame.index.get_level_values(name).dropna().unique().tolist()
    if isinstance(frame.columns, pd.MultiIndex):
        named["the outer column level"] = frame.columns.get_level_values(0).unique().tolist()
    for where, instruments in named.items():
        if len(instruments) > 1:
            raise ValueError(
                f"store_bars refuses a stacked multi-asset frame: {where} holds more than "
                f"one instrument ({len(instruments)}: {sorted(map(str, instruments))[:5]}). "
                "One series per call and per folder (BUILD_NOTES §4)."
            )


def _key_text(key: SeriesKey) -> str:
    return canonical_json(
        {
            "instrument_id": key.instrument_id,
            "source": key.source,
            "asset_class": key.asset_class,
            "timeframe": key.timeframe,
        }
    )


def _check_key(metadata: dict | None, key: SeriesKey, path: Path) -> None:
    written = (metadata or {}).get(KEY_METADATA)
    if written is None:
        raise ValueError(f"{path} records no series key; it was not written by store_bars")
    if written.decode() != _key_text(key):
        raise ValueError(
            f"{path.parent} holds another series ({json.loads(written)}), not {key}. "
            "One folder holds one series."
        )


def _number(path: Path) -> int:
    return int(_VERSION.fullmatch(path.name).group(1))


def _versions(folder: Path) -> list[Path]:
    """Version files, oldest first, ordered by number rather than by name."""
    if not folder.is_dir():
        return []
    return sorted((p for p in folder.iterdir() if _VERSION.fullmatch(p.name)), key=_number)


def _empty_frame() -> pd.DataFrame:
    frame = pd.DataFrame({name: pd.Series(dtype="float64") for name in BAR_COLUMNS})
    frame["open_time"] = pd.Series(dtype="datetime64[us, UTC]")
    frame["is_final"] = pd.Series(dtype="bool")
    return frame[BAR_COLUMNS]


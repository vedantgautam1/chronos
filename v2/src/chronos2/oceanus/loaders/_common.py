"""What both candle-file loaders share: read, check, store, and record the file.

A loader reads the file's bytes **once**, hashes those bytes, and parses the
same bytes, so the SHA-256 it records is the SHA-256 of what it loaded.
Rows are numbered from 1, counting data rows only (a header row is not row 1).

The record of the file is a small JSON file beside the stored version
(``v0001.source.json`` next to ``v0001.parquet``). B12's store writes
only the series key into a version's Parquet metadata and may not be changed
here, and a stored version is never rewritten, so the loader writes its record
beside it. It names the loader, the source, the snapshot hash of the stored
bars and every file that fed the series.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from chronos2.oceanus.door import HARD_FAILURES
from chronos2.oceanus.instruments import seal_asset
from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey
from chronos2.oceanus.store import (
    _versions,
    load_stored,
    snapshot_hash,
    store_bars,
    store_dir,
)
from chronos2.oceanus.validate import validate

PRICES = ("open", "high", "low", "close")
MAX_SECONDS = 4_102_444_800  # 2100-01-01; a larger "timestamp" is not seconds


class LoaderError(ValueError):
    """The file can't be loaded as it stands; nothing was stored."""


@dataclass(frozen=True)
class LoadResult:
    written: Path | None  # the new version, or None if the file added nothing
    rows: int
    sha256: str  # of the file's bytes
    snapshot_hash: str  # of the whole stored series after this load


def load_candles(path: Path, *, key: SeriesKey, loader: str, names: list[str], header: bool, root: Path) -> LoadResult:
    seal_asset(key.instrument_id)  # an instrument no seal date guards is refused up front
    raw = Path(path).read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    frame = _frame(raw, names, header, key)
    written = store_bars(root, key, frame)
    if written is not None:
        stamp = {
            "file_name": Path(path).name,
            "sha256": sha256,
            "rows": len(frame),
            "first_open": frame["open_time"].iloc[0].isoformat(),
            "last_open": frame["open_time"].iloc[-1].isoformat(),
        }
        _write_record(root, key, written, loader, stamp)
    return LoadResult(written, len(frame), sha256, snapshot_hash(load_stored(root, key)))


def read_provenance(root: Path, key: SeriesKey) -> dict | None:
    """The record of the latest stored version of ``key``, or None."""
    versions = _versions(store_dir(root, key))
    return _record_of(versions[-1]) if versions and _record_path(versions[-1]).is_file() else None


# ------------------------------------------------------------------ helpers


def _record_path(version: Path) -> Path:
    return version.with_name(version.stem + ".source.json")


def _record_of(version: Path) -> dict:
    return json.loads(_record_path(version).read_text())


def _write_record(root: Path, key: SeriesKey, version: Path, loader: str, stamp: dict) -> None:
    older = _versions(version.parent)[:-1]
    files = _record_of(older[-1])["files"] if older and _record_path(older[-1]).is_file() else []
    record = {
        "loader": loader,
        "source": key.source,
        "instrument_id": key.instrument_id,
        "timeframe": key.timeframe.value,
        "version": version.name,
        "snapshot_hash": snapshot_hash(load_stored(root, key)),
        "files": [*files, stamp],
    }
    target = _record_path(version)
    partial = target.with_name(f".{target.name}.partial")
    partial.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    partial.rename(target)


def _frame(raw: bytes, names: list[str], header: bool, key: SeriesKey) -> pd.DataFrame:
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8"))))
    except UnicodeDecodeError as exc:
        raise LoaderError(f"the file is not UTF-8 text: {exc}") from exc
    if header:
        first = rows.pop(0) if rows else []
        if first != names[: len(first)] or len(first) != len(names):
            raise LoaderError(f"the header row must be {','.join(names)}, got {','.join(first)!r}")
    if not rows:
        raise LoaderError("the file has no data rows")
    for n, fields in enumerate(rows, 1):
        if len(fields) != len(names):
            raise LoaderError(f"row {n}: {len(fields)} fields, expected {len(names)} ({','.join(names)})")
    columns = dict(zip(names, zip(*rows, strict=True), strict=True))
    numbers = {name: _numbers(columns[name], name) for name in ("timestamp", *PRICES, "volume")}
    if "trades" in columns:
        numbers["trades"] = _numbers(columns["trades"], "trades")
    _first_bad(numbers)
    seconds = numbers["timestamp"][0]
    _check_order(seconds)
    frame = pd.DataFrame(
        {
            "open_time": pd.to_datetime(seconds.astype(np.int64), unit="s", utc=True),
            **{name: numbers[name][0] for name in (*PRICES, "volume")},
            "is_final": np.ones(len(seconds), dtype=bool),  # a candle file holds completed bars
        }
    )[BAR_COLUMNS]
    for issue in validate(frame, key).issues:
        if issue.kind in HARD_FAILURES:
            detail = re.sub(r"^row \d+( \([^)]*\))?: ", "", issue.message)
            raise LoaderError(f"row {issue.row + 1}: {issue.kind}: {detail}")
    return frame


def _numbers(values: tuple[str, ...], name: str) -> tuple[np.ndarray, np.ndarray]:
    """The column as float64, and a mask of the rows that are not usable."""
    parsed = pd.to_numeric(pd.Series(values, dtype="string"), errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    bad = ~np.isfinite(parsed)
    if name == "timestamp":
        bad |= (parsed != np.floor(parsed)) | (parsed < 0) | (parsed >= MAX_SECONDS)
    elif name == "trades":
        bad |= (parsed != np.floor(parsed)) | (parsed < 0)
    return np.where(bad, 0.0, parsed), bad


def _first_bad(numbers: dict[str, tuple[np.ndarray, np.ndarray]]) -> None:
    worst: tuple[int, str] | None = None
    for name, (_, bad) in numbers.items():
        at = np.flatnonzero(bad)
        if len(at) and (worst is None or at[0] < worst[0]):
            worst = (int(at[0]), name)
    if worst is not None:
        what = "whole seconds" if worst[1] == "timestamp" else "a number"
        raise LoaderError(f"row {worst[0] + 1}: {worst[1]} is not {what} (finite, and not negative)")


def _check_order(seconds: np.ndarray) -> None:
    steps = np.diff(seconds)
    at = np.flatnonzero(steps <= 0)
    if len(at):
        n = int(at[0]) + 2  # the later row of the pair, counting from 1
        if steps[at[0]] == 0:
            raise LoaderError(f"row {n}: duplicate timestamp, the same as row {n - 1} (a candle file has one row per interval)")
        raise LoaderError(f"row {n}: timestamp is earlier than row {n - 1} (the file is not in time order)")

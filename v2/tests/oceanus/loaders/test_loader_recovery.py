"""B15, Codex's P2 on #202: a load that stops between storing the bars and
writing their record.

The crash is simulated by deleting the record beside the stored version: the
store then holds exactly what a load leaves when it stops right after
``store_bars``. Nothing is patched.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from chronos2.oceanus.loaders import LoaderError, read_provenance
from chronos2.oceanus.loaders.kraken_ohlcvt import load_kraken_ohlcvt
from chronos2.oceanus.schema import SeriesKey, Timeframe
from chronos2.oceanus.store import store_dir

MINUTE = timedelta(minutes=1)
FIRST = datetime(2026, 3, 1, tzinfo=UTC)
KEY = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.M1)


def kraken_file(tmp_path: Path, name: str, start: int, n: int) -> Path:
    lines = []
    for i in range(start, start + n):
        base = 60000.0 + 0.5 * i
        stamp = int((FIRST + i * MINUTE).timestamp())
        lines.append(f"{stamp},{base},{base + 2},{base - 2},{base + 1},{1.25 + i / 1000},{3 + i % 5}")
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n")
    return path


def load(path: Path, root: Path):
    return load_kraken_ohlcvt(path, instrument_id="XBTUSD", timeframe=Timeframe.M1, root=root)


def crash_after_store(root: Path) -> Path:
    """The state a load leaves when it stops after ``store_bars``: the version, no record."""
    version = max(store_dir(root, KEY).glob("v*.parquet"))
    version.with_name(version.stem + ".source.json").unlink()
    return version


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_reloading_the_same_file_repairs_the_missing_record(tmp_path):
    root, day1 = tmp_path / "store", kraken_file(tmp_path, "day1.csv", 0, 120)
    load(day1, root)
    version = crash_after_store(root)
    assert read_provenance(root, KEY) is None
    again = load(day1, root)
    assert again.written is None, "the bars are already stored: no new version"
    record = read_provenance(root, KEY)
    assert record is not None, "the re-load must repair the record, not succeed silently"
    assert record["version"] == version.name
    assert [f["sha256"] for f in record["files"]] == [sha(day1)]
    assert record["files"][0]["repaired"] is True
    assert record["snapshot_hash"] == again.snapshot_hash


def test_a_later_append_carries_the_whole_file_history(tmp_path):
    root = tmp_path / "store"
    day1, day2 = kraken_file(tmp_path, "day1.csv", 0, 120), kraken_file(tmp_path, "day2.csv", 120, 120)
    day0 = kraken_file(tmp_path, "day0.csv", -120, 120)
    load(day0, root)
    load(day1, root)
    crash_after_store(root)
    load(day1, root)  # the repair
    load(day2, root)
    record = read_provenance(root, KEY)
    assert record["version"] == "v0003.parquet"
    assert [f["file_name"] for f in record["files"]] == ["day0.csv", "day1.csv", "day2.csv"]
    assert [f["sha256"] for f in record["files"]] == [sha(day0), sha(day1), sha(day2)]


def test_appending_past_a_missing_record_is_refused_and_stores_nothing(tmp_path):
    root = tmp_path / "store"
    day1, day2 = kraken_file(tmp_path, "day1.csv", 0, 120), kraken_file(tmp_path, "day2.csv", 120, 120)
    load(day1, root)
    crash_after_store(root)
    with pytest.raises(LoaderError, match=r"v0001\.parquet has no record.*Re-load that file first"):
        load(day2, root)
    assert [p.name for p in sorted(store_dir(root, KEY).glob("v*.parquet"))] == ["v0001.parquet"]


def test_reloading_an_older_file_does_not_repair_a_newer_version(tmp_path):
    """Codex's second P2 on #202, its exact case: day0, day1 (crash), then day0 again."""
    root = tmp_path / "store"
    day0, day1 = kraken_file(tmp_path, "day0.csv", 0, 120), kraken_file(tmp_path, "day1.csv", 120, 120)
    load(day0, root)
    load(day1, root)
    crash_after_store(root)  # v0002 (day1) loses its record
    with pytest.raises(LoaderError, match=r"v0002\.parquet has no record.*Re-load that file first"):
        load(day0, root)
    assert read_provenance(root, KEY) is None, "day0 must not be recorded as v0002's file"
    load(day1, root)  # the right file repairs it
    assert [f["file_name"] for f in read_provenance(root, KEY)["files"]] == ["day0.csv", "day1.csv"]

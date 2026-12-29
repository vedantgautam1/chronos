"""B15 known answers: the Kraken OHLCVT candle loader.

Synthetic files only (BUILD_NOTES §4: the real layout is [Likely], not yet
checked against a real Kraken file). A Kraken candle file has no header row:
``timestamp`` (whole seconds, the bar's open), ``open, high, low, close,
volume, trades``. Every read-back here goes through the door (B14), so the
loader, the store and the seal are crossed in one path.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from chronos2.oceanus.door import SealedDataError, available_range, get_bars
from chronos2.oceanus.instruments import UnknownInstrumentError
from chronos2.oceanus.loaders import LoaderError, read_provenance
from chronos2.oceanus.loaders.kraken_ohlcvt import (
    VERIFIED_AGAINST_REAL_FILE,
    load_kraken_ohlcvt,
)
from chronos2.oceanus.schema import SeriesKey, Timeframe
from chronos2.oceanus.store import store_dir

MINUTE = timedelta(minutes=1)
FIRST = datetime(2026, 3, 1, tzinfo=UTC)
SEAL = datetime(2026, 4, 1, tzinfo=UTC)
KEY = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.M1)


assert int(FIRST.timestamp()) == 1772323200  # the literal seconds used in the bad rows below


def row(i: int, first: datetime = FIRST) -> str:
    base = 60000.0 + 0.5 * i
    stamp = int((first + i * MINUTE).timestamp())
    return f"{stamp},{base},{base + 2},{base - 2},{base + 1},{1.25 + i / 1000},{3 + i % 5}"


def write(tmp_path: Path, lines: list[str], name: str = "XBTUSD_1.csv") -> Path:
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n")
    return path


def kraken_file(tmp_path: Path, n: int, first: datetime = FIRST) -> Path:
    return write(tmp_path, [row(i, first) for i in range(n)])


def load(path: Path, root: Path):
    return load_kraken_ohlcvt(path, instrument_id="XBTUSD", timeframe=Timeframe.M1, root=root)


def test_a_1440_row_file_loads_to_1440_bars_and_records_the_files_sha256(tmp_path):
    path = kraken_file(tmp_path, 1440)
    root = tmp_path / "store"
    result = load(path, root)
    assert result.rows == 1440
    got = get_bars(KEY, FIRST, FIRST + 1440 * MINUTE, purpose="research", root=root)
    assert len(got.frame) == 1440
    assert got.frame["open_time"].iloc[0] == FIRST
    assert got.frame["open_time"].iloc[-1] == FIRST + 1439 * MINUTE
    assert got.frame["open"].iloc[0] == 60000.0
    assert got.frame["volume"].iloc[1] == 1.251
    assert not got.footprint.partial
    expected = hashlib.sha256(path.read_bytes()).hexdigest()
    record = read_provenance(root, KEY)
    assert record["files"][0]["sha256"] == expected
    assert result.sha256 == expected
    assert record["files"][0]["file_name"] == "XBTUSD_1.csv"
    assert record["files"][0]["rows"] == 1440
    assert record["snapshot_hash"] == got.footprint.snapshot_hashes[0]


def test_a_non_monotonic_timestamp_is_rejected_with_the_row_number(tmp_path):
    lines = [row(i) for i in range(10)]
    lines[4] = row(2)  # the 5th data row goes back in time
    root = tmp_path / "store"
    with pytest.raises(LoaderError, match=r"row 5\b"):
        load(write(tmp_path, lines), root)
    assert not store_dir(root, KEY).exists()  # nothing was stored


def test_a_duplicated_timestamp_is_rejected_with_the_row_number(tmp_path):
    lines = [row(i) for i in range(10)]
    lines[6] = lines[5]
    root = tmp_path / "store"
    with pytest.raises(LoaderError, match=r"row 7\b.*duplicate"):
        load(write(tmp_path, lines), root)
    assert not store_dir(root, KEY).exists()


def test_loading_the_same_file_twice_stores_nothing_new(tmp_path):
    path = kraken_file(tmp_path, 120)
    root = tmp_path / "store"
    first = load(path, root)
    before = get_bars(KEY, FIRST, FIRST + 120 * MINUTE, purpose="research", root=root)
    provenance = read_provenance(root, KEY)
    second = load(path, root)
    after = get_bars(KEY, FIRST, FIRST + 120 * MINUTE, purpose="research", root=root)
    assert first.written is not None
    assert second.written is None
    assert len(list(store_dir(root, KEY).glob("v*.parquet"))) == 1
    assert after.footprint.snapshot_hashes == before.footprint.snapshot_hashes
    assert read_provenance(root, KEY) == provenance


def test_the_seal_still_holds_bars_past_it_load_completely_but_cannot_be_read(tmp_path):
    first = SEAL - 60 * MINUTE
    path = kraken_file(tmp_path, 180, first)  # 23:00 on 31 Mar to 01:59 on 1 Apr
    root = tmp_path / "store"
    assert load(path, root).rows == 180
    assert available_range(KEY, root=root) == (first, first + 180 * MINUTE)  # the store kept all
    before_seal = get_bars(KEY, first, SEAL, purpose="research", root=root)
    assert len(before_seal.frame) == 60
    with pytest.raises(SealedDataError):
        get_bars(KEY, first, SEAL + 60 * MINUTE, purpose="research", root=root)
    with pytest.raises(SealedDataError):
        get_bars(KEY, SEAL, SEAL + 60 * MINUTE, purpose="research", root=root)


@pytest.mark.parametrize(
    "bad, reason",
    [
        # Each is the third row and carries the third row's own time (FIRST + 2 minutes).
        ("1772323320,60000,59990,59995,60001,1.0,3", "ohlc"),  # high < low
        ("1772323320,60000,60002,59998,60001,-1.0,3", "impossible_value"),  # negative volume
        ("1772323320,60000,60002,59998,60001,1.0", "6 fields, expected 7"),  # six fields
        ("1772323320.5,60000,60002,59998,60001,1.0,3", "timestamp is not whole seconds"),
        ("1772323320,60000,60002,59998,abc,1.0,3", "close is not a number"),
    ],
)
def test_a_malformed_or_impossible_row_is_rejected_and_nothing_is_stored(tmp_path, bad, reason):
    root = tmp_path / "store"
    with pytest.raises(LoaderError, match=rf"row 3\b.*{reason}"):
        load(write(tmp_path, [row(0), row(1), bad]), root)
    assert not store_dir(root, KEY).exists()


def test_an_instrument_with_no_seal_mapping_is_refused_before_anything_is_read(tmp_path):
    with pytest.raises(UnknownInstrumentError):
        load_kraken_ohlcvt(
            kraken_file(tmp_path, 5), instrument_id="DOGEUSD", timeframe=Timeframe.M1, root=tmp_path / "s"
        )


def test_a_second_file_that_adds_bars_keeps_both_files_on_record(tmp_path):
    root = tmp_path / "store"
    one = write(tmp_path, [row(i) for i in range(60)], "a.csv")
    two = write(tmp_path, [row(i) for i in range(60, 120)], "b.csv")
    load(one, root)
    load(two, root)
    record = read_provenance(root, KEY)
    assert [f["file_name"] for f in record["files"]] == ["a.csv", "b.csv"]
    assert [f["sha256"] for f in record["files"]] == [
        hashlib.sha256(p.read_bytes()).hexdigest() for p in (one, two)
    ]
    assert len(get_bars(KEY, FIRST, FIRST + 120 * MINUTE, purpose="research", root=root).frame) == 120


def test_the_real_file_flag_starts_false():
    assert VERIFIED_AGAINST_REAL_FILE is False

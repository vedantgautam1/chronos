"""B15 known answers: the Bitstamp minute-set loader (a stand-in until a real Kraken file).

Synthetic sample in the layout the loader documents [Guessing -- not checked
against ``ff137/bitstamp-btcusd-minute-data``]: a header row
``timestamp,open,high,low,close,volume``, ``timestamp`` in whole seconds.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from chronos2.oceanus.door import SealedDataError, get_bars
from chronos2.oceanus.instruments import seal_asset
from chronos2.oceanus.loaders import LoaderError, read_provenance
from chronos2.oceanus.loaders.bitstamp_minute import (
    VERIFIED_AGAINST_REAL_FILE,
    load_bitstamp_minute,
)
from chronos2.oceanus.schema import SeriesKey, Timeframe
from chronos2.oceanus.store import store_dir

MINUTE = timedelta(minutes=1)
FIRST = datetime(2024, 1, 1, tzinfo=UTC)
KEY = SeriesKey(instrument_id="BTCUSD", source="bitstamp", asset_class="crypto", timeframe=Timeframe.M1)
HEADER = "timestamp,open,high,low,close,volume"


def row(i: int, first: datetime = FIRST) -> str:
    base = 42000.0 + 0.25 * i
    return f"{int((first + i * MINUTE).timestamp())},{base},{base + 1},{base - 1},{base + 0.5},{0.5 + i / 100}"


def sample(tmp_path: Path, n: int, first: datetime = FIRST, header: str = HEADER) -> Path:
    path = tmp_path / "btcusd_1m.csv"
    path.write_text("\n".join([header, *(row(i, first) for i in range(n))]) + "\n")
    return path


def test_the_bitstamp_series_maps_to_the_btc_seal_asset():
    assert seal_asset("BTCUSD") == "BTC"


def test_after_loading_the_sample_get_bars_works_and_the_record_names_bitstamp(tmp_path):
    path = sample(tmp_path, 600)
    root = tmp_path / "store"
    result = load_bitstamp_minute(path, root=root)
    assert result.rows == 600
    got = get_bars(KEY, FIRST, FIRST + 600 * MINUTE, purpose="research", root=root)
    assert len(got.frame) == 600
    assert got.frame["open_time"].iloc[-1] == FIRST + 599 * MINUTE
    assert got.frame["close"].iloc[0] == 42000.5
    assert got.footprint.assets == ("BTC",)
    assert not got.footprint.partial
    # The footprint's snapshot hash is the one the loader recorded, and that record says "bitstamp".
    record = read_provenance(root, KEY)
    assert record["source"] == "bitstamp"
    assert record["snapshot_hash"] == got.footprint.snapshot_hashes[0]
    assert record["files"][0]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert store_dir(root, KEY).parts[-3:] == ("bitstamp", "BTCUSD", "1m")


def test_bitstamp_bars_past_the_seal_load_but_cannot_be_read(tmp_path):
    first = datetime(2026, 3, 31, 23, tzinfo=UTC)
    root = tmp_path / "store"
    assert load_bitstamp_minute(sample(tmp_path, 180, first), root=root).rows == 180
    assert len(get_bars(KEY, first, first + 60 * MINUTE, purpose="research", root=root).frame) == 60
    with pytest.raises(SealedDataError):
        get_bars(KEY, first, first + 120 * MINUTE, purpose="research", root=root)


def test_the_same_sample_twice_stores_nothing_new(tmp_path):
    path, root = sample(tmp_path, 60), tmp_path / "store"
    assert load_bitstamp_minute(path, root=root).written is not None
    assert load_bitstamp_minute(path, root=root).written is None
    assert len(list(store_dir(root, KEY).glob("v*.parquet"))) == 1


def test_a_duplicate_or_backwards_timestamp_is_rejected_with_the_row_number(tmp_path):
    root = tmp_path / "store"
    path = tmp_path / "bad.csv"
    path.write_text("\n".join([HEADER, row(0), row(1), row(2), row(2)]) + "\n")
    with pytest.raises(LoaderError, match=r"row 4\b.*duplicate"):
        load_bitstamp_minute(path, root=root)
    path.write_text("\n".join([HEADER, row(0), row(5), row(2)]) + "\n")
    with pytest.raises(LoaderError, match=r"row 3\b"):
        load_bitstamp_minute(path, root=root)
    assert not store_dir(root, KEY).exists()


def test_a_file_without_the_documented_header_is_refused(tmp_path):
    with pytest.raises(LoaderError, match="header"):
        load_bitstamp_minute(sample(tmp_path, 5, header="time,o,h,l,c,v"), root=tmp_path / "s")


def test_the_real_file_flag_starts_false():
    assert VERIFIED_AGAINST_REAL_FILE is False

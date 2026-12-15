"""Phase 3 tests: roundtrip, versioning, load-if-present, snapshot hash.

Ported from v1 `tests/oceanus/test_store.py` by B12. Three kinds of change
and no others, so each assertion below is v1's:

* imports;
* the call sites: v1 named a series by ``(symbol, timeframe, ..., root=)``;
  v2's spec gives ``store_bars(root, key, frame)``, ``load_stored(root, key)``
  and ``get_range(root, key, start, end)``, with ``KEY`` the v2 identity of
  the same series;
* v1's two ``get_range`` tests drove the Binance fetch path through a
  ``FakeExchange``. v2's store fetches nothing (fetching is not in B12), so
  each is replaced by a store-only equivalent of what it checked, named and
  explained where it stands.

Everything runs against a temporary directory (pytest's tmp_path): no
network, no touching data/.
"""

from datetime import datetime, timedelta, timezone

import pandas as pd

from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.store import get_range, load_stored, snapshot_hash, store_bars

START = datetime(2026, 1, 1, tzinfo=timezone.utc)  # noqa: UP017 -- v1's line, kept
KEY = SeriesKey(
    instrument_id="BTC/USDT", source="kraken", asset_class="crypto", timeframe=Timeframe.H1
)


def make_bars(n: int, first: datetime = START, base_price: float = 100.0) -> pd.DataFrame:
    """A frame of n completed hourly bars starting at `first`."""
    rows = [
        {
            "open_time": pd.Timestamp(first + timedelta(hours=i)),  # already UTC-aware
            "open": base_price + i,
            "high": base_price + i + 1,
            "low": base_price + i - 1,
            "close": base_price + i + 0.5,
            "volume": 10.0,
            "is_final": True,
        }
        for i in range(n)
    ]
    return pd.DataFrame(rows, columns=BAR_COLUMNS)


def test_store_then_load_roundtrip(tmp_path):
    bars = make_bars(24)
    store_bars(tmp_path, KEY, bars)
    loaded = load_stored(tmp_path, KEY)
    pd.testing.assert_frame_equal(loaded, bars)


def test_non_final_bars_are_never_stored(tmp_path):
    bars = make_bars(5)
    bars.loc[4, "is_final"] = False  # pretend the last bar is still forming
    store_bars(tmp_path, KEY, bars)
    loaded = load_stored(tmp_path, KEY)
    assert len(loaded) == 4
    assert loaded["is_final"].all()


def test_storing_same_data_again_writes_no_new_version(tmp_path):
    bars = make_bars(24)
    first_path = store_bars(tmp_path, KEY, bars)
    second_path = store_bars(tmp_path, KEY, bars)
    assert first_path is not None
    assert second_path is None  # unchanged -> no v0002
    folder = first_path.parent
    assert len(list(folder.glob("v*.parquet"))) == 1


def test_new_data_creates_new_version_and_old_is_untouched(tmp_path):
    v1 = store_bars(tmp_path, KEY, make_bars(24))
    v1_bytes = v1.read_bytes()

    more = make_bars(24, first=START + timedelta(hours=24))  # the next day
    v2 = store_bars(tmp_path, KEY, more)

    assert v2 is not None and v2 != v1
    assert v1.read_bytes() == v1_bytes  # old version byte-identical
    assert len(load_stored(tmp_path, KEY)) == 48


def test_restated_candle_new_wins_old_version_preserved(tmp_path):
    original = make_bars(24)
    v1 = store_bars(tmp_path, KEY, original)

    restated = make_bars(24)
    restated.loc[10, "close"] = 999.0  # exchange revised one candle
    restated.loc[10, "high"] = 999.0
    v2 = store_bars(tmp_path, KEY, restated)

    assert v2 is not None
    latest = load_stored(tmp_path, KEY)
    assert latest.loc[10, "close"] == 999.0  # new value won
    old = pd.read_parquet(v1)
    assert old.loc[10, "close"] == original.loc[10, "close"]  # history intact


def test_get_range_serves_from_disk_and_writes_nothing(tmp_path):
    """Replaces v1's ``test_get_range_fetches_once_then_serves_from_disk``.

    v1 checked that a second identical request made no new network call and
    returned the same frame. Store-only, the same promise is: the bars come
    from disk, twice in a row identically, and reading writes no new version.
    """
    v1 = store_bars(tmp_path, KEY, make_bars(48))
    end = START + timedelta(hours=48)

    first = get_range(tmp_path, KEY, START, end)
    versions_after_first = sorted(v1.parent.glob("v*.parquet"))
    assert len(first) == 48

    second = get_range(tmp_path, KEY, START, end)
    assert sorted(v1.parent.glob("v*.parquet")) == versions_after_first == [v1]
    pd.testing.assert_frame_equal(first, second)


def test_get_range_after_an_overlapping_extension_has_no_duplicates(tmp_path):
    """Replaces v1's ``test_get_range_fetches_only_the_missing_edge``.

    v1 stored one day, asked for two, and checked that the second day was
    added without duplicating the first. Store-only: store one day, then store
    two days that overlap it, and ask for both.
    """
    store_bars(tmp_path, KEY, make_bars(24))

    # Extend the store one day further, overlapping the day already held.
    store_bars(tmp_path, KEY, make_bars(48))
    frame = get_range(tmp_path, KEY, START, START + timedelta(hours=48))
    assert len(frame) == 48
    assert not frame["open_time"].duplicated().any()


def test_snapshot_hash_is_stable_and_content_sensitive(tmp_path):
    bars = make_bars(24)
    assert snapshot_hash(bars) == snapshot_hash(bars.copy())  # same data, same hash
    assert snapshot_hash(bars) == snapshot_hash(bars.sample(frac=1))  # row order irrelevant

    changed = make_bars(24)
    changed.loc[3, "close"] += 0.00001  # one tiny change anywhere
    assert snapshot_hash(changed) != snapshot_hash(bars)  # -> different hash

    # And the hash survives a disk roundtrip (Parquet preserves the values).
    store_bars(tmp_path, KEY, bars)
    assert snapshot_hash(load_stored(tmp_path, KEY)) == snapshot_hash(bars)

"""B22B: the `oceanus` survivors G2's sabotage run marked "test owed" (39 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Every test fails with its
rows' change applied and passes on the real code. Four rows are shown to be
equivalent changes instead (``clean.py:160``, ``clean.py:163``,
``loaders/_common.py:83``, ``store.py:238``); they get no test, and
``docs/v2/build/sabotage/G2-owed-closed.md`` gives the reason for each.

``store.py:104`` (a version file that already exists) is reachable only when a
second writer stores a version between ``store_bars`` listing the folder and
writing its own. ``test_a_version_stored_by_another_writer_is_never_overwritten``
stages that second writer through ``pathlib`` -- the standard library, not a
module any build delivered -- and leaves ``chronos2`` itself untouched.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest
from test_oceanus_store import KEY, make_bars

from chronos2.oceanus.clean import CleaningPolicy, clean
from chronos2.oceanus.loaders import LoaderError, read_provenance
from chronos2.oceanus.loaders.kraken_ohlcvt import load_kraken_ohlcvt
from chronos2.oceanus.schema import (
    BAR_COLUMNS,
    Bar,
    SeriesKey,
    Timeframe,
    validate_frame_shape,
)
from chronos2.oceanus.store import KEY_METADATA, snapshot_hash, store_bars, store_dir
from chronos2.oceanus.validate import ValidationReport, validate

T0 = datetime(2026, 1, 1, tzinfo=UTC)
HOUR = timedelta(hours=1)


def bars(*rows):
    """Hourly bars from (open, high, low, close, volume) tuples."""
    return pd.DataFrame(
        [{"open_time": pd.Timestamp(T0 + i * HOUR), "open": float(o), "high": float(h),
          "low": float(lo), "close": float(c), "volume": float(v), "is_final": True}
         for i, (o, h, lo, c, v) in enumerate(rows)],
        columns=BAR_COLUMNS,
    )


NORMAL = (100, 101, 99, 100.5, 10)
FLAT = (100, 100, 100, 100, 10)


def cleaned(frame, policy=None):
    return clean(frame, validate(frame, KEY), policy or CleaningPolicy())


def kept_times(result):
    return list(result.frame["open_time"])


# ------------------------------------------------------------------ validate.py


def test_a_flat_bar_has_no_ohlc_problem():
    """Closes `validate.py:202`, comparison 1: `h < lo` -> `h <= lo` (a flat bar);
    `validate.py:205`, comparison 2: `lo <= o <= h` -> `lo <= o < h`;
    and `validate.py:214`, comparison 1: `lo <= c <= h` -> `lo < c <= h`."""
    report = validate(bars(NORMAL, FLAT, NORMAL), KEY)
    assert report.ok, report.summary()


def test_a_large_move_on_the_second_bar_is_an_outlier():
    """Closes `validate.py:226`, increment: `1` -> `2` (`range(1, len(closes))`)."""
    report = validate(bars(NORMAL, (100, 201, 99, 200, 10)), KEY)
    assert [(i.kind, i.row) for i in report.issues] == [("outlier", 1)]


def test_a_close_of_zero_does_not_stop_validation():
    """Closes `validate.py:227`, comparison 1: `closes[i - 1] > 0` -> `closes[i - 1] >= 0`.
    A move from a close of 0 has no size; the bar is reported as impossible, not divided by."""
    report = validate(bars((1, 1, 0, 0, 10), NORMAL), KEY)
    assert report.kinds() == {"impossible_value"}


def test_a_move_from_a_close_below_one_is_measured():
    """Closes `validate.py:227`, increment: `0` -> `1` (`closes[i - 1] > 0`).
    0.5 -> 1.0 is a 100% move: an outlier."""
    report = validate(bars((0.5, 0.6, 0.4, 0.5, 10), (0.5, 1.1, 0.4, 1.0, 10)), KEY)
    assert [(i.kind, i.row) for i in report.issues] == [("outlier", 1)]


# --------------------------------------------------------------------- clean.py


def test_clean_keeps_a_flat_bar():
    """Closes `clean.py:159`, comparison 1: `c > h` -> `c >= h` (a bar that closes exactly at its high)."""
    frame = bars(NORMAL, FLAT, NORMAL)
    result = cleaned(frame)
    assert kept_times(result) == list(frame["open_time"]) and result.dropped == []


def test_clean_keeps_bars_priced_below_one():
    """Closes `clean.py:161`, increment: `0` -> `1` (`h <= 0` -> `h <= 1`)."""
    frame = bars((0.5, 0.6, 0.4, 0.55, 10), (0.55, 0.6, 0.5, 0.58, 10))
    result = cleaned(frame)
    assert kept_times(result) == list(frame["open_time"]) and result.dropped == []


def test_clean_drops_a_bar_with_a_low_of_zero():
    """Closes `clean.py:162`, comparison 1: `lo <= 0` -> `lo < 0`."""
    frame = bars(NORMAL, (1, 1, 0, 1, 10), NORMAL)
    result = cleaned(frame)
    assert [(d.at, d.reason) for d in result.dropped] == [(T0 + HOUR, "impossible")]


@pytest.mark.parametrize("volume", [0, 0.5])
def test_clean_keeps_a_bar_with_little_or_no_volume(volume):
    """Closes `clean.py:164`, comparison 1: `v < 0` -> `v <= 0`, and increment: `0` -> `1`."""
    frame = bars(NORMAL, (100, 101, 99, 100.5, volume))
    result = cleaned(frame)
    assert kept_times(result) == list(frame["open_time"]) and result.dropped == []


def test_clean_drops_only_the_bar_that_moved():
    """Closes `clean.py:177`, increment: `1` -> `2` (`closes.shift(1)`), and negate: `1` -> `-1`
    (`... - 1).abs()`), with outliers dropped by policy.

    Closes 100, 100, 150, 150: only the third bar moved (50%)."""
    frame = bars((100, 101, 99, 100, 10), (100, 101, 99, 100, 10), (150, 151, 149, 150, 10),
                 (150, 151, 149, 150, 10))
    result = cleaned(frame, CleaningPolicy(drop_outliers=True))
    assert [(d.at, d.reason) for d in result.dropped] == [(T0 + 2 * HOUR, "outlier")]


def test_a_move_exactly_at_the_threshold_is_not_dropped():
    """Closes `clean.py:178`, comparison 1: `moves > policy.outlier_threshold` -> `>=`.
    100 -> 150 is exactly 0.5 in floating point (150/100 - 1 == 0.5)."""
    assert 150.0 / 100.0 - 1 == 0.5
    frame = bars((100, 101, 99, 100, 10), (150, 151, 149, 150, 10))
    result = cleaned(frame, CleaningPolicy(drop_outliers=True, outlier_threshold=0.5))
    assert result.dropped == []


def test_clean_refuses_something_that_is_not_a_report():
    """Closes `clean.py:204`, remove raise:
    `raise TypeError(f"report must be a ValidationReport, got {type(report).__name__}")`."""
    with pytest.raises(TypeError, match="report must be a ValidationReport, got dict"):
        clean(bars(NORMAL), {"n_bars": 1})


def test_clean_refuses_a_report_that_names_no_series():
    """Closes `clean.py:206`, remove raise:
    `raise ValueError("the report names no series (key), so the bar step is unknown")`."""
    with pytest.raises(ValueError, match="the report names no series"):
        clean(bars(NORMAL), ValidationReport(n_bars=1))


def test_clean_refuses_a_report_about_another_frame():
    """Closes `clean.py:215`, remove raise:
    `raise ValueError(f"the report does not describe this frame: its row {issue.row} ...")`."""
    checked = bars(NORMAL, (100, 201, 99, 200, 10))
    other = checked.copy()
    other["open_time"] = other["open_time"] + timedelta(days=1)
    with pytest.raises(ValueError, match="the report does not describe this frame: its row 1"):
        clean(other, validate(checked, KEY))


# -------------------------------------------------------------------- schema.py


def _bar(o, h, lo, c, v=10.0):
    return Bar("BTC/USDT", Timeframe.H1, T0, o, h, lo, c, v, True)


def test_a_bar_priced_below_one_can_exist():
    """Closes `schema.py:82`, increment: `0` -> `1` (`not price > 0`)."""
    assert _bar(0.5, 0.6, 0.4, 0.55).high == 0.6


def test_a_flat_bar_can_exist():
    """Closes `schema.py:84`, comparison 1: `self.low > self.high` -> `>=` (a flat bar),
    and `schema.py:90`, comparison 1: `self.low <= self.close <= self.high` -> `self.low < self.close ...`."""
    assert _bar(100.0, 100.0, 100.0, 100.0).close == 100.0


def test_a_bar_with_no_volume_can_exist():
    """Closes `schema.py:94`, comparison 1: `self.volume < 0` -> `self.volume <= 0`."""
    assert _bar(100.0, 101.0, 99.0, 100.5, 0.0).volume == 0.0


def test_a_frame_with_a_missing_time_is_refused():
    """Closes `schema.py:161`, remove raise: `raise ValueError("open_time has missing values")`."""
    frame = make_bars(3)
    frame.loc[1, "open_time"] = pd.NaT
    with pytest.raises(ValueError, match="open_time has missing values"):
        validate_frame_shape(frame)


# --------------------------------------------------------------------- store.py


def test_a_stored_version_keeps_pyarrows_own_metadata(tmp_path):
    """Closes `store.py:106`, Or: `table.schema.metadata or {}` -> `table.schema.metadata and {}`.
    The series key is added to the table's metadata, not written instead of it."""
    path = store_bars(tmp_path, KEY, make_bars(3))
    metadata = pq.read_schema(path).metadata
    assert KEY_METADATA in metadata and b"pandas" in metadata


def test_a_frame_without_the_bar_columns_cannot_be_hashed():
    """Closes `store.py:181`, remove raise: `raise ValueError(f"cannot hash a frame without {missing}")`."""
    with pytest.raises(ValueError, match=r"cannot hash a frame without \['volume'\]"):
        snapshot_hash(make_bars(3).drop(columns="volume"))


def test_a_frame_naming_one_instrument_is_stored(tmp_path):
    """Closes `store.py:201`, comparison 1: `len(instruments) > 1` -> `len(instruments) >= 1`.
    One instrument named in an index level is one series, not a stacked frame."""
    frame = make_bars(3)
    frame.index = pd.Index(["BTC/USDT"] * 3, name="symbol")
    assert store_bars(tmp_path, KEY, frame).name == "v0001.parquet"


def test_a_version_stored_by_another_writer_is_never_overwritten(tmp_path, monkeypatch):
    """Closes `store.py:104`, remove raise:
    `raise FileExistsError(f"{path} already exists; versions are never overwritten")`.

    A second writer stores v0002 after ``store_bars`` has listed the folder
    (its second listing, the one that numbers the new version) and before it
    writes. The write is refused and the other writer's file is left as it was.
    """
    first = store_bars(tmp_path, KEY, make_bars(3))
    folder = store_dir(tmp_path, KEY)
    theirs = folder / "v0002.parquet"
    their_bytes = first.read_bytes()
    real_iterdir = Path.iterdir
    listings = []

    def iterdir_then_another_writer_stores(self):
        names = list(real_iterdir(self))
        if self == folder:
            listings.append(len(names))
            if len(listings) == 2:  # store_bars' own listing, after load_stored's
                theirs.write_bytes(their_bytes)
        return iter(names)

    monkeypatch.setattr(Path, "iterdir", iterdir_then_another_writer_stores)
    with pytest.raises(FileExistsError, match="already exists; versions are never overwritten"):
        store_bars(tmp_path, KEY, make_bars(5))
    assert theirs.read_bytes() == their_bytes


# ---------------------------------------------------------- loaders/_common.py

M1 = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.M1)


def kraken(tmp_path, name, rows):
    """A Kraken OHLCVT file from (timestamp, open, high, low, close, volume, trades) rows."""
    path = tmp_path / name
    path.write_text("".join(",".join(map(str, r)) + "\n" for r in rows))
    return path


def load(path, root):
    return load_kraken_ohlcvt(path, instrument_id="XBTUSD", timeframe=Timeframe.M1, root=root)


START = int(datetime(2026, 3, 1, tzinfo=UTC).timestamp())


def minute_rows(first, n):
    return [(START + 60 * i, 100.0, 101.0, 99.0, 100.5, 1.0, 3) for i in range(first, first + n)]


def test_the_record_names_the_first_and_last_bar_of_the_file(tmp_path):
    """Closes `loaders/_common.py:77`, increment: `0` -> `1` (`iloc[0]`, first_open),
    and `loaders/_common.py:78`, increment: `1` -> `2` (`iloc[-1]`, last_open)."""
    load(kraken(tmp_path, "a.csv", minute_rows(0, 3)), tmp_path / "store")
    stamp = read_provenance(tmp_path / "store", M1)["files"][0]
    assert stamp["first_open"] == "2026-03-01T00:00:00+00:00"
    assert stamp["last_open"] == "2026-03-01T00:02:00+00:00"


def test_a_repair_over_an_unrecorded_older_version_is_refused(tmp_path):
    """Closes `loaders/_common.py:141`, remove raise:
    `raise LoaderError(f"{older[-1].name} has no record, so {version.name}'s file history would be incomplete")`,
    and `loaders/_common.py:141`, negate: `1` -> `-1` (`older[-1].name` in that message).

    Two loads make v0001 and v0002; both records are then lost. Re-loading the
    second file may repair v0002's record only if v0001's exists, so it is refused,
    naming v0001."""
    root = tmp_path / "store"
    load(kraken(tmp_path, "a.csv", minute_rows(0, 3)), root)
    second = kraken(tmp_path, "b.csv", minute_rows(3, 3))
    load(second, root)
    for record in store_dir(root, M1).glob("*.source.json"):
        record.unlink()
    with pytest.raises(LoaderError, match="v0001.parquet has no record, so v0002.parquet's file history"):
        load(second, root)


def test_a_file_that_is_not_utf8_is_refused(tmp_path):
    """Closes `loaders/_common.py:162`, remove raise:
    `raise LoaderError(f"the file is not UTF-8 text: {exc}") from exc`."""
    path = tmp_path / "bad.csv"
    path.write_bytes(b"\xff\xfe1,2,3\n")
    with pytest.raises(LoaderError, match="the file is not UTF-8 text"):
        load(path, tmp_path / "store")


def test_an_empty_file_is_refused(tmp_path):
    """Closes `loaders/_common.py:168`, remove raise: `raise LoaderError("the file has no data rows")`."""
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(LoaderError, match="the file has no data rows"):
        load(path, tmp_path / "store")


def test_the_earliest_bad_row_is_named_whichever_column_it_is_in(tmp_path):
    """Closes `loaders/_common.py:208`, increment: `0` -> `1` (`at[0] < worst[0]`).
    Row 3's open is bad and row 2's volume is bad: row 2 is named."""
    rows = minute_rows(0, 4)
    rows[2] = (rows[2][0], "x", *rows[2][2:])
    rows[1] = (*rows[1][:5], "y", rows[1][6])
    with pytest.raises(LoaderError, match=r"^row 2: volume is not a number"):
        load(kraken(tmp_path, "bad.csv", rows), tmp_path / "store")


def test_bars_one_second_apart_are_in_time_order(tmp_path):
    """Closes `loaders/_common.py:217`, increment: `0` -> `1` (`steps <= 0` -> `steps <= 1`).
    A step of one second is forward in time: nothing about order is refused."""
    rows = [(START + i, 100.0, 101.0, 99.0, 100.5, 1.0, 3) for i in range(3)]
    assert load(kraken(tmp_path, "a.csv", rows), tmp_path / "store").rows == 3


def test_a_file_out_of_time_order_is_refused_with_the_row(tmp_path):
    """Closes `loaders/_common.py:222`, remove raise:
    `raise LoaderError(f"row {n}: timestamp is earlier than row {n - 1} (the file is not in time order)")`."""
    rows = minute_rows(0, 3)
    rows[1], rows[2] = rows[2], rows[1]
    with pytest.raises(LoaderError, match=r"row 3: timestamp is earlier than row 2 \(the file is not in time order\)"):
        load(kraken(tmp_path, "a.csv", rows), tmp_path / "store")

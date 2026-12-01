"""B12: the snapshot hash -- v1 parity, its properties, and its speed.

The known answers come from v1 itself. ``v2/tools/v1_oracle/
dump_snapshot_hashes.py`` ran v1's ``snapshot_hash`` in the v1 environment on
twenty frames built by ``oracle_bar_frames.py`` and wrote the results to
``v2/tests/known_answers/v1_oracle/snapshot_hashes.json``. These tests rebuild
the same frames here and require v2's hash to equal v1's, character for
character.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.store import get_range, load_stored, snapshot_hash, store_bars

V2 = Path(__file__).resolve().parents[2]
ORACLE_DIR = V2 / "tools" / "v1_oracle"
ORACLE = json.loads(
    (V2 / "tests" / "known_answers" / "v1_oracle" / "snapshot_hashes.json").read_text()
)
BY_SEED = {entry["seed"]: entry for entry in ORACLE["frames"]}
SEEDS = list(range(2000, 2020))
KEY = SeriesKey(
    instrument_id="ORACLE/BARS", source="oracle", asset_class="crypto", timeframe=Timeframe.H1
)
# sha256 of the header line alone, "open_time|open|high|low|close|volume|is_final",
# checkable by hand without any of our code:
#   printf '%s' 'open_time|open|high|low|close|volume|is_final' | sha256sum
EMPTY_HASH = "0397c9e5ec67783f7dd1d146e0831c1574c5a3ce97599340f65220e55f024a64"


def _load_frames_module():
    spec = importlib.util.spec_from_file_location(
        "oracle_bar_frames", ORACLE_DIR / "oracle_bar_frames.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FRAMES = _load_frames_module()


def v1_snapshot_hash(frame: pd.DataFrame) -> str:
    """v1's ``snapshot_hash`` (``src/chronos/oceanus/store.py``), copied line
    for line: the row-by-row definition the fast version is compared with on
    values the oracle frames do not contain. Slow; for small frames only."""
    hasher = hashlib.sha256()
    hasher.update("|".join(BAR_COLUMNS).encode())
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


# ------------------------------------------------------------------ the oracle


def test_oracle_holds_twenty_frames_with_the_features_the_spec_names():
    assert [entry["seed"] for entry in ORACLE["frames"]] == SEEDS
    sizes = [entry["n_bars"] for entry in ORACLE["frames"]]
    assert min(sizes) == 10 and max(sizes) == 5000
    for entry in ORACLE["frames"]:
        assert 10 <= entry["n_bars"] <= 5000
        assert entry["n_zero_volume"] >= 1
        assert entry["n_flat"] >= 1  # repeated prices
        assert entry["n_not_final"] == 1
        assert entry["n_point_one_plus_point_two"] >= 1
        assert len(entry["hash"]) == 64 and len(entry["stored_hash"]) == 64


@pytest.mark.parametrize("seed", SEEDS)
def test_rebuilt_frame_is_the_frame_v1_hashed(seed):
    """Checked without either hash, so a parity failure below can only be the
    hash, never a frame built differently in the two environments."""
    expected = {k: v for k, v in BY_SEED[seed].items() if k not in ("seed", "hash", "stored_hash")}
    assert FRAMES.frame_features(FRAMES.oracle_frame(seed)) == expected


@pytest.mark.parametrize("seed", SEEDS)
def test_hash_parity_with_v1(seed):
    assert snapshot_hash(FRAMES.oracle_frame(seed)) == BY_SEED[seed]["hash"]


def test_empty_frame_hash_equals_v1s(tmp_path):
    assert ORACLE["empty_frame_hash"] == EMPTY_HASH
    assert snapshot_hash(load_stored(tmp_path, KEY)) == EMPTY_HASH
    assert snapshot_hash(pd.DataFrame(columns=BAR_COLUMNS)) == EMPTY_HASH


@pytest.mark.parametrize("seed", SEEDS)
def test_store_load_and_range_hash_like_v1s_store(tmp_path, seed):
    """The join: what the store gathers and what the hash answers.

    v1 stored the frame in its own store, loaded it back and hashed that
    (``stored_hash``: the still-forming bar dropped, the rest through Parquet).
    v2's store and hash, end to end, must give the same answer, and so must a
    half-open range that covers every stored bar.
    """
    frame = FRAMES.oracle_frame(seed)
    store_bars(tmp_path, KEY, frame)
    assert snapshot_hash(load_stored(tmp_path, KEY)) == BY_SEED[seed]["stored_hash"]

    first = frame["open_time"].iloc[0].to_pydatetime()
    after_last = frame["open_time"].iloc[-1].to_pydatetime() + timedelta(seconds=1)
    covered = get_range(tmp_path, KEY, first, after_last)
    assert snapshot_hash(covered) == BY_SEED[seed]["stored_hash"]


def test_hash_is_the_same_in_two_fresh_processes():
    """BUILD_NOTES §1: compare a fingerprint across fresh processes, with
    PYTHONHASHSEED left at its default."""
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from oracle_bar_frames import oracle_frame;"
        "from chronos2.oceanus.store import snapshot_hash;"
        "print(snapshot_hash(oracle_frame(2005)))"
    )
    outputs = [
        subprocess.run(
            [sys.executable, "-c", code, str(ORACLE_DIR)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        for _ in range(2)
    ]
    assert outputs == [BY_SEED[2005]["hash"]] * 2


# -------------------------------------------------------------- the properties


@pytest.mark.parametrize("column", ["open", "high", "low", "close"])
def test_one_unit_in_the_last_place_of_one_price_changes_the_hash(column):
    frame = FRAMES.oracle_frame(2003)
    before = snapshot_hash(frame)
    changed = frame.copy()
    row = len(changed) // 2
    changed.loc[row, column] = np.nextafter(changed.loc[row, column], np.inf)
    assert changed.loc[row, column] != frame.loc[row, column]
    assert snapshot_hash(changed) != before


def test_reordering_rows_does_not_change_the_hash():
    frame = FRAMES.oracle_frame(2001)
    shuffled = frame.sample(frac=1.0, random_state=0)
    assert not shuffled["open_time"].is_monotonic_increasing
    assert snapshot_hash(shuffled) == snapshot_hash(frame) == BY_SEED[2001]["hash"]
    assert snapshot_hash(frame.iloc[::-1]) == BY_SEED[2001]["hash"]


@pytest.mark.parametrize("seed", SEEDS)
def test_parquet_roundtrip_keeps_the_hash(tmp_path, seed):
    frame = FRAMES.oracle_frame(seed)
    path = tmp_path / "frame.parquet"
    frame.to_parquet(path, index=False)
    assert snapshot_hash(pd.read_parquet(path)) == BY_SEED[seed]["hash"]


def _edge_frame(unit: str) -> pd.DataFrame:
    """Values and times where a formatter other than v1's is most likely to
    slip: repr's exponent ranges, integral floats, signed zero, NaN and
    infinities, subnormals, sub-second times, times outside 1970-2200."""
    values = [
        0.1 + 0.2, 1.0, 100.0, 1e16, 9999999999999998.0, 1e15, 1e-4, 1e-5,
        1.2345678901234567e-7, 5e-324, 2.2250738585072014e-308,
        1.7976931348623157e308, -0.0, 0.0, float("nan"), float("inf"),
        float("-inf"), 123456789.123, 65000.1, 1e22,
    ]
    n = len(values)
    # Unique at every unit, so the order of equal times never enters the test.
    times = [
        "2026-03-31T00:00:00", "2026-03-31T00:00:01.5", "2026-03-31T00:00:02.000001",
        "2026-03-31T00:00:03.000000001", "1969-12-31T23:59:59", "1970-01-01T00:00:00",
        "2199-12-31T23:59:59", "2200-01-01T00:00:00", "2261-12-31T00:00:00",
        "1900-01-01T00:00:00",
    ]
    times += [f"2026-04-0{1 + k // 5}T0{k % 5}:00:00" for k in range(n - len(times))]
    stamps = pd.to_datetime(times, utc=True, format="ISO8601").as_unit(unit)
    return pd.DataFrame(
        {
            "open_time": stamps,
            "open": values,
            "high": values[::-1],
            "low": values[3:] + values[:3],
            "close": values[7:] + values[:7],
            "volume": np.arange(n, dtype=np.int64),  # integers, as v1's float() saw them
            "is_final": [k % 3 != 0 for k in range(n)],
        }
    )


@pytest.mark.parametrize("unit", ["s", "ms", "us", "ns"])
def test_fast_hash_equals_v1s_row_by_row_definition_at_the_edges(unit):
    frame = _edge_frame(unit)
    assert snapshot_hash(frame) == v1_snapshot_hash(frame)


def test_hash_refuses_open_time_that_is_not_tz_aware_utc():
    frame = FRAMES.oracle_frame(2000)
    naive = frame.assign(open_time=frame["open_time"].dt.tz_localize(None))
    with pytest.raises(ValueError, match="tz-aware UTC"):
        snapshot_hash(naive)
    tokyo = frame.assign(open_time=frame["open_time"].dt.tz_convert("Asia/Tokyo"))
    with pytest.raises(ValueError, match="tz-aware UTC"):
        snapshot_hash(tokyo)


# ------------------------------------------------------------------- the speed


def test_hashing_a_million_bars_takes_under_five_seconds(record_testsuite_property):
    frame = FRAMES.timing_frame(1_000_000)
    start = time.perf_counter()
    digest = snapshot_hash(frame)
    seconds = time.perf_counter() - start
    record_testsuite_property("snapshot_hash_1m_bars_seconds", round(seconds, 3))
    assert len(digest) == 64
    assert seconds < 5.0, f"hashing 1,000,000 bars took {seconds:.2f} s"


def test_the_timing_frame_is_one_minute_bars_starting_2020():
    frame = FRAMES.timing_frame(1_000)
    assert list(frame.columns) == BAR_COLUMNS
    assert frame["open_time"].iloc[0] == datetime(2020, 1, 1, tzinfo=UTC)
    assert (frame["open_time"].diff().dropna() == timedelta(minutes=1)).all()

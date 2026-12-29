"""B12: the v2 identity of a series, the frame's shape, the store's layout,
half-open ranges, and what Oceanus may import."""

from __future__ import annotations

import ast
import subprocess
import sys
from dataclasses import FrozenInstanceError
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import chronos2.oceanus
from chronos2.oceanus.schema import (
    BAR_COLUMNS,
    SeriesKey,
    Timeframe,
    validate_frame_shape,
)
from chronos2.oceanus.store import get_range, load_stored, store_bars, store_dir

KRAKEN_BTC_H1 = SeriesKey(
    instrument_id="BTC/USD", source="kraken", asset_class="crypto", timeframe=Timeframe.H1
)


def hourly_bars(first: datetime, n: int) -> pd.DataFrame:
    """``n`` completed hourly bars from ``first``, every price distinct."""
    k = np.arange(n, dtype=np.float64)
    return pd.DataFrame(
        {
            "open_time": pd.date_range(first, periods=n, freq="h"),
            "open": 100.0 + k,
            "high": 101.0 + k,
            "low": 99.0 + k,
            "close": 100.5 + k,
            "volume": 1.0 + k,
            "is_final": np.ones(n, dtype=bool),
        }
    )


MARCH_30 = datetime(2026, 3, 30, tzinfo=UTC)


# ------------------------------------------------------------------- the schema


def test_bar_columns_and_timeframes_are_v1s():
    assert BAR_COLUMNS == ["open_time", "open", "high", "low", "close", "volume", "is_final"]
    assert [tf.value for tf in Timeframe] == ["1m", "5m", "15m", "1h", "4h", "1d"]
    assert Timeframe.M5.duration == timedelta(minutes=5)
    assert Timeframe.M15.duration == timedelta(minutes=15)
    assert Timeframe.H4.duration == timedelta(hours=4)


def test_series_key_is_the_v2_identity_and_is_immutable():
    key = KRAKEN_BTC_H1
    assert (key.instrument_id, key.source, key.asset_class, key.timeframe) == (
        "BTC/USD", "kraken", "crypto", Timeframe.H1,
    )
    assert key == SeriesKey("BTC/USD", "kraken", "crypto", Timeframe.H1)
    assert len({key, SeriesKey("BTC/USD", "kraken", "crypto", Timeframe.H1)}) == 1
    with pytest.raises(FrozenInstanceError):
        key.source = "ibkr"


@pytest.mark.parametrize(
    "fields",
    [
        {"instrument_id": ""},
        {"source": ""},
        {"asset_class": ""},
        {"source": "kraken/spot"},
        {"source": ".."},
        {"instrument_id": ".."},
        {"instrument_id": "BTC\\USD"},
        {"timeframe": "1h"},
    ],
)
def test_series_key_refuses_parts_that_cannot_name_one_folder(fields):
    good = {"instrument_id": "BTC/USD", "source": "kraken", "asset_class": "crypto",
            "timeframe": Timeframe.H1}
    with pytest.raises((ValueError, TypeError)):
        SeriesKey(**{**good, **fields})


def test_validate_frame_shape_accepts_a_good_frame_and_an_empty_stored_one(tmp_path):
    validate_frame_shape(hourly_bars(MARCH_30, 48))
    validate_frame_shape(load_stored(tmp_path, KRAKEN_BTC_H1))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda f: f.drop(columns="volume"), "columns"),
        (lambda f: f.assign(extra=1.0), "columns"),
        (lambda f: f[BAR_COLUMNS[::-1]], "columns"),
        (lambda f: f.assign(open_time=f["open_time"].dt.tz_localize(None)), "tz-aware UTC"),
        (lambda f: f.assign(open_time=f["open_time"].dt.tz_convert("Europe/London")),
         "tz-aware UTC"),
        (lambda f: f.assign(close=f["close"].astype("float32")), "float64"),
        (lambda f: f.assign(volume=f["volume"].astype("int64")), "float64"),
        (lambda f: f.assign(is_final=f["is_final"].astype(object)), "bool"),
        (lambda f: f.iloc[::-1], "sorted"),
        (lambda f: pd.concat([f, f.iloc[[5]]]).sort_values("open_time", kind="stable"),
         "unique"),
    ],
)
def test_validate_frame_shape_refuses(change, message):
    with pytest.raises(ValueError, match=message):
        validate_frame_shape(change(hourly_bars(MARCH_30, 48)))


# ------------------------------------------------------------------- the layout


def test_layout_is_source_instrument_timeframe_one_series_per_folder(tmp_path):
    path = store_bars(tmp_path, KRAKEN_BTC_H1, hourly_bars(MARCH_30, 48))
    assert path == tmp_path / "kraken" / "BTC-USD" / "1h" / "v0001.parquet"
    assert store_dir(tmp_path, KRAKEN_BTC_H1) == path.parent

    eth = SeriesKey("ETH/USD", "kraken", "crypto", Timeframe.H1)
    btc_daily = SeriesKey("BTC/USD", "kraken", "crypto", Timeframe.D1)
    store_bars(tmp_path, eth, hourly_bars(MARCH_30, 5))
    store_bars(tmp_path, btc_daily, hourly_bars(MARCH_30, 3))
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.parquet")) == [
        "kraken/BTC-USD/1d/v0001.parquet",
        "kraken/BTC-USD/1h/v0001.parquet",
        "kraken/ETH-USD/1h/v0001.parquet",
    ]
    assert len(load_stored(tmp_path, KRAKEN_BTC_H1)) == 48
    assert len(load_stored(tmp_path, eth)) == 5
    assert len(load_stored(tmp_path, btc_daily)) == 3


def test_two_series_that_would_share_a_folder_are_refused(tmp_path):
    """The folder leaves out ``asset_class`` and writes ``/`` as ``-``, so two
    different keys can name one folder. The store records the key it wrote
    and refuses the other, rather than mixing two series in one place."""
    store_bars(tmp_path, KRAKEN_BTC_H1, hourly_bars(MARCH_30, 24))
    same_folder = [
        SeriesKey("BTC/USD", "kraken", "crypto_future", Timeframe.H1),
        SeriesKey("BTC-USD", "kraken", "crypto", Timeframe.H1),
    ]
    for other in same_folder:
        assert store_dir(tmp_path, other) == store_dir(tmp_path, KRAKEN_BTC_H1)
        with pytest.raises(ValueError, match="another series"):
            load_stored(tmp_path, other)
        with pytest.raises(ValueError, match="another series"):
            store_bars(tmp_path, other, hourly_bars(MARCH_30 + timedelta(days=1), 24))
    assert len(list(store_dir(tmp_path, KRAKEN_BTC_H1).glob("v*.parquet"))) == 1


# ---------------------------------------------------------- half-open ranges


def test_half_open_range_returns_exactly_one_day_of_hourly_bars(tmp_path):
    store_bars(tmp_path, KRAKEN_BTC_H1, hourly_bars(MARCH_30, 48))  # 30 and 31 March
    day = get_range(
        tmp_path,
        KRAKEN_BTC_H1,
        start=datetime(2026, 3, 31, 0, 0, tzinfo=UTC),
        end=datetime(2026, 4, 1, 0, 0, tzinfo=UTC),
    )
    assert len(day) == 24
    assert day["open_time"].iloc[0] == datetime(2026, 3, 31, 0, 0, tzinfo=UTC)
    assert day["open_time"].iloc[-1] == datetime(2026, 3, 31, 23, 0, tzinfo=UTC)


def test_a_bar_opening_exactly_at_end_is_left_out(tmp_path):
    """Added after a deliberate break (``<`` made ``<=``) left every other
    test green: with only 30 and 31 March stored, no bar opens at the end of
    the spec's range, so a closed range looks the same as a half-open one.
    Here 1 April's bars are stored too, and the one at 00:00 must stay out."""
    store_bars(tmp_path, KRAKEN_BTC_H1, hourly_bars(MARCH_30, 72))  # 30, 31 March, 1 April
    end = datetime(2026, 4, 1, 0, 0, tzinfo=UTC)
    day = get_range(tmp_path, KRAKEN_BTC_H1, datetime(2026, 3, 31, tzinfo=UTC), end)
    assert len(day) == 24
    assert day["open_time"].iloc[0] == datetime(2026, 3, 31, 0, 0, tzinfo=UTC)
    assert day["open_time"].iloc[-1] == datetime(2026, 3, 31, 23, 0, tzinfo=UTC)
    assert (load_stored(tmp_path, KRAKEN_BTC_H1)["open_time"] == end).sum() == 1


def test_get_range_raises_on_a_bare_date(tmp_path):
    store_bars(tmp_path, KRAKEN_BTC_H1, hourly_bars(MARCH_30, 48))
    end = datetime(2026, 4, 1, tzinfo=UTC)
    with pytest.raises(TypeError, match="date"):
        get_range(tmp_path, KRAKEN_BTC_H1, start=date(2026, 3, 31), end=end)
    with pytest.raises(TypeError, match="date"):
        get_range(tmp_path, KRAKEN_BTC_H1, start=MARCH_30, end=date(2026, 4, 1))


def test_get_range_raises_on_naive_non_utc_or_empty_ranges(tmp_path):
    store_bars(tmp_path, KRAKEN_BTC_H1, hourly_bars(MARCH_30, 48))
    start, end = datetime(2026, 3, 31, tzinfo=UTC), datetime(2026, 4, 1, tzinfo=UTC)
    with pytest.raises(ValueError, match="naive"):
        get_range(tmp_path, KRAKEN_BTC_H1, start=start.replace(tzinfo=None), end=end)
    with pytest.raises(ValueError, match="UTC"):
        get_range(tmp_path, KRAKEN_BTC_H1, start=pd.Timestamp(start).tz_convert("Asia/Tokyo"),
                  end=end)
    with pytest.raises(ValueError, match="start must be < end"):
        get_range(tmp_path, KRAKEN_BTC_H1, start=end, end=start)


def test_get_range_is_the_stored_frame_cut_half_open(tmp_path):
    """The join between what the store holds and what a range returns."""
    bars = hourly_bars(MARCH_30, 48)
    store_bars(tmp_path, KRAKEN_BTC_H1, bars)
    start = datetime(2026, 3, 30, 5, tzinfo=UTC)
    end = datetime(2026, 3, 31, 7, 30, tzinfo=UTC)  # mid-bar: 07:00 is in, 08:00 is not
    cut = bars[(bars["open_time"] >= start) & (bars["open_time"] < end)].reset_index(drop=True)
    got = get_range(tmp_path, KRAKEN_BTC_H1, start, end)
    pd.testing.assert_frame_equal(got, cut)
    assert len(got) == 27


# ---------------------------------------------------------------- never stacked


@pytest.mark.parametrize("column", ["instrument_id", "symbol", "ticker", "tic"])
def test_store_bars_refuses_a_frame_with_more_than_one_instrument(tmp_path, column):
    btc = hourly_bars(MARCH_30, 24).assign(**{column: "BTC/USD"})
    eth = hourly_bars(MARCH_30, 24).assign(**{column: "ETH/USD"})
    stacked = pd.concat([btc, eth]).sort_values(["open_time", column]).reset_index(drop=True)
    with pytest.raises(ValueError, match="more than one instrument"):
        store_bars(tmp_path, KRAKEN_BTC_H1, stacked)
    assert not any(tmp_path.iterdir())  # nothing written


def test_store_bars_refuses_a_wide_multi_asset_frame(tmp_path):
    wide = pd.concat(
        {"BTC/USD": hourly_bars(MARCH_30, 24), "ETH/USD": hourly_bars(MARCH_30, 24)}, axis=1
    )
    with pytest.raises(ValueError, match="more than one instrument"):
        store_bars(tmp_path, KRAKEN_BTC_H1, wide)
    assert not any(tmp_path.iterdir())


# ------------------------------------------------------------------- the imports


OCEANUS = Path(chronos2.oceanus.__file__).resolve().parent


def _package_of(path: Path) -> str:
    """``chronos2.oceanus`` for a file directly in the folder, deeper for
    files in subfolders."""
    return ".".join(["chronos2", *path.relative_to(OCEANUS.parent).parts[:-1]])


def _imported_modules(source: str, package: str) -> set[str]:
    """Every module ``source`` imports, relative imports resolved against
    ``package``, read from its syntax tree (a text scan would match its own
    source)."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".")
                base = parts[: len(parts) - node.level + 1]
                stem = ".".join(base + ([node.module] if node.module else []))
            else:
                stem = node.module or ""
            found.add(stem)
            found.update(f"{stem}.{alias.name}" for alias in node.names)
    return found


def _forbidden(name: str) -> bool:
    top = name.split(".")[0]
    return (
        top in ("ccxt", "chronos", "mnemosyne")
        or name == "chronos2.mnemosyne"
        or name.startswith("chronos2.mnemosyne.")
    )


def test_oceanus_imports_nothing_from_mnemosyne_and_no_ccxt():
    files = sorted(OCEANUS.rglob("*.py"))
    assert {p.name for p in files} >= {"__init__.py", "schema.py", "store.py"}
    for path in files:
        imported = _imported_modules(path.read_text(encoding="utf-8"), _package_of(path))
        bad = sorted(name for name in imported if _forbidden(name))
        assert bad == [], f"{path.name} imports {bad}"


@pytest.mark.parametrize(
    "line",
    [
        "from ..mnemosyne import trials",
        "from chronos2.mnemosyne.store import record",
        "import chronos2.mnemosyne",
        "import ccxt",
        "from ccxt.base import exchange",
        "from chronos.oceanus import store",
    ],
)
def test_the_import_scan_can_fail(line):
    """The scan above must be able to go red: each of these, written in a
    file directly inside ``chronos2.oceanus``, is caught."""
    imported = _imported_modules(line + "\n", "chronos2.oceanus")
    assert any(_forbidden(name) for name in imported), imported


def test_importing_oceanus_loads_no_ccxt_no_v1_and_no_mnemosyne():
    code = (
        "import sys, chronos2.oceanus.schema, chronos2.oceanus.store;"
        "print(sorted(m for m in sys.modules if m.split('.')[0] in ('ccxt', 'chronos')"
        " or m.startswith('chronos2.mnemosyne')))"
    )
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert out == "[]"

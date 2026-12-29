"""B22A: a short read is partial at its edges too (V2-D66, G2 finding 3).

The store holds hourly synthetic BTC bars from 2026-03-01T00:00Z to
2026-03-08T00:00Z: 168 bars, none missing. Each row of the spec's table is
one test, asserting the bars returned, ``partial`` and the gaps exactly.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from chronos2.oceanus.door import SealedDataError, get_bars
from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.store import store_bars

KEY = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.H1)


def at(month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=UTC)


def hourly(first: datetime, end: datetime) -> pd.DataFrame:
    """Completed hourly bars opening at every hour in ``[first, end)``."""
    times = pd.date_range(first, end, freq="1h", inclusive="left", tz="UTC")
    n = len(times)
    base = 60_000.0 + np.arange(n, dtype=np.float64)
    return pd.DataFrame(
        {
            "open_time": times,
            "open": base,
            "high": base + 5.0,
            "low": base - 5.0,
            "close": base + 1.0,
            "volume": np.full(n, 2.5),
            "is_final": np.ones(n, dtype=bool),
        },
        columns=BAR_COLUMNS,
    )


@pytest.fixture
def root(tmp_path):
    bars = hourly(at(3, 1), at(3, 8))
    assert len(bars) == 168
    store_bars(tmp_path, KEY, bars)
    return tmp_path


def read(root, start, end):
    return get_bars(KEY, start, end, purpose="research", root=root)


def test_the_stored_window_is_complete(root):
    got = read(root, at(3, 1), at(3, 8))
    assert len(got.frame) == 168
    assert got.footprint.partial is False
    assert got.footprint.gaps == ()


def test_the_auditors_case_a_missing_start_is_a_gap(root):
    got = read(root, at(2, 1), at(3, 8))
    assert len(got.frame) == 168
    assert got.footprint.partial is True
    assert got.footprint.gaps == ((at(2, 1), at(3, 1)),)


def test_a_missing_end_is_a_gap(root):
    got = read(root, at(3, 1), at(3, 10))
    assert len(got.frame) == 168
    assert got.footprint.partial is True
    assert got.footprint.gaps == ((at(3, 8), at(3, 10)),)


def test_one_missing_bar_at_each_end_gives_two_gaps_in_time_order(root):
    got = read(root, at(2, 28, 23), at(3, 8, 1))
    assert len(got.frame) == 168
    assert got.footprint.partial is True
    assert got.footprint.gaps == ((at(2, 28, 23), at(3, 1)), (at(3, 8), at(3, 8, 1)))


def test_a_start_off_the_bar_boundary_with_no_room_for_a_bar_is_not_a_gap(root):
    got = read(root, at(2, 28, 23, 30), at(3, 8))
    assert len(got.frame) == 168
    assert got.footprint.partial is False
    assert got.footprint.gaps == ()


def test_edge_gaps_join_interior_gaps_in_time_order(tmp_path):
    bars = hourly(at(3, 1), at(3, 8))
    removed = [at(3, 4, 10), at(3, 4, 11), at(3, 4, 12)]
    store_bars(tmp_path, KEY, bars[~bars["open_time"].isin(removed)].reset_index(drop=True))

    got = read(tmp_path, at(2, 1), at(3, 8))
    assert len(got.frame) == 165
    assert got.footprint.partial is True
    assert got.footprint.gaps == ((at(2, 1), at(3, 1)), (at(3, 4, 10), at(3, 4, 13)))


def test_the_bitstamp_loaders_licence_line_names_the_data_licences():
    """B22A deliver item 5, kept here because the spec lists no loader test file."""
    from chronos2.oceanus.loaders import bitstamp_minute

    source = Path(bitstamp_minute.__file__).read_text(encoding="utf-8")
    assert "CC BY-SA 4.0" in source
    assert "MIT" not in source


def test_the_seal_still_refuses_before_anything_is_read(tmp_path):
    nowhere = tmp_path / "does-not-exist"
    with pytest.raises(SealedDataError, match="ends after BTC's seal date"):
        read(nowhere, at(3, 1), at(4, 1) + timedelta(hours=1))
    assert not nowhere.exists()

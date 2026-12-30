"""B46 known answers: series windows and ``join_prices_to_series`` (V2-D46).

A data series that begins after the seal (recorded trades, news) registers its
window first: ``kraken-trades`` on BTC, research from 2026-06-01, its own sealed
block from X = 2027-01-01. Inside ``[seal, X)`` BTC prices are read only through
the join, which takes **event ids**, never times (red team F7). Every expected
value is the spec's "Series windows" list, written before the code.

Synthetic hourly BTC bars (Kraken ``XBTUSD``) from 2026-02-25 to 2027-01-10.
Events come from an in-memory source registered for the series.
"""

from __future__ import annotations

import inspect
import os
import secrets
from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd
import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from chronos2.oceanus.door import SealedDataError, get_bars
from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.series_join import (
    MAX_HORIZON_BARS,
    SeriesEvents,
    join_prices_to_series,
    register_event_source,
)
from chronos2.oceanus.store import store_bars

HOUR = timedelta(hours=1)
SEAL = datetime(2026, 4, 1, tzinfo=UTC)
RESEARCH = datetime(2026, 6, 1, tzinfo=UTC)
X = datetime(2027, 1, 1, tzinfo=UTC)
FIRST = datetime(2026, 2, 25, tzinfo=UTC)
LAST_END = datetime(2027, 1, 10, tzinfo=UTC)
BTC = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.H1)
SERIES = "kraken-trades"


class MemoryEvents:
    """An in-memory event source: event id -> the time it happened."""

    def __init__(self, times: dict[str, datetime]) -> None:
        self._times = dict(times)

    def times_of(self, event_ids):
        return {i: self._times[i] for i in event_ids if i in self._times}


def hourly(first: datetime, end: datetime) -> pd.DataFrame:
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
    store_bars(tmp_path, BTC, hourly(FIRST, LAST_END))
    return tmp_path


@pytest.fixture
def app():
    from chronos2.mnemosyne.db import connect
    from chronos2.mnemosyne.migrate import apply_migrations

    dsn = os.environ.get("CHRONOS2_TEST_DSN", "postgresql://postgres@localhost:5432/postgres")
    admin = psycopg.connect(dsn, autocommit=True, connect_timeout=5)
    name = f"chronos2_b46j_{secrets.token_hex(4)}"
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        db = make_conninfo(dsn, dbname=name)
        with psycopg.connect(db, autocommit=True) as owner:
            apply_migrations(owner)
        with connect(db, "chronos_app") as conn:
            yield conn
    finally:
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        admin.close()


@pytest.fixture
def window(app):
    from chronos2.mnemosyne.looks import register_series_window

    return register_series_window(app, SERIES, "BTC", RESEARCH, X)


# Ten events, one every ten days from 2026-06-05 at 10:30, plus one outside the
# window (before research_start) and one every hour for a week.
TEN = {f"ev{i}": datetime(2026, 6, 5, 10, 30, tzinfo=UTC) + timedelta(days=10 * i) for i in range(10)}
OUTSIDE = {"early": datetime(2026, 5, 15, 12, tzinfo=UTC)}
WEEK = {f"h{i}": datetime(2026, 8, 1, tzinfo=UTC) + i * HOUR for i in range(7 * 24)}


@pytest.fixture
def events(window):
    register_event_source(SERIES, MemoryEvents({**TEN, **OUTSIDE, **WEEK}))


def join(app, root, ids, horizon):
    return join_prices_to_series(SERIES, ids, horizon, prices=BTC, conn=app, root=root)


def test_registering_the_window_again_with_another_x_is_refused(app, window):
    from chronos2.mnemosyne.looks import LookRefused, register_series_window

    assert (window.series_key, window.asset, window.research_start, window.x) == (
        SERIES, "BTC", RESEARCH, X)
    with pytest.raises(LookRefused):
        register_series_window(app, SERIES, "BTC", RESEARCH, datetime(2027, 2, 1, tzinfo=UTC))


def test_ten_events_horizon_4_give_10_rows_and_a_footprint_tagged_with_the_series(app, root, events):
    got = join(app, root, list(TEN), 4)
    assert len(got.frame) == 10
    assert list(got.frame["event_id"]) == list(TEN)
    assert got.footprint.series == SERIES and got.footprint.assets == ("BTC",)
    assert got.footprint.look_id is None
    first = got.frame.iloc[0]
    # Event at 10:30 -> next bar opens 11:00; four bars 11:00..14:00; open of
    # 11:00 to close of 14:00 in the synthetic series (open = 60000 + index).
    entry = TEN["ev0"].replace(minute=0) + HOUR
    assert first["entry_at"] == entry and first["exit_at"] == entry + 4 * HOUR
    i = int((entry - FIRST) / HOUR)
    assert first["return"] == pytest.approx((60_000.0 + i + 3 + 1.0) / (60_000.0 + i) - 1.0, abs=0)
    last_entry = TEN["ev9"].replace(minute=0) + HOUR
    assert got.footprint.max_timestamp_read == last_entry + 3 * HOUR


def test_an_unknown_event_id_is_refused(app, root, events):
    with pytest.raises(SealedDataError):
        join(app, root, [*TEN, "nobody"], 4)


def test_an_event_outside_the_window_is_refused(app, root, events):
    with pytest.raises(SealedDataError):
        join(app, root, [*TEN, "early"], 4)


def test_horizon_25_is_refused(app, root, events):
    assert MAX_HORIZON_BARS == 24
    with pytest.raises(SealedDataError):
        join(app, root, list(TEN), 25)


def test_one_event_per_hourly_bar_for_a_week_is_refused_coverage_above_25_percent(app, root, events):
    with pytest.raises(SealedDataError, match="25%"):
        join(app, root, list(WEEK), 1)


def test_an_unregistered_series_or_source_is_refused(app, root, window):
    with pytest.raises(SealedDataError):
        join_prices_to_series("never-registered", ["ev0"], 4, prices=BTC, conn=app, root=root)


def test_the_join_has_no_parameter_that_takes_times():
    params = inspect.signature(join_prices_to_series).parameters
    assert list(params) == ["series_key", "event_ids", "horizon_bars", "prices", "conn", "root"]
    for p in params.values():
        assert p.annotation not in (datetime, "datetime"), p
        assert not any(w in p.name for w in ("time", "start", "end", "at")), p


def test_series_events_is_an_interface_with_times_of():
    assert hasattr(SeriesEvents, "times_of")
    assert isinstance(MemoryEvents({}), SeriesEvents)


def test_research_reads_after_the_seal_are_still_refused_series_or_no_series(app, root, events):
    with pytest.raises(SealedDataError):
        get_bars(BTC, RESEARCH, RESEARCH + HOUR, purpose="research", root=root)
    join(app, root, list(TEN), 4)
    with pytest.raises(SealedDataError):
        get_bars(BTC, RESEARCH, RESEARCH + HOUR, purpose="research", root=root)

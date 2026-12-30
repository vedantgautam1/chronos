"""Fixtures for the screening tests (B43).

Fixtures only: no ``pytest_*`` hooks, no autouse, nothing that changes which
tests run (specs/README.md builder rule 5).

The database fixtures are Mnemosyne's own (``tests/mnemosyne/conftest.py``),
loaded from that file unchanged and re-exported here, so the screening tests
get the same throwaway, migrated Postgres. The helpers build stored bars and
the arguments every run takes.
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.store import store_bars

_path = Path(__file__).resolve().parents[1] / "mnemosyne" / "conftest.py"
_spec = importlib.util.spec_from_file_location("_mnemosyne_fixtures_for_screen", _path)
_fixtures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fixtures)

admin_conn = _fixtures.admin_conn
session_db = _fixtures.session_db
session_dsn = _fixtures.session_dsn
migrated_db = _fixtures.migrated_db
store_dsn = _fixtures.store_dsn
superuser = _fixtures.superuser
app = _fixtures.app
owner = _fixtures.owner

H1 = timedelta(hours=1)
COORD = {"git_commit": "test", "lock_hash": "test", "engine": "test"}


def key(source: str = "kraken") -> SeriesKey:
    return SeriesKey(instrument_id="XBTUSD", source=source, asset_class="crypto", timeframe=Timeframe.H1)


def at(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=UTC)


def frame(first: datetime, ohlc: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    """Hourly completed bars from ``first``, one per (open, high, low, close)."""
    times = pd.date_range(first, periods=len(ohlc), freq="1h", tz="UTC")
    o, h, low, c = (np.array(col, dtype=np.float64) for col in zip(*ohlc, strict=True))
    return pd.DataFrame(
        {"open_time": times, "open": o, "high": h, "low": low, "close": c,
         "volume": np.full(len(ohlc), 2.5), "is_final": np.ones(len(ohlc), dtype=bool)},
        columns=BAR_COLUMNS,
    )


def random_walk(first: datetime, end: datetime, seed: int) -> pd.DataFrame:
    """Synthetic hourly bars in ``[first, end)``: a log random walk near 60,000."""
    n = int((end - first) / H1)
    rng = np.random.default_rng(seed)
    close = 60_000.0 * np.exp(np.cumsum(rng.normal(0.0, 0.005, n)))
    open_ = np.concatenate([[60_000.0], close[:-1]])
    wick = np.abs(rng.normal(0.0, 0.002, (2, n)))
    high = np.maximum(open_, close) * (1 + wick[0])
    low = np.minimum(open_, close) * (1 - wick[1])
    return frame(first, list(zip(open_, high, low, close, strict=True)))


def store(root: Path, bars: pd.DataFrame, source: str = "kraken") -> SeriesKey:
    k = key(source)
    store_bars(root, k, bars)
    return k


def costs(half_spread="0", slippage="0", funding="0"):
    from chronos2.screen.reprice import CostInputs

    return CostInputs(half_spread=Decimal(half_spread), slippage=Decimal(slippage),
                      funding_hourly=Decimal(funding))


@pytest.fixture
def kit():
    """The helpers above, for the test files (a module named ``conftest``
    can't be imported by name reliably: there are several)."""
    return SimpleNamespace(H1=H1, COORD=COORD, key=key, at=at, frame=frame,
                           random_walk=random_walk, store=store, costs=costs)


# Two years of synthetic hourly bars ending at BTC's seal, 2024-03-31 to
# 2026-04-01 (731 days, 17,544 bars, as in S32), with three months of warm-up
# before; stored once for the session.
TWO_YEARS = (at(2024, 3, 31), at(2026, 4, 1))


@pytest.fixture(scope="session")
def two_years(tmp_path_factory):
    root = tmp_path_factory.mktemp("two_years")
    k = store(root, random_walk(at(2024, 1, 1), TWO_YEARS[1], seed=43), source="synthetic")
    return SimpleNamespace(root=root, key=k, window=TWO_YEARS)

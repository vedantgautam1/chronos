"""B21 descriptive BTC moves and round-trip break-even rates (Bitstamp, not Kraken)."""

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import numpy as np

from chronos2.costs.units import fees_in_bps
from chronos2.costs.venue import load_venue
from chronos2.oceanus.door import BarsResult, get_bars
from chronos2.oceanus.loaders.bitstamp_minute import KEY

HORIZONS = (5, 15, 30, 60, 120, 240, 480, 1440)
SPREADS = (2, 5, 10)
YEARS = range(2020, 2026)


def read_year(root: Path, year: int) -> BarsResult:
    start = datetime(year, 1, 1, tzinfo=UTC)
    return get_bars(KEY, start, start.replace(year=year + 1), purpose="research", root=root)


def moves(closes: np.ndarray, width: int) -> tuple[float, float]:
    """Median and mean absolute log bps between successive clock-end closes."""
    ends = np.asarray(closes, dtype=np.float64)[width - 1::width]
    changes = np.abs(np.diff(np.log(ends))) * 10000
    return float(np.median(changes)), float(changes.mean())


def costs(name: str, price: Decimal, spread: int) -> tuple[Decimal, Decimal, Decimal]:
    fee = fees_in_bps(load_venue(name), price)
    full = fee + spread
    return fee, full, 2 * full


def rates(mean: float, cost: Decimal) -> tuple[float, float]:
    """Symmetric and 3:1 break-even percentages, uncapped."""
    ratio = float(cost) / mean
    return 50 + 50 * ratio, 25 + 25 * ratio


def shortest(hits: dict[tuple[int, int], float]) -> int | None:
    return next((h for h in HORIZONS if all(hits[y, h] <= 55 for y in YEARS if y >= 2022)), None)


def audit_check(median: float, mean: float) -> None:
    if abs(median - 24.4) > 0.5 or abs(mean - 37.0) > 0.5:
        raise ValueError(f"Bitstamp 2024 hourly audit mismatch: {median}, {mean}")

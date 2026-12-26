from decimal import Decimal

import numpy as np
import pytest

from chronos2.costs.units import fees_in_bps
from chronos2.costs.venue import load_venue
from chronos2.oceanus.door import SealedDataError
from chronos2.research.cost_feasibility import (
    audit_check,
    costs,
    moves,
    rates,
    read_year,
    shortest,
)


def test_five_year_walk():
    returns = np.random.default_rng(5).normal(0, 0.005, 43800)
    closes = np.exp(np.r_[0, returns.cumsum()])
    assert moves(closes, 1)[1] / 100 == pytest.approx(0.3989, abs=0.01)
    # Align the initial price with the first clock close to use all 10,950 windows.
    assert moves(np.pad(closes, (3, 0), mode="edge"), 4)[1] / 100 == pytest.approx(0.7979, abs=0.03)


def test_complete_clock_windows():
    closes = np.exp(np.array([9, 0, 8, 1, 7, 4, 6, 5, 0.0]) / 10000)
    assert moves(closes, 2) == pytest.approx((1, 5 / 3))


@pytest.mark.parametrize("name", ["ibkr_coinbase_nano_btc", "ibkr_cme_mbt"])
@pytest.mark.parametrize("spread", [2, 5, 10])
def test_cost_columns(name, spread):
    price = Decimal("64000.12")
    fee, full, stress = costs(name, price, spread)
    assert fee == fees_in_bps(load_venue(name), price)
    assert full == fee + spread
    assert stress == 2 * full


def test_hit_rates():
    symmetric, bracket = rates(37.0, Decimal("9.7"))
    assert symmetric == pytest.approx(63.1, abs=0.05)
    assert bracket == pytest.approx(31.6, abs=0.05)
    assert rates(37.0, Decimal("29.4"))[0] == pytest.approx(89.7, abs=0.05)


def test_seal(tmp_path):
    with pytest.raises(SealedDataError):
        read_year(tmp_path, 2026)


def test_audit_limits():
    audit_check(24.37, 37.04)
    for pair in [(23.89, 37), (24.91, 37), (24.4, 36.49), (24.4, 37.51)]:
        with pytest.raises(ValueError):
            audit_check(*pair)


def test_every_recent_year_before_rounding():
    hits = {(year, h): 55 if year >= 2022 else 90
            for year in range(2020, 2026) for h in (5, 15, 30, 60, 120, 240, 480, 1440)}
    hits[2022, 5] = 55.001
    assert shortest(hits) == 15
    assert shortest(dict.fromkeys(hits, 56)) is None

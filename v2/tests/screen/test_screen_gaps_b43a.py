"""B43A: the screener's test gaps from the sabotage run (#269) closed, and
Codex's open P2 on #243 (a repeated grid value crashed ``run_grid``).

Every test here is a known answer of ``specs/B43A-screen-test-gaps.md``:

1. the costs booked on a trade's entry bar (``entry_side_costs``, ``bar_pnl``);
2. the three per-contract fees of a fractional screening unit (``scaled``);
3. the funding path (``funding_path``) and the basis read from a mapping;
4. ``_column``'s missing-value refusal, by its own message;
5. a grid with a repeated value runs each trial once and completes.

Answers 1-4 pin today's correct behaviour; answer 5 fails with
``UniqueViolation`` on the base's ``run.py``. Times are 6 Jan 2025 UTC.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import numpy as np
import pandas as pd
import pytest

from chronos2.costs.venue import load_venue
from chronos2.mnemosyne.ontology import register_hypothesis, search_n, state_of
from chronos2.mnemosyne.result import Trade
from chronos2.screen.reprice import (
    CostInputs,
    entry_side_costs,
    funding_path,
    price_screen_trade,
)
from chronos2.screen.returns import Booked, bar_pnl
from chronos2.screen.run import ScreenData, _column, run_grid
from chronos2.screen.strategy import MovingAverageCross, Signals

NANO = load_venue("ibkr_coinbase_nano_btc")
MBT = load_venue("ibkr_cme_mbt")
ZERO = Decimal(0)


def t(hour: int, minute: int = 0) -> datetime:
    return datetime(2025, 1, 6, hour, minute, tzinfo=UTC)


# ------------------------------------------------------------- 1. entry bar


def the_trade() -> Trade:
    return Trade(
        entry_at=t(10), exit_at=t(12), side="long", contracts=1,
        entry_price=Decimal(100), exit_price=Decimal(110), gross_pnl=Decimal(10),
        commission=Decimal("1.00"), exchange_fee=Decimal("0.50"),
        regulatory_fee=Decimal("0.25"), spread=Decimal("0.42"), slippage=Decimal("0.21"),
        funding=Decimal("0.30"), basis=Decimal(0), net_pnl=Decimal("7.32"),
    )


def test_entry_side_costs_are_half_the_fees_plus_the_entry_share_of_spread_and_slippage():
    assert entry_side_costs(the_trade()) == Decimal("1.175")


def test_bar_pnl_books_the_entry_side_on_the_entry_bar_and_the_rest_on_the_exit_bar():
    pnl = bar_pnl([Booked(the_trade(), 0, 2, 1.0)], closes=np.array([102.0, 105.0, 108.0]))
    assert len(pnl) == 3
    assert pnl[0] == pytest.approx(0.825, rel=0, abs=1e-12)  # 2 - 1.175
    assert pnl[1] == pytest.approx(3.0, rel=0, abs=1e-12)
    assert pnl[2] == pytest.approx(3.495, rel=0, abs=1e-12)  # 5 - (2.68 - 1.175)
    assert float(pnl.sum()) == pytest.approx(7.32, rel=0, abs=1e-12)


# -------------------------------------------------- 2. a fractional contract


def screen_trade(*, side="long", entry_at=None, exit_at=None, exit_bar_at=None,
                 funding=ZERO, basis=ZERO) -> Trade:
    return price_screen_trade(
        venue=NANO, side=side, notional=Decimal(1000),
        entry_at=entry_at or t(10), exit_at=exit_at or t(12),
        entry_price=Decimal(40000), exit_price=Decimal(41000),
        exit_bar_at=exit_bar_at or t(11),
        costs=CostInputs(half_spread=ZERO, slippage=ZERO, funding_hourly=funding, basis=basis),
    )


def test_the_three_fees_scale_with_the_fractional_contract_count():
    # q = 1000 / (0.01 x 40000) = 2.5 contracts, each fee per contract per side.
    trade = screen_trade()
    assert trade.commission == Decimal("1.0000000000")
    assert trade.exchange_fee == Decimal("0.5000000000")
    assert trade.regulatory_fee == Decimal("0.0500000000")
    assert trade.gross_pnl == Decimal("25.0000000000")
    assert trade.net_pnl == Decimal("23.4500000000")


# ------------------------------------------------------------ 3. funding path

RATES = {
    t(9): Decimal("0.00001"), t(10): Decimal("0.00002"), t(11): Decimal("0.00003"),
    t(12): Decimal("0.00004"), t(13): Decimal("0.00005"), t(14): Decimal("0.00006"),
}


def test_an_entry_off_the_hour_is_charged_from_the_next_hour_mark():
    assert funding_path(RATES, NANO, t(10, 30), t(13, 30)) == [
        Decimal("0.00003"), Decimal("0.00004"), Decimal("0.00005"),
    ]


def test_an_entry_on_the_hour_is_charged_from_that_hour_and_the_exit_hour_is_not():
    assert funding_path(RATES, NANO, t(10), t(13)) == [
        Decimal("0.00002"), Decimal("0.00003"), Decimal("0.00004"),
    ]


def test_a_missing_funding_hour_is_refused():
    with pytest.raises(ValueError, match=r"no funding rate for 2025-01-06T15:00:00\+00:00"):
        funding_path(RATES, NANO, t(10, 30), t(15, 30))


def test_a_venue_without_funding_gets_an_empty_list():
    assert funding_path(RATES, MBT, t(10, 30), t(13, 30)) == []


def test_a_screen_trade_pays_funding_from_its_own_hours():
    long_ = screen_trade(entry_at=t(10, 30), exit_at=t(13, 30), exit_bar_at=t(13), funding=RATES)
    short = screen_trade(side="short", entry_at=t(10, 30), exit_at=t(13, 30), exit_bar_at=t(13),
                         funding=RATES)
    assert long_.funding == Decimal("0.1200000000")
    assert short.funding == Decimal("-0.1200000000")


def test_the_basis_is_read_from_a_mapping_at_entry_and_at_the_exit_bar():
    basis = {t(10): Decimal(5), t(12): Decimal(8)}
    trade = screen_trade(entry_at=t(10), exit_at=t(12, 30), exit_bar_at=t(12), basis=basis)
    assert trade.basis == Decimal("-0.0750000000")


def test_a_missing_basis_hour_is_refused():
    with pytest.raises(ValueError, match=r"no basis for 2025-01-06T12:00:00\+00:00"):
        screen_trade(entry_at=t(10), exit_at=t(12, 30), exit_bar_at=t(12),
                     basis={t(10): Decimal(5)})


# ------------------------------------------------- 4. missing-value refusal


@pytest.mark.parametrize(
    "col",
    [
        pd.Series([True, False, pd.NA], dtype="boolean"),
        pd.Series([True, False, None], dtype=object),
    ],
    ids=["boolean-NA", "object-None"],
)
def test_a_signal_column_with_missing_values_is_refused_by_that_check(col):
    with pytest.raises(ValueError, match=r"signals\.long_entries has missing values"):
        _column(Signals(col, col, col, col), "long_entries", 3)


# ------------------------------------------------------ 5. a repeated value


def test_a_repeated_grid_value_runs_its_trial_once_and_completes(app, tmp_path, kit):
    # As test_review_round_3.py's rising(kit): 24 hourly bars from 1 Jan 2025.
    ohlc = [(100.0 + i - 1, 100.0 + i + 0.5, 100.0 + i - 1.5, 100.0 + i) for i in range(24)]
    bars = kit.frame(kit.at(2025, 1, 1, 0), ohlc)
    k = kit.store(tmp_path, bars)
    window = (bars["open_time"].iloc[10].to_pydatetime(),
              bars["open_time"].iloc[-1].to_pydatetime() + kit.H1)
    strategy = MovingAverageCross()
    grid = {"fast": [2, 2, 3], "slow": [5]}
    h = register_hypothesis(app, statement="repeated", prediction="p",
                            strategy_class=strategy.name, grid=grid).hypothesis_id

    ids = run_grid(app, h, strategy, grid, window, NANO, kit.costs(), Decimal(100000), "1h",
                   data=ScreenData(k, tmp_path), notional=Decimal(10000),
                   code_coordinate=kit.COORD)

    assert len(ids) == 3
    assert ids[0] == ids[1] != ids[2]
    assert search_n(app, h) == 2
    assert [state_of(app, tid) for tid in ids] == ["completed"] * 3

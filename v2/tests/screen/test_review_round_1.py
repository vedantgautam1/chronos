"""B43 review round 1: Codex's three P1 findings on ``screen/run.py``.

1. A stop is anchored to the entry **fill** (the bar's open), not to the
   entry bar's close, which was not known when the trade was entered.
2. Every trade VectorBT books is the full fixed notional: the engine is never
   cash-limited into a partial fill, and a record that is not the configured
   notional is refused rather than re-priced as if it were.
3. An exit scheduled for a bar's open (a signal, a reversal, or the forced
   close on the window's last bar) happens at that open, before the bar's
   intrabar stop check; a stop still fires on a bar with no scheduled exit.
"""

from __future__ import annotations

from decimal import Decimal

import numpy as np
import pandas as pd
import pytest
from vectorbt.portfolio.enums import AdjustSLContext

from chronos2.costs.venue import load_venue
from chronos2.mnemosyne.ontology import register_hypothesis, state_of
from chronos2.mnemosyne.store import load_result
from chronos2.screen import run as screen_run
from chronos2.screen.run import ScreenData, run_point
from chronos2.screen.strategy import ScreeningStrategy, Signals

NANO = load_venue("ibkr_coinbase_nano_btc")
FLAT = (100.0, 101.0, 99.0, 100.0)


class Scripted(ScreeningStrategy):
    """Raw signals at fixed bar positions (the wrapper shifts them one bar)."""

    name = "test.scripted.r1"

    def __init__(self, long_on=(), long_off=(), short_on=(), short_off=()):
        self.cols = [list(long_on), list(long_off), list(short_on), list(short_off)]

    def signals(self, bars, params):
        def col(idx):
            s = pd.Series(False, index=bars.index)
            s.iloc[idx] = True
            return s

        return Signals(*(col(c) for c in self.cols), params.get("stop"))

    def warmup_bars(self, params):
        return 0


def run(app, tmp_path, kit, bars, strategy, params, capital="100000", notional="10000"):
    k = kit.store(tmp_path, bars)
    window = (bars["open_time"].iloc[0].to_pydatetime(),
              bars["open_time"].iloc[-1].to_pydatetime() + kit.H1)
    h = register_hypothesis(app, statement="s", prediction="p", strategy_class=strategy.name,
                            grid={k_: [v] for k_, v in params.items()})
    (tid,) = run_point(app, h.hypothesis_id, strategy, params, window, NANO, kit.costs(),
                       Decimal(capital), "1h", data=ScreenData(k, tmp_path),
                       notional=Decimal(notional), code_coordinate=kit.COORD)
    assert state_of(app, tid) == "completed"
    return load_result(app, tid).trades


def at(kit, hour):
    return kit.at(2025, 1, 1, hour)


# ------------------------------------------------------------------ finding 1


def test_the_stop_is_anchored_to_the_entry_fill_not_the_entry_bars_close(app, tmp_path, kit):
    # Filled at 100 on a bar that closes at 110. A 5% stop is 95; anchored to
    # the close it would be 104.5, which bar 4 (low 100) touches.
    ohlc = [FLAT] * 3 + [(100.0, 111.0, 99.0, 110.0), (110.0, 111.0, 100.0, 110.0)] \
        + [(110.0, 111.0, 109.0, 110.0)] * 3
    (trade,) = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc), Scripted(long_on=[2]),
                   {"stop": 0.05})
    assert trade.entry_price == Decimal(100) and trade.entry_at == at(kit, 3)
    assert trade.exit_at == at(kit, 7)  # held to the last bar's open
    assert trade.exit_price == Decimal(110)


def test_the_short_stop_is_anchored_to_the_entry_fill_too(app, tmp_path, kit):
    # Short filled at 100 on a bar closing at 90: the stop is 105, not 94.5.
    ohlc = [FLAT] * 3 + [(100.0, 101.0, 89.0, 90.0), (90.0, 100.0, 89.0, 90.0)] \
        + [(90.0, 91.0, 89.0, 90.0)] * 3
    (trade,) = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc), Scripted(short_on=[2]),
                   {"stop": 0.05})
    assert trade.side == "short" and trade.entry_price == Decimal(100)
    assert trade.exit_at == at(kit, 7) and trade.exit_price == Decimal(90)


# ------------------------------------------------------------------ finding 3


def test_a_scheduled_exit_fills_at_the_open_before_the_bars_stop(app, tmp_path, kit):
    # Long at 100 (bar 3), 5% stop; exit scheduled for bar 5, which opens at
    # 100 and then trades down to 94. The exit is at 100, at bar 5's open.
    ohlc = [FLAT] * 5 + [(100.0, 101.0, 94.0, 96.0)] + [FLAT] * 2
    (trade,) = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc),
                   Scripted(long_on=[2], long_off=[4]), {"stop": 0.05})
    assert trade.exit_at == at(kit, 5)
    assert trade.exit_price == Decimal(100)


def test_the_forced_close_on_the_last_bar_is_at_its_open_before_its_stop(app, tmp_path, kit):
    ohlc = [FLAT] * 7 + [(100.0, 101.0, 90.0, 92.0)]
    (trade,) = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc), Scripted(long_on=[2]),
                   {"stop": 0.05})
    assert trade.exit_at == at(kit, 7)
    assert trade.exit_price == Decimal(100)


def test_a_scheduled_reversal_happens_at_the_open_before_the_bars_stop(app, tmp_path, kit):
    # Long at 100; a short entry scheduled for bar 5 reverses at its open (100),
    # although bar 5 later touches the long's 95 stop.
    ohlc = [FLAT] * 5 + [(100.0, 101.0, 94.0, 96.0)] + [(96.0, 97.0, 95.0, 96.0)] * 2
    long_, short = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc),
                       Scripted(long_on=[2], short_on=[4]), {"stop": 0.05})
    assert long_.side == "long" and long_.exit_at == at(kit, 5) and long_.exit_price == Decimal(100)
    assert short.side == "short" and short.entry_at == at(kit, 5) and short.entry_price == Decimal(100)


def test_a_stop_still_fires_on_a_bar_whose_signals_do_not_exit(app, tmp_path, kit):
    # Bar 5 carries a long entry and a long exit together, which VectorBT
    # ignores as a conflict: nothing is scheduled, so the 95 stop fires.
    ohlc = [FLAT] * 5 + [(100.0, 101.0, 94.0, 96.0)] + [FLAT] * 2
    (trade,) = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc),
                   Scripted(long_on=[2, 4], long_off=[4]), {"stop": 0.05})
    assert trade.exit_price == Decimal(95)
    assert trade.exit_at == at(kit, 6)  # an intrabar stop's fill is booked at the bar's end


def test_a_held_back_stop_is_restored_while_the_position_stays_open():
    # The adjust function on its own: a long with its stop held back (NaN) on a
    # bar with no scheduled exit gets the column's stop back.
    hold = screen_run._hold_stop_for_scheduled_exit
    no = np.zeros((3, 1), dtype=np.bool_)
    ctx = AdjustSLContext(i=1, col=0, position_now=5.0, val_price_now=100.0, init_i=0,
                          init_price=100.0, curr_i=0, curr_price=100.0, curr_stop=np.nan,
                          curr_trail=False)
    stops = np.array([0.05])
    assert hold(ctx, no, no, no, no, stops, *screen_run._MODES) == (0.05, False)
    exit_ = no.copy()
    exit_[1, 0] = True
    ctx = ctx._replace(curr_stop=0.05)
    stop, _ = hold(ctx, no, exit_, no, no, stops, *screen_run._MODES)
    assert np.isnan(stop)


# ------------------------------------------------------------------ finding 2


def test_every_engine_record_is_the_full_notional_even_above_capital(app, tmp_path, kit):
    # 10,000 notional on 2,000 capital: the engine must book 100 units at 100,
    # not the 20 that 2,000 of cash would buy; a reversal is full size too.
    ohlc = [FLAT] * 5 + [(100.0, 101.0, 99.0, 100.0)] + [FLAT] * 2
    bars = kit.frame(at(kit, 0), ohlc)
    k = kit.store(tmp_path, bars)
    window = (at(kit, 0), at(kit, 8))
    strategy = Scripted(long_on=[2], short_on=[4])
    params = {"stop": 0.05}
    run_ = screen_run._prepare(strategy, [params], window, NANO, kit.costs(), Decimal(2000),
                               Decimal(10000), pd.Timedelta("1h"), ScreenData(k, tmp_path),
                               "research", kit.COORD)
    records = screen_run._portfolio(run_, [screen_run._orders(run_, strategy, params)]).trades.values
    assert len(records) == 2
    assert np.allclose(records["size"] * records["entry_price"], 10000.0, rtol=1e-9, atol=0)
    trades = screen_run._booked(run_, records)
    assert [b.trade.side for b in trades] == ["long", "short"]


def test_a_record_that_is_not_the_configured_notional_is_refused(app, tmp_path, kit):
    bars = kit.frame(at(kit, 0), [FLAT] * 8)
    k = kit.store(tmp_path, bars)
    strategy = Scripted(long_on=[2])
    params = {"stop": 0.05}
    run_ = screen_run._prepare(strategy, [params], (at(kit, 0), at(kit, 8)), NANO, kit.costs(),
                               Decimal(100000), Decimal(10000), pd.Timedelta("1h"),
                               ScreenData(k, tmp_path), "research", kit.COORD)
    records = screen_run._portfolio(run_, [screen_run._orders(run_, strategy, params)]).trades.values
    partial = records.copy()
    partial["size"] = partial["size"] * 0.2
    with pytest.raises(ValueError, match="notional"):
        screen_run._booked(run_, partial)


def test_a_point_above_capital_completes_with_full_notional_trades(app, tmp_path, kit):
    ohlc = [FLAT] * 5 + [(100.0, 101.0, 99.0, 100.0)] + [FLAT] * 2
    long_, short = run(app, tmp_path, kit, kit.frame(at(kit, 0), ohlc),
                       Scripted(long_on=[2], short_on=[4]), {"stop": 0.05}, capital="2000")
    assert long_.side == "long" and short.side == "short"

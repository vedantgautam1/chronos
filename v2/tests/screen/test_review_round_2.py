"""B43 review round 2: Codex's P1 finding "Check stops on the entry bar after
the opening fill" on ``screen/run.py``.

VectorBT places at most one order per column and bar, so a position opened at
a bar's open could not also be stopped out within that same bar: a long filled
at 100 with a 5% stop on a bar trading down to 90 survived the bar. The stop
must be checked against the rest of the entry bar, after the opening fill, in
both directions and for a position opened by a reversal.
"""

from __future__ import annotations

import math
from decimal import Decimal

import pandas as pd

from chronos2.costs.venue import load_venue
from chronos2.mnemosyne.ontology import register_hypothesis, state_of
from chronos2.mnemosyne.store import load_result
from chronos2.screen.run import ScreenData, run_point
from chronos2.screen.strategy import ScreeningStrategy, Signals

NANO = load_venue("ibkr_coinbase_nano_btc")
FLAT = (100.0, 101.0, 99.0, 100.0)
CAPITAL = Decimal(100000)


class Scripted(ScreeningStrategy):
    """Raw signals at fixed bar positions (the wrapper shifts them one bar)."""

    name = "test.scripted.r2"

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


def run(app, tmp_path, kit, ohlc, strategy, params):
    bars = kit.frame(kit.at(2025, 1, 1, 0), ohlc)
    k = kit.store(tmp_path, bars)
    window = (bars["open_time"].iloc[0].to_pydatetime(),
              bars["open_time"].iloc[-1].to_pydatetime() + kit.H1)
    h = register_hypothesis(app, statement="s", prediction="p", strategy_class=strategy.name,
                            grid={k_: [v] for k_, v in params.items()})
    (tid,) = run_point(app, h.hypothesis_id, strategy, params, window, NANO, kit.costs(),
                       CAPITAL, "1h", data=ScreenData(k, tmp_path),
                       notional=Decimal(10000), code_coordinate=kit.COORD)
    assert state_of(app, tid) == "completed"
    return load_result(app, tid)


def at(kit, hour):
    return kit.at(2025, 1, 1, hour)


def identity_holds(result):
    total = math.fsum(result.net_returns) * float(CAPITAL)
    nets = math.fsum(float(t.net_pnl) for t in result.trades)
    assert math.isclose(total, nets, rel_tol=1e-9, abs_tol=0.0)


def test_a_long_is_stopped_out_on_its_own_entry_bar(app, tmp_path, kit):
    # Filled at bar 3's open, 100; bar 3 then trades down to 90, through the
    # 95 stop. The long exits at 95 within bar 3, not at the last bar's open.
    ohlc = [FLAT] * 3 + [(100.0, 101.0, 90.0, 100.0)] + [FLAT] * 4
    result = run(app, tmp_path, kit, ohlc, Scripted(long_on=[2]), {"stop": 0.05})
    (trade,) = result.trades
    assert trade.side == "long" and trade.entry_at == at(kit, 3)
    assert trade.entry_price == Decimal(100)
    assert trade.exit_price == Decimal(95)
    assert trade.exit_at == at(kit, 4)  # an intrabar stop's fill is booked at the bar's end
    identity_holds(result)


def test_a_short_is_stopped_out_on_its_own_entry_bar(app, tmp_path, kit):
    ohlc = [FLAT] * 3 + [(100.0, 110.0, 99.0, 100.0)] + [FLAT] * 4
    result = run(app, tmp_path, kit, ohlc, Scripted(short_on=[2]), {"stop": 0.05})
    (trade,) = result.trades
    assert trade.side == "short" and trade.entry_at == at(kit, 3)
    assert trade.exit_price == Decimal(105)
    assert trade.exit_at == at(kit, 4)
    identity_holds(result)


def test_an_entry_bar_that_does_not_reach_the_stop_keeps_the_position(app, tmp_path, kit):
    # Low 96 stays above the 95 stop anchored to the 100 fill.
    ohlc = [FLAT] * 3 + [(100.0, 101.0, 96.0, 100.0)] + [FLAT] * 4
    result = run(app, tmp_path, kit, ohlc, Scripted(long_on=[2]), {"stop": 0.05})
    (trade,) = result.trades
    assert trade.exit_at == at(kit, 7) and trade.exit_price == Decimal(100)


def test_a_short_opened_by_a_reversal_is_stopped_out_on_that_bar(app, tmp_path, kit):
    # Long at bar 3; a short entry reverses at bar 5's open (100); bar 5 then
    # trades up to 110, through the new short's 105 stop.
    ohlc = [FLAT] * 5 + [(100.0, 110.0, 99.0, 100.0)] + [FLAT] * 2
    result = run(app, tmp_path, kit, ohlc, Scripted(long_on=[2], short_on=[4]), {"stop": 0.05})
    long_, short = result.trades
    assert long_.side == "long" and long_.exit_at == at(kit, 5)
    assert long_.exit_price == Decimal(100)
    assert short.side == "short" and short.entry_at == at(kit, 5)
    assert short.entry_price == Decimal(100)
    assert short.exit_price == Decimal(105) and short.exit_at == at(kit, 6)
    identity_holds(result)


def test_a_long_opened_by_a_reversal_is_stopped_out_on_that_bar(app, tmp_path, kit):
    ohlc = [FLAT] * 5 + [(100.0, 101.0, 90.0, 100.0)] + [FLAT] * 2
    result = run(app, tmp_path, kit, ohlc, Scripted(short_on=[2], long_on=[4]), {"stop": 0.05})
    short, long_ = result.trades
    assert short.side == "short" and short.exit_at == at(kit, 5)
    assert long_.side == "long" and long_.entry_at == at(kit, 5)
    assert long_.exit_price == Decimal(95) and long_.exit_at == at(kit, 6)
    identity_holds(result)

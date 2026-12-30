"""B43 hand round (approved by the founder, outside the ticks): Codex's two P2
findings.

1. ``screen/strategy.py`` -- "Include the preceding slow average in crossover
   warm-up". With ``slow`` warm-up bars, the slow average first exists on the
   last warm-up bar, so the cross reads "not above" (missing) then "above" and
   enters at the window's first open. Inside a grid with a longer ``slow``, more
   warm-up is read and that false cross falls before the window. The same point
   must give the same trades alone and inside a grid: ``slow + 1`` warm-up bars.

2. ``screen/run.py`` -- "Skip trials that already have a terminal event".
   ``start_trial`` is idempotent, so repeating a run, resuming an interrupted
   one or running an overlapping grid returns trials that already ended. Running
   them again refused the second result, then the second terminal event, and
   the whole run crashed. A trial that already ended is skipped and its id
   returned.
"""

from __future__ import annotations

from decimal import Decimal

import pandas as pd
import pytest

from chronos2.costs.venue import load_venue
from chronos2.mnemosyne.ontology import (
    register_hypothesis,
    search_n,
    state_of,
    trials_for,
)
from chronos2.mnemosyne.store import load_result
from chronos2.screen.run import ScreenData, run_grid, run_point
from chronos2.screen.strategy import MovingAverageCross, ScreeningStrategy, Signals

NANO = load_venue("ibkr_coinbase_nano_btc")
CAPITAL = Decimal(100000)
NOTIONAL = Decimal(10000)


def rising(kit, n=24):
    """Closes 100, 101, 102, ...; each bar opens at the previous close."""
    ohlc = [(100.0 + i - 1, 100.0 + i + 0.5, 100.0 + i - 1.5, 100.0 + i) for i in range(n)]
    return kit.frame(kit.at(2025, 1, 1, 0), ohlc)


def setup(tmp_path, kit, bars, first_in_window):
    k = kit.store(tmp_path, bars)
    window = (bars["open_time"].iloc[first_in_window].to_pydatetime(),
              bars["open_time"].iloc[-1].to_pydatetime() + kit.H1)
    return ScreenData(k, tmp_path), window


def hypothesis(app, strategy, grid, statement="s"):
    return register_hypothesis(app, statement=statement, prediction="p",
                               strategy_class=strategy.name, grid=grid).hypothesis_id


def trades_of(app, tid):
    return [(t.side, t.entry_at, t.exit_at, t.entry_price, t.exit_price)
            for t in load_result(app, tid).trades]


# ------------------------------------------------------------------ P2: warm-up


def test_ma_cross_warms_up_slow_plus_one_bars():
    assert MovingAverageCross().warmup_bars({"fast": 2, "slow": 3}) == 4
    assert MovingAverageCross().warmup_bars({"fast": 5, "slow": 20}) == 21


def test_the_same_point_trades_the_same_alone_and_inside_a_grid(app, tmp_path, kit):
    # Steadily rising closes: the fast average is above the slow one on every
    # bar where both exist, so no real cross happens in the window.
    strategy = MovingAverageCross()
    data, window = setup(tmp_path, kit, rising(kit), first_in_window=10)
    point = {"fast": 2, "slow": 3}

    alone_h = hypothesis(app, strategy, {"fast": [2], "slow": [3]}, statement="alone")
    (alone,) = run_point(app, alone_h, strategy, point, window, NANO, kit.costs(), CAPITAL,
                         "1h", data=data, notional=NOTIONAL, code_coordinate=kit.COORD)

    grid_h = hypothesis(app, strategy, {"fast": [2], "slow": [3, 4]}, statement="grid")
    in_grid, _ = run_grid(app, grid_h, strategy, {"fast": [2], "slow": [3, 4]}, window, NANO,
                          kit.costs(), CAPITAL, "1h", data=data, notional=NOTIONAL,
                          code_coordinate=kit.COORD)

    assert state_of(app, alone) == state_of(app, in_grid) == "completed"
    assert trades_of(app, alone) == trades_of(app, in_grid)
    assert trades_of(app, alone) == []  # no false cross at the window's first open


# ------------------------------------------------------------------ P2: ended trials


class Scripted(ScreeningStrategy):
    """Long on bar 1, flat at the window's end; param ``boom`` raises in
    ``signals`` (an ``Exception`` ends the trial ``errored``; ``Interrupt``,
    not an ``Exception``, interrupts the run)."""

    name = "test.scripted.r3"

    def signals(self, bars, params):
        if params.get("boom") == "error":
            raise ValueError("this point fails")
        if params.get("boom") == "interrupt":
            raise Interrupt
        entries = pd.Series(False, index=bars.index)
        entries.iloc[1] = True
        never = pd.Series(False, index=bars.index)
        return Signals(entries, never, never, never, None)

    def warmup_bars(self, params):
        return 0


class Interrupt(BaseException):
    pass


def point(app, kit, data, window, h, params):
    return run_point(app, h, Scripted(), params, window, NANO, kit.costs(), CAPITAL, "1h",
                     data=data, notional=NOTIONAL, code_coordinate=kit.COORD)


def grid(app, kit, data, window, h, g, strategy=None):
    return run_grid(app, h, strategy or Scripted(), g, window, NANO, kit.costs(), CAPITAL, "1h",
                    data=data, notional=NOTIONAL, code_coordinate=kit.COORD)


def test_repeating_a_run_returns_the_ended_trial_without_crashing(app, tmp_path, kit):
    data, window = setup(tmp_path, kit, rising(kit, 8), first_in_window=0)
    h = hypothesis(app, Scripted(), {"boom": ["no", "error"]})

    (done,) = point(app, kit, data, window, h, {"boom": "no"})
    before = load_result(app, done)
    assert point(app, kit, data, window, h, {"boom": "no"}) == [done]
    assert state_of(app, done) == "completed"
    assert load_result(app, done) == before

    (failed,) = point(app, kit, data, window, h, {"boom": "error"})
    assert state_of(app, failed) == "errored"
    assert point(app, kit, data, window, h, {"boom": "error"}) == [failed]
    assert state_of(app, failed) == "errored"
    assert search_n(app, h) == 2


def test_an_overlapping_grid_skips_the_ended_point_and_runs_the_new_one(app, tmp_path, kit):
    data, window = setup(tmp_path, kit, rising(kit, 8), first_in_window=0)
    h = hypothesis(app, Scripted(), {"boom": ["no", "new"]})

    (done,) = point(app, kit, data, window, h, {"boom": "no"})
    before = load_result(app, done)
    tids = grid(app, kit, data, window, h, {"boom": ["no", "new"]})

    assert tids[0] == done and len(tids) == 2
    assert [state_of(app, t) for t in tids] == ["completed", "completed"]
    assert load_result(app, done) == before
    assert search_n(app, h) == 2


def test_resuming_an_interrupted_run_finishes_what_was_left(app, tmp_path, kit):
    data, window = setup(tmp_path, kit, rising(kit, 8), first_in_window=0)
    h = hypothesis(app, Scripted(), {"boom": ["error", "interrupt"]})

    with pytest.raises(Interrupt):
        grid(app, kit, data, window, h, {"boom": ["error", "interrupt"]})
    tids = [tr.trial_id for tr in trials_for(app, h, "SEARCH")]
    assert [state_of(app, t) for t in tids] == ["errored", "started"]

    class Resumed(Scripted):  # the same strategy class, no longer interrupted
        def signals(self, bars, params):
            if params["boom"] == "interrupt":
                params = {**params, "boom": "no"}
            return super().signals(bars, params)

    again = grid(app, kit, data, window, h, {"boom": ["error", "interrupt"]}, strategy=Resumed())
    assert sorted(again) == sorted(tids)
    assert [state_of(app, t) for t in again] == ["errored", "completed"]
    assert search_n(app, h) == 2

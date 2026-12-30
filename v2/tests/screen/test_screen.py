"""B43: every version counted, kinds, the identity, the door and the idea stream.

The spec's "Known answers and checks" other than the five fixes (those are in
``test_fixes.py``), each through the real runners against a throwaway store.
"""

from __future__ import annotations

import inspect
import math
import resource
import time
from decimal import Decimal

import numpy as np
import pytest

from chronos2.costs.venue import load_venue
from chronos2.mnemosyne import ideas
from chronos2.mnemosyne.ontology import (
    register_hypothesis,
    search_n,
    state_of,
    trials_for,
)
from chronos2.mnemosyne.store import load_result
from chronos2.oceanus.door import SealedDataError
from chronos2.screen import run as screen_run
from chronos2.screen.run import Refused, ScreenData, run_grid, run_point, run_sealed
from chronos2.screen.strategy import Breakout, MovingAverageCross
from chronos2.stats.core import per_bar_sharpe

NANO = load_venue("ibkr_coinbase_nano_btc")
CAPITAL = Decimal(100000)
NOTIONAL = Decimal(10000)
GRID = {
    "fast": [24, 30, 36, 42, 48, 54, 60, 66, 72, 78],
    "slow": [200, 250, 300, 350, 400, 450, 500, 550, 600, 650],
    "stop": [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10],
}


def hypothesis(app, strategy_class=MovingAverageCross.name, grid=None, statement="s"):
    return register_hypothesis(app, statement=statement, prediction="p",
                               strategy_class=strategy_class, grid=grid or GRID).hypothesis_id


def grid(app, kit, hid, data, window, g=None, strategy=None, cost=None):
    return run_grid(app, hid, strategy or MovingAverageCross(), g or GRID, window, NANO,
                    cost or kit.costs("0.0001", "0.0002", "0.00001"), CAPITAL, "1h",
                    data=data, notional=NOTIONAL, code_coordinate=kit.COORD)


def point(app, kit, hid, data, window, params, kind="SEARCH", cost=None):
    return run_point(app, hid, MovingAverageCross(), params, window, NANO,
                     cost or kit.costs("0.0001", "0.0002", "0.00001"), CAPITAL, "1h",
                     data=data, notional=NOTIONAL, kind=kind, code_coordinate=kit.COORD)


def states(app, tids):
    return [state_of(app, t) for t in tids]


def identity_holds(result) -> bool:
    nets = sum((t.net_pnl for t in result.trades), Decimal(0))
    return math.isclose(float(result.net_returns.sum()) * float(CAPITAL), float(nets), rel_tol=1e-9)


@pytest.fixture
def month(tmp_path, kit):
    """One month of real-labelled (kraken) hourly bars plus a month of warm-up."""
    bars = kit.random_walk(kit.at(2025, 1, 1), kit.at(2025, 3, 1), seed=7)
    k = kit.store(tmp_path, bars)
    return ScreenData(k, tmp_path), (kit.at(2025, 2, 1), kit.at(2025, 3, 1))


SMALL = {"fast": [12, 24], "slow": [100, 200], "stop": [0.02]}
P = {"fast": 12, "slow": 100, "stop": 0.02}


# ------------------------------------------------------------------ every version counted


def test_a_1000_point_grid_counts_1000_trials_all_terminal(app, kit, two_years, capsys):
    hid = hypothesis(app)
    assert search_n(app, hid) == 0
    data = ScreenData(two_years.key, two_years.root)
    started = time.perf_counter()
    tids = grid(app, kit, hid, data, two_years.window)
    seconds = time.perf_counter() - started
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    with capsys.disabled():
        print(f"\nB43 speed: 1,000 points x 17,544 hourly bars, chunks of 200: "
              f"{seconds:.1f} s, peak RSS {peak_mb:.0f} MB")

    assert isinstance(tids, list) and all(isinstance(t, str) for t in tids)
    assert len(set(tids)) == 1000
    assert search_n(app, hid) == 1000
    got = states(app, tids)
    assert all(s in ("completed", "errored") for s in got)
    completed = [t for t, s in zip(tids, got, strict=True) if s == "completed"]
    assert len(completed) == 1000
    stored = app.execute(
        "SELECT count(*) FROM mnemosyne.trial_returns r JOIN mnemosyne.trial_footprint f"
        " USING (trial_id) WHERE trial_id = ANY(%s)", (completed,)
    ).fetchone()[0]
    assert stored == len(completed)
    with_trades = app.execute(
        "SELECT count(DISTINCT trial_id) FROM mnemosyne.trial_trade WHERE trial_id = ANY(%s)",
        (completed,),
    ).fetchone()[0]
    assert with_trades == len(completed)
    for tid in completed[::50]:
        result = load_result(app, tid)
        assert identity_holds(result)
        assert result.calendar.n == 17_544


class Interrupt(BaseException):
    """Stands in for the process dying mid-run."""


class InterruptedCross(MovingAverageCross):
    def signals(self, bars, params):
        # Point 201 (index 200), the first of chunk 2: axes in name order, fast slowest.
        if (params["fast"], params["slow"], params["stop"]) == (36, 200, 0.01):
            raise Interrupt
        return super().signals(bars, params)


def test_a_run_interrupted_in_chunk_2_still_counts_every_point(app, kit, two_years):
    hid = hypothesis(app)
    data = ScreenData(two_years.key, two_years.root)
    with pytest.raises(Interrupt):
        grid(app, kit, hid, data, two_years.window, strategy=InterruptedCross())
    assert search_n(app, hid) == 1000
    trials = trials_for(app, hid, "SEARCH")
    got = states(app, [t.trial_id for t in trials])
    assert got[:200] == ["completed"] * 200
    assert all(s == "started" for s in got[200:])


# ------------------------------------------------------------------ gross numbers stay inside


def test_stored_numbers_are_net_and_differ_from_vectorbts_gross_sharpe(app, kit, month):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    tids = grid(app, kit, hid, data, window, g=SMALL)
    assert isinstance(tids, list) and all(isinstance(t, str) for t in tids)
    (tid, *_) = tids
    result = load_result(app, tid)
    assert result.trades and all(t.commission > 0 and t.spread > 0 for t in result.trades)
    ours = per_bar_sharpe(result.net_returns)

    params = {"fast": 12, "slow": 100, "stop": 0.02}
    run = screen_run._prepare(MovingAverageCross(), [params], window, NANO,
                              kit.costs("0.0001", "0.0002", "0.00001"), CAPITAL, NOTIONAL,
                              screen_run.pd.Timedelta("1h"), data, "research", kit.COORD)
    pf = screen_run._portfolio(run, [screen_run._orders(run, MovingAverageCross(), params)])
    theirs = float(screen_run._vbt_stats(pf, 0)["Sharpe Ratio"]) / math.sqrt(24 * 365)
    assert not math.isclose(ours, theirs, rel_tol=1e-6)
    assert identity_holds(result)


def test_run_functions_return_trial_ids_and_run_point_has_no_purpose():
    for fn in (run_grid, run_point, run_sealed):
        assert "purpose" not in inspect.signature(fn).parameters
        assert inspect.signature(fn).return_annotation == "list[str]"


# ------------------------------------------------------------------ kinds


def test_verification_only_for_an_existing_search_point_and_window(app, kit, month, tmp_path):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    grid(app, kit, hid, data, window, g=SMALL)
    assert search_n(app, hid) == 4

    with pytest.raises(Refused, match="VERIFICATION"):
        point(app, kit, hid, data, window, {"fast": 13, "slow": 100, "stop": 0.02}, "VERIFICATION")
    other = (kit.at(2025, 2, 2), kit.at(2025, 3, 1))
    with pytest.raises(Refused, match="VERIFICATION"):
        point(app, kit, hid, data, other, P, "VERIFICATION")
    stressed = kit.costs("0.0002", "0.0004", "0.00001")
    (vid,) = point(app, kit, hid, data, window, P, "VERIFICATION", cost=stressed)
    assert state_of(app, vid) == "completed"
    assert search_n(app, hid) == 4
    assert [t.kind for t in trials_for(app, hid, "VERIFICATION")] == ["VERIFICATION"]


# ------------------------------------------------------------------ identity


def test_identity_for_every_stored_trial(app, kit, month):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    tids = grid(app, kit, hid, data, window, g=SMALL)
    bid = hypothesis(app, Breakout.name, {"lookback": [24, 48], "stop": [0.02, 0.04]})
    tids += run_grid(app, bid, Breakout(), {"lookback": [24, 48], "stop": [0.02, 0.04]}, window,
                     NANO, kit.costs("0.0001", "0.0002", "0.00001"), CAPITAL, "1h", data=data,
                     notional=NOTIONAL, code_coordinate=kit.COORD)
    for tid in tids:
        result = load_result(app, tid)
        assert result.trades
        assert identity_holds(result), tid
        for t in result.trades:
            assert t.net_pnl == t.gross_pnl - t.costs


# ------------------------------------------------------------------ door and seal


def test_a_window_past_the_seal_is_refused_before_any_trial(app, kit, tmp_path):
    bars = kit.random_walk(kit.at(2026, 2, 1), kit.at(2026, 4, 15), seed=11)
    data = ScreenData(kit.store(tmp_path, bars), tmp_path)
    hid = hypothesis(app, grid=SMALL)
    with pytest.raises(SealedDataError):
        grid(app, kit, hid, data, (kit.at(2026, 3, 15), kit.at(2026, 4, 2)), g=SMALL)
    assert search_n(app, hid) == 0
    assert ideas.place_of(app, hid) is None


def test_footprint_reads_up_to_the_last_bar_read(app, kit, month):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    (tid,) = point(app, kit, hid, data, window, P)
    fp = load_result(app, tid).footprint
    assert fp.max_timestamp_read == kit.at(2025, 2, 28, 23)
    assert fp.assets == ("BTC",) and not fp.partial


def test_run_sealed_is_refused_by_the_door_before_any_trial(app, kit, month):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    (tid,) = point(app, kit, hid, data, window, P)
    with pytest.raises(SealedDataError):
        run_sealed(app, "look-1", tid, MovingAverageCross(), window, NANO, kit.costs(), CAPITAL,
                   "1h", data=data, notional=NOTIONAL, code_coordinate=kit.COORD)
    assert trials_for(app, hid, "VERIFICATION") == []


# ------------------------------------------------------------------ ideas enter the stream


def _place(app, hid):
    p = ideas.place_of(app, hid)
    return None if p is None else (p.seq, p.passes_before)


def test_ideas_get_places_in_the_order_they_first_meet_real_prices(app, kit, month, tmp_path):
    data, window = month
    h1, h2, h3, h4 = (hypothesis(app, grid=SMALL, statement=f"H{i}") for i in range(1, 5))
    for h in (h1, h2, h3):
        point(app, kit, h, data, window, P)
    assert [_place(app, h) for h in (h1, h2, h3)] == [(1, 0), (2, 0), (3, 0)]

    point(app, kit, h1, data, window, {"fast": 24, "slow": 100, "stop": 0.02})
    assert _place(app, h1) == (1, 0)
    assert app.execute("SELECT count(*) FROM mnemosyne.idea_sequence").fetchone()[0] == 3

    ideas.record_outcome(app, h1, lond_pass=True, p_idea=0.001, config_hash="c1")
    point(app, kit, h4, data, window, P)
    assert _place(app, h4) == (4, 1)
    assert _place(app, h2) == (2, 0)


def test_synthetic_bars_give_no_place_and_real_ones_the_next(app, kit, month, tmp_path):
    data, window = month
    synthetic_root = tmp_path / "synthetic"
    bars = kit.random_walk(kit.at(2025, 1, 1), kit.at(2025, 3, 1), seed=8)
    synthetic = ScreenData(kit.store(synthetic_root, bars, source="synthetic"), synthetic_root)
    first, h = hypothesis(app, grid=SMALL, statement="first"), hypothesis(app, grid=SMALL, statement="h")
    point(app, kit, first, data, window, P)
    point(app, kit, h, synthetic, window, P)
    assert ideas.place_of(app, h) is None
    point(app, kit, h, data, window, P)
    assert _place(app, h) == (2, 0)
    assert ideas.counts_as_real(["synthetic", "kraken"]) and not ideas.counts_as_real(["synthetic"])


class StopsAtOnce(MovingAverageCross):
    def signals(self, bars, params):
        raise Interrupt


def test_the_place_is_stored_before_the_first_trial_starts(app, kit, month):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    with pytest.raises(Interrupt):
        grid(app, kit, hid, data, window, g=SMALL, strategy=StopsAtOnce())
    assert _place(app, hid) == (1, 0)
    assert search_n(app, hid) == 4


def test_net_returns_are_finite_and_on_the_whole_window(app, kit, month):
    data, window = month
    hid = hypothesis(app, grid=SMALL)
    (tid,) = point(app, kit, hid, data, window, P)
    result = load_result(app, tid)
    assert result.calendar.start == window[0] and result.calendar.n == 28 * 24
    assert np.isfinite(result.net_returns).all()

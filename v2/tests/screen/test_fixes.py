"""B43: VectorBT's five defaults, each fixed by the wrapper (spec "The five fixes").

Each test puts the spec's bars through the wrapper end to end -- stored bars,
the door, VectorBT, B16's re-pricing, B11's store -- and reads the stored
trade back; then shows the same bars through raw ``Portfolio.from_signals``
with its defaults doing what the spec's "Raw VectorBT" column says. The raw
halves are also step 1's re-check of S32 on the version the lock resolves.
"""

from __future__ import annotations

import inspect
from decimal import Decimal

import numpy as np
import pandas as pd
import pytest
import vectorbt as vbt

from chronos2.costs.model import price_trade
from chronos2.costs.venue import load_venue
from chronos2.mnemosyne.ontology import register_hypothesis, search_n, state_of
from chronos2.mnemosyne.store import UnknownResult, load_result
from chronos2.screen.reprice import exit_fill, money
from chronos2.screen.run import Refused, ScreenData, run_point
from chronos2.screen.strategy import ScreeningStrategy, Signals

NANO = load_venue("ibkr_coinbase_nano_btc")
FLAT = (100.0, 101.0, 99.0, 100.0)


class Scripted(ScreeningStrategy):
    """Signals at fixed bar positions; ``params["stop"]`` is the stop."""

    name = "test.scripted"

    def __init__(self, long_on=(), exit_on=(), warmup=0):
        self.long_on, self.exit_on, self.warmup = list(long_on), list(exit_on), warmup
        self.seen = []

    def signals(self, bars, params):
        self.seen.append(bars)

        def col(idx):
            s = pd.Series(False, index=bars.index)
            s.iloc[idx] = True
            return s

        return Signals(col(self.long_on), col(self.exit_on), col([]), col([]), params.get("stop"))

    def warmup_bars(self, params):
        return self.warmup


def run(app, tmp_path, kit, bars, strategy, params=None, cost=None, notional="10000", freq="1h",
        warm_bars=None):
    """Store ``bars`` (plus any warm-up bars before), run one point on the
    window they span, return the hypothesis and the trial id."""
    stored = bars if warm_bars is None else pd.concat([warm_bars, bars], ignore_index=True)
    k = kit.store(tmp_path, stored)
    window = (bars["open_time"].iloc[0].to_pydatetime(),
              bars["open_time"].iloc[-1].to_pydatetime() + kit.H1)
    params = params or {"case": 1}
    h = register_hypothesis(app, statement="s", prediction="p", strategy_class=strategy.name,
                            grid={k_: [v] for k_, v in params.items()})
    ids = run_point(app, h.hypothesis_id, strategy, params, window, NANO, cost or kit.costs(),
                    Decimal(100000), freq, data=ScreenData(k, tmp_path),
                    notional=Decimal(notional), code_coordinate=kit.COORD)
    return h, ids


def closes(bars):
    return pd.Series(bars["close"].to_numpy(), index=pd.DatetimeIndex(bars["open_time"]))


def test_s32_finding_4_still_holds_no_funding_parameter():
    params = set(inspect.signature(vbt.Portfolio.from_signals).parameters)
    funding_like = [p for p in params if any(w in p for w in ("fund", "carry", "interest", "earn"))]
    assert funding_like == []


# ------------------------------------------------------------------ fix 1


def test_fix_1_fills_at_next_bars_open(app, tmp_path, kit):
    bars = kit.frame(kit.at(2025, 1, 1), [FLAT] * 4 + [(105.0, 106.0, 104.0, 105.0)] * 4)
    _, (tid,) = run(app, tmp_path, kit, bars, Scripted(long_on=[3]))
    (trade,) = load_result(app, tid).trades
    assert trade.entry_price == Decimal(105)
    assert trade.entry_at == kit.at(2025, 1, 1, 4)

    entries = pd.Series([i == 3 for i in range(8)], index=closes(bars).index)
    raw = vbt.Portfolio.from_signals(closes(bars), entries, ~entries & False, freq="1h")
    assert raw.trades.values["entry_price"][0] == 100.0


# ------------------------------------------------------------------ fix 2

GAP = [FLAT] * 4 + [(90.0, 99.0, 88.0, 99.0)] + [(99.0, 100.0, 98.0, 99.0)] * 3


def test_fix_2_stop_checked_against_the_whole_bar(app, tmp_path, kit):
    bars = kit.frame(kit.at(2025, 1, 1), GAP)
    _, (tid,) = run(app, tmp_path, kit, bars, Scripted(long_on=[2]), params={"stop": 0.05})
    (trade,) = load_result(app, tid).trades
    assert trade.entry_price == Decimal(100)
    # Exits on bar 4: the price gapped through the stop, so it fills at that bar's open.
    assert trade.exit_at == kit.at(2025, 1, 1, 4)
    assert trade.exit_price <= Decimal(90)  # no fill at 95

    entries = pd.Series([i == 3 for i in range(8)], index=closes(bars).index)
    raw = vbt.Portfolio.from_signals(closes(bars), entries, entries & False, sl_stop=0.05, freq="1h")
    record = raw.trades.values[0]
    assert record["status"] == 0 or record["exit_idx"] > 4  # still open after bar 4


def test_fix_2_a_reported_stop_price_past_the_open_is_corrected_to_the_open():
    # VectorBT 1.2.3 already reports the open (90) on a gap, so the run above never
    # needs the correction; this is the spec's "if VectorBT reports 95" case.
    assert exit_fill("long", 95.0, 90.0) == 90.0
    assert exit_fill("long", 95.0, 97.0) == 95.0  # the stop inside the bar stands
    assert exit_fill("short", 105.0, 110.0) == 110.0
    assert exit_fill("short", 105.0, 103.0) == 105.0


# ------------------------------------------------------------------ fix 3


def test_fix_3_stop_exit_carries_spread_and_slippage(app, tmp_path, kit):
    bars = kit.frame(kit.at(2025, 1, 1), GAP)
    cost = kit.costs(half_spread="0.0002", slippage="0.0005")
    _, (tid,) = run(app, tmp_path, kit, bars, Scripted(long_on=[2]), params={"stop": 0.05}, cost=cost)
    (trade,) = load_result(app, tid).trades
    # 10,000 USD at 100 = 100 BTC; each side at its own price: (100 + 90) / 2 = 95 on average.
    assert trade.spread == Decimal("3.8") and trade.spread > 0
    assert trade.slippage == Decimal("9.5") and trade.slippage > 0

    p = closes(bars)
    entries = pd.Series([i == 3 for i in range(8)], index=p.index)
    raw = vbt.Portfolio.from_signals(p, entries, entries & False, open=bars["open"].to_numpy(),
                                     high=bars["high"].to_numpy(), low=bars["low"].to_numpy(),
                                     sl_stop=0.05, slippage=0.0005, freq="1h")
    assert raw.trades.values["exit_price"][0] == 90.0  # the stop exit paid no slippage


# ------------------------------------------------------------------ fix 4


def test_fix_4_funding_charged_from_the_trades_hours(app, tmp_path, kit):
    rising = [(100.0 + i, 101.0 + i, 99.0 + i, 100.0 + i) for i in range(14)]
    bars = kit.frame(kit.at(2025, 1, 1), rising)
    cost = kit.costs(funding="0.00001")
    _, (tid,) = run(app, tmp_path, kit, bars, Scripted(long_on=[1], exit_on=[11]), cost=cost)
    (trade,) = load_result(app, tid).trades
    assert trade.exit_at - trade.entry_at == 10 * kit.H1
    assert trade.funding == Decimal("1.00")

    p = closes(bars)
    entries = pd.Series([i == 1 for i in range(14)], index=p.index)
    exits = pd.Series([i == 11 for i in range(14)], index=p.index)
    raw = vbt.Portfolio.from_signals(p, entries, exits, size=1.0, init_cash=1_000_000, freq="1h")
    record = raw.trades.values[0]
    assert record["pnl"] == record["exit_price"] - record["entry_price"]  # nothing for funding


# ------------------------------------------------------------------ fix 5


def test_fix_5_a_run_without_freq_is_refused(app, tmp_path, kit):
    bars = kit.frame(kit.at(2025, 1, 1), [FLAT] * 8)
    with pytest.raises(Refused, match="freq is required"):
        run(app, tmp_path, kit, bars, Scripted(long_on=[2]), freq=None)
    (hid,) = [r[0] for r in app.execute("SELECT hypothesis_id FROM mnemosyne.hypothesis")]
    assert search_n(app, hid) == 0

    rng = np.random.default_rng(20261105)
    px = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0001, 0.004, 500))))
    assert "Sharpe Ratio" not in vbt.Portfolio.from_holding(px, init_cash=10_000).stats().index


# ------------------------------------------------------------------ repricing


def test_repricing_a_100_to_110_trade_gives_b16s_components(app, tmp_path, kit):
    ohlc = [FLAT] * 6 + [(110.0, 111.0, 109.0, 110.0)] * 2
    bars = kit.frame(kit.at(2025, 1, 1), ohlc)
    # B16's worked example's rates: half-spread 2.50 and slippage 1.00 USD at 100,000
    # (0.0025% and 0.001% of price), funding 0.001% an hour; one contract equivalent
    # (notional 0.01 BTC x 100 = 1 USD), held 5 hours.
    cost = kit.costs(half_spread="0.000025", slippage="0.00001", funding="0.00001")
    _, (tid,) = run(app, tmp_path, kit, bars, Scripted(long_on=[0], exit_on=[5]), cost=cost,
                    notional="1")
    (trade,) = load_result(app, tid).trades
    by_hand = {
        "gross_pnl": "0.10", "commission": "0.40", "exchange_fee": "0.20",
        "regulatory_fee": "0.02", "spread": "0.0000525", "slippage": "0.000021",
        "funding": "0.00005", "basis": "0", "net_pnl": "-0.5201235",
    }
    assert {k: getattr(trade, k) for k in by_hand} == {k: Decimal(v) for k, v in by_hand.items()}
    b16 = price_trade(NANO, "long", 1, Decimal(100), Decimal(110), 5, Decimal("0.002625"),
                      Decimal("0.00105"), [Decimal("0.00001")] * 5, Decimal(0), Decimal(0))
    for name in ("commission", "exchange_fee", "regulatory_fee", "spread", "slippage", "funding",
                 "basis"):
        assert getattr(trade, name) == money(getattr(b16, name)), name


# ------------------------------------------------------------------ open at the end


def test_a_position_open_at_the_end_is_closed_at_the_last_bars_open(app, tmp_path, kit):
    ohlc = [FLAT] * 7 + [(103.0, 104.0, 102.0, 103.5)]
    bars = kit.frame(kit.at(2025, 1, 1), ohlc)
    _, (tid,) = run(app, tmp_path, kit, bars, Scripted(long_on=[2]), cost=kit.costs("0.0001", "0.0001"))
    (trade,) = load_result(app, tid).trades
    assert trade.exit_at == kit.at(2025, 1, 1, 7)
    assert trade.exit_price == Decimal(103)
    assert trade.spread > 0 and trade.commission > 0


# ------------------------------------------------------------------ look-ahead hook


def test_signals_see_the_warm_up_and_the_window_and_nothing_after(app, tmp_path, kit):
    warm = kit.frame(kit.at(2025, 1, 1), [FLAT] * 3)
    bars = kit.frame(kit.at(2025, 1, 1, 3), [FLAT] * 6)
    after = kit.frame(kit.at(2025, 1, 1, 9), [FLAT] * 4)  # stored, but after the window
    strategy = Scripted(long_on=[4], warmup=3)
    k = kit.store(tmp_path, pd.concat([warm, bars, after], ignore_index=True))
    h = register_hypothesis(app, statement="s", prediction="p", strategy_class=strategy.name,
                            grid={"case": [1]})
    run_point(app, h.hypothesis_id, strategy, {"case": 1}, (kit.at(2025, 1, 1, 3), kit.at(2025, 1, 1, 9)),
              NANO, kit.costs(), Decimal(100000), "1h", data=ScreenData(k, tmp_path),
              notional=Decimal(10000), code_coordinate=kit.COORD)
    (seen,) = strategy.seen
    assert seen["open_time"].iloc[0] == kit.at(2025, 1, 1)
    assert seen["open_time"].iloc[-1] == kit.at(2025, 1, 1, 8)  # the window's last bar
    assert len(seen) == 9


class PeeksAhead(ScreeningStrategy):
    name = "test.peeks"

    def signals(self, bars, params):
        nxt = bars["close"].shift(-1)
        up = (nxt > bars["close"]).astype("boolean").mask(nxt.isna())
        never = pd.Series(False, index=bars.index)
        return Signals(up, never, never, never)

    def warmup_bars(self, params):
        return 0


def test_signals_with_missing_values_are_refused(app, tmp_path, kit):
    bars = kit.frame(kit.at(2025, 1, 1), [(100.0 + i, 101.0 + i, 99.0 + i, 100.5 + i) for i in range(8)])
    _, (tid,) = run(app, tmp_path, kit, bars, PeeksAhead())
    assert state_of(app, tid) == "errored"
    with pytest.raises(UnknownResult):
        load_result(app, tid)

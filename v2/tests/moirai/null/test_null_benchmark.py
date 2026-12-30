"""B45 locked worlds and placement properties."""

import inspect
from collections import namedtuple
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D

import numpy as np
import pytest
from scipy.stats import kstest, ttest_1samp

from chronos2.costs.venue import Venue
from chronos2.moirai.null.benchmark import null_benchmark
from chronos2.moirai.null.placement import PlacementInfeasible, place
from chronos2.moirai.null.pricer import OpenToOpenPricer
from chronos2.oceanus.schema import Bar, Timeframe
from chronos2.screen.reprice import CostInputs

N = 1500
ALL = np.ones(N, dtype=bool)
Fill = namedtuple("Fill", "entry_at exit_at side contracts net_pnl")


class FloatPricer:
    def __init__(self, prices):
        self.prices = prices.tolist()
        self.calls = []

    def price(self, i, j, side, contracts):
        delta = self.prices[j] - self.prices[i]
        trade = Fill(
            i, j, side, contracts, delta * (1 if side == "long" else -1) * contracts
        )
        self.calls.append(trade)
        return trade


def run(pricer, trades, seed, mask=ALL, **kwargs):
    pricer.calls = []
    return null_benchmark(
        trades, len(mask), int, mask, pricer, 199, seed, test_only=True, **kwargs
    )


def check_intervals(starts, durations, mask):
    assert len(starts) == len(durations)
    end = 0
    for i, d in sorted(zip(starts, durations)):
        assert end <= i and mask[i]
        end = i + d
        assert end < len(mask)


def test_properties():
    assert list(inspect.signature(place).parameters) == [
        "n_bars",
        "durations",
        "eligible",
        "rng",
    ]
    rng = np.random.default_rng(45000)
    for case in range(500):
        ds = rng.integers(2, 12, size=10).tolist()
        n = int(sum(ds) * (1.3 if case % 2 else 3)) + 1
        mask = rng.random(n) > (0.03 if case % 2 else 0.4)
        seed = int(rng.integers(2**32))
        starts = place(n, ds, mask, np.random.default_rng(seed))
        assert starts == place(n, ds, mask, np.random.default_rng(seed))
        check_intervals(starts, ds, mask)
        p = FloatPricer(np.arange(n))
        trades = [
            p.price(i, i + d, "long" if k % 2 else "short", k + 1)
            for k, (i, d) in enumerate(zip(starts, ds))
        ]
        p.calls.clear()
        result = null_benchmark(trades, n, int, mask, p, 1, seed, test_only=True)
        assert result.seed == seed
        assert p.calls[:10] == trades
        draw = p.calls[10:]
        assert sorted(t.side for t in draw) == sorted(t.side for t in trades)
        assert sorted(t.contracts for t in draw) == list(range(1, 11))
        lengths = [t.exit_at - t.entry_at for t in draw]
        assert set(lengths) <= set(ds)
        check_intervals([t.entry_at for t in draw], lengths, mask)


def test_overfull_redrawn_and_impossible_refused():
    p = FloatPricer(np.arange(11))
    trades = [p.price(0, 9, "long", 1), p.price(9, 10, "short", 2)]
    r = run(p, trades, 45000, ALL[:11])
    assert r.restarts > 0
    lengths = [t.exit_at - t.entry_at for t in p.calls[2:]]
    assert len(lengths) == 398 and set(lengths) == {1, 9}
    pairs = set(zip(lengths[::2], lengths[1::2]))
    assert (1, 1) in pairs and (9, 9) not in pairs
    for ds in ([2], [9]):
        with pytest.raises(PlacementInfeasible):
            place(11, ds, np.zeros(11, bool), np.random.default_rng(45000))


ZERO = D(0)
VENUE = Venue("test", D(1), ZERO, ZERO, ZERO, "hourly", False, False)
COSTS = CostInputs(ZERO, ZERO, ZERO)


def bars(n, slope=0):
    return [
        Bar(
            "BTC",
            Timeframe.H1,
            datetime(2026, 1, 1, tzinfo=UTC) + timedelta(hours=i),
            *([100.0 + slope * i] * 4),
            1.0,
            True,
        )
        for i in range(n)
    ]


def test_open_costs():
    series = bars(3, 1)
    venue = replace(VENUE, commission=D(1), exchange_fee=D(2), regulatory_fee=D(3))
    costs = CostInputs(
        D(".01"),
        D(".02"),
        D(".001"),
        {series[0].open_time: D(1), series[2].open_time: D(3)},
    )
    t = OpenToOpenPricer(series, venue, costs).price(0, 2, "short", 2)
    assert (t.entry_price, t.exit_price, t.gross_pnl) == (100, 102, -4)
    assert (t.commission, t.exchange_fee, t.regulatory_fee) == (4, 8, 12)
    assert (t.spread, t.slippage, t.funding, t.basis) == (
        D("4.04"),
        D("8.08"),
        D("-.4"),
        4,
    )
    assert t.net_pnl == -4 - t.costs


def test_a_flat_decimal_repriced():
    series = bars(N)
    p = OpenToOpenPricer(series, VENUE, COSTS)
    index = {b.open_time: i for i, b in enumerate(series)}
    trades = [
        replace(p.price(i, i + 10, "long", 1), net_pnl=D(999))
        for i in range(0, 200, 10)
    ]
    r = null_benchmark(trades, N, index.__getitem__, ALL, p, 1000, 45000)
    assert isinstance(r.candidate_stat, D) and r.candidate_stat == 0
    assert r.equal == r.n_draws == 1000 and tuple(r.summary) == (0,) * 7
    assert (
        r.p_upper == 501 / 1001
        and r.strict_percentile_rank == 0
        and r.percentile_rank == 50
    )


@pytest.mark.parametrize("hours", [False, True])
def test_b_random_and_sequential(hours):
    rng = np.random.default_rng(45002 if hours else 45001)
    mask = np.arange(N) % 24 < 8 if hours else ALL
    full, sequential, counts = [], [], []
    for _ in range(400 if hours else 1000):
        p = FloatPricer(1000 + rng.standard_normal(N).cumsum())
        ds = rng.choice([5, 10, 20], 20).tolist()
        sides = rng.choice(["long", "short"], 20).tolist()
        starts = place(N, ds, mask, rng)
        trades = [p.price(i, i + d, s, 1) for i, d, s in zip(starts, ds, sides)]
        seed = int(rng.integers(2**32))
        full.append(run(p, trades, seed, mask).p_upper)
        if not hours:
            calls = p.calls
            r = run(p, trades, seed, mask, stop_after_hits=10, max_draws=199)
            assert p.calls == calls[: 20 * (1 + r.n_draws)]
            assert r.stopped_on_hits == (r.greater + r.equal / 2 >= 10)
            assert r.stopped_on_hits or r.n_draws == 199
            sequential.append(r.p_upper)
            counts.append(r.n_draws)
    mean, ks = np.mean(full), kstest(full, "uniform").statistic
    share = np.mean(np.array(full) <= 0.05)
    print("b", hours, mean, ks, share)
    if hours:
        assert 0.445 <= mean <= 0.560 and ks < 0.103
    else:
        early = np.mean(np.array(sequential) <= 0.05)
        print("b3", early, np.mean(counts))
        assert 0.466 <= mean <= 0.539 and ks < 0.067 and 0.022 <= share <= 0.078
        assert early <= 0.078


def planted(rng, **kwargs):
    starts = place(N, [10] * 20, ALL, rng)
    noise = rng.standard_normal(N)
    for i in starts:
        noise[i + 1 : i + 11] += 1.5 / np.sqrt(10)
    p = FloatPricer(1000 + noise.cumsum())
    trades = [p.price(i, i + 10, "long", 1) for i in starts]
    return run(p, trades, int(rng.integers(2**32)), **kwargs)


def test_c_planted():
    rng = np.random.default_rng(45003)
    share = np.mean([planted(rng).p_upper <= 0.05 for _ in range(200)])
    print("c", share)
    assert share >= 0.95


def test_d1_full():
    p = FloatPricer(np.arange(1501) * 0.5)
    trades = [p.price(i, i + 100, "long", 1) for i in range(0, N, 100)]
    r = run(p, trades, 45004, np.ones(1501, bool))
    assert r.equal == 199 and r.p_upper == (1 + 199 / 2) / 200


def test_d2_trend():
    rng = np.random.default_rng(45004)
    null, plain = [], []
    for _ in range(300):
        p = FloatPricer(1000 + (0.5 + rng.standard_normal(N)).cumsum())
        trades = [p.price(i, i + 50, "long", 1) for i in range(0, 1440, 80)]
        null.append(run(p, trades, int(rng.integers(2**32))).p_upper <= 0.05)
        plain.append(
            ttest_1samp([t.net_pnl for t in trades], 0, alternative="greater").pvalue
            <= 0.05
        )
    print("d2", np.mean(null), np.mean(plain))
    assert np.mean(null) <= 0.10 and np.mean(plain) >= 0.95


def test_e():
    p = FloatPricer(np.arange(N, dtype=float))
    trades = [p.price(i, i + 10, "short", 1) for i in range(0, 200, 10)]
    r = null_benchmark(trades, N, int, ALL, p, 1000, 45005, stop_after_hits=10)
    assert r.candidate_stat == -200 and r.equal == r.n_draws == 20
    assert r.stopped_on_hits and r.p_upper == 11 / 21
    r = planted(np.random.default_rng(45005), stop_after_hits=10, max_draws=5000)
    print("e", r.greater, r.equal)
    assert r.n_draws == 5000 and not r.stopped_on_hits
    assert r.p_upper == (1 + r.greater + r.equal / 2) / 5001


def test_refusals():
    p = FloatPricer(np.arange(N))
    trades = [p.price(0, 10, "short", 1)]
    for count, opts in [
        (999, {}),
        (1000, {"max_draws": 999}),
        (1000, {"min_draws": 1001}),
    ]:
        with pytest.raises(ValueError):
            null_benchmark(trades, N, int, ALL, p, count, 45000, **opts)
    with pytest.raises(ValueError):
        null_benchmark([], N, int, ALL, p, 1000, 45000)
    with pytest.raises(NotImplementedError, match="B45"):
        null_benchmark(trades, N, int, ALL, p, 1000, 45000, sizing_rule=lambda i: 1)

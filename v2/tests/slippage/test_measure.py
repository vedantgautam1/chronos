from decimal import Decimal as D
from itertools import pairwise
from time import perf_counter

import pandas as pd
import pytest

from chronos2.slippage.tape import Tape

START = pd.Timestamp("2026-01-01T00:00:00Z")
SECOND = pd.Timedelta(seconds=1)
WINDOW = START, START + 5 * SECOND


def frame():
    return pd.DataFrame(
        {
            "at": pd.date_range(START, periods=5, freq="s"),
            "price": [100000, 100010, 99995, 100020, 99990],
            "size": list(map(D, [".010", ".020", ".050", ".030", ".050"])),
            "aggressor": ["buy", "buy", "sell", "buy", "sell"],
        }
    )


@pytest.mark.parametrize("bad", ["naive", "size", "price", "aggressor", "missing"])
def test_invalid_tape(bad):
    data = frame()
    if bad == "naive":
        data["at"] = data.at[0, "at"].tz_localize(None)
    elif bad == "missing":
        data.loc[0, "at"] = pd.NaT
    else:
        data.loc[0, bad] = {
            "size": D(".004").quantize(D(".01")),
            "price": -1,
            "aggressor": "maker",
        }[bad]
    with pytest.raises(ValueError):
        Tape(data)


@pytest.mark.parametrize(
    "side,amount,size,vwap,ref,slip,bps",
    [
        (
            "buy",
            "3000.50",
            ".030002999400119976",
            "100006.667999600120",
            "100000",
            "6.667999600",
            ".666799960",
        ),
        (
            "sell",
            "6000",
            ".060003500350035",
            "99994.166423601",
            "99995",
            ".833576399",
            ".083361808",
        ),
    ],
)
def test_walk(side, amount, size, vwap, ref, slip, bps):
    from chronos2.slippage.walk import walk_cost

    data = frame()
    result = walk_cost(Tape(data), side, D(amount), *WINDOW)
    assert result.filled
    actual = result.size, result.vwap, result.reference, result.slippage, result.bps
    for value, expected in zip(actual, (size, vwap, ref, slip, bps), strict=True):
        assert abs(value - D(expected)) <= D("1e-6")
    data.loc[1, "at"] = START
    assert walk_cost(Tape(data), side, D(amount), *WINDOW) == result


def test_single_level_sell():
    from chronos2.slippage.walk import walk_cost

    result = walk_cost(Tape(frame()), "sell", D(1000), *WINDOW)
    assert result.filled and result.reference == 99995
    assert abs(result.vwap - 99995) < D("1e-12")
    assert abs(result.slippage) < D("1e-12")
    assert abs(result.bps) < D("1e-12")


def test_liquidity_and_boundaries():
    from chronos2.slippage.walk import walk_cost

    tape = Tape(frame())
    assert not walk_cost(tape, "buy", D(100000), *WINDOW).filled
    assert not walk_cost(tape, "buy", D("3000.50"), START, START + 3 * SECOND).filled
    assert (
        walk_cost(tape, "buy", D("2000.20"), START + SECOND, WINDOW[1]).reference
        == 100010
    )


def test_spread_a():
    from chronos2.slippage.measure import effective_half_spread

    tape = Tape(frame())
    assert abs(effective_half_spread(tape, WINDOW) - D("11.847826086956")) <= D("1e-6")
    assert effective_half_spread(tape, (START + SECOND, START + 3 * SECOND)) == D("7.5")


def alternating(n):
    return Tape(
        pd.DataFrame(
            {
                "at": pd.date_range(START, periods=n, freq="us"),
                "price": [100002, 99998] * (n // 2),
                "size": D(".004"),
                "aggressor": ["buy", "sell"] * (n // 2),
            }
        )
    )


def test_spread_b():
    from chronos2.slippage.measure import effective_half_spread

    assert effective_half_spread(alternating(100), WINDOW) == D("2.00")


def test_curve():
    from chronos2.slippage.measure import impact_curve

    table = impact_curve(
        Tape(frame()), ["buy", "sell"], [D("3000.50"), D(100000)], [WINDOW]
    )
    assert table.iloc[0].median_bps == pytest.approx(0.333399980)
    assert table.iloc[0].p90_bps == pytest.approx(0.600119964)
    assert table.iloc[1].unfilled == 2
    assert pd.isna(table.iloc[1].median_bps)


def test_million_trades():
    from chronos2.slippage.measure import impact_curve

    tape = alternating(1_000_000)
    edges = pd.date_range(START, periods=101, freq="10ms")
    windows = list(pairwise(edges))
    start = perf_counter()
    table = impact_curve(tape, ["buy", "sell"], [D(1000), D(1900000)], windows)
    assert perf_counter() - start < 20
    assert list(table.notional) == [1000, 1900000]
    assert list(table.unfilled) == [0, 0]
    assert (table.p90_bps.abs() < 1e-12).all()

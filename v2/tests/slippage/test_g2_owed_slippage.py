"""B22B: the `slippage` survivors G2's sabotage run marked "test owed" (13 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Every test fails with its
rows' change applied and passes on the real code (the row-by-row proof is in
``docs/v2/build/sabotage/G2-owed-closed.md``).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal as D

import pandas as pd
import pytest

from chronos2.slippage.measure import effective_half_spread
from chronos2.slippage.tape import Tape
from chronos2.slippage.walk import walk_cost

START = datetime(2026, 1, 1, tzinfo=UTC)
SECOND = timedelta(seconds=1)


def tape(times, prices, sizes, sides):
    return Tape(pd.DataFrame({
        "at": pd.DatetimeIndex(times),
        "price": prices,
        "size": [D(s) for s in sizes],
        "aggressor": sides,
    }))


def ordered():
    return tape([START + k * SECOND for k in range(3)], [100, 101, 102], ["1", "1", "1"],
                ["buy", "sell", "buy"])


def test_a_window_with_no_opposite_neighbours_is_refused():
    """Closes `measure.py:29`, remove raise:
    `raise ValueError("no adjacent opposite-aggressor trades in window")`."""
    same_side = tape([START, START + SECOND], [100, 101], ["1", "1"], ["buy", "buy"])
    with pytest.raises(ValueError, match="no adjacent opposite-aggressor trades in window"):
        effective_half_spread(same_side, (START, START + 5 * SECOND))


def test_a_price_that_is_not_a_number_is_refused():
    """Closes `tape.py:13`, remove raise: `raise ValueError("expected a decimal amount") from exc`."""
    with pytest.raises(ValueError, match="expected a decimal amount"):
        tape([START], ["one hundred"], ["1"], ["buy"])


@pytest.mark.parametrize("shape", ["duplicate", "missing"])
def test_a_frame_without_exactly_the_four_columns_is_refused(shape):
    """Closes `tape.py:23`, Or:
    `not frame.columns.is_unique or not {"at", "price", "size", "aggressor"} <= set(frame)` -> `... and ...`,
    and `tape.py:29`, remove raise: `raise ValueError("expected at, price, size and aggressor")`."""
    frame = pd.DataFrame({"at": pd.DatetimeIndex([START]), "price": [100], "size": [D(1)],
                          "aggressor": ["buy"]})
    if shape == "duplicate":
        frame = pd.concat([frame, frame[["price"]]], axis=1)
    else:
        frame = frame.drop(columns="size")
    with pytest.raises(ValueError, match="expected at, price, size and aggressor"):
        Tape(frame)


@pytest.mark.parametrize("boundary", [
    datetime(2026, 1, 1),
    datetime(2026, 1, 1, 1, tzinfo=timezone(timedelta(hours=1))),
    "2026-01-01T00:00:00Z",
])
def test_window_endpoints_must_be_utc_datetimes(boundary):
    """Closes `tape.py:48`, Or:
    `not isinstance(boundary, datetime) or str(boundary.tzinfo) != "UTC"` -> `... and ...`,
    and `tape.py:49`, remove raise: `raise ValueError("expected UTC window endpoints")`."""
    with pytest.raises(ValueError, match="expected UTC window endpoints"):
        ordered().prints(boundary, START + 5 * SECOND)


@pytest.mark.parametrize("end", [START, START - SECOND])
def test_an_empty_or_reversed_window_is_refused(end):
    """Closes `tape.py:50`, comparison 1: `start >= end` -> `start > end`,
    and `tape.py:51`, remove raise: `raise ValueError("empty or reversed window")`."""
    with pytest.raises(ValueError, match="empty or reversed window"):
        ordered().prints(START, end)


def test_an_out_of_order_tape_keeps_arrival_order_inside_a_half_open_window():
    """Closes the out-of-time-order route, `tape.py:57`:
    increment `0` -> `1` (`.nonzero()[0]`), comparison 1 `self._times >= start` -> `>`,
    and comparison 1 `self._times < end` -> `<=`.

    Arrival order 2 s, 0 s, 1 s, 3 s. The window [1 s, 3 s) holds the prints
    at 2 s and 1 s, in that order; the one at exactly 3 s is outside."""
    shuffled = tape([START + 2 * SECOND, START, START + SECOND, START + 3 * SECOND],
                    [102, 100, 101, 103], ["1", "1", "1", "1"], ["buy", "sell", "buy", "sell"])
    got = list(shuffled.prints(START + SECOND, START + 3 * SECOND))
    assert got == [("buy", D(102), D(1)), ("buy", D(101), D(1))]


def test_a_side_that_is_neither_buy_nor_sell_is_refused():
    """Closes `walk.py:29`, remove raise: `raise ValueError("expected buy or sell")`."""
    with pytest.raises(ValueError, match="expected buy or sell"):
        walk_cost(ordered(), "hold", D(100), START, START + 5 * SECOND)


def test_a_print_that_exactly_fills_the_notional_completes_the_walk():
    """Closes `walk.py:41`, comparison 1: `available < remaining` -> `available <= remaining`.

    One buy print of 2 at 100 is a notional of 200; walking 200 fills there:
    size 2, VWAP 100, no slippage."""
    one = tape([START], [100], ["2"], ["buy"])
    walk = walk_cost(one, "buy", D(200), START, START + SECOND)
    assert walk.filled is True
    assert (walk.size, walk.vwap, walk.slippage) == (D(2), D(100), D(0))

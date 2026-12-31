"""B44 review round 1: Codex's three P1 findings, each red before its fix.

1. Entries are counted the way the screening run trades: one position at a
   time (``accumulate=False``), signals filled at the next bar's open, entries
   only in the trading hours, nothing opened on the window's last bar. Raw
   ``True`` rows are not entries.
2. The code key covers every source file the strategy's class takes code from,
   not only the file of the class itself.
3. An infinite value against a finite one is a difference, never a NaN that
   every tolerance comparison silently lets through.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from collections.abc import Mapping

import pandas as pd
from fixtures import NUDGE_SEED, START, STEP, Clean, frame

from chronos2.lookahead.check import check_strategy, code_key, opened_positions
from chronos2.lookahead.frame import Frame, evaluate, rel_diff
from chronos2.lookahead.warmup import warmup_test
from chronos2.screen.strategy import ScreeningStrategy, Signals


def _never(b: pd.DataFrame) -> pd.Series:
    return pd.Series(False, index=b.index)


class AlwaysLong(ScreeningStrategy):
    """Long entry signal on every bar, no exit: one position, ever."""

    name = "lookahead.review1.always_long"

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        return Signals(pd.Series(True, index=b.index), _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 0


class EveryOtherBar(ScreeningStrategy):
    """A fresh run of ``True`` every other bar, no exit: still one position."""

    name = "lookahead.review1.every_other_bar"

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        on = pd.Series([i % 2 == 0 for i in range(len(b))], index=b.index)
        return Signals(on, _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 0


class CleanNightOnly(Clean):
    """``Clean`` limited to entries filled in hour 3 UTC."""

    name = "lookahead.review1.clean_night_only"
    trading_hours = frozenset({3})


# -- finding 1: entries are positions opened, not True rows ---------------------


def test_an_entry_signal_on_every_bar_opens_one_position():
    report = check_strategy(AlwaysLong(), {}, frame(), seed=NUDGE_SEED)
    assert report.entries == 1
    assert report.result == "inconclusive" and report.passed is False


def test_fresh_entry_runs_while_already_long_open_nothing_new():
    report = check_strategy(EveryOtherBar(), {}, frame(), seed=NUDGE_SEED)
    assert report.entries == 1
    assert report.result == "inconclusive"


def test_entries_outside_the_trading_hours_do_not_count():
    f = frame()
    full = evaluate(Clean(), f.bars, {})
    every_hour = opened_positions(Clean(), f, full)
    night = opened_positions(CleanNightOnly(), f, full)
    assert every_hour == 192
    assert night < every_hour
    # Every counted entry fills at a bar whose hour is 3.
    hours = f.bars["open_time"].dt.hour.to_numpy()
    entry_bars = full.entries() + 1  # filled at the next bar's open
    assert night <= int(sum(1 for p in entry_bars if p < len(hours) and hours[p] == 3))


def test_an_entry_on_the_window_last_bar_opens_nothing():
    # 2 bars: a signal on bar 0 fills at bar 1, the window's last bar, where
    # the screening run closes everything and opens nothing.
    f = frame()
    short = Frame(bars=f.bars.iloc[:2].reset_index(drop=True), snapshot_hash="s",
                  window=(START, START + 2 * STEP))
    assert opened_positions(AlwaysLong(), short, evaluate(AlwaysLong(), short.bars, {})) == 0


# -- finding 2: inherited code is part of the code key ---------------------------

PARENT = '''
from collections.abc import Mapping
import pandas as pd
from chronos2.screen.strategy import ScreeningStrategy, Signals


class Parent(ScreeningStrategy):
    name = "lookahead.review1.parent"

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        never = pd.Series(False, index=b.index)
        return Signals(never, never, never, never)

    def warmup_bars(self, params: Mapping) -> int:
        return 0
'''

CHILD = '''
from {parent} import Parent


class Child(Parent):
    name = "lookahead.review1.child"
'''


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_editing_an_inherited_implementation_changes_the_code_key(tmp_path):
    parent_name, child_name = "lookahead_review1_parent", "lookahead_review1_child"
    parent, child = tmp_path / f"{parent_name}.py", tmp_path / f"{child_name}.py"
    parent.write_text(PARENT)
    child.write_text(CHILD.format(parent=parent_name))
    try:
        _load(parent, parent_name)
        old = _load(child, child_name).Child()
        old_key = code_key(old)  # read when its report is stored
        parent.write_text(PARENT + "\n# the parent's implementation changed\n")
        _load(parent, parent_name)
        new = _load(child, child_name).Child()
        assert child.read_text() == CHILD.format(parent=parent_name)  # child untouched
        assert code_key(new)["source_hash"] != old_key["source_hash"]
        assert code_key(old) == old_key  # the old object keeps its own code's key
    finally:
        sys.modules.pop(parent_name, None)
        sys.modules.pop(child_name, None)


# -- finding 3: infinities ------------------------------------------------------


def test_an_infinite_reference_against_a_finite_value_is_a_difference():
    assert rel_diff(100.0, math.inf) == math.inf
    assert rel_diff(math.inf, 100.0) == math.inf
    assert rel_diff(-math.inf, math.inf) == math.inf
    assert rel_diff(math.inf, math.inf) == 0.0


class InfAtTheEnd(ScreeningStrategy):
    """An indicator that is infinite on all available history and finite on
    any shorter one: the warm-up test must fail it."""

    name = "lookahead.review1.inf_at_the_end"

    def indicators(self, b: pd.DataFrame, params: Mapping) -> dict[str, pd.Series]:
        value = math.inf if len(b) == 3000 else 1.0
        return {"x": pd.Series(value, index=b.index)}

    def signals(self, b: pd.DataFrame, params: Mapping) -> Signals:
        return Signals(_never(b), _never(b), _never(b), _never(b))

    def warmup_bars(self, params: Mapping) -> int:
        return 10


def test_the_warmup_test_fails_an_infinite_full_history_value():
    report = warmup_test(InfAtTheEnd(), {}, frame())
    assert report.passed is False

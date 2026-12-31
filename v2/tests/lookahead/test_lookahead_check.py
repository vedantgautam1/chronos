"""B44: ``check_strategy``, the stored reports and ``has_passing_report``.

The fixtures are run through the tests directly, not registered, so the static
check runs inside ``check_strategy`` (first, like the others, always) rather
than stopping them before it.

The tests at the end are review round 1's (Codex's three P1 findings), each
red before its fix: entries are positions the screening run would open, the
code key covers inherited code, and an infinity never compares as NaN.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import math
import sys
from collections.abc import Mapping
from datetime import timedelta

import pandas as pd
import psycopg
import pytest
from fixtures import (
    NUDGE_SEED,
    SNAPSHOT,
    START,
    STEP,
    Clean,
    Ema200,
    ExitPeek,
    Peek,
    WholeMean,
    frame,
)

from chronos2.lookahead.check import (
    MIN_ENTRIES,
    check_strategy,
    code_key,
    has_passing_report,
    opened_positions,
    store_report,
)
from chronos2.lookahead.frame import Frame, evaluate, rel_diff
from chronos2.lookahead.warmup import warmup_test
from chronos2.mnemosyne.audit import audit
from chronos2.screen.strategy import ScreeningStrategy, Signals

WINDOW = (START, START + 3000 * STEP)


def test_at_least_30_entries():
    assert MIN_ENTRIES == 30


def test_clean_passes_every_test():
    report = check_strategy(Clean(), {}, frame(), seed=NUDGE_SEED)
    assert report.result == "passed" and report.passed is True
    assert report.entries == 192
    assert report.failures == ()
    assert (report.static, report.slice.passed, report.warmup.passed, report.nudge.passed) == (
        (), True, True, True)
    assert (report.snapshot_hash, report.window) == (SNAPSHOT, WINDOW)
    assert report.code == code_key(Clean())


@pytest.mark.parametrize(
    ("strategy", "tests"),
    [(Peek(), {"static", "slice", "nudge"}), (WholeMean(), {"static", "slice", "nudge"}),
     (ExitPeek(), {"static", "slice", "nudge"}), (Ema200(), {"warmup"})],
    ids=["peek", "whole_mean", "exit_peek", "ema200"],
)
def test_every_test_runs_and_every_failure_is_listed(strategy, tests):
    report = check_strategy(strategy, {}, frame(), seed=NUDGE_SEED)
    assert report.result == "failed" and report.passed is False
    assert {f.test for f in report.failures} == tests
    # all four always ran, whatever failed first
    assert report.slice is not None and report.warmup is not None and report.nudge is not None


def test_a_500_bar_frame_with_fewer_than_30_entries_is_inconclusive():
    # The spec's frame of 500 bars: the first 500 of the fixture bars. Clean
    # passes every test on it, but enters exactly 26 times (spec, amended on
    # the director's answer (b), #288), fewer than 30, so the report can't
    # count: inconclusive, never passed (red team F4).
    report = check_strategy(Clean(), {}, frame(500), seed=NUDGE_SEED)
    assert report.entries == 26
    assert report.entries < MIN_ENTRIES
    assert report.failures == ()
    assert report.result == "inconclusive" and report.passed is False


def test_only_entries_inside_the_window_count():
    f = frame()
    late = Frame(bars=f.bars, snapshot_hash=f.snapshot_hash,
                 window=(START + 2900 * STEP, START + 3000 * STEP))
    report = check_strategy(Clean(), {}, late, seed=NUDGE_SEED)
    assert report.entries < MIN_ENTRIES
    assert report.result == "inconclusive"


def test_a_frame_with_a_bar_at_or_after_its_window_end_is_refused():
    f = frame()
    with pytest.raises(ValueError, match="window"):
        Frame(bars=f.bars, snapshot_hash=SNAPSHOT, window=(START, START + 2999 * STEP))


# ------------------------------------------------------------ stored reports


def passing_clean():
    return check_strategy(Clean(), {}, frame(), seed=NUDGE_SEED)


def test_a_stored_passing_report_counts_only_for_its_own_frame_and_point(app, superuser):
    assert has_passing_report(app, Clean(), {}, SNAPSHOT, WINDOW) is False  # missing
    store_report(app, passing_clean())
    assert has_passing_report(app, Clean(), {}, SNAPSHOT, WINDOW) is True
    assert has_passing_report(app, Clean(), {}, "another-snapshot", WINDOW) is False
    assert has_passing_report(app, Clean(), {}, SNAPSHOT, (START, WINDOW[1] - STEP)) is False
    assert has_passing_report(app, Clean(), {"n": 20}, SNAPSHOT, WINDOW) is False
    assert has_passing_report(app, ExitPeek(), {}, SNAPSHOT, WINDOW) is False
    assert audit(superuser) == []


def test_a_failing_or_inconclusive_report_is_not_a_pass(app, superuser):
    store_report(app, check_strategy(Peek(), {}, frame(), seed=NUDGE_SEED))
    assert has_passing_report(app, Peek(), {}, SNAPSHOT, WINDOW) is False
    small = frame(500)
    store_report(app, check_strategy(Clean(), {}, small, seed=NUDGE_SEED))
    assert has_passing_report(app, Clean(), {}, SNAPSHOT, small.window) is False
    assert audit(superuser) == []


def test_one_failing_report_outweighs_any_passing_one(app):
    good = passing_clean()
    store_report(app, good)
    # the same strategy, point, code and frame, checked again and failed
    bad = dataclasses.replace(good, result="failed", seed=NUDGE_SEED + 1, failures=(_a_failure(),))
    store_report(app, bad)
    assert has_passing_report(app, Clean(), {}, SNAPSHOT, WINDOW) is False


def _a_failure():
    return check_strategy(Peek(), {}, frame(), seed=NUDGE_SEED).failures[0]


def test_the_database_refuses_a_pass_on_too_few_entries(app):
    fake = dataclasses.replace(passing_clean(), entries=MIN_ENTRIES - 1)
    with pytest.raises(psycopg.errors.CheckViolation):
        store_report(app, fake)


def test_reports_are_append_only_and_journaled(app):
    store_report(app, passing_clean())
    with pytest.raises(psycopg.Error):
        app.execute("DELETE FROM mnemosyne.lookahead_report")
    (n,) = app.execute(
        "SELECT count(*) FROM mnemosyne.journal WHERE kind = 'lookahead_report'"
    ).fetchone()
    assert n == 1


# ------------------------------------------- the join: code on disk -> the key

SOURCE = '''
from chronos2.screen.strategy import ScreeningStrategy, Signals


class Moving(ScreeningStrategy):
    name = "lookahead.test.moving"

    def signals(self, b, params):
        close = b["close"]
        sma = close.rolling(20).mean()
        up = (close > sma) & sma.notna()
        down = (close < sma) & sma.notna()
        return Signals(up & ~up.shift(1, fill_value=False), down & ~down.shift(1, fill_value=False),
                       up & False, up & False)

    def warmup_bars(self, params):
        return 20
'''


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_changed_code_needs_a_new_passing_report(app, tmp_path, superuser):
    path = tmp_path / "moving_strategy_b44.py"
    path.write_text(SOURCE)
    name = "moving_strategy_b44"
    try:
        old = _load(path, name).Moving()
        store_report(app, check_strategy(old, {}, frame(), seed=NUDGE_SEED))
        assert has_passing_report(app, old, {}, SNAPSHOT, WINDOW) is True

        path.write_text(SOURCE + "\n# an edit: new code, new coordinate\n")
        new = _load(path, name).Moving()
        assert code_key(new) != code_key(old)
        assert has_passing_report(app, new, {}, SNAPSHOT, WINDOW) is False

        store_report(app, check_strategy(new, {}, frame(), seed=NUDGE_SEED))
        assert has_passing_report(app, new, {}, SNAPSHOT, WINDOW) is True
    finally:
        sys.modules.pop(name, None)
    assert audit(superuser) == []


def test_the_code_key_is_the_source_file_and_the_lock_file_not_the_commit():
    key = code_key(Clean())
    assert set(key) == {"source_hash", "lock_hash"}
    assert all(len(v) == 64 for v in key.values())


def test_a_window_must_be_utc_and_half_open():
    f = frame()
    with pytest.raises(ValueError):
        Frame(bars=f.bars, snapshot_hash=SNAPSHOT, window=(WINDOW[1], WINDOW[0]))
    with pytest.raises(ValueError):
        Frame(bars=f.bars, snapshot_hash=SNAPSHOT,
              window=(START.replace(tzinfo=None), WINDOW[1] + timedelta(hours=1)))


# == Review round 1: Codex's three P1 findings ==================================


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
    # No more than the entries whose fill bar (the next bar) is at hour 3.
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


# == Review round 2: Codex's P1 on binding the source hash ======================
# A strategy imported, then its file edited, then checked for the first time:
# the file on disk is no longer the code that runs, so its hash must not become
# the running code's key. The check is refused until the edited file is loaded.

HELPER_SOURCE = '''
from chronos2.screen.strategy import ScreeningStrategy, Signals

WINDOW = 20


def _sma(close):
    return close.rolling(WINDOW).mean()


class Moving(ScreeningStrategy):
    name = "lookahead.review2.moving"
    floor = 0

    def signals(self, b, params):
        close = b["close"]
        sma = _sma(close) + self.floor
        up = (close > sma) & sma.notna()
        down = (close < sma) & sma.notna()
        return Signals(up & ~up.shift(1, fill_value=False), down & ~down.shift(1, fill_value=False),
                       up & False, up & False)

    def warmup_bars(self, params):
        return WINDOW
'''

EDITS = {
    "a method": ("sma = _sma(close) + self.floor", "sma = _sma(close) * 1.001 + self.floor"),
    "a module helper": ("return close.rolling(WINDOW).mean()",
                        "return close.rolling(WINDOW).median()"),
    # Each edit changes the file's size: an edit of the same size within the
    # same second lets Python's loader reuse the old bytecode cache, so the
    # "reloaded" module would still be the old code (which the check refuses).
    "a module constant": ("WINDOW = 20", "WINDOW = 210"),
    "a class attribute": ("floor = 0", "floor = 10"),
}


@pytest.mark.parametrize("what", list(EDITS))
def test_code_edited_after_import_but_before_its_first_check_is_refused(app, tmp_path, what):
    old_text, new_text = EDITS[what]
    path, name = tmp_path / "moving_review2_b44.py", "moving_review2_b44"
    path.write_text(HELPER_SOURCE)
    try:
        old = _load(path, name).Moving()
        path.write_text(HELPER_SOURCE.replace(old_text, new_text))  # edited, not reloaded
        with pytest.raises(ValueError, match="doesn't match its source file"):
            code_key(old)
        with pytest.raises(ValueError, match="doesn't match its source file"):
            check_strategy(old, {}, frame(), seed=NUDGE_SEED)
        with pytest.raises(ValueError, match="doesn't match its source file"):
            has_passing_report(app, old, {}, SNAPSHOT, WINDOW)

        new = _load(path, name).Moving()  # the edited code, loaded
        assert code_key(new)["source_hash"]  # now it can be keyed
    finally:
        sys.modules.pop(name, None)


def test_a_comment_only_edit_before_the_first_check_still_keys_the_loaded_code(tmp_path):
    # The code that runs is still exactly the code in the file, so it can be
    # keyed; the key is the file's hash, as the spec asks.
    path, name = tmp_path / "moving_review2_comment_b44.py", "moving_review2_comment_b44"
    path.write_text(HELPER_SOURCE)
    try:
        old = _load(path, name).Moving()
        path.write_text(HELPER_SOURCE + "\n# a comment, no code\n")
        key = code_key(old)
        assert key == code_key(_load(path, name).Moving())
    finally:
        sys.modules.pop(name, None)

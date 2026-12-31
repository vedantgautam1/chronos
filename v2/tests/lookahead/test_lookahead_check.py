"""B44: ``check_strategy``, the stored reports and ``has_passing_report``.

The fixtures are run through the tests directly, not registered, so the static
check runs inside ``check_strategy`` (first, like the others, always) rather
than stopping them before it.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import sys
from datetime import timedelta

import psycopg
import pytest
from chronos2.lookahead.check import (
    MIN_ENTRIES,
    check_strategy,
    code_key,
    has_passing_report,
    store_report,
)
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

from chronos2.lookahead.frame import Frame
from chronos2.mnemosyne.audit import audit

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

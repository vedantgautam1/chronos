"""B44's three tests: rule 1 the slice test, rule 2 the warm-up test, rule 3
the nudge probe (seed 44003). Known answers from the spec's table.

One file for the three, so the build stays inside its file cap (BLUEPRINT
2.7, M: 14); each test's name starts with the rule it checks.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from fixtures import (
    NUDGE_SEED,
    START,
    STEP,
    Clean,
    Ema200,
    ExitPeek,
    Peek,
    Sma200,
    WholeMean,
    frame,
)

from chronos2.lookahead.nudge import FACTORS, PICKS, nudge_probe
from chronos2.lookahead.slice import INDICATOR_TOLERANCE, slice_test
from chronos2.lookahead.warmup import TOLERANCE, warmup_test

SIGNALS = {"long_entries", "long_exits", "short_entries", "short_exits", "stop"}


# ------------------------------------------------------------ rule 1, slice


def test_slice_tolerance_is_1e_12_relative():
    assert INDICATOR_TOLERANCE == 1e-12


def test_slice_clean_passes_with_no_mismatch_at_384_signal_bars():
    report = slice_test(Clean(), {}, frame())
    assert report.passed is True
    assert (report.mismatched_bars, report.signal_bars) == (0, 384)
    assert report.mismatches == ()


@pytest.mark.parametrize(
    ("strategy", "bad", "fired"),
    [(ExitPeek(), 747, 838), (Peek(), 747, 747), (WholeMean(), 19, 25)],
    ids=["exit_peek", "peek", "whole_mean"],
)
def test_slice_peeking_fixtures_fail_with_the_tables_counts(strategy, bad, fired):
    report = slice_test(strategy, {}, frame())
    assert report.passed is False
    assert (report.mismatched_bars, report.signal_bars) == (bad, fired)


def test_slice_exit_peek_is_caught_on_its_exits_not_its_entries():
    report = slice_test(ExitPeek(), {}, frame())
    assert {m.column for m in report.mismatches} == {"long_exits"}


def test_slice_a_failure_names_the_bar_and_both_values():
    report = slice_test(Peek(), {}, frame())
    first = report.mismatches[0]
    assert first.column == "long_entries"
    assert (first.full, first.cut) == (True, False)
    assert first.bar == START + first.position * STEP
    assert frame().bars["open_time"].iloc[first.position] == first.bar


def test_slice_the_report_records_the_frame():
    f = frame()
    report = slice_test(Clean(), {}, f)
    assert report.snapshot_hash == f.snapshot_hash
    assert report.window == f.window


class IndicatorPeek(Clean):
    """Clean signals; an exposed indicator reads tomorrow's close."""

    name = "lookahead.test.indicator_peek"

    def indicators(self, b, params):
        return {"next_close": b["close"].shift(-1), **super().indicators(b, params)}


def test_slice_an_indicator_that_reads_tomorrow_fails_even_with_clean_signals():
    report = slice_test(IndicatorPeek(), {}, frame())
    assert report.passed is False
    assert report.signal_bars == 384
    assert {m.column for m in report.mismatches} == {"indicator:next_close"}


class TinyDrift(Clean):
    """An indicator that differs between full and cut runs by 1e-9 relative."""

    name = "lookahead.test.tiny_drift"

    def indicators(self, b, params):
        sma = b["close"].rolling(20).mean()
        bump = pd.Series(1.0, index=b.index)
        bump.iloc[-1] = 1.0 + 1e-9  # the last bar of every run differs
        return {"sma20": sma * bump}


def test_slice_an_indicator_off_by_more_than_1e_12_relative_fails():
    report = slice_test(TinyDrift(), {}, frame())
    assert report.passed is False
    assert {m.column for m in report.mismatches} == {"indicator:sma20"}


class StopPeek(Clean):
    """The stop depends on how much history the call saw."""

    name = "lookahead.test.stop_peek"

    def signals(self, b, params):
        s = super().signals(b, params)
        return type(s)(s.long_entries, s.long_exits, s.short_entries, s.short_exits,
                       stop=0.01 if len(b) == 3000 else 0.02)


def test_slice_the_stop_is_compared_too():
    report = slice_test(StopPeek(), {}, frame())
    assert report.passed is False
    assert {m.column for m in report.mismatches} == {"stop"}
    assert {m.column for m in report.mismatches} <= SIGNALS


# ---------------------------------------------------------- rule 2, warm-up


def test_warmup_tolerance_is_1e_6_relative():
    assert TOLERANCE == 1e-6


def test_warmup_ema200_with_250_bars_fails_and_needs_1070():
    report = warmup_test(Ema200(), {}, frame())
    assert report.passed is False
    assert report.warmup_bars == 250
    assert f"{report.rel_diff_at_warmup:.1e}" == "1.0e-04"
    assert report.history_needed == 1070
    assert report.failures  # the histories that gave it away
    worst = max(report.failures, key=lambda f: f.rel_diff)
    assert worst.column == "ema200"
    assert worst.rel_diff == report.max_rel_diff > TOLERANCE


def test_warmup_ema200_passes_with_1070_and_fails_with_1069():
    passing = warmup_test(Ema200(warmup=1070), {}, frame())
    failing = warmup_test(Ema200(warmup=1069), {}, frame())
    assert passing.passed is True and passing.failures == ()
    assert passing.max_rel_diff <= TOLERANCE
    assert failing.passed is False
    assert [f.history for f in failing.failures] == [1069]
    assert passing.history_needed == failing.history_needed == 1070


def test_warmup_history_needed_is_checked_bar_by_bar():
    # The difference does not shrink steadily: 500 bars is within 1e-6 and
    # 1,000 is not (red team F3), so "the first h within" would be wrong.
    report = warmup_test(Ema200(), {}, frame())
    assert report.rel_diff(500) <= TOLERANCE < report.rel_diff(1000)
    assert report.history_needed == 1070


def test_warmup_sma200_passes_with_zero_difference():
    report = warmup_test(Sma200(), {}, frame())
    assert report.passed is True
    assert report.max_rel_diff == 0.0
    assert report.failures == ()


def test_warmup_a_strategy_with_no_indicator_passes_and_needs_no_history():
    report = warmup_test(Peek(), {}, frame())
    assert report.passed is True
    assert report.history_needed == 0


def test_warmup_clean_passes():
    assert warmup_test(Clean(), {}, frame()).passed is True


def test_warmup_declaring_more_warm_up_than_the_frame_holds_fails():
    report = warmup_test(Ema200(warmup=3000), {}, frame())
    assert report.passed is False
    assert "3000" in report.reason


def test_warmup_the_report_records_the_frame():
    f = frame()
    report = warmup_test(Sma200(), {}, f)
    assert (report.snapshot_hash, report.window) == (f.snapshot_hash, f.window)


# ------------------------------------------------------------ rule 3, nudge


def entry_bars(strategy, f):
    s = strategy.signals(f.bars, {})
    return set(np.flatnonzero((s.long_entries | s.short_entries).to_numpy()).tolist())


def test_nudge_the_probe_picks_30_and_nudges_by_5_percent_each_way():
    assert PICKS == 30
    assert FACTORS == (1.05, 0.95)


@pytest.mark.parametrize(
    ("strategy", "failed"),
    [(Clean(), 0), (ExitPeek(), 30), (Peek(), 30), (WholeMean(), 27)],
    ids=["clean", "exit_peek", "peek", "whole_mean"],
)
def test_nudge_the_tables_counts(strategy, failed):
    report = nudge_probe(strategy, {}, frame(), seed=NUDGE_SEED)
    assert len(report.picks) == 30
    assert report.failed_picks == failed
    assert report.passed is (failed == 0)


def test_nudge_every_nudged_bar_is_an_entry_bar_plus_one():
    f = frame()
    report = nudge_probe(Peek(), {}, f, seed=NUDGE_SEED)
    entries = entry_bars(Peek(), f)
    assert set(report.picks) <= entries
    assert report.nudged == tuple(p + 1 for p in report.picks)


def test_nudge_same_seed_same_picks_other_seed_other_picks():
    f = frame()
    a = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    b = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    c = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED + 1)
    assert a.picks == b.picks
    assert a.picks != c.picks
    assert (a.seed, c.seed) == (NUDGE_SEED, NUDGE_SEED + 1)


def test_nudge_picks_are_with_replacement_so_few_entries_still_get_30():
    f = frame(500)
    entries = entry_bars(Clean(), f)
    assert len(entries) < 30
    report = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    assert len(report.picks) == 30
    assert set(report.picks) <= entries
    assert len(set(report.picks)) < 30


def test_nudge_a_failure_names_the_entry_the_nudged_bar_and_the_column():
    report = nudge_probe(Peek(), {}, frame(), seed=NUDGE_SEED)
    first = report.failures[0]
    assert first.nudged == first.entry + 1
    assert first.factor in FACTORS
    assert first.column == "long_entries"
    assert first.changed_at <= first.entry


def test_nudge_the_probe_changes_nothing_in_the_frame_it_was_given():
    f = frame()
    before = f.bars.copy()
    nudge_probe(Peek(), {}, f, seed=NUDGE_SEED)
    assert f.bars.equals(before)


def test_nudge_the_report_records_the_frame():
    f = frame()
    report = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    assert (report.snapshot_hash, report.window) == (f.snapshot_hash, f.window)

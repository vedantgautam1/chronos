"""B44 rule 1: the slice test. Known answers from the spec's table."""

from __future__ import annotations

import pandas as pd
import pytest
from fixtures import START, STEP, Clean, ExitPeek, Peek, WholeMean, frame

from chronos2.lookahead.slice import INDICATOR_TOLERANCE, slice_test

SIGNALS = {"long_entries", "long_exits", "short_entries", "short_exits", "stop"}


def test_tolerance_is_1e_12_relative():
    assert INDICATOR_TOLERANCE == 1e-12


def test_clean_passes_with_no_mismatch_at_384_signal_bars():
    report = slice_test(Clean(), {}, frame())
    assert report.passed is True
    assert (report.mismatched_bars, report.signal_bars) == (0, 384)
    assert report.mismatches == ()


@pytest.mark.parametrize(
    ("strategy", "bad", "fired"),
    [(ExitPeek(), 747, 838), (Peek(), 747, 747), (WholeMean(), 19, 25)],
    ids=["exit_peek", "peek", "whole_mean"],
)
def test_peeking_fixtures_fail_with_the_tables_counts(strategy, bad, fired):
    report = slice_test(strategy, {}, frame())
    assert report.passed is False
    assert (report.mismatched_bars, report.signal_bars) == (bad, fired)


def test_exit_peek_is_caught_on_its_exits_not_its_entries():
    report = slice_test(ExitPeek(), {}, frame())
    assert {m.column for m in report.mismatches} == {"long_exits"}


def test_a_failure_names_the_bar_and_both_values():
    report = slice_test(Peek(), {}, frame())
    first = report.mismatches[0]
    assert first.column == "long_entries"
    assert (first.full, first.cut) == (True, False)
    assert first.bar == START + first.position * STEP
    assert frame().bars["open_time"].iloc[first.position] == first.bar


def test_the_report_records_the_frame():
    f = frame()
    report = slice_test(Clean(), {}, f)
    assert report.snapshot_hash == f.snapshot_hash
    assert report.window == f.window


class IndicatorPeek(Clean):
    """Clean signals; an exposed indicator reads tomorrow's close."""

    name = "lookahead.test.indicator_peek"

    def indicators(self, b, params):
        return {"next_close": b["close"].shift(-1), **super().indicators(b, params)}


def test_an_indicator_that_reads_tomorrow_fails_even_with_clean_signals():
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


def test_an_indicator_off_by_more_than_1e_12_relative_fails():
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


def test_the_stop_is_compared_too():
    report = slice_test(StopPeek(), {}, frame())
    assert report.passed is False
    assert {m.column for m in report.mismatches} == {"stop"}
    assert {m.column for m in report.mismatches} <= SIGNALS

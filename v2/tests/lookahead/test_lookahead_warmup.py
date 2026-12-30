"""B44 rule 2: the warm-up test. Known answers from the spec's table."""

from __future__ import annotations

from chronos2.lookahead.warmup import TOLERANCE, warmup_test
from fixtures import Clean, Ema200, Peek, Sma200, frame


def test_tolerance_is_1e_6_relative():
    assert TOLERANCE == 1e-6


def test_ema200_with_250_bars_fails_and_needs_1070():
    report = warmup_test(Ema200(), {}, frame())
    assert report.passed is False
    assert report.warmup_bars == 250
    assert f"{report.rel_diff_at_warmup:.1e}" == "1.0e-04"
    assert report.history_needed == 1070
    assert report.failures  # the histories that gave it away
    worst = max(report.failures, key=lambda f: f.rel_diff)
    assert worst.column == "ema200"
    assert worst.rel_diff == report.max_rel_diff > TOLERANCE


def test_ema200_passes_with_1070_and_fails_with_1069():
    passing = warmup_test(Ema200(warmup=1070), {}, frame())
    failing = warmup_test(Ema200(warmup=1069), {}, frame())
    assert passing.passed is True and passing.failures == ()
    assert passing.max_rel_diff <= TOLERANCE
    assert failing.passed is False
    assert [f.history for f in failing.failures] == [1069]
    assert passing.history_needed == failing.history_needed == 1070


def test_history_needed_is_checked_bar_by_bar():
    # The difference does not shrink steadily: 500 bars is within 1e-6 and
    # 1,000 is not (red team F3), so "the first h within" would be wrong.
    report = warmup_test(Ema200(), {}, frame())
    assert report.rel_diff(500) <= TOLERANCE < report.rel_diff(1000)
    assert report.history_needed == 1070


def test_sma200_passes_with_zero_difference():
    report = warmup_test(Sma200(), {}, frame())
    assert report.passed is True
    assert report.max_rel_diff == 0.0
    assert report.failures == ()


def test_a_strategy_with_no_indicator_passes_and_needs_no_history():
    report = warmup_test(Peek(), {}, frame())
    assert report.passed is True
    assert report.history_needed == 0


def test_clean_passes():
    assert warmup_test(Clean(), {}, frame()).passed is True


def test_declaring_more_warm_up_than_the_frame_holds_fails():
    report = warmup_test(Ema200(warmup=3000), {}, frame())
    assert report.passed is False
    assert "3000" in report.reason


def test_the_report_records_the_frame():
    f = frame()
    report = warmup_test(Sma200(), {}, f)
    assert (report.snapshot_hash, report.window) == (f.snapshot_hash, f.window)

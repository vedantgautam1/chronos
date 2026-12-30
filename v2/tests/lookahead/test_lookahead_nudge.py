"""B44 rule 3: the nudge probe. Known answers from the spec's table (seed 44003)."""

from __future__ import annotations

import numpy as np
import pytest
from chronos2.lookahead.nudge import FACTORS, PICKS, nudge_probe
from fixtures import NUDGE_SEED, Clean, ExitPeek, Peek, WholeMean, frame


def entry_bars(strategy, f):
    s = strategy.signals(f.bars, {})
    return set(np.flatnonzero((s.long_entries | s.short_entries).to_numpy()).tolist())


def test_the_probe_picks_30_and_nudges_by_5_percent_each_way():
    assert PICKS == 30
    assert FACTORS == (1.05, 0.95)


@pytest.mark.parametrize(
    ("strategy", "failed"),
    [(Clean(), 0), (ExitPeek(), 30), (Peek(), 30), (WholeMean(), 27)],
    ids=["clean", "exit_peek", "peek", "whole_mean"],
)
def test_the_tables_counts(strategy, failed):
    report = nudge_probe(strategy, {}, frame(), seed=NUDGE_SEED)
    assert len(report.picks) == 30
    assert report.failed_picks == failed
    assert report.passed is (failed == 0)


def test_every_nudged_bar_is_an_entry_bar_plus_one():
    f = frame()
    report = nudge_probe(Peek(), {}, f, seed=NUDGE_SEED)
    entries = entry_bars(Peek(), f)
    assert set(report.picks) <= entries
    assert report.nudged == tuple(p + 1 for p in report.picks)


def test_same_seed_same_picks_other_seed_other_picks():
    f = frame()
    a = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    b = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    c = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED + 1)
    assert a.picks == b.picks
    assert a.picks != c.picks
    assert (a.seed, c.seed) == (NUDGE_SEED, NUDGE_SEED + 1)


def test_picks_are_with_replacement_so_few_entries_still_get_30():
    f = frame(500)
    entries = entry_bars(Clean(), f)
    assert len(entries) < 30
    report = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    assert len(report.picks) == 30
    assert set(report.picks) <= entries
    assert len(set(report.picks)) < 30


def test_a_failure_names_the_entry_the_nudged_bar_and_the_column():
    report = nudge_probe(Peek(), {}, frame(), seed=NUDGE_SEED)
    first = report.failures[0]
    assert first.nudged == first.entry + 1
    assert first.factor in FACTORS
    assert first.column == "long_entries"
    assert first.changed_at <= first.entry


def test_the_probe_changes_nothing_in_the_frame_it_was_given():
    f = frame()
    before = f.bars.copy()
    nudge_probe(Peek(), {}, f, seed=NUDGE_SEED)
    assert f.bars.equals(before)


def test_the_report_records_the_frame():
    f = frame()
    report = nudge_probe(Clean(), {}, f, seed=NUDGE_SEED)
    assert (report.snapshot_hash, report.window) == (f.snapshot_hash, f.window)

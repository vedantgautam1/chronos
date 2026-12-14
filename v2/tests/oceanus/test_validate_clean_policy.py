"""B13's own known answers: cleaning never invents a bar, never fills, reports
every drop, flags outliers instead of removing them, and is deterministic.

Each test below is one bullet of the spec's "Known answers and checks"
(``docs/v2/build/specs/B13-data-validate-clean.md``), named after it. The
last group crosses the join between ``validate`` (which gathers the
problems) and ``clean`` (which acts on that report), because the report is
what ``clean`` is handed and a defect in that hand-over is invisible to
tests of either side alone.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest
from corrupted_fixture import make_corrupted_frame
from test_oceanus_store import KEY, make_bars

import chronos2.oceanus
from chronos2.core.timeutil import HalfOpen
from chronos2.oceanus.clean import DROP_REASONS, CleaningPolicy, clean
from chronos2.oceanus.store import snapshot_hash
from chronos2.oceanus.validate import validate

START = datetime(2026, 1, 1, tzinfo=UTC)
HOUR = timedelta(hours=1)


def at(hour: int) -> pd.Timestamp:
    return pd.Timestamp(START + hour * HOUR)


# ----------------------------------------------------------------- fixtures


def gap_frame() -> pd.DataFrame:
    """24 hourly bars with hours 6, 7 and 8 missing: one 3-bar gap."""
    bars = make_bars(24)
    return pd.concat([bars.iloc[:6], bars.iloc[9:]]).reset_index(drop=True)


def outlier_frame() -> pd.DataFrame:
    """Flat bars at 100 except hour 5, whose close is 140: 40% away from the
    close of both its neighbours (140/100 - 1 = 0.40 either side)."""
    bars = make_bars(10)
    bars[["open", "high", "low", "close"]] = [100.0, 101.0, 99.0, 100.0]
    bars.loc[5, ["close", "high"]] = [140.0, 141.0]
    return bars


def corrupted_utc_frame() -> pd.DataFrame:
    """v1's corrupted fixture with its one naive timestamp given back its
    zone, so every remaining plant is there and the output can be hashed
    (``snapshot_hash`` refuses a column that is not tz-aware UTC)."""
    frame = make_corrupted_frame()
    frame["open_time"] = [
        t if t.tzinfo is not None else t.tz_localize("UTC") for t in frame["open_time"]
    ]
    frame["open_time"] = pd.to_datetime(frame["open_time"], utc=True)
    return frame


FIXTURES = {
    "clean_bars": lambda: make_bars(24),
    "gap": gap_frame,
    "outlier": outlier_frame,
    "corrupted": make_corrupted_frame,
    "corrupted_utc": corrupted_utc_frame,
}
POLICIES = {
    "default": CleaningPolicy(),
    "drop_outliers": CleaningPolicy(drop_outliers=True),
    "flag_only": CleaningPolicy(drop_broken_rows=False),
}
HASHABLE = ("clean_bars", "gap", "outlier", "corrupted_utc")


def run(frame: pd.DataFrame, policy: CleaningPolicy | None = None):
    return clean(frame, validate(frame, KEY), policy or CleaningPolicy())


def stamps(frame: pd.DataFrame) -> list:
    return list(frame["open_time"])


# ------------------------------------------------------ never interpolates


def test_a_three_bar_gap_stays_three_bars_missing_and_is_one_range():
    frame = gap_frame()
    result = run(frame)

    assert stamps(result.frame) == stamps(frame)  # the same 3 bars missing
    assert [(g.start, g.end) for g in result.gaps] == [(at(6), at(9))]
    (gap,) = result.gaps
    assert isinstance(gap, HalfOpen)
    assert not any(gap.contains(t) for t in result.frame["open_time"])


@pytest.mark.parametrize("policy", POLICIES, ids=list(POLICIES))
@pytest.mark.parametrize("fixture", FIXTURES, ids=list(FIXTURES))
def test_output_timestamps_are_a_subset_of_the_input_for_every_fixture(fixture, policy):
    frame = FIXTURES[fixture]()
    result = run(frame, POLICIES[policy])
    assert set(stamps(result.frame)) <= set(stamps(frame))
    assert len(result.frame) <= len(frame)


def test_gaps_list_every_hole_left_in_the_output_as_half_open_utc_ranges():
    # The corrupted fixture: hour 5 was missing to begin with; hours 10 and 12
    # are impossible rows the default policy drops. The duplicate of hour 8
    # leaves no hole, because its first copy is kept.
    result = run(make_corrupted_frame())
    assert [(g.start, g.end) for g in result.gaps] == [
        (at(5), at(6)),
        (at(10), at(11)),
        (at(12), at(13)),
    ]
    for gap in result.gaps:
        assert gap.start.tzinfo is not None and gap.start.utcoffset() == timedelta(0)


def test_no_gaps_on_a_complete_frame():
    assert run(make_bars(24)).gaps == []


# ------------------------------------------------------------- never fills


def test_fill_gaps_true_raises():
    frame = gap_frame()
    with pytest.raises(ValueError, match="fabricates"):
        clean(frame, validate(frame, KEY), CleaningPolicy(fill_gaps=True))


BANNED = ("ffill", "bfill", "fillna", "interpolate")


def banned_words_in(text: str) -> list[str]:
    return [word for word in BANNED if re.search(re.escape(word), text)]


def test_oceanus_source_never_mentions_a_fill_method():
    folder = Path(chronos2.oceanus.__file__).parent
    sources = sorted(folder.rglob("*.py"))
    names = {path.name for path in sources}
    assert {"validate.py", "clean.py", "store.py", "schema.py"} <= names
    found = {
        str(path.relative_to(folder)): hits
        for path in sources
        if (hits := banned_words_in(path.read_text(encoding="utf-8")))
    }
    assert found == {}


@pytest.mark.parametrize(
    "line", ["df.ffill()", "x.bfill(limit=1)", "s.fillna(0)", "s.interpolate()"]
)
def test_the_fill_scan_can_fail(line):
    assert banned_words_in(line)


# -------------------------------------------------------- reports every drop


@pytest.mark.parametrize("policy", POLICIES, ids=list(POLICIES))
def test_every_row_of_the_corrupted_fixture_is_kept_or_reported_dropped(policy):
    frame = make_corrupted_frame()
    result = run(frame, POLICIES[policy])
    assert len(result.dropped) + len(result.frame) == len(frame)
    for drop in result.dropped:
        assert drop.reason in DROP_REASONS


def test_the_default_policy_drops_exactly_the_planted_garbage():
    result = run(make_corrupted_frame())
    assert sorted((d.at, d.reason) for d in result.dropped) == [
        (at(8), "duplicate"),
        (at(10), "impossible"),
        (at(12), "impossible"),
    ]


def test_drop_reasons_are_the_documented_three():
    assert set(DROP_REASONS) == {"duplicate", "impossible", "outlier"}


# ----------------------------------------- outliers flagged, not removed


def test_a_bar_forty_percent_from_both_neighbours_stays_with_a_flag():
    frame = outlier_frame()
    result = run(frame)

    assert at(5) in set(result.frame["open_time"])
    assert float(result.frame.loc[result.frame["open_time"] == at(5), "close"].iloc[0]) == 140.0
    assert len(result.frame) == len(frame)
    assert result.dropped == []
    assert (at(5), "outlier") in {(f.at, f.kind) for f in result.flagged}


def test_every_flag_points_at_a_bar_that_is_in_the_output():
    for policy in POLICIES.values():
        result = run(make_corrupted_frame(), policy)
        kept = {
            t if t.tzinfo is not None else t.tz_localize("UTC") for t in result.frame["open_time"]
        }
        assert {f.at for f in result.flagged} <= kept


# ------------------------------------------------------------- deterministic


@pytest.mark.parametrize("fixture", FIXTURES, ids=list(FIXTURES))
def test_cleaning_twice_gives_the_same_frame_and_record(fixture):
    first, second = run(FIXTURES[fixture]()), run(FIXTURES[fixture]())
    pd.testing.assert_frame_equal(first.frame, second.frame)
    assert first.actions == second.actions
    assert first.dropped == second.dropped
    assert first.flagged == second.flagged
    assert [(g.start, g.end) for g in first.gaps] == [(g.start, g.end) for g in second.gaps]


@pytest.mark.parametrize("fixture", HASHABLE)
def test_cleaning_twice_gives_the_same_snapshot_hash(fixture):
    first, second = run(FIXTURES[fixture]()), run(FIXTURES[fixture]())
    assert snapshot_hash(first.frame) == snapshot_hash(second.frame)


def test_cleaning_a_cleaned_frame_changes_nothing_more():
    once = run(corrupted_utc_frame())
    twice = run(once.frame)
    pd.testing.assert_frame_equal(once.frame, twice.frame)
    assert snapshot_hash(once.frame) == snapshot_hash(twice.frame)
    assert twice.dropped == []


# ------------------------------------------ the join: validate -> clean


def test_a_report_of_another_frame_is_refused():
    frame = make_corrupted_frame()
    other = validate(make_bars(10), KEY)
    with pytest.raises(ValueError, match="does not describe this frame"):
        clean(frame, other)


def test_issues_carry_the_row_and_time_they_were_found_at():
    report = validate(make_corrupted_frame(), KEY)
    outliers = [i for i in report.issues if i.kind == "outlier"]
    assert at(18) in {i.at for i in outliers}
    frame = make_corrupted_frame()
    for issue in outliers:
        assert frame["open_time"].iloc[issue.row] == issue.at


def test_flags_from_the_report_land_on_the_right_bar_after_sorting_and_drops():
    # In the input, hour 18 sits at row 18 (one row lost to the gap, one
    # gained by the duplicate). The output is sorted and three rows shorter,
    # so the flag only lands on 18:00 if clean maps the report's rows through
    # the sort and the drops rather than reusing their positions.
    frame = make_corrupted_frame()
    report = validate(frame, KEY)
    result = clean(frame, report)
    flags = {(f.at, f.kind) for f in result.flagged}
    assert (at(18), "outlier") in flags
    assert (at(19), "outlier") in flags  # v1's rule: the fall back is >25% too
    assert all(f.kind != "outlier" or f.at in (at(18), at(19)) for f in result.flagged)
    assert (at(20), "naive_timestamp") in flags

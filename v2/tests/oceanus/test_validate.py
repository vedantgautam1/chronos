"""Phase 4 tests: validate() catches every planted problem and fixes nothing.

Ported from v1 ``tests/oceanus/test_validate.py`` by B13. Two kinds of
change and no others, so each assertion below is v1's:

* imports (v2 module paths; v1's unused ``datetime``/``pytest`` imports
  dropped, which the linter requires);
* the call sites: v1 called ``validate(frame, Timeframe.H1)``; B13's spec
  gives ``validate(frame, key)``, so each call passes ``KEY``, the v2
  identity of the same hourly series (the B12 store tests' ``KEY``).
"""

import pandas as pd
from chronos2.oceanus.validate import validate
from corrupted_fixture import PLANTED, make_corrupted_frame
from test_oceanus_store import KEY, make_bars

from chronos2.oceanus.schema import BAR_COLUMNS


def test_clean_data_gets_a_clean_report():
    report = validate(make_bars(48), KEY)
    assert report.ok
    assert report.n_bars == 48
    assert "no problems found" in report.summary()


def test_every_planted_problem_is_caught():
    report = validate(make_corrupted_frame(), KEY)
    assert not report.ok
    for kind, description in PLANTED.items():
        assert kind in report.kinds(), f"validate() missed the planted {kind} ({description})"


def test_validate_does_not_modify_its_input():
    frame = make_corrupted_frame()
    before = frame.copy(deep=True)
    validate(frame, KEY)
    pd.testing.assert_frame_equal(frame, before)


def test_gap_reports_how_many_bars_are_missing():
    bars = make_bars(24)
    with_gap = pd.concat([bars.iloc[:6], bars.iloc[9:]])  # hours 6,7,8 removed
    report = validate(with_gap, KEY)
    gap_messages = [i.message for i in report.issues if i.kind == "gap"]
    assert len(gap_messages) == 1
    assert "3 bar(s) missing" in gap_messages[0]


def test_outlier_threshold_is_respected():
    bars = make_bars(10, base_price=100.0)
    bars.loc[5, "close"] = bars.loc[4, "close"] * 1.10  # +10% move
    bars.loc[5, "high"] = bars.loc[5, "close"] + 1

    default = validate(bars, KEY)  # threshold 25%
    assert "outlier" not in default.kinds()

    strict = validate(bars, KEY, outlier_threshold=0.05)  # 5%
    assert "outlier" in strict.kinds()


def test_report_reads_like_english():
    report = validate(make_corrupted_frame(), KEY)
    text = report.summary()
    assert "problem(s) found" in text
    assert "missing between" in text  # gap location
    assert "already appeared" in text  # duplicate location


def test_empty_frame_is_ok():
    empty = pd.DataFrame(columns=BAR_COLUMNS)
    report = validate(empty, KEY)
    assert report.ok and report.n_bars == 0

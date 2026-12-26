"""B18: sibling hypotheses, lineages and the union N, against a real store.

The spec's known answers (``specs/B18-fragmentation-warning.md``), every one
run through Mnemosyne: hypotheses and trials are written to a throwaway
Postgres copy, and ``siblings`` / ``lineage`` / ``union_n`` /
``fragmentation_warning`` read them back. The last group crosses the join from
the store to the warning's DSR numbers, which is where a collector defect
would hide.

Hypotheses are registered by the same insert ``register_hypothesis`` uses
(row hash and journal line included), with a chosen ``registered_at``:
``register_hypothesis`` stamps "now", and the 90-day window needs dates apart.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chronos2.core.protected import load_validation
from chronos2.mnemosyne import ids, ontology
from chronos2.mnemosyne.audit import audit
from chronos2.mnemosyne.lineage import UnorderedAxis, lineage, siblings, union_n
from chronos2.moirai.fragmentation import (
    NO_SIBLINGS,
    fragmentation_warning,
    report_line,
)
from chronos2.stats.core import dsr

T0 = datetime(2026, 1, 1, tzinfo=UTC)
DAY = timedelta(days=1)
CLASS = "ma_crossover"
COORDINATE = {"git_commit": "0" * 40, "lock_hash": "a" * 64, "engine": "none"}
WINDOW = (datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 7, 1, tzinfo=UTC))

# The spec's v1 case: A fast {5..50} x slow {60..195}; B fast {10..55} x slow {65..200}.
A_GRID = {"fast": list(range(5, 55, 5)), "slow": list(range(60, 200, 5))}
B_GRID = {"fast": list(range(10, 60, 5)), "slow": list(range(65, 205, 5))}


def register(conn, label, grid, *, at, strategy_class=CLASS):
    """A hypothesis registered at ``at``; returns its id."""
    statement = f"Hypothesis {label}: a moving-average cross earns more than its costs."
    row = {
        "hypothesis_id": ids.hypothesis_id(
            statement=statement, prediction="p", strategy_class=strategy_class, grid=grid
        ),
        "statement": statement,
        "prediction": "p",
        "strategy_class": strategy_class,
        "grid": ontology._stored(grid),
        "registered_at": at,
    }
    with conn.transaction():
        ontology._insert(conn, "hypothesis", row, ("grid",))
    return row["hypothesis_id"]


def search(conn, hypothesis_id, seeds, *, kind="SEARCH", strategy_class=CLASS):
    """One trial per seed under the hypothesis; same seed = same try."""
    for seed in seeds:
        ontology.start_trial(
            conn,
            hypothesis_id=hypothesis_id,
            kind=kind,
            strategy_class=strategy_class,
            params={"fast": 10, "slow": 65},
            dataset_hash="d" * 64,
            window=WINDOW,
            cost_config_hash="c" * 64,
            seed=seed,
            code_coordinate=COORDINATE,
        )


def v1_case(app):
    a = register(app, "A", A_GRID, at=T0)
    b = register(app, "B", B_GRID, at=T0 + DAY)
    search(app, a, [0, 1])
    search(app, b, [100, 101, 102])
    return a, b


# ------------------------------------------------------------ the protected value


def test_the_window_is_read_from_the_protected_file():
    """Halt condition: the protected file must hold fragmentation_window_days: 90."""
    assert load_validation().fragmentation_window_days == 90


# ------------------------------------------------------------ v1's case


def test_v1_case_siblings_axes_and_union_n(app):
    a, b = v1_case(app)
    assert siblings(app, a) == [b]
    assert siblings(app, b) == [a]
    assert lineage(app, a) == {a, b}
    assert union_n(app, a) == 5
    warning = fragmentation_warning(app, a, 0.05, 1000, 0.0004)
    assert warning.sibling_ids == [b]
    assert warning.shared_axes == ["fast", "slow"]
    assert warning.union_n == 5
    assert audit(app) == []  # the test's own inserts are well-formed store rows


def test_v1_case_dsr_at_own_and_union_n(app):
    """Crosses the join: the store's counts feed B06's dsr, at N = 2 and N = 5."""
    a, _ = v1_case(app)
    warning = fragmentation_warning(app, a, 0.05, 1000, 0.0004)
    assert warning.own_n == 2
    assert warning.union_n == 5
    assert warning.dsr_at_own_n == pytest.approx(dsr(0.05, 1000, 0.0004, 2), abs=1e-12, rel=0)
    assert warning.dsr_at_union_n == pytest.approx(dsr(0.05, 1000, 0.0004, 5), abs=1e-12, rel=0)
    assert warning.dsr_at_union_n < warning.dsr_at_own_n


def test_verification_trials_do_not_count(app):
    a, _ = v1_case(app)
    search(app, a, [7, 8], kind="VERIFICATION")
    assert union_n(app, a) == 5


# ------------------------------------------------------------ not siblings


def test_c_other_strategy_class_is_not_a_sibling(app):
    a = register(app, "A", A_GRID, at=T0)
    c = register(app, "C", B_GRID, at=T0 + DAY, strategy_class="breakout")
    assert siblings(app, a) == []
    assert siblings(app, c) == []


def test_d_no_overlap_on_one_axis_is_not_a_sibling(app):
    a = register(app, "A", A_GRID, at=T0)
    d = register(app, "D", {"fast": list(range(100, 155, 5)), "slow": B_GRID["slow"]}, at=T0 + DAY)
    assert siblings(app, a) == []
    assert siblings(app, d) == []


def test_e_different_axis_set_is_not_a_sibling(app):
    a = register(app, "A", A_GRID, at=T0)
    e = register(app, "E", {**B_GRID, "stop": [1, 2, 3]}, at=T0 + DAY)
    assert siblings(app, a) == []
    assert siblings(app, e) == []


def test_f_registered_91_days_later_is_not_a_sibling(app):
    a = register(app, "A", A_GRID, at=T0)
    f = register(app, "F", B_GRID, at=T0 + 91 * DAY)
    assert siblings(app, a) == []
    assert siblings(app, f) == []


def test_f_registered_90_days_later_is_a_sibling(app):
    a = register(app, "A", A_GRID, at=T0)
    f = register(app, "F", B_GRID, at=T0 + 90 * DAY)
    assert siblings(app, a) == [f]
    assert siblings(app, f) == [a]


# ------------------------------------------------------------ a chain


def test_a_chain_is_reported_not_merged(app):
    """A-B siblings, B-G siblings, A-G not (fast {55..100} misses A's {5..50})."""
    a, b = v1_case(app)
    g = register(app, "G", {"fast": list(range(55, 105, 5)), "slow": B_GRID["slow"]},
                 at=T0 + 2 * DAY)
    search(app, g, [200, 201, 202, 203])
    assert siblings(app, a) == [b]
    assert siblings(app, b) == sorted([a, g])
    assert lineage(app, a) == {a, b}
    assert union_n(app, a) == 5  # A's 2 and B's 3; G's 4 are not counted
    warning = fragmentation_warning(app, a, 0.05, 1000, 0.0004)
    assert warning.chained == [g]
    assert warning.union_n == 5
    assert warning.sibling_ids == [b]


# ------------------------------------------------------------ no double counting


def test_the_same_try_under_two_hypotheses_counts_once(app):
    a = register(app, "A", A_GRID, at=T0)
    b = register(app, "B", B_GRID, at=T0 + DAY)
    search(app, a, [0, 1])
    search(app, b, [0, 101, 102])  # seed 0: the same try as one of A's
    tried = {t.trial_id for h in (a, b) for t in ontology.trials_for(app, h)}
    keys = {t.trial_key for h in (a, b) for t in ontology.trials_for(app, h)}
    assert (len(tried), len(keys)) == (5, 4)
    assert union_n(app, a) == 4
    assert union_n(app, b) == 4


# ------------------------------------------------------------ no siblings


def test_a_lone_hypothesis_has_no_warning(app):
    a = register(app, "A", A_GRID, at=T0)
    search(app, a, [0, 1])
    assert siblings(app, a) == []
    assert lineage(app, a) == {a}
    assert union_n(app, a) == 2
    warning = fragmentation_warning(app, a, 0.05, 1000, 0.0004)
    assert warning is None
    assert report_line(warning) == "no siblings found"
    assert NO_SIBLINGS == "no siblings found"


# ------------------------------------------------------------ the overlap rule's edges


def test_float_values_compare_as_numbers_not_as_stored_text(app):
    """Floats come back from the store as text ("9.5"); compared as text, 9.5 > 11.0."""
    a = register(app, "A", {"k": [9.5, 11.0]}, at=T0)
    b = register(app, "B", {"k": [10.0, 12.0]}, at=T0 + DAY)
    assert siblings(app, a) == [b]


# Amended rule 3 (the founder's answer (a) to B18's halt): a word-valued axis
# overlaps when the two hypotheses share at least one value on it.


def test_a_word_axis_sharing_a_value_overlaps(app):
    a = register(app, "A", {"mode": ["fast", "slow"]}, at=T0)
    b = register(app, "B", {"mode": ["slow"]}, at=T0 + DAY)
    assert siblings(app, a) == [b]
    assert siblings(app, b) == [a]


def test_a_word_axis_sharing_no_value_does_not_overlap(app):
    a = register(app, "A", {"mode": ["fast"]}, at=T0)
    register(app, "B", {"mode": ["slow"]}, at=T0 + DAY)
    assert siblings(app, a) == []


def test_words_are_not_compared_as_a_text_range(app):
    """Text order would put "b" inside "a".."c"; sharing a value says no."""
    a = register(app, "A", {"mode": ["a", "c"]}, at=T0)
    register(app, "B", {"mode": ["b"]}, at=T0 + DAY)
    assert siblings(app, a) == []


def test_a_word_that_looks_like_a_python_number_is_a_word(app):
    """Decimal reads "1_000" and "NaN"; the store never writes a number that way."""
    a = register(app, "A", {"mode": ["1_000", "NaN"]}, at=T0)
    b = register(app, "B", {"mode": ["NaN", "auto"]}, at=T0 + DAY)
    c = register(app, "C", {"mode": ["1_000"]}, at=T0 + DAY)
    register(app, "D", {"mode": ["Infinity"]}, at=T0 + DAY)
    assert siblings(app, a) == sorted([b, c])


def test_number_and_word_axes_in_one_grid(app):
    a = register(app, "A", {"fast": [5, 10], "mode": ["fast", "slow"]}, at=T0)
    b = register(app, "B", {"fast": [10, 20], "mode": ["slow", "turbo"]}, at=T0 + DAY)
    register(app, "C", {"fast": [10, 20], "mode": ["turbo"]}, at=T0 + DAY)
    register(app, "D", {"fast": [11, 20], "mode": ["slow"]}, at=T0 + DAY)
    assert siblings(app, a) == [b]


def test_a_word_axis_reaches_the_warning(app):
    """The join: word-axis siblings feed union_n and the warning's DSR."""
    a = register(app, "A", {"fast": [5, 10], "mode": ["fast", "slow"]}, at=T0)
    b = register(app, "B", {"fast": [10, 20], "mode": ["slow"]}, at=T0 + DAY)
    search(app, a, [0, 1])
    search(app, b, [100, 101, 102])
    assert union_n(app, a) == 5
    warning = fragmentation_warning(app, a, 0.05, 1000, 0.0004)
    assert warning.sibling_ids == [b]
    assert warning.shared_axes == ["fast", "mode"]
    assert warning.union_n == 5
    assert warning.dsr_at_union_n == pytest.approx(dsr(0.05, 1000, 0.0004, 5), abs=1e-12, rel=0)


# Neither numbers nor words: the amended rule doesn't cover them, so refused.


def test_an_axis_mixing_numbers_and_words_is_refused(app):
    a = register(app, "A", {"stop": [1, "auto"]}, at=T0)
    register(app, "B", {"stop": [1, 2]}, at=T0 + DAY)
    with pytest.raises(UnorderedAxis):
        siblings(app, a)


def test_an_axis_of_numbers_against_an_axis_of_words_is_refused(app):
    a = register(app, "A", {"stop": [1, 2]}, at=T0)
    register(app, "B", {"stop": ["tight", "wide"]}, at=T0 + DAY)
    with pytest.raises(UnorderedAxis):
        siblings(app, a)


def test_a_true_false_axis_is_refused(app):
    a = register(app, "A", {"trail": [True, False]}, at=T0)
    register(app, "B", {"trail": [True]}, at=T0 + DAY)
    with pytest.raises(UnorderedAxis):
        siblings(app, a)


def test_a_hypothesis_without_a_grid_has_no_siblings(app):
    a = register(app, "A", None, at=T0)
    register(app, "B", None, at=T0 + DAY)
    assert siblings(app, a) == []


def test_an_unknown_hypothesis_is_refused(app):
    with pytest.raises(ontology.UnknownHypothesis):
        siblings(app, "no-such-hypothesis")

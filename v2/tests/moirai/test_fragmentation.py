"""B18: the search-fragmentation warning's arithmetic, without a store.

``build_warning`` is the pure half of ``fragmentation_warning``: given the
sibling ids and the two counts, it computes DSR at each N with B06's ``dsr``.
The store-backed half, and the join between them, are tested in
``tests/mnemosyne/test_lineage.py``.
"""

from __future__ import annotations

import pytest

from chronos2.moirai.fragmentation import (
    NO_SIBLINGS,
    FragmentationWarning,
    Warning,
    build_warning,
    report_line,
)
from chronos2.stats.core import dsr

SR, T, V = 0.05, 1000, 0.0004


def v1_case(**changes):
    args = {
        "sibling_ids": ["B"],
        "shared_axes": ["slow", "fast"],
        "chained": [],
        "own_n": 2,
        "union_n": 5,
    }
    args.update(changes)
    return build_warning("A", SR, T, V, **args)


def test_dsr_at_own_n_and_at_union_n_are_b06s_dsr():
    w = v1_case()
    assert w.dsr_at_own_n == pytest.approx(dsr(SR, T, V, 2), abs=1e-12, rel=0)
    assert w.dsr_at_union_n == pytest.approx(dsr(SR, T, V, 5), abs=1e-12, rel=0)
    assert w.dsr_at_union_n < w.dsr_at_own_n


def test_skew_and_kurtosis_reach_dsr():
    w = build_warning("A", SR, T, V, -0.5, 6.0, sibling_ids=["B"], shared_axes=["fast"],
                      chained=[], own_n=2, union_n=5)
    assert w.dsr_at_own_n == pytest.approx(dsr(SR, T, V, 2, -0.5, 6.0), abs=1e-12, rel=0)
    assert w.dsr_at_union_n == pytest.approx(dsr(SR, T, V, 5, -0.5, 6.0), abs=1e-12, rel=0)
    assert w.dsr_at_own_n != pytest.approx(dsr(SR, T, V, 2), abs=1e-6)


def test_ids_and_axes_come_back_sorted():
    w = v1_case(sibling_ids=["C", "B"], chained=["Z", "G"])
    assert w.sibling_ids == ["B", "C"]
    assert w.shared_axes == ["fast", "slow"]
    assert w.chained == ["G", "Z"]
    assert (w.hypothesis_id, w.own_n, w.union_n) == ("A", 2, 5)


def test_no_siblings_is_no_warning():
    assert v1_case(sibling_ids=[]) is None
    assert report_line(None) == "no siblings found"
    assert NO_SIBLINGS == "no siblings found"


def test_a_hypothesis_with_no_search_trials_deflates_at_n_1():
    """N = 0 has no expected maximum; it is deflated at N = 1, as v1 floored it."""
    w = v1_case(own_n=0, union_n=3)
    assert w.own_n == 0
    assert w.dsr_at_own_n == pytest.approx(dsr(SR, T, V, 1), abs=1e-12, rel=0)


def test_the_report_line_names_siblings_counts_and_the_chain():
    line = report_line(v1_case(chained=["G"]))
    assert line != NO_SIBLINGS
    for part in ("B", "fast, slow", "union N 5", "own N 2", "G"):
        assert part in line


def test_the_spec_name_warning_is_the_class():
    assert Warning is FragmentationWarning
    assert isinstance(v1_case(), Warning)

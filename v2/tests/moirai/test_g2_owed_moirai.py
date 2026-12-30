"""B22B: the `moirai` survivors G2's sabotage run marked "test owed" (10 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Every test fails with its
rows' change applied and passes on the real code (the row-by-row proof is in
``docs/v2/build/sabotage/G2-owed-closed.md``).
"""

from __future__ import annotations

import pytest

from chronos2.moirai.fragmentation import build_warning
from chronos2.moirai.legacy_grid import GridUnparseable, parse_legacy_grid
from chronos2.stats.core import dsr

SR, T, V = 0.1, 500, 0.002


def _warning(union_n):
    return build_warning("A", SR, T, V, sibling_ids=["B"], shared_axes=["fast"], chained=[],
                         own_n=4, union_n=union_n)


@pytest.mark.parametrize("union_n", [0, 1])
def test_a_lineage_count_of_zero_or_one_is_deflated_at_n_one(union_n):
    """Closes `fragmentation.py:71`, increment: `1` -> `2` and negate: `1` -> `-1`
    (`max(union_n, 1)`, the combined-N DSR).

    N = 0 has no expected maximum, so 0 is deflated at N = 1 (the module's
    rule), and 1 is 1. At N = 1 the expected best Sharpe is floored at zero; at
    N = 2 it is not, so the two values differ."""
    assert _warning(union_n).dsr_at_union_n == float(dsr(SR, T, V, 1))
    assert float(dsr(SR, T, V, 1)) != float(dsr(SR, T, V, 2))


@pytest.mark.parametrize("description", ["", "   ", None])
def test_an_empty_or_absent_description_is_refused(description):
    """Closes `legacy_grid.py:29`, Or: `not description or not str(description).strip()` -> `... and ...`,
    and `legacy_grid.py:30`, remove raise: `raise GridUnparseable("empty or absent grid description")`."""
    with pytest.raises(GridUnparseable, match="empty or absent grid description"):
        parse_legacy_grid(description)


def test_an_empty_segment_is_refused():
    """Closes `legacy_grid.py:35`, remove raise:
    `raise GridUnparseable(f"empty grid segment in {description!r}")`.
    ``"a in [1] x  x b in [2]"`` splits on " x " into "a in [1]", "" and "b in [2]"."""
    with pytest.raises(GridUnparseable, match="empty grid segment in"):
        parse_legacy_grid("a in [1] x  x b in [2]")


def test_a_segment_without_in_is_refused():
    """Closes `legacy_grid.py:37`, Or: `not sep or not name.strip()` -> `... and ...`,
    and `legacy_grid.py:38`, remove raise:
    `raise GridUnparseable(f"segment is not '<axis> in <spec>': {token!r}")`."""
    with pytest.raises(GridUnparseable, match="segment is not '<axis> in <spec>': 'fast \\[1\\]'"):
        parse_legacy_grid("fast [1]")


def test_a_list_missing_its_closing_bracket_is_refused():
    """Closes `legacy_grid.py:57`, And: `spec.startswith("[") and spec.endswith("]")` -> `... or ...`."""
    with pytest.raises(GridUnparseable, match="unrecognized axis spec '\\[1, 2'"):
        parse_legacy_grid("fast in [1, 2")


def test_an_empty_list_is_refused():
    """Closes `legacy_grid.py:60`, remove raise: `raise GridUnparseable(f"empty value list {spec!r}")`."""
    with pytest.raises(GridUnparseable, match="empty value list '\\[\\]'"):
        parse_legacy_grid("fast in []")


def test_a_list_with_a_word_in_it_is_refused():
    """Closes `legacy_grid.py:64`, remove raise:
    `raise GridUnparseable(f"non-integer value in list {spec!r}") from exc`."""
    with pytest.raises(GridUnparseable, match="non-integer value in list '\\[1, b\\]'"):
        parse_legacy_grid("fast in [1, b]")

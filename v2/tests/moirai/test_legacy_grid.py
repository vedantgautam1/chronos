"""B18: the legacy grid parser, ported from v1 with v1's strictness.

v1's ``parse_grid_geometry`` (``src/chronos/moirai/stages/eligibility.py``,
branch ``v1-final``) read old ``param_grid_description`` strings. v2 grids are
structured data (B10); this parser is only for reading old descriptions, and
anything it can't parse raises -- it never guesses.
"""

from __future__ import annotations

import pytest

from chronos2.moirai.legacy_grid import GridUnparseable, parse_legacy_grid


def test_the_spec_case():
    assert parse_legacy_grid("fast in range(5,55,5) x slow in range(60,200,5)") == {
        "fast": [5, 10, 15, 20, 25, 30, 35, 40, 45, 50],
        "slow": list(range(60, 200, 5)),
    }
    assert parse_legacy_grid("fast in range(5,55,5) x slow in range(60,200,5)")["slow"][-1] == 195


def test_an_axis_named_max_x_is_not_split_on_its_x():
    assert parse_legacy_grid("max_x in range(1,4) x slow in [3, 1, 2]") == {
        "max_x": [1, 2, 3],
        "slow": [1, 2, 3],
    }


def test_dotted_range_raises():
    with pytest.raises(GridUnparseable):
        parse_legacy_grid("fast in 5..50")


@pytest.mark.parametrize(
    "description",
    [
        "fast in wibblewobble",  # v1 test_grid_unparseable_fails_without_guessing
        "",
        "   ",
        None,
        "fast range(5,55,5)",  # no " in "
        " in range(5,55,5)",  # no axis name
        "fast in range(5,55,5) x  x slow in [1]",  # an empty segment
        "fast in range(5,55,5) x fast in [1]",  # an axis given twice
        "fast in range(5,55,0)",  # step 0
        "fast in range(5,5)",  # an empty range
        "fast in []",  # an empty list
        "fast in [1, 2.5]",  # not an integer
        "fast in range(5.0,55,5)",  # not an integer
    ],
)
def test_anything_it_cannot_parse_raises(description):
    with pytest.raises(GridUnparseable):
        parse_legacy_grid(description)


def test_a_negative_step_and_a_default_step():
    assert parse_legacy_grid("a in range(10,0,-5) x b in range(1,3)") == {
        "a": [5, 10],
        "b": [1, 2],
    }


def test_it_is_a_value_error():
    assert issubclass(GridUnparseable, ValueError)

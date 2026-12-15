"""B06A: the oracle check reads B06's text-encoded floats as numbers.

``stats.json`` stores every float as its ``repr`` text, ``{"float": "..."}`` or
``{"float[]": [...]}``. ``compare_oracle_outputs.py`` compared those strings
character by character, so a last-bit difference between runners failed CI's
``v1-oracle`` job (PR #104, ``sample_skewness`` seed 1005, about 2e-17). They
must now be compared as numbers under B19's rule: rtol = atol = 1e-12.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

V2_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = V2_ROOT / "tools" / "v1_oracle" / "compare_oracle_outputs.py"
ORACLE = V2_ROOT / "tests" / "known_answers" / "v1_oracle"

_spec = importlib.util.spec_from_file_location("compare_oracle_outputs", SCRIPT)
cmp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmp)

SEEN_ON_104 = ("0.0077931068686586695", "0.007793106868658686")


def ok(old, new):
    cmp.compare_json("stats.json", old, new, ("stats.json",))


def differs(old, new):
    with pytest.raises(cmp.Differ) as caught:
        ok(old, new)
    return str(caught.value)


def test_the_104_value_passes_as_a_float():
    old, new = SEEN_ON_104
    ok({"float": old}, {"float": new})


def test_the_104_value_passes_inside_a_float_list():
    old, new = SEEN_ON_104
    ok({"float[]": ["1.5", old]}, {"float[]": ["1.5", new]})


def test_a_1e9_change_fails_and_names_the_path():
    old = 0.0077931068686586695
    text = differs({"x": {"float": repr(old)}}, {"x": {"float": repr(old * (1 + 1e-9))}})
    assert "x/float" in text


def test_a_1e9_change_in_one_list_element_fails():
    v = 2.5
    text = differs({"float[]": ["1.0", repr(v)]}, {"float[]": ["1.0", repr(v * (1 + 1e-9))]})
    assert "float[]/1" in text


def test_float_lists_of_different_lengths_fail():
    differs({"float[]": ["1.0", "2.0"]}, {"float[]": ["1.0"]})


def test_nan_equals_nan_and_inf_is_exact():
    ok({"float": "nan"}, {"float": "nan"})
    ok({"float[]": ["inf", "-inf"]}, {"float[]": ["inf", "-inf"]})
    differs({"float": "inf"}, {"float": "1e308"})
    differs({"float": "nan"}, {"float": "0.0"})


def test_unparseable_text_fails():
    differs({"float": "1.0"}, {"float": "one"})
    differs({"float": "abc"}, {"float": "abc"})


def test_integers_and_hashes_stay_exact():
    differs({"int": 41030}, {"int": 41031})
    differs({"int[]": [1, 2]}, {"int[]": [1, 3]})
    sha = {"array": {"shape": [3], "sha256": "a" * 64}}
    other = {"array": {"shape": [3], "sha256": "b" * 64}}
    differs(sha, other)


def test_other_strings_stay_exact():
    differs({"name": "1.0"}, {"name": "1.00"})


def _tree_with(tmp_path, name, value):
    """A copy of the committed oracle tree with one stats.json value replaced."""
    tree = tmp_path / name
    shutil.copytree(ORACLE, tree)
    path = tree / "stats.json"
    data = json.loads(path.read_text())
    row = data["cases"]["sample_skewness"][5]
    assert row["out"] == {"float": SEEN_ON_104[0]}, "the committed oracle changed"
    row["out"] = {"float": value}
    path.write_text(json.dumps(data))
    return tree


def test_the_whole_tree_with_the_104_value_agrees(tmp_path):
    assert cmp.main(["compare_oracle_outputs.py", str(ORACLE), str(_tree_with(tmp_path, "edited", SEEN_ON_104[1]))]) == 0


def test_the_whole_tree_with_a_1e9_change_differs(tmp_path):
    moved = repr(float(SEEN_ON_104[0]) * (1 + 1e-9))
    assert cmp.main(["compare_oracle_outputs.py", str(ORACLE), str(_tree_with(tmp_path, "moved", moved))]) == 1


def test_the_committed_tree_agrees_with_itself():
    assert cmp.main(["compare_oracle_outputs.py", str(ORACLE), str(ORACLE)]) == 0


def test_realized_sharpe_text_keeps_its_absolute_rule():
    # 1e-11 apart on 100: inside rtol 1e-12 * 100, outside 1e-12 absolute.
    ok({"x": {"float": "100.0"}}, {"x": {"float": repr(100.0 + 1e-11)}})
    differs({"realized_sharpe": {"float": "100.0"}}, {"realized_sharpe": {"float": repr(100.0 + 1e-11)}})

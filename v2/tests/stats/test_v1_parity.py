"""v2's statistics reproduce v1's, function by function (B06, Deliver 4).

The oracle file ``v2/tests/known_answers/v1_oracle/stats.json`` holds v1's
answers for its 17 statistics functions, 50 seeds each, written by
``v2/tools/v1_oracle/dump_stats.py`` in the v1 environment (CI's ``v1-oracle``
job reruns that script and fails if the file differs). This file rebuilds each
call's arguments with the same drawing routine, ``stats_inputs.py``, checks
they are the arguments v1 was given, calls v2's port, and compares.

The rule, from the spec: every answer within a **relative tolerance of
1e-10**. The two environments use different numpy versions, so last-digit
differences are allowed and nothing larger. Applied to every number on its
own: ``|v2 - v1| <= 1e-10 * |v1|``, so a v1 answer of exactly 0 needs exactly
0. Integer answers (the bootstrap's indices) must be equal.

Nothing here imports v1. The only v1 in this file is the numbers in the JSON.
"""

import hashlib
import importlib.util
import json
import math
from functools import cache
from pathlib import Path

import numpy as np
import pytest

from chronos2.stats import core

V2_ROOT = Path(__file__).resolve().parents[2]
ORACLE = V2_ROOT / "tests" / "known_answers" / "v1_oracle" / "stats.json"
INPUTS = V2_ROOT / "tools" / "v1_oracle" / "stats_inputs.py"

RTOL = 1e-10
SEEDS = list(range(1000, 1050))


def _load_inputs_module():
    """``stats_inputs.py`` by its path. It sits beside the dump script, outside
    the ``chronos2`` package; loading it by path adds nothing to ``sys.path``."""
    spec = importlib.util.spec_from_file_location("v1_oracle_stats_inputs", INPUTS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stats_inputs = _load_inputs_module()


@cache
def oracle():
    return json.loads(ORACLE.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ compare


def close(v2, v1):
    """The spec's rule for one float: within 1e-10 of v1, relative to v1."""
    if math.isnan(v1) or math.isinf(v1):
        return math.isnan(v2) if math.isnan(v1) else v2 == v1
    return abs(v2 - v1) <= RTOL * abs(v1)


def mismatches(got, want):
    """Every way one v2 result differs from its recorded v1 result, as text.
    Empty means the result reproduces v1."""
    (kind, value), = want.items()
    if kind == "float":
        v1 = float(value)
        return [] if close(float(got), v1) else [f"{float(got)!r} vs v1 {value}"]
    if kind == "float[]":
        arr = np.asarray(got, dtype=np.float64)
        if arr.shape != (len(value),):
            return [f"shape {arr.shape} vs v1 ({len(value)},)"]
        bad = []
        for i, (g, w) in enumerate(zip(arr.tolist(), value, strict=True)):
            if not close(g, float(w)):
                bad.append(f"[{i}] {g!r} vs v1 {w}")
        return bad
    if kind == "int[]":
        arr = np.asarray(got)
        if not np.issubdtype(arr.dtype, np.integer):
            return [f"dtype {arr.dtype} where v1 returned integers"]
        if arr.tolist() != value:
            diff = [i for i, (g, w) in enumerate(zip(arr.tolist(), value)) if g != w]
            return [f"{len(diff)} of {len(value)} indices differ, first at {diff[:5]}"]
        return []
    return [f"unknown result kind {kind!r}"]


# ------------------------------------------------------------------ the file


def test_oracle_header_and_shape():
    data = oracle()
    header = data["header"]
    assert header["v1_commit"] == "6b2b62854ccfe0a93cd4782b1cf5b144473f2af4"
    assert header["v1_names"] == {"years_to_significance": "atropos_years"}
    assert header["numpy"] and header["scipy"]
    assert header["seeds"] == SEEDS
    assert list(data["cases"]) == list(stats_inputs.FUNCTIONS)
    assert len(data["cases"]) == 17
    for name, rows in data["cases"].items():
        assert [row["seed"] for row in rows] == SEEDS, name


# ------------------------------------------------------------------ parity


@pytest.mark.parametrize("name", stats_inputs.FUNCTIONS)
def test_v2_reproduces_v1(name):
    """One function, all 50 seeds: same arguments in, v1's answer out."""
    data = oracle()
    ranges = data["header"]["ranges"]
    fn = getattr(core, name)
    problems = []
    for row in data["cases"][name]:
        args, kwargs = stats_inputs.draw(name, row["seed"], ranges)
        # The join: these must be the very arguments v1 was given.
        assert [stats_inputs.encode_arg(a) for a in args] == row["args"], row["seed"]
        assert {
            k: stats_inputs.encode_arg(v) for k, v in kwargs.items()
        } == row["kwargs"], row["seed"]
        for text in mismatches(fn(*args, **kwargs), row["out"]):
            problems.append(f"seed {row['seed']}: {text}")
    assert not problems, f"{name}: {len(problems)} differences\n" + "\n".join(problems[:20])


# ------------------------------------------------------------------ the checker
# A comparison that cannot fail proves nothing. These feed it answers that are
# off by just more than the tolerance, and by just less.


def test_checker_rejects_a_float_off_by_more_than_the_tolerance():
    v1 = 0.123456789
    assert mismatches(v1 * (1 + 1.01e-10), {"float": repr(v1)})
    assert not mismatches(v1 * (1 + 0.99e-10), {"float": repr(v1)})


def test_checker_rejects_one_bad_element_and_a_wrong_length():
    want = {"float[]": ["1.0", "-2.5", "0.0"]}
    assert not mismatches(np.array([1.0, -2.5, 0.0]), want)
    assert mismatches(np.array([1.0, -2.5 * (1 + 2e-10), 0.0]), want)
    assert mismatches(np.array([1.0, -2.5, 1e-300]), want)  # v1 said exactly 0
    assert mismatches(np.array([1.0, -2.5]), want)


def test_checker_rejects_one_wrong_index():
    want = {"int[]": [3, 1, 4, 1, 5]}
    assert not mismatches(np.array([3, 1, 4, 1, 5]), want)
    assert mismatches(np.array([3, 1, 4, 1, 6]), want)
    assert mismatches(np.array([3.0, 1.0, 4.0, 1.0, 5.0]), want)


def test_recorded_arrays_are_checked_by_content():
    """The argument check is real: one changed element changes the hash."""
    x = np.linspace(0.0, 1.0, 1000)
    y = x.copy()
    y[500] = np.nextafter(y[500], 2.0)
    assert stats_inputs.encode_arg(x) != stats_inputs.encode_arg(y)
    digest = hashlib.sha256(np.ascontiguousarray(x, dtype="<f8").tobytes()).hexdigest()
    assert stats_inputs.encode_arg(x)["array"]["sha256"] == digest

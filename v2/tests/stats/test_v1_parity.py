"""v2's statistics reproduce v1's, function by function (B06, Deliver 4).

The oracle file ``v2/tests/known_answers/v1_oracle/stats.json`` holds v1's
answers for its 17 statistics functions, 50 seeds each, written by
``v2/tools/v1_oracle/dump_stats.py`` in the v1 environment (CI's ``v1-oracle``
job reruns that script and fails if the file differs). This file rebuilds each
call's arguments with the same drawing routine, ``stats_inputs.py``, checks
they are the arguments v1 was given, calls v2's port, and compares.

The rule, from the spec as amended on 15 Dec (PR #98). Non-floats are exact:
the bootstrap's integer indices are equal and integer-typed, every array has
v1's shape, and NaN and +-inf sit where v1's do. Every float element of a
call's result must satisfy

    |v2_i - v1_i| <= max(1e-10 * |v1_i|,  K * EPS * n * S)

with EPS = numpy's float64 epsilon, ``n`` the largest dimension of any array
argument of the call (1 if none), ``S`` the largest |v1| in that result, and
K = 4. The first term is the spec's original rule; it binds for single
numbers, so a v1 answer of exactly 0 still needs exactly 0. The second is the
bound on a difference in summation order: numpy hands dot products to a
linear-algebra library that adds numbers in a processor-dependent order, and
two orders of an n-term sum differ by at most n * EPS * sum|terms| <= n * EPS * S
here. So the test needs no kernel pin.

Where it runs (spec, second amendment, PR #99): exact parity on CI (Linux
x86), where the seeds rebuild v1's inputs bit for bit. An Apple-silicon Mac
rounds numpy's ``lo + (hi - lo) * u`` and ``mean + sd * z`` as one fused
multiply-add, so its rebuilt inputs differ from v1's in the last bit; there
the parity test skips with that reason. On CI it never skips: inputs that
don't rebuild exactly fail. The planted-bug tests run everywhere.

Nothing here imports v1. The only v1 in this file is the numbers in the JSON.
"""

import hashlib
import importlib.util
import json
import math
import os
from functools import cache
from pathlib import Path

import numpy as np
import pytest

from chronos2.stats import core

V2_ROOT = Path(__file__).resolve().parents[2]
ORACLE = V2_ROOT / "tests" / "known_answers" / "v1_oracle" / "stats.json"
INPUTS = V2_ROOT / "tools" / "v1_oracle" / "stats_inputs.py"

RTOL = 1e-10
K = 4
EPS = float(np.finfo(np.float64).eps)
SEEDS = list(range(1000, 1050))
ON_CI = os.environ.get("GITHUB_ACTIONS") == "true"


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


def size_of(args, kwargs):
    """``n`` in the rule: the largest dimension of any array argument, 1 if none."""
    dims = [max(np.shape(a)) for a in [*args, *kwargs.values()] if isinstance(a, np.ndarray) and np.ndim(a)]
    return max(dims, default=1)


def close(v2, v1, floor):
    """One float: within max(1e-10 * |v1|, floor) of v1. NaN and inf exact."""
    if math.isnan(v1) or math.isinf(v1):
        return math.isnan(v2) if math.isnan(v1) else v2 == v1
    return abs(v2 - v1) <= max(RTOL * abs(v1), floor)


def mismatches(got, want, n=1):
    """Every way one v2 result differs from its recorded v1 result, as text.
    Empty means the result reproduces v1. ``n`` is the call's size_of()."""
    (kind, value), = want.items()
    if kind == "float":
        v1 = float(value)
        floor = K * EPS * n * abs(v1) if math.isfinite(v1) else 0.0
        return [] if close(float(got), v1, floor) else [f"{float(got)!r} vs v1 {value}"]
    if kind == "float[]":
        arr = np.asarray(got, dtype=np.float64)
        if arr.shape != (len(value),):
            return [f"shape {arr.shape} vs v1 ({len(value)},)"]
        v1s = [float(w) for w in value]
        finite = [abs(w) for w in v1s if math.isfinite(w)]
        floor = K * EPS * n * max(finite, default=0.0)
        bad = []
        for i, (g, w) in enumerate(zip(arr.tolist(), v1s, strict=True)):
            if not close(g, w, floor):
                bad.append(f"[{i}] {g!r} vs v1 {value[i]}")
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
    calls = []
    for row in data["cases"][name]:
        args, kwargs = stats_inputs.draw(name, row["seed"], ranges)
        # The join: these must be the very arguments v1 was given.
        same = [stats_inputs.encode_arg(a) for a in args] == row["args"] and {
            k: stats_inputs.encode_arg(v) for k, v in kwargs.items()
        } == row["kwargs"]
        if not same:
            reason = (
                f"{name}: this machine can't rebuild v1's inputs exactly (seed {row['seed']} "
                "differs in the last bit); exact parity is checked on CI (Linux x86)"
            )
            if ON_CI:
                pytest.fail(reason.replace("is checked on CI", "must hold here, on CI"))
            pytest.skip(reason)
        calls.append((row, args, kwargs))
    problems = []
    for row, args, kwargs in calls:
        for text in mismatches(fn(*args, **kwargs), row["out"], size_of(args, kwargs)):
            problems.append(f"seed {row['seed']}: {text}")
    assert not problems, f"{name}: {len(problems)} differences\n" + "\n".join(problems[:20])


# ------------------------------------------------------------------ the checker
# A comparison that cannot fail proves nothing. These feed it answers that are
# off by just more than the tolerance, and by just less.


def test_checker_rejects_a_float_off_by_more_than_the_tolerance():
    v1 = 0.123456789
    assert mismatches(v1 * (1 + 1.01e-10), {"float": repr(v1)})
    assert not mismatches(v1 * (1 + 0.99e-10), {"float": repr(v1)})
    # A single number from a long series is still held to 1e-10: at n = 5,000
    # the size term, 4 * EPS * n = 4.4e-12, is smaller.
    assert mismatches(v1 * (1 + 1.01e-10), {"float": repr(v1)}, n=5000)
    assert mismatches(1e-300, {"float": "0.0"}, n=5000)  # v1 said exactly 0


def test_checker_scales_an_array_by_its_size():
    """An element near zero may move by K * EPS * n * S, the size of a
    summation-order difference, and by not much more."""
    n, big = 5000, 2.5
    allowance = K * EPS * n * big                    # about 1.1e-11
    want = {"float[]": [repr(big), "-6.47e-13", "0.0"]}
    assert not mismatches(np.array([big, -6.47e-13 + 0.9 * allowance, 0.9 * allowance]), want, n)
    assert mismatches(np.array([big, -6.47e-13 + 1.1 * allowance, 0.0]), want, n)
    assert mismatches(np.array([big, -6.47e-13, 1.1 * allowance]), want, n)
    assert mismatches(np.array([big * (1 + 2e-10), -6.47e-13, 0.0]), want, n)
    assert mismatches(np.array([big, -6.47e-13]), want, n)


def test_checker_keeps_nan_and_inf_exact():
    want = {"float[]": ["nan", "inf", "1.0"]}
    assert not mismatches(np.array([np.nan, np.inf, 1.0]), want, 100)
    assert mismatches(np.array([0.0, np.inf, 1.0]), want, 100)
    assert mismatches(np.array([np.nan, 1e308, 1.0]), want, 100)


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


# ------------------------------------------------------------------ planted bugs
# The amended rule must still catch real bugs (spec, Deliver 4). Each variant
# below is a plausible mistake in the port, computed on the oracle's own inputs;
# the comparison must reject it on every seed, on any machine.


def _circ_autocov_one_lag_off(x):
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    dd = np.concatenate([d, d])
    return np.array([np.dot(d, dd[i + 1:i + 1 + n]) / n for i in range(n)])


def _circ_autocov_wrong_ddof(x):
    x = np.asarray(x, float)
    return core.circ_autocov(x) * len(x) / (len(x) - 1)


PLANTED = [
    ("circ_autocov", "one lag off", _circ_autocov_one_lag_off),
    ("circ_autocov", "divisor n - 1", _circ_autocov_wrong_ddof),
    ("newey_west", "lag window one too long", lambda h, m: core.newey_west(h, m + 1)),
    ("sample_skewness", "sign flipped", lambda r: -core.sample_skewness(r)),
    ("per_bar_sharpe", "ddof changed", lambda r, ddof=1: core.per_bar_sharpe(r, ddof=1 - ddof)),
]


@pytest.mark.parametrize(("name", "label", "bug"), PLANTED, ids=[f"{n}: {lab}" for n, lab, _ in PLANTED])
def test_planted_bug_fails_on_every_seed(name, label, bug):
    data = oracle()
    ranges = data["header"]["ranges"]
    passed = []
    for row in data["cases"][name]:
        args, kwargs = stats_inputs.draw(name, row["seed"], ranges)
        if not mismatches(bug(*args, **kwargs), row["out"], size_of(args, kwargs)):
            passed.append(row["seed"])
    assert not passed, f"{name} with '{label}' passed the comparison on seeds {passed}"

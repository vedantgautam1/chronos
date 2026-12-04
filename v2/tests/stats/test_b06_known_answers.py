"""B06's own known answers: the ones its spec states that no v1 test file holds.

Spec `docs/v2/build/specs/B06-stats-core.md`, "Known answers and checks". The
six ported files beside this one carry v1's 35 tests unchanged; this file adds
the values the spec pins on top of them, each to the tolerance the spec gives,
and the two structural checks on `chronos2/stats/core.py` (which functions it
has, and what it imports).

The numeric targets were run on v1 on 16 Nov [Certain — run, per the spec]. A
builder never changes them: if one fails, the port is wrong.
"""

import ast
import inspect
import re
from pathlib import Path

from chronos2.stats import core
from chronos2.stats.core import dsr, psr, sr_star, years_to_significance

# Deliver 1: exactly these 17, under these names.
SEVENTEEN = {
    "lo_se_sharpe",
    "lo_eta",
    "newey_west",
    "nw_weights",
    "circ_autocov",
    "pr_lemma1_variance",
    "stationary_bootstrap_indices",
    "block_p_from_returns",
    "sr_star",
    "psr",
    "dsr",
    "per_bar_sharpe",
    "sample_skewness",
    "sample_kurtosis",
    "mean_pairwise_correlation",
    "effective_trials",
    "years_to_significance",
}


# --- years_to_significance (v1's atropos_years, renamed) -------------------

def test_years_to_significance_sr_1():
    assert abs(years_to_significance(1.0) - 6.182557232019766) <= 1e-12


def test_years_to_significance_sr_half():
    assert abs(years_to_significance(0.5) - 24.730228928079065) <= 1e-12


def test_years_to_significance_sr_2():
    assert abs(years_to_significance(2.0) - 1.5456393080049415) <= 1e-12


# --- DSR at N = 1 and N = 280 ----------------------------------------------

def test_dsr_n1():
    result = dsr(0.05, T=1000, V=0.0004, N=1)
    assert abs(result - 0.9428733922457418) <= 1e-12


def test_dsr_n280():
    result = dsr(0.05, T=1000, V=0.0004, N=280)
    assert abs(result - 0.4066753996037846) <= 1e-12


# --- SR* below zero just above N = 1, and the floor ------------------------
# The ported `test_unfloored_trap` covers this through PSR; these two lines
# state it directly.

def test_sr_star_negative_just_above_n1_and_floored():
    assert sr_star(1e-4, 1.0001) < 0.0
    assert dsr(0.0, 50_000, V=1e-4, N=1.0001, floor_at_zero=True) == psr(
        0.0, 0.0, 50_000
    )


# --- The module itself -----------------------------------------------------

def test_exactly_the_seventeen_functions():
    public = {
        name
        for name, obj in vars(core).items()
        if inspect.isfunction(obj)
        and obj.__module__ == core.__name__
        and not name.startswith("_")
    }
    assert public == SEVENTEEN
    assert not hasattr(core, "sweep_trial_variance")
    assert not hasattr(core, "atropos_years")


def test_years_to_significance_docstring_names_the_v1_function():
    assert "atropos_years" in (years_to_significance.__doc__ or "")


def test_imports_only_numpy_and_scipy_stats():
    tree = ast.parse(Path(core.__file__).read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            found.add(node.module)
    assert found, "core.py imports nothing, which cannot be right"
    assert found <= {"numpy", "scipy.stats"}, found


def test_no_v1_stage_numbers_in_docstrings():
    stage = re.compile(r"stage\s*\d", re.IGNORECASE)
    for name in SEVENTEEN:
        assert not stage.search(getattr(core, name).__doc__ or ""), name
    assert not stage.search(core.__doc__ or "")

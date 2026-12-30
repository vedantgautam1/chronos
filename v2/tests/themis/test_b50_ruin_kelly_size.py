"""B50 known answers: theta, ruin, the S2 bug pair, Kelly, the size, contracts,
fail closed. Every number below is the spec's (docs/v2/build/specs/B50-sizing-v0.md
on v2-build), to 1e-9 unless the spec states otherwise."""

import ast
import math
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest
from chronos2.themis.kelly import kelly_fraction, r_kelly_cap
from chronos2.themis.ruin import SizingRefused, r_formula, ruin_formula, theta
from chronos2.themis.size import (
    OrderTooLarge,
    Skips,
    choose_size,
    contracts_for,
    risk_per_contract,
    size_strategy,
)

from chronos2.core.protected import RiskLimitNotSet, RiskLimits

TOL = 1e-9


def two_outcome(p_win, win, loss):
    return np.array([win, loss]), np.array([p_win, 1.0 - p_win])


# ------------------------------------------------------------------ theta and ruin


def test_strategy_a_theta_and_ruin():
    x, p = two_outcome(0.40, 3.0, -1.0)
    th = theta(x, p)
    assert th == pytest.approx(0.36901653217091435, abs=TOL)
    assert ruin_formula(th, 10) == pytest.approx(0.024967873969457224, abs=TOL)


def test_tilted_coin_closed_form():
    x, p = two_outcome(0.55, 1.0, -1.0)
    th = theta(x, p)
    assert th == pytest.approx(math.log(0.55 / 0.45), abs=TOL)
    assert th == pytest.approx(0.20067069546215124, abs=TOL)
    assert ruin_formula(th, 20) == pytest.approx((0.45 / 0.55) ** 20, abs=TOL)
    assert ruin_formula(th, 20) == pytest.approx(0.018071595021380355, abs=TOL)


@pytest.mark.parametrize(
    ("cost", "theta_known", "correct", "buggy"),
    [
        (0.0, 0.44016408853161243, 0.012257210715660948, 0.012257210715660948),
        (0.30, 0.23070305941865846, 0.09955643654217909, 0.04982991500236381),
        (0.60, 0.06206370297888409, 0.5376018600908079, 0.3704565008830563),
    ],
)
def test_the_bug_as_a_pair(cost, theta_known, correct, buggy):
    x, p = two_outcome(0.43, 3.0 - cost, -1.0 - cost)
    th = theta(x, p)
    assert th == pytest.approx(theta_known, abs=TOL)
    ruin = ruin_formula(th, 10)
    assert ruin == pytest.approx(correct, abs=TOL)
    # the buggy column, recomputed, is what the bug would give ...
    assert math.exp(-10 * th * (1 + cost)) == pytest.approx(buggy, abs=TOL)
    # ... and a copy of the bug can't pass
    if cost > 0:
        assert abs(ruin - buggy) > 1e-3


def test_theta_from_a_sample_equals_theta_from_probabilities():
    sample = np.array([2.7] * 43 + [-1.3] * 57)
    x, p = two_outcome(0.43, 2.7, -1.3)
    assert theta(sample) == pytest.approx(theta(x, p), abs=TOL)


# ------------------------------------------------------------------ Kelly


def test_kelly_known_answers():
    assert kelly_fraction(*two_outcome(0.40, 3.0, -1.0)) == pytest.approx(0.2, abs=1e-12)
    assert kelly_fraction(*two_outcome(0.43, 2.7, -1.3)) == pytest.approx(0.11965811965811964, abs=TOL)
    assert kelly_fraction(*two_outcome(0.55, 1.0, -1.0)) == pytest.approx(0.1, abs=TOL)


# ------------------------------------------------------------------ the size, worked


def test_the_size_worked():
    x, p = two_outcome(0.43, 2.7, -1.3)
    th = theta(x, p)
    rf = r_formula(th, cushion=0.20, epsilon=0.05)
    assert rf == pytest.approx(0.015402114631890226, abs=TOL)
    rk = r_kelly_cap(x, p)
    assert rk == pytest.approx(0.02991452991452991, abs=TOL)

    size = choose_size(rf, 1.0, rk)  # an r_boot of 1.0: a stub, to test the minimum
    assert size.r == pytest.approx(0.015402114631890226, abs=TOL)
    assert size.binding == "formula"

    size = choose_size(rf, 0.01, rk)
    assert size.r == 0.01
    assert size.binding == "bootstrap"

    assert r_formula(th, cushion=0.20, epsilon=0.01) == pytest.approx(0.01001930656637214, abs=TOL)


def test_kelly_cap_can_bind():
    size = choose_size(0.05, 0.04, 0.03)
    assert (size.r, size.binding) == (0.03, "kelly")


LIMITS = RiskLimits(
    accepted_ruin_probability=0.05, cushion=0.20, horizon_trades=2000, annual_vol_target=0.20, sha256="test"
)


def test_size_strategy_crosses_the_join():
    """The collector (size_strategy) feeds the pure minimum the same three
    numbers the parts give on their own, with the same seed."""
    from chronos2.themis.bootstrap_check import r_boot

    x = np.array(([1.0] * 11 + [-1.0] * 9) * 100)
    size = size_strategy(x, limits=LIMITS, seed=50003, mean_block=10)
    rf = r_formula(theta(x), cushion=0.20, epsilon=0.05)
    rb = r_boot(x, epsilon=0.05, cushion=0.20, horizon=2000, mean_block=10, seed=50003)
    rk = r_kelly_cap(x)
    assert (size.r_formula, size.r_boot, size.r_kelly_cap) == (rf, rb, rk)
    assert size.r == min(rf, rb, rk)
    assert size.binding == {rf: "formula", rb: "bootstrap", rk: "kelly"}[size.r]


# ------------------------------------------------------------------ fail closed


def test_real_risk_file_all_null_refuses():
    x = np.array([1.0] * 11 + [-1.0] * 9)
    with pytest.raises(RiskLimitNotSet):
        size_strategy(x, seed=1)


@pytest.mark.parametrize("results", [[1.0, -1.0], [0.5, -1.0, 0.2], [-1.0, -2.0]])
def test_non_positive_mean_is_refused_with_the_reason(results):
    with pytest.raises(SizingRefused, match="mean"):
        size_strategy(np.array(results), limits=LIMITS, seed=1)
    with pytest.raises(SizingRefused, match="mean"):
        theta(np.array(results))


# ------------------------------------------------------------------ contracts


def test_contracts_and_skips():
    skips = Skips()
    capital = Decimal(2000)
    assert Decimal(repr(0.0154)) * capital == Decimal("30.80")
    assert contracts_for(0.0154, capital=capital, risk_per_contract=Decimal(25), max_contracts=10, skips=skips) == 1
    assert skips.count == 0
    assert contracts_for(0.0154, capital=capital, risk_per_contract=Decimal(40), max_contracts=10, skips=skips) == 0
    assert skips.count == 1


def test_above_the_venue_maximum_is_refused():
    with pytest.raises(OrderTooLarge):
        contracts_for(
            0.0154, capital=Decimal(2000), risk_per_contract=Decimal(1), max_contracts=10, skips=Skips()
        )


def test_risk_per_contract_is_stop_times_multiplier_plus_round_trip_costs():
    assert risk_per_contract(Decimal(400), Decimal("0.1"), Decimal("5.04")) == Decimal("45.04")


def test_money_must_be_decimal():
    with pytest.raises(TypeError):
        contracts_for(0.0154, capital=2000.0, risk_per_contract=Decimal(25), max_contracts=10, skips=Skips())


THEMIS = Path(__file__).resolve().parents[2] / "src" / "chronos2" / "themis"
# Every number themis/ may contain, and why none of them is a money amount.
ALLOWED_NUMBERS = {
    0,  # zero
    1,  # one
    2,  # halving (bisection)
    4,  # the quarter-Kelly divisor
    5,  # the bootstrap's floor on the mean block length
    10,  # Carver's forecast scale
    365,  # daily crypto bars per year
    8760,  # hourly crypto bars per year
    20_000,  # bootstrap paths
    1e-6,  # bisection tolerance
    1e-12,  # bracket margin
    0.5,  # bisection midpoint
}


def test_no_number_in_themis_source_is_a_money_amount():
    files = sorted(THEMIS.glob("*.py"))
    assert files
    seen = set()
    for path in files:
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                assert node.value in ALLOWED_NUMBERS, f"{path.name}:{node.lineno}: {node.value!r}"
                seen.add(node.value)
    assert 4 in seen and 20_000 in seen

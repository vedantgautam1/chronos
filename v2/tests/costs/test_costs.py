import inspect
import pkgutil
from dataclasses import astuple, fields, replace
from decimal import Decimal as D
from importlib import import_module
from typing import get_type_hints

import pytest

from chronos2.core.protected import load_validation
from chronos2.mnemosyne.result import COST_FIELDS, Trade

BTC = "ibkr_coinbase_nano_btc"
MBT = "ibkr_cme_mbt"
Z = D(0)


def venue(name=BTC):
    from chronos2.costs.venue import load_venue

    return load_venue(name)


def trade(side="long", name=BTC, contracts=3, **changes):
    from chronos2.costs.model import price_trade

    args = {
        "venue": venue(name),
        "side": side,
        "contracts": contracts,
        "entry_price": D(100000),
        "exit_price": D(100500 if side == "long" else 99500),
        "hours_held": 5,
        "half_spread": D("2.50"),
        "slippage_per_side": D("1.00"),
        "funding_rate_path": [] if name == MBT else [D("0.00001")] * 5,
        "basis_at_entry": Z,
        "basis_at_exit": Z,
    }
    return price_trade(**(args | changes))


def test_schedules():
    nano, micro = venue(), venue(MBT)
    assert nano.fees_per_side(1) == D("0.31")
    assert nano.fees_per_side(1) / nano.multiplier == 31
    assert micro.fees_per_side(1) == D("2.02")
    assert micro.fees_per_side(1) / micro.multiplier == D("20.2")
    eth = venue("ibkr_coinbase_nano_eth")
    assert eth.multiplier == D("0.1")
    assert eth.fees_per_side(3) == D("0.93")
    assert eth.unverified and micro.approximate


def test_unknown_fee():
    with pytest.raises(ValueError, match="regulatory_fee"):
        venue("ibkr_cme_bff")


@pytest.mark.parametrize("count", [0, -1, D("1.5"), True])
def test_invalid_count(count):
    with pytest.raises(ValueError):
        venue().fees_per_side(count)
    with pytest.raises(ValueError):
        trade(contracts=count)


def test_bps():
    from chronos2.costs.units import fees_in_bps

    assert 2 * venue().fees_per_side(1) == D("0.62")
    assert fees_in_bps(venue(), D(64000)) == D("9.6875")
    assert fees_in_bps(venue(), D(100000)) == D("6.2")
    assert fees_in_bps(venue(MBT), D(100000)) == D("4.04")


def test_fields():
    from chronos2.costs.model import CostBreakdown

    assert (
        {f.name for f in fields(CostBreakdown)}
        == set(COST_FIELDS)
        == (
            {f.name for f in fields(Trade)}
            - {
                "entry_at",
                "exit_at",
                "side",
                "contracts",
                "entry_price",
                "exit_price",
                "gross_pnl",
                "net_pnl",
            }
        )
    )
    assert all(isinstance(x, D) for x in astuple(trade()))


@pytest.mark.parametrize(
    "side,sign,exit_price", [("long", 1, 100500), ("short", -1, 99500)]
)
def test_hand(side, sign, exit_price):
    costs = trade(side, exit_price=D(exit_price))
    gross = sign * 3 * venue().multiplier * (exit_price - 100000)
    assert gross == D("15.00")
    assert astuple(costs) == (
        *map(D, ["1.20", "0.60", "0.06", "0.15", "0.06"]),
        sign * D("0.15"),
        Z,
    )
    assert sum(astuple(costs)[:5]) == D("2.07")
    if side == "long":
        assert sum(astuple(costs)) == D("2.22")
        assert gross - sum(astuple(costs)) == D("12.78")


def test_path_and_basis():
    costs = trade(
        hours_held=2,
        funding_rate_path=[D(".00003"), D("-.00001")],
        basis_at_entry=D(3),
        basis_at_exit=D(5),
    )
    assert costs.funding == D(".06") and costs.basis == D("-.06")
    with pytest.raises(ValueError):
        trade(funding_rate_path=[])


def test_frictions():
    from chronos2.costs.stress import stress

    config = load_validation()
    costs = trade()
    assert stress(costs, "x1", config) == costs
    doubled = stress(costs, "x2_frictions", config)
    assert astuple(doubled) == (
        *map(D, ["2.40", "1.20", "0.12", "0.30", "0.12", "0.15"]),
        Z,
    )
    assert 15 - sum(astuple(doubled)) == D("10.71")
    basis = trade(basis_at_entry=D(5))
    assert stress(basis, "x2_frictions", config).basis == D(".15")
    assert stress(
        costs, "x2_frictions", replace(config, stress_friction_multiplier=3.0)
    ).spread == D(".45")


def test_income_trap():
    from chronos2.costs.model import CostBreakdown
    from chronos2.costs.stress import stress

    costs = CostBreakdown(D(".30"), Z, Z, Z, Z, D("-.50"), Z)
    gross = D(".10")
    assert gross - sum(astuple(costs)) == D(".30")
    naive = gross - 2 * sum(astuple(costs))
    assert naive == D(".50")
    actual = gross - sum(astuple(stress(costs, "x2_frictions", load_validation())))
    assert actual == D("0.00") and actual != naive


@pytest.mark.parametrize("side", ["long", "short"])
def test_adverse(side):
    from chronos2.costs.stress import FundingLevelNotSet, stress

    costs = trade(side)
    config = load_validation()
    with pytest.raises(FundingLevelNotSet):
        stress(costs, "adverse_funding", config)
    explicit = replace(config, adverse_funding_hourly_rate={BTC: D(".00004")})
    assert stress(costs, "adverse_funding", explicit) == replace(
        costs, funding=D(".60")
    )


def test_no_funding(caplog):
    from chronos2.costs.stress import stress

    costs = trade(name=MBT)
    with caplog.at_level("INFO"):
        assert stress(costs, "adverse_funding", load_validation()) == costs
    assert "no funding" in caplog.text


def test_no_cost_free_path():
    import chronos2.costs as package
    from chronos2.costs.model import CostBreakdown

    modules = [package] + [
        import_module(m.name)
        for m in pkgutil.walk_packages(package.__path__, package.__name__ + ".")
    ]
    seen = set()
    for module in modules:
        for name, obj in inspect.getmembers(module):
            if (
                name.startswith("_")
                or getattr(obj, "__module__", None) != module.__name__
            ):
                continue
            functions = [(name, obj)] if inspect.isfunction(obj) else []
            if inspect.isclass(obj):
                functions = [
                    (key, fn)
                    for key, fn in inspect.getmembers(obj, inspect.isroutine)
                    if key in vars(obj)
                ]
            for key, fn in functions:
                if key.startswith("_") or (module.__name__.split(".")[-1], key) in {
                    ("venue", "load_venue"),
                    ("venue", "fees_per_side"),
                    ("units", "fees_in_bps"),
                }:
                    continue
                assert get_type_hints(fn).get("return") is CostBreakdown
                seen.add(key)
    assert {"price_trade", "stress"} <= seen
    from chronos2.costs.stress import stress

    priced = trade()
    assert isinstance(priced, CostBreakdown)
    settings = replace(
        load_validation(), adverse_funding_hourly_rate={BTC: D(".00004")}
    )
    for mode in ("x1", "x2_frictions", "adverse_funding"):
        assert isinstance(stress(priced, mode, settings), CostBreakdown)

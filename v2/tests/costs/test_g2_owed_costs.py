"""B22B: the `costs` survivors G2's sabotage run marked "test owed" (41 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Every test fails with its
rows' change applied and passes on the real code (the row-by-row proof is in
``docs/v2/build/sabotage/G2-owed-closed.md``).

``load_venue`` reads only ``v2/config/venues/``, found from its own file's
location. To feed it a malformed schedule without writing into the repository
or patching the delivered module, ``_rooted_copy`` loads an unchanged copy of
``venue.py``'s own source under a temporary root, as a separate module object;
the delivered module is never touched. Under the sabotage driver the copy is
taken from the mutated source, so the change under test is the one exercised.
"""

from __future__ import annotations

import importlib.util
import json
from dataclasses import astuple, replace
from decimal import Decimal as D
from pathlib import Path

import pytest

import chronos2.costs.venue as venue_module
from chronos2.core.protected import load_validation
from chronos2.costs.model import CostBreakdown, price_trade
from chronos2.costs.stress import FundingLevelNotSet, stress
from chronos2.costs.units import fees_in_bps
from chronos2.costs.venue import _unique, load_venue

BTC = "ibkr_coinbase_nano_btc"
Z = D(0)


def trade(**changes):
    """B16's hand-worked trade (spec B16, "One trade, by hand")."""
    args = {
        "venue": load_venue(BTC),
        "side": "long",
        "contracts": 3,
        "entry_price": D(100000),
        "exit_price": D(100500),
        "hours_held": 5,
        "half_spread": D("2.50"),
        "slippage_per_side": D("1.00"),
        "funding_rate_path": [D("0.00001")] * 5,
        "basis_at_entry": Z,
        "basis_at_exit": Z,
    }
    return price_trade(**(args | changes))


# ------------------------------------------------------------------- model.py


def test_the_slippage_charge_multiplies_by_the_slippage_per_side():
    """Closes `model.py:80`, Mult: `2 * quantity * slippage_per_side` -> `2 * quantity / slippage_per_side`.

    The G2 audit's hand trade (G2-report: 3 nano, long, 2 hours; commission 1.20,
    exchange 0.60, regulatory 0.06, spread 0.45, slippage 0.18, funding 0.126,
    basis 0.21). The report gives the outputs, not the inputs; these inputs are
    B16's trade with the half-spread, slippage, funding path and basis chosen to
    give exactly those seven. Slippage is 2 x 0.03 BTC x 3.00 = 0.18; divided it
    would be 0.02.
    """
    costs = trade(
        hours_held=2,
        half_spread=D("7.50"),
        slippage_per_side=D("3.00"),
        funding_rate_path=[D("0.00002"), D("0.000022")],
        basis_at_entry=D(10),
        basis_at_exit=D(3),
    )
    assert costs.slippage == D("0.18")
    assert (costs.commission, costs.exchange_fee, costs.regulatory_fee, costs.spread, costs.slippage,
            costs.funding, costs.basis) == tuple(
        map(D, ["1.20", "0.60", "0.06", "0.45", "0.18", "0.126", "0.21"]))


def test_a_side_that_is_neither_long_nor_short_is_refused():
    """Closes `model.py:52`, remove raise: `raise ValueError("expected long or short")`."""
    with pytest.raises(ValueError, match="expected long or short"):
        trade(side="flat")


@pytest.mark.parametrize("hours", [D(2), 2.0, -1])
def test_hours_held_must_be_a_nonnegative_int(hours):
    """Closes `model.py:53`, Or: `type(hours_held) is not int or hours_held < 0` -> `... and ...`,
    and `model.py:54`, remove raise: `raise ValueError("hours_held must count hourly accruals")`."""
    path = [D("0.00001")] * 2
    with pytest.raises(ValueError, match="hours_held must count hourly accruals"):
        trade(hours_held=hours, funding_rate_path=path)


def test_a_trade_closed_within_the_hour_has_no_funding():
    """Closes `model.py:53`, comparison 1: `hours_held < 0` -> `hours_held <= 0`,
    and `model.py:53`, increment: `0` -> `1`."""
    costs = trade(hours_held=0, funding_rate_path=[])
    assert costs.funding == Z
    assert costs.slippage == D("0.06")


@pytest.mark.parametrize("field,value", [
    ("entry_price", 100000.0),
    ("exit_price", D("Infinity")),
    ("half_spread", D("NaN")),
    ("basis_at_entry", 0),
])
def test_amounts_must_be_finite_decimals(field, value):
    """Closes `model.py:67`, Or: `not isinstance(amount, Decimal) or not amount.is_finite()` -> `... and ...`,
    and `model.py:68`, remove raise: `raise ValueError("prices, costs and rates must be finite Decimals")`."""
    with pytest.raises(ValueError, match="prices, costs and rates must be finite Decimals"):
        trade(**{field: value})


@pytest.mark.parametrize("field", ["entry_price", "exit_price"])
def test_a_price_of_zero_is_refused(field):
    """Closes `model.py:69`, Or:
    `min(entry_price, exit_price) <= 0 or min(half_spread, slippage_per_side) < 0` -> `... and ...`;
    `model.py:69`, comparison 1: `min(entry_price, exit_price) <= 0` -> `< 0`;
    and `model.py:70`, remove raise:
    `raise ValueError("expected positive prices and nonnegative execution costs")`."""
    with pytest.raises(ValueError, match="expected positive prices and nonnegative execution costs"):
        trade(**{field: Z})


def test_a_negative_execution_cost_is_refused():
    """Also `model.py:69` Or and `model.py:70` remove raise, from the cost side."""
    with pytest.raises(ValueError, match="expected positive prices and nonnegative execution costs"):
        trade(slippage_per_side=D("-0.01"))


def test_zero_spread_and_zero_slippage_are_allowed():
    """Closes `model.py:69`, comparison 1: `min(half_spread, slippage_per_side) < 0` -> `<= 0`,
    and `model.py:69`, increment `0` -> `1` (the cost bound)."""
    costs = trade(half_spread=Z, slippage_per_side=Z)
    assert costs.spread == Z and costs.slippage == Z


def test_small_positive_prices_and_costs_are_allowed():
    """Closes both `model.py:69`, increment: `0` -> `1` (the price bound and the cost bound)."""
    costs = trade(entry_price=D("0.50"), exit_price=D("0.60"), half_spread=D("0.50"),
                  slippage_per_side=D("0.50"))
    assert costs.spread == D("0.03") and costs.slippage == D("0.03")


# ------------------------------------------------------------------ stress.py


def _with_factor(factor):
    return replace(load_validation(), stress_friction_multiplier=factor)


@pytest.mark.parametrize("factor", [0.5, 0.0])
def test_a_friction_multiplier_below_one_is_refused(factor):
    """Closes `stress.py:23`, Or: `not factor.is_finite() or factor < 1` -> `... and ...`;
    `stress.py:23`, negate: `1` -> `-1`;
    and `stress.py:24`, remove raise: `raise ValueError("invalid friction multiplier")`."""
    with pytest.raises(ValueError, match="invalid friction multiplier"):
        stress(trade(), "x2_frictions", _with_factor(factor))


def test_a_friction_multiplier_of_one_leaves_frictions_unchanged():
    """Closes `stress.py:23`, comparison 1: `factor < 1` -> `factor <= 1`,
    and `stress.py:23`, increment: `1` -> `2`."""
    costs = trade()
    assert stress(costs, "x2_frictions", _with_factor(1.0)) == costs


def test_a_friction_multiplier_between_one_and_two_is_applied():
    """Closes `stress.py:23`, increment: `1` -> `2` (a multiplier of 1.5 is valid)."""
    assert stress(trade(), "x2_frictions", _with_factor(1.5)).spread == D("0.225")


def test_an_unknown_stress_mode_is_refused():
    """Closes `stress.py:35`, remove raise: `raise ValueError(f"unknown stress mode {mode}")`."""
    with pytest.raises(ValueError, match="unknown stress mode x3"):
        stress(trade(), "x3", load_validation())


def test_adverse_funding_needs_a_priced_trade():
    """Closes `stress.py:37`, remove raise: `raise ValueError("adverse funding requires a priced trade")`."""
    bare = CostBreakdown(Z, Z, Z, Z, Z, Z, Z)
    with pytest.raises(ValueError, match="adverse funding requires a priced trade"):
        stress(bare, "adverse_funding", load_validation())


def _with_rate(rate):
    return replace(load_validation(), adverse_funding_hourly_rate={BTC: rate})


def test_a_negative_adverse_rate_is_refused():
    """Closes `stress.py:46`, Or: `not rate.is_finite() or rate < 0` -> `... and ...`,
    and `stress.py:47`, remove raise: `raise FundingLevelNotSet(venue.name)`."""
    with pytest.raises(FundingLevelNotSet, match=BTC):
        stress(trade(), "adverse_funding", _with_rate(D("-0.00001")))


def test_an_adverse_rate_of_zero_is_allowed():
    """Closes `stress.py:46`, comparison 1: `rate < 0` -> `rate <= 0`."""
    assert stress(trade(), "adverse_funding", _with_rate(Z)).funding == Z


# ------------------------------------------------------------------- units.py


@pytest.mark.parametrize("price", [D(-1), Z])
def test_a_price_that_is_not_positive_is_refused(price):
    """Closes `units.py:9`, Or: `not Decimal(price).is_finite() or price <= 0` -> `... and ...`;
    `units.py:9`, comparison 1: `price <= 0` -> `price < 0`;
    and `units.py:10`, remove raise: `raise ValueError("price must be finite and positive")`."""
    with pytest.raises(ValueError, match="price must be finite and positive"):
        fees_in_bps(load_venue(BTC), price)


def test_a_price_below_one_is_converted():
    """Closes `units.py:9`, increment: `0` -> `1`. 2 x 0.31 x 10000 / (0.01 x 0.5) = 1,240,000 bps."""
    assert fees_in_bps(load_venue(BTC), D("0.5")) == D(1240000)


# ------------------------------------------------------------------- venue.py


def _schedule():
    return json.loads((Path(venue_module.__file__).resolve().parents[3] / "config" / "venues"
                       / f"{BTC}.yaml").read_text())


def _rooted_copy(tmp_path, text, name="sample"):
    """An unchanged copy of venue.py's source under ``tmp_path``, reading its
    schedules from ``tmp_path/config/venues``; ``text`` is written there as
    ``<name>.yaml``. Returns the copy's ``load_venue``."""
    code = tmp_path / "src" / "chronos2" / "costs" / "venue.py"
    code.parent.mkdir(parents=True)
    code.write_bytes(Path(venue_module.__file__).read_bytes())
    schedules = tmp_path / "config" / "venues"
    schedules.mkdir(parents=True)
    (schedules / f"{name}.yaml").write_text(text)
    spec = importlib.util.spec_from_file_location("_b22b_venue_copy", code)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_venue


def _load(tmp_path, data):
    return _rooted_copy(tmp_path, json.dumps(data))("sample")


def test_the_rooted_copy_reads_a_valid_schedule(tmp_path):
    """The baseline the refusals below depart from: the real schedule loads through the copy."""
    copy, real = _load(tmp_path, _schedule()), replace(load_venue(BTC), name="sample")
    assert astuple(copy) == astuple(real)


def test_a_duplicate_key_is_refused(tmp_path):
    """Closes `venue.py:17`, remove raise: `raise ValueError("duplicate venue key")`."""
    with pytest.raises(ValueError, match="duplicate venue key"):
        _unique([("multiplier", 1), ("multiplier", 2)])
    text = json.dumps(_schedule())
    doubled = text.replace('"commission":', '"funding": {"value": "none"}, "commission":', 1)
    with pytest.raises(ValueError, match="duplicate venue key"):
        _rooted_copy(tmp_path, doubled)("sample")


def test_an_invalid_contract_name_is_refused():
    """Closes `venue.py:44`, remove raise: `raise ValueError("invalid contract name")`."""
    with pytest.raises(ValueError, match="invalid contract name"):
        load_venue("../venues/" + BTC)


@pytest.mark.parametrize("shape", ["list", "missing", "extra"])
def test_a_schedule_with_the_wrong_fields_is_refused(tmp_path, shape):
    """Closes `venue.py:46`, Or: `not isinstance(data, dict) or data.keys() != {...}` -> `... and ...`,
    and `venue.py:53`, remove raise: `raise ValueError("invalid venue fields")`."""
    data = _schedule()
    if shape == "list":
        data = list(data.values())
    elif shape == "missing":
        del data["regulatory_fee"]
    else:
        data["basis"] = data["funding"]
    with pytest.raises(ValueError, match="invalid venue fields"):
        _load(tmp_path, data)


@pytest.mark.parametrize("item", [1, "0.01", {"value": "0.01", "source": "https://a.example"},
                                  "extra"])
def test_a_field_with_the_wrong_metadata_is_refused(tmp_path, item):
    """Closes `venue.py:59`, Or:
    `not isinstance(item, dict) or not required <= item.keys() <= required | flags.keys()` -> `... and ...`,
    and `venue.py:62`, remove raise: `raise ValueError(f"invalid {key} metadata")`."""
    data = _schedule()
    if item == "extra":
        item = dict(data["multiplier"], note="hand-copied")
    data["multiplier"] = item
    with pytest.raises(ValueError, match="invalid multiplier metadata"):
        _load(tmp_path, data)


def test_a_field_carrying_both_flags_is_accepted(tmp_path):
    """Closes `venue.py:60`, comparison 2:
    `required <= item.keys() <= required | flags.keys()` -> `required <= item.keys() < required | flags.keys()`."""
    data = _schedule()
    data["commission"] |= {"unverified": True, "approximate": True}
    loaded = _load(tmp_path, data)
    assert loaded.unverified is True and loaded.approximate is True


@pytest.mark.parametrize("source", ["http://www.interactivebrokers.ca/x", "https://", "ftp:x"])
def test_a_source_that_is_not_an_https_address_is_refused(tmp_path, source):
    """Closes `venue.py:64`, Or: `source.scheme != "https" or not source.hostname` -> `... and ...`,
    and `venue.py:65`, remove raise: `raise ValueError(f"invalid {key} source")`."""
    data = _schedule()
    data["exchange_fee"]["source"] = source
    with pytest.raises(ValueError, match="invalid exchange_fee source"):
        _load(tmp_path, data)


@pytest.mark.parametrize("value", ["yes", 1])
def test_a_flag_that_is_not_a_boolean_is_refused(tmp_path, value):
    """Closes `venue.py:69`, remove raise: `raise ValueError(f"invalid {flag}")`."""
    data = _schedule()
    data["commission"]["unverified"] = value
    with pytest.raises(ValueError, match="invalid unverified"):
        _load(tmp_path, data)


def test_an_unknown_funding_kind_is_refused(tmp_path):
    """Closes `venue.py:72`, And: `key == "funding" and value in ("hourly", "none")` -> `... or ...`."""
    data = _schedule()
    data["funding"]["value"] = "daily"
    with pytest.raises(ValueError, match="funding unknown or invalid for sample"):
        _load(tmp_path, data)


def test_a_multiplier_of_zero_is_refused(tmp_path):
    """Closes `venue.py:78`, comparison 1: `values["multiplier"] <= 0` -> `< 0`,
    and `venue.py:79`, remove raise: `raise ValueError("multiplier must be positive")`."""
    data = _schedule()
    data["multiplier"]["value"] = "0"
    with pytest.raises(ValueError, match="multiplier must be positive"):
        _load(tmp_path, data)

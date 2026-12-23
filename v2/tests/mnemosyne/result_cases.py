"""Shared inputs for B11's tests (a plain module, not a conftest: no fixtures,
no hooks). Every number here was written before the code it tests ran."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal as D

import numpy as np
from ontology_cases import FAKE_COORDINATE, HYPOTHESIS, trial_inputs

from chronos2.mnemosyne.ontology import register_hypothesis, start_trial
from chronos2.mnemosyne.result import Calendar, Footprint, Trade, TrialResult

DAY = timedelta(days=1)
HOUR = timedelta(hours=1)
START = datetime(2022, 1, 1, tzinfo=UTC)
W800 = (START, START + 800 * DAY)  # an 800-day trial window
CAL800 = Calendar(start=START, step=DAY, n=800)
SEAL = datetime(2026, 4, 1, tzinfo=UTC)
MONEY = (
    "entry_price", "exit_price", "gross_pnl", "commission", "exchange_fee",
    "regulatory_fee", "spread", "slippage", "funding", "basis", "net_pnl",
)


def new_trial(app, fast: int = 5, **changes) -> str:
    """Register (or find) the shared hypothesis and start one trial on it."""
    h = register_hypothesis(app, **HYPOTHESIS)
    inputs = trial_inputs(**{"params": {"fast": fast, "slow": 60}, "window": W800, **changes})
    return start_trial(app, hypothesis_id=h.hypothesis_id, **inputs).trial_id


def trade(i: int) -> Trade:
    """Trade number ``i``: varied scales, a funding income on odd trades."""
    entry = START + i * 4 * DAY + 3 * HOUR
    costs = {
        "commission": D("0.60"),
        "exchange_fee": D("0.30"),
        "regulatory_fee": D("0.03"),
        "spread": D("7.50"),
        "slippage": D("3.0"),
        "funding": D("-0.15") if i % 2 else D("0.1500"),
        "basis": D(0),
    }
    gross = D(f"{(i % 7 - 3) * 125}.25")
    return Trade(
        entry_at=entry,
        exit_at=entry + 5 * HOUR,
        side="short" if i % 2 else "long",
        contracts=3,
        entry_price=D("100000.5"),
        exit_price=D("100500.00"),
        gross_pnl=gross,
        **costs,
        net_pnl=gross - sum(costs.values()),
    )


def footprint(**changes) -> Footprint:
    fields = {
        "assets": ("BTC",),
        "max_timestamp_read": CAL800.end - HOUR,
        "snapshot_hashes": ("e" * 64,),
        "code_coordinate": FAKE_COORDINATE,
        "partial": False,
        "gaps": (),
        "series": None,
    }
    fields.update(changes)
    return Footprint(**fields)


def result(trial_id: str, *, n: int = 800, trades: int = 37, calendar=None, **fp) -> TrialResult:
    returns = np.random.default_rng(20261221).normal(0.0, 0.01, n)
    returns[0] = -0.0  # a negative zero must come back as a negative zero
    return TrialResult(
        trial_id=trial_id,
        calendar=calendar or Calendar(start=START, step=DAY, n=n),
        net_returns=returns,
        trades=tuple(trade(i) for i in range(trades)),
        footprint=footprint(**fp),
    )

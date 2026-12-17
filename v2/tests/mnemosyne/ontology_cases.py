"""Shared inputs for B10's tests (a plain module, not a conftest: no fixtures,
no hooks). Tests pass this fake code coordinate explicitly; only the real
``code_coordinate()`` is strict about uncommitted code (B10 spec, "Halt if")."""

from __future__ import annotations

from datetime import UTC, datetime

FAKE_COORDINATE = {"git_commit": "0" * 40, "lock_hash": "a" * 64, "engine": "none"}
WINDOW = (datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 7, 1, tzinfo=UTC))
STRATEGY = "touchstones.MovingAverageCross"
# v1's sweep: fast in range(5, 55, 5) x slow in range(60, 200, 5) = 10 x 28 = 280 points.
GRID = {"fast": list(range(5, 55, 5)), "slow": list(range(60, 200, 5))}
HYPOTHESIS = {
    "statement": "A fast/slow moving-average cross on BTC 1h bars earns more than its costs.",
    "prediction": "Net Sharpe above zero after full IBKR nano costs over the window.",
    "strategy_class": STRATEGY,
    "grid": GRID,
}


def trial_inputs(**changes):
    """Every input of a trial's identity, plus a note; override any of them."""
    inputs = {
        "strategy_class": STRATEGY,
        "kind": "SEARCH",
        "params": {"fast": 5, "slow": 60},
        "dataset_hash": "d" * 64,
        "window": WINDOW,
        "cost_config_hash": "c" * 64,
        "seed": 7,
        "code_coordinate": FAKE_COORDINATE,
    }
    inputs.update(changes)
    return inputs

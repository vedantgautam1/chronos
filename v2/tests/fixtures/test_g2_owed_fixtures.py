"""B22B: the `fixtures` survivors G2's sabotage run marked "test owed" (21 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Every test fails with its
rows' change applied and passes on the real code. One row is shown to be an
equivalent change instead (``generator.py:173``, negate); it gets no test, and
``docs/v2/build/sabotage/G2-owed-closed.md`` gives the reason.
"""

from __future__ import annotations

import copy
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest
import yaml

import chronos2.fixtures as fixtures_package
from chronos2.fixtures.generator import (
    generate_frame,
    generate_regime_frame,
    realized_annualized_sharpe,
)
from chronos2.fixtures.touchstone_schema import (
    TouchstoneSchemaError,
    validate_touchstone,
)

FOLDER = Path(fixtures_package.__file__).resolve().parent / "touchstones"


def _regime(**changes):
    args = {"bull_sharpe": 1.0, "bear_sharpe": -1.0, "half_life_days": 30.0, "n_bars": 48, "seed": 7}
    return generate_regime_frame(**(args | changes))


# ----------------------------------------------------------------- generator.py


def test_two_bars_is_the_shortest_frame():
    """Closes `generator.py:77`, comparison 1: `n_bars < 2` -> `n_bars <= 2`,
    and increment: `2` -> `3`."""
    assert len(generate_frame(target_sharpe=1.0, n_bars=2, seed=7)) == 2


@pytest.mark.parametrize("n_bars", [1, 0])
def test_fewer_than_two_bars_are_refused(n_bars):
    """Closes `generator.py:77`, negate: `2` -> `-2`, and `generator.py:78`, remove raise:
    `raise ValueError(f"n_bars must be >= 2, got {n_bars}")`."""
    with pytest.raises(ValueError, match=f"n_bars must be >= 2, got {n_bars}"):
        generate_frame(target_sharpe=1.0, n_bars=n_bars, seed=7)


@pytest.mark.parametrize("ann_vol", [0.0, -0.5])
def test_a_volatility_that_is_not_positive_is_refused(ann_vol):
    """Closes `generator.py:79`, comparison 1: `ann_vol <= 0` -> `ann_vol < 0`,
    and `generator.py:80`, remove raise: `raise ValueError(f"ann_vol must be > 0, got {ann_vol}")`."""
    with pytest.raises(ValueError, match=f"ann_vol must be > 0, got {ann_vol}"):
        generate_frame(target_sharpe=1.0, n_bars=10, seed=7, ann_vol=ann_vol)


@pytest.mark.parametrize("n_bars", [1, 0])
def test_a_regime_frame_of_fewer_than_two_bars_is_refused(n_bars):
    """Closes `generator.py:158`, negate: `2` -> `-2`, and `generator.py:159`, remove raise:
    `raise ValueError(f"n_bars must be >= 2, got {n_bars}")`."""
    with pytest.raises(ValueError, match=f"n_bars must be >= 2, got {n_bars}"):
        _regime(n_bars=n_bars)


@pytest.mark.parametrize("ann_vol", [0.0, -0.5])
def test_a_regime_volatility_that_is_not_positive_is_refused(ann_vol):
    """Closes `generator.py:160`, comparison 1: `ann_vol <= 0` -> `ann_vol < 0`,
    and `generator.py:161`, remove raise: `raise ValueError(f"ann_vol must be > 0, got {ann_vol}")`."""
    with pytest.raises(ValueError, match=f"ann_vol must be > 0, got {ann_vol}"):
        _regime(ann_vol=ann_vol)


@pytest.mark.parametrize("days", [0.0, -1.0])
def test_a_half_life_that_is_not_positive_is_refused(days):
    """Closes `generator.py:162`, comparison 1: `half_life_days <= 0` -> `half_life_days < 0`,
    and `generator.py:163`, remove raise: `raise ValueError(f"half_life_days must be > 0, got {half_life_days}")`."""
    with pytest.raises(ValueError, match=f"half_life_days must be > 0, got {days}"):
        _regime(half_life_days=days)


def test_a_half_life_under_one_bar_flips_the_regime_every_bar():
    """Closes `generator.py:173`, increment: `1.0` -> `2.0` (`max(1.0, half_life_days * bars_per_day)`).

    Half an hour on hourly bars is floored at one bar, so the switch
    probability is 1/1: the regime flips on every bar after the first. With
    the drift (Sharpe +-100,000) far larger than the noise, each bar's log
    return (log of close over open, open being the previous close) carries
    its regime's sign: +, -, +, - ... A floor of two bars would switch with
    probability 1/2."""
    frame = _regime(bull_sharpe=1e5, bear_sharpe=-1e5, half_life_days=1 / 48, n_bars=40)
    signs = np.sign(np.log(frame["close"].to_numpy() / frame["open"].to_numpy()))
    assert signs.tolist() == [1.0, -1.0] * 20


def test_a_flat_price_path_has_a_sharpe_of_zero():
    """Closes `generator.py:186`, increment: `0` -> `1` (`if sd == 0`);
    `generator.py:187`, return None: `return 0.0` -> `return None`;
    and `generator.py:187`, increment: `0.0` -> `1.0`."""
    frame = generate_frame(target_sharpe=1.0, n_bars=10, seed=7)
    frame["close"] = 100.0
    assert realized_annualized_sharpe(frame) == 0.0


# --------------------------------------------------------- touchstone_schema.py


def _doc(name):
    return yaml.safe_load((FOLDER / f"{name}.yaml").read_text())


def test_a_valid_touchstone_is_returned_unchanged():
    """Closes `touchstone_schema.py:199`, return None: `return doc` -> `return None`."""
    doc = _doc("T-a1")
    assert validate_touchstone(doc) is doc


@pytest.mark.parametrize("arguments", [{}, ["seed", 314]])
def test_world_arguments_must_be_a_non_empty_mapping(arguments):
    """Closes `touchstone_schema.py:105`, Or: `not isinstance(arguments, dict) or not arguments` -> `... and ...`."""
    doc = _doc("T-a1")
    doc["world"]["arguments"] = arguments
    with pytest.raises(TouchstoneSchemaError, match="world.arguments: must list every argument"):
        validate_touchstone(doc)


@pytest.mark.parametrize("change", ["n_bars", "start"])
def test_the_frame_window_must_match_the_arguments(change):
    """Closes `touchstone_schema.py:112`, Or: `not isinstance(n_bars, int) or _utc(...) != frame_start
    or frame_start + timedelta(hours=n_bars) != frame_end` -> `... and ...`."""
    doc = copy.deepcopy(_doc("T-a1"))
    arguments = doc["world"]["arguments"]
    if change == "n_bars":
        arguments["n_bars"] += 1
    else:
        start = doc["world"]["frame_window"]["start"]
        arguments["start"] = (datetime.fromisoformat(start) + timedelta(hours=1)).isoformat()
    with pytest.raises(TouchstoneSchemaError, match="world.frame_window: must be arguments.start plus"):
        validate_touchstone(doc)


@pytest.mark.parametrize("digest", ["ABC", "A" * 64, "0" * 63 + "g"])
def test_the_returns_file_digest_must_be_64_lowercase_hex_characters(digest):
    """Closes `touchstone_schema.py:181`, And:
    `isinstance(digest, str) and len(digest) == 64 and set(digest) <= set("0123456789abcdef")` -> `... or ...`."""
    doc = _doc("T-e")
    doc["returns_file"]["sha256"] = digest
    with pytest.raises(TouchstoneSchemaError, match="returns_file.sha256: must be 64 lowercase hex characters"):
        validate_touchstone(doc)

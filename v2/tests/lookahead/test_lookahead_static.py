"""B44's parse-time rule: the static check (Python's ``ast``)."""

from __future__ import annotations

import pytest
from fixtures import Clean, Ema200, ExitPeek, Peek, Sma200, WholeMean

from chronos2.lookahead.static import (
    RefusedStrategy,
    check_source,
    check_strategy_class,
    register,
)
from chronos2.screen.strategy import Breakout, MovingAverageCross


@pytest.mark.parametrize(
    "code",
    ["c.shift(-1)", "c.mean()", "c.iloc[i + 1]", "c.shift(periods=-2)", "c.std()",
     "c.max()", "c.min()", "c.iloc[i - -1]", "c.iloc[::-1]"],
)
def test_refused(code):
    found = check_source(code)
    assert found, code
    assert all(v.line == 1 for v in found)


@pytest.mark.parametrize(
    "code",
    ["c.shift(1)", "c.rolling(20).mean()", "c.expanding().max()", "c.iloc[i]",
     "c.iloc[i - 1]", "c.rolling(5).std()", "c.expanding(min_periods=3).min()"],
)
def test_accepted(code):
    assert check_source(code) == []


def test_a_violation_says_what_and_where():
    (v,) = check_source("x = 1\ny = c.shift(-1)\n")
    assert v.line == 2
    assert "shift" in v.message


@pytest.mark.parametrize("cls", [Peek, WholeMean, ExitPeek], ids=lambda c: c.__name__)
def test_the_peeking_fixtures_are_refused_at_registration(cls):
    assert check_strategy_class(cls)
    with pytest.raises(RefusedStrategy, match=cls.__name__):
        register(cls)


@pytest.mark.parametrize("cls", [Clean, Ema200, Sma200], ids=lambda c: c.__name__)
def test_the_clean_fixtures_register(cls):
    assert check_strategy_class(cls) == []
    assert register(cls) is cls


@pytest.mark.parametrize("cls", [MovingAverageCross, Breakout], ids=lambda c: c.__name__)
def test_b43s_example_strategies_pass_the_check(cls):
    assert check_strategy_class(cls) == []


class HiddenInParent(Clean):
    """Nothing wrong in its own body or its parent's."""

    name = "lookahead.test.hidden_in_parent"


class PeekingParent(Peek):
    """Nothing wrong in its own body; its parent peeks."""

    name = "lookahead.test.peeking_parent"


def test_an_inherited_peek_is_refused():
    assert check_strategy_class(HiddenInParent) == []
    found = check_strategy_class(PeekingParent)
    assert found and all(v.message.startswith("Peek:") for v in found)


# == Review round 2: Codex's P1 on slice bounds =================================
# A slice's upper bound is exclusive: ``c.iloc[:i + 1]`` is rows up to and
# including ``i``, the current row, so it reads nothing later.


@pytest.mark.parametrize(
    "code",
    ["c.iloc[:i + 1]", "c.iloc[0:i + 1]", "c.iloc[:1 + i]", "c.iloc[:i + 1, 0]",
     "c.iloc[i - 20:i + 1]"],
)
def test_a_causal_prefix_slice_is_accepted(code):
    assert check_source(code) == []


@pytest.mark.parametrize(
    "code",
    ["c.iloc[:i + 2]", "c.iloc[i + 1:]", "c.iloc[:i + 1 + 1]", "c.iloc[i + 1:i + 5]",
     "c.iloc[:i + 2, 0]", "c.iloc[:i - -1 + 1]"],
)
def test_a_slice_reaching_past_the_current_row_is_refused(code):
    found = check_source(code)
    assert found, code
    assert all(v.line == 1 for v in found)

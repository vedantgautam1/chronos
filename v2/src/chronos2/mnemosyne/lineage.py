"""Sibling hypotheses, lineages and the union N (B18, V2-D31).

Splitting one search into several "different" hypotheses gives each an easier
multiple-testing bar. This module finds the hypotheses that are really one
search, so the edge check can report the score at their combined count.

Two hypotheses are **siblings** when all four hold (B18 spec, "The rule"):

1. the same ``strategy_class``;
2. the same set of grid axis names;
3. on every axis they overlap: for an axis of numbers, their value ranges
   overlap, ``max(min_a, min_b) <= min(max_a, max_b)``; for an axis of words
   (e.g. ``mode: ["fast", "slow"]``), they share at least one value (the
   founder's answer (a) to B18's halt, 24 Dec 2026);
4. registered within ``fragmentation_window_days`` of each other, inclusive
   (90, read from the protected file through ``core.protected``).

A hypothesis with no grid has no parameter neighbourhood and is nobody's
sibling. Numbers are compared as numbers: the store gives floats back as the
text ``content_hash`` made of them (``"9.5"``), and compared as text
``"9.5" > "11.0"``. So a string counts as a number exactly when it is text the
store writes for one; any other string is a word. An axis the rule doesn't
cover -- numbers and words mixed, numbers in one hypothesis and words in the
other, or a value that is neither (a bool) -- raises ``UnorderedAxis`` rather
than being guessed at.

A **lineage** is a hypothesis with its **direct** siblings; a sibling of a
sibling is not in it. ``union_n`` is the number of distinct ``trial_key`` values
among the lineage's SEARCH trials, so the same try filed under two hypotheses
counts once. The functions read only; each takes a ``chronos_app`` connection.
"""

from __future__ import annotations

import math
import re
from datetime import timedelta
from decimal import Decimal

import psycopg

from chronos2.core.protected import load_validation
from chronos2.mnemosyne.ontology import Hypothesis, UnknownHypothesis, _hypothesis


class UnorderedAxis(ValueError):
    """A grid axis is neither all numbers nor all words, so rule 3 can't judge it."""


# The only text the store writes for a number: ``repr`` of a finite float or
# ``str`` of a finite Decimal (``core.canonical``). Python's own readers accept
# more ("1_000", "NaN", " 5"); those can only have been written as words.
_NUMBER_TEXT = re.compile(r"-?\d+(\.\d+)?([eE][-+]?\d+)?")


def _as_number(value) -> Decimal | None:
    """The value as a number, or ``None`` if it isn't one."""
    if isinstance(value, bool):
        return None
    if isinstance(value, float):
        return Decimal(repr(value)) if math.isfinite(value) else None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str) and _NUMBER_TEXT.fullmatch(value):
        return Decimal(value)
    return None


def _axis(axis: str, values) -> tuple[str, tuple | frozenset]:
    """``("number", (min, max))`` or ``("word", {values})`` for one axis."""
    numbers, words = [], []
    for v in values:
        number = _as_number(v)
        if number is not None:
            numbers.append(number)
        elif isinstance(v, str):
            words.append(v)
        else:
            raise UnorderedAxis(f"grid axis {axis!r}: {v!r} is neither a number nor a word")
    if numbers and words:
        raise UnorderedAxis(f"grid axis {axis!r} mixes numbers and words: {list(values)!r}")
    if numbers:
        return "number", (min(numbers), max(numbers))
    return "word", frozenset(words)


def _overlap(axis: str, a, b) -> bool:
    """Rule 3 on one axis: number ranges overlap, or word sets share a value."""
    (kind_a, va), (kind_b, vb) = _axis(axis, a), _axis(axis, b)
    if kind_a != kind_b:
        raise UnorderedAxis(f"grid axis {axis!r} holds numbers in one hypothesis, words in the other")
    if kind_a == "number":
        return max(va[0], vb[0]) <= min(va[1], vb[1])
    return bool(va & vb)


def window_days() -> int:
    """The protected window (V2-D31), read fresh from the protected file."""
    return load_validation().fragmentation_window_days


def are_siblings(a: Hypothesis, b: Hypothesis, days: int) -> bool:
    """The four-part rule above, for two registered hypotheses."""
    if a.hypothesis_id == b.hypothesis_id or a.grid is None or b.grid is None:
        return False
    if a.strategy_class != b.strategy_class or set(a.grid) != set(b.grid):
        return False
    if abs(a.registered_at - b.registered_at) > timedelta(days=days):
        return False
    return all(_overlap(x, a.grid[x], b.grid[x]) for x in sorted(a.grid))


def _get(conn: psycopg.Connection, hypothesis_id: str) -> Hypothesis:
    found = _hypothesis(conn, hypothesis_id)
    if found is None:
        raise UnknownHypothesis(f"no hypothesis {hypothesis_id}")
    return found


def _same_class(conn: psycopg.Connection, h: Hypothesis) -> list[Hypothesis]:
    rows = conn.execute(
        "SELECT hypothesis_id, statement, prediction, strategy_class, grid, registered_at"
        " FROM mnemosyne.hypothesis WHERE strategy_class = %s AND hypothesis_id <> %s"
        " AND grid IS NOT NULL ORDER BY hypothesis_id",
        (h.strategy_class, h.hypothesis_id),
    ).fetchall()
    return [Hypothesis(*row) for row in rows]


def siblings(conn: psycopg.Connection, hypothesis_id: str, *, days: int | None = None) -> list[str]:
    """The ids of the hypothesis's direct siblings, sorted. ``days`` defaults
    to the protected window; raises ``UnknownHypothesis``."""
    h = _get(conn, hypothesis_id)
    if h.grid is None:
        return []
    days = window_days() if days is None else days
    return sorted(o.hypothesis_id for o in _same_class(conn, h) if are_siblings(h, o, days))


def lineage(
    conn: psycopg.Connection, hypothesis_id: str, *, days: int | None = None
) -> frozenset[str]:
    """The hypothesis and its direct siblings (V2-D31, V2-D34)."""
    return frozenset([hypothesis_id, *siblings(conn, hypothesis_id, days=days)])


def count_search_keys(conn: psycopg.Connection, hypothesis_ids) -> int:
    """Distinct ``trial_key`` values among the SEARCH trials of these hypotheses."""
    (n,) = conn.execute(
        "SELECT count(DISTINCT trial_key) FROM mnemosyne.trial"
        " WHERE hypothesis_id = ANY(%s) AND kind = 'SEARCH'",
        (sorted(hypothesis_ids),),
    ).fetchone()
    return n


def union_n(conn: psycopg.Connection, hypothesis_id: str, *, days: int | None = None) -> int:
    """The lineage's honest N: each distinct SEARCH try counted once."""
    return count_search_keys(conn, lineage(conn, hypothesis_id, days=days))

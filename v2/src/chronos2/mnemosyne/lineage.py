"""Sibling hypotheses, lineages and the union N (B18, V2-D31).

Splitting one search into several "different" hypotheses gives each an easier
multiple-testing bar. This module finds the hypotheses that are really one
search, so the edge check can report the score at their combined count.

Two hypotheses are **siblings** when all four hold (B18 spec, "The rule"):

1. the same ``strategy_class``;
2. the same set of grid axis names;
3. on every axis their value ranges overlap:
   ``max(min_a, min_b) <= min(max_a, max_b)``;
4. registered within ``fragmentation_window_days`` of each other, inclusive
   (90, read from the protected file through ``core.protected``).

A hypothesis with no grid has no parameter neighbourhood and is nobody's
sibling. Grid values are compared as numbers: the store gives floats back as
the text ``content_hash`` made of them (``"9.5"``), and compared as text
``"9.5" > "11.0"``. A value that is not a number (or is a bool) has no order,
so it raises ``UnorderedAxis`` rather than being guessed at.

A **lineage** is a hypothesis with its **direct** siblings; a sibling of a
sibling is not in it. ``union_n`` is the number of distinct ``trial_key`` values
among the lineage's SEARCH trials, so the same try filed under two hypotheses
counts once. The functions read only; each takes a ``chronos_app`` connection.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal, InvalidOperation

import psycopg

from chronos2.core.protected import load_validation
from chronos2.mnemosyne.ontology import Hypothesis, UnknownHypothesis, _hypothesis


class UnorderedAxis(ValueError):
    """A grid value has no numeric order, so range overlap can't be judged."""


def _number(axis: str, value) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise UnorderedAxis(f"grid axis {axis!r}: {value!r} is not a number")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise UnorderedAxis(f"grid axis {axis!r}: {value!r} is not a number") from None
    if not number.is_finite():
        raise UnorderedAxis(f"grid axis {axis!r}: {value!r} is not a finite number")
    return number


def _ranges(h: Hypothesis) -> dict[str, tuple[Decimal, Decimal]]:
    """``{axis: (min, max)}`` of the hypothesis's grid."""
    out = {}
    for axis, values in h.grid.items():
        numbers = [_number(axis, v) for v in values]
        out[axis] = (min(numbers), max(numbers))
    return out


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
    ra, rb = _ranges(a), _ranges(b)
    return all(max(ra[x][0], rb[x][0]) <= min(ra[x][1], rb[x][1]) for x in ra)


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

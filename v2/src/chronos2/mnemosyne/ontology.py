"""Hypotheses, trials, what happened to each trial, and the honest N (B10).

The rules (B10 spec):

* a **hypothesis** is registered before any trial;
* a **trial** is registered when it starts, before it has a result, with an
  explicit ``kind``: ``SEARCH`` (one point of a sweep) or ``VERIFICATION`` (a
  check on a chosen candidate). Its row is its identity and never changes;
* what happens next is an append-only **event**: ``started`` (written in the
  same transaction as the trial row), then at most one of ``completed``,
  ``pruned``, ``errored``, ``partial`` -- the database refuses a second;
* **honest N** (``search_n``) is the number of distinct ``SEARCH`` trials
  registered under a hypothesis, whatever happened to them afterwards.
  ``VERIFICATION`` trials never count.

Registering the same hypothesis or trial twice returns the first record and
changes nothing. Every row follows B09's audit rule (``row_hash`` is
``content_hash`` of every column except ``seq`` and ``row_hash``) and gets one
journal line in the same transaction. JSON columns are stored in canonical form,
as B09's journal stores its payload, so a stored row re-hashes to its
``row_hash``: a float parameter comes back as the string ``content_hash`` turns
it into.

Every function takes a connection logged in as ``chronos_app`` in autocommit
(``chronos2.mnemosyne.db.connect``); each write is its own transaction.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from chronos2.core.canonical import canonical_json, content_hash
from chronos2.mnemosyne import ids
from chronos2.mnemosyne.db import insert_journal

TERMINAL = ("completed", "pruned", "errored", "partial")
HYPOTHESIS_PKEY = "hypothesis_pkey"  # migrations/0002: hypothesis_id text PRIMARY KEY


class UnknownHypothesis(LookupError):
    """No hypothesis with that id is registered."""


class UnknownTrial(LookupError):
    """No trial with that id is registered."""


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    statement: str
    prediction: str
    strategy_class: str
    grid: dict | None
    registered_at: datetime


@dataclass(frozen=True)
class Trial:
    trial_id: str
    trial_key: str
    hypothesis_id: str
    kind: str
    strategy_class: str
    params: dict
    dataset_hash: str
    window: tuple[datetime, datetime]
    cost_config_hash: str
    seed: int
    code_coordinate: dict
    version_id: str
    note: str | None
    registered_at: datetime


def _stored(value: Any) -> Any:
    """The canonical form a JSON column holds (B09's journal rule)."""
    return None if value is None else json.loads(canonical_json(value))


def _jsonb(value: Any) -> Jsonb | None:
    return None if value is None else Jsonb(value)


def _insert(conn: psycopg.Connection, table: str, row: dict, json_columns: tuple) -> str:
    """Insert ``row`` with its row_hash and one journal line; return the hash.
    The caller holds the transaction."""
    row_hash = content_hash(row)
    columns = list(row)
    values = [_jsonb(row[c]) if c in json_columns else row[c] for c in columns]
    conn.execute(
        f"INSERT INTO mnemosyne.{table} ({', '.join(columns)}, row_hash) "
        f"VALUES ({', '.join(['%s'] * (len(columns) + 1))})",
        (*values, row_hash),
    )
    subject = row.get("trial_id") or row["hypothesis_id"]
    insert_journal(conn, table, subject, {**row, "row_hash": row_hash})
    return row_hash


# ------------------------------------------------------------ hypotheses


def _hypothesis(conn: psycopg.Connection, hypothesis_id: str) -> Hypothesis | None:
    with conn.cursor(row_factory=dict_row) as cur:
        row = cur.execute(
            "SELECT hypothesis_id, statement, prediction, strategy_class, grid, registered_at"
            " FROM mnemosyne.hypothesis WHERE hypothesis_id = %s",
            (hypothesis_id,),
        ).fetchone()
    return None if row is None else Hypothesis(**row)


def register_hypothesis(
    conn: psycopg.Connection,
    *,
    statement: str,
    prediction: str,
    strategy_class: str,
    grid: dict | None,
) -> Hypothesis:
    """Register a hypothesis before any trial under it. ``grid`` is
    ``{axis: [values]}`` for a search, ``None`` otherwise. Registering the same
    one again returns the first record."""
    hid = ids.hypothesis_id(
        statement=statement, prediction=prediction, strategy_class=strategy_class, grid=grid
    )
    with conn.transaction():
        found = _hypothesis(conn, hid)
        if found is not None:
            return found
        row = {
            "hypothesis_id": hid,
            "statement": statement,
            "prediction": prediction,
            "strategy_class": strategy_class,
            "grid": _stored(grid),
            "registered_at": datetime.now(UTC),
        }
        try:
            with conn.transaction():  # a savepoint
                _insert(conn, "hypothesis", row, ("grid",))
        except psycopg.errors.UniqueViolation as exc:
            # Another session registered the same hypothesis between our read
            # and our insert (B22A). The id is the content hash of the idea's
            # fields, so the stored record is this idea: return it. Only the
            # primary key's violation is taken; any other error propagates.
            if exc.diag.constraint_name != HYPOTHESIS_PKEY:
                raise
            found = _hypothesis(conn, hid)
            if found is None:
                raise
            return found
    return Hypothesis(**row)


# ------------------------------------------------------------ trials

TRIAL_COLUMNS = (
    "trial_id, trial_key, hypothesis_id, kind, strategy_class, params, dataset_hash,"
    " window_start, window_end, cost_config_hash, seed, code_coordinate, version_id,"
    " note, registered_at"
)


def _trial_from(row: dict) -> Trial:
    window = (row.pop("window_start"), row.pop("window_end"))
    return Trial(**row, window=window)


def _trial(conn: psycopg.Connection, trial_id: str) -> Trial | None:
    with conn.cursor(row_factory=dict_row) as cur:
        row = cur.execute(
            f"SELECT {TRIAL_COLUMNS} FROM mnemosyne.trial WHERE trial_id = %s",
            (trial_id,),
        ).fetchone()
    return None if row is None else _trial_from(row)


def _event(conn: psycopg.Connection, trial_id: str, state: str) -> None:
    row = {"trial_id": trial_id, "state": state, "at": datetime.now(UTC)}
    _insert(conn, "trial_event", row, ())


def start_trial(
    conn: psycopg.Connection,
    *,
    hypothesis_id: str,
    kind: str,
    strategy_class: str,
    params: dict,
    dataset_hash: str,
    window: tuple[datetime, datetime],
    cost_config_hash: str,
    seed: int,
    code_coordinate: dict,
    note: str | None = None,
) -> Trial:
    """Register a trial as it starts, before it has a result, with its
    ``started`` event in the same transaction. ``kind`` has no default.

    Raises ``UnknownHypothesis`` (nothing stored) if the hypothesis is not
    registered, and ``ValueError`` for a SEARCH trial under a hypothesis with
    no grid. The same trial filed again returns the first record, note and all.
    """
    key = ids.trial_key(
        strategy_class=strategy_class,
        kind=kind,
        params=params,
        dataset_hash=dataset_hash,
        window=window,
        cost_config_hash=cost_config_hash,
        seed=seed,
        code_coordinate=code_coordinate,
    )
    tid = ids.trial_id(hypothesis_id=hypothesis_id, trial_key=key)
    if note is not None and not isinstance(note, str):
        raise ValueError("note must be a string or None")
    try:
        with conn.transaction():
            hypothesis = _hypothesis(conn, hypothesis_id)
            if hypothesis is None:
                raise UnknownHypothesis(f"no hypothesis {hypothesis_id}: register it first")
            if kind == "SEARCH" and hypothesis.grid is None:
                raise ValueError(
                    "a SEARCH trial needs a hypothesis with a grid; this one has none"
                )
            found = _trial(conn, tid)
            if found is not None:
                return found
            start, end = window
            row = {
                "trial_id": tid,
                "trial_key": key,
                "hypothesis_id": hypothesis_id,
                "kind": kind,
                "strategy_class": strategy_class,
                "params": _stored(params),
                "dataset_hash": dataset_hash,
                "window_start": start,
                "window_end": end,
                "cost_config_hash": cost_config_hash,
                "seed": seed,
                "code_coordinate": _stored(code_coordinate),
                "version_id": ids.version_id(
                    strategy_class=strategy_class, params=params, code_coordinate=code_coordinate
                ),
                "note": note,
                "registered_at": datetime.now(UTC),
            }
            _insert(conn, "trial", row, ("params", "code_coordinate"))
            _event(conn, tid, "started")
    except psycopg.errors.UniqueViolation:
        # Another session filed the same trial between our read and our insert.
        found = _trial(conn, tid)
        if found is None:
            raise
        return found
    return _trial_from(row)


def finish_trial(conn: psycopg.Connection, trial_id: str, state: str) -> None:
    """Append the trial's terminal event. A second one is refused by the
    database (``UniqueViolation``)."""
    if state not in TERMINAL:
        raise ValueError(f"state must be one of {', '.join(TERMINAL)}, got {state!r}")
    with conn.transaction():
        if _trial(conn, trial_id) is None:
            raise UnknownTrial(f"no trial {trial_id}")
        _event(conn, trial_id, state)


def state_of(conn: psycopg.Connection, trial_id: str) -> str:
    """``started`` until a terminal event exists, then that event's state."""
    row = conn.execute(
        "SELECT state FROM mnemosyne.trial_event WHERE trial_id = %s"
        " ORDER BY (state <> 'started') DESC, seq DESC LIMIT 1",
        (trial_id,),
    ).fetchone()
    if row is None:
        raise UnknownTrial(f"no trial {trial_id}")
    return row[0]


def _require_hypothesis(conn: psycopg.Connection, hypothesis_id: str) -> None:
    if _hypothesis(conn, hypothesis_id) is None:
        raise UnknownHypothesis(f"no hypothesis {hypothesis_id}")


def search_n(conn: psycopg.Connection, hypothesis_id: str) -> int:
    """Honest N: distinct SEARCH trials registered under the hypothesis,
    whatever happened to them afterwards. VERIFICATION trials never count."""
    _require_hypothesis(conn, hypothesis_id)
    (n,) = conn.execute(
        "SELECT count(DISTINCT trial_id) FROM mnemosyne.trial"
        " WHERE hypothesis_id = %s AND kind = 'SEARCH'",
        (hypothesis_id,),
    ).fetchone()
    return n


def trials_for(
    conn: psycopg.Connection, hypothesis_id: str, kind: str | None = None
) -> list[Trial]:
    """The hypothesis's trials in the order they were registered; only one
    kind if ``kind`` is given."""
    _require_hypothesis(conn, hypothesis_id)
    query = f"SELECT {TRIAL_COLUMNS} FROM mnemosyne.trial WHERE hypothesis_id = %s"
    args: tuple = (hypothesis_id,)
    if kind is not None:
        query += " AND kind = %s"
        args += (ids.check_kind(kind),)
    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute(query + " ORDER BY seq", args).fetchall()
    return [_trial_from(row) for row in rows]

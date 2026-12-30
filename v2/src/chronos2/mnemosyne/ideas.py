"""Each idea's place in the one stream of ideas, and its outcome (B43, V2-D64).

The pass mark that tightens with the number of ideas tested (reshaped LOND,
B47) needs two numbers per idea, both fixed **before the idea's first result
exists**:

* ``seq``, its place ``t`` in the stream: 1, 2, 3, ... with no gap;
* ``passes_before``, ``R``: how many ideas had passed (an outcome with
  ``lond_pass`` true) when it entered.

An idea is a hypothesis (B10). It enters the stream at its first run on real
price history: the screening runners (``chronos2.screen.run``) call ``enter``
before their first trial. ``enter`` is idempotent: a second call returns the
stored row. Nothing is ever removed or changed; an idea dropped before any
decision keeps its place and is closed with ``close`` (``lond_pass`` false,
``p_idea`` 1). B47 writes real outcomes with ``record_outcome``; this module
stores no pass mark and reads no protected file.

**The lock.** ``enter`` and ``record_outcome`` take one transaction-level
advisory lock, so places are handed out one at a time and ``R`` is read
consistently. It is an advisory lock rather than ``LOCK TABLE`` because
``chronos_app`` holds only INSERT and SELECT (B09): a self-conflicting table
lock needs UPDATE or DELETE rights, which would change B09's refusal codes. The
database checks every insert again (``0009``'s trigger), so a row written
around the lock can't skip or repeat a place.

Every row follows B09's audit rule (``row_hash`` is ``content_hash`` of every
column except ``seq`` and ``row_hash``) and gets one journal line in the same
transaction. Functions take a ``chronos_app`` connection in autocommit.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime

import psycopg
from psycopg.rows import dict_row

from chronos2.core.canonical import content_hash
from chronos2.mnemosyne.db import insert_journal

LOCK_KEY = 4_300_000_064  # pg_advisory_xact_lock key for the idea stream (B43, V2-D64)
SYNTHETIC = "synthetic"  # the source B19's made-up markets and test fixtures are stored under


@dataclass(frozen=True)
class Place:
    hypothesis_id: str
    seq: int
    passes_before: int
    entered_at: datetime


@dataclass(frozen=True)
class AuditFinding:
    trial_id: str
    hypothesis_id: str
    problem: str


def counts_as_real(sources) -> bool:
    """A run counts unless every series it reads is stored as synthetic."""
    sources = list(sources)
    if not sources:
        raise ValueError("a run reads at least one series")
    return not all(source == SYNTHETIC for source in sources)


def _insert(conn, table: str, row: dict, seq: int | None = None) -> None:
    """Insert ``row`` (every column but seq and row_hash) with its hash and a
    journal line. The caller holds the transaction."""
    row_hash = content_hash(row)
    columns = list(row) + ([] if seq is None else ["seq"])
    values = list(row.values()) + ([] if seq is None else [seq])
    conn.execute(
        f"INSERT INTO mnemosyne.{table} ({', '.join(columns)}, row_hash)"
        f" VALUES ({', '.join(['%s'] * (len(columns) + 1))})",
        (*values, row_hash),
    )
    payload = {**row, "row_hash": row_hash, **({} if seq is None else {"seq": seq})}
    insert_journal(conn, table, row["hypothesis_id"], payload)


def place_of(conn: psycopg.Connection, hypothesis_id: str) -> Place | None:
    """The idea's stored place, or ``None`` if it has not entered the stream."""
    with conn.cursor(row_factory=dict_row) as cur:
        row = cur.execute(
            "SELECT hypothesis_id, seq, passes_before, entered_at"
            " FROM mnemosyne.idea_sequence WHERE hypothesis_id = %s",
            (hypothesis_id,),
        ).fetchone()
    return None if row is None else Place(**row)


def enter(conn: psycopg.Connection, hypothesis_id: str) -> Place:
    """Give the idea the next place, with ``R`` read now; or return its stored
    place. Raises ``psycopg.errors.ForeignKeyViolation`` for an unknown
    hypothesis."""
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_KEY,))
        found = place_of(conn, hypothesis_id)
        if found is not None:
            return found
        (seq,) = conn.execute(
            "SELECT coalesce(max(seq), 0) + 1 FROM mnemosyne.idea_sequence"
        ).fetchone()
        (passes,) = conn.execute(
            "SELECT count(*) FROM mnemosyne.idea_outcome WHERE lond_pass"
        ).fetchone()
        row = {
            "hypothesis_id": hypothesis_id,
            "passes_before": passes,
            "entered_at": datetime.now(UTC),
        }
        _insert(conn, "idea_sequence", row, seq=seq)
    return Place(hypothesis_id, seq, passes, row["entered_at"])


def record_outcome(
    conn: psycopg.Connection,
    hypothesis_id: str,
    *,
    lond_pass: bool,
    p_idea: float,
    config_hash: str | None,
    reason: str | None = None,
) -> None:
    """Store the idea's one outcome (B47 calls this). A second outcome is
    refused by the database (``UniqueViolation``, 23505); an idea with no
    place by its foreign key (23503)."""
    if type(lond_pass) is not bool:
        raise ValueError("lond_pass must be a bool")
    p = float(p_idea)
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"p_idea must lie in [0, 1], got {p_idea!r}")
    row = {
        "hypothesis_id": hypothesis_id,
        "lond_pass": lond_pass,
        "p_idea": p,
        "config_hash": config_hash,
        "reason": reason,
        "decided_at": datetime.now(UTC),
    }
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_KEY,))
        _insert(conn, "idea_outcome", row)


def close(conn: psycopg.Connection, hypothesis_id: str, reason: str) -> None:
    """Drop an idea before any decision: it keeps its place and counts as not
    passed (p = 1)."""
    record_outcome(conn, hypothesis_id, lond_pass=False, p_idea=1.0, config_hash=None, reason=reason)


def audit(conn: psycopg.Connection) -> list[AuditFinding]:
    """Every stored footprint under a hypothesis with no place whose trial does
    not declare synthetic-only sources. The screening runners write the sources
    a trial read into its note (``{"screen": {"sources": [...]}}``); a trial
    without that declaration counts as real, the stricter reading. A guard
    rail, not a wall: it finds real data labelled to dodge the count only when
    the label is missing or says so."""
    rows = conn.execute(
        "SELECT t.trial_id, t.hypothesis_id, t.note FROM mnemosyne.trial_footprint f"
        " JOIN mnemosyne.trial t USING (trial_id)"
        " LEFT JOIN mnemosyne.idea_sequence s USING (hypothesis_id)"
        " WHERE s.hypothesis_id IS NULL ORDER BY t.seq"
    ).fetchall()
    found = []
    for trial_id, hypothesis_id, note in rows:
        if not counts_as_real(_sources(note) or ["unknown"]):
            continue
        found.append(AuditFinding(trial_id, hypothesis_id, "real data read by an idea with no place"))
    return found


def _sources(note: str | None) -> list[str]:
    try:
        sources = json.loads(note)["screen"]["sources"]
    except (TypeError, ValueError, KeyError):
        return []
    return [s for s in sources if isinstance(s, str)] if isinstance(sources, list) else []

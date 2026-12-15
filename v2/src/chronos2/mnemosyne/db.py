"""Connections and the journal, Mnemosyne's audit trail (B09).

``connect`` logs in **as** the role (``chronos_app`` for code), rather than
logging in as someone stronger and ``SET ROLE``-ing down, which the session
could undo with ``RESET ROLE``. Connections are in autocommit and in UTC: a
write commits on its own unless the caller wraps it in ``conn.transaction()``,
and a write inside one joins that transaction.

``insert_journal`` hashes ``{at, kind, subject, payload}`` with B01's
``content_hash`` and stores the payload **in that canonical form** (Decimals,
floats and datetimes become the strings ``content_hash`` turns them into), so
the stored row re-hashes to the same value -- which is what ``audit()`` checks.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from chronos2.core.canonical import canonical_json, content_hash


def connect(dsn: str, role: str) -> psycopg.Connection:
    """Log in to ``dsn``'s server and database as ``role``."""
    conn = psycopg.connect(dsn, user=role, autocommit=True)
    conn.execute("SET TIME ZONE 'UTC'")
    return conn


@dataclass(frozen=True)
class JournalEntry:
    seq: int
    at: datetime
    kind: str
    subject: str
    payload: Any
    row_hash: str


def insert_journal(
    conn: psycopg.Connection,
    kind: str,
    subject: str,
    payload: Any,
    *,
    at: datetime | None = None,
) -> JournalEntry:
    """Append one journal line. ``at`` defaults to now; given, it must be UTC."""
    at = datetime.now(UTC) if at is None else at
    if not (isinstance(kind, str) and isinstance(subject, str) and isinstance(at, datetime)):
        raise TypeError("kind and subject must be str, and at a datetime")
    row_hash = content_hash({"at": at, "kind": kind, "subject": subject, "payload": payload})
    stored = json.loads(canonical_json(payload))
    with conn.transaction():
        (seq,) = conn.execute(
            "INSERT INTO mnemosyne.journal (at, kind, subject, payload, row_hash) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING seq",
            (at, kind, subject, Jsonb(stored), row_hash),
        ).fetchone()
    return JournalEntry(seq, at, kind, subject, stored, row_hash)

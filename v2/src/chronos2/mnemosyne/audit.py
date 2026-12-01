"""The audit: catches what gets past the database's own rules (B09).

A superuser, or the owner, can switch the append-only triggers off, change or
delete a row, and switch them back on. ``audit`` finds that afterwards: for
every append-only table (every table carrying ``make_append_only``'s row
trigger) it recomputes each ``row_hash`` and looks for gaps in ``seq``.

The rule a table must follow to be audited: ``row_hash`` is ``content_hash`` of
the row as a dict of **every column except ``seq`` and ``row_hash``**, keyed by
column name. For the journal that is ``{at, kind, subject, payload}``. An
append-only table with no ``row_hash`` is itself a finding.

A gap is a ``seq`` missing between 1 and the table's high-water mark: its
largest ``seq`` or, if higher, the last value its sequence handed out -- which
is how a deleted *last* row shows. A gap is a reason to look, not proof of a
deletion: a rolled-back insert also uses up a sequence value.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from chronos2.core.canonical import content_hash

APPEND_ONLY_TABLES = """
SELECT n.nspname, c.relname,
       array(SELECT a.attname::text FROM pg_attribute a
             WHERE a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped)
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE t.tgname = 'append_only_row' AND NOT t.tgisinternal
ORDER BY 1, 2
"""


@dataclass(frozen=True)
class Finding:
    table: str  # schema-qualified
    problem: str  # "hash_mismatch" | "seq_gap" | "no_row_hash"
    seq: int | None  # the changed row, or the first missing seq of a gap
    detail: str


def audit(conn: psycopg.Connection) -> list[Finding]:
    """Every mismatch and gap in every append-only table; empty if none."""
    findings: list[Finding] = []
    for schema, name, columns in conn.execute(APPEND_ONLY_TABLES).fetchall():
        table, ident = f"{schema}.{name}", sql.Identifier(schema, name)
        if "row_hash" in columns:
            findings += _hashes(conn, table, ident, ordered="seq" in columns)
        else:
            findings.append(Finding(table, "no_row_hash", None, "nothing to recompute"))
        if "seq" in columns:
            findings += _gaps(conn, table, ident)
    return findings


def _utc(value):
    # Only aware datetimes: converting a naive one would read the local clock.
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(UTC)
    return value


def _hashes(conn, table: str, ident: sql.Identifier, ordered: bool) -> list[Finding]:
    query = sql.SQL("SELECT * FROM {}").format(ident)
    if ordered:
        query += sql.SQL(" ORDER BY seq")
    found: list[Finding] = []
    with conn.cursor(row_factory=dict_row) as cur:
        for row in cur.execute(query):
            stored = row.pop("row_hash")
            seq = row.pop("seq", None)
            if content_hash({k: _utc(v) for k, v in row.items()}) != stored:
                found.append(Finding(table, "hash_mismatch", seq, f"stored {stored}"))
    return found


def _gaps(conn, table: str, ident: sql.Identifier) -> list[Finding]:
    seqs = [s for (s,) in conn.execute(sql.SQL("SELECT seq FROM {} ORDER BY seq").format(ident))]
    high = seqs[-1] if seqs else 0
    (sequence,) = conn.execute(
        "SELECT pg_get_serial_sequence(%s, 'seq')", (ident.as_string(conn),)
    ).fetchone()
    if sequence is not None:
        last_value, is_called = conn.execute(
            sql.SQL("SELECT last_value, is_called FROM {}").format(sql.SQL(sequence))
        ).fetchone()
        if is_called:
            high = max(high, last_value)
    found: list[Finding] = []
    previous = 0
    for seq in [*seqs, high + 1]:
        if seq > previous + 1:
            found.append(
                Finding(table, "seq_gap", previous + 1, f"seq {previous + 1} to {seq - 1} missing")
            )
        previous = seq
    return found

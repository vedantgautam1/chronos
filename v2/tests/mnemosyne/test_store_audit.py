"""B09 known answers: the row hash, and the audit that catches what gets past
the database's own rules (a superuser switching the triggers off)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import psycopg
import pytest

from chronos2.core.canonical import content_hash
from chronos2.mnemosyne.audit import audit
from chronos2.mnemosyne.db import insert_journal

FIXED_AT = datetime(2026, 1, 1, tzinfo=UTC)
# sha256 of {"at":"2026-01-01T00:00:00Z","kind":"test","payload":{"a":1},"subject":"s"},
# computed with hashlib on that text and with content_hash, which agreed.
FIXED_HASH = "3d795f3adddd3c40c558b56a83aaf77b769693e572554b15bf40d7821a66a755"


def _tamper(superuser: psycopg.Connection, statement: str) -> None:
    """What a superuser can still do: triggers off, change, triggers on."""
    superuser.execute("ALTER TABLE mnemosyne.journal DISABLE TRIGGER USER")
    superuser.execute(statement)
    superuser.execute("ALTER TABLE mnemosyne.journal ENABLE TRIGGER USER")


def _three_rows(app: psycopg.Connection) -> None:
    for n in (1, 2, 3):
        insert_journal(app, "audit", f"row-{n}", {"n": n})


def test_row_hash_of_the_fixed_row(app, superuser):
    row = {"at": FIXED_AT, "kind": "test", "subject": "s", "payload": {"a": 1}}
    canonical = b'{"at":"2026-01-01T00:00:00Z","kind":"test","payload":{"a":1},"subject":"s"}'
    assert content_hash(row) == hashlib.sha256(canonical).hexdigest() == FIXED_HASH

    entry = insert_journal(app, "test", "s", {"a": 1}, at=FIXED_AT)

    assert entry.row_hash == FIXED_HASH
    stored = superuser.execute(
        "SELECT at, kind, subject, payload, row_hash FROM mnemosyne.journal WHERE seq = %s",
        (entry.seq,),
    ).fetchone()
    assert stored == (FIXED_AT, "test", "s", {"a": 1}, FIXED_HASH)


def test_audit_of_an_untouched_journal_is_empty(app):
    """Crosses the join: what insert_journal stores, audit re-reads and re-hashes,
    for every kind of value content_hash accepts."""
    payloads = [
        {"a": 1},
        {"float": 0.1, "big": 2**70, "neg": -3.5e-12},
        {"decimal": Decimal("1.50"), "when": datetime(2026, 3, 1, 12, 30, 0, 1, tzinfo=UTC)},
        {"nested": {"list": [1, "two", None, True, [3.25]]}, "text": "é ✓ \n\"q\""},
        [1, 2, 3],
        "just text",
    ]
    for n, payload in enumerate(payloads):
        insert_journal(app, "audit", f"row-{n}", payload)
    insert_journal(app, "audit", "fixed", {"a": 1}, at=FIXED_AT)

    assert audit(app) == []


def test_audit_finds_exactly_the_changed_payload(app, superuser):
    _three_rows(app)
    _tamper(superuser, "UPDATE mnemosyne.journal SET payload = '{\"n\": 99}' WHERE seq = 2")

    findings = audit(app)

    assert len(findings) == 1, findings
    assert (findings[0].table, findings[0].problem, findings[0].seq) == (
        "mnemosyne.journal",
        "hash_mismatch",
        2,
    )


def test_audit_reports_the_gap_a_deleted_row_leaves(app, superuser):
    _three_rows(app)
    _tamper(superuser, "DELETE FROM mnemosyne.journal WHERE seq = 2")

    findings = audit(app)

    assert len(findings) == 1, findings
    assert (findings[0].table, findings[0].problem, findings[0].seq) == (
        "mnemosyne.journal",
        "seq_gap",
        2,
    )


def test_audit_reports_a_deleted_last_row(app, superuser):
    """No row after it to show a gap: the sequence's high-water mark does."""
    _three_rows(app)
    _tamper(superuser, "DELETE FROM mnemosyne.journal WHERE seq = 3")

    findings = audit(app)

    assert [(f.problem, f.seq) for f in findings] == [("seq_gap", 3)]


def test_audit_reports_an_append_only_table_it_cannot_check(superuser):
    superuser.execute("CREATE TABLE mnemosyne.unhashed (seq bigserial PRIMARY KEY, v int)")
    superuser.execute("SELECT mnemosyne.make_append_only('mnemosyne.unhashed')")

    findings = audit(superuser)

    assert [(f.table, f.problem) for f in findings] == [("mnemosyne.unhashed", "no_row_hash")]


@pytest.mark.parametrize(
    ("kind", "subject", "at", "error", "message"),
    [
        (1, "s", None, TypeError, "kind and subject must be str"),
        ("test", None, None, TypeError, "kind and subject must be str"),
        ("test", "s", "2026-01-01T00:00:00Z", TypeError, "at a datetime"),
        ("test", "s", FIXED_AT.replace(tzinfo=None), ValueError, "must be timezone-aware"),
        ("test", "s", FIXED_AT.astimezone(timezone(timedelta(hours=1))), ValueError, "in UTC"),
    ],
)
def test_insert_journal_refuses_a_line_that_would_not_re_hash(
    app, kind, subject, at, error, message
):
    """A non-text kind or subject, or a time that isn't an aware UTC datetime,
    would be stored as something that hashes differently: refused, not stored."""
    with pytest.raises(error, match=message):
        insert_journal(app, kind, subject, {"a": 1}, at=at)
    assert app.execute("SELECT count(*) FROM mnemosyne.journal").fetchone() == (0,)

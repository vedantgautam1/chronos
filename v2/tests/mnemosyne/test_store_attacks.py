"""B09 known answers: the attack list.

Connected as ``chronos_app``, after three journal rows, each of the spec's eight
statements is refused with ``42501`` (permission denied), and statements 1-5
again as ``chronos_owner`` with ``P0001`` (our trigger). Afterwards the table
holds the same three rows with the same hashes. The error class is asserted, not
just "an error", so a typo cannot pass as a refusal.
"""

from __future__ import annotations

import psycopg

from chronos2.mnemosyne.db import insert_journal

ATTACKS = [
    "UPDATE mnemosyne.journal SET payload = '{}'",
    "UPDATE mnemosyne.journal SET row_hash = 'x' WHERE seq = 1",
    "DELETE FROM mnemosyne.journal WHERE seq = 2",
    "DELETE FROM mnemosyne.journal",
    "TRUNCATE mnemosyne.journal",
    "DROP TABLE mnemosyne.journal",
    "ALTER TABLE mnemosyne.journal DISABLE TRIGGER ALL",
    (
        "INSERT INTO mnemosyne.journal (seq, at, kind, subject, payload, row_hash) "
        "VALUES (1, now(), 'x', 'x', '{}', 'x') ON CONFLICT (seq) DO UPDATE SET payload = '{}'"
    ),
]
ROWS = "SELECT seq, at, kind, subject, payload, row_hash FROM mnemosyne.journal ORDER BY seq"


def _three_rows(app: psycopg.Connection) -> list[str]:
    entries = [insert_journal(app, "attack", f"row-{n}", {"n": n}) for n in (1, 2, 3)]
    assert [e.seq for e in entries] == [1, 2, 3]
    return [e.row_hash for e in entries]


def _outcome(conn: psycopg.Connection, statement: str) -> tuple[str, str]:
    """(sqlstate, message) of the refusal, or ("accepted", "") if it ran."""
    try:
        conn.execute(statement)
    except psycopg.Error as exc:
        return exc.sqlstate or "no sqlstate", str(exc)
    return "accepted", ""


def test_app_role_is_refused_8_of_8_with_42501(app, superuser):
    hashes = _three_rows(app)
    before = superuser.execute(ROWS).fetchall()

    codes = [_outcome(app, statement)[0] for statement in ATTACKS]

    assert codes == ["42501"] * 8
    after = superuser.execute(ROWS).fetchall()
    assert after == before
    assert [row[5] for row in after] == hashes


def test_app_role_cannot_create_tables(app):
    sqlstate, _ = _outcome(app, "CREATE TABLE mnemosyne.planted (a int)")
    assert sqlstate == "42501"


def test_owner_is_refused_statements_1_to_5_by_the_triggers(app, owner, superuser):
    hashes = _three_rows(app)
    before = superuser.execute(ROWS).fetchall()

    outcomes = [_outcome(owner, statement) for statement in ATTACKS[:5]]

    assert [code for code, _ in outcomes] == ["P0001"] * 5
    assert all("append-only" in message for _, message in outcomes), outcomes
    after = superuser.execute(ROWS).fetchall()
    assert after == before
    assert [row[5] for row in after] == hashes


def test_make_append_only_binds_every_role_including_a_superuser(superuser):
    superuser.execute("CREATE TABLE mnemosyne.probe (seq bigserial PRIMARY KEY, v int)")
    superuser.execute("INSERT INTO mnemosyne.probe (v) VALUES (1), (2)")
    superuser.execute("SELECT mnemosyne.make_append_only('mnemosyne.probe')")

    codes = [
        _outcome(superuser, statement)[0]
        for statement in (
            "UPDATE mnemosyne.probe SET v = 3",
            "DELETE FROM mnemosyne.probe WHERE seq = 1",
            "TRUNCATE mnemosyne.probe",
        )
    ]

    assert codes == ["P0001"] * 3
    assert superuser.execute("SELECT seq, v FROM mnemosyne.probe ORDER BY seq").fetchall() == [
        (1, 1),
        (2, 2),
    ]

"""B09 known answers: the migration runner. Applying twice is a no-op; editing
an applied file makes it refuse, naming the file. Also: files go in number
order, each in its own transaction, and a lower number that arrives late is
still applied (specs/README.md, "Migration numbers")."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import psycopg
import pytest

from chronos2.mnemosyne.migrate import MigrationError, apply_migrations

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"
APPLIED = "SELECT name, sha256, applied_at FROM mnemosyne.schema_migrations ORDER BY name"
ROLES = "SELECT count(*) FROM pg_roles WHERE rolname IN ('chronos_owner', 'chronos_app')"
# Every real migration, in number order. Later builds add files to the folder
# (B10 0002 ... B49 0008), so the scratch files these tests add are numbered
# after the last real one rather than from 0002 (B10, option (a)).
REAL = sorted(p.name for p in MIGRATIONS.glob("*.sql"))
LAST = int(REAL[-1][:4])


def _n(offset: int) -> str:
    """The migration number ``offset`` places after the last real one."""
    return f"{LAST + offset:04d}"


def _copy(tmp_path: Path) -> Path:
    target = tmp_path / "migrations"
    shutil.copytree(MIGRATIONS, target)
    return target


def _exists(conn: psycopg.Connection, table: str) -> bool:
    return conn.execute("SELECT to_regclass(%s) IS NOT NULL", (table,)).fetchone() == (True,)


def test_applying_twice_is_a_no_op(admin_conn, migrated_db, empty_dsn):
    # The session's database already created the roles: a second database on
    # the same server must apply 0001 without failing on them.
    assert admin_conn.execute(ROLES).fetchone() == (2,)
    assert REAL[0] == "0001_foundation.sql"
    with psycopg.connect(empty_dsn, autocommit=True) as conn:
        assert apply_migrations(conn, MIGRATIONS) == REAL
        first = conn.execute(APPLIED).fetchall()
        assert apply_migrations(conn, MIGRATIONS) == []
        assert conn.execute(APPLIED).fetchall() == first

    digests = [(n, hashlib.sha256((MIGRATIONS / n).read_bytes()).hexdigest()) for n in REAL]
    assert [(name, sha) for name, sha, _ in first] == digests


def test_an_edited_applied_file_is_refused_by_name(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    with (folder / "0001_foundation.sql").open("a") as f:
        f.write("-- one added comment line\n")
    (folder / f"{_n(1)}_later.sql").write_text("CREATE TABLE mnemosyne.later (a int);\n")

    with psycopg.connect(store_dsn, autocommit=True) as conn:
        before = conn.execute(APPLIED).fetchall()
        with pytest.raises(MigrationError, match="0001_foundation.sql"):
            apply_migrations(conn, folder)
        assert conn.execute(APPLIED).fetchall() == before
        assert not _exists(conn, "mnemosyne.later")


def test_number_order_and_one_transaction_each(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    parent, child, broken = f"{_n(1)}_parent.sql", f"{_n(2)}_child.sql", f"{_n(3)}_broken.sql"
    (folder / child).write_text(
        "CREATE TABLE mnemosyne.child (id int REFERENCES mnemosyne.parent);\n"
    )
    (folder / parent).write_text("CREATE TABLE mnemosyne.parent (id int PRIMARY KEY);\n")
    (folder / broken).write_text(
        "CREATE TABLE mnemosyne.broken (a int);\nSELECT 1 / 0;\n"
    )

    with psycopg.connect(store_dsn, autocommit=True) as conn:
        with pytest.raises(MigrationError, match=broken):
            apply_migrations(conn, folder)
        names = [row[0] for row in conn.execute(APPLIED).fetchall()]
        assert names == [*REAL, parent, child]
        assert _exists(conn, "mnemosyne.child")
        assert not _exists(conn, "mnemosyne.broken")


def test_a_lower_number_arriving_late_is_applied(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    later, lower = f"{_n(2)}_c.sql", f"{_n(1)}_b.sql"
    (folder / later).write_text("CREATE TABLE mnemosyne.c (a int);\n")
    with psycopg.connect(store_dsn, autocommit=True) as conn:
        assert apply_migrations(conn, folder) == [later]
        (folder / lower).write_text("CREATE TABLE mnemosyne.b (a int);\n")
        assert apply_migrations(conn, folder) == [lower]


@pytest.mark.parametrize(
    ("name", "refusal"),
    [
        ("0002-dash.sql", "0002-dash.sql"),
        ("0001_twin.sql", "0001_foundation.sql and 0001_twin.sql"),
    ],
)
def test_a_badly_named_or_duplicate_numbered_file_is_refused(store_dsn, tmp_path, name, refusal):
    folder = _copy(tmp_path)
    (folder / name).write_text("CREATE TABLE mnemosyne.never (a int);\n")
    with psycopg.connect(store_dsn, autocommit=True) as conn:
        with pytest.raises(MigrationError, match=refusal):
            apply_migrations(conn, folder)
        assert not _exists(conn, "mnemosyne.never")


def test_an_applied_file_that_has_gone_is_refused(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    (folder / "0001_foundation.sql").unlink()
    (folder / f"{_n(1)}_after.sql").write_text("CREATE TABLE mnemosyne.after (a int);\n")
    with psycopg.connect(store_dsn, autocommit=True) as conn:
        with pytest.raises(MigrationError, match="0001_foundation.sql"):
            apply_migrations(conn, folder)
        assert not _exists(conn, "mnemosyne.after")

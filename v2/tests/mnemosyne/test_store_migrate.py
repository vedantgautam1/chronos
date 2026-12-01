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
    with psycopg.connect(empty_dsn, autocommit=True) as conn:
        assert apply_migrations(conn, MIGRATIONS) == ["0001_foundation.sql"]
        first = conn.execute(APPLIED).fetchall()
        assert apply_migrations(conn, MIGRATIONS) == []
        assert conn.execute(APPLIED).fetchall() == first

    digest = hashlib.sha256((MIGRATIONS / "0001_foundation.sql").read_bytes()).hexdigest()
    assert [(name, sha) for name, sha, _ in first] == [("0001_foundation.sql", digest)]


def test_an_edited_applied_file_is_refused_by_name(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    with (folder / "0001_foundation.sql").open("a") as f:
        f.write("-- one added comment line\n")
    (folder / "0002_later.sql").write_text("CREATE TABLE mnemosyne.later (a int);\n")

    with psycopg.connect(store_dsn, autocommit=True) as conn:
        before = conn.execute(APPLIED).fetchall()
        with pytest.raises(MigrationError, match="0001_foundation.sql"):
            apply_migrations(conn, folder)
        assert conn.execute(APPLIED).fetchall() == before
        assert not _exists(conn, "mnemosyne.later")


def test_number_order_and_one_transaction_each(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    (folder / "0003_child.sql").write_text(
        "CREATE TABLE mnemosyne.child (id int REFERENCES mnemosyne.parent);\n"
    )
    (folder / "0002_parent.sql").write_text("CREATE TABLE mnemosyne.parent (id int PRIMARY KEY);\n")
    (folder / "0004_broken.sql").write_text(
        "CREATE TABLE mnemosyne.broken (a int);\nSELECT 1 / 0;\n"
    )

    with psycopg.connect(store_dsn, autocommit=True) as conn:
        with pytest.raises(MigrationError, match="0004_broken.sql"):
            apply_migrations(conn, folder)
        names = [row[0] for row in conn.execute(APPLIED).fetchall()]
        assert names == ["0001_foundation.sql", "0002_parent.sql", "0003_child.sql"]
        assert _exists(conn, "mnemosyne.child")
        assert not _exists(conn, "mnemosyne.broken")


def test_a_lower_number_arriving_late_is_applied(store_dsn, tmp_path):
    folder = _copy(tmp_path)
    (folder / "0003_c.sql").write_text("CREATE TABLE mnemosyne.c (a int);\n")
    with psycopg.connect(store_dsn, autocommit=True) as conn:
        assert apply_migrations(conn, folder) == ["0003_c.sql"]
        (folder / "0002_b.sql").write_text("CREATE TABLE mnemosyne.b (a int);\n")
        assert apply_migrations(conn, folder) == ["0002_b.sql"]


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
    (folder / "0002_after.sql").write_text("CREATE TABLE mnemosyne.after (a int);\n")
    with psycopg.connect(store_dsn, autocommit=True) as conn:
        with pytest.raises(MigrationError, match="0001_foundation.sql"):
            apply_migrations(conn, folder)
        assert not _exists(conn, "mnemosyne.after")

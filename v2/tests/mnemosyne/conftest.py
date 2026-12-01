"""Fixtures for the Mnemosyne tests: a throwaway Postgres database per session.

Fixtures only: no ``pytest_*`` hooks, no autouse, nothing that changes which
tests run (specs/README.md builder rule 5).

``CHRONOS2_TEST_DSN`` names a Postgres **superuser** connection (default
``postgresql://postgres@localhost:5432/postgres``). The session creates a
database ``chronos2_test_<random>``, applies every migration to it, and drops it
at the end. A test that needs a known starting state gets its own copy of that
migrated database (``CREATE DATABASE … TEMPLATE``), dropped when the test ends,
because the store is append-only: one test's rows, or one test's deliberate
tampering, cannot be cleaned out for the next.

If Postgres can't be reached the tests **fail** with a one-line instruction.
They never skip.

``chronos2.mnemosyne`` is imported inside the fixtures that need it, not at the
top: step 1 of B09 commits this harness before the package exists.
"""

from __future__ import annotations

import itertools
import os
import secrets
from pathlib import Path

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

DEFAULT_DSN = "postgresql://postgres@localhost:5432/postgres"
MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"
UNREACHABLE = (
    "Postgres is not reachable at {dsn} ({why}). Start it (CI: the postgres:16 "
    "service; cloud: pg_ctlcluster 16 main start; Mac: the handbook §5) and set "
    "CHRONOS2_TEST_DSN."
)
_copies = itertools.count(1)


def _dsn() -> str:
    return os.environ.get("CHRONOS2_TEST_DSN", DEFAULT_DSN)


def _dsn_for(dbname: str) -> str:
    return make_conninfo(_dsn(), dbname=dbname)


def _create(admin: psycopg.Connection, name: str, template: str | None = None) -> None:
    query = sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name))
    if template:
        query += sql.SQL(" TEMPLATE {}").format(sql.Identifier(template))
    admin.execute(query)


def _drop(admin: psycopg.Connection, name: str) -> None:
    admin.execute(
        sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
    )


@pytest.fixture(scope="session")
def admin_conn():
    dsn = _dsn()
    why = None
    try:
        conn = psycopg.connect(dsn, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:
        why = " ".join(str(exc).split()) or type(exc).__name__
    if why is not None:  # failed outside the except block, so no chained traceback
        pytest.fail(UNREACHABLE.format(dsn=dsn, why=why), pytrace=False)
    (is_super,) = conn.execute(
        "SELECT rolsuper FROM pg_roles WHERE rolname = current_user"
    ).fetchone()
    if not is_super:
        conn.close()
        pytest.fail(f"CHRONOS2_TEST_DSN ({dsn}) must name a superuser.", pytrace=False)
    yield conn
    conn.close()


@pytest.fixture(scope="session")
def session_db(admin_conn):
    name = f"chronos2_test_{secrets.token_hex(4)}"
    _create(admin_conn, name)
    yield name
    _drop(admin_conn, name)


@pytest.fixture(scope="session")
def session_dsn(session_db):
    return _dsn_for(session_db)


@pytest.fixture(scope="session")
def migrated_db(session_db, session_dsn):
    from chronos2.mnemosyne.migrate import apply_migrations

    with psycopg.connect(session_dsn, autocommit=True) as conn:
        apply_migrations(conn, MIGRATIONS)
    return session_db


@pytest.fixture
def store_dsn(admin_conn, migrated_db):
    """A private copy of the migrated database, for one test."""
    name = f"{migrated_db}_{next(_copies)}"
    _create(admin_conn, name, template=migrated_db)
    yield _dsn_for(name)
    _drop(admin_conn, name)


@pytest.fixture
def empty_dsn(admin_conn, session_db):
    """A new database with no migrations applied, for one test."""
    name = f"{session_db}_{next(_copies)}"
    _create(admin_conn, name)
    yield _dsn_for(name)
    _drop(admin_conn, name)


@pytest.fixture
def superuser(store_dsn):
    with psycopg.connect(store_dsn, autocommit=True) as conn:
        conn.execute("SET TIME ZONE 'UTC'")
        yield conn


@pytest.fixture
def app(store_dsn):
    from chronos2.mnemosyne.db import connect

    with connect(store_dsn, "chronos_app") as conn:
        yield conn


@pytest.fixture
def owner(store_dsn):
    from chronos2.mnemosyne.db import connect

    with connect(store_dsn, "chronos_owner") as conn:
        yield conn

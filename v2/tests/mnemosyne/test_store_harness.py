"""B09 step 1: the test harness reaches Postgres, creates and drops a database,
and fails -- never skips -- when Postgres isn't there."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql

V2 = Path(__file__).resolve().parents[2]


def _exists(admin: psycopg.Connection, name: str) -> bool:
    row = admin.execute("SELECT count(*) FROM pg_database WHERE datname = %s", (name,))
    return row.fetchone() == (1,)


def test_connects_creates_and_drops_a_database(admin_conn, session_db, session_dsn):
    assert session_db.startswith("chronos2_test_")
    assert _exists(admin_conn, session_db)
    with psycopg.connect(session_dsn) as conn:
        assert conn.execute("SELECT current_database()").fetchone() == (session_db,)

    probe = f"{session_db}_probe"
    admin_conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(probe)))
    assert _exists(admin_conn, probe)
    admin_conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(probe)))
    assert not _exists(admin_conn, probe)


def test_unreachable_postgres_fails_with_one_line_and_never_skips():
    """Runs the test above in a child pytest pointed at a closed port."""
    dsn = "postgresql://postgres@127.0.0.1:1/postgres"
    target = "tests/mnemosyne/test_store_harness.py::test_connects_creates_and_drops_a_database"
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", target],
        check=False,
        cwd=V2,
        env={**os.environ, "CHRONOS2_TEST_DSN": dsn},
        capture_output=True,
        text=True,
        timeout=120,
    )
    out = done.stdout + done.stderr
    assert done.returncode != 0, out
    assert "skipped" not in out, out
    assert out.splitlines()[-1].startswith("1 error in "), out
    lines = [ln for ln in out.splitlines() if f"Postgres is not reachable at {dsn} (" in ln]
    assert lines, out
    assert lines[0].rstrip().endswith("and set CHRONOS2_TEST_DSN."), out

"""B09A known answers: the migration runner's fixes from Codex's review of #84.

* A missing or empty migrations folder is refused, naming the folder, before
  any statement reaches the database (Codex, ``migrate.py:23``).
* A connection without autocommit is refused before any statement is sent
  (Codex, ``migrate.py:59``).
* The SQL ships in the wheel as ``chronos2/mnemosyne/migrations/`` and an
  installed copy of the package resolves its own folder.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import psycopg
import pytest

from chronos2.mnemosyne.migrate import MigrationError, apply_migrations

V2 = Path(__file__).resolve().parents[2]
MIGRATIONS = V2 / "migrations"
PACKAGED = "chronos2/mnemosyne/migrations/"
NEEDS_AUTOCOMMIT = "needs an autocommit connection"


def _no_schema(dsn: str) -> bool:
    with psycopg.connect(dsn, autocommit=True) as conn:
        return conn.execute("SELECT to_regnamespace('mnemosyne') IS NULL").fetchone() == (True,)


# ---------------------------------------------------------------- refusals


def _refused_naming_the_folder(dsn: str, folder: Path) -> None:
    conn = psycopg.connect(dsn, autocommit=True)
    try:
        with pytest.raises(MigrationError, match=re.escape(str(folder))):
            apply_migrations(conn, folder)
    finally:
        conn.close()
    assert _no_schema(dsn)


def test_a_missing_folder_is_refused_and_nothing_is_sent(empty_dsn, tmp_path):
    _refused_naming_the_folder(empty_dsn, tmp_path / "no_such_folder")


def test_a_file_in_place_of_the_folder_is_refused(empty_dsn, tmp_path):
    folder = tmp_path / "migrations"
    folder.write_text("not a folder\n")
    _refused_naming_the_folder(empty_dsn, folder)


def test_a_folder_with_no_sql_file_is_refused_and_nothing_is_sent(empty_dsn, tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "README.txt").write_text("no migrations here\n")
    _refused_naming_the_folder(empty_dsn, folder)


def test_a_connection_without_autocommit_is_refused_and_nothing_is_sent(empty_dsn):
    with psycopg.connect(empty_dsn) as conn:
        assert conn.autocommit is False
        with pytest.raises(MigrationError, match=NEEDS_AUTOCOMMIT):
            apply_migrations(conn, MIGRATIONS)
        conn.rollback()
    assert _no_schema(empty_dsn)


def test_the_autocommit_check_comes_before_the_folder_is_read(empty_dsn, tmp_path):
    with psycopg.connect(empty_dsn) as conn:
        # tmp_path's own name contains "autocommit", so match the whole phrase.
        with pytest.raises(MigrationError, match=NEEDS_AUTOCOMMIT):
            apply_migrations(conn, tmp_path / "no_such_folder")
        conn.rollback()
    assert _no_schema(empty_dsn)


def test_the_default_folder_in_a_source_checkout_applies_0001(empty_dsn):
    # Behaviour that must not change: green before and after this build.
    # The default folder applies 0001 first, then every later real migration in
    # number order (later builds add files: B10, option (a)).
    real = sorted(p.name for p in MIGRATIONS.glob("*.sql"))
    assert real[0] == "0001_foundation.sql"
    with psycopg.connect(empty_dsn, autocommit=True) as conn:
        assert apply_migrations(conn) == real


# ---------------------------------------------------------------- packaging


def _uv() -> str:
    found = os.environ.get("UV") or shutil.which("uv")
    if not found:
        pytest.fail("uv is not on PATH; the wheel test builds with `uv build`.", pytrace=False)
    return found


@pytest.fixture(scope="module")
def wheel(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("wheel")
    done = subprocess.run(
        [_uv(), "build", "--wheel", "--out-dir", str(out)],
        cwd=V2,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    (built,) = out.glob("chronos2-*.whl")
    return built


def test_the_wheel_ships_the_sql(wheel):
    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
        shipped = {n[len(PACKAGED):] for n in names if n.startswith(PACKAGED) and n.endswith(".sql")}
        assert f"{PACKAGED}0001_foundation.sql" in names
        packaged = zf.read(f"{PACKAGED}0001_foundation.sql")
    source = (MIGRATIONS / "0001_foundation.sql").read_bytes()
    assert hashlib.sha256(packaged).hexdigest() == hashlib.sha256(source).hexdigest()
    assert packaged == source
    assert shipped == {p.name for p in MIGRATIONS.glob("*.sql")}


def test_the_installed_package_resolves_its_own_copy(wheel, tmp_path):
    site = tmp_path / "site"
    with zipfile.ZipFile(wheel) as zf:
        zf.extractall(site)
    code = (
        "import chronos2.mnemosyne.migrate as m\n"
        "print(m.__file__)\n"
        "print(m.MIGRATIONS_DIR)\n"
    )
    env = {**os.environ, "PYTHONPATH": str(site)}
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    module, folder = (Path(line).resolve() for line in done.stdout.splitlines())
    assert module.is_relative_to(site.resolve())
    assert folder.is_relative_to(site.resolve())
    assert folder != MIGRATIONS.resolve()
    assert (folder / "0001_foundation.sql").read_bytes() == (MIGRATIONS / "0001_foundation.sql").read_bytes()

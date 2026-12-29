"""The migration runner: applies ``v2/migrations/NNNN_name.sql`` once each.

Every file not yet applied runs in number order, each in its own transaction
together with the line that records it (name and SHA-256 of its bytes) in
``mnemosyne.schema_migrations``. A lower number that arrives after a higher one
is still applied (specs/README.md, "Migration numbers").

The runner refuses -- before applying anything -- when an applied file's bytes
have changed, when an applied file has gone, or when a ``.sql`` file is badly
named or shares its number with another. History is never rewritten.

It must connect as a superuser (``0001`` creates roles), with autocommit on, and
it refuses a migrations folder that is missing or holds no ``.sql`` file.

The SQL ships in the wheel as ``chronos2/mnemosyne/migrations/`` (a hatch
``force-include`` of ``v2/migrations/``, which stays the source of truth). An
installed package uses that copy; a source checkout, installed editable and so
without it, falls back to ``v2/migrations/``.
"""

from __future__ import annotations

import hashlib
import re
from importlib.resources import files
from pathlib import Path

import psycopg


def default_migrations_dir() -> Path:
    """The installed package's own ``migrations`` folder if it has one, else
    ``v2/migrations/`` in a source checkout. Existence is checked by the runner."""
    packaged = files("chronos2.mnemosyne") / "migrations"
    if packaged.is_dir():
        return Path(str(packaged))
    return Path(__file__).resolve().parents[3] / "migrations"


MIGRATIONS_DIR = default_migrations_dir()
NAME = re.compile(r"\d{4}_[a-z0-9_]+\.sql")
BOOKKEEPING = """
CREATE SCHEMA IF NOT EXISTS mnemosyne;
CREATE TABLE IF NOT EXISTS mnemosyne.schema_migrations (
    name       text PRIMARY KEY,
    sha256     text NOT NULL,
    applied_at timestamptz NOT NULL DEFAULT now()
);
"""


class MigrationError(RuntimeError):
    """The runner refused, or a file failed and was rolled back."""


def _files(directory: Path) -> dict[str, bytes]:
    if not directory.is_dir():
        raise MigrationError(
            f"the migrations folder {directory} does not exist or is not a folder; "
            "nothing was applied"
        )
    paths = sorted(directory.glob("*.sql"))
    if not paths:
        raise MigrationError(
            f"the migrations folder {directory} holds no .sql file; nothing was applied"
        )
    found: dict[str, bytes] = {}
    numbers: dict[str, str] = {}
    for path in paths:
        if not NAME.fullmatch(path.name):
            raise MigrationError(f"{path.name} is not named NNNN_name.sql; nothing was applied")
        first = numbers.setdefault(path.name[:4], path.name)
        if first != path.name:
            raise MigrationError(
                f"{first} and {path.name} share the number {path.name[:4]}; nothing was applied"
            )
        found[path.name] = path.read_bytes()
    return found


def apply_migrations(conn: psycopg.Connection, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Apply every migration in ``directory`` not yet applied; return their names.

    ``conn`` must be in autocommit mode: otherwise the first statement opens an
    implicit transaction, every ``conn.transaction()`` becomes a savepoint
    inside it, and closing the connection rolls back what was "applied".
    """
    if not conn.autocommit:
        raise MigrationError(
            "the migration runner needs an autocommit connection "
            "(psycopg.connect(..., autocommit=True)) so that each migration commits "
            "on its own; nothing was applied"
        )
    files = _files(Path(directory))
    with conn.transaction():
        conn.execute(BOOKKEEPING)
    applied = dict(conn.execute("SELECT name, sha256 FROM mnemosyne.schema_migrations").fetchall())
    for name in sorted(applied):
        if name not in files:
            raise MigrationError(f"{name} was applied but is missing from {directory}")
        if hashlib.sha256(files[name]).hexdigest() != applied[name]:
            raise MigrationError(
                f"{name} has changed since it was applied (recorded sha256 {applied[name]}); "
                "an applied migration is never edited -- add a new one"
            )
    done: list[str] = []
    for name in sorted(set(files) - set(applied)):
        digest = hashlib.sha256(files[name]).hexdigest()
        try:
            with conn.transaction():
                conn.execute(files[name].decode("utf-8"))
                conn.execute(
                    "INSERT INTO mnemosyne.schema_migrations (name, sha256) VALUES (%s, %s)",
                    (name, digest),
                )
        except psycopg.Error as exc:
            raise MigrationError(f"{name} failed and was rolled back: {exc}") from exc
        done.append(name)
    return done

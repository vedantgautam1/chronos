"""Fixtures for the look-ahead kit's tests (B44).

Fixtures only: no ``pytest_*`` hooks, no autouse, nothing that changes which
tests run (specs/README.md builder rule 5).

The database fixtures are Mnemosyne's own (``tests/mnemosyne/conftest.py``),
loaded from that file unchanged and re-exported here, as the screening tests
do (B43), so the stored-report tests get the same throwaway, migrated Postgres.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / "mnemosyne" / "conftest.py"
_spec = importlib.util.spec_from_file_location("_mnemosyne_fixtures_for_lookahead", _path)
_fixtures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fixtures)

admin_conn = _fixtures.admin_conn
session_db = _fixtures.session_db
session_dsn = _fixtures.session_dsn
migrated_db = _fixtures.migrated_db
store_dsn = _fixtures.store_dsn
superuser = _fixtures.superuser
app = _fixtures.app
owner = _fixtures.owner

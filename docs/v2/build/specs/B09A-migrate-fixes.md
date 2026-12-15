```yaml
id: B09A
title: The migration runner refuses a missing or empty folder, ships its SQL in the package, and requires autocommit
size: S
model: opus
who: loop
needs: [B09]
ticks: 2
touches:
  - v2/pyproject.toml
  - v2/src/chronos2/mnemosyne/migrate.py
  - v2/tests/mnemosyne/test_store_migrate_b09a.py
  - docs/v2/COMPONENTS.md
may_modify_tests: []
adds_dependencies: []   # v2/pyproject.toml is founder-owned: this build's pull request needs the founder's review
```

# B09A — migration runner fixes from #84's review

## Why

Codex's review of B09 (#84) left two P2 findings on `v2/src/chronos2/mnemosyne/migrate.py`. The founder chose to fix them in a small follow-up build rather than in B09 (15 Dec).

1. **The SQL isn't shipped, and a missing folder passes silently.**
   - `MIGRATIONS_DIR` is `Path(__file__).resolve().parents[3] / "migrations"`. In a non-editable install that points at `<venv>/lib/python3.x/migrations`, not at `v2/migrations`.
   - The wheel (`[tool.hatch.build.targets.wheel] packages = ["src/chronos2"]`) doesn't include `v2/migrations`.
   - `_files()` returns an empty mapping for a folder that doesn't exist. So `apply_migrations(conn)` creates only the bookkeeping table, returns `[]` and reports success, with no journal and no roles [Certain — read, `migrate.py` lines 23 and 39–51 at `5ad2775`].
2. **Without autocommit, nothing is committed.**
   - Each migration is meant to commit in its own transaction.
   - On a connection with psycopg's default `autocommit=False`, the `SELECT` after the bookkeeping block opens an implicit transaction. Every later `conn.transaction()` then becomes a savepoint inside it.
   - The runner can return the names it "applied" while closing the connection rolls them all back. An exception also rolls back earlier, successful migrations [Certain — read, `migrate.py` lines 54–81; psycopg 3 docs, "Transactions management"].
   - Every caller today passes `autocommit=True`, so nothing is wrong yet [Certain — run: `git grep apply_migrations`, 15 Dec].

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `docs/v2/build/specs/B09-store-foundation.md` and `docs/v2/build/reports/B09.md`.
- `v2/src/chronos2/mnemosyne/migrate.py`, `v2/tests/mnemosyne/conftest.py`, `v2/tests/mnemosyne/test_store_migrate.py`.
- Codex's two comments on #84 (`migrate.py:23` and `migrate.py:59`).

## Deliver

1. **`apply_migrations` refuses a missing or empty migrations folder.** It raises `MigrationError` when the folder doesn't exist, isn't a directory, or holds no `.sql` file.
   - It does this before it sends any statement, so the database is untouched: no `mnemosyne` schema, no bookkeeping table.
   - The message names the folder.
2. **The SQL ships as package data and is resolved from the installed package.**
   - **Source of truth:** `v2/migrations/` stays where it is. Its files are frozen (`frozen_files`), the earlier-tests job reads them, and later specs (B10, B11, B44–B49) add files there. Nothing in `v2/migrations/` is moved, renamed or edited.
   - **Packaging:** `v2/pyproject.toml` gains a hatch `force-include` that puts `v2/migrations/` into the wheel as `chronos2/mnemosyne/migrations/`.
   - **Resolution:** the default folder comes from the installed package, `importlib.resources.files("chronos2.mnemosyne") / "migrations"`, when that folder exists. Only in a source checkout, where the package is installed editable and has no such folder, does it fall back to `v2/migrations/`.
   - **Errors:** if neither exists, Deliver 1 raises. There is no silent `[]`.
   - **Explicit folder:** an explicit `directory` argument still overrides the default, unchanged.
3. **`apply_migrations` raises unless `conn.autocommit` is true.**
   - It raises `MigrationError`, saying the runner needs an autocommit connection so that each migration commits on its own.
   - It does this before any statement is sent, and before the folder is read.
4. **Tests, red first,** in a new file `v2/tests/mnemosyne/test_store_migrate_b09a.py` (existing test files are frozen):
   - a missing folder raises, and the database then has no `mnemosyne` schema;
   - a folder with no `.sql` file raises, with the same check;
   - a connection with `autocommit=False` raises, and the database then has no `mnemosyne` schema;
   - **the wheel ships the SQL:**
     - build the wheel with `uv build --wheel --out-dir <tmp>` from `v2/`;
     - check it contains `chronos2/mnemosyne/migrations/0001_foundation.sql`, byte-identical to `v2/migrations/0001_foundation.sql`, and the same set of `.sql` names;
   - **the installed package resolves its own copy:** unzip the wheel into `<tmp>`. In a subprocess with `PYTHONPATH=<tmp>`, import `chronos2.mnemosyne.migrate` and print the folder it would use by default. Assert it is inside `<tmp>`, not `v2/migrations`.
   - The database tests use the existing fixtures (`empty_dsn` or `store_dsn`). They must pass with Postgres present, as the B09 tests do.
5. **`COMPONENTS.md`:** the Mnemosyne/PostgreSQL row gains one clause: migrations ship in the package and the runner requires autocommit (B09A).

## Steps

1. Write `test_store_migrate_b09a.py`; commit (red: each new test fails against today's runner).
2. Deliver 1 and 3 in `migrate.py`; commit (those tests green).
3. Deliver 2: `pyproject.toml` and the resolver; commit (packaging tests green).
4. `COMPONENTS.md`, the report and the changelog; full suite (with Postgres), `ruff check .` and the guards; status `needs_review`.

## Known answers and checks

- All B09 tests pass unchanged: `test_store_migrate.py`, `test_store_attacks.py`, `test_store_audit.py`, `test_store_harness.py` and conftest. Nothing under `v2/tests/` or `v2/migrations/` that exists at the base changes (`frozen_files`).
- Each new test fails on the base commit's `migrate.py`. This shows in step 1's commit and in the report, with the failing output.
- `apply_migrations(conn)` with no `directory`, on a fresh database over an autocommit connection, returns `["0001_foundation.sql"]` from a source checkout.
- `sha256` of the wheel's `0001_foundation.sql` equals the base's `v2/migrations/0001_foundation.sql`.
- **Sabotage:** in each run, the matching new test goes red.
  - remove the autocommit check;
  - make a missing folder return `[]`;
  - drop the `force-include`.

## Not in this build

- No new migration, and no change to any existing SQL.
- No change to the bookkeeping table or to the refusal rules B09 has (changed, missing, badly named or duplicate-numbered files).
- No change to callers outside `migrate.py`.

## Halt if

- The fix needs any change to an existing file under `v2/tests/` or `v2/migrations/`.
- The wheel can't be built from the test in CI's `tests` job, for example because the build backend can't be fetched there.
- Hatch's `force-include` puts the SQL somewhere `importlib.resources` can't find from an unzipped wheel.
- A B09 test fails after the change.

## For the gate

`COMPONENTS.md`: the PostgreSQL row's clause (Deliver 5). The report names both Codex findings on #84 and the test that covers each.

"""B10 step 4: B09's attack list against hypothesis, trial and trial_event.

B09's eight statements, written for each new table (B09's own test file is
not edited; its refusal helper is imported). As ``chronos_app`` all eight are
refused with ``42501`` (permission denied); as ``chronos_owner`` statements
1-5 are refused with ``P0001`` (the append-only trigger). Afterwards every
table holds the same rows with the same hashes, and the audit is clean.
"""

from __future__ import annotations

import pytest
from ontology_cases import HYPOTHESIS, trial_inputs
from test_store_attacks import _outcome

from chronos2.mnemosyne.audit import audit
from chronos2.mnemosyne.ontology import finish_trial, register_hypothesis, start_trial

TABLES = {
    # table: (a column to overwrite and its new value, the INSERT of statement 8)
    "mnemosyne.hypothesis": (
        "statement = 'reworded'",
        (
            "INSERT INTO mnemosyne.hypothesis (seq, hypothesis_id, statement, prediction,"
            " strategy_class, grid, registered_at, row_hash) VALUES (1, 'h', 's', 'p', 'c',"
            " NULL, now(), 'x') ON CONFLICT (seq) DO UPDATE SET statement = 'reworded'"
        ),
    ),
    "mnemosyne.trial": (
        "kind = 'VERIFICATION'",
        (
            "INSERT INTO mnemosyne.trial (seq, trial_id, trial_key, hypothesis_id, kind,"
            " strategy_class, params, dataset_hash, window_start, window_end, cost_config_hash,"
            " seed, code_coordinate, version_id, note, registered_at, row_hash) VALUES (1, 't',"
            " 'k', 'h', 'SEARCH', 's', '{}', 'd', now(), now() + interval '1 day', 'c', 1, '{}',"
            " 'v', NULL, now(), 'x') ON CONFLICT (seq) DO UPDATE SET kind = 'VERIFICATION'"
        ),
    ),
    "mnemosyne.trial_event": (
        "state = 'completed'",
        (
            "INSERT INTO mnemosyne.trial_event (seq, trial_id, state, at, row_hash) VALUES"
            " (1, 't', 'started', now(), 'x') ON CONFLICT (seq) DO UPDATE SET state = 'completed'"
        ),
    ),
}


def attacks(table: str) -> list[str]:
    """B09's eight statements, in B09's order, for ``table``."""
    overwrite, upsert = TABLES[table]
    return [
        f"UPDATE {table} SET {overwrite}",
        f"UPDATE {table} SET row_hash = 'x' WHERE seq = 1",
        f"DELETE FROM {table} WHERE seq = 2",
        f"DELETE FROM {table}",
        f"TRUNCATE {table}",
        f"DROP TABLE {table}",
        f"ALTER TABLE {table} DISABLE TRIGGER ALL",
        upsert,
    ]


def _rows(superuser, table: str) -> list[tuple]:
    return superuser.execute(f"SELECT * FROM {table} ORDER BY seq").fetchall()


def _fill(app) -> None:
    """Three rows or more in each table."""
    grids = ([60], [60, 65], [60, 65, 70])
    hypotheses = [register_hypothesis(app, **{**HYPOTHESIS, "grid": {"slow": g}}) for g in grids]
    last = hypotheses[-1]
    trials = [
        start_trial(app, hypothesis_id=last.hypothesis_id, **trial_inputs(params={"slow": s}))
        for s in grids[-1]
    ]
    finish_trial(app, trials[0].trial_id, "completed")


@pytest.mark.parametrize("table", list(TABLES))
def test_app_role_is_refused_8_of_8_with_42501(app, superuser, table):
    _fill(app)
    before = _rows(superuser, table)
    assert len(before) >= 3

    codes = [_outcome(app, statement)[0] for statement in attacks(table)]

    assert codes == ["42501"] * 8
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


# A table another table references by foreign key: Postgres refuses a plain
# TRUNCATE of it with 0A000 ("cannot truncate a table referenced in a foreign
# key constraint") before any trigger runs. Still refused, but not by our
# trigger -- so for those tables statement 5 is asserted as 0A000, and the
# trigger is shown to bind by TRUNCATE ... CASCADE below.
REFERENCED = {"mnemosyne.hypothesis", "mnemosyne.trial"}


@pytest.mark.parametrize("table", list(TABLES))
def test_owner_is_refused_statements_1_to_5(app, owner, superuser, table):
    _fill(app)
    before = _rows(superuser, table)

    outcomes = [_outcome(owner, statement) for statement in attacks(table)[:5]]

    truncate = "0A000" if table in REFERENCED else "P0001"
    assert [code for code, _ in outcomes] == ["P0001"] * 4 + [truncate], outcomes
    by_trigger = [m for code, m in outcomes if code == "P0001"]
    assert all("append-only" in message for message in by_trigger), outcomes
    if table in REFERENCED:
        assert "foreign key" in outcomes[4][1], outcomes
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


@pytest.mark.parametrize("table", sorted(REFERENCED))
def test_owner_truncate_cascade_is_refused_by_the_trigger(app, owner, superuser, table):
    _fill(app)
    before = {t: _rows(superuser, t) for t in TABLES}

    code, message = _outcome(owner, f"TRUNCATE {table} CASCADE")

    assert code == "P0001"
    assert "append-only" in message
    assert {t: _rows(superuser, t) for t in TABLES} == before

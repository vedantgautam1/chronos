"""B11: B09's attack list against trial_returns, trial_trade and trial_footprint.

B09's eight statements, written for each new table (B09's and B10's test files
are not edited; B09's refusal helper is imported). As ``chronos_app`` all eight
are refused with ``42501``; as ``chronos_owner`` statements 1-5 are refused with
``P0001`` (the append-only trigger: no table references these three, so
TRUNCATE reaches the trigger too). Afterwards every table holds the same rows
with the same hashes, and the audit is clean.
"""

from __future__ import annotations

import pytest
from chronos2.mnemosyne.store import store_result
from result_cases import new_trial, result
from test_store_attacks import _outcome

from chronos2.mnemosyne.audit import audit

TABLES = {
    # table: (a column to overwrite and its new value, the INSERT of statement 8)
    "mnemosyne.trial_returns": (
        "net_returns = '{0.5}', cal_n = 1",
        (
            "INSERT INTO mnemosyne.trial_returns (seq, trial_id, cal_start, cal_step_us, cal_n,"
            " net_returns, net_pnl, row_hash) VALUES (1, 't', now(), 1, 1, '{0}', 0, 'x')"
            " ON CONFLICT (seq) DO UPDATE SET net_returns = '{0.5}'"
        ),
    ),
    "mnemosyne.trial_trade": (
        "gross_pnl = gross_pnl + 100, net_pnl = net_pnl + 100",
        (
            "INSERT INTO mnemosyne.trial_trade (seq, trial_id, ordinal, entry_at, exit_at, side,"
            " contracts, entry_price, exit_price, gross_pnl, commission, exchange_fee,"
            " regulatory_fee, spread, slippage, funding, basis, net_pnl, row_hash) VALUES (1,"
            " 't', 0, now(), now() + interval '1 hour', 'long', 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0,"
            " 0, 'x') ON CONFLICT (seq) DO UPDATE SET net_pnl = 1000"
        ),
    ),
    "mnemosyne.trial_footprint": (
        "max_timestamp_read = '2020-01-01T00:00:00Z'",
        (
            "INSERT INTO mnemosyne.trial_footprint (seq, trial_id, assets, max_timestamp_read,"
            " snapshot_hashes, code_coordinate, partial, gaps, series, row_hash) VALUES (1, 't',"
            " '{BTC}', now(), '{}', '{}', false, '[]', NULL, 'x')"
            " ON CONFLICT (seq) DO UPDATE SET max_timestamp_read = '2020-01-01T00:00:00Z'"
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
    for fast in (5, 10, 15):
        store_result(app, result(new_trial(app, fast=fast), trades=2))


@pytest.mark.parametrize("table", list(TABLES))
def test_app_role_is_refused_8_of_8_with_42501(app, superuser, table):
    _fill(app)
    before = _rows(superuser, table)
    assert len(before) >= 3

    codes = [_outcome(app, statement)[0] for statement in attacks(table)]

    assert codes == ["42501"] * 8
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


@pytest.mark.parametrize("table", list(TABLES))
def test_owner_is_refused_statements_1_to_5_by_the_trigger(app, owner, superuser, table):
    _fill(app)
    before = _rows(superuser, table)

    outcomes = [_outcome(owner, statement) for statement in attacks(table)[:5]]

    assert [code for code, _ in outcomes] == ["P0001"] * 5, outcomes
    assert all("append-only" in message for _, message in outcomes), outcomes
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


def test_audit_catches_a_returns_array_edited_behind_the_triggers(app, superuser):
    _fill(app)
    superuser.execute("ALTER TABLE mnemosyne.trial_returns DISABLE TRIGGER append_only_row")
    superuser.execute("UPDATE mnemosyne.trial_returns SET net_returns[2] = 0.5 WHERE seq = 2")
    superuser.execute("ALTER TABLE mnemosyne.trial_returns ENABLE TRIGGER append_only_row")

    findings = audit(superuser)

    assert [(f.table, f.problem, f.seq) for f in findings] == [
        ("mnemosyne.trial_returns", "hash_mismatch", 2)
    ]

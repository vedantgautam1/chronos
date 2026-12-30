"""B43 (V2-D64): each idea's place in the stream, its outcome, and the audit.

The runners' side (an idea enters at its first run on real bars, synthetic
runs don't count, the place is stored before the first trial) is tested
through the runners in ``tests/screen/test_screen.py``. Here: the store's own
rules, the race, the refusals and ``audit()``.
"""

from __future__ import annotations

import threading

import psycopg
import pytest
from ontology_cases import HYPOTHESIS
from result_cases import new_trial, result
from test_store_attacks import _outcome

from chronos2.mnemosyne import ideas
from chronos2.mnemosyne.audit import audit
from chronos2.mnemosyne.db import connect
from chronos2.mnemosyne.ontology import register_hypothesis
from chronos2.mnemosyne.store import store_result


def hypotheses(app, n: int) -> list[str]:
    return [
        register_hypothesis(app, **{**HYPOTHESIS, "statement": f"idea {i}"}).hypothesis_id
        for i in range(n)
    ]


def places(app):
    return app.execute(
        "SELECT hypothesis_id, seq, passes_before FROM mnemosyne.idea_sequence ORDER BY seq"
    ).fetchall()


def test_places_are_1_2_3_and_entering_twice_changes_nothing(app, superuser):
    h1, h2, h3 = hypotheses(app, 3)
    got = [ideas.enter(app, h) for h in (h1, h2, h3)]
    assert [(p.seq, p.passes_before) for p in got] == [(1, 0), (2, 0), (3, 0)]
    assert ideas.enter(app, h1) == got[0]
    assert places(app) == [(h1, 1, 0), (h2, 2, 0), (h3, 3, 0)]
    assert audit(superuser) == []


def test_passes_before_is_fixed_at_entry(app):
    h1, h2, h3, h4 = hypotheses(app, 4)
    for h in (h1, h2, h3):
        ideas.enter(app, h)
    ideas.record_outcome(app, h1, lond_pass=True, p_idea=0.001, config_hash="c" * 64)
    assert (ideas.enter(app, h4).seq, ideas.place_of(app, h4).passes_before) == (4, 1)
    assert ideas.place_of(app, h2).passes_before == 0
    assert ideas.place_of(app, "no-such-idea") is None


def test_20_ideas_entering_at_once_get_places_1_to_20_once_each(app, store_dsn):
    ids = hypotheses(app, 20)
    barrier = threading.Barrier(20)
    errors = []

    def enter(hid):
        try:
            with connect(store_dsn, "chronos_app") as conn:
                barrier.wait()
                ideas.enter(conn, hid)
        except Exception as exc:  # noqa: BLE001 -- reported below, not swallowed
            errors.append(exc)

    threads = [threading.Thread(target=enter, args=(h,)) for h in ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    rows = places(app)
    assert sorted(seq for _, seq, _ in rows) == list(range(1, 21))
    assert sorted(h for h, _, _ in rows) == sorted(ids)


def test_close_writes_not_passed_p_1_and_a_second_outcome_is_refused(app):
    (h3,) = hypotheses(app, 1)
    ideas.enter(app, h3)
    ideas.close(app, h3, "dropped")
    row = app.execute(
        "SELECT lond_pass, p_idea, config_hash, reason FROM mnemosyne.idea_outcome"
        " WHERE hypothesis_id = %s", (h3,)
    ).fetchone()
    assert row == (False, 1.0, None, "dropped")
    with pytest.raises(psycopg.errors.UniqueViolation) as caught:
        ideas.record_outcome(app, h3, lond_pass=True, p_idea=0.01, config_hash="c")
    assert caught.value.sqlstate == "23505"


def test_an_outcome_needs_a_place(app):
    (h,) = hypotheses(app, 1)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        ideas.close(app, h, "never entered")


def test_a_place_written_around_enter_cant_skip(superuser, app):
    h1, h2 = hypotheses(app, 2)
    ideas.enter(app, h1)
    code, message = _outcome(
        superuser,
        "INSERT INTO mnemosyne.idea_sequence (hypothesis_id, seq, passes_before, entered_at,"
        f" row_hash) VALUES ('{h2}', 5, 0, now(), 'x')",
    )
    assert code == "23514" and "place 5 with 0 passes before, expected place 2" in message


# ------------------------------------------------------------------ B09's eight attacks

TABLES = {
    "mnemosyne.idea_sequence": (
        "passes_before = 7",
        (
            "INSERT INTO mnemosyne.idea_sequence (hypothesis_id, seq, passes_before, entered_at,"
            " row_hash) VALUES ('h', 1, 0, now(), 'x') ON CONFLICT (seq) DO UPDATE SET"
            " passes_before = 7"
        ),
    ),
    "mnemosyne.idea_outcome": (
        "lond_pass = true",
        (
            "INSERT INTO mnemosyne.idea_outcome (seq, hypothesis_id, lond_pass, p_idea, config_hash,"
            " reason, decided_at, row_hash) VALUES (1, 'h', true, 0, NULL, NULL, now(), 'x')"
            " ON CONFLICT (seq) DO UPDATE SET lond_pass = true"
        ),
    ),
}


def attacks(table: str) -> list[str]:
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


def _fill(app) -> None:
    hs = hypotheses(app, 3)
    for h in hs:
        ideas.enter(app, h)
        ideas.close(app, h, "dropped")


def _rows(superuser, table):
    return superuser.execute(f"SELECT * FROM {table} ORDER BY seq").fetchall()


@pytest.mark.parametrize("table", list(TABLES))
def test_app_role_is_refused_8_of_8_with_42501(app, superuser, table):
    _fill(app)
    before = _rows(superuser, table)
    assert len(before) == 3
    assert [_outcome(app, s)[0] for s in attacks(table)] == ["42501"] * 8
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


@pytest.mark.parametrize("table", list(TABLES))
def test_owner_is_refused_statements_1_to_5(app, owner, superuser, table):
    _fill(app)
    before = _rows(superuser, table)
    outcomes = [_outcome(owner, s) for s in attacks(table)[:5]]
    # idea_sequence is referenced by idea_outcome: a plain TRUNCATE is refused
    # by Postgres (0A000) before the trigger, as for B10's referenced tables.
    truncate = "0A000" if table == "mnemosyne.idea_sequence" else "P0001"
    assert [code for code, _ in outcomes] == ["P0001"] * 4 + [truncate], outcomes
    assert all("append-only" in m for code, m in outcomes if code == "P0001")
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


def test_owner_truncate_cascade_of_idea_sequence_is_refused_by_the_trigger(app, owner, superuser):
    _fill(app)
    before = {t: _rows(superuser, t) for t in TABLES}
    code, message = _outcome(owner, "TRUNCATE mnemosyne.idea_sequence CASCADE")
    assert code == "P0001" and "append-only" in message
    assert {t: _rows(superuser, t) for t in TABLES} == before


# ------------------------------------------------------------------ audit()


def test_audit_reports_a_real_footprint_under_an_idea_with_no_place(app):
    attack = new_trial(app)  # no note: it doesn't declare synthetic-only sources
    store_result(app, result(attack, n=24, trades=1))
    found = ideas.audit(app)
    assert [(f.trial_id, f.problem) for f in found] == [
        (attack, "real data read by an idea with no place")
    ]


def test_audit_passes_synthetic_runs_and_ideas_with_a_place(app):
    synthetic = new_trial(app, fast=6, note='{"screen":{"sources":["synthetic"]}}')
    store_result(app, result(synthetic, n=24, trades=1))
    assert ideas.audit(app) == []
    placed = new_trial(app, fast=7)
    store_result(app, result(placed, n=24, trades=1))
    hid = app.execute("SELECT hypothesis_id FROM mnemosyne.trial WHERE trial_id = %s",
                      (placed,)).fetchone()[0]
    ideas.enter(app, hid)
    assert ideas.audit(app) == []

"""B10 known answers: hypotheses, trials, their lifecycle and the honest N.

All through ``chronos_app``, against a private copy of the migrated store.
"""

from __future__ import annotations

import itertools

import psycopg
import pytest
from chronos2.mnemosyne.ids import hypothesis_id, trial_id, trial_key
from chronos2.mnemosyne.ontology import (
    UnknownHypothesis,
    UnknownTrial,
    finish_trial,
    register_hypothesis,
    search_n,
    start_trial,
    state_of,
    trials_for,
)
from ontology_cases import GRID, HYPOTHESIS, trial_inputs

from chronos2.mnemosyne.audit import audit
from chronos2.stats.core import dsr

COUNTS = (
    "SELECT (SELECT count(*) FROM mnemosyne.hypothesis),"
    " (SELECT count(*) FROM mnemosyne.trial),"
    " (SELECT count(*) FROM mnemosyne.trial_event),"
    " (SELECT count(*) FROM mnemosyne.journal)"
)
POINTS = [{"fast": f, "slow": s} for f, s in itertools.product(GRID["fast"], GRID["slow"])]

# v1's committed fixture te_laundering_winner.json, values typed in (B10 spec).
SR_HAT = 0.0024061391952578497
T = 4344
V = 8.659587301602424e-05
SKEW = 0.7203182819604969
KURT = 16.842229132109118


def _start(conn, hypothesis, **changes):
    inputs = trial_inputs(**changes)
    return start_trial(conn, hypothesis_id=hypothesis.hypothesis_id, **inputs)


def _sweep_of_280(app):
    """One hypothesis, 280 SEARCH trials with distinct params, then 5 VERIFICATION."""
    h = register_hypothesis(app, **HYPOTHESIS)
    search = [_start(app, h, params=p) for p in POINTS]
    verification = [
        _start(app, h, kind="VERIFICATION", params=POINTS[0], seed=100 + i) for i in range(5)
    ]
    return h, search, verification


# ----------------------------------------------------------- the rules


def test_no_hypothesis_no_trial(app):
    before = app.execute(COUNTS).fetchone()
    with pytest.raises(UnknownHypothesis):
        start_trial(app, hypothesis_id="0" * 64, **trial_inputs())
    assert app.execute(COUNTS).fetchone() == before


def test_the_database_refuses_an_orphan_trial(app):
    """No orphan trials even past the Python: the foreign key refuses it."""
    with pytest.raises(psycopg.Error) as caught:
        app.execute(
            "INSERT INTO mnemosyne.trial (trial_id, trial_key, hypothesis_id, kind,"
            " strategy_class, params, dataset_hash, window_start, window_end,"
            " cost_config_hash, seed, code_coordinate, version_id, note, registered_at,"
            " row_hash) VALUES ('t', 'k', 'nope', 'SEARCH', 's', '{}', 'd', now(),"
            " now() + interval '1 day', 'c', 1, '{}', 'v', NULL, now(), 'x')"
        )
    assert caught.value.sqlstate == "23503"


def test_kind_is_explicit(app):
    h = register_hypothesis(app, **HYPOTHESIS)
    inputs = trial_inputs()
    del inputs["kind"]
    before = app.execute(COUNTS).fetchone()
    with pytest.raises(TypeError):
        start_trial(app, hypothesis_id=h.hypothesis_id, **inputs)
    assert app.execute(COUNTS).fetchone() == before


def test_the_count_is_280_whatever_happened_to_the_tries(app):
    h, search, verification = _sweep_of_280(app)
    assert search_n(app, h.hypothesis_id) == 280
    assert len({t.trial_id for t in search}) == 280

    again = [_start(app, h, params=p) for p in POINTS[:3]]
    assert [t.trial_id for t in again] == [t.trial_id for t in search[:3]]
    assert search_n(app, h.hypothesis_id) == 280

    for t in search[:10]:
        finish_trial(app, t.trial_id, "pruned")
    for t in search[10:14]:
        finish_trial(app, t.trial_id, "errored")
    for t in search[20:]:
        finish_trial(app, t.trial_id, "completed")
    # search[14:20]: six left with no terminal event (crashed before finishing).
    states = [state_of(app, t.trial_id) for t in search]
    assert states.count("started") == 6
    assert [states.count(s) for s in ("pruned", "errored", "completed")] == [10, 4, 260]
    assert search_n(app, h.hypothesis_id) == 280

    assert len(trials_for(app, h.hypothesis_id)) == 285
    assert len(trials_for(app, h.hypothesis_id, kind="SEARCH")) == 280
    assert {t.trial_id for t in trials_for(app, h.hypothesis_id, kind="VERIFICATION")} == {
        t.trial_id for t in verification
    }
    assert audit(app) == []


def test_two_sweeps_one_hypothesis_each(app):
    h2 = register_hypothesis(app, **{**HYPOTHESIS, "grid": {"fast": [5, 10]}})
    h3 = register_hypothesis(app, **{**HYPOTHESIS, "grid": {"fast": [5, 10, 15]}})
    for f in (5, 10):
        _start(app, h2, params={"fast": f})
    for f in (5, 10, 15):
        _start(app, h3, params={"fast": f})
    assert (search_n(app, h2.hypothesis_id), search_n(app, h3.hypothesis_id)) == (2, 3)


def test_search_n_of_an_unknown_hypothesis_raises(app):
    with pytest.raises(UnknownHypothesis):
        search_n(app, "0" * 64)


# ----------------------------------------------------------- the lifecycle


def test_lifecycle(app):
    h = register_hypothesis(app, **HYPOTHESIS)
    t = _start(app, h)
    assert state_of(app, t.trial_id) == "started"
    finish_trial(app, t.trial_id, "completed")
    assert state_of(app, t.trial_id) == "completed"

    with pytest.raises(psycopg.errors.UniqueViolation):
        finish_trial(app, t.trial_id, "errored")
    assert state_of(app, t.trial_id) == "completed"


def test_the_database_itself_refuses_a_second_terminal_event(app):
    h = register_hypothesis(app, **HYPOTHESIS)
    t = _start(app, h)
    finish_trial(app, t.trial_id, "pruned")
    with pytest.raises(psycopg.Error) as caught:
        app.execute(
            "INSERT INTO mnemosyne.trial_event (trial_id, state, at, row_hash)"
            " VALUES (%s, 'partial', now(), 'x')",
            (t.trial_id,),
        )
    assert caught.value.sqlstate == "23505"


def test_started_is_written_with_the_trial_row(app):
    """A trial row committed without its `started` event is refused at commit."""
    h = register_hypothesis(app, **HYPOTHESIS)
    with pytest.raises(psycopg.Error) as caught:
        app.execute(
            "INSERT INTO mnemosyne.trial (trial_id, trial_key, hypothesis_id, kind,"
            " strategy_class, params, dataset_hash, window_start, window_end,"
            " cost_config_hash, seed, code_coordinate, version_id, note, registered_at,"
            " row_hash) VALUES ('t', 'k', %s, 'SEARCH', 's', '{}', 'd', now(),"
            " now() + interval '1 day', 'c', 1, '{}', 'v', NULL, now(), 'x')",
            (h.hypothesis_id,),
        )
    assert caught.value.sqlstate == "23514"
    assert "started" in str(caught.value)
    assert app.execute("SELECT count(*) FROM mnemosyne.trial").fetchone() == (0,)


@pytest.mark.parametrize("state", ["started", "done", ""])
def test_finish_trial_takes_only_a_terminal_state(app, state):
    h = register_hypothesis(app, **HYPOTHESIS)
    t = _start(app, h)
    with pytest.raises(ValueError):
        finish_trial(app, t.trial_id, state)
    assert state_of(app, t.trial_id) == "started"


def test_unknown_trials_raise(app):
    with pytest.raises(UnknownTrial):
        state_of(app, "0" * 64)
    with pytest.raises(UnknownTrial):
        finish_trial(app, "0" * 64, "completed")


# ----------------------------------------------------------- ids, through the store


def test_the_same_trial_twice_returns_the_first_record(app):
    h = register_hypothesis(app, **HYPOTHESIS)
    first = _start(app, h, note="first run")
    before = app.execute(COUNTS).fetchone()
    second = start_trial(app, hypothesis_id=h.hypothesis_id, **trial_inputs(), note="re-filed")
    assert second == first
    assert second.note == "first run"
    assert app.execute(COUNTS).fetchone() == before
    assert search_n(app, h.hypothesis_id) == 1


def test_ids_in_the_store_are_the_content_ids(app):
    h = register_hypothesis(app, **HYPOTHESIS)
    assert h.hypothesis_id == hypothesis_id(**HYPOTHESIS)
    t = _start(app, h)
    k = trial_key(**trial_inputs())
    assert (t.trial_key, t.trial_id) == (k, trial_id(hypothesis_id=h.hypothesis_id, trial_key=k))


def test_registering_a_hypothesis_twice_returns_the_first(app):
    first = register_hypothesis(app, **HYPOTHESIS)
    before = app.execute(COUNTS).fetchone()
    assert register_hypothesis(app, **HYPOTHESIS) == first
    assert app.execute(COUNTS).fetchone() == before


def test_a_reworded_hypothesis_is_a_second_hypothesis_with_its_own_n(app):
    h1 = register_hypothesis(app, **HYPOTHESIS)
    h2 = register_hypothesis(app, **{**HYPOTHESIS, "statement": "MA cross on BTC 1h is net positive."})
    t1, t2 = _start(app, h1), _start(app, h2)
    assert h1.hypothesis_id != h2.hypothesis_id
    assert t1.trial_key == t2.trial_key
    assert t1.trial_id != t2.trial_id
    assert (search_n(app, h1.hypothesis_id), search_n(app, h2.hypothesis_id)) == (1, 1)


def test_a_search_trial_needs_a_hypothesis_with_a_grid(app):
    h = register_hypothesis(app, **{**HYPOTHESIS, "grid": None})
    before = app.execute(COUNTS).fetchone()
    with pytest.raises(ValueError, match="grid"):
        _start(app, h)
    assert app.execute(COUNTS).fetchone() == before
    assert _start(app, h, kind="VERIFICATION").kind == "VERIFICATION"


def test_every_row_is_journalled_and_audits_clean(app):
    h = register_hypothesis(app, **HYPOTHESIS)
    t = _start(app, h, params={"fast": 5.5, "slow": 60}, note="floats and a note")
    finish_trial(app, t.trial_id, "completed")
    kinds = [k for (k,) in app.execute("SELECT kind FROM mnemosyne.journal ORDER BY seq")]
    assert kinds == ["hypothesis", "trial", "trial_event", "trial_event"]
    assert audit(app) == []


# ----------------------------------------------------------- the laundering pair


def test_the_laundering_pair_end_to_end(app):
    """Crosses the join: the N fed to B06's dsr is the store's own count."""
    h, _, _ = _sweep_of_280(app)
    n = search_n(app, h.hypothesis_id)
    assert n == 280
    searched = dsr(SR_HAT, T, V, n, skew=SKEW, kurt=KURT)
    alone = dsr(SR_HAT, T, V, 1.0001, skew=SKEW, kurt=KURT)
    assert searched == pytest.approx(0.05423064441493044, abs=1e-12)
    assert alone == pytest.approx(0.563048882547666, abs=1e-12)

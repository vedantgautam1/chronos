"""B22A: two sessions registering one idea at the same moment both succeed
(V2-D66, G2 finding 7).

150 tries, each with two connections released together by a barrier, as the
auditor did. Every call returns, the two records are equal, and the store
holds one row and one journal line. The same for ``start_trial`` with an
identical trial.
"""

from __future__ import annotations

import threading

from ontology_cases import GRID, HYPOTHESIS, trial_inputs

from chronos2.mnemosyne.db import connect
from chronos2.mnemosyne.ids import hypothesis_id, trial_id, trial_key
from chronos2.mnemosyne.ontology import register_hypothesis, start_trial

TRIES = 150


def _race(store_dsn, call):
    """Run ``call(conn)`` on two connections at the same moment; return both
    outcomes as ("ok", value) or ("raised", exception)."""
    conns = [connect(store_dsn, "chronos_app") for _ in range(2)]
    barrier = threading.Barrier(2)
    outcomes: list = [None, None]

    def run(i):
        barrier.wait()
        try:
            outcomes[i] = ("ok", call(conns[i]))
        except Exception as exc:  # noqa: BLE001 -- recorded, and asserted on below
            outcomes[i] = ("raised", exc)

    try:
        threads = [threading.Thread(target=run, args=(i,)) for i in range(2)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
    finally:
        for conn in conns:
            conn.close()
    return outcomes


def _count(conn, query, *args) -> int:
    (n,) = conn.execute(query, args).fetchone()
    return n


def test_two_sessions_registering_one_hypothesis_both_succeed(store_dsn, superuser):
    for i in range(TRIES):
        inputs = {**HYPOTHESIS, "statement": f"{HYPOTHESIS['statement']} (race {i})"}
        outcomes = _race(store_dsn, lambda conn, inputs=inputs: register_hypothesis(conn, **inputs))
        assert [kind for kind, _ in outcomes] == ["ok", "ok"], (i, outcomes)
        first, second = (value for _, value in outcomes)
        assert first == second, i
        hid = hypothesis_id(**inputs)
        assert first.hypothesis_id == hid
        assert _count(superuser, "SELECT count(*) FROM mnemosyne.hypothesis WHERE hypothesis_id = %s", hid) == 1
        assert (
            _count(
                superuser,
                "SELECT count(*) FROM mnemosyne.journal WHERE kind = 'hypothesis' AND subject = %s",
                hid,
            )
            == 1
        ), i


def test_two_sessions_starting_one_trial_both_succeed(store_dsn, superuser):
    with connect(store_dsn, "chronos_app") as conn:
        hypothesis = register_hypothesis(conn, **HYPOTHESIS)
    assert hypothesis.grid == GRID
    hid = hypothesis.hypothesis_id
    for i in range(TRIES):
        inputs = trial_inputs(seed=1000 + i)
        outcomes = _race(
            store_dsn, lambda conn, inputs=inputs: start_trial(conn, hypothesis_id=hid, **inputs)
        )
        assert [kind for kind, _ in outcomes] == ["ok", "ok"], (i, outcomes)
        first, second = (value for _, value in outcomes)
        assert first == second, i
        tid = trial_id(hypothesis_id=hid, trial_key=trial_key(**inputs))
        assert first.trial_id == tid
        assert _count(superuser, "SELECT count(*) FROM mnemosyne.trial WHERE trial_id = %s", tid) == 1
        assert _count(superuser, "SELECT count(*) FROM mnemosyne.trial_event WHERE trial_id = %s", tid) == 1
        assert (
            _count(
                superuser,
                "SELECT count(*) FROM mnemosyne.journal WHERE kind = 'trial' AND subject = %s",
                tid,
            )
            == 1
        ), i

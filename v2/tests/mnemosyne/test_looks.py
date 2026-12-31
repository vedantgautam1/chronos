"""B46 known answers: the sealed-look ledger, the footprint's look id, the seal audit.

Every expected value below is the spec's (``specs/B46-sealed-look-ledger.md`` on
``v2-build``), written before the code existed. Seal date for BTC and ETH:
2026-04-01T00:00:00Z (the protected file). H1 and H2 are siblings; H3 is
unrelated. Error codes: ``23P01`` exclusion violation, ``P0001`` raised by our
trigger, ``42501`` permission denied, ``23502`` not null, ``23505`` unique.

Edge-check config hashes are plain strings here (the ``edge_config`` table
arrives with B47). "H1 takes a look" means a look under a config whose
candidate trial belongs to H1.

Hypotheses are registered with ``register_hypothesis`` (it stamps "now"), so a
hypothesis registered after a look really is registered after it.
"""

from __future__ import annotations

import threading
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from ontology_cases import FAKE_COORDINATE
from test_store_attacks import _outcome

from chronos2.core.canonical import content_hash
from chronos2.core.protected import load_validation
from chronos2.mnemosyne import looks
from chronos2.mnemosyne.audit import audit
from chronos2.mnemosyne.db import connect
from chronos2.mnemosyne.looks import (
    Look,
    LookRefused,
    audit_looks,
    bind_reader,
    looks_for,
    members_for,
    register_series_window,
    take_look,
)
from chronos2.mnemosyne.ontology import register_hypothesis, start_trial
from chronos2.mnemosyne.result import Calendar, Footprint, TrialResult
from chronos2.mnemosyne.store import (
    ResultRefused,
    audit_seal,
    load_result,
    store_result,
)

SEAL = datetime(2026, 4, 1, tzinfo=UTC)
DAY = timedelta(days=1)
HOUR = timedelta(hours=1)
NOV1 = datetime(2026, 11, 1, tzinfo=UTC)
CLASS = "tests.B46Siblings"
OTHER = "tests.B46Other"
WINDOW = (datetime(2024, 1, 1, tzinfo=UTC), datetime(2025, 1, 1, tzinfo=UTC))
SEALED_WINDOW = (SEAL, NOV1)
SEALED_CAL = Calendar(start=SEAL, step=DAY, n=214)  # 1 Apr to 1 Nov 2026: 214 days


def utc(y: int, m: int, d: int, h: int = 0) -> datetime:
    return datetime(y, m, d, h, tzinfo=UTC)


def hyp(app, label: str, fast: list[int] | None, *, cls: str = CLASS) -> str:
    """A hypothesis registered now; a grid ``{"fast": fast}`` (None: no grid)."""
    return register_hypothesis(
        app,
        statement=f"B46 hypothesis {label}: a test idea for the sealed-look ledger.",
        prediction="p",
        strategy_class=cls,
        grid=None if fast is None else {"fast": fast},
    ).hypothesis_id


def trial(app, hypothesis_id: str, *, cls: str = CLASS, fast: int = 1, kind: str = "SEARCH",
          window=WINDOW, seed: int = 7) -> str:
    return start_trial(
        app,
        hypothesis_id=hypothesis_id,
        kind=kind,
        strategy_class=cls,
        params={"fast": fast},
        dataset_hash="d" * 64,
        window=window,
        cost_config_hash="c" * 64,
        seed=seed,
        code_coordinate=FAKE_COORDINATE,
    ).trial_id


def config(app, hypothesis_id: str, *, asset: str = "BTC", end: datetime = NOV1,
           series_key: str | None = None, cls: str = CLASS, fast: int = 1) -> tuple[str, dict]:
    """A frozen edge-check config as B47 will hand it over, and its hash."""
    cfg = {
        "hypothesis_id": hypothesis_id,
        "candidate_trial_id": trial(app, hypothesis_id, cls=cls, fast=fast),
        "asset": asset,
        "look_end": end,
        "series_key": series_key,
    }
    return content_hash(cfg), cfg


def look(app, hypothesis_id: str, **kw) -> Look:
    return take_look(app, *config(app, hypothesis_id, **kw))


def refused(fn, *args, **kwargs) -> str:
    """The sqlstate a ``LookRefused`` carries."""
    with pytest.raises(LookRefused) as caught:
        fn(*args, **kwargs)
    return caught.value.sqlstate


def count(conn, table: str, where: str = "TRUE", params=()) -> int:
    return conn.execute(f"SELECT count(*) FROM mnemosyne.{table} WHERE {where}", params).fetchone()[0]


@pytest.fixture
def h(app):
    """H1, H2 siblings (overlapping grids, same class); H3 unrelated."""
    return {
        "H1": hyp(app, "H1", [1, 2]),
        "H2": hyp(app, "H2", [2, 3]),
        "H3": hyp(app, "H3", [1, 2], cls=OTHER),
    }


# ------------------------------------------------------------- the ledger


def test_row0_a_look_with_no_config_hash_is_refused_23502(app, h):
    _, cfg = config(app, h["H1"])
    assert refused(take_look, app, None, cfg) == "23502"
    assert count(app, "sealed_look") == 0


def test_row1_h1_looks_at_btc_and_two_member_rows_are_written(app, h):
    one = look(app, h["H1"])
    assert (one.asset, one.series_key, one.look_start, one.look_end) == ("BTC", None, SEAL, NOV1)
    assert one.hypothesis_id == h["H1"]
    assert set(one.members) == {h["H1"], h["H2"]}
    assert count(app, "sealed_look_member", "look_id = %s", (one.look_id,)) == 2


def test_rows_2_to_4_a_second_look_by_h1_or_its_sibling_is_refused_23p01(app, h):
    look(app, h["H1"])
    assert refused(look, app, h["H1"], end=utc(2026, 12, 1)) == "23P01"  # row 2
    assert refused(look, app, h["H1"], end=utc(2026, 11, 2)) == "23P01"  # row 3: one day more
    assert refused(look, app, h["H2"], fast=2) == "23P01"  # row 4: the sibling
    assert count(app, "sealed_look") == 1
    assert count(app, "sealed_look_member") == 2


def test_row5_h3_unrelated_is_stored_and_row6_h1_on_eth_is_stored(app, h):
    look(app, h["H1"])
    three = look(app, h["H3"], cls=OTHER)
    assert three.members == (h["H3"],)
    eth = look(app, h["H1"], asset="ETH")
    assert eth.asset == "ETH" and set(eth.members) == {h["H1"], h["H2"]}
    assert count(app, "sealed_look") == 3


def test_row7_a_look_not_starting_at_the_anchor_is_refused_p0001(app, h):
    look(app, h["H1"])  # stores BTC's anchor
    h4 = hyp(app, "H4", None, cls="tests.B46Lonely")
    candidate = trial(app, h4, cls="tests.B46Lonely", kind="VERIFICATION")
    state = refused(
        looks._store_look, app, edge_config_hash="cfg-row7", hypothesis_id=h4,
        candidate_trial_id=candidate, asset="BTC", series_key=None,
        look_start=utc(2026, 7, 1), look_end=NOV1, members=(h4,),
    )
    assert state == "P0001"
    assert count(app, "sealed_look", "hypothesis_id = %s", (h4,)) == 0


def test_row8_member_rows_without_the_requester_are_refused_p0001(app, h):
    look(app, h["H3"], cls=OTHER)  # stores BTC's anchor
    h4 = hyp(app, "H4", None, cls="tests.B46Lonely")
    h5 = hyp(app, "H5", None, cls="tests.B46Lonely2")
    candidate = trial(app, h4, cls="tests.B46Lonely", kind="VERIFICATION")
    state = refused(
        looks._store_look, app, edge_config_hash="cfg-row8", hypothesis_id=h4,
        candidate_trial_id=candidate, asset="BTC", series_key=None,
        look_start=SEAL, look_end=NOV1, members=(h5,),
    )
    assert state == "P0001"
    assert count(app, "sealed_look_member", "hypothesis_id = %s", (h5,)) == 0


def test_row9_after_any_refusal_no_row_of_the_refused_look_exists(app, h, superuser):
    look(app, h["H1"])
    before = {t: count(superuser, t) for t in ("sealed_look", "sealed_look_member", "seal_anchor")}
    for end in (utc(2026, 12, 1), utc(2026, 11, 2)):
        refused(look, app, h["H1"], end=end)
    refused(look, app, h["H2"], fast=2)
    _, cfg = config(app, h["H3"], cls=OTHER)
    refused(take_look, app, None, cfg)
    after = {t: count(superuser, t) for t in before}
    assert after == before == {"sealed_look": 1, "sealed_look_member": 2, "seal_anchor": 1}


def test_row10_a_chain_shares_one_look(app):
    a, b, c = (hyp(app, n, g, cls="tests.B46Chain") for n, g in
               (("A", [1, 2]), ("B", [2, 3]), ("C", [3, 4])))
    assert set(members_for(app, a)) == {a, b, c}
    first = look(app, a, cls="tests.B46Chain")
    assert set(first.members) == {a, b, c}
    assert count(app, "sealed_look_member", "look_id = %s", (first.look_id,)) == 3
    assert refused(look, app, c, cls="tests.B46Chain", fast=3) == "23P01"


def test_row11_a_chain_extended_after_the_look_still_cant_look(app):
    a, b, c = (hyp(app, n, g, cls="tests.B46Chain") for n, g in
               (("A", [1, 2]), ("B", [2, 3]), ("C", [3, 4])))
    look(app, a, cls="tests.B46Chain")
    d = hyp(app, "D", [4, 5], cls="tests.B46Chain")
    e = hyp(app, "E", [5, 6], cls="tests.B46Chain")
    assert set(members_for(app, d)) == {a, b, c, d, e}
    assert refused(look, app, d, cls="tests.B46Chain", fast=4) == "23P01"
    assert count(app, "sealed_look_member", "hypothesis_id = ANY(%s)", ([d, e],)) == 0


def test_row11b_a_fresh_chain_of_four_shares_one_look(app):
    p, q, r, s = (hyp(app, n, g, cls="tests.B46Chain2") for n, g in
                  (("P", [10, 11]), ("Q", [11, 12]), ("R", [12, 13]), ("S", [13, 14])))
    last = look(app, s, cls="tests.B46Chain2", fast=13)
    assert set(last.members) == {p, q, r, s}
    assert refused(look, app, p, cls="tests.B46Chain2", fast=10) == "23P01"


def test_row13_two_sessions_taking_the_same_look_at_once_one_succeeds_each_time(app, store_dsn):
    for i in range(20):
        cls = f"tests.B46Race{i}"
        hid = hyp(app, f"race {i}", [1, 2], cls=cls)
        edge, cfg = config(app, hid, cls=cls)
        barrier = threading.Barrier(2)
        outcomes: list[object] = []

        def attempt(barrier=barrier, outcomes=outcomes, edge=edge, cfg=cfg):
            with connect(store_dsn, "chronos_app") as conn:
                barrier.wait()
                try:
                    outcomes.append(take_look(conn, edge, cfg))
                except LookRefused as exc:
                    outcomes.append(exc.sqlstate)

        threads = [threading.Thread(target=attempt) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        stored = [o for o in outcomes if isinstance(o, Look)]
        assert len(stored) == 1, (i, outcomes)
        assert [o for o in outcomes if not isinstance(o, Look)] == ["23P01"], (i, outcomes)
        assert count(app, "sealed_look", "hypothesis_id = %s", (hid,)) == 1


def test_a_series_look_and_a_plain_look_by_h3_dont_block_each_other(app, h):
    register_series_window(app, "kraken-trades", "BTC", utc(2026, 6, 1), utc(2027, 1, 1))
    series = look(app, h["H3"], cls=OTHER, series_key="kraken-trades", end=utc(2027, 3, 1))
    plain = look(app, h["H3"], cls=OTHER, fast=2)
    assert (series.series_key, series.look_start) == ("kraken-trades", utc(2027, 1, 1))
    assert (plain.series_key, plain.look_start) == (None, SEAL)
    assert {x.look_id for x in looks_for(app, hypothesis_id=h["H3"])} == {
        series.look_id, plain.look_id}


def test_registering_a_series_window_again_with_another_x_is_refused(app):
    register_series_window(app, "kraken-trades", "BTC", utc(2026, 6, 1), utc(2027, 1, 1))
    with pytest.raises(LookRefused):
        register_series_window(app, "kraken-trades", "BTC", utc(2026, 6, 1), utc(2027, 2, 1))
    assert count(app, "series_window") == 1


def test_the_anchor_is_stored_once_from_the_protected_file(app, h):
    look(app, h["H1"])
    look(app, h["H3"], cls=OTHER)
    rows = app.execute("SELECT asset, series_key, anchor_at FROM mnemosyne.seal_anchor").fetchall()
    assert rows == [("BTC", "", SEAL)]


# ------------------------------------------------- row 12: B09's attacks


def _fill(app) -> dict:
    """Three rows or more in each of the six tables."""
    hs = [hyp(app, f"fill {i}", [1, 2], cls=f"tests.B46Fill{i}") for i in range(3)]
    for i, key in enumerate(("kraken-trades", "news-a", "news-b")):
        register_series_window(app, key, "BTC", utc(2026, 6, 1), utc(2027, 1, 1 + i))
    taken = [look(app, hs[0], cls="tests.B46Fill0", series_key="kraken-trades",
                  end=utc(2027, 3, 1))]
    taken += [look(app, hid, cls=f"tests.B46Fill{i}") for i, hid in enumerate(hs)]
    taken += [look(app, hs[0], cls="tests.B46Fill0", asset="ETH")]
    for i, lk in enumerate(taken[1:4]):
        reader = trial(app, lk.hypothesis_id, cls=f"tests.B46Fill{i}", kind="VERIFICATION",
                       window=SEALED_WINDOW)
        bind_reader(app, lk.look_id, reader)
        store_result(app, _result(reader, look_id=lk.look_id))
    return {"looks": taken}


ATTACK_TABLES = {
    "mnemosyne.seal_anchor": (
        "anchor_at = '2026-07-01T00:00:00Z'",
        ("INSERT INTO mnemosyne.seal_anchor (seq, asset, series_key, anchor_at, source,"
        " recorded_at, row_hash) VALUES (1, 'BTC', '', now(), 'x', now(), 'x')"
        " ON CONFLICT (seq) DO UPDATE SET anchor_at = '2026-07-01T00:00:00Z'"),
    ),
    "mnemosyne.series_window": (
        "x_at = '2027-06-01T00:00:00Z'",
        ("INSERT INTO mnemosyne.series_window (seq, series_key, asset, research_start, x_at,"
        " registered_at, row_hash) VALUES (1, 'k', 'BTC', now(), now() + interval '1 day',"
        " now(), 'x') ON CONFLICT (seq) DO UPDATE SET x_at = '2027-06-01T00:00:00Z'"),
    ),
    "mnemosyne.sealed_look": (
        "look_end = '2026-05-01T00:00:00Z'",
        ("INSERT INTO mnemosyne.sealed_look (seq, look_id, edge_config_hash, hypothesis_id,"
        " candidate_trial_id, asset, series_key, look_start, look_end, taken_at, row_hash)"
        " VALUES (1, 'l', 'e', 'h', 't', 'BTC', '', now(), now() + interval '1 day', now(), 'x')"
        " ON CONFLICT (seq) DO UPDATE SET look_end = '2026-05-01T00:00:00Z'"),
    ),
    "mnemosyne.sealed_look_member": (
        "look_end = '2026-04-02T00:00:00Z'",
        ("INSERT INTO mnemosyne.sealed_look_member (seq, look_id, hypothesis_id, asset,"
        " series_key, look_start, look_end, row_hash) VALUES (1, 'l', 'h', 'BTC', '', now(),"
        " now() + interval '1 day', 'x')"
        " ON CONFLICT (seq) DO UPDATE SET look_end = '2026-04-02T00:00:00Z'"),
    ),
    "mnemosyne.sealed_look_reader": (
        "trial_id = 'someone-else'",
        ("INSERT INTO mnemosyne.sealed_look_reader (seq, look_id, trial_id, bound_at, row_hash)"
        " VALUES (1, 'l', 't', now(), 'x') ON CONFLICT (seq) DO UPDATE SET trial_id = 'x'"),
    ),
    "mnemosyne.trial_footprint_look": (
        "look_id = 'another-look'",
        ("INSERT INTO mnemosyne.trial_footprint_look (seq, trial_id, look_id, row_hash)"
        " VALUES (1, 't', 'l', 'x') ON CONFLICT (seq) DO UPDATE SET look_id = 'x'"),
    ),
}
REFERENCED = {"mnemosyne.sealed_look"}  # TRUNCATE is refused by Postgres first (0A000)


def attacks(table: str) -> list[str]:
    overwrite, upsert = ATTACK_TABLES[table]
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


@pytest.mark.parametrize("table", list(ATTACK_TABLES))
def test_row12_app_role_is_refused_8_of_8_with_42501(app, superuser, table):
    _fill(app)
    before = _rows(superuser, table)
    assert len(before) >= 3
    codes = [_outcome(app, statement)[0] for statement in attacks(table)]
    assert codes == ["42501"] * 8
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


@pytest.mark.parametrize("table", list(ATTACK_TABLES))
def test_row12_owner_is_refused_statements_1_to_5(app, owner, superuser, table):
    _fill(app)
    before = _rows(superuser, table)
    outcomes = [_outcome(owner, statement) for statement in attacks(table)[:5]]
    truncate = "0A000" if table in REFERENCED else "P0001"
    assert [code for code, _ in outcomes] == ["P0001"] * 4 + [truncate], outcomes
    assert all("append-only" in m for code, m in outcomes if code == "P0001"), outcomes
    assert _rows(superuser, table) == before
    assert audit(superuser) == []


def test_row12_owner_truncate_cascade_of_the_looks_is_refused_by_the_trigger(app, owner, superuser):
    _fill(app)
    before = {t: _rows(superuser, t) for t in ATTACK_TABLES}
    code, message = _outcome(owner, "TRUNCATE mnemosyne.sealed_look CASCADE")
    assert code == "P0001" and "append-only" in message
    assert {t: _rows(superuser, t) for t in ATTACK_TABLES} == before


def test_every_new_row_is_hashed_and_journaled(app, superuser):
    _fill(app)
    assert audit(superuser) == []
    for table in ATTACK_TABLES:
        name = table.split(".")[1]
        assert count(superuser, "journal", "kind = %s", (name,)) == count(superuser, name), table


# ---------------------------------------------------------- one reader


def test_one_reader_per_look_and_it_must_be_the_candidate(app, h):
    one = look(app, h["H1"])
    other = trial(app, h["H1"], kind="VERIFICATION", fast=2, window=SEALED_WINDOW)
    assert refused(bind_reader, app, one.look_id, other) == "P0001"  # params differ
    search = trial(app, h["H1"], kind="SEARCH", fast=1, window=SEALED_WINDOW)
    assert refused(bind_reader, app, one.look_id, search) == "P0001"  # not VERIFICATION
    reader = trial(app, h["H1"], kind="VERIFICATION", window=SEALED_WINDOW)
    bind_reader(app, one.look_id, reader)
    second = trial(app, h["H1"], kind="VERIFICATION", window=SEALED_WINDOW, seed=8)
    assert refused(bind_reader, app, one.look_id, second) == "23505"
    assert count(app, "sealed_look_reader") == 1


# ------------------------------------------------------------- the audit


def test_audit_reports_a_look_that_left_out_a_sibling_registered_before_it(app, h):
    candidate = trial(app, h["H1"], kind="VERIFICATION")
    cut = looks._store_look(
        app, edge_config_hash="cfg-cut", hypothesis_id=h["H1"], candidate_trial_id=candidate,
        asset="BTC", series_key=None, look_start=SEAL, look_end=NOV1, members=(h["H1"],),
        validation=load_validation(),
    )
    found = audit_looks(app, load_validation())
    assert [(f.look_id, f.problem) for f in found] == [(cut.look_id, "chain cut short")]
    assert h["H2"] in found[0].detail


def test_audit_reports_a_chain_cut_short_at_one_step(app):
    a, b, c = (hyp(app, n, g, cls="tests.B46Chain") for n, g in
               (("A", [1, 2]), ("B", [2, 3]), ("C", [3, 4])))
    candidate = trial(app, a, cls="tests.B46Chain", kind="VERIFICATION")
    cut = looks._store_look(
        app, edge_config_hash="cfg-cut", hypothesis_id=a, candidate_trial_id=candidate,
        asset="BTC", series_key=None, look_start=SEAL, look_end=NOV1, members=(a, b),
        validation=load_validation(),
    )
    found = audit_looks(app, load_validation())
    assert [(f.look_id, f.problem) for f in found] == [(cut.look_id, "chain cut short")]
    assert c in found[0].detail


def test_audit_does_not_report_a_sibling_registered_after_the_look(app):
    a = hyp(app, "A", [1, 2], cls="tests.B46Chain")
    look(app, a, cls="tests.B46Chain")
    hyp(app, "B", [2, 3], cls="tests.B46Chain")
    assert audit_looks(app, load_validation()) == []


def test_audit_reports_an_anchor_that_differs_from_the_protected_file(app, h):
    look(app, h["H1"])
    real = load_validation()
    moved = replace(real, seal={**real.seal, "BTC": utc(2026, 5, 1)})
    assert audit_looks(app, real) == []
    found = audit_looks(app, moved)
    assert [(f.problem, f.detail.startswith("BTC")) for f in found] == [
        ("anchor differs from the protected file", True)]


def test_audit_reports_a_footprint_naming_a_look_it_isnt_the_reader_of(app, h, superuser):
    one = look(app, h["H1"])
    reader = trial(app, h["H1"], kind="VERIFICATION", window=SEALED_WINDOW)
    bind_reader(app, one.look_id, reader)
    store_result(app, _result(reader, look_id=one.look_id))
    assert audit_looks(app, load_validation()) == []
    # The attack: another trial's stored footprint is given look #1's id directly.
    intruder = trial(app, h["H3"], cls=OTHER, kind="VERIFICATION", window=SEALED_WINDOW)
    store_result(app, _result(intruder))
    row = {"trial_id": intruder, "look_id": one.look_id}
    app.execute(
        "INSERT INTO mnemosyne.trial_footprint_look (trial_id, look_id, row_hash)"
        " VALUES (%s, %s, %s)", (intruder, one.look_id, content_hash(row)),
    )
    found = audit_looks(app, load_validation())
    assert [(f.look_id, f.problem) for f in found] == [
        (one.look_id, "footprint names a look but isn't its bound reader")]
    assert intruder in found[0].detail


# ---------------------------------------------------- the look id, stored


def _result(trial_id: str, *, look_id: str | None = None, assets=("BTC",),
            read: datetime = NOV1 - HOUR, calendar: Calendar = SEALED_CAL) -> TrialResult:
    return TrialResult(
        trial_id=trial_id,
        calendar=calendar,
        net_returns=np.zeros(calendar.n),
        trades=(),
        footprint=Footprint(
            assets=tuple(assets),
            max_timestamp_read=read,
            snapshot_hashes=("e" * 64,),
            code_coordinate=FAKE_COORDINATE,
            partial=False,
            look_id=look_id,
        ),
    )


def test_a_footprint_naming_a_look_is_stored_and_given_back(app, h, superuser):
    one = look(app, h["H1"])
    reader = trial(app, h["H1"], kind="VERIFICATION", window=SEALED_WINDOW)
    bind_reader(app, one.look_id, reader)
    stored = _result(reader, look_id=one.look_id)
    store_result(app, stored)
    back = load_result(app, reader)
    assert back == stored and back.footprint.look_id == one.look_id
    assert count(superuser, "trial_footprint_look") == 1
    assert count(superuser, "journal", "kind = 'trial_footprint_look'") == 1
    assert audit(superuser) == []


def test_a_footprint_without_a_look_stores_no_side_row_and_b11s_row_unchanged(app, h, superuser):
    t = trial(app, h["H1"])
    stored = _result(t, calendar=Calendar(start=WINDOW[0], step=DAY, n=366), read=WINDOW[1] - HOUR)
    store_result(app, stored)
    assert load_result(app, t) == stored and load_result(app, t).footprint.look_id is None
    assert count(superuser, "trial_footprint_look") == 0
    columns = [c for (c,) in superuser.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = 'mnemosyne'"
        " AND table_name = 'trial_footprint' ORDER BY ordinal_position")]
    assert columns == ["seq", "trial_id", "assets", "max_timestamp_read", "snapshot_hashes",
                       "code_coordinate", "partial", "gaps", "series", "row_hash"]
    fp = stored.footprint
    b11_row = {  # exactly what B11 hashed, before this build
        "trial_id": t, "assets": list(fp.assets), "max_timestamp_read": fp.max_timestamp_read,
        "snapshot_hashes": list(fp.snapshot_hashes), "code_coordinate": FAKE_COORDINATE,
        "partial": False, "gaps": [], "series": None,
    }
    (row_hash,) = superuser.execute(
        "SELECT row_hash FROM mnemosyne.trial_footprint WHERE trial_id = %s", (t,)).fetchone()
    assert row_hash == content_hash(b11_row)


def test_a_footprint_naming_a_look_that_doesnt_exist_is_refused_and_nothing_stored(app, h, superuser):
    t = trial(app, h["H1"], kind="VERIFICATION", window=SEALED_WINDOW)
    with pytest.raises(ResultRefused, match="no-such-look"):
        store_result(app, _result(t, look_id="no-such-look"))
    for table in ("trial_returns", "trial_trade", "trial_footprint", "trial_footprint_look"):
        assert count(superuser, table, "trial_id = %s", (t,)) == 0, table


def test_the_two_footprints_still_match_field_for_field():
    from dataclasses import fields

    from chronos2.mnemosyne import result as b11
    from chronos2.oceanus import door

    ours = [(f.name, f.default) for f in fields(door.Footprint)]
    theirs = [(f.name, f.default) for f in fields(b11.Footprint) if f.name != "code_coordinate"]
    assert ours == theirs and ours[-1] == ("look_id", None)


# ------------------------------------------------------- the seal audit


@pytest.fixture
def two_looks(app):
    """Look #1: BTC [1 Apr, 1 Nov), reader R. Look #2: BTC, an unrelated
    hypothesis, the same range, reader Q. The readers are bound later."""
    h1 = hyp(app, "H1", [1, 2])
    hu = hyp(app, "HU", [1, 2], cls=OTHER)
    one, two = look(app, h1), look(app, hu, cls=OTHER)
    r = trial(app, h1, kind="VERIFICATION", window=SEALED_WINDOW)
    q = trial(app, hu, cls=OTHER, kind="VERIFICATION", window=SEALED_WINDOW)
    return {"one": one, "two": two, "R": r, "Q": q, "h1": h1}


def _bind(app, s):
    bind_reader(app, s["one"].look_id, s["R"])
    bind_reader(app, s["two"].look_id, s["Q"])


def _findings(app):
    return [(f.asset, f.problem) for f in audit_seal(app, load_validation())]


LAST = utc(2026, 10, 31, 23)


def test_s1_the_bound_readers_read_inside_its_look_is_the_one_excused_read(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], look_id=two_looks["one"].look_id, read=LAST))
    assert _findings(app) == []


def test_s2_the_reader_naming_no_look_is_reported(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], read=LAST))
    assert _findings(app) == [("BTC", "sealed data read")]


def test_s3_another_trial_naming_look_1_is_reported(app, two_looks):
    _bind(app, two_looks)
    other = trial(app, two_looks["h1"], kind="VERIFICATION", window=SEALED_WINDOW, seed=9)
    store_result(app, _result(other, look_id=two_looks["one"].look_id, read=LAST))
    assert _findings(app) == [("BTC", "sealed data read")]


def test_s4_the_reader_naming_look_2_is_reported(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], look_id=two_looks["two"].look_id, read=LAST))
    assert _findings(app) == [("BTC", "sealed data read")]


def test_s5_naming_look_1_before_any_reader_is_bound_is_reported(app, two_looks):
    store_result(app, _result(two_looks["R"], look_id=two_looks["one"].look_id, read=LAST))
    assert _findings(app) == [("BTC", "sealed data read")]


def test_s6_the_reader_naming_look_1_for_eth_is_reported(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], look_id=two_looks["one"].look_id, read=LAST,
                              assets=("ETH",)))
    assert _findings(app) == [("ETH", "sealed data read")]


def test_s7_btc_and_eth_under_a_btc_look_is_reported_for_eth_only(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], look_id=two_looks["one"].look_id, read=LAST,
                              assets=("BTC", "ETH")))
    assert _findings(app) == [("ETH", "sealed data read")]


def test_s8_a_last_bar_opening_exactly_at_the_looks_end_is_reported(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], look_id=two_looks["one"].look_id, read=NOV1))
    assert _findings(app) == [("BTC", "sealed data read")]


def test_s9_a_series_looks_reader_reading_before_the_looks_range_is_reported(app):
    register_series_window(app, "kraken-trades", "BTC", utc(2026, 6, 1), utc(2027, 1, 1))
    hk = hyp(app, "HK", [1, 2], cls="tests.B46Series")
    series = look(app, hk, cls="tests.B46Series", series_key="kraken-trades", end=utc(2027, 3, 1))
    assert series.look_start == utc(2027, 1, 1)
    window = (utc(2026, 6, 1), utc(2027, 1, 1))
    reader = trial(app, hk, cls="tests.B46Series", kind="VERIFICATION", window=window)
    bind_reader(app, series.look_id, reader)
    store_result(app, _result(reader, look_id=series.look_id, read=utc(2026, 12, 31, 23),
                              calendar=Calendar(start=window[0], step=DAY, n=214)))
    assert _findings(app) == [("BTC", "sealed data read")]


def test_s10_an_asset_with_no_seal_date_is_reported_look_or_no_look(app, two_looks):
    _bind(app, two_looks)
    store_result(app, _result(two_looks["R"], look_id=two_looks["one"].look_id, read=LAST,
                              assets=("BTC", "SOL")))
    assert _findings(app) == [("SOL", "no seal defined")]


def test_s11_an_ordinary_research_trial_reading_the_seal_is_reported_as_before(app, two_looks):
    research = trial(app, two_looks["h1"], fast=2)
    store_result(app, _result(research, read=SEAL,
                              calendar=Calendar(start=WINDOW[0], step=DAY, n=366)))
    found = audit_seal(app, load_validation())
    assert [(f.trial_id, f.asset, f.problem) for f in found] == [
        (research, "BTC", "sealed data read")]


def test_audit_seal_keeps_its_signature_and_its_findings_fields():
    import inspect
    from dataclasses import fields

    from chronos2.mnemosyne import store

    assert list(inspect.signature(store.audit_seal).parameters) == ["conn", "validation"]
    assert [f.name for f in fields(store.SealFinding)] == [
        "trial_id", "asset", "problem", "max_timestamp_read", "seal_at", "validation_sha256"]

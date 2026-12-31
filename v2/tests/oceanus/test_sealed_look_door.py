"""B46 known answers: the door's ``sealed_look`` purpose, one reader per look.

The door's sealed path is ``get_sealed_bars``: B14's ``get_bars`` keeps its
signature (B14's test pins it to ``key, start, end, purpose, root``) and still
refuses ``purpose="sealed_look"``, which carries no look id. Every expected value
is the spec's "Door" list (``specs/B46-sealed-look-ledger.md``), written before
the code.

Synthetic hourly BTC and ETH bars (Kraken ``XBTUSD``, ``ETHUSD``) from
2026-02-25T00:00Z to 2026-11-03T00:00Z. Look #1: H1, BTC, ``[2026-04-01,
2026-11-01)``. The store is a throwaway migrated Postgres database: if Postgres
can't be reached the test fails, it never skips.
"""

from __future__ import annotations

import inspect
import os
import re
import secrets
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from chronos2.core.canonical import content_hash
from chronos2.core.protected import load_validation
from chronos2.mnemosyne import result as b11
from chronos2.oceanus.door import SealedDataError, get_bars, get_sealed_bars
from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.store import store_bars

HOUR = timedelta(hours=1)
DAY = timedelta(days=1)
SEAL = datetime(2026, 4, 1, tzinfo=UTC)
NOV1 = datetime(2026, 11, 1, tzinfo=UTC)
FIRST = datetime(2026, 2, 25, tzinfo=UTC)
LAST_END = datetime(2026, 11, 3, tzinfo=UTC)
BTC = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.H1)
ETH = SeriesKey(instrument_id="ETHUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.H1)
COORDINATE = {"git_commit": "0" * 40, "lock_hash": "a" * 64, "engine": "none"}
CLASS = "tests.B46Door"
SEALED_WINDOW = (SEAL, NOV1)


def utc(m: int, d: int, h: int = 0) -> datetime:
    return datetime(2026, m, d, h, tzinfo=UTC)


def hourly(first: datetime, end: datetime) -> pd.DataFrame:
    times = pd.date_range(first, end, freq="1h", inclusive="left", tz="UTC")
    n = len(times)
    base = 60_000.0 + np.arange(n, dtype=np.float64)
    return pd.DataFrame(
        {
            "open_time": times,
            "open": base,
            "high": base + 5.0,
            "low": base - 5.0,
            "close": base + 1.0,
            "volume": np.full(n, 2.5),
            "is_final": np.ones(n, dtype=bool),
        },
        columns=BAR_COLUMNS,
    )


@pytest.fixture
def root(tmp_path):
    store_bars(tmp_path, BTC, hourly(FIRST, LAST_END))
    store_bars(tmp_path, ETH, hourly(FIRST, LAST_END))
    return tmp_path


@pytest.fixture
def app():
    """A throwaway migrated database, logged in as ``chronos_app``."""
    from chronos2.mnemosyne.db import connect
    from chronos2.mnemosyne.migrate import apply_migrations

    dsn = os.environ.get("CHRONOS2_TEST_DSN", "postgresql://postgres@localhost:5432/postgres")
    admin = psycopg.connect(dsn, autocommit=True, connect_timeout=5)
    name = f"chronos2_b46_{secrets.token_hex(4)}"
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        db = make_conninfo(dsn, dbname=name)
        with psycopg.connect(db, autocommit=True) as owner:
            apply_migrations(owner)
        with connect(db, "chronos_app") as conn:
            yield conn
    finally:
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        admin.close()


def _trial(app, hid: str, *, kind: str, fast: int = 1, seed: int = 7, window=SEALED_WINDOW) -> str:
    from chronos2.mnemosyne.ontology import start_trial

    return start_trial(
        app, hypothesis_id=hid, kind=kind, strategy_class=CLASS, params={"fast": fast},
        dataset_hash="d" * 64, window=window, cost_config_hash="c" * 64, seed=seed,
        code_coordinate=COORDINATE,
    ).trial_id


@pytest.fixture
def look1(app):
    """Look #1 by H1 at BTC, ending 2026-11-01; its candidate's reader trial R
    (not yet bound) and another VERIFICATION trial X with the same strategy."""
    from chronos2.mnemosyne.looks import take_look
    from chronos2.mnemosyne.ontology import register_hypothesis

    h1 = register_hypothesis(app, statement="B46 door H1", prediction="p", strategy_class=CLASS,
                             grid={"fast": [1, 2]}).hypothesis_id
    cfg = {
        "hypothesis_id": h1,
        "candidate_trial_id": _trial(app, h1, kind="SEARCH", window=(FIRST, SEAL)),
        "asset": "BTC",
        "look_end": NOV1,
        "series_key": None,
    }
    lk = take_look(app, content_hash(cfg), cfg)
    return {"look": lk, "h1": h1, "R": _trial(app, h1, kind="VERIFICATION"),
            "X": _trial(app, h1, kind="VERIFICATION", seed=8)}


def _sealed(app, root, s, key=BTC, start=SEAL, end=NOV1, *, trial="R", look_id="look"):
    lid = s["look"].look_id if look_id == "look" else look_id
    return get_sealed_bars(key, start, end, look_id=lid, trial_id=s.get(trial, trial),
                           conn=app, root=root)


# ------------------------------------------------------------ known answers


def test_sealed_look_without_a_look_id_is_refused(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    with pytest.raises(SealedDataError):
        _sealed(app, root, look1, look_id=None)
    with pytest.raises(SealedDataError):
        get_bars(BTC, SEAL, NOV1, purpose="sealed_look", root=root)


def test_the_bound_reader_gets_the_looks_bars_and_the_footprint_names_the_look(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    got = _sealed(app, root, look1)
    times = got.frame["open_time"]
    assert len(got.frame) == 214 * 24
    assert times.iloc[0] == SEAL and times.iloc[-1] == NOV1 - HOUR
    fp = got.footprint
    assert fp.look_id == look1["look"].look_id
    assert (fp.assets, fp.max_timestamp_read, fp.partial, fp.series) == (("BTC",), NOV1 - HOUR,
                                                                          False, None)


def test_asking_one_hour_past_the_looks_end_is_refused(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    with pytest.raises(SealedDataError):
        _sealed(app, root, look1, end=utc(11, 1, 1))


def test_asking_for_eth_with_a_btc_look_is_refused(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    with pytest.raises(SealedDataError):
        _sealed(app, root, look1, key=ETH)


def test_with_no_bound_trial_the_read_is_refused(app, root, look1):
    with pytest.raises(SealedDataError):
        _sealed(app, root, look1)


def test_one_reader_a_second_binding_is_refused_23505(app, look1):
    from chronos2.mnemosyne.looks import LookRefused, bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    with pytest.raises(LookRefused) as caught:
        bind_reader(app, look1["look"].look_id, look1["X"])
    assert caught.value.sqlstate == "23505"


def test_a_trial_whose_parameters_differ_is_refused_at_binding(app, look1):
    from chronos2.mnemosyne.looks import LookRefused, bind_reader

    other = _trial(app, look1["h1"], kind="VERIFICATION", fast=2)
    with pytest.raises(LookRefused) as caught:
        bind_reader(app, look1["look"].look_id, other)
    assert caught.value.sqlstate == "P0001"


def test_the_bound_trial_may_read_twice_and_any_other_trial_is_refused(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    first = _sealed(app, root, look1)
    again = _sealed(app, root, look1)  # a resumed run
    assert first.footprint == again.footprint
    with pytest.raises(SealedDataError):
        _sealed(app, root, look1, trial="X")


def test_a_look_id_that_doesnt_exist_is_refused(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    bind_reader(app, look1["look"].look_id, look1["R"])
    with pytest.raises(SealedDataError):
        _sealed(app, root, look1, look_id="no-such-look")


def test_research_still_stops_at_the_seal_with_or_without_a_look(app, root, look1):
    from chronos2.mnemosyne.looks import bind_reader

    got = get_bars(BTC, utc(3, 1), SEAL, purpose="research", root=root)
    assert got.frame["open_time"].iloc[-1] == SEAL - HOUR and got.footprint.look_id is None
    with pytest.raises(SealedDataError):
        get_bars(BTC, utc(3, 1), SEAL + HOUR, purpose="research", root=root)
    bind_reader(app, look1["look"].look_id, look1["R"])
    with pytest.raises(SealedDataError):
        get_bars(BTC, utc(3, 1), SEAL + HOUR, purpose="research", root=root)


def test_get_bars_keeps_b14s_signature():
    assert list(inspect.signature(get_bars).parameters) == ["key", "start", "end", "purpose", "root"]


SPEC = Path(__file__).resolve().parents[3] / "docs/v2/build/specs/B46-sealed-look-ledger.md"


def test_the_sealed_read_is_the_one_the_merged_spec_names():
    """Review round 2 (Codex P1 on #251, door.py:183): the door's sealed read
    must be the merged contract's. The spec as amended by #276 names it
    ``get_sealed_bars(key, start, end, *, look_id, trial_id, conn, root)`` in
    its door paragraph and Deliver 3, with ``get_bars`` refusing
    ``purpose="sealed_look"``. Every naming of it in the spec must match the
    code's parameters, keyword-only marker included."""
    text = SPEC.read_text(encoding="utf-8")
    named = re.findall(r"get_sealed_bars\(([^)]*)\)", text)
    assert named, "the spec names no get_sealed_bars(...) signature"
    params = list(inspect.signature(get_sealed_bars).parameters.values())
    code = []
    for p in params:
        if p.kind is inspect.Parameter.KEYWORD_ONLY and "*" not in code:
            code.append("*")
        code.append(p.name)
    for sig in named:
        assert [part.strip() for part in sig.split(",")] == code
    deliver3 = next(line for line in text.splitlines() if line.startswith("3. `oceanus/door.py`"))
    assert "get_sealed_bars(" in deliver3 and 'refuses `purpose="sealed_look"`' in deliver3


# --------------------------------------------- across the join, end to end


def test_the_door_footprint_stored_passes_both_audits(app, root, look1):
    """The door's footprint, stored as B11's record, is the one excused read:
    audit_seal finds nothing and audit_looks finds nothing."""
    from chronos2.mnemosyne.looks import audit_looks, bind_reader
    from chronos2.mnemosyne.store import audit_seal, load_result, store_result

    bind_reader(app, look1["look"].look_id, look1["R"])
    fp = _sealed(app, root, look1).footprint
    record = b11.TrialResult(
        trial_id=look1["R"],
        calendar=b11.Calendar(start=SEAL, step=DAY, n=214),
        net_returns=np.zeros(214),
        trades=(),
        footprint=b11.Footprint(**asdict(fp), code_coordinate=COORDINATE),
    )
    store_result(app, record)
    assert load_result(app, look1["R"]).footprint.look_id == look1["look"].look_id
    validation = load_validation()
    assert audit_seal(app, validation) == []
    assert audit_looks(app, validation) == []


def test_the_same_footprint_stored_by_another_trial_is_reported_by_both_audits(app, root, look1):
    from chronos2.mnemosyne.looks import audit_looks, bind_reader
    from chronos2.mnemosyne.store import audit_seal, store_result

    bind_reader(app, look1["look"].look_id, look1["R"])
    fp = _sealed(app, root, look1).footprint
    record = b11.TrialResult(
        trial_id=look1["X"],
        calendar=b11.Calendar(start=SEAL, step=DAY, n=214),
        net_returns=np.zeros(214),
        trades=(),
        footprint=b11.Footprint(**asdict(fp), code_coordinate=COORDINATE),
    )
    store_result(app, record)
    validation = load_validation()
    assert [(f.trial_id, f.asset, f.problem) for f in audit_seal(app, validation)] == [
        (look1["X"], "BTC", "sealed data read")]
    assert [f.problem for f in audit_looks(app, validation)] == [
        "footprint names a look but isn't its bound reader"]

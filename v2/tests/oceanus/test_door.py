"""B14 known answers: the data door, its seal guard and its footprint.

Synthetic hourly BTC data (Kraken ``XBTUSD``) from 2026-03-25T00:00Z up to
2026-04-05T00:00Z; the seal is the protected file's ``BTC`` date,
2026-04-01T00:00:00Z (B11's ``load_validation``). Every expected value below
is the spec's table, written before the door existed.

The cross-check with B11's ``audit_seal`` stores real results in a throwaway
Postgres database, made the way B09's test harness makes one: if Postgres
can't be reached the test fails, it never skips.
"""

from __future__ import annotations

import inspect
import os
import secrets
from dataclasses import asdict, fields, replace
from datetime import UTC, date, datetime, timedelta

import numpy as np
import pandas as pd
import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from chronos2.core.protected import load_validation
from chronos2.mnemosyne import result as b11
from chronos2.oceanus import door
from chronos2.oceanus.door import (
    BarsResult,
    DataIntegrityError,
    Footprint,
    SealedDataError,
    available_range,
    get_bars,
)
from chronos2.oceanus.instruments import UnknownInstrumentError
from chronos2.oceanus.schema import BAR_COLUMNS, SeriesKey, Timeframe
from chronos2.oceanus.store import snapshot_hash, store_bars

HOUR = timedelta(hours=1)
FIRST = datetime(2026, 3, 25, tzinfo=UTC)
LAST_END = datetime(2026, 4, 5, tzinfo=UTC)
SEAL = datetime(2026, 4, 1, tzinfo=UTC)
KEY = SeriesKey(instrument_id="XBTUSD", source="kraken", asset_class="crypto", timeframe=Timeframe.H1)


def t(month: int, day: int, hour: int = 0, second: int = 0) -> datetime:
    return datetime(2026, month, day, hour, 0, second, tzinfo=UTC)


def hourly(first: datetime, end: datetime) -> pd.DataFrame:
    """Completed hourly bars opening at every hour in ``[first, end)``."""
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
    """A store holding the synthetic BTC series, 264 bars."""
    store_bars(tmp_path, KEY, hourly(FIRST, LAST_END))
    return tmp_path


# ------------------------------------------------------------ known answers


def test_row1_a_read_up_to_the_seal_returns_48_bars_and_its_footprint(root):
    got = get_bars(KEY, t(3, 30), t(4, 1), purpose="research", root=root)
    assert isinstance(got, BarsResult)
    assert len(got.frame) == 48
    assert got.frame["open_time"].iloc[0] == t(3, 30)
    assert got.frame["open_time"].iloc[-1] == t(3, 31, 23)  # the last bar opens 03-31T23:00Z
    fp = got.footprint
    assert isinstance(fp, Footprint)
    assert fp.max_timestamp_read == datetime(2026, 3, 31, 23, 0, 0, tzinfo=UTC)
    assert fp.partial is False
    assert fp.gaps == ()
    assert fp.assets == ("BTC",)


def test_row2_an_end_one_second_past_the_seal_is_refused(root):
    with pytest.raises(SealedDataError):
        get_bars(KEY, t(3, 30), t(4, 1, second=1), purpose="research", root=root)


def test_row3_an_end_a_day_past_the_seal_is_refused(root):
    with pytest.raises(SealedDataError):
        get_bars(KEY, t(3, 30), t(4, 2), purpose="research", root=root)


def test_row4_a_sealed_look_is_refused_before_b46(root):
    with pytest.raises(SealedDataError, match="no sealed looks before B46"):
        get_bars(KEY, t(4, 1), t(4, 2), purpose="sealed_look", root=root)


def test_row4_a_sealed_look_is_refused_even_for_a_range_before_the_seal(root):
    with pytest.raises(SealedDataError, match="no sealed looks before B46"):
        get_bars(KEY, t(3, 30), t(3, 31), purpose="sealed_look", root=root)


def _validation_without(asset: str, tmp_path):
    """The real protected file with one asset's seal line removed, read
    through B11's own reader (so it is a genuine ``Validation``)."""
    real = load_validation()
    from chronos2.core.protected import VALIDATION_FILE

    lines = VALIDATION_FILE.read_text().splitlines(keepends=True)
    kept = [line for line in lines if not line.strip().startswith(f"{asset}:")]
    assert len(kept) == len(lines) - 1
    path = tmp_path / "validation-without.yaml"
    path.write_text("".join(kept))
    edited = load_validation(path)
    assert asset in real.seal and asset not in edited.seal
    return edited


def test_row5_an_instrument_whose_asset_has_no_seal_date_is_refused(root, tmp_path):
    unsealed = _validation_without("BTC", tmp_path)
    for start, end in ((t(3, 25), t(3, 26)), (t(3, 30), t(4, 1))):
        with pytest.raises(SealedDataError, match="no seal date"):
            door._read(KEY, start, end, purpose="research", root=root, seal=unsealed.seal)


def test_row6_an_instrument_not_in_the_mapping_is_refused(root):
    unknown = replace(KEY, instrument_id="DOGEUSD")
    store_bars(root, unknown, hourly(FIRST, SEAL))
    for start, end in ((t(3, 25), t(3, 26)), (t(3, 30), t(4, 1))):
        with pytest.raises(UnknownInstrumentError):
            get_bars(unknown, start, end, purpose="research", root=root)


def test_row7_a_bare_date_as_a_range_end_raises(root):
    with pytest.raises(TypeError, match="datetime"):
        get_bars(KEY, t(3, 30), date(2026, 3, 31), purpose="research", root=root)


# ------------------------------------------------- cross-check with B11 (audit_seal)


FAKE_COORDINATE = {"git_commit": "0" * 40, "lock_hash": "a" * 64, "engine": "none"}


@pytest.fixture
def app_conn():
    """A throwaway migrated database, logged in as ``chronos_app``."""
    from chronos2.mnemosyne.db import connect
    from chronos2.mnemosyne.migrate import apply_migrations

    dsn = os.environ.get("CHRONOS2_TEST_DSN", "postgresql://postgres@localhost:5432/postgres")
    admin = psycopg.connect(dsn, autocommit=True, connect_timeout=5)
    name = f"chronos2_b14_{secrets.token_hex(4)}"
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        db = make_conninfo(dsn, dbname=name)
        with psycopg.connect(db, autocommit=True) as owner:
            apply_migrations(owner)
        with connect(db, "chronos_app") as app:
            yield app
    finally:
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        admin.close()


def _store(app, footprint: Footprint, fast: int) -> str:
    from chronos2.mnemosyne.ontology import register_hypothesis, start_trial
    from chronos2.mnemosyne.store import store_result

    h = register_hypothesis(
        app,
        statement="B14 cross-check: a footprint from the door against B11's seal audit.",
        prediction="The first row's footprint passes; moved to the seal it fails.",
        strategy_class="tests.B14CrossCheck",
        grid={"fast": [1, 2]},
    )
    trial = start_trial(
        app,
        hypothesis_id=h.hypothesis_id,
        kind="SEARCH",
        strategy_class="tests.B14CrossCheck",
        params={"fast": fast},
        dataset_hash=footprint.snapshot_hashes[0],
        window=(t(3, 30), t(4, 1)),
        cost_config_hash="c" * 64,
        seed=7,
        code_coordinate=FAKE_COORDINATE,
    )
    store_result(
        app,
        b11.TrialResult(
            trial_id=trial.trial_id,
            calendar=b11.Calendar(start=t(3, 30), step=HOUR, n=48),
            net_returns=np.zeros(48),
            trades=(),
            footprint=b11.Footprint(**asdict(footprint), code_coordinate=FAKE_COORDINATE),
        ),
    )
    return trial.trial_id


def test_the_doors_footprint_is_b11s_footprint_less_the_code_coordinate():
    """Oceanus may not import Mnemosyne (B12's boundary test), so the door
    returns its own Footprint; the caller adds the code coordinate."""
    ours = [(f.name, f.default) for f in fields(Footprint)]
    theirs = [(f.name, f.default) for f in fields(b11.Footprint) if f.name != "code_coordinate"]
    assert ours == theirs


def test_the_first_rows_footprint_passes_audit_seal_and_moved_to_the_seal_fails(root, app_conn):
    from chronos2.mnemosyne.store import audit_seal

    validation = load_validation()
    fp = get_bars(KEY, t(3, 30), t(4, 1), purpose="research", root=root).footprint
    _store(app_conn, fp, fast=1)
    assert audit_seal(app_conn, validation) == []

    moved = replace(fp, max_timestamp_read=datetime(2026, 4, 1, 0, 0, 0, tzinfo=UTC))
    late = _store(app_conn, moved, fast=2)
    findings = audit_seal(app_conn, validation)
    assert [(f.trial_id, f.asset, f.problem) for f in findings] == [
        (late, "BTC", "sealed data read")
    ]


# ------------------------------------------------------------- further checks


def test_the_door_has_no_look_back_parameter():
    """Callers ask for explicit ranges; nothing takes a number of bars."""
    params = inspect.signature(get_bars).parameters
    assert list(params) == ["key", "start", "end", "purpose", "root"]
    for name in ("purpose", "root"):
        assert params[name].kind is inspect.Parameter.KEYWORD_ONLY
    for p in params.values():
        assert p.annotation not in (int, "int"), p


def test_gaps_three_missing_bars_give_partial_and_one_gap_range(tmp_path):
    bars = hourly(FIRST, LAST_END)
    missing = [t(3, 30, 5), t(3, 30, 6), t(3, 30, 7)]
    holed = bars[~bars["open_time"].isin(missing)].reset_index(drop=True)
    store_bars(tmp_path, KEY, holed)

    got = get_bars(KEY, t(3, 30), t(4, 1), purpose="research", root=tmp_path)
    assert got.footprint.partial is True
    assert got.footprint.gaps == ((t(3, 30, 5), t(3, 30, 8)),)
    assert len(got.frame) == 45  # nothing interpolated
    assert not got.frame["open_time"].isin(missing).any()
    assert got.footprint.max_timestamp_read == t(3, 31, 23)


def test_footprint_hash_is_the_snapshot_hash_of_the_frame_returned(root):
    got = get_bars(KEY, t(3, 30), t(4, 1), purpose="research", root=root)
    assert got.footprint.snapshot_hashes == (snapshot_hash(got.frame),)
    whole = get_bars(KEY, FIRST, SEAL, purpose="research", root=root)
    assert whole.footprint.snapshot_hashes != got.footprint.snapshot_hashes


def test_max_timestamp_read_comes_from_the_data_not_the_request(tmp_path):
    """Stored bars stop at 03-31T10:00Z; a read to the seal reports the last
    bar actually returned, not the end asked for."""
    store_bars(tmp_path, KEY, hourly(FIRST, t(3, 31, 11)))
    got = get_bars(KEY, t(3, 30), SEAL, purpose="research", root=tmp_path)
    assert got.footprint.max_timestamp_read == t(3, 31, 10)
    assert got.frame["open_time"].iloc[-1] == t(3, 31, 10)


def test_a_refused_read_touches_no_disk(tmp_path):
    """The seal is checked before the store is read: a root that doesn't
    exist still gives SealedDataError, not a missing-file error."""
    nowhere = tmp_path / "does-not-exist"
    for end in (t(4, 1, second=1), t(4, 2)):  # rows 2 and 3
        with pytest.raises(SealedDataError, match="ends after BTC's seal date"):
            get_bars(KEY, t(3, 30), end, purpose="research", root=nowhere)
    assert not nowhere.exists()


def test_the_seal_date_is_read_from_the_protected_file(root):
    """The join with B11's reader: the refusal names the protected file it
    judged against, by its SHA-256."""
    with pytest.raises(SealedDataError) as refused:
        get_bars(KEY, t(3, 30), t(4, 2), purpose="research", root=root)
    assert load_validation().sha256 in str(refused.value)


def test_an_unknown_purpose_is_refused(root):
    with pytest.raises(ValueError, match="purpose"):
        get_bars(KEY, t(3, 30), t(4, 1), purpose="peek", root=root)


def test_corrupt_stored_data_raises_data_integrity_error(tmp_path):
    bars = hourly(FIRST, SEAL)
    bars.loc[100, "high"] = bars.loc[100, "low"] - 1.0  # high < low
    store_bars(tmp_path, KEY, bars)
    with pytest.raises(DataIntegrityError, match="ohlc"):
        get_bars(KEY, t(3, 25), SEAL, purpose="research", root=tmp_path)


def test_an_empty_read_raises(tmp_path):
    with pytest.raises(DataIntegrityError, match="no stored bars"):
        get_bars(KEY, t(3, 30), t(4, 1), purpose="research", root=tmp_path)


def test_available_range_reports_what_is_stored(root, tmp_path):
    assert available_range(KEY, root=root) == (FIRST, LAST_END)
    assert available_range(KEY, root=tmp_path / "empty") is None

"""B11 known answers: storing and loading what a trial produced.

Round trip, the net P&L identity, the footprint kept as given, the refusals at
``store_result`` (empty assets, gaps without ``partial``, components that don't
add up), one calendar per dataset and window, and the 50 ms halt line.
"""

from __future__ import annotations

import dataclasses
import time
from decimal import Decimal as D

import numpy as np
import pytest
from result_cases import CAL800, DAY, HOUR, MONEY, START, W800, new_trial, result, trade
from test_store_attacks import _outcome

from chronos2.mnemosyne.audit import audit
from chronos2.mnemosyne.result import COST_FIELDS, Calendar
from chronos2.mnemosyne.store import (
    CalendarConflict,
    ResultRefused,
    load_result,
    store_result,
)

PAYLOAD_TABLES = ("trial_returns", "trial_trade", "trial_footprint")


def _counts(conn) -> list[int]:
    return [
        conn.execute(f"SELECT count(*) FROM mnemosyne.{t}").fetchone()[0] for t in PAYLOAD_TABLES
    ]


def test_round_trip_800_returns_37_trades_field_by_field(app, superuser):
    tid = new_trial(app)
    original = result(tid)
    assert (len(original.net_returns), len(original.trades)) == (800, 37)

    store_result(app, original)
    loaded = load_result(app, tid)

    assert loaded.trial_id == original.trial_id
    assert loaded.calendar == original.calendar == CAL800
    assert loaded.trades == original.trades
    assert loaded.footprint == original.footprint
    assert loaded.net_returns.dtype == np.float64
    assert loaded.net_returns.tobytes() == original.net_returns.tobytes()  # bit-identical
    assert np.signbit(loaded.net_returns[0])
    exact = [[str(getattr(t, f)) for f in MONEY] for t in original.trades]
    assert [[str(getattr(t, f)) for f in MONEY] for t in loaded.trades] == exact
    assert str(loaded.trades[1].slippage) == "3.0" and str(loaded.trades[0].funding) == "0.1500"
    assert loaded == original
    # The seam with B09: every new row re-hashes under audit(), and each insert
    # wrote one journal line.
    assert audit(superuser) == []
    journal = superuser.execute(
        "SELECT kind, count(*) FROM mnemosyne.journal WHERE subject = %s AND kind = ANY(%s)"
        " GROUP BY kind ORDER BY kind",
        (tid, list(PAYLOAD_TABLES)),
    ).fetchall()
    assert journal == [("trial_footprint", 1), ("trial_returns", 1), ("trial_trade", 37)]


def test_net_identity_on_every_trade_and_total_to_the_cent(app, superuser):
    tid = new_trial(app)
    store_result(app, result(tid))
    loaded = load_result(app, tid)

    for t in loaded.trades:
        assert t.net_pnl == t.gross_pnl - sum(getattr(t, c) for c in COST_FIELDS)
    (total,) = superuser.execute(
        "SELECT net_pnl FROM mnemosyne.trial_returns WHERE trial_id = %s", (tid,)
    ).fetchone()
    cent = D("0.01")
    assert sum(t.net_pnl for t in loaded.trades).quantize(cent) == total.quantize(cent)
    assert COST_FIELDS == (
        "commission", "exchange_fee", "regulatory_fee", "spread", "slippage", "funding", "basis",
    )


def test_a_trade_whose_components_do_not_add_up_is_refused(app):
    tid = new_trial(app)
    good = result(tid)
    bad = dataclasses.replace(good.trades[3], net_pnl=good.trades[3].net_pnl + D("0.01"))
    broken = dataclasses.replace(good, trades=(*good.trades[:3], bad, *good.trades[4:]))

    with pytest.raises(ResultRefused, match="net_pnl"):
        store_result(app, broken)
    assert _counts(app) == [0, 0, 0]


def test_the_database_refuses_a_trade_row_whose_components_do_not_add_up(app):
    tid = new_trial(app)
    t = trade(0)
    statement = (
        "INSERT INTO mnemosyne.trial_trade (trial_id, ordinal, entry_at, exit_at, side,"
        " contracts, entry_price, exit_price, gross_pnl, commission, exchange_fee,"
        " regulatory_fee, spread, slippage, funding, basis, net_pnl, row_hash) VALUES"
        f" ('{tid}', 0, '{t.entry_at.isoformat()}', '{t.exit_at.isoformat()}', 'long', 3,"
        " 1, 2, 10.00, 1, 1, 1, 1, 1, 1, 1, 3.01, 'x')"
    )
    code, message = _outcome(app, statement)
    assert code == "23514", message  # check_violation
    assert "net" in message


def test_a_footprint_past_the_calendar_end_is_stored_as_given(app):
    tid = new_trial(app)
    late = CAL800.end + DAY  # "a rolling window read one bar further"
    store_result(app, result(tid, max_timestamp_read=late))
    assert load_result(app, tid).footprint.max_timestamp_read == late


def test_a_footprint_with_no_assets_is_refused(app):
    tid = new_trial(app)
    with pytest.raises(ResultRefused, match="assets"):
        store_result(app, result(tid, assets=()))
    assert _counts(app) == [0, 0, 0]


def test_gaps_without_partial_are_refused_and_partial_with_gaps_is_kept(app):
    gap = (START + 10 * DAY, START + 12 * DAY)
    tid = new_trial(app)
    with pytest.raises(ResultRefused, match="partial"):
        store_result(app, result(tid, gaps=(gap,), partial=False))
    assert _counts(app) == [0, 0, 0]

    store_result(app, result(tid, gaps=(gap,), partial=True))
    kept = load_result(app, tid).footprint
    assert (kept.partial, kept.gaps) == (True, (gap,))


def test_one_calendar_per_dataset_and_window(app):
    first, second, third = (new_trial(app, fast=f) for f in (5, 10, 15))
    store_result(app, result(first))

    shifted = Calendar(start=START + HOUR, step=DAY, n=800)
    with pytest.raises(CalendarConflict):
        store_result(app, result(second, calendar=shifted))
    assert _counts(app)[0] == 1

    store_result(app, result(third))  # same dataset, window and calendar: fine
    sub = (W800[0] + 100 * DAY, W800[0] + 400 * DAY)
    verification = new_trial(app, kind="VERIFICATION", window=sub)
    own = Calendar(start=sub[0], step=DAY, n=300)
    store_result(app, result(verification, n=300, calendar=own))
    assert load_result(app, verification).calendar == own


def test_store_and_load_take_under_50_ms_per_trial_for_5000_element_arrays(app):
    trials = [new_trial(app, fast=f) for f in range(5, 25)]
    results = [result(tid, n=5000) for tid in trials]

    began = time.perf_counter()
    for r in results:
        store_result(app, r)
    stored = time.perf_counter()
    for tid in trials:
        load_result(app, tid)
    loaded = time.perf_counter()

    per_store, per_load = (stored - began) / 20, (loaded - stored) / 20
    print(f"per trial: store {per_store * 1000:.1f} ms, load {per_load * 1000:.1f} ms")
    assert per_store < 0.050 and per_load < 0.050

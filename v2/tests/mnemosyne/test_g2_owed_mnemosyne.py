"""B22B: the `mnemosyne` survivors G2's sabotage run marked "test owed" (27 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change; where the line has moved
since, the current line too). Every test fails with its rows' change applied
and passes on the real code. One row is shown to be an equivalent change
instead (``ontology.py:104``, now 105: no caller reads the value); it gets no
test, and ``docs/v2/build/sabotage/G2-owed-closed.md`` gives the reason.

The store's tests run on the throwaway Postgres database of this folder's
``conftest.py`` (fixtures ``app``, ``superuser``, ``store_dsn``).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D

import psycopg
import pytest
from ontology_cases import HYPOTHESIS, trial_inputs
from result_cases import CAL800, DAY, START, new_trial, result, trade

from chronos2.mnemosyne import ids
from chronos2.mnemosyne.audit import Finding, audit
from chronos2.mnemosyne.db import insert_journal
from chronos2.mnemosyne.migrate import MigrationError, apply_migrations
from chronos2.mnemosyne.ontology import UnknownTrial, register_hypothesis, start_trial
from chronos2.mnemosyne.result import Calendar
from chronos2.mnemosyne.store import (
    ResultRefused,
    UnknownResult,
    load_result,
    store_result,
)

# ---------------------------------------------------------------------- audit.py


def _delete_journal_row(superuser, seq):
    """What a superuser can still do: triggers off, delete, triggers on."""
    superuser.execute("ALTER TABLE mnemosyne.journal DISABLE TRIGGER USER")
    superuser.execute("DELETE FROM mnemosyne.journal WHERE seq = %s", (seq,))
    superuser.execute("ALTER TABLE mnemosyne.journal ENABLE TRIGGER USER")


def _three_rows(app):
    return [insert_journal(app, "audit", f"row-{n}", {"n": n}).seq for n in (1, 2, 3)]


def test_a_deleted_first_row_is_a_gap(app, superuser):
    """Closes `audit.py:98`, increment: `0` -> `1` (`previous = 0`): a deleted FIRST row."""
    assert _three_rows(app) == [1, 2, 3]
    _delete_journal_row(superuser, 1)
    assert audit(app) == [Finding("mnemosyne.journal", "seq_gap", 1, "seq 1 to 1 missing")]


def test_a_gap_names_its_first_missing_row(app, superuser):
    """Closes `audit.py:102`, negate: `1` -> `-1` (`previous + 1`, the finding's seq),
    and `audit.py:102`, increment: `1` -> `2` (`seq - 1` in its message)."""
    assert _three_rows(app) == [1, 2, 3]
    _delete_journal_row(superuser, 2)
    assert audit(app) == [Finding("mnemosyne.journal", "seq_gap", 2, "seq 2 to 2 missing")]


# ------------------------------------------------------------------- result.py


def test_a_calendar_ends_n_steps_after_it_starts():
    """Closes `result.py:62`, Add: `self.start + self.n * self.step` -> `self.start - self.n * self.step`."""
    assert Calendar(start=START, step=DAY, n=3).end == START + timedelta(days=3)
    assert CAL800.end == START + 800 * DAY


# -------------------------------------------------------------------- store.py


def test_the_stored_step_is_counted_in_microseconds(app, superuser):
    """Closes `store.py:52`, increment: `1` -> `2` (`US = timedelta(microseconds=1)`).
    A day is 86,400,000,000 microseconds in the stored row."""
    tid = new_trial(app)
    store_result(app, result(tid, trades=0))
    (step,) = superuser.execute(
        "SELECT cal_step_us FROM mnemosyne.trial_returns WHERE trial_id = %s", (tid,)
    ).fetchone()
    assert step == 86_400_000_000


def _with_trade(tid, **changes):
    t = replace(trade(0), **changes)
    return replace(result(tid, trades=0), trades=(t,))


@pytest.mark.parametrize("value", [D("1E+2"), 100000.5])
def test_a_money_amount_must_be_an_exact_decimal(app, value):
    """Closes `store.py:95`, And:
    `isinstance(v, Decimal) and v.is_finite() and v.as_tuple().exponent <= 0` -> `... or ... or ...`."""
    tid = new_trial(app)
    with pytest.raises(ResultRefused, match="trade 0: entry_price must be a finite Decimal"):
        store_result(app, _with_trade(tid, entry_price=value))


@pytest.mark.parametrize("changes", [{"side": "flat"}, {"contracts": 0}])
def test_a_trade_needs_a_side_and_a_positive_contract_count(app, changes):
    """Closes `store.py:100`, And:
    `t.side in ("long", "short") and type(t.contracts) is int and t.contracts > 0` -> `... or ... or ...`,
    and `store.py:100`, comparison 1: `t.contracts > 0` -> `t.contracts >= 0`."""
    tid = new_trial(app)
    with pytest.raises(ResultRefused, match="side must be long or short and contracts a positive int"):
        store_result(app, _with_trade(tid, **changes))


def test_a_cost_of_exactly_zero_is_stored(app):
    """Closes `store.py:102`, comparison 1: `getattr(t, c) >= 0` -> `getattr(t, c) > 0`."""
    tid = new_trial(app)
    t = trade(0)
    zero_fee = replace(t, regulatory_fee=D(0), net_pnl=t.net_pnl + t.regulatory_fee)
    store_result(app, replace(result(tid, trades=0), trades=(zero_fee,)))
    assert load_result(app, tid).trades == (zero_fee,)


def test_a_calendar_that_is_not_a_calendar_is_refused(app):
    """Closes `store.py:111`, And: `isinstance(cal, Calendar) and isinstance(fp, Footprint)` -> `... or ...`."""
    tid = new_trial(app)
    with pytest.raises(ResultRefused, match="calendar or footprint type"):
        store_result(app, replace(result(tid, trades=0), calendar=(START, DAY, 800)))


def test_a_one_bar_calendar_is_stored(app):
    """Closes `store.py:113`, increment: `0` -> `1` (`cal.n > 0`)."""
    tid = new_trial(app)
    store_result(app, result(tid, n=1, trades=0))
    assert load_result(app, tid).calendar == Calendar(start=START, step=DAY, n=1)


@pytest.mark.parametrize("assets", [("",), (1,)])
def test_every_asset_in_the_footprint_is_a_name(app, assets):
    """Closes `store.py:117`, And: `isinstance(a, str) and a` -> `isinstance(a, str) or a`."""
    tid = new_trial(app)
    with pytest.raises(ResultRefused, match="the footprint names no assets"):
        store_result(app, result(tid, trades=0, assets=assets))


def test_an_empty_gap_is_refused(app):
    """Closes `store.py:124`, comparison 1: `require_utc(start) < require_utc(end)` -> `<=`."""
    tid = new_trial(app)
    at = START + 10 * DAY
    with pytest.raises(ResultRefused, match=r"a gap is \[start, end\) with start < end"):
        store_result(app, result(tid, trades=0, partial=True, gaps=((at, at),)))


def test_a_result_for_an_unregistered_trial_is_refused(app):
    """Closes `store.py:198`, remove raise:
    `raise UnknownTrial(f"no trial {tid}: register it before storing its result") from None`."""
    with pytest.raises(UnknownTrial, match="no trial nobody: register it before storing its result"):
        store_result(app, result("nobody", trades=0))


def test_a_second_result_for_the_same_trial_is_refused(app):
    """Closes `store.py:200`, remove raise:
    `raise ResultRefused(f"trial {tid} already has a stored result") from None`."""
    tid = new_trial(app)
    store_result(app, result(tid, trades=0))
    with pytest.raises(ResultRefused, match=f"trial {tid} already has a stored result"):
        store_result(app, result(tid, trades=0))


def test_any_other_check_the_database_refuses_is_raised(app):
    """Closes `store.py:204`, remove raise: the bare `raise` that passes on any check
    violation other than the one-calendar rule. A trade that exits when it enters
    passes the Python checks and is refused by the table's own `entry_at < exit_at`."""
    tid = new_trial(app)
    t = trade(0)
    with pytest.raises(psycopg.errors.CheckViolation):
        store_result(app, _with_trade(tid, exit_at=t.entry_at))
    with pytest.raises(UnknownResult):
        load_result(app, tid)


def test_loading_a_result_that_was_never_stored_is_refused(app):
    """Closes `store.py:213`, remove raise: `raise UnknownResult(f"no stored result for trial {trial_id}")`."""
    tid = new_trial(app)
    with pytest.raises(UnknownResult, match=f"no stored result for trial {tid}"):
        load_result(app, tid)


# ---------------------------------------------------------------------- ids.py


@pytest.mark.parametrize("grid", ["fast in [1, 2]", {}])
def test_a_grid_must_be_a_non_empty_dict(grid):
    """Closes `ids.py:61`, Or: `not isinstance(grid, dict) or not grid` -> `... and ...`."""
    with pytest.raises(ValueError, match="grid must be None or a non-empty"):
        ids.hypothesis_id(**{**HYPOTHESIS, "grid": grid})


@pytest.mark.parametrize("axis", ["", 5])
def test_a_grid_axis_must_be_a_non_empty_name(axis):
    """Closes `ids.py:64`, Or: `not isinstance(axis, str) or not axis` -> `... and ...`."""
    with pytest.raises(ValueError, match="grid axes must be non-empty strings"):
        ids.hypothesis_id(**{**HYPOTHESIS, "grid": {axis: [1, 2]}})


@pytest.mark.parametrize("values", [[], "5,10"])
def test_a_grid_axis_must_list_its_values(values):
    """Closes `ids.py:66`, Or: `not isinstance(values, (list, tuple)) or not values` -> `... and ...`,
    and `ids.py:67`, remove raise: `raise ValueError(f"grid axis {axis!r} must be a non-empty list of values")`."""
    with pytest.raises(ValueError, match="grid axis 'fast' must be a non-empty list of values"):
        ids.hypothesis_id(**{**HYPOTHESIS, "grid": {"fast": values}})


def test_a_window_must_be_a_pair():
    """Closes `ids.py:91`, remove raise: `raise ValueError("window must be a (start, end) pair")`."""
    with pytest.raises(ValueError, match=r"window must be a \(start, end\) pair"):
        ids.check_window((START,))


@pytest.mark.parametrize("seed", ["7", True, 7.0])
def test_a_seed_must_be_an_int(seed):
    """Closes `ids.py:105`, remove raise: `raise TypeError("seed must be an int")`."""
    with pytest.raises(TypeError, match="seed must be an int"):
        ids.trial_key(**{k: v for k, v in trial_inputs(seed=seed).items()})


def test_a_failed_git_command_is_refused(tmp_path):
    """Closes `ids.py:176`, remove raise:
    `raise RuntimeError(f"git {' '.join(args)} failed in {v2_dir}: ...")`.
    A folder outside any repository has no committed code to name."""
    with pytest.raises(RuntimeError, match=r"git status .* failed in"):
        ids.code_coordinate(tmp_path)


# ----------------------------------------------------------------- ontology.py


def test_a_note_that_is_not_text_is_refused(app):
    """Closes `ontology.py:211` (now 225), remove raise: `raise ValueError("note must be a string or None")`."""
    h = register_hypothesis(app, **HYPOTHESIS)
    with pytest.raises(ValueError, match="note must be a string or None"):
        start_trial(app, hypothesis_id=h.hypothesis_id, note=5, **trial_inputs())


# ------------------------------------------------------------------ migrate.py


def test_a_missing_migrations_folder_is_refused(store_dsn, tmp_path):
    """Closes `migrate.py:58`, remove raise:
    `raise MigrationError(f"the migrations folder {directory} does not exist or is not a folder; ...")`."""
    with (psycopg.connect(store_dsn, autocommit=True) as conn,
          pytest.raises(MigrationError, match="does not exist or is not a folder")):
        apply_migrations(conn, tmp_path / "nowhere")

"""Storing what each trial produced, the comparison guard and the seal audit (B11).

* ``store_result`` writes a ``TrialResult`` -- returns, trades, footprint -- in
  one transaction, each row with its ``row_hash`` (B09's audit rule) and one
  journal line. It refuses: a footprint naming no assets; gaps without
  ``partial``; a trade whose ``net_pnl`` isn't ``gross_pnl`` minus its seven
  costs; a Decimal the database could not give back with the same string (an
  exponent or a negative zero); and, in the database, a second calendar for a
  dataset and window that already has one (V2-D33: one calendar per dataset).
  A footprint read past its calendar's end is stored as given: the store
  records what was read, B14 prevents it, ``audit_seal`` catches it.
* ``load_result`` gives back exactly what was stored: returns bit for bit,
  Decimals with their strings.
* ``compare`` fetches both results by id and refuses, with every reason, when
  either is partial or their dataset hash, window, cost-config hash, seed or
  baseline differ. Nothing stores a baseline yet (the version registry comes
  later), so each side's baseline is a required argument.
* ``audit_seal`` checks every footprint's ``max_timestamp_read`` against the
  seal date of every asset it names (the strict reading: at or after the seal
  is a finding), and reports an asset with no seal date instead of passing it.
  It excuses one read only (B46): a sealed look's bound reader, whose stored
  footprint names that look, for that look's asset, inside that look's range.

**The footprint's look id (B46).** A footprint naming a sealed look stores it
in ``trial_footprint_look``, one row per trial, in the same transaction as the
result; ``trial_footprint`` itself is unchanged, so its row and hash are what
B11 wrote. A look id that doesn't exist is refused (``ResultRefused``). The
store records what was read and doesn't judge the binding: the audits do.

Every function takes a connection logged in as ``chronos_app`` in autocommit.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import numpy as np
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from chronos2.core.canonical import canonical_json, content_hash
from chronos2.core.protected import Validation
from chronos2.core.timeutil import require_utc
from chronos2.mnemosyne.ids import check_coordinate
from chronos2.mnemosyne.ontology import UnknownTrial
from chronos2.mnemosyne.result import (
    COST_FIELDS,
    Calendar,
    Footprint,
    Trade,
    TrialResult,
)

TRADE_COLUMNS = tuple(f.name for f in fields(Trade))
MONEY = ("entry_price", "exit_price", "gross_pnl", *COST_FIELDS, "net_pnl")
US = timedelta(microseconds=1)
COMPARED = ("dataset_hash", "window", "cost_config_hash", "seed")
LOOK_FKEY = "trial_footprint_look_look_fkey"  # 0005: the look a footprint names exists


class ResultRefused(ValueError):
    """``store_result`` refused the result; the message says why."""


class CalendarConflict(ResultRefused):
    """Another trial on the same dataset and window stored another calendar."""


class UnknownResult(LookupError):
    """No result is stored for that trial."""


class NotComparable(ValueError):
    """``compare`` refused; ``reasons`` lists every reason."""

    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = tuple(reasons)


@dataclass(frozen=True)
class SealFinding:
    trial_id: str
    asset: str
    problem: str  # "sealed data read" | "no seal defined"
    max_timestamp_read: datetime
    seal_at: datetime | None
    validation_sha256: str  # the protected file judged against


def _refuse(ok: bool, why: str) -> None:
    if not ok:
        raise ResultRefused(why)


def _check_trade(i: int, t: Trade) -> None:
    _refuse(isinstance(t, Trade), f"trade {i} is not a Trade")
    for name in MONEY:
        v = getattr(t, name)
        exact = isinstance(v, Decimal) and v.is_finite() and v.as_tuple().exponent <= 0
        _refuse(exact and not (v.is_zero() and v.is_signed()),
                f"trade {i}: {name} must be a finite Decimal with no exponent or sign on zero,"
                f" got {v!r}")
    require_utc(t.entry_at), require_utc(t.exit_at)
    _refuse(t.side in ("long", "short") and type(t.contracts) is int and t.contracts > 0,
            f"trade {i}: side must be long or short and contracts a positive int")
    _refuse(all(getattr(t, c) >= 0 for c in COST_FIELDS[:5]),
            f"trade {i}: only funding and basis may be negative")
    _refuse(t.net_pnl == t.gross_pnl - t.costs,
            f"trade {i}: net_pnl {t.net_pnl} is not gross_pnl minus its seven costs"
            f" ({t.gross_pnl - t.costs})")


def _check(r: TrialResult) -> None:
    cal, fp = r.calendar, r.footprint
    _refuse(isinstance(cal, Calendar) and isinstance(fp, Footprint), "calendar or footprint type")
    require_utc(cal.start), require_utc(fp.max_timestamp_read)
    _refuse(type(cal.n) is int and cal.n > 0 and cal.step > timedelta(0) and not cal.step % US,
            "the calendar needs n > 0 and a positive step of whole microseconds")
    _refuse(r.net_returns.shape == (cal.n,), f"{r.net_returns.shape} returns for {cal.n} bars")
    _refuse(bool(np.isfinite(r.net_returns).all()), "net_returns must be finite")
    _refuse(len(fp.assets) > 0 and all(isinstance(a, str) and a for a in fp.assets),
            "the footprint names no assets: a result that read data read some asset's data")
    _refuse(all(isinstance(h, str) for h in fp.snapshot_hashes), "snapshot hashes are text")
    _refuse(fp.partial is True or (fp.partial is False and not fp.gaps),
            "the footprint has gaps but partial is not True: a partial result can't pose as"
            " complete")
    for start, end in fp.gaps:
        _refuse(require_utc(start) < require_utc(end), "a gap is [start, end) with start < end")
    _refuse(fp.series is None or isinstance(fp.series, str), "series is text or None")
    _refuse(fp.look_id is None or (isinstance(fp.look_id, str) and bool(fp.look_id)),
            "look_id is a look's id or None")
    check_coordinate(fp.code_coordinate)
    for i, t in enumerate(r.trades):
        _check_trade(i, t)


def _canonical(value):
    return json.loads(canonical_json(value))


def _insert(conn, table: str, rows: list[dict], json_columns=(), journal=lambda row: row) -> None:
    """Insert ``rows``, each with its row_hash, and one journal line per row,
    hashed and stored exactly as B09's ``insert_journal`` does it (audit()
    re-checks both). Batched, because one round trip per trade row was most of
    the cost. The caller holds the transaction."""
    if not rows:
        return
    at, columns = datetime.now(UTC), list(rows[0])
    hashed = [(row, content_hash(row)) for row in rows]
    lines = []
    for row, row_hash in hashed:
        payload = {**journal(row), "row_hash": row_hash}
        line = {"at": at, "kind": table, "subject": row["trial_id"], "payload": payload}
        lines.append((at, table, row["trial_id"], Jsonb(_canonical(payload)), content_hash(line)))
    with conn.cursor() as cur:
        cur.executemany(
            f"INSERT INTO mnemosyne.{table} ({', '.join(columns)}, row_hash)"
            f" VALUES ({', '.join(['%s'] * (len(columns) + 1))})",
            [(*(Jsonb(r[c]) if c in json_columns else r[c] for c in columns), h) for r, h in hashed],
        )
        cur.executemany(
            "INSERT INTO mnemosyne.journal (at, kind, subject, payload, row_hash)"
            " VALUES (%s, %s, %s, %s, %s)",
            lines,
        )


def store_result(conn: psycopg.Connection, result: TrialResult) -> None:
    """Store a trial's result, all of it or nothing. Raises ``ResultRefused``
    (or ``CalendarConflict``), or ``UnknownTrial`` if the trial isn't registered."""
    _check(result)
    tid, cal, fp = result.trial_id, result.calendar, result.footprint
    returns = {
        "trial_id": tid,
        "cal_start": cal.start,
        "cal_step_us": cal.step // US,
        "cal_n": cal.n,
        "net_returns": result.net_returns.tolist(),
        "net_pnl": sum((t.net_pnl for t in result.trades), Decimal(0)),
    }
    footprint = {
        "trial_id": tid,
        "assets": list(fp.assets),
        "max_timestamp_read": fp.max_timestamp_read,
        "snapshot_hashes": list(fp.snapshot_hashes),
        "code_coordinate": _canonical(fp.code_coordinate),
        "partial": fp.partial,
        "gaps": _canonical(fp.gaps),
        "series": fp.series,
    }
    try:
        with conn.transaction():
            # The journal line of the returns row leaves out the array itself:
            # the row_hash it carries already commits to it.
            _insert(conn, "trial_returns", [returns],
                    journal=lambda row: {k: v for k, v in row.items() if k != "net_returns"})
            trades = [
                {"trial_id": tid, "ordinal": i, **{c: getattr(t, c) for c in TRADE_COLUMNS}}
                for i, t in enumerate(result.trades)
            ]
            _insert(conn, "trial_trade", trades)
            _insert(conn, "trial_footprint", [footprint], ("code_coordinate", "gaps"))
            if fp.look_id is not None:
                _insert(conn, "trial_footprint_look", [{"trial_id": tid, "look_id": fp.look_id}])
    except psycopg.errors.ForeignKeyViolation as exc:
        if exc.diag.constraint_name == LOOK_FKEY:
            raise ResultRefused(
                f"trial {tid}: its footprint names look {fp.look_id}, which doesn't exist;"
                " nothing was stored"
            ) from None
        raise UnknownTrial(f"no trial {tid}: register it before storing its result") from None
    except psycopg.errors.UniqueViolation:
        raise ResultRefused(f"trial {tid} already has a stored result") from None
    except psycopg.errors.CheckViolation as exc:
        if exc.diag.constraint_name == "one_calendar_per_dataset_window":
            raise CalendarConflict(exc.diag.message_primary) from None
        raise


def load_result(conn: psycopg.Connection, trial_id: str) -> TrialResult:
    """The stored result, exactly as stored. Raises ``UnknownResult``."""
    one = "FROM mnemosyne.{} WHERE trial_id = %s"
    with conn.cursor(row_factory=dict_row) as cur:
        r = cur.execute("SELECT * " + one.format("trial_returns"), (trial_id,)).fetchone()
        if r is None:
            raise UnknownResult(f"no stored result for trial {trial_id}")
        fp = cur.execute("SELECT * " + one.format("trial_footprint"), (trial_id,)).fetchone()
        look = cur.execute("SELECT look_id " + one.format("trial_footprint_look"),
                           (trial_id,)).fetchone()
        trades = cur.execute(
            f"SELECT {', '.join(TRADE_COLUMNS)} " + one.format("trial_trade") + " ORDER BY ordinal",
            (trial_id,),
        ).fetchall()
    return TrialResult(
        trial_id=trial_id,
        calendar=Calendar(start=r["cal_start"], step=r["cal_step_us"] * US, n=r["cal_n"]),
        net_returns=np.array(r["net_returns"], dtype=np.float64),
        trades=tuple(Trade(**t) for t in trades),
        footprint=Footprint(
            assets=tuple(fp["assets"]),
            max_timestamp_read=fp["max_timestamp_read"],
            snapshot_hashes=tuple(fp["snapshot_hashes"]),
            code_coordinate=fp["code_coordinate"],
            partial=fp["partial"],
            gaps=tuple((datetime.fromisoformat(s), datetime.fromisoformat(e)) for s, e in fp["gaps"]),
            series=fp["series"],
            look_id=None if look is None else look["look_id"],
        ),
    )


def _inputs(conn: psycopg.Connection, trial_id: str) -> dict:
    row = conn.execute(
        "SELECT dataset_hash, window_start, window_end, cost_config_hash, seed"
        " FROM mnemosyne.trial WHERE trial_id = %s",
        (trial_id,),
    ).fetchone()
    dataset_hash, start, end, cost_config_hash, seed = row
    return {"dataset_hash": dataset_hash, "window": (start, end),
            "cost_config_hash": cost_config_hash, "seed": seed}


def compare(
    conn: psycopg.Connection, a: str, b: str, *, baseline_a: str | None, baseline_b: str | None
) -> tuple[TrialResult, TrialResult]:
    """Both stored results, fetched by trial id, if they may be compared.
    Raises ``NotComparable`` with every reason otherwise."""
    results = (load_result(conn, a), load_result(conn, b))
    reasons = [
        f"trial {r.trial_id} is partial: a partial result is never compared"
        for r in results
        if r.footprint.partial
    ]
    left, right = _inputs(conn, a), _inputs(conn, b)
    reasons += [f"{k} differs: {left[k]!r} vs {right[k]!r}" for k in COMPARED if left[k] != right[k]]
    if baseline_a != baseline_b:
        reasons.append(f"baseline differs: {baseline_a!r} vs {baseline_b!r}")
    if reasons:
        raise NotComparable(reasons)
    return results


def audit_seal(conn: psycopg.Connection, validation: Validation) -> list[SealFinding]:
    """Every footprint that read data at or after its asset's seal date, and
    every asset with no seal date; empty if none.

    One read is excused (B46): an asset's read is left out only if the
    footprint names a look, its trial is that look's bound reader, the asset
    is that look's asset, and ``max_timestamp_read`` lies inside that look's
    half-open range. Judged asset by asset; an asset with no seal date is
    always reported."""
    found: list[SealFinding] = []
    rows = conn.execute(
        "SELECT f.trial_id, f.assets, f.max_timestamp_read, l.asset, l.look_start, l.look_end"
        " FROM mnemosyne.trial_footprint f"
        " LEFT JOIN mnemosyne.trial_footprint_look fl ON fl.trial_id = f.trial_id"
        " LEFT JOIN mnemosyne.sealed_look_reader r"
        " ON r.look_id = fl.look_id AND r.trial_id = f.trial_id"
        " LEFT JOIN mnemosyne.sealed_look l ON l.look_id = r.look_id"
        " ORDER BY f.seq"
    ).fetchall()
    for trial_id, assets, read, look_asset, look_start, look_end in rows:
        for asset in assets:
            seal = validation.seal.get(asset)
            if seal is not None and read < seal:
                continue
            if seal is not None and asset == look_asset and look_start <= read < look_end:
                continue  # the bound reader, inside its own look
            problem = "no seal defined" if seal is None else "sealed data read"
            found.append(SealFinding(trial_id, asset, problem, read, seal, validation.sha256))
    return found

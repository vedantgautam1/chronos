"""The sealed-look ledger: one look at the unseen data per chain of ideas (B46).

Everything from the seal date on is the last honest test, and a strategy gets
**one** look at it (V2-D34, V2-D38). Here the promise is kept by the database
(``0005_sealed_looks``), not by the code calling it:

* ``take_look(conn, edge_config_hash, config)`` writes the look and one member
  row for the requester **and every hypothesis linked to it through any path of
  siblings** (B18's sibling rule, V2-D63: the connected group, registered
  before the look), in one transaction. The database refuses two member rows
  for the same asset, series and hypothesis whose ranges overlap, and every
  look at an asset starts at its anchor, so a second look by anyone in the
  chain is refused (``23P01``). Refusals raise ``LookRefused`` carrying the
  database's sqlstate and message; nothing of a refused look is stored.
* ``bind_reader(conn, look_id, trial_id)``: the one VERIFICATION trial allowed
  to read the look's sealed data, of the candidate's strategy class and
  parameters. One per look (``23505``).
* ``register_series_window``: a series that begins after the seal (V2-D46)
  registers its research start and X, the start of its own sealed block.
* ``audit_looks(conn, validation)``: what the database can't wall. It recomputes
  each look's chain from registration times and reports any hypothesis left
  out; compares each asset's anchor with the protected file; and reports every
  stored footprint carrying a look id whose trial isn't that look's bound
  reader. The gate audit runs it.

**The config.** A look belongs to one frozen edge-check config (B47). Until
B47's table exists the config is handed over as a mapping with
``hypothesis_id``, ``candidate_trial_id``, ``asset``, ``look_end`` and,
optionally, ``series_key``; the hash names it. The candidate must belong to the
hypothesis (the database checks). A look's range is always ``[anchor,
look_end)``: the anchor is the protected file's seal date for the asset, or the
series' X, stored by the first look and never changed.

Every row follows B09's audit rule and gets one journal line in the same
transaction. Functions take a ``chronos_app`` connection in autocommit.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

import psycopg
from psycopg.rows import dict_row

from chronos2.core.canonical import content_hash
from chronos2.core.protected import Validation, load_validation
from chronos2.core.timeutil import require_utc
from chronos2.mnemosyne.db import insert_journal
from chronos2.mnemosyne.lineage import are_siblings, window_days
from chronos2.mnemosyne.ontology import Hypothesis, UnknownHypothesis, _hypothesis

PLAIN = ""  # the series_key stored for a look at an asset itself
LOCK_SPACE = 46  # pg_advisory_xact_lock(class, key) space for looks (B46)


class LookRefused(Exception):
    """The database (or the ledger) refused; ``sqlstate`` says which rule."""

    def __init__(self, sqlstate: str | None, reason: str) -> None:
        super().__init__(f"[{sqlstate}] {reason}")
        self.sqlstate = sqlstate
        self.reason = reason


@dataclass(frozen=True)
class Look:
    look_id: str
    edge_config_hash: str
    hypothesis_id: str
    candidate_trial_id: str
    asset: str
    series_key: str | None  # None: a look at the asset itself
    look_start: datetime
    look_end: datetime
    taken_at: datetime
    members: tuple[str, ...]  # sorted


@dataclass(frozen=True)
class SeriesWindow:
    series_key: str
    asset: str
    research_start: datetime
    x: datetime
    registered_at: datetime


@dataclass(frozen=True)
class LookFinding:
    look_id: str | None
    problem: str  # "chain cut short" | "anchor differs from the protected file"
    #             | "footprint names a look but isn't its bound reader"
    detail: str


def _key(series_key: str | None) -> str:
    return PLAIN if series_key is None else series_key


def _insert(conn: psycopg.Connection, table: str, row: dict, subject: str) -> None:
    """Insert ``row`` with its hash and one journal line; the caller holds the
    transaction."""
    row_hash = content_hash(row)
    conn.execute(
        f"INSERT INTO mnemosyne.{table} ({', '.join(row)}, row_hash)"
        f" VALUES ({', '.join(['%s'] * (len(row) + 1))})",
        (*row.values(), row_hash),
    )
    insert_journal(conn, table, subject, {**row, "row_hash": row_hash})


def _refusal(exc: psycopg.Error) -> LookRefused:
    reason = exc.diag.message_primary or str(exc)
    return LookRefused(exc.sqlstate, reason)


# ------------------------------------------------------------- chains


def members_for(
    conn: psycopg.Connection,
    hypothesis_id: str,
    *,
    registered_by: datetime | None = None,
    days: int | None = None,
) -> tuple[str, ...]:
    """The hypothesis's whole chain, sorted: every hypothesis linked to it
    through any path of siblings (V2-D63), counting only hypotheses registered
    at or before ``registered_by`` (default: all). A hypothesis with no grid is
    its own chain. Raises ``UnknownHypothesis``."""
    start = _hypothesis(conn, hypothesis_id)
    if start is None:
        raise UnknownHypothesis(f"no hypothesis {hypothesis_id}")
    if start.grid is None:
        return (hypothesis_id,)
    days = window_days() if days is None else days
    query = (
        "SELECT hypothesis_id, statement, prediction, strategy_class, grid, registered_at"
        " FROM mnemosyne.hypothesis WHERE strategy_class = %s AND grid IS NOT NULL"
    )
    params: list = [start.strategy_class]
    if registered_by is not None:
        query += " AND registered_at <= %s"
        params.append(registered_by)
    pool = {row[0]: Hypothesis(*row) for row in conn.execute(query + " ORDER BY hypothesis_id",
                                                             params)}
    pool[hypothesis_id] = start
    seen, queue = {hypothesis_id}, deque([start])
    while queue:
        h = queue.popleft()
        for other in pool.values():
            if other.hypothesis_id not in seen and are_siblings(h, other, days):
                seen.add(other.hypothesis_id)
                queue.append(other)
    return tuple(sorted(seen))


# -------------------------------------------------------------- looks


def _anchor(conn, asset: str, series_key: str, validation: Validation) -> datetime:
    """The stored anchor, or store it now: the protected file's seal date for
    a plain look, the series' X for a series look. Raises ``LookRefused``."""
    row = conn.execute(
        "SELECT anchor_at FROM mnemosyne.seal_anchor WHERE asset = %s AND series_key = %s",
        (asset, series_key),
    ).fetchone()
    if row is not None:
        return row[0]
    if series_key == PLAIN:
        anchor = validation.seal.get(asset)
        source = f"validation.yaml sha256 {validation.sha256}"
        if anchor is None:
            raise LookRefused(None, f"{asset} has no seal date in the protected file")
    else:
        found = conn.execute(
            "SELECT x_at FROM mnemosyne.series_window WHERE series_key = %s AND asset = %s",
            (series_key, asset),
        ).fetchone()
        if found is None:
            raise LookRefused(None, f"no series window {series_key!r} on {asset} is registered")
        anchor, source = found[0], f"series_window {series_key}"
    row = {
        "asset": asset,
        "series_key": series_key,
        "anchor_at": anchor,
        "source": source,
        "recorded_at": datetime.now(UTC),
    }
    _insert(conn, "seal_anchor", row, f"{asset}/{series_key}")
    return anchor


def _store_look(
    conn: psycopg.Connection,
    *,
    edge_config_hash: str | None,
    hypothesis_id: str,
    candidate_trial_id: str,
    asset: str,
    series_key: str | None,
    look_start: datetime,
    look_end: datetime,
    members,
    validation: Validation | None = None,
) -> Look:
    """Write one look and its member rows exactly as given, in one
    transaction; ``validation`` given, store the anchor first if it is
    missing. ``take_look`` is the only caller in the code; the tests call it
    to show what the database refuses on its own."""
    key = _key(series_key)
    taken_at = datetime.now(UTC)
    look = {
        "edge_config_hash": edge_config_hash,
        "hypothesis_id": hypothesis_id,
        "candidate_trial_id": candidate_trial_id,
        "asset": asset,
        "series_key": key,
        "look_start": look_start,
        "look_end": look_end,
        "taken_at": taken_at,
    }
    look_id = content_hash(look)
    members = tuple(sorted(set(members)))
    try:
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(%s, hashtext(%s))",
                         (LOCK_SPACE, f"{asset}/{key}"))
            if validation is not None:
                _anchor(conn, asset, key, validation)
            _insert(conn, "sealed_look", {"look_id": look_id, **look}, look_id)
            for member in members:
                _insert(conn, "sealed_look_member", {
                    "look_id": look_id,
                    "hypothesis_id": member,
                    "asset": asset,
                    "series_key": key,
                    "look_start": look_start,
                    "look_end": look_end,
                }, look_id)
    except psycopg.Error as exc:
        raise _refusal(exc) from None
    return Look(look_id, edge_config_hash, hypothesis_id, candidate_trial_id, asset,
                series_key or None, look_start, look_end, taken_at, members)


def take_look(
    conn: psycopg.Connection,
    edge_config_hash: str | None,
    config: Mapping,
    *,
    validation: Validation | None = None,
) -> Look:
    """Take the one look the config's chain may take. The hypothesis, asset,
    ``look_end`` and series are read from ``config``; the range is ``[anchor,
    look_end)``. Raises ``LookRefused`` with the database's reason."""
    validation = load_validation() if validation is None else validation
    hypothesis_id = config["hypothesis_id"]
    asset = config["asset"]
    look_end = require_utc(config["look_end"])
    key = _key(config.get("series_key"))
    try:
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(%s, hashtext(%s))",
                         (LOCK_SPACE, f"{asset}/{key}"))
            anchor = _anchor(conn, asset, key, validation)
            members = members_for(conn, hypothesis_id)
            return _store_look(
                conn,
                edge_config_hash=edge_config_hash,
                hypothesis_id=hypothesis_id,
                candidate_trial_id=config["candidate_trial_id"],
                asset=asset,
                series_key=key or None,
                look_start=anchor,
                look_end=look_end,
                members=members,
            )
    except psycopg.Error as exc:  # e.g. the deferred requester check, at commit
        raise _refusal(exc) from None


def bind_reader(conn: psycopg.Connection, look_id: str, trial_id: str) -> None:
    """Bind the one VERIFICATION trial allowed to read the look's sealed data.
    Raises ``LookRefused``: a second binding (``23505``), a trial that isn't
    the candidate's strategy and parameters (``P0001``), an unknown look or
    trial (``23503``)."""
    row = {"look_id": look_id, "trial_id": trial_id, "bound_at": datetime.now(UTC)}
    try:
        with conn.transaction():
            _insert(conn, "sealed_look_reader", row, look_id)
    except psycopg.Error as exc:
        raise _refusal(exc) from None


LOOK_COLUMNS = (
    "look_id, edge_config_hash, hypothesis_id, candidate_trial_id, asset, series_key,"
    " look_start, look_end, taken_at"
)


def looks_for(
    conn: psycopg.Connection,
    *,
    hypothesis_id: str | None = None,
    asset: str | None = None,
    series_key: str | None = None,
) -> list[Look]:
    """Every stored look, oldest first; filtered to the looks covering
    ``hypothesis_id`` (as requester or member), to ``asset``, to
    ``series_key`` when given."""
    query = f"SELECT {LOOK_COLUMNS} FROM mnemosyne.sealed_look l WHERE TRUE"
    params: list = []
    if hypothesis_id is not None:
        query += (" AND EXISTS (SELECT FROM mnemosyne.sealed_look_member m"
                  " WHERE m.look_id = l.look_id AND m.hypothesis_id = %s)")
        params.append(hypothesis_id)
    if asset is not None:
        query += " AND asset = %s"
        params.append(asset)
    if series_key is not None:
        query += " AND series_key = %s"
        params.append(series_key)
    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute(query + " ORDER BY seq", params).fetchall()
    out = []
    for row in rows:
        members = tuple(m for (m,) in conn.execute(
            "SELECT hypothesis_id FROM mnemosyne.sealed_look_member WHERE look_id = %s"
            " ORDER BY hypothesis_id", (row["look_id"],)).fetchall())
        out.append(Look(**{**row, "series_key": row["series_key"] or None}, members=members))
    return out


# ------------------------------------------------------------ series windows


def register_series_window(
    conn: psycopg.Connection,
    series_key: str,
    asset: str,
    research_start: datetime,
    x: datetime,
) -> SeriesWindow:
    """Register a post-seal series' window once (V2-D46). The same window again
    returns the stored one; any other raises ``LookRefused``."""
    require_utc(research_start), require_utc(x)
    stored = _window(conn, series_key)
    if stored is not None and (stored.asset, stored.research_start, stored.x) == (
        asset, research_start, x):
        return stored
    row = {
        "series_key": series_key,
        "asset": asset,
        "research_start": research_start,
        "x_at": x,
        "registered_at": datetime.now(UTC),
    }
    try:
        with conn.transaction():
            _insert(conn, "series_window", row, series_key)
    except psycopg.Error as exc:
        raise _refusal(exc) from None
    return SeriesWindow(series_key, asset, research_start, x, row["registered_at"])


def _window(conn: psycopg.Connection, series_key: str) -> SeriesWindow | None:
    row = conn.execute(
        "SELECT series_key, asset, research_start, x_at, registered_at"
        " FROM mnemosyne.series_window WHERE series_key = %s",
        (series_key,),
    ).fetchone()
    return None if row is None else SeriesWindow(*row)


# ---------------------------------------------------------------- audit


def audit_looks(conn: psycopg.Connection, validation: Validation) -> list[LookFinding]:
    """What the database can't wall; empty if nothing is wrong.

    1. Each look's chain, recomputed from registration times up to the look:
       any hypothesis linked to it then but without a member row.
    2. Each asset's anchor against ``validation``'s seal date.
    3. Each stored footprint carrying a look id whose trial isn't that look's
       bound reader.
    """
    found: list[LookFinding] = []
    for look in looks_for(conn):
        chain = members_for(conn, look.hypothesis_id, registered_by=look.taken_at)
        missing = sorted(set(chain) - set(look.members))
        if missing:
            found.append(LookFinding(look.look_id, "chain cut short",
                                     f"left out {', '.join(missing)}"))
    for asset, anchor in conn.execute(
        "SELECT asset, anchor_at FROM mnemosyne.seal_anchor WHERE series_key = %s ORDER BY seq",
        (PLAIN,),
    ).fetchall():
        seal = validation.seal.get(asset)
        if seal != anchor:
            found.append(LookFinding(None, "anchor differs from the protected file",
                                     f"{asset}: stored {anchor}, protected file {seal}"
                                     f" (sha256 {validation.sha256})"))
    for trial_id, look_id in conn.execute(
        "SELECT f.trial_id, f.look_id FROM mnemosyne.trial_footprint_look f"
        " LEFT JOIN mnemosyne.sealed_look_reader r"
        " ON r.look_id = f.look_id AND r.trial_id = f.trial_id"
        " WHERE r.look_id IS NULL ORDER BY f.seq"
    ).fetchall():
        found.append(LookFinding(look_id, "footprint names a look but isn't its bound reader",
                                 f"trial {trial_id}"))
    return found

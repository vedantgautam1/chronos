"""The one door to VectorBT: fast sweeps, five fixes, every version a trial (B43).

``run_grid``, ``run_point`` and ``run_sealed`` return trial ids and nothing
else. The ``Portfolio`` and its gross-of-cost ``stats()`` never leave this
package: every number stored is computed from the re-priced net returns.

The five fixes to VectorBT's defaults (BUILD_NOTES §2, S32):

1. signals are shifted one bar and fill at the next bar's open (``price=open``);
2. ``open``, ``high`` and ``low`` are always passed, so a stop sees the whole bar
   (each bar goes in as its open, then the rest of the bar, so a position
   opened at the open can be stopped out within that same bar: ``_portfolio``);
3. every exit, stop exits included, carries spread and slippage, because every
   trade is re-priced by B16 (``reprice.py``); VectorBT runs at zero cost;
4. funding is charged per trade from its own hours (``reprice.py``);
5. ``freq`` is required and must match the bars; ``year_freq`` is set to 365
   days wherever VectorBT annualises.

The order of a run: check the arguments; read the bars through the door (B14),
so a refused read starts nothing; enter the idea in the stream (V2-D64) if any
series read is real; **start every trial** (B10); only then call VectorBT, in
chunks of 200 points; finish each trial ``completed`` with its stored result,
or ``errored``. Nothing returns until every trial has a terminal event, unless
the run itself is interrupted -- then the trials not yet run keep only their
``started`` event, and still count.
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
import vectorbt as vbt
from numba import njit
from vectorbt.portfolio.enums import (
    AccumulationMode,
    ConflictMode,
    Direction,
    DirectionConflictMode,
    OppositeEntryMode,
    SizeType,
)
from vectorbt.portfolio.nb import (
    resolve_dir_conflict_nb,
    resolve_opposite_entry_nb,
    resolve_signal_conflict_nb,
    signals_to_size_nb,
)

from chronos2.core.canonical import canonical_json, content_hash
from chronos2.costs.venue import Venue
from chronos2.mnemosyne import ideas, ids
from chronos2.mnemosyne.ontology import (
    UnknownHypothesis,
    UnknownTrial,
    finish_trial,
    start_trial,
    state_of,
    trials_for,
)
from chronos2.mnemosyne.result import Calendar, Footprint, TrialResult
from chronos2.mnemosyne.store import store_result
from chronos2.oceanus.door import get_bars
from chronos2.oceanus.schema import SeriesKey
from chronos2.screen.reprice import (
    CostInputs,
    exit_fill,
    price_screen_trade,
    to_decimal,
)
from chronos2.screen.returns import Booked, net_returns
from chronos2.screen.strategy import ScreeningStrategy, Signals

CHUNK = 200
YEAR_FREQ = "365 days"
KINDS = ("SEARCH", "VERIFICATION")
UNIT = (
    "contracts=1 is one screening unit: the fixed notional at the entry price,"
    " notional / (multiplier x entry) venue contracts, fractional; whole contracts are B50's"
)


class Refused(ValueError):
    """The run was refused before any trial started."""


@dataclass(frozen=True)
class ScreenData:
    """Where the bars come from: one series in the store at ``root``."""

    key: SeriesKey
    root: Path


@dataclass(frozen=True, eq=False)
class _Run:
    """Everything shared by the points of one run."""

    bars: pd.DataFrame  # warm-up and window, as the door returned them
    first: int  # index of the window's first bar in ``bars``
    slots: np.ndarray  # calendar position of each window bar
    calendar: Calendar
    footprint: Footprint
    window: tuple[datetime, datetime]
    dataset_hash: str
    cost_config_hash: str
    note: str
    sources: tuple[str, ...]  # the source of every series read
    venue: Venue
    costs: CostInputs
    capital: Decimal
    notional: Decimal
    freq: pd.Timedelta


def points_of(grid: Mapping) -> list[dict]:
    """Every point of ``{axis: [values]}``, axes in name order."""
    if not grid or any(not values for values in grid.values()):
        raise Refused("the grid needs at least one value on every axis")
    axes = sorted(grid)
    return [dict(zip(axes, combo, strict=True)) for combo in itertools.product(*(grid[a] for a in axes))]


def _strategy_class(conn, hypothesis_id: str) -> str:
    row = conn.execute(
        "SELECT strategy_class FROM mnemosyne.hypothesis WHERE hypothesis_id = %s", (hypothesis_id,)
    ).fetchone()
    if row is None:
        raise UnknownHypothesis(f"no hypothesis {hypothesis_id}: register it first")
    return row[0]


def _check(conn, hypothesis_id, strategy, window, freq, data, capital, notional) -> pd.Timedelta:
    if freq is None:
        raise Refused("freq is required: without it VectorBT silently drops the Sharpe ratio (fix 5)")
    # from_signals takes no year_freq in 1.2.3: VectorBT annualises with this setting.
    if pd.Timedelta(vbt.settings.returns["year_freq"]) != pd.Timedelta(YEAR_FREQ):
        raise Refused(f"VectorBT's year_freq must be {YEAR_FREQ} (fix 5)")
    step = data.key.timeframe.duration
    if pd.Timedelta(freq) != pd.Timedelta(step):
        raise Refused(f"freq {freq!r} does not match the bars' timeframe {data.key.timeframe.value}")
    start, end = ids.check_window(window)
    if (end - start) % step:
        raise Refused("the window must hold a whole number of bars")
    if capital <= 0 or notional <= 0:
        raise Refused("capital and notional must be positive")
    if _strategy_class(conn, hypothesis_id) != strategy.name:
        raise Refused(f"the hypothesis is not about strategy class {strategy.name!r}")
    return pd.Timedelta(step)


def _prepare(strategy, points, window, venue, costs, capital, notional, freq, data, purpose,
             code_coordinate, extra_note=None) -> _Run:
    """Read the bars (warm-up included) through the door and fix what every
    point of the run shares. The door refuses a read past the seal here."""
    start, end = window
    step = freq.to_pytimedelta()
    warm = max(int(strategy.warmup_bars(p)) for p in points)
    read = get_bars(data.key, start - warm * step, end, purpose=purpose, root=data.root)
    bars = read.frame
    times = bars["open_time"]
    inside = (times >= start).to_numpy()
    if not inside.any():
        raise Refused("no bars inside the window")
    first = int(np.argmax(inside))
    slots = ((times.iloc[first:] - start) // step).to_numpy(dtype=np.int64)
    footprint = Footprint(**asdict(read.footprint), code_coordinate=code_coordinate)
    sources = [data.key.source]
    note = {"screen": {"sources": sources, "unit": UNIT, "notional": str(notional),
                       "capital": str(capital), "venue": venue.name, "freq": str(freq),
                       "year_freq": YEAR_FREQ, **(extra_note or {})}}
    venue_text = {k: str(v) for k, v in asdict(venue).items()}
    return _Run(
        bars=bars, first=first, slots=slots,
        calendar=Calendar(start=start, step=step, n=int((end - start) / step)),
        footprint=footprint, window=(start, end),
        dataset_hash=content_hash({"series": asdict(data.key) | {"timeframe": data.key.timeframe.value},
                                   "snapshots": list(read.footprint.snapshot_hashes)}),
        cost_config_hash=content_hash({"venue": venue_text, "costs": costs.describe(),
                                       "notional": str(notional), "capital": str(capital)}),
        note=canonical_json(note), sources=tuple(sources), venue=venue, costs=costs, capital=capital,
        notional=notional, freq=freq,
    )


def _column(signals: Signals, name: str, n: int) -> np.ndarray:
    col = getattr(signals, name)
    if not isinstance(col, pd.Series) or len(col) != n:
        raise ValueError(f"signals.{name} must be a Series with one value per bar")
    if col.isna().any():
        raise ValueError(f"signals.{name} has missing values (the crudest look-ahead): refused")
    if not pd.api.types.is_bool_dtype(col.dtype):
        raise ValueError(f"signals.{name} must be boolean, got {col.dtype}")
    return col.to_numpy(dtype=bool)


def _orders(run: _Run, strategy: ScreeningStrategy, params: Mapping):
    """The point's four signal columns on the window's bars, shifted one bar
    (fix 1), entries limited to the trading hours, everything closed on the
    window's last bar; and its stop."""
    bars = run.bars
    signals = strategy.signals(bars.copy(), dict(params))
    cols = []
    for name in ("long_entries", "long_exits", "short_entries", "short_exits"):
        raw = _column(signals, name, len(bars))
        shifted = np.concatenate([[False], raw[:-1]])[run.first:]
        cols.append(shifted)
    le, lx, se, sx = cols
    if strategy.trading_hours is not None:
        hours = bars["open_time"].dt.hour.to_numpy()[run.first:]
        allowed = np.isin(hours, sorted(strategy.trading_hours))
        le, se = le & allowed, se & allowed
    le[-1] = se[-1] = False  # an open position is closed at the last bar's open
    lx[-1] = sx[-1] = True
    stop = signals.stop
    if stop is not None and not 0 < stop < 1:
        raise ValueError(f"stop must be a fraction in (0, 1), got {stop!r}")
    return le, lx, se, sx, (np.nan if stop is None else float(stop))


# How VectorBT resolves a bar's signals, passed to it explicitly (never left to
# its settings) and to ``_hold_stop_for_scheduled_exit``, which must resolve
# them the same way: conflicts ignored, an opposite entry reverses.
_MODES = (
    ConflictMode.Ignore, ConflictMode.Ignore, DirectionConflictMode.Ignore,
    OppositeEntryMode.ReverseReduce,
)


@njit
def _closes_at_open(position, le, lx, se, sx, long_conflict, short_conflict, dir_conflict, opposite):
    """True when this bar's signals, resolved exactly as VectorBT resolves
    them (its own functions), close or reverse ``position`` at the open."""
    if le or se:
        le, lx = resolve_signal_conflict_nb(position, le, lx, Direction.LongOnly, long_conflict)
        se, sx = resolve_signal_conflict_nb(position, se, sx, Direction.ShortOnly, short_conflict)
        le, se = resolve_dir_conflict_nb(position, le, se, dir_conflict)
        le, lx, se, sx, acc = resolve_opposite_entry_nb(
            position, le, lx, se, sx, opposite, AccumulationMode.Disabled)
    else:
        acc = AccumulationMode.Disabled
    size, _, _ = signals_to_size_nb(position, le, lx, se, sx, 1.0, SizeType.Amount, acc, 1.0)
    return size != 0.0 and np.sign(size) != np.sign(position)


@njit
def _hold_stop_for_scheduled_exit(c, le, lx, se, sx, stops, long_conflict, short_conflict,
                                  dir_conflict, opposite):
    """VectorBT checks a bar's stop before its signals. With every order at
    the open, an exit scheduled for this bar (a signal, a reversal, the forced
    close on the last bar) has already happened when the price moves within
    the bar, so the stop is held back on that bar; on any other bar of an open
    position the column's stop applies."""
    if c.position_now == 0:
        return c.curr_stop, c.curr_trail
    i, col = c.i, c.col
    if _closes_at_open(c.position_now, le[i, col], lx[i, col], se[i, col], sx[i, col],
                       long_conflict, short_conflict, dir_conflict, opposite):
        return np.nan, False
    if np.isnan(c.curr_stop):
        return stops[col], False
    return c.curr_stop, c.curr_trail


def _split(first: np.ndarray, rest: np.ndarray) -> np.ndarray:
    """Interleave two per-bar arrays: ``first[0], rest[0], first[1], ...``."""
    out = np.empty((2 * len(first), *first.shape[1:]), dtype=np.result_type(first, rest))
    out[0::2], out[1::2] = first, rest
    return out


def _portfolio(run: _Run, orders: list) -> vbt.Portfolio:
    """VectorBT on the window's bars, one column per point, at zero cost.

    VectorBT places at most one order per column and bar, so an entry at a
    bar's open could never be stopped out within that same bar. Each bar is
    therefore given to VectorBT as two sub-bars: its **open** (open, high, low
    and close all equal to the bar's open), where every signal order fills,
    then the **rest of the bar** (the bar's own open, high, low and close),
    which carries no signal, so only a stop can act there -- including the
    stop of a position opened at that bar's open. ``_booked`` maps sub-bar
    ``k`` back to bar ``k // 2``.

    A stop is anchored to the entry fill, not to the entry bar's close
    (unknown at entry), and an exit scheduled for a bar's open goes before
    that bar's stop. Cash never binds (``init_cash="auto"`` simulates with
    unlimited cash, no partial fills), so every trade is the full fixed
    notional; ``_booked`` refuses a record that is not. ``run.capital`` is the
    returns' denominator only (``returns.py``)."""
    w = run.bars.iloc[run.first:]
    times = pd.DatetimeIndex(w["open_time"])
    half = run.freq / 2
    index = times.repeat(2) + pd.TimedeltaIndex(np.tile([pd.Timedelta(0), half], len(times)))

    def signal(k):
        on = np.column_stack([o[k] for o in orders]).astype(np.bool_)
        return np.ascontiguousarray(_split(on, np.zeros_like(on)))

    def frame(k):
        return pd.DataFrame(signal(k), index=index)

    opens = w["open"].to_numpy(dtype=np.float64)
    price = {c: pd.Series(_split(opens, w[c].to_numpy(dtype=np.float64)), index=index)
             for c in ("open", "high", "low", "close")}
    stops = np.array([o[4] for o in orders], dtype=np.float64)
    long_conflict, short_conflict, dir_conflict, opposite = _MODES
    return vbt.Portfolio.from_signals(
        price["close"], entries=frame(0), exits=frame(1), short_entries=frame(2),
        short_exits=frame(3), price=price["open"], open=price["open"], high=price["high"],
        low=price["low"], sl_stop=stops, stop_exit_price="stopmarket",
        stop_entry_price="fillprice",
        adjust_sl_func_nb=_hold_stop_for_scheduled_exit,
        adjust_sl_args=(signal(0), signal(1), signal(2), signal(3), stops, *_MODES),
        upon_long_conflict=long_conflict, upon_short_conflict=short_conflict,
        upon_dir_conflict=dir_conflict, upon_opposite_entry=opposite,
        accumulate=False, allow_partial=False, raise_reject=True,
        size=float(run.notional), size_type="value", init_cash="auto",
        fees=0.0, slippage=0.0, freq=half,
    )


def _vbt_stats(pf: vbt.Portfolio, column) -> pd.Series:
    """VectorBT's own (gross) statistics, for the tests that show they differ."""
    return pf.stats(column=column, settings={"year_freq": YEAR_FREQ})


def _booked(run: _Run, records) -> list[Booked]:
    """One column's VectorBT trade records as re-priced trades."""
    w = run.bars.iloc[run.first:]
    opens, times = w["open"].to_numpy(), list(w["open_time"].dt.to_pydatetime())
    step = run.freq.to_pytimedelta()
    out = []
    for r in records:
        if r["status"] != 1:
            raise ValueError("a position was left open at the window's end")
        e_sub, x_sub = int(r["entry_idx"]), int(r["exit_idx"])
        if e_sub % 2:
            raise ValueError("an entry filled off a bar's open (sub-bar layout broken)")
        e, x = e_sub // 2, x_sub // 2  # sub-bars back to bars (``_portfolio``)
        booked_value = float(r["size"]) * float(opens[e])
        if abs(booked_value - float(run.notional)) > 1e-9 * float(run.notional):
            raise ValueError(
                f"VectorBT booked {booked_value!r} of notional, not the configured"
                f" {run.notional}: a trade that is not the fixed notional is refused"
            )
        side = "long" if r["direction"] == 0 else "short"
        fill = exit_fill(side, float(r["exit_price"]), float(opens[x]))
        at_open = abs(fill - opens[x]) <= 1e-12 * abs(opens[x])
        entry = to_decimal(opens[e])
        exit_ = to_decimal(opens[x] if at_open else fill)
        trade = price_screen_trade(
            venue=run.venue, side=side, notional=run.notional, entry_at=times[e],
            exit_at=times[x] if at_open else times[x] + step, entry_price=entry,
            exit_price=exit_, exit_bar_at=times[x], costs=run.costs,
        )
        out.append(Booked(trade, e, x, float(run.notional / entry)))
    return out


def _result(run: _Run, trial_id: str, booked: list[Booked]) -> TrialResult:
    closes = run.bars["close"].to_numpy(dtype=np.float64)[run.first:]
    returns = net_returns(booked, closes, run.slots, run.calendar.n, run.capital)
    return TrialResult(trial_id=trial_id, calendar=run.calendar, net_returns=returns,
                       trades=tuple(b.trade for b in booked), footprint=run.footprint)


def _execute(conn, run: _Run, strategy, ids_points: list[tuple[str, dict]]) -> None:
    """Run started trials chunk by chunk; finish each completed or errored.

    Whatever makes one point fail -- its signals refused, VectorBT, the
    re-pricing, the store -- ends that trial ``errored``: it was started, so it
    still counts, and the run goes on. Only an interruption (anything not an
    ``Exception``) stops the run, leaving the rest ``started``.

    A trial that already ended (``start_trial`` is idempotent, so a repeated,
    resumed or overlapping run returns it) is skipped: it keeps its result and
    its terminal event, and the caller still gets its id. A repeated grid
    point gets the same id twice: it runs once, at its first place (B43A)."""
    ids_points = [(tid, p) for tid, p in ids_points if state_of(conn, tid) == "started"]
    seen: set[str] = set()
    ids_points = [(tid, p) for tid, p in ids_points if not (tid in seen or seen.add(tid))]
    for i in range(0, len(ids_points), CHUNK):
        chunk = ids_points[i : i + CHUNK]
        ready, orders = [], []
        for tid, params in chunk:
            try:
                orders.append(_orders(run, strategy, params))
                ready.append(tid)
            except Exception:  # noqa: BLE001 -- any failure of one point: errored (docstring)
                finish_trial(conn, tid, "errored")
        if not ready:
            continue
        try:
            records = _portfolio(run, orders).trades.values
        except Exception:  # noqa: BLE001 -- the chunk's points end errored (docstring)
            for tid in ready:
                finish_trial(conn, tid, "errored")
            continue
        for col, tid in enumerate(ready):
            try:
                result = _result(run, tid, _booked(run, records[records["col"] == col]))
                store_result(conn, result)
            except Exception:  # noqa: BLE001 -- any failure of one point: errored (docstring)
                finish_trial(conn, tid, "errored")
                continue
            finish_trial(conn, tid, "completed")


def _start_all(conn, run, hypothesis_id, strategy, points, kind, code_coordinate) -> list[tuple[str, dict]]:
    if ideas.counts_as_real(run.sources):
        ideas.enter(conn, hypothesis_id)
    started = []
    for params in points:
        trial = start_trial(
            conn, hypothesis_id=hypothesis_id, kind=kind, strategy_class=strategy.name,
            params=params, dataset_hash=run.dataset_hash, window=run.window,
            cost_config_hash=run.cost_config_hash, seed=0, code_coordinate=code_coordinate,
            note=run.note,
        )
        started.append((trial.trial_id, params))
    return started


def _coordinate(code_coordinate):
    if code_coordinate is not None:
        return ids.check_coordinate(code_coordinate)
    return {**ids.code_coordinate(), "engine": f"vectorbt {vbt.__version__} via chronos2.screen"}


def run_grid(
    conn: psycopg.Connection,
    hypothesis_id: str,
    strategy: ScreeningStrategy,
    grid: Mapping,
    window: tuple[datetime, datetime],
    venue: Venue,
    cost_inputs: CostInputs,
    capital: Decimal,
    freq,
    *,
    data: ScreenData,
    notional: Decimal,
    code_coordinate: dict | None = None,
) -> list[str]:
    """Every point of ``grid`` as a SEARCH trial, all started before any runs.
    Reads for research only. Returns the trial ids, in grid order."""
    step = _check(conn, hypothesis_id, strategy, window, freq, data, capital, notional)
    points = points_of(grid)
    coordinate = _coordinate(code_coordinate)
    run = _prepare(strategy, points, window, venue, cost_inputs, capital, notional, step, data,
                   "research", coordinate)
    started = _start_all(conn, run, hypothesis_id, strategy, points, "SEARCH", coordinate)
    _execute(conn, run, strategy, started)
    return [tid for tid, _ in started]


def run_point(
    conn: psycopg.Connection,
    hypothesis_id: str,
    strategy: ScreeningStrategy,
    params: Mapping,
    window: tuple[datetime, datetime],
    venue: Venue,
    cost_inputs: CostInputs,
    capital: Decimal,
    freq,
    *,
    data: ScreenData,
    notional: Decimal,
    kind: str = "SEARCH",
    code_coordinate: dict | None = None,
) -> list[str]:
    """One point. SEARCH by default; VERIFICATION only for a point that is
    already a SEARCH trial of this hypothesis on this same window (a re-run
    or a cost stress). Always reads for research."""
    if kind not in KINDS:
        raise Refused(f"kind must be one of {KINDS}")
    step = _check(conn, hypothesis_id, strategy, window, freq, data, capital, notional)
    params = dict(params)
    if kind == "VERIFICATION":
        stored = json.loads(canonical_json(params))
        start, end = ids.check_window(window)
        if not any(
            t.strategy_class == strategy.name and t.params == stored and t.window == (start, end)
            for t in trials_for(conn, hypothesis_id, "SEARCH")
        ):
            raise Refused(
                "VERIFICATION is only for a point already searched on the same window;"
                " a new point or window is a SEARCH trial"
            )
    coordinate = _coordinate(code_coordinate)
    run = _prepare(strategy, [params], window, venue, cost_inputs, capital, notional, step, data,
                   "research", coordinate)
    started = _start_all(conn, run, hypothesis_id, strategy, [params], kind, coordinate)
    _execute(conn, run, strategy, started)
    return [tid for tid, _ in started]


def run_sealed(
    conn: psycopg.Connection,
    look_id: str,
    trial_id: str,
    strategy: ScreeningStrategy,
    window: tuple[datetime, datetime],
    venue: Venue,
    cost_inputs: CostInputs,
    capital: Decimal,
    freq,
    *,
    data: ScreenData,
    notional: Decimal,
    code_coordinate: dict | None = None,
) -> list[str]:
    """The one sealed run of a chosen trial's point, as a VERIFICATION trial.
    It reads with ``purpose="sealed_look"``, which only the look's bound
    reader may do: the door checks (B46). Until B46 the door refuses every
    sealed read, so this refuses before any trial starts."""
    row = conn.execute(
        "SELECT hypothesis_id, strategy_class, params FROM mnemosyne.trial WHERE trial_id = %s",
        (trial_id,),
    ).fetchone()
    if row is None:
        raise UnknownTrial(f"no trial {trial_id}")
    hypothesis_id, strategy_class, params = row
    if strategy_class != strategy.name:
        raise Refused(f"trial {trial_id} is not a {strategy.name!r} trial")
    step = _check(conn, hypothesis_id, strategy, window, freq, data, capital, notional)
    coordinate = _coordinate(code_coordinate)
    run = _prepare(strategy, [params], window, venue, cost_inputs, capital, notional, step, data,
                   "sealed_look", coordinate, {"look_id": look_id, "of_trial": trial_id})
    started = _start_all(conn, run, hypothesis_id, strategy, [params], "VERIFICATION", coordinate)
    _execute(conn, run, strategy, started)
    return [tid for tid, _ in started]

"""``check_strategy``, the stored reports and ``has_passing_report`` (B44).

``check_strategy`` runs the parse-time check first, then the slice test, the
warm-up test and the nudge probe. All four always run and the report lists
every failure. The result is:

* ``failed`` if any of them failed;
* otherwise ``inconclusive`` if the strategy made fewer than 30 entries inside
  the frame's window -- positions the screening run would open, not bars
  where an entry signal is true (``opened_positions``) -- because a frame with
  no trades would pass vacuously (red team F4);
* otherwise ``passed``.

Reports are stored in ``mnemosyne.lookahead_report`` (migration ``0004``),
keyed by the strategy's name, the parameter point, a hash of the strategy's
source file, the lock-file hash, and the frame's snapshot hash and window.
The code key is read when the check runs and stored with the report;
``has_passing_report`` reads it again from the strategy it is given, so a
strategy whose source file has changed since has no passing report until a
new one passes. A strategy whose loaded code no longer matches its file
(edited after import, before its first key) can't be keyed at all
(``code_key`` refuses it), so it can't borrow the edited file's reports.

``has_passing_report`` says yes only if a report under the key passed **and
no report under the same key failed**: re-running a failed check with another
seed until the nudge probe misses does not buy a pass (no seed shopping).
The edge check (B47) passes the candidate trial's own research window and
snapshot, so a report on another frame never counts for it.

Writes take a ``chronos_app`` connection in autocommit; each report and its
journal line are one transaction, following B09's audit rule.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import math
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from weakref import WeakKeyDictionary

import numpy as np
import psycopg
from psycopg.types.json import Jsonb
from vectorbt.portfolio.enums import AccumulationMode, Direction, SizeType
from vectorbt.portfolio.nb import (
    resolve_dir_conflict_nb,
    resolve_opposite_entry_nb,
    resolve_signal_conflict_nb,
    signals_to_size_nb,
)

from chronos2.core.canonical import canonical_json, content_hash
from chronos2.lookahead.frame import Frame, check_window, evaluate, plain
from chronos2.lookahead.nudge import NudgeReport, nudge_probe
from chronos2.lookahead.slice import SliceReport, slice_test
from chronos2.lookahead.static import Violation, check_strategy_class
from chronos2.lookahead.warmup import WarmupReport, warmup_test
from chronos2.mnemosyne.db import insert_journal
from chronos2.mnemosyne.ids import V2_DIR
from chronos2.screen.run import (
    _MODES as SCREEN_MODES,  # the run's own modes, never a copy
)

MIN_ENTRIES = 30
RESULTS = ("passed", "failed", "inconclusive")
LOCK_FILE = V2_DIR / "uv.lock"


@dataclass(frozen=True)
class Failure:
    test: str  # "static", "slice", "warmup" or "nudge"
    at: str  # where: a bar's time, a source line, or a history length
    column: str | None
    values: tuple  # what gave it away, as plain values


@dataclass(frozen=True)
class LookaheadReport:
    strategy: str
    params: dict
    snapshot_hash: str
    window: tuple[datetime, datetime]
    seed: int
    entries: int  # entries inside the window
    result: str
    code: dict  # {"source_hash", "lock_hash"}
    static: tuple[Violation, ...]
    slice: SliceReport
    warmup: WarmupReport
    nudge: NudgeReport
    failures: tuple[Failure, ...]

    @property
    def passed(self) -> bool:
        return self.result == "passed"


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


_SOURCE_HASHES: WeakKeyDictionary[type, str] = WeakKeyDictionary()


def _source_files(cls: type) -> list[Path]:
    """Every source file the class takes code from: its own and those of every
    class it inherits from, standard-library classes (``object``, ``abc.ABC``)
    aside, in method-resolution order, each once. A strategy that inherits
    ``signals`` or ``indicators`` runs its parent's code, so the parent's file
    is part of its coordinate (Codex P1, review round 1)."""
    files: list[Path] = []
    for klass in cls.__mro__:
        if klass.__module__.partition(".")[0] in _STDLIB:
            continue
        source = inspect.getsourcefile(klass)
        if source is None or not Path(source).is_file():
            raise ValueError(f"{klass.__name__}: its source file can't be found")
        path = Path(source).resolve()
        if path not in files:
            files.append(path)
    return files


_STDLIB = frozenset(sys.stdlib_module_names) | {"builtins"}


def _functions(value) -> list:
    """The plain functions behind a namespace entry: a function, a static or
    class method, a property's accessors, following ``__wrapped__``."""
    if isinstance(value, (staticmethod, classmethod)):
        value = value.__func__
    if isinstance(value, property):
        return [f for acc in (value.fget, value.fset, value.fdel) for f in _functions(acc)]
    out = []
    while inspect.isfunction(value) and value not in out:
        out.append(value)
        value = getattr(value, "__wrapped__", None)
    return out


def _compiled_codes(code, into: dict) -> dict:
    """Every code object inside ``code``, by qualified name."""
    for const in code.co_consts:
        if inspect.iscode(const):
            into.setdefault(const.co_qualname, []).append(const)
            _compiled_codes(const, into)
    return into


def _literal(node: ast.AST):
    try:
        return True, ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False, None


def _same(a, b) -> bool:
    if type(a) is not type(b):
        return False
    if isinstance(a, float) and math.isnan(a) and math.isnan(b):
        return True  # NaN equals NaN here
    return a == b


def _literal_assignments(body: list) -> dict[str, tuple[bool, object]]:
    """Each name assigned at the top of ``body``, the last assignment winning:
    whether it is a literal, and its value if so."""
    out: dict[str, tuple[bool, object]] = {}
    for node in body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                out[target.id] = _literal(value)
    return out


def _class_bodies(body: list, prefix: str = "") -> dict[str, list]:
    """The body of every class the file defines at module level or nested in
    another class, by qualified name."""
    out: dict[str, list] = {}
    for node in body:
        if isinstance(node, ast.ClassDef):
            out[prefix + node.name] = node.body
            out.update(_class_bodies(node.body, f"{prefix}{node.name}."))
    return out


def _names(code) -> set[str]:
    """The global and attribute names a code object and its nested code use."""
    out = set(code.co_names)
    for const in code.co_consts:
        if inspect.iscode(const):
            out |= _names(const)
    return out


def _in_file(code, path: Path) -> bool:
    try:
        return Path(code.co_filename).resolve() == path
    except (OSError, ValueError):
        return False


def _loaded_matches(path: Path, source: bytes, classes: list[type]) -> list[str]:
    """What the loaded code from ``path`` runs that the file no longer says;
    empty if the loaded code is the file's (Codex P1, review round 2: a file
    edited after import must not lend its hash to the old code).

    Starting from ``classes`` (the strategy's classes defined in ``path``), it
    follows what that code reaches in the same file: the methods of each class,
    the module's functions and classes their code names, and so on. Each
    function's compiled code must equal the file's, compiled now; each name the
    file assigns a literal (at module level, or in a reached class's body) must
    hold that value. Code the strategy doesn't reach is not compared (a test
    module's own test functions, which pytest rewrites, are not code it runs).
    Not compared: module-level values that aren't literals (a ``frozenset(...)``
    call, say), and the class-body values of a class defined inside a function."""
    text = source.decode("utf-8")
    tree = ast.parse(text)
    compiled = _compiled_codes(compile(text, str(path), "exec", dont_inherit=True,
                                       optimize=sys.flags.optimize), {})
    module_literals = _literal_assignments(tree.body)
    bodies = _class_bodies(tree.body)
    stale: set[str] = set()
    seen: set[int] = set()
    todo: list = list(classes)
    while todo:
        item = todo.pop()
        if id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, type):
            body = bodies.get(item.__qualname__)
            if body is None and "<locals>" not in item.__qualname__:
                stale.add(item.__qualname__)  # the file no longer defines it
            held = vars(item)
            for name, (ok, literal) in _literal_assignments(body or []).items():
                if ok and (name not in held or not _same(held[name], literal)):
                    stale.add(f"{item.__qualname__}.{name}")
            for value in held.values():
                if isinstance(value, type) and value.__module__ == item.__module__:
                    todo.append(value)
                todo += _functions(value)
            continue
        code = item.__code__
        if not _in_file(code, path):
            continue
        if code not in compiled.get(code.co_qualname, []):
            stale.add(code.co_qualname)
        namespace = item.__globals__
        for name in _names(code):
            if name in module_literals:
                ok, literal = module_literals[name]
                if ok and (name not in namespace or not _same(namespace[name], literal)):
                    stale.add(name)
            value = namespace.get(name)
            if isinstance(value, type) and value.__module__ == namespace.get("__name__"):
                todo.append(value)
            else:
                todo += _functions(value)
    return sorted(stale)


def code_key(strategy) -> dict[str, str]:
    """The strategy's code coordinate for its reports: a hash over the source
    files its class takes code from (``_source_files``) and of the lock file.
    Not the git commit (red team F19).

    The source hash is bound the first time a class is seen and then kept for
    that class object, so a strategy keeps the hash of the code it is actually
    running even if a file is edited later; re-importing the edited files
    makes a new class, and a new hash. **It is bound only if the loaded code
    is still the files' code** (``_loaded_matches``): a file edited after the
    class was imported but before its first key is read would otherwise lend
    the edited file's hash to the old code, so ``ValueError`` asks for the
    strategy to be reloaded (Codex P1, review round 2). The lock file is read
    every time."""
    cls = type(strategy)
    found = _SOURCE_HASHES.get(cls)
    if found is None:
        combined = hashlib.sha256()
        for path in _source_files(cls):
            source = path.read_bytes()
            from_here = [k for k in cls.__mro__ if k.__module__.partition(".")[0] not in _STDLIB
                         and Path(inspect.getsourcefile(k)).resolve() == path]
            stale = _loaded_matches(path, source, from_here)
            if stale:
                raise ValueError(
                    f"{cls.__name__}: the loaded code doesn't match its source file {path.name}"
                    f" (changed since it was imported: {', '.join(stale)}); reload it first")
            combined.update(hashlib.sha256(source).hexdigest().encode() + b"\n")
        found = _SOURCE_HASHES.setdefault(cls, combined.hexdigest())
    return {"source_hash": found, "lock_hash": _sha256(LOCK_FILE)}


def _iso(t: datetime) -> str:
    return t.astimezone(UTC).isoformat()


def _failures(static, sl: SliceReport, wu: WarmupReport, nu: NudgeReport) -> list[Failure]:
    out = [Failure("static", f"line {v.line}", None, (v.message,)) for v in static]
    out += [Failure("slice", _iso(m.bar), m.column, (plain(m.full), plain(m.cut)))
            for m in sl.mismatches]
    if wu.reason is not None:
        out.append(Failure("warmup", f"warmup_bars {wu.warmup_bars}", None, (wu.reason,)))
    out += [Failure("warmup", f"history {f.history}", f.column,
                    (f.value, f.full, plain(f.rel_diff))) for f in wu.failures]
    out += [Failure("nudge", _iso(f.entry_bar), f.column, (f.factor, f.nudged, f.changed_at))
            for f in nu.failures]
    return out


def opened_positions(strategy, frame: Frame, full) -> int:
    """The positions the screening run (B43, ``screen/run.py``) would open in
    the frame's window from these signals, not the bars where an entry column
    is ``True`` (Codex P1, review round 1). As ``_orders`` and ``_portfolio``
    do: signals are shifted one bar and fill at the next bar's open; entries
    fill only in the strategy's trading hours; nothing opens on the window's
    last bar; and one position at a time (``accumulate=False``), each bar's
    signals resolved by VectorBT's own functions under the run's own modes
    (``_MODES``: conflicts ignored, an opposite entry reverses). A reversal is
    a new position, so it counts.

    The stop is not simulated (the frame needs only closes). A stop can only
    close a position earlier, which can only let a later entry open one more,
    so leaving it out never counts more entries than the run would make."""
    inside = frame.in_window()
    positions = np.flatnonzero(inside)
    if len(positions) == 0:
        return 0
    first, last = int(positions[0]), int(positions[-1])

    def shifted(name: str) -> np.ndarray:
        raw = full.signals[name]
        return np.concatenate([[False], raw[:-1]])[first:last + 1].copy()

    le, lx = shifted("long_entries"), shifted("long_exits")
    se, sx = shifted("short_entries"), shifted("short_exits")
    hours = getattr(strategy, "trading_hours", None)
    if hours is not None:
        bar_hours = frame.bars["open_time"].dt.hour.to_numpy()[first:last + 1]
        allowed = np.isin(bar_hours, sorted(hours))
        le, se = le & allowed, se & allowed
    le[-1] = se[-1] = False

    long_conflict, short_conflict, dir_conflict, opposite = SCREEN_MODES
    position, opened = 0.0, 0
    for k in range(len(le)):
        e_l, x_l, e_s, x_s = bool(le[k]), bool(lx[k]), bool(se[k]), bool(sx[k])
        acc = AccumulationMode.Disabled
        if e_l or e_s:
            e_l, x_l = resolve_signal_conflict_nb(
                position, e_l, x_l, Direction.LongOnly, long_conflict)
            e_s, x_s = resolve_signal_conflict_nb(
                position, e_s, x_s, Direction.ShortOnly, short_conflict)
            e_l, e_s = resolve_dir_conflict_nb(position, e_l, e_s, dir_conflict)
            e_l, x_l, e_s, x_s, acc = resolve_opposite_entry_nb(
                position, e_l, x_l, e_s, x_s, opposite, AccumulationMode.Disabled)
        size, _, _ = signals_to_size_nb(
            position, e_l, x_l, e_s, x_s, 1.0, SizeType.Amount, acc, 1.0)
        after = position + size
        if after != 0.0 and np.sign(after) != np.sign(position):
            opened += 1
        position = after
    return opened


def check_strategy(strategy, params: Mapping, frame: Frame, *, seed: int) -> LookaheadReport:
    params = dict(params)
    content_hash(params)  # refuses a point that can't be stored (NaN, sets, ...)
    code = code_key(strategy)
    static = tuple(check_strategy_class(type(strategy)))
    sl = slice_test(strategy, params, frame)
    wu = warmup_test(strategy, params, frame)
    nu = nudge_probe(strategy, params, frame, seed=seed)
    full = evaluate(strategy, frame.bars, params)
    entries = opened_positions(strategy, frame, full)
    failures = tuple(_failures(static, sl, wu, nu))
    if failures:
        result = "failed"
    elif entries < MIN_ENTRIES:
        result = "inconclusive"
    else:
        result = "passed"
    return LookaheadReport(
        strategy=strategy.name, params=params, snapshot_hash=frame.snapshot_hash,
        window=frame.window, seed=int(seed), entries=entries, result=result, code=code,
        static=static, slice=sl, warmup=wu, nudge=nu, failures=failures,
    )


def _stored(value):
    """The canonical form a JSON column holds (B09's journal rule)."""
    return json.loads(canonical_json(value))


def store_report(conn: psycopg.Connection, report: LookaheadReport) -> int:
    """Append the report and its journal line in one transaction; return its seq."""
    if report.result not in RESULTS:
        raise ValueError(f"result must be one of {RESULTS}, got {report.result!r}")
    start, end = check_window(report.window)
    row = {
        "strategy_name": report.strategy,
        "params": _stored(report.params),
        "source_hash": report.code["source_hash"],
        "lock_hash": report.code["lock_hash"],
        "snapshot_hash": report.snapshot_hash,
        "window_start": start,
        "window_end": end,
        "seed": int(report.seed),
        "entries": int(report.entries),
        "result": report.result,
        "failures": _stored([
            {"test": f.test, "at": f.at, "column": f.column, "values": list(f.values)}
            for f in report.failures
        ]),
        "checked_at": datetime.now(UTC),
    }
    row_hash = content_hash(row)
    columns = list(row)
    values = [Jsonb(row[c]) if c in ("params", "failures") else row[c] for c in columns]
    with conn.transaction():
        (seq,) = conn.execute(
            f"INSERT INTO mnemosyne.lookahead_report ({', '.join(columns)}, row_hash)"
            f" VALUES ({', '.join(['%s'] * (len(columns) + 1))}) RETURNING seq",
            (*values, row_hash),
        ).fetchone()
        insert_journal(conn, "lookahead_report", report.strategy,
                       {**row, "row_hash": row_hash, "seq": seq})
    return seq


def has_passing_report(
    conn: psycopg.Connection,
    strategy,
    params: Mapping,
    snapshot_hash: str,
    window: tuple[datetime, datetime],
) -> bool:
    """Yes only if a report under this key passed and none under it failed.
    The code key is read from the strategy now."""
    start, end = check_window(window)
    code = code_key(strategy)
    (passed, failed) = conn.execute(
        "SELECT coalesce(bool_or(result = 'passed'), false),"
        "       coalesce(bool_or(result = 'failed'), false)"
        " FROM mnemosyne.lookahead_report"
        " WHERE strategy_name = %s AND params = %s AND source_hash = %s AND lock_hash = %s"
        "   AND snapshot_hash = %s AND window_start = %s AND window_end = %s",
        (strategy.name, Jsonb(_stored(dict(params))), code["source_hash"], code["lock_hash"],
         snapshot_hash, start, end),
    ).fetchone()
    return bool(passed) and not bool(failed)

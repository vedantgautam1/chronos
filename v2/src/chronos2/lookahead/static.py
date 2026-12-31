"""The parse-time rule (B44): a quick first filter, run when a strategy is
registered. The three tests (slice, warm-up, nudge) are the real ones.

``ScreeningStrategy`` code may not:

* call ``.shift()`` with a negative number (a literal below zero, or any
  negated expression such as ``-n``), positionally or as ``periods=``;
* index ``.iloc`` past the current row: an offset added to a position
  (``i + 1``), a negative number subtracted (``i - -1``), or a negative slice
  step (``[::-1]``). A row slice's upper bound is exclusive, so one ``+ 1`` at
  its top (``c.iloc[:i + 1]``, rows up to and including ``i``) is allowed;
  ``c.iloc[:i + 2]`` and ``c.iloc[i + 1:]`` are not;
* call ``.mean()``, ``.std()``, ``.max()`` or ``.min()`` on a whole column:
  only straight after ``.rolling(...)``, ``.expanding(...)`` or ``.ewm(...)``
  (pandas' windows, each of which sees only past bars), or across a row with
  ``axis=1``.

Python's ``ast`` reads the source; nothing is run. A class is checked with
every ``ScreeningStrategy`` class it inherits from, because inherited methods
are code it runs; a class whose source can't be read is refused.
"""

from __future__ import annotations

import ast
import inspect
import textwrap
from dataclasses import dataclass

from chronos2.screen.strategy import ScreeningStrategy

WHOLE_COLUMN = frozenset({"mean", "std", "max", "min"})
WINDOWS = frozenset({"rolling", "expanding", "ewm"})

REGISTRY: dict[str, type] = {}


class RefusedStrategy(ValueError):
    """The static check refused a strategy at registration."""


@dataclass(frozen=True)
class Violation:
    line: int
    col: int
    message: str


def _negative(node: ast.AST) -> bool:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return True
    return isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
        and not isinstance(node.value, bool) and node.value < 0


def _positive(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
        and not isinstance(node.value, bool) and node.value > 0


def _is_window(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr in WINDOWS)


def _row_wise(call: ast.Call) -> bool:
    for kw in call.keywords:
        if kw.arg == "axis" and isinstance(kw.value, ast.Constant) and kw.value.value in (1, "columns"):
            return True
    return False


class _Checker(ast.NodeVisitor):
    def __init__(self, line_offset: int) -> None:
        self.offset = line_offset
        self.found: list[Violation] = []

    def _add(self, node: ast.AST, message: str) -> None:
        self.found.append(Violation(node.lineno + self.offset, node.col_offset, message))

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute):
            if func.attr == "shift":
                periods = [kw.value for kw in node.keywords if kw.arg == "periods"]
                given = node.args[:1] + periods
                if any(_negative(a) for a in given):
                    self._add(node, ".shift() with a negative number reads later bars")
            elif func.attr in WHOLE_COLUMN and not _is_window(func.value) and not _row_wise(node):
                self._add(node, f".{func.attr}() on a whole column, outside a rolling or "
                                "expanding window, reads every bar including later ones")
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if isinstance(node.value, ast.Attribute) and node.value.attr == "iloc":
            message = _iloc_problem(node.slice)
            if message is not None:
                self._add(node, message)
        self.generic_visit(node)


def _ahead(expr: ast.AST | None) -> bool:
    """An offset added to a position (``i + 1``) or a negative number
    subtracted (``i - -1``) anywhere in ``expr``."""
    if expr is None:
        return False
    return any(
        isinstance(inner, ast.BinOp) and (
            (isinstance(inner.op, ast.Add) and (_positive(inner.left) or _positive(inner.right)))
            or (isinstance(inner.op, ast.Sub) and _negative(inner.right)))
        for inner in ast.walk(expr)
    )


def _one(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value == 1


def _upper_ahead(expr: ast.AST | None) -> bool:
    """A slice's upper bound is exclusive, so ``i + 1`` there ends at row
    ``i``: one ``+ 1`` at its top is the current row, not a later one (Codex
    P1, review round 2). Anything further (``i + 2``, ``i + 1 + 1``) is."""
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        if _one(expr.right):
            return _ahead(expr.left)
        if _one(expr.left):
            return _ahead(expr.right)
    return _ahead(expr)


def _iloc_problem(index: ast.AST) -> str | None:
    """Why an ``.iloc[...]`` index reads past the current row, or ``None``.
    Only the row slice's upper bound gets the exclusive-bound allowance; the
    row index is the first element of a ``[rows, columns]`` pair, and every
    other part is checked as before."""
    if any(isinstance(s, ast.Slice) and s.step is not None and _negative(s.step)
           for s in ast.walk(index)):
        return ".iloc with a negative step runs past the current row"
    parts = list(index.elts) if isinstance(index, ast.Tuple) else [index]
    for k, part in enumerate(parts):
        if k == 0 and isinstance(part, ast.Slice):
            ahead = _ahead(part.lower) or _upper_ahead(part.upper) or _ahead(part.step)
        else:
            ahead = _ahead(part)
        if ahead:
            return ".iloc past the current row reads a later bar"
    return None


def check_source(source: str, line_offset: int = 0) -> list[Violation]:
    """Every violation in ``source``; empty if it is accepted."""
    checker = _Checker(line_offset)
    checker.visit(ast.parse(textwrap.dedent(source)))
    return sorted(checker.found, key=lambda v: (v.line, v.col))


def check_strategy_class(cls: type) -> list[Violation]:
    """The violations in ``cls`` and every ``ScreeningStrategy`` class it
    inherits from; line numbers are the source file's."""
    found: list[Violation] = []
    for klass in cls.__mro__:
        if klass is ScreeningStrategy or not issubclass(klass, ScreeningStrategy):
            continue
        try:
            lines, start = inspect.getsourcelines(klass)
        except (OSError, TypeError):
            found.append(Violation(0, 0, f"{klass.__name__}: its source can't be read"))
            continue
        for v in check_source("".join(lines), line_offset=start - 1):
            found.append(Violation(v.line, v.col, f"{klass.__name__}: {v.message}"))
    return found


def register(cls: type) -> type:
    """Register a screening strategy class, refusing it if the static check
    finds anything. Returns the class, so it can be used as a decorator."""
    if not (isinstance(cls, type) and issubclass(cls, ScreeningStrategy)):
        raise TypeError("only a ScreeningStrategy class can be registered")
    found = check_strategy_class(cls)
    if found:
        where = "; ".join(f"line {v.line}: {v.message}" for v in found)
        raise RefusedStrategy(f"{cls.__name__} refused by the parse-time check: {where}")
    held = REGISTRY.get(cls.name)
    if held is not None and held is not cls:
        raise RefusedStrategy(f"{cls.__name__}: the name {cls.name!r} is already registered")
    REGISTRY[cls.name] = cls
    return cls

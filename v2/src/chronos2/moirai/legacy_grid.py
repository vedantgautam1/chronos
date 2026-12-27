"""Reading v1's grid descriptions (B18).

v2 grids are structured data (``{axis: [values]}``, B10). v1 stored a search's
grid as a string, e.g. ``"fast in range(5,55,5) x slow in range(60,200,5)"``.
``parse_legacy_grid`` turns such a string into the v2 shape, for reading old
descriptions only.

Ported from v1's ``parse_grid_geometry`` and ``_parse_axis_values``
(``src/chronos/moirai/stages/eligibility.py``, branch ``v1-final``) with v1's
strictness: every segment must be ``<axis> in range(a,b[,step])`` or
``<axis> in [v1, v2, ...]`` of integers, and anything else raises
``GridUnparseable`` -- it never guesses. Axes are split on ``" x "`` with its
spaces, so an axis named ``max_x`` is not split on its ``x``.
"""

from __future__ import annotations

import re

_RANGE = re.compile(r"^range\(\s*(-?\d+)\s*,\s*(-?\d+)\s*(?:,\s*(-?\d+)\s*)?\)$")


class GridUnparseable(ValueError):
    """A legacy grid description can't be turned into unambiguous axis values."""


def parse_legacy_grid(description) -> dict[str, list[int]]:
    """``{axis: sorted integer grid points}``; raises ``GridUnparseable``."""
    if not description or not str(description).strip():
        raise GridUnparseable("empty or absent grid description")
    grid: dict[str, list[int]] = {}
    for part in str(description).split(" x "):
        token = part.strip()
        if not token:
            raise GridUnparseable(f"empty grid segment in {description!r}")
        name, sep, spec = token.partition(" in ")
        if not sep or not name.strip():
            raise GridUnparseable(f"segment is not '<axis> in <spec>': {token!r}")
        axis = name.strip()
        if axis in grid:
            raise GridUnparseable(f"duplicate axis {axis!r}")
        grid[axis] = _axis_values(spec.strip())
    return grid


def _axis_values(spec: str) -> list[int]:
    found = _RANGE.match(spec)
    if found:
        start, stop = int(found.group(1)), int(found.group(2))
        step = int(found.group(3)) if found.group(3) is not None else 1
        if step == 0:
            raise GridUnparseable(f"range step is 0 in {spec!r}")
        values = list(range(start, stop, step))
        if not values:
            raise GridUnparseable(f"empty range {spec!r}")
        return sorted(values)
    if spec.startswith("[") and spec.endswith("]"):
        inner = spec[1:-1].strip()
        if not inner:
            raise GridUnparseable(f"empty value list {spec!r}")
        try:
            return sorted(int(tok.strip()) for tok in inner.split(","))
        except ValueError as exc:
            raise GridUnparseable(f"non-integer value in list {spec!r}") from exc
    raise GridUnparseable(f"unrecognized axis spec {spec!r}")

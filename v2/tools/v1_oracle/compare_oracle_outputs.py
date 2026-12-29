"""Compare two v1-oracle output trees by B19's parity rule (B05E).

    python compare_oracle_outputs.py <committed tree> <re-dumped tree>

CI's ``v1-oracle`` job keeps a copy of ``v2/tests/known_answers/v1_oracle/``
as committed, re-runs every v1 dump script, and runs this on the two trees.
It used to require byte-identical files, but the floats v1 computes can differ
in the last bit between machines and numpy builds (``np.exp``, ``np.log``), so
an exact check fails on a runner whose CPU differs from the one that wrote the
oracle (B19, amended 14 Dec). The rule:

- the same file names in both trees;
- Parquet: column names, order and types exact; row count exact; non-float
  columns exact; float columns within rtol=1e-12, atol=1e-12, NaN == NaN;
- JSON: the same structure (keys, list lengths, value types); strings,
  integers, booleans and nulls exact; floats within rtol=1e-12, atol=1e-12,
  except ``realized_sharpe``, within 1e-12 absolute; NaN == NaN;
- JSON text floats (B06A): B06's ``stats.json`` stores each float as its
  ``repr`` text, ``{"float": "<text>"}`` or ``{"float[]": ["<text>", ...]}``.
  Those values are read with ``float()`` and compared as numbers under the
  rule above (inf exact, NaN == NaN); text ``float()`` can't read is a
  difference. Every other string stays exact;
- anything else: byte-identical.

One exception, and only one: B19's ``generator.json`` ``cases[*].hash`` is a
recorded fingerprint of a frame whose floats may differ in the last bit, so a
difference there is printed, not failed. Every other hash stays exact.

Exits 0 if the trees agree, 1 at the first difference (named: file, field or
column, row, both values), 2 on bad arguments.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RTOL = ATOL = 1e-12
SHARPE_ATOL = 1e-12
SHARPE_KEY = "realized_sharpe"
FINGERPRINTS = {("generator.json", "cases", "*", "hash")}


class Differ(Exception):
    pass


def _files(root: Path) -> set[str]:
    return {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }


def _close(a: float, b: float, *, atol: float, rtol: float) -> bool:
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= atol + rtol * abs(a)


def _kind(x) -> str:
    if isinstance(x, bool):
        return "bool"
    if isinstance(x, int):
        return "int"
    return type(x).__name__


def _is_fingerprint(path: tuple) -> bool:
    for pattern in FINGERPRINTS:
        if len(pattern) == len(path) and all(p in ("*", q) for p, q in zip(pattern, path, strict=True)):
            return True
    return False


def _text_floats(x) -> list[str] | None:
    """The texts of a B06 text-float value, or None if ``x`` isn't one."""
    if isinstance(x, dict) and len(x) == 1:
        if isinstance(x.get("float"), str):
            return [x["float"]]
        value = x.get("float[]")
        if isinstance(value, list) and all(isinstance(v, str) for v in value):
            return value
    return None


def _number(text: str, where: str) -> float:
    try:
        return float(text)
    except ValueError:
        raise Differ(f"{where}: {text!r} is not a float") from None


def compare_json(name: str, old, new, path: tuple = ()) -> None:
    where = f"{name} at {'/'.join(map(str, path[1:])) or '(top)'}"
    old_texts, new_texts = _text_floats(old), _text_floats(new)
    if old_texts is not None and new_texts is not None and list(old) == list(new):
        key = next(iter(old))
        if len(old_texts) != len(new_texts):
            raise Differ(f"{where}/{key}: length {len(old_texts)} != {len(new_texts)}")
        sharpe = bool(path) and path[-1] == SHARPE_KEY
        for i, (a, b) in enumerate(zip(old_texts, new_texts, strict=True)):
            spot = f"{where}/{key}/{i}" if key == "float[]" else f"{where}/{key}"
            x, y = _number(a, spot), _number(b, spot)
            if sharpe:
                same = _close(x, y, atol=SHARPE_ATOL, rtol=0.0)
            else:
                same = _close(x, y, atol=ATOL, rtol=RTOL)
            if not same:
                raise Differ(f"{spot}: {a!r} != {b!r} (beyond tolerance)")
        return
    if _kind(old) != _kind(new):
        raise Differ(f"{where}: type {_kind(old)} != {_kind(new)} ({old!r} vs {new!r})")
    if isinstance(old, dict):
        if list(old) != list(new):
            raise Differ(f"{where}: keys {list(old)} != {list(new)}")
        for key in old:
            compare_json(name, old[key], new[key], (*path, key))
    elif isinstance(old, list):
        if len(old) != len(new):
            raise Differ(f"{where}: length {len(old)} != {len(new)}")
        for i, (a, b) in enumerate(zip(old, new, strict=True)):
            compare_json(name, a, b, (*path, i))
    elif isinstance(old, float):
        if path and path[-1] == SHARPE_KEY:
            ok = _close(old, new, atol=SHARPE_ATOL, rtol=0.0)
        else:
            ok = _close(old, new, atol=ATOL, rtol=RTOL)
        if not ok:
            raise Differ(f"{where}: {old!r} != {new!r} (beyond tolerance)")
    elif old != new:
        if _is_fingerprint(path):
            print(f"note: {where}: recorded fingerprint differs ({old} vs {new}); not compared")
        else:
            raise Differ(f"{where}: {old!r} != {new!r}")


def compare_parquet(name: str, old_path: Path, new_path: Path) -> None:
    old, new = pd.read_parquet(old_path), pd.read_parquet(new_path)
    if list(old.columns) != list(new.columns):
        raise Differ(f"{name}: columns {list(old.columns)} != {list(new.columns)}")
    types_old, types_new = old.dtypes.astype(str).tolist(), new.dtypes.astype(str).tolist()
    if types_old != types_new:
        raise Differ(f"{name}: dtypes {types_old} != {types_new}")
    if len(old) != len(new):
        raise Differ(f"{name}: {len(old)} rows != {len(new)}")
    for column in old.columns:
        a, b = old[column], new[column]
        if pd.api.types.is_float_dtype(a):
            x, y = a.to_numpy(), b.to_numpy()
            both_nan = np.isnan(x) & np.isnan(y)
            ok = both_nan | (np.abs(x - y) <= ATOL + RTOL * np.abs(x))
            if not ok.all():
                row = int(np.argmin(ok))
                raise Differ(f"{name}: column {column} row {row}: {x[row]!r} != {y[row]!r} (beyond tolerance)")
        else:
            same = (a == b) | (a.isna() & b.isna())
            if not same.all():
                row = int(np.argmin(same.to_numpy()))
                raise Differ(f"{name}: column {column} row {row}: {a.iloc[row]!r} != {b.iloc[row]!r}")


def compare_trees(old_root: Path, new_root: Path) -> None:
    old_files, new_files = _files(old_root), _files(new_root)
    if old_files != new_files:
        raise Differ(
            f"files differ: only committed {sorted(old_files - new_files)}, "
            f"only re-dumped {sorted(new_files - old_files)}"
        )
    for name in sorted(old_files):
        a, b = old_root / name, new_root / name
        if name.endswith(".parquet"):
            compare_parquet(name, a, b)
        elif name.endswith(".json"):
            compare_json(name, json.loads(a.read_text()), json.loads(b.read_text()), (name,))
        elif a.read_bytes() != b.read_bytes():
            raise Differ(f"{name}: bytes differ")


def main(argv: list[str]) -> int:
    if len(argv) != 3 or not all(Path(p).is_dir() for p in argv[1:]):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        compare_trees(Path(argv[1]), Path(argv[2]))
    except Differ as exc:
        print(f"FAIL: {exc}")
        return 1
    print("OK: the re-dumped oracle matches the committed one by B19's parity rule")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

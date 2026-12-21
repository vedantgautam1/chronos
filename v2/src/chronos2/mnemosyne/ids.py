"""Ids come from content (B10).

Every id is B01's ``content_hash`` of a dict, so the same inputs give the same
id in any process, and a changed input gives a different one:

* ``hypothesis_id = content_hash({statement, prediction, strategy_class, grid})``
  -- rewording a hypothesis makes a new one, with its own N;
* ``code_coordinate = {git_commit, lock_hash, engine}`` -- the committed code a
  result came from (the data footprint is B11's);
* ``version_id = content_hash({strategy_class, params, code_coordinate})``;
* ``trial_key = content_hash({strategy_class, kind, params, dataset_hash,
  window, cost_config_hash, seed, code_coordinate})`` -- the try itself,
  whoever filed it;
* ``trial_id = content_hash({hypothesis_id, trial_key})``.

A trial's free-text note is in none of them.

Only the real ``code_coordinate()`` is strict about uncommitted code; tests and
callers that need a coordinate without a clean checkout pass one explicitly.
"""

from __future__ import annotations

import hashlib
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from chronos2.core.canonical import content_hash

KINDS = ("SEARCH", "VERIFICATION")
COORDINATE_KEYS = frozenset({"git_commit", "lock_hash", "engine"})
ENGINE = "none"  # no backtest engine yet (B10 spec)
V2_DIR = Path(__file__).resolve().parents[3]  # src/chronos2/mnemosyne/ids.py -> v2/


class UncommittedCode(RuntimeError):
    """``code_coordinate()`` refused: there are uncommitted changes under v2/src/."""


# ------------------------------------------------------------ checks


def _text(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _params(params: Any) -> dict:
    if not isinstance(params, dict):
        raise TypeError("params must be a dict of named values")
    return params


def _grid(grid: Any) -> dict | None:
    """``None``, or ``{axis: [values]}`` as structured data (never a string)."""
    if grid is None:
        return None
    if not isinstance(grid, dict) or not grid:
        raise ValueError("grid must be None or a non-empty {axis: [values]} dict")
    for axis, values in grid.items():
        if not isinstance(axis, str) or not axis:
            raise ValueError("grid axes must be non-empty strings")
        if not isinstance(values, (list, tuple)) or not values:
            raise ValueError(f"grid axis {axis!r} must be a non-empty list of values")
    return grid


def check_kind(kind: Any) -> str:
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}, got {kind!r}")
    return kind


def check_coordinate(coordinate: Any) -> dict:
    if not isinstance(coordinate, dict) or set(coordinate) != COORDINATE_KEYS:
        raise ValueError(
            "code_coordinate must be a dict with exactly the keys "
            "git_commit, lock_hash and engine"
        )
    for key in sorted(COORDINATE_KEYS):
        _text(f"code_coordinate[{key!r}]", coordinate[key])
    return coordinate


def check_window(window: Any) -> tuple[datetime, datetime]:
    """A half-open ``[start, end)`` of two tz-aware UTC datetimes, start < end."""
    if not isinstance(window, (list, tuple)) or len(window) != 2:
        raise ValueError("window must be a (start, end) pair")
    start, end = window
    for edge in (start, end):
        if not isinstance(edge, datetime) or edge.tzinfo is None:
            raise ValueError("window edges must be tz-aware datetimes")
        if edge.utcoffset() != timedelta(0):
            raise ValueError("window edges must be in UTC")
    if not start < end:
        raise ValueError("window start must be before its end")
    return start, end


def _seed(seed: Any) -> int:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an int")
    return seed


# ------------------------------------------------------------ the ids


def hypothesis_id(*, statement: str, prediction: str, strategy_class: str, grid: Any) -> str:
    return content_hash(
        {
            "statement": _text("statement", statement),
            "prediction": _text("prediction", prediction),
            "strategy_class": _text("strategy_class", strategy_class),
            "grid": _grid(grid),
        }
    )


def version_id(*, strategy_class: str, params: dict, code_coordinate: dict) -> str:
    return content_hash(
        {
            "strategy_class": _text("strategy_class", strategy_class),
            "params": _params(params),
            "code_coordinate": check_coordinate(code_coordinate),
        }
    )


def trial_key(
    *,
    strategy_class: str,
    kind: str,
    params: dict,
    dataset_hash: str,
    window: tuple[datetime, datetime],
    cost_config_hash: str,
    seed: int,
    code_coordinate: dict,
) -> str:
    """The try itself. ``kind`` has no default: leaving it out is a TypeError."""
    return content_hash(
        {
            "strategy_class": _text("strategy_class", strategy_class),
            "kind": check_kind(kind),
            "params": _params(params),
            "dataset_hash": _text("dataset_hash", dataset_hash),
            "window": list(check_window(window)),
            "cost_config_hash": _text("cost_config_hash", cost_config_hash),
            "seed": _seed(seed),
            "code_coordinate": check_coordinate(code_coordinate),
        }
    )


def trial_id(*, hypothesis_id: str, trial_key: str) -> str:
    return content_hash(
        {
            "hypothesis_id": _text("hypothesis_id", hypothesis_id),
            "trial_key": _text("trial_key", trial_key),
        }
    )


# ------------------------------------------------------------ code coordinate


def _git(v2_dir: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=v2_dir, capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed in {v2_dir}: {(done.stderr or done.stdout).strip()}"
        )
    return done.stdout.strip()


def code_coordinate(v2_dir: Path | str | None = None) -> dict[str, str]:
    """``{git_commit, lock_hash, engine}`` of the committed code in ``v2_dir``
    (default: this source checkout's ``v2/``).

    Raises ``UncommittedCode`` if anything under ``v2/src/`` is changed, staged
    or untracked: a result must be tied to committed code.
    """
    v2 = Path(v2_dir) if v2_dir is not None else V2_DIR
    dirty = _git(v2, "status", "--porcelain", "--untracked-files=all", "--", "src")
    if dirty:
        raise UncommittedCode(
            "uncommitted changes under v2/src/; commit them before recording a result:\n"
            + dirty
        )
    return {
        "git_commit": _git(v2, "rev-parse", "HEAD"),
        "lock_hash": hashlib.sha256((v2 / "uv.lock").read_bytes()).hexdigest(),
        "engine": ENGINE,
    }

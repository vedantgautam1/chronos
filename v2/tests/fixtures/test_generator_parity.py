"""B19: the synthetic world generator -- v1 parity, determinism, quarantine.

The known answers come from v1 itself. ``v2/tools/v1_oracle/dump_generator.py``
ran v1's generator in the v1 environment on the argument sets in
``oracle_generator_cases.py`` (the five touchstone frames and five small
extras) and wrote, for each, v1's frame itself (one Parquet file per case
under ``v2/tests/known_answers/v1_oracle/generator/``), and to
``generator.json`` v1's ``snapshot_hash`` of the frame and v1's realised
annual Sharpe.

Parity (B19 spec, amended 14 Dec): the floats in a generated frame can differ
in the last bit between machines and numpy builds (``np.exp``, ``np.log``), so
v2's frame must match v1's **exactly** on everything that is not a float
(column names and order, dtypes, row count, ``open_time``, ``is_final``) and
**within rtol=1e-12, atol=1e-12** on the float columns; the realised Sharpe
within 1e-12 absolute, NaN equal to NaN. ``snapshot_hash`` is recorded in the
oracle as a fingerprint and is not asserted across machines.
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import chronos2.fixtures.generator as generator_module
from chronos2.fixtures.generator import (
    GENERATOR_VERSION,
    generate_frame,
    generate_regime_frame,
    provenance,
    realized_annualized_sharpe,
)
from chronos2.oceanus.schema import Timeframe, validate_frame_shape
from chronos2.oceanus.store import snapshot_hash

V2 = Path(__file__).resolve().parents[2]
ORACLE_DIR = V2 / "tools" / "v1_oracle"
ORACLE_PATH = V2 / "tests" / "known_answers" / "v1_oracle" / "generator.json"
FRAMES_DIR = ORACLE_PATH.parent / "generator"

FLOAT_COLUMNS = ("open", "high", "low", "close", "volume")
EXACT_COLUMNS = ("open_time", "is_final")
RTOL = ATOL = 1e-12
SHARPE_ATOL = 1e-12


def _load_cases_module():
    spec = importlib.util.spec_from_file_location(
        "oracle_generator_cases", ORACLE_DIR / "oracle_generator_cases.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CASES_MODULE = _load_cases_module()
CASES = CASES_MODULE.CASES
NAMES = [case["name"] for case in CASES]
GENERATE = {"frame": generate_frame, "regime": generate_regime_frame}


def _oracle() -> dict:
    return json.loads(ORACLE_PATH.read_text())


def _by_name() -> dict:
    return {entry["name"]: entry for entry in _oracle()["cases"]}


def _generate(case: dict):
    kwargs = CASES_MODULE.build_kwargs(case, Timeframe)
    return GENERATE[case["kind"]](**kwargs)


# ------------------------------------------------------------------ the oracle


def test_oracle_covers_the_five_touchstone_frames_and_five_extras():
    entries = _oracle()["cases"]
    assert [entry["name"] for entry in entries] == NAMES
    touchstones = [c for c in CASES if c["group"] == "touchstone"]
    extras = [c for c in CASES if c["group"] == "extra"]
    assert [c["name"] for c in touchstones] == ["T-a1", "T-a2", "T-b", "T-c", "T-d"]
    assert sorted(c["kwargs"]["seed"] for c in touchstones) == sorted(
        (314, 271, 20260202, 20260303, 20260404)
    )
    assert len(extras) == 5
    # The oracle recorded the arguments it ran; they are the ones v2 runs here.
    for entry, case in zip(entries, CASES, strict=True):
        assert entry["kind"] == case["kind"]
        assert entry["kwargs"] == case["kwargs"]


def test_touchstone_windows_are_v1s():
    by = {c["name"]: c["kwargs"] for c in CASES}
    # 2019-12-11 -> 2023-01-22 (3 years + 3 weeks each side), hourly
    assert by["T-a1"]["n_bars"] == by["T-a2"]["n_bars"] == (1096 + 42) * 24
    assert by["T-a1"]["start"] == "2019-12-11T00:00:00+00:00"
    # 2019-12-11 -> 2022-01-22 (2 years + 3 weeks each side)
    assert by["T-b"]["n_bars"] == by["T-d"]["n_bars"] == (731 + 42) * 24
    assert by["T-c"]["n_bars"] == 31 * 24
    assert by["T-c"]["start"] == "2020-01-01T00:00:00+00:00"


def _v1_frame(name: str) -> pd.DataFrame:
    return pd.read_parquet(FRAMES_DIR / f"{name}.parquet")


def test_oracle_has_one_frame_per_case_and_records_each_hash():
    assert sorted(p.stem for p in FRAMES_DIR.glob("*.parquet")) == sorted(NAMES)
    for name, entry in _by_name().items():
        v1 = _v1_frame(name)
        assert len(v1) == entry["n_bars"]
        # The recorded fingerprint belongs to the recorded frame (same machine,
        # same file): a check on the oracle itself, not on v2.
        assert snapshot_hash(v1) == entry["hash"]


@pytest.mark.parametrize("name", NAMES)
def test_v2_frame_matches_v1s_frame(name):
    case = CASES[NAMES.index(name)]
    v1 = _v1_frame(name)
    v2 = _generate(case)
    validate_frame_shape(v2)
    assert len(v2) == case["kwargs"]["n_bars"]
    # Not floats: exact.
    assert list(v2.columns) == list(v1.columns)
    assert dict(v2.dtypes.astype(str)) == dict(v1.dtypes.astype(str))
    assert len(v2) == len(v1)
    for column in EXACT_COLUMNS:
        assert v2[column].equals(v1[column]), column
    # Floats: within rtol=1e-12, atol=1e-12, element by element.
    for column in FLOAT_COLUMNS:
        np.testing.assert_allclose(
            v2[column].to_numpy(), v1[column].to_numpy(), rtol=RTOL, atol=ATOL,
            equal_nan=True, err_msg=column,
        )


@pytest.mark.parametrize("name", NAMES)
def test_v2_realized_sharpe_matches_v1s(name):
    case = CASES[NAMES.index(name)]
    expected = _by_name()[name]["realized_sharpe"]
    got = realized_annualized_sharpe(_generate(case))
    # v1 itself returns NaN for a two-bar frame (one return, so ddof=1 has no
    # spread to measure), and v2 must return the same.
    if np.isnan(expected):
        assert np.isnan(got)
    else:
        assert abs(got - expected) <= SHARPE_ATOL


# ------------------------------------------------------------- determinism


def test_same_seed_same_hash_different_seed_different_hash():
    def frame(seed):
        return snapshot_hash(generate_frame(target_sharpe=0.5, n_bars=1000, seed=seed))

    def regime(seed):
        return snapshot_hash(
            generate_regime_frame(
                bull_sharpe=3.0, bear_sharpe=-3.0, half_life_days=2, n_bars=1000, seed=seed
            )
        )

    for make in (frame, regime):
        assert make(11) == make(11)
        assert make(11) != make(12)


# ------------------------------------------------------------------ stamps


def test_version_and_provenance_stamp():
    assert GENERATOR_VERSION == "v1"
    assert provenance() == "synthetic:v1@7c0b19aa"


# --------------------------------------------------------------- quarantine


def _files_under(root: Path) -> set[str]:
    found = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".pytest_cache")]
        for name in filenames:
            found.add(os.path.relpath(os.path.join(dirpath, name), root))
    return found


def test_generate_creates_no_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    before_cwd = _files_under(tmp_path)
    before_v2 = _files_under(V2)
    generate_frame(target_sharpe=1.0, n_bars=200, seed=3)
    generate_regime_frame(
        bull_sharpe=2.0, bear_sharpe=-2.0, half_life_days=1, n_bars=200, seed=3
    )
    assert _files_under(tmp_path) == before_cwd == set()
    assert _files_under(V2) == before_v2


def test_generator_has_no_way_to_write_a_data_root():
    source = inspect.getsource(generator_module)
    for banned in ("open(", "to_parquet", "to_csv", "write_", "store_bars", "oceanus.store",
                   "Path", "root"):
        assert banned not in source, f"generator.py mentions {banned!r}"

"""B19: the synthetic world generator -- v1 parity, determinism, quarantine.

The known answers come from v1 itself. ``v2/tools/v1_oracle/dump_generator.py``
ran v1's generator in the v1 environment on the argument sets in
``oracle_generator_cases.py`` (the five touchstone frames and five small
extras) and wrote, for each, v1's ``snapshot_hash`` of the frame and v1's
realised annual Sharpe to ``v2/tests/known_answers/v1_oracle/generator.json``.
These tests run v2's port on the same arguments and require both to be
identical: same frame, byte for byte, so the same touchstones.
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import os
from pathlib import Path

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


@pytest.mark.parametrize("name", NAMES)
def test_v2_frame_has_v1s_snapshot_hash(name):
    case = CASES[NAMES.index(name)]
    expected = _by_name()[name]
    frame = _generate(case)
    validate_frame_shape(frame)
    assert len(frame) == case["kwargs"]["n_bars"]
    assert snapshot_hash(frame) == expected["hash"]


@pytest.mark.parametrize("name", NAMES)
def test_v2_realized_sharpe_equals_v1s(name):
    case = CASES[NAMES.index(name)]
    expected = _by_name()[name]
    # Compared by repr, which is exact for every float and also equates NaN with
    # NaN: v1 itself returns NaN for a two-bar frame (one return, so ddof=1 has
    # no spread to measure), and v2 must return the same.
    assert repr(realized_annualized_sharpe(_generate(case))) == repr(expected["realized_sharpe"])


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

"""B20: the touchstones as pre-registered fixtures -- schema, files, manifest.

Nothing here runs a strategy. The expected values in ``EXPECTED`` are typed
from the B20 spec's table (themselves copied from v1's ``touchstones.py``),
before the YAML files existed, so a file cannot quietly drift to match itself.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

import chronos2.fixtures as fixtures_package
from chronos2.fixtures.touchstone_schema import (
    TOUCHSTONE_IDS,
    TouchstoneSchemaError,
    validate_touchstone,
)

ORACLE_CASES = Path(__file__).resolve().parents[2] / "tools" / "v1_oracle" / "oracle_generator_cases.py"


def _load_cases_module():
    spec = importlib.util.spec_from_file_location("oracle_generator_cases", ORACLE_CASES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_CASES_MODULE = _load_cases_module()
CASES, build_kwargs = _CASES_MODULE.CASES, _CASES_MODULE.build_kwargs

FOLDER =Path(fixtures_package.__file__).resolve().parent / "touchstones"

EXPECTED = {
    "T-a1": {
        "generator": "generate_regime_frame",
        "seed": 314,
        "strategy": {
            "class": "MACrossover",
            "parameters": {"fast": 270, "slow": 1080, "fraction": "0.95"},
        },
        "run_window": ("2020-01-01T00:00:00+00:00", "2023-01-01T00:00:00+00:00"),
        "verdict": "PASS",
    },
    "T-a2": {
        "generator": "generate_regime_frame",
        "seed": 271,
        "strategy": {
            "class": "MACrossover",
            "parameters": {"fast": 72, "slow": 288, "fraction": "0.95"},
        },
        "run_window": ("2020-01-01T00:00:00+00:00", "2023-01-01T00:00:00+00:00"),
        "verdict": "PASS",
    },
    "T-b": {
        "generator": "generate_frame",
        "seed": 20260202,
        "strategy": {
            "class": "MACrossover",
            "parameters": {"fast": 40, "slow": 120, "fraction": "0.95"},
        },
        "run_window": ("2020-01-01T00:00:00+00:00", "2022-01-01T00:00:00+00:00"),
        "verdict": "FAIL",
    },
    "T-c": {
        "generator": "generate_frame",
        "seed": 20260303,
        "strategy": {
            "class": "MACrossover",
            "parameters": {"fast": 20, "slow": 50, "fraction": "0.95"},
            "deliberate_same_bar_fill_leak": True,
        },
        "run_window": ("2020-01-01T00:00:00+00:00", "2020-02-01T00:00:00+00:00"),
        "verdict": "CAUGHT_BEFORE_EDGE_CHECK",
    },
    "T-d": {
        "generator": "generate_frame",
        "seed": 20260404,
        "strategy": {
            "class": "RandomEntries",
            "parameters": {
                "strategy_seed": 4040,
                "n_entries": 45,
                "hold_hours": [24, 48, 72],
                "fraction": "0.95",
            },
        },
        "run_window": ("2020-01-01T00:00:00+00:00", "2022-01-01T00:00:00+00:00"),
        "verdict": "FAIL",
    },
}

ALL_IDS = ("T-a1", "T-a2", "T-b", "T-c", "T-d", "T-e")


def _load(touchstone_id: str) -> dict:
    return yaml.safe_load((FOLDER / f"{touchstone_id}.yaml").read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ------------------------------------------------------------------ the files


def test_the_six_ids_are_the_six_files():
    assert TOUCHSTONE_IDS == ALL_IDS
    assert sorted(p.name for p in FOLDER.glob("*.yaml")) == [f"{i}.yaml" for i in ALL_IDS]


@pytest.mark.parametrize("touchstone_id", ALL_IDS)
def test_every_yaml_validates(touchstone_id):
    doc = _load(touchstone_id)
    assert doc["id"] == touchstone_id
    validate_touchstone(doc)


@pytest.mark.parametrize("touchstone_id", sorted(EXPECTED))
def test_values_are_the_v1_constants(touchstone_id):
    want, doc = EXPECTED[touchstone_id], _load(touchstone_id)
    assert doc["world"]["generator"] == want["generator"]
    assert doc["world"]["seed"] == want["seed"]
    assert doc["strategy"] == want["strategy"]
    assert (doc["run_window"]["start"], doc["run_window"]["end"]) == want["run_window"]
    assert doc["v2_expectation"]["verdict"] == want["verdict"]


@pytest.mark.parametrize("touchstone_id", sorted(EXPECTED))
def test_world_is_one_of_b19s_oracle_cases(touchstone_id):
    """The frames are already proven identical to v1's: only an oracle case
    may be named, with exactly its arguments."""
    case = next(c for c in CASES if c["name"] == touchstone_id)
    doc = _load(touchstone_id)
    assert doc["world"]["arguments"] == case["kwargs"]
    generator = {"regime": "generate_regime_frame", "frame": "generate_frame"}[case["kind"]]
    assert doc["world"]["generator"] == generator
    # the frame window is the oracle's start plus n_bars hourly bars, half-open
    kwargs = build_kwargs(case, lambda value: value)
    start = kwargs["start"]
    end = start + timedelta(hours=kwargs["n_bars"])
    window = doc["world"]["frame_window"]
    assert datetime.fromisoformat(window["start"]) == start
    assert datetime.fromisoformat(window["end"]) == end
    assert start.tzinfo is not None and start.utcoffset() == timedelta(0)


def test_run_windows_sit_inside_the_frame_window():
    for touchstone_id in EXPECTED:
        doc = _load(touchstone_id)
        frame, run = doc["world"]["frame_window"], doc["run_window"]
        assert datetime.fromisoformat(frame["start"]) <= datetime.fromisoformat(run["start"])
        assert datetime.fromisoformat(run["end"]) <= datetime.fromisoformat(frame["end"])


def test_t_b_records_the_grid_and_the_pinned_winner():
    search = _load("T-b")["search"]
    assert search["grid"]["fast"] == [10, 20, 30, 40]
    assert search["grid"]["slow"] == [80, 120]
    assert len(search["cells"]) == 8
    assert search["honest_n"] == 8
    assert search["pinned_winner"] == {"fast": 40, "slow": 120}
    assert {(c["fast"], c["slow"]) for c in search["cells"]} == {
        (f, s) for f in (10, 20, 30, 40) for s in (80, 120)
    }


@pytest.mark.parametrize("touchstone_id", ["T-a1", "T-a2", "T-c", "T-d"])
def test_only_t_b_has_a_search(touchstone_id):
    assert _load(touchstone_id).get("search") is None


def test_expectations_as_pre_registered():
    a1, a2 = _load("T-a1")["v2_expectation"], _load("T-a2")["v2_expectation"]
    assert a1["verdict"] == "PASS" and a1["must_pass"]
    assert a2["verdict"] == "PASS" and a2["must_pass"]
    assert "drawdown budget" in a2["rationale"]
    b = _load("T-b")["v2_expectation"]
    assert b["verdict"] == "FAIL" and b["must_fail_at"]
    assert "N = 8" in b["rationale"]
    c = _load("T-c")["v2_expectation"]
    assert c["verdict"] == "CAUGHT_BEFORE_EDGE_CHECK"
    assert "B44" in c["rationale"] and "never reaches the edge check" in c["rationale"]
    d = _load("T-d")["v2_expectation"]
    assert d["verdict"] == "FAIL" and d["must_fail_at"]
    assert "top 5%" in d["rationale"]
    assert "halt" in d["rationale"] and "never a reason to pick another seed" in d["rationale"]
    e = _load("T-e")["v2_expectation"]
    assert e["verdict"] == "NUMBERS_REPRODUCED"


def test_t_a1_rationale_says_which_why_and_what_would_be_a_finding():
    a1 = _load("T-a1")["v2_expectation"]
    text = a1["rationale"]
    assert a1["verdict"] == "PASS"
    assert sorted(a1["expected_warnings"]) == ["breadth", "subperiod"]
    for needle in ("finding", "no backtest", "breadth", "subperiod"):
        assert needle in text


def test_every_yaml_names_its_v1_source_and_pin_date():
    for touchstone_id in ALL_IDS:
        doc = _load(touchstone_id)
        assert doc["source"], touchstone_id
        assert doc["pinned_on"], touchstone_id
        assert doc["v1_outcome"], touchstone_id


# ------------------------------------------------------------------ the schema


def _good() -> dict:
    return copy.deepcopy(_load("T-b"))


def test_schema_rejects_an_empty_rationale():
    doc = _good()
    doc["v2_expectation"]["rationale"] = ""
    with pytest.raises(TouchstoneSchemaError, match="rationale"):
        validate_touchstone(doc)


def test_schema_rejects_a_blank_rationale():
    doc = _good()
    doc["v2_expectation"]["rationale"] = "   \n"
    with pytest.raises(TouchstoneSchemaError, match="rationale"):
        validate_touchstone(doc)


def test_schema_rejects_a_missing_rationale():
    doc = _good()
    del doc["v2_expectation"]["rationale"]
    with pytest.raises(TouchstoneSchemaError, match="rationale"):
        validate_touchstone(doc)


def test_schema_rejects_an_unknown_verdict():
    doc = _good()
    doc["v2_expectation"]["verdict"] = "MAYBE"
    with pytest.raises(TouchstoneSchemaError, match="verdict"):
        validate_touchstone(doc)


def test_schema_rejects_a_fail_without_must_fail_at():
    doc = _good()
    doc["v2_expectation"]["must_fail_at"] = []
    with pytest.raises(TouchstoneSchemaError, match="must_fail_at"):
        validate_touchstone(doc)


def test_schema_rejects_a_pass_without_must_pass():
    doc = copy.deepcopy(_load("T-a2"))
    doc["v2_expectation"]["must_pass"] = []
    with pytest.raises(TouchstoneSchemaError, match="must_pass"):
        validate_touchstone(doc)


def test_schema_rejects_an_unknown_key():
    doc = _good()
    doc["tuned"] = True
    with pytest.raises(TouchstoneSchemaError, match="tuned"):
        validate_touchstone(doc)


def test_schema_rejects_a_missing_field():
    doc = _good()
    del doc["pinned_on"]
    with pytest.raises(TouchstoneSchemaError, match="pinned_on"):
        validate_touchstone(doc)


def test_schema_rejects_a_seed_that_disagrees_with_its_arguments():
    doc = _good()
    doc["world"]["seed"] = doc["world"]["seed"] + 1
    with pytest.raises(TouchstoneSchemaError, match="seed"):
        validate_touchstone(doc)


@pytest.mark.parametrize("bad", ["2020-01-01", "2020-01-01T00:00:00", "2020-01-01T00:00:00+02:00"])
def test_schema_rejects_a_bare_naive_or_non_utc_timestamp(bad):
    doc = _good()
    doc["run_window"]["start"] = bad
    with pytest.raises(TouchstoneSchemaError, match="run_window"):
        validate_touchstone(doc)


def test_schema_rejects_an_empty_run_window():
    doc = _good()
    doc["run_window"]["end"] = doc["run_window"]["start"]
    with pytest.raises(TouchstoneSchemaError, match="run_window"):
        validate_touchstone(doc)


def test_schema_rejects_a_run_window_outside_its_frame():
    doc = _good()
    doc["run_window"]["end"] = "2030-01-01T00:00:00+00:00"
    with pytest.raises(TouchstoneSchemaError, match="run_window"):
        validate_touchstone(doc)


def test_schema_rejects_an_unknown_id():
    doc = _good()
    doc["id"] = "T-z"
    with pytest.raises(TouchstoneSchemaError, match="id"):
        validate_touchstone(doc)


def test_schema_rejects_a_search_on_a_world_that_is_not_t_b():
    doc = copy.deepcopy(_load("T-d"))
    doc["search"] = _load("T-b")["search"]
    with pytest.raises(TouchstoneSchemaError, match="search"):
        validate_touchstone(doc)


def test_schema_rejects_a_search_whose_winner_is_not_a_cell():
    doc = _good()
    doc["search"]["pinned_winner"] = {"fast": 99, "slow": 120}
    with pytest.raises(TouchstoneSchemaError, match="pinned_winner"):
        validate_touchstone(doc)


# ------------------------------------------------------- the manifest and copy


def test_manifest_matches_the_folder():
    manifest = json.loads((FOLDER / "MANIFEST.json").read_text(encoding="utf-8"))
    on_disk = {p.name: _sha(p) for p in FOLDER.iterdir() if p.is_file() and p.name != "MANIFEST.json"}
    assert manifest["algorithm"] == "sha256"
    assert manifest["files"] == on_disk
    assert set(on_disk) == {f"{i}.yaml" for i in ALL_IDS} | {"te_laundering_winner.json"}


def test_manifest_detects_an_edit():
    """The check has teeth: a one-byte change to a copy no longer matches."""
    manifest = json.loads((FOLDER / "MANIFEST.json").read_text(encoding="utf-8"))
    original = (FOLDER / "T-b.yaml").read_bytes()
    changed = hashlib.sha256(original + b" ").hexdigest()
    assert changed != manifest["files"]["T-b.yaml"]


def test_the_copied_fixture_is_v1s_byte_for_byte():
    fixture = FOLDER / "te_laundering_winner.json"
    assert _sha(fixture) == "43472f4e3aff694473d5730bccfd285eb1a03736a3258acd2cfa5d834b759518"
    assert fixture.stat().st_size == 61343


def test_t_e_yaml_records_the_fixture_hash():
    doc = _load("T-e")
    assert doc["returns_file"]["name"] == "te_laundering_winner.json"
    assert doc["returns_file"]["sha256"] == (
        "43472f4e3aff694473d5730bccfd285eb1a03736a3258acd2cfa5d834b759518"
    )
    assert doc["world"] is None and doc["strategy"] is None


def test_timestamps_in_the_files_are_utc():
    for touchstone_id in ALL_IDS[:5]:
        doc = _load(touchstone_id)
        for value in (doc["run_window"]["start"], doc["run_window"]["end"]):
            assert datetime.fromisoformat(value).utcoffset() == UTC.utcoffset(None)

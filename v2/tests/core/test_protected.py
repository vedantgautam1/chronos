"""B11 known answers: the protected validation values, read at run time.

``load_validation().seal`` is BTC and ETH at 2026-04-01T00:00:00Z; the hash is
stable across runs (and is the file's own SHA-256); an unknown key raises. The
loader reads the file without a YAML library (PyYAML is a dev-only dependency),
so it is cross-checked here against ``yaml.safe_load`` on the real file.
"""

from __future__ import annotations

import dataclasses
import hashlib
import subprocess
import sys
from datetime import UTC, datetime

import pytest
import yaml

from chronos2.core.protected import (
    VALIDATION_FILE,
    ProtectedValuesError,
    load_validation,
)

SEALED = datetime(2026, 4, 1, tzinfo=UTC)


def test_seal_dates_are_read_from_the_protected_file():
    assert load_validation().seal == {"BTC": SEALED, "ETH": SEALED}


def test_the_hash_is_stable_across_runs_and_is_the_files_sha256():
    first = load_validation().sha256
    assert load_validation().sha256 == first
    assert first == hashlib.sha256(VALIDATION_FILE.read_bytes()).hexdigest()
    script = "from chronos2.core.protected import load_validation as v; print(v().sha256)"
    other_process = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert other_process == first


def test_an_unknown_key_raises(tmp_path):
    planted = tmp_path / "validation.yaml"
    planted.write_text(VALIDATION_FILE.read_text() + "\nmax_leverage: 3\n")
    with pytest.raises(ProtectedValuesError, match="max_leverage"):
        load_validation(planted)


@pytest.mark.parametrize(
    "edit",
    [
        ("sealed_confirm_min_trades: 200\n", ""),  # a missing key
        ('BTC: "2026-04-01T00:00:00Z"', 'BTC: "2026-04-01"'),  # a bare date
        ("fragmentation_window_days: 90", "fragmentation_window_days: 90.0"),  # wrong type
        ("fragmentation_window_days: 90", "fragmentation_window_days: 90\nseal: {}"),  # twice
    ],
)
def test_a_malformed_file_raises(tmp_path, edit):
    old, new = edit
    text = VALIDATION_FILE.read_text()
    assert old in text
    planted = tmp_path / "validation.yaml"
    planted.write_text(text.replace(old, new))
    with pytest.raises(ProtectedValuesError):
        load_validation(planted)


def test_every_value_matches_a_real_yaml_parser():
    raw = yaml.safe_load(VALIDATION_FILE.read_text())
    loaded = load_validation()
    assert {k: v.isoformat().replace("+00:00", "Z") for k, v in loaded.seal.items()} == {
        k: v for k, v in raw["seal"].items()
    }
    for key in set(raw) - {"seal"}:
        value = getattr(loaded, key)
        assert value == raw[key], key
        if not isinstance(raw[key], dict):
            assert type(value) is type(raw[key]), key


def test_the_object_is_frozen():
    loaded = load_validation()
    with pytest.raises(dataclasses.FrozenInstanceError):
        loaded.sealed_confirm_min_trades = 1
    with pytest.raises(TypeError):
        loaded.seal["BTC"] = datetime(2027, 1, 1, tzinfo=UTC)

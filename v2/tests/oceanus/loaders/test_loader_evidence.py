"""B15: a loader may say ``VERIFIED_AGAINST_REAL_FILE = True`` only with its evidence file.

The evidence is ``tests/oceanus/loaders/evidence/<loader>.json``: the real
file's name, SHA-256, row count, first and last timestamp, who checked and
when. The rule is tested twice: on the two real loaders, and on the checking
function itself with the flag forced true, so the rule is seen to fail.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chronos2.oceanus.loaders import bitstamp_minute, kraken_ohlcvt

EVIDENCE = Path(__file__).parent / "evidence"
REQUIRED = ("file_name", "sha256", "row_count", "first_timestamp", "last_timestamp", "checked_by", "checked_at")
LOADERS = {"kraken_ohlcvt": kraken_ohlcvt, "bitstamp_minute": bitstamp_minute}


def evidence_problem(flag: bool, folder: Path, loader: str) -> str | None:
    """Why ``flag`` is not allowed to be true, or None if it is allowed."""
    if flag is not True:
        return None if flag is False else f"{loader}: the flag must be exactly True or False"
    path = folder / f"{loader}.json"
    if not path.is_file():
        return f"{loader}: flag is True but {path.name} is missing"
    found = json.loads(path.read_text())
    missing = [name for name in REQUIRED if not found.get(name)]
    return f"{loader}: evidence lacks {missing}" if missing else None


@pytest.mark.parametrize("name", sorted(LOADERS))
def test_each_loaders_flag_is_backed_by_evidence(name):
    flag = LOADERS[name].VERIFIED_AGAINST_REAL_FILE
    assert evidence_problem(flag, EVIDENCE, name) is None


def test_a_true_flag_without_its_evidence_file_fails(tmp_path):
    assert evidence_problem(True, tmp_path, "kraken_ohlcvt") == (
        "kraken_ohlcvt: flag is True but kraken_ohlcvt.json is missing"
    )


def test_a_true_flag_with_an_incomplete_evidence_file_fails(tmp_path):
    (tmp_path / "kraken_ohlcvt.json").write_text(json.dumps({"file_name": "x.csv", "sha256": "ab"}))
    problem = evidence_problem(True, tmp_path, "kraken_ohlcvt")
    assert problem is not None and "row_count" in problem and "checked_by" in problem


def test_a_true_flag_with_complete_evidence_is_allowed(tmp_path):
    (tmp_path / "kraken_ohlcvt.json").write_text(json.dumps(dict.fromkeys(REQUIRED, "x")))
    assert evidence_problem(True, tmp_path, "kraken_ohlcvt") is None


def test_both_flags_are_false_until_a_real_file_is_checked():
    assert [m.VERIFIED_AGAINST_REAL_FILE for m in LOADERS.values()] == [False, False]

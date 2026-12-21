"""B10 known answers: ids come from content, and the code coordinate.

- same inputs -> same id across two processes;
- one param changed -> different trial_key and trial_id;
- only the note changed -> same trial_key and trial_id (tested against the
  store in test_ontology.py, where the note exists);
- a hypothesis reworded -> different hypothesis_id and trial_ids, same trial_keys;
- lock_hash changed -> different version_id;
- the same try under two hypotheses -> same trial_key, different trial_id;
- code_coordinate(): lock_hash is sha256sum of uv.lock, git_commit is
  git rev-parse HEAD, and uncommitted changes under v2/src/ raise.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from ontology_cases import FAKE_COORDINATE, HYPOTHESIS, trial_inputs

from chronos2.mnemosyne.ids import (
    UncommittedCode,
    code_coordinate,
    hypothesis_id,
    trial_id,
    trial_key,
    version_id,
)

V2 = Path(__file__).resolve().parents[2]
REPO = V2.parent


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=b10", "-c", "user.email=b10@example.invalid", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _ids() -> dict[str, str]:
    h = hypothesis_id(**HYPOTHESIS)
    k = trial_key(**trial_inputs())
    return {
        "hypothesis_id": h,
        "trial_key": k,
        "trial_id": trial_id(hypothesis_id=h, trial_key=k),
        "version_id": version_id(
            strategy_class="x.Y", params={"a": 1, "b": 0.5}, code_coordinate=FAKE_COORDINATE
        ),
    }


def test_same_inputs_give_the_same_ids_across_two_processes():
    here = _ids()
    script = (
        "import json, sys\n"
        f"sys.path.insert(0, {str(Path(__file__).parent)!r})\n"
        "from test_ontology_ids import _ids\n"
        "print(json.dumps(_ids()))\n"
    )
    env = {**os.environ, "PYTHONHASHSEED": "12345"}
    done = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True, env=env
    )
    there = json.loads(done.stdout)
    assert there == here
    assert all(len(v) == 64 for v in here.values())


def test_changing_one_param_changes_trial_key_and_trial_id():
    h = hypothesis_id(**HYPOTHESIS)
    k1 = trial_key(**trial_inputs(params={"fast": 5, "slow": 60}))
    k2 = trial_key(**trial_inputs(params={"fast": 5, "slow": 65}))
    assert k1 != k2
    assert trial_id(hypothesis_id=h, trial_key=k1) != trial_id(hypothesis_id=h, trial_key=k2)


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "VERIFICATION"},
        {"strategy_class": "other.Strategy"},
        {"dataset_hash": "e" * 64},
        {"cost_config_hash": "f" * 64},
        {"seed": 8},
        {"code_coordinate": {**FAKE_COORDINATE, "git_commit": "1" * 40}},
    ],
)
def test_every_identity_input_is_in_the_trial_key(change):
    assert trial_key(**trial_inputs(**change)) != trial_key(**trial_inputs())


def test_the_window_is_in_the_trial_key():
    start, end = trial_inputs()["window"]
    shorter = (start, end.replace(month=6))
    assert trial_key(**trial_inputs(window=shorter)) != trial_key(**trial_inputs())


def test_a_reworded_hypothesis_has_its_own_id_but_the_same_trial_keys():
    h1 = hypothesis_id(**HYPOTHESIS)
    h2 = hypothesis_id(**{**HYPOTHESIS, "statement": HYPOTHESIS["statement"] + " "})
    assert h1 != h2
    k = trial_key(**trial_inputs())
    assert trial_key(**trial_inputs()) == k
    assert trial_id(hypothesis_id=h1, trial_key=k) != trial_id(hypothesis_id=h2, trial_key=k)


@pytest.mark.parametrize("field", ["prediction", "strategy_class"])
def test_every_hypothesis_field_is_in_its_id(field):
    changed = {**HYPOTHESIS, field: HYPOTHESIS[field] + "x"}
    assert hypothesis_id(**changed) != hypothesis_id(**HYPOTHESIS)


def test_the_grid_is_in_the_hypothesis_id():
    grid = {**HYPOTHESIS["grid"], "slow": HYPOTHESIS["grid"]["slow"][:-1]}
    assert hypothesis_id(**{**HYPOTHESIS, "grid": grid}) != hypothesis_id(**HYPOTHESIS)


def test_changing_lock_hash_changes_version_id():
    base = {"strategy_class": "x.Y", "params": {"a": 1}}
    v1 = version_id(**base, code_coordinate=FAKE_COORDINATE)
    v2 = version_id(**base, code_coordinate={**FAKE_COORDINATE, "lock_hash": "b" * 64})
    assert v1 != v2
    assert version_id(**base, code_coordinate=dict(FAKE_COORDINATE)) == v1


def test_the_same_try_under_two_hypotheses_same_key_different_id():
    h1 = hypothesis_id(**HYPOTHESIS)
    h2 = hypothesis_id(**{**HYPOTHESIS, "prediction": "Something else."})
    k = trial_key(**trial_inputs())
    assert trial_id(hypothesis_id=h1, trial_key=k) != trial_id(hypothesis_id=h2, trial_key=k)


def test_trial_key_requires_kind():
    inputs = trial_inputs()
    del inputs["kind"]
    with pytest.raises(TypeError):
        trial_key(**inputs)


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "SCREEN"},
        {"window": (trial_inputs()["window"][1], trial_inputs()["window"][0])},
        {"window": (trial_inputs()["window"][0].replace(tzinfo=None), trial_inputs()["window"][1])},
        {"code_coordinate": {"git_commit": "0" * 40, "lock_hash": "a" * 64}},
    ],
)
def test_trial_key_refuses_malformed_inputs(change):
    with pytest.raises(ValueError):
        trial_key(**trial_inputs(**change))


# ------------------------------------------------------------ code coordinate


def _sha256sum(path: Path) -> str:
    """What `sha256sum` prints, computed by the tool itself."""
    done = subprocess.run(["sha256sum", str(path)], capture_output=True, text=True, check=True)
    return done.stdout.split()[0]


@pytest.fixture
def scratch_repo(tmp_path):
    """A committed git repository with v2/uv.lock (a copy of the real one) and v2/src/."""
    v2 = tmp_path / "repo" / "v2"
    (v2 / "src" / "pkg").mkdir(parents=True)
    shutil.copyfile(V2 / "uv.lock", v2 / "uv.lock")
    (v2 / "src" / "pkg" / "mod.py").write_text("X = 1\n")
    (v2 / "README.md").write_text("scratch\n")
    repo = v2.parent
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "scratch")
    return v2


def test_code_coordinate_of_a_clean_tree(scratch_repo):
    coordinate = code_coordinate(scratch_repo)
    assert coordinate == {
        "git_commit": _git(scratch_repo.parent, "rev-parse", "HEAD"),
        "lock_hash": _sha256sum(scratch_repo / "uv.lock"),
        "engine": "none",
    }
    assert coordinate["lock_hash"] == hashlib.sha256((V2 / "uv.lock").read_bytes()).hexdigest()


def test_code_coordinate_raises_on_a_changed_file_under_src(scratch_repo):
    (scratch_repo / "src" / "pkg" / "mod.py").write_text("X = 2\n")
    with pytest.raises(UncommittedCode, match="v2/src"):
        code_coordinate(scratch_repo)


def test_code_coordinate_raises_on_a_new_file_under_src(scratch_repo):
    (scratch_repo / "src" / "pkg" / "new.py").write_text("Y = 1\n")
    with pytest.raises(UncommittedCode, match="v2/src"):
        code_coordinate(scratch_repo)


def test_code_coordinate_raises_on_a_staged_change_under_src(scratch_repo):
    (scratch_repo / "src" / "pkg" / "mod.py").write_text("X = 3\n")
    _git(scratch_repo.parent, "add", "-A")
    with pytest.raises(UncommittedCode, match="v2/src"):
        code_coordinate(scratch_repo)


def test_code_coordinate_ignores_changes_outside_src(scratch_repo):
    (scratch_repo / "README.md").write_text("changed\n")
    assert code_coordinate(scratch_repo)["git_commit"] == _git(
        scratch_repo.parent, "rev-parse", "HEAD"
    )


def test_code_coordinate_of_this_repository():
    """The default is this checkout's v2/. It is strict: if this working tree
    has uncommitted changes under v2/src/, it must raise; otherwise it must
    match `git rev-parse HEAD` and `sha256sum v2/uv.lock`."""
    dirty = _git(REPO, "status", "--porcelain", "--untracked-files=all", "--", "v2/src")
    if dirty:
        with pytest.raises(UncommittedCode):
            code_coordinate()
    else:
        assert code_coordinate() == {
            "git_commit": _git(REPO, "rev-parse", "HEAD"),
            "lock_hash": _sha256sum(V2 / "uv.lock"),
            "engine": "none",
        }

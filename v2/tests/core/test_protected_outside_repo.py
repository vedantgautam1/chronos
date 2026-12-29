"""B22A: the protected values refuse clearly outside the repository (V2-D66,
G2 "Smaller things").

A missing protected file raises ``ProtectedValuesError`` naming the path and
saying protected values are read only from a repository checkout. There is no
environment variable or second copy to fall back on. The installed-copy case
is a real copy of ``v2/src/chronos2`` imported by a subprocess run with
``python -I``: no module an earlier build delivered is patched.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import chronos2
from chronos2.core.protected import ProtectedValuesError, load_validation

PACKAGE = Path(chronos2.__file__).resolve().parent


def test_a_missing_file_raises_protected_values_error_naming_the_path(tmp_path):
    missing = tmp_path / "missing.yaml"
    with pytest.raises(ProtectedValuesError) as refused:
        load_validation(missing)
    assert str(missing) in str(refused.value)
    assert "repository" in str(refused.value)


PROBE = """
import json, sys
site = sys.argv[1]
sys.path.insert(0, site)
import chronos2
from chronos2.core import protected
out = {"package": chronos2.__file__, "file": str(protected.VALIDATION_FILE)}
try:
    protected.load_validation()
    out["raised"] = None
except Exception as exc:
    out["raised"] = type(exc).__name__
    out["is_protected_error"] = isinstance(exc, protected.ProtectedValuesError)
    out["message"] = str(exc)
print(json.dumps(out))
"""


def test_an_installed_copy_outside_the_repository_raises_the_same_error(tmp_path):
    site = tmp_path / "site"
    shutil.copytree(PACKAGE, site / "chronos2", ignore=shutil.ignore_patterns("__pycache__"))
    done = subprocess.run(
        [sys.executable, "-I", "-c", PROBE, str(site)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(done.stdout)
    assert Path(out["package"]).resolve().is_relative_to(site.resolve())  # the copy, not the checkout
    assert not Path(out["file"]).exists()
    assert out["raised"] == "ProtectedValuesError"
    assert out["is_protected_error"] is True
    assert out["file"] in out["message"]
    assert "repository" in out["message"]

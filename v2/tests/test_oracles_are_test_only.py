"""B08: the outside-library oracles are test-only.

``arch``, ``quantstats`` and ``ml4t-diagnostic`` sit in the ``oracles``
dependency group so the tests can cross-check our statistics against them
(``tests/stats/oracles/``). Nothing under ``v2/src/`` may import them: an
oracle that the code under test also uses stops being a second opinion.

ml4t-diagnostic is a namespace package: it installs as ``ml4t.diagnostic``
and has no ``ml4t_diagnostic`` module. The scan flags both spellings, and any
``ml4t`` import at all (the namespace's other packages are not dependencies
of ``src/`` either).

The scan parses every ``.py`` file under ``v2/src/`` and flags, by top-level
name:

* ``import X`` / ``import X.sub`` / ``import X as y``;
* ``from X import ...`` / ``from X.sub import ...`` (relative imports are
  local and never match);
* ``importlib.import_module("X...")`` and ``__import__("X...")`` with a
  literal string, the dynamic spellings.

It is crude on purpose: a false alarm is cheap, a missed import isn't.
"""

from __future__ import annotations

import ast
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
SRC = V2 / "src"

BANNED = {"arch", "quantstats", "ml4t_diagnostic", "ml4t"}
DYNAMIC = {"import_module", "__import__"}


def _top(name: str) -> str:
    return name.split(".", 1)[0]


def banned_imports(source: str, filename: str = "<string>") -> list[tuple[int, str]]:
    """(line, module) for every import of a banned oracle in ``source``."""
    tree = ast.parse(source, filename=filename)
    hits: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            hits += [(node.lineno, a.name) for a in node.names if _top(a.name) in BANNED]
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module and _top(node.module) in BANNED:
                hits.append((node.lineno, node.module))
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
            if name in DYNAMIC and node.args:
                arg = node.args[0]
                if (
                    isinstance(arg, ast.Constant)
                    and isinstance(arg.value, str)
                    and _top(arg.value) in BANNED
                ):
                    hits.append((node.lineno, arg.value))
    return sorted(hits)


def scan(root: Path) -> list[str]:
    """``path:line module`` for every banned import under ``root``."""
    found = []
    for path in sorted(root.rglob("*.py")):
        for line, mod in banned_imports(path.read_text(encoding="utf-8"), str(path)):
            found.append(f"{path.relative_to(root)}:{line} {mod}")
    return found


# ------------------------------------------------------------------ the scan


def test_src_exists_and_has_python_files():
    # A moved src/ would make the scan below pass on nothing.
    assert SRC.is_dir()
    assert any(SRC.rglob("*.py"))


def test_no_file_under_v2_src_imports_an_oracle():
    found = scan(SRC)
    assert found == [], (
        "v2/src/ imports a test-only oracle (arch, quantstats, ml4t-diagnostic): "
        + ", ".join(found)
    )


# ------------------------------------------------- the scan fires when it should

OFFENDERS = [
    "import arch\n",
    "import arch.bootstrap\n",
    "import arch.covariance.kernel as k\n",
    "from arch.bootstrap import StationaryBootstrap\n",
    "from arch import arch_model\n",
    "import quantstats as qs\n",
    "import quantstats\n",
    "from quantstats import stats\n",
    "from quantstats.stats import sharpe\n",
    "import ml4t.diagnostic\n",
    "from ml4t.diagnostic.evaluation.stats import deflated_sharpe_ratio\n",
    "from ml4t import diagnostic\n",
    "import ml4t_diagnostic\n",
    "import numpy as np, arch\n",
    "def f():\n    import quantstats\n    return quantstats\n",
    "try:\n    import arch\nexcept ImportError:\n    arch = None\n",
    "import importlib\nm = importlib.import_module('arch.bootstrap')\n",
    "from importlib import import_module\nm = import_module('ml4t.diagnostic')\n",
    "m = __import__('quantstats')\n",
]

CLEAN = (
    "import numpy as np\n"
    "import archive\n"
    "import quantstatsx\n"
    "from . import arch\n"
    "from .arch import thing\n"
    "from chronos2.stats import core\n"
    "import ml4tx\n"
    "s = 'import arch'\n"
    "import importlib\nm = importlib.import_module('archive')\n"
)


def test_planted_offenders_fire_and_clean_code_does_not(tmp_path):
    pkg = tmp_path / "src" / "pkg"
    pkg.mkdir(parents=True)
    for i, text in enumerate(OFFENDERS):
        (pkg / f"bad_{i}.py").write_text(text, encoding="utf-8")
    (pkg / "clean.py").write_text(CLEAN, encoding="utf-8")

    found = scan(tmp_path / "src")

    flagged = {entry.split(":")[0] for entry in found}
    assert flagged == {f"pkg/bad_{i}.py" for i in range(len(OFFENDERS))}

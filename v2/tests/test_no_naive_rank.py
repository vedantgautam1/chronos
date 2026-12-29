"""B07: no naive rank or p-value counts anywhere in ``v2/src/`` (V2-D21).

Counting "how many null results beat ours" with a strict comparison and a
mean -- ``np.mean(null > obs)``, ``(null >= obs).mean()`` -- gets ties wrong
and made pure noise look non-random in a published reproducer (mean rank 37.6
where 50 is correct). ``chronos2/stats/ranks.py`` is the only place such
counts may be made, with mid-rank ties.

This scan is **crude on purpose**: a false alarm is cheap, a missed naive
count isn't. It parses every ``.py`` file under ``v2/src/`` and flags:

* a call to ``mean`` / ``average`` / ``sum`` / ``count_nonzero`` (and their
  ``nan`` forms), as ``np.f(...)``, ``numpy.f(...)`` or a bare ``f(...)``,
  whose arguments contain an ordering comparison (``<``, ``>``, ``<=``,
  ``>=``) anywhere inside them; and
* ``.mean()`` / ``.sum()`` / ``.count_nonzero()`` called on an expression
  that contains an ordering comparison, as in ``(x >= y).mean()``.

If it fires on code that is genuinely not a rank count, rewrite that code or
move the count into ``stats/ranks.py``; do not narrow this scan.
"""

from __future__ import annotations

import ast
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
SRC = V2 / "src"
ALLOWED = SRC / "chronos2" / "stats" / "ranks.py"

COUNTERS = {
    "mean", "average", "sum", "count_nonzero", "nanmean", "nansum",
}
ORDERING = (ast.Lt, ast.Gt, ast.LtE, ast.GtE)


def _has_ordering(node: ast.AST) -> bool:
    return any(
        isinstance(sub, ast.Compare) and any(isinstance(op, ORDERING) for op in sub.ops)
        for sub in ast.walk(node)
    )


def _name(func: ast.AST) -> str | None:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def naive_counts(source: str, filename: str = "<string>") -> list[int]:
    """Line numbers of every naive-count pattern in ``source``."""
    tree = ast.parse(source, filename=filename)
    hits: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or _name(node.func) not in COUNTERS:
            continue
        args = [*node.args, *(k.value for k in node.keywords)]
        if any(_has_ordering(a) for a in args) or isinstance(node.func, ast.Attribute) and _has_ordering(node.func.value):
            hits.append(node.lineno)
    return sorted(hits)


def scan(root: Path, allowed: Path) -> list[str]:
    """``path:line`` for every naive count under ``root``, except in ``allowed``."""
    found = []
    for path in sorted(root.rglob("*.py")):
        if path.resolve() == allowed.resolve():
            continue
        for line in naive_counts(path.read_text(encoding="utf-8"), str(path)):
            found.append(f"{path.relative_to(root)}:{line}")
    return found


# ------------------------------------------------------------------ the scan


def test_the_allowed_file_exists():
    # If ranks.py moved, the exemption would silently exempt nothing.
    assert ALLOWED.is_file()


def test_no_naive_rank_counts_in_v2_src():
    found = scan(SRC, ALLOWED)
    assert found == [], (
        "naive rank/p-value counts outside stats/ranks.py (use "
        "chronos2.stats.ranks instead): " + ", ".join(found)
    )


# ------------------------------------------------- the scan fires when it should

OFFENDERS = [
    "import numpy as np\np = np.mean(null > obs)\n",
    "import numpy as np\np = np.mean(null < obs)\n",
    "import numpy as np\np = np.mean(null >= obs)\n",
    "import numpy as np\np = np.mean(null <= obs)\n",
    "import numpy\np = numpy.mean(null > obs)\n",
    "p = (null >= obs).mean()\n",
    "p = (null < obs).mean()\n",
    "p = (null > obs).sum() / len(null)\n",
    "import numpy as np\np = np.sum(null > obs) / len(null)\n",
    "import numpy as np\np = np.count_nonzero(null > obs)\n",
    "import numpy as np\np = np.average(f(null) > g(obs))\n",
    "import numpy as np\np = np.mean(\n    null\n    > obs\n)\n",
    "p = sum(1 for v in null if v > obs) / len(null)\n",
    "from numpy import mean\np = mean(a=null > obs)\n",
]


def test_planted_offenders_fire(tmp_path):
    pkg = tmp_path / "src" / "pkg"
    pkg.mkdir(parents=True)
    for i, text in enumerate(OFFENDERS):
        (pkg / f"bad_{i}.py").write_text(text, encoding="utf-8")
    allowed = tmp_path / "src" / "pkg" / "ranks.py"
    allowed.write_text("import numpy as np\np = np.mean(null > obs)\n", encoding="utf-8")
    (pkg / "clean.py").write_text(
        "import numpy as np\n"
        "m = np.mean(x)\n"
        "s = (x - y).sum()\n"
        "ok = bool(a > b)\n"
        "def f(x) -> float:\n    return float(x)\n",
        encoding="utf-8",
    )

    found = scan(tmp_path / "src", allowed)

    flagged = {entry.split(":")[0] for entry in found}
    assert flagged == {f"pkg/bad_{i}.py" for i in range(len(OFFENDERS))}

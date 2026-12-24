"""B14: the one way in to the data.

No module under ``v2/src/`` other than ``oceanus/door.py`` and
``oceanus/loaders/`` imports ``oceanus.store``, and nothing outside
``oceanus/`` calls a parquet reader directly or imports one by name (an alias,
``from pandas import read_parquet as load``, would hide the call: Codex, #196). This reads the source with
``ast``: it catches accidents, not determination (an ``importlib`` call with a
built string gets past it). The scanner is also run on a temporary tree that
plants a violation, to show it goes red.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
STORE = "chronos2.oceanus.store"
# Modules allowed to import the store, relative to src/.
STORE_ALLOWED = ("chronos2/oceanus/door.py", "chronos2/oceanus/loaders/")
OCEANUS = "chronos2/oceanus/"
# Modules whose import is itself a parquet reader.
PARQUET_MODULES = ("pyarrow.parquet", "pyarrow.dataset", "fastparquet", "polars", "duckdb")
# Names whose call (as a function or a method) reads parquet.
PARQUET_CALLS = {"read_parquet", "scan_parquet", "ParquetFile", "ParquetDataset", "read_table"}


def _module_name(rel: str) -> str:
    parts = rel.removesuffix(".py").split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _absolute(node: ast.ImportFrom, module: str, is_package: bool) -> str:
    """The absolute module an ``ImportFrom`` names, resolving relative dots."""
    if not node.level:
        return node.module or ""
    package = module.split(".") if is_package else module.split(".")[:-1]
    base = package[: len(package) - (node.level - 1)]
    return ".".join(base + ([node.module] if node.module else []))


def _imports(tree: ast.AST, module: str, is_package: bool) -> set[str]:
    """Every module an AST imports, including ``from pkg import sub`` as ``pkg.sub``."""
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = _absolute(node, module, is_package)
            found.add(base)
            found.update(f"{base}.{alias.name}" for alias in node.names)
    return found


def _calls(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                names.add(func.id)
            elif isinstance(func, ast.Attribute):
                names.add(func.attr)
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and "read_parquet" in node.value  # e.g. SQL handed to a query engine
        ):
            names.add("read_parquet")
    return names


def violations(src: Path) -> list[str]:
    """Every breach of the boundary in the ``.py`` files under ``src``."""
    found: list[str] = []
    for path in sorted(src.rglob("*.py")):
        rel = path.relative_to(src).as_posix()
        module = _module_name(rel)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        imported = _imports(tree, module, path.name == "__init__.py")
        exempt = rel == f"{STORE.replace('.', '/')}.py" or rel.startswith(STORE_ALLOWED)
        if not exempt and any(n == STORE or n.startswith(STORE + ".") for n in imported):
            found.append(f"{rel}: imports {STORE}")
        if not rel.startswith(OCEANUS):
            for name in sorted(imported):
                # A reader imported by name is refused too, alias or not: "as load" would hide the call.
                if (any(name == m or name.startswith(m + ".") for m in PARQUET_MODULES)
                        or name.rsplit(".", 1)[-1] in PARQUET_CALLS):
                    found.append(f"{rel}: imports the parquet reader {name}")
            for call in sorted(_calls(tree) & PARQUET_CALLS):
                found.append(f"{rel}: calls {call}")
    return found


def test_nothing_but_the_door_and_the_loaders_reads_the_store():
    assert SRC.joinpath(OCEANUS, "door.py").is_file()
    assert violations(SRC) == []


def _plant(tmp_path: Path, rel: str, text: str) -> Path:
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return tmp_path


def test_the_boundary_test_fails_when_a_module_imports_the_store_directly(tmp_path):
    for i, line in enumerate(
        (
            "from chronos2.oceanus.store import get_range\n",
            "import chronos2.oceanus.store\n",
            "from chronos2.oceanus import store\n",
            "import chronos2.oceanus.store as s\n",
        )
    ):
        src = _plant(tmp_path / str(i), "chronos2/moirai/sneaky.py", line)
        assert violations(src) == ["chronos2/moirai/sneaky.py: imports chronos2.oceanus.store"]


def test_a_relative_import_of_the_store_inside_oceanus_is_caught(tmp_path):
    src = _plant(tmp_path, "chronos2/oceanus/clean2.py", "from .store import load_stored\n")
    _plant(tmp_path, "chronos2/oceanus/sub/peek.py", "from .. import store\n")
    assert violations(src) == [
        "chronos2/oceanus/clean2.py: imports chronos2.oceanus.store",
        "chronos2/oceanus/sub/peek.py: imports chronos2.oceanus.store",
    ]


def test_the_door_and_the_loaders_may_import_the_store(tmp_path):
    src = _plant(tmp_path, "chronos2/oceanus/door.py", "from chronos2.oceanus.store import x\n")
    _plant(tmp_path, "chronos2/oceanus/loaders/kraken.py", "from ..store import store_bars\n")
    assert violations(src) == []


def test_a_parquet_reader_outside_oceanus_is_caught(tmp_path):
    cases = {
        "a.py": ("import pandas as pd\npd.read_parquet('x')\n", ["calls read_parquet"]),
        "b.py": ("import pyarrow.parquet as pq\n", ["imports the parquet reader pyarrow.parquet"]),
        "c.py": ("from pyarrow import parquet\n", ["imports the parquet reader pyarrow.parquet"]),
        "d.py": ("q = \"SELECT * FROM read_parquet('x')\"\n", ["calls read_parquet"]),
    }
    for name, (text, expected) in cases.items():
        src = _plant(tmp_path / name, f"chronos2/research/{name}", text)
        assert violations(src) == [f"chronos2/research/{name}: {e}" for e in expected]


def test_a_parquet_reader_inside_oceanus_is_allowed(tmp_path):
    src = _plant(tmp_path, "chronos2/oceanus/x.py", "import pyarrow.parquet as pq\npq.read_table('x')\n")
    assert violations(src) == []


def test_an_aliased_reader_import_outside_oceanus_is_caught(tmp_path):
    """Codex's P2 on #196, its exact case: the alias hides the call, so the import is refused."""
    text = 'from pandas import read_parquet as load\nload("sealed.parquet")\n'
    src = _plant(tmp_path, "chronos2/research/read_data.py", text)
    assert violations(src) == ["chronos2/research/read_data.py: imports the parquet reader pandas.read_parquet"]

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TOY = Path(__file__).with_name("toy")
EQUIVALENT = {("x < lo", "x <= lo"), ("x > hi", "x >= hi")}


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "v2"
    src = root / "src/chronos2/toy"
    tests = root / "tests/toy"
    src.mkdir(parents=True)
    tests.mkdir(parents=True)
    (src.parent / "__init__.py").touch()
    (src / "__init__.py").write_bytes((TOY / "__init__.py").read_bytes())
    code = (TOY / "test_toy.py").read_text().replace("from . ", "from chronos2.toy ")
    (tests / "test_toy.py").write_text(code)
    (tests.parent / "test_other.py").write_text("assert False")
    return root


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def measure(root, budget=150, seed=2):
    before = snapshot(root)
    out = root.parent / "survivors.json"
    out.unlink(missing_ok=True)
    try:
        result = subprocess.run(
            [sys.executable, "-B", "-m", "tools.sabotage.run", "toy",
             "--root", root, "--budget", str(budget), "--seed", str(seed),
             "--output", root.parent],
            check=False, cwd=ROOT, text=True, capture_output=True, timeout=90,
        )
    finally:
        assert snapshot(root) == before
    assert result.returncode == 0, result.stderr
    data = json.loads(out.read_text())
    assert data["seed"] == seed
    assert data["tried"] == len(data["sample"])
    assert data["survived"] == len(data["survivors"])
    assert data["caught"] + data["survived"] == data["tried"]
    assert data["score"] == pytest.approx(data["caught"] / data["tried"])
    return data


def pairs(rows):
    return {(m["before"], m["after"]) for m in rows}


def test_known_answers(project):
    data = measure(project)
    assert data["tried"] == 11
    assert Counter("clamp" if m["line"] <= 6 else "mean" if m["line"] <= 9 else "adult"
                   for m in data["sample"]) == {"clamp": 5, "mean": 2, "adult": 4}
    assert data["caught"] == 7
    assert pairs(data["survivors"]) == EQUIVALENT | {("age >= 18", "age > 18"), ("18", "19")}
    assert ("18", "-18") in pairs(data["sample"])
    with (project / "tests/toy/test_toy.py").open("a") as test:
        test.write("\ndef test_boundary():\n    assert is_adult(18) is True\n")
    fixed = measure(project)
    assert fixed["caught"] == 9
    assert pairs(fixed["survivors"]) == EQUIVALENT


def test_sampling(project):
    first = measure(project, 5, 1)["sample"]
    assert len(first) == 5
    assert first == measure(project, 5, 1)["sample"]
    second = measure(project, 5, 2)["sample"]
    if first == second:
        print("Seeds 1 and 2 coincided")
        second = measure(project, 5, 3)["sample"]
    assert first != second


def test_timeout_and_continue(project):
    src = project / "src/chronos2/toy"
    (src / "__init__.py").write_text("def loop(x):\n    while x == 0:\n        pass\n")
    (src / "z.py").write_text("n = 0\n")
    (project / "tests/toy/test_toy.py").write_text(
        "from chronos2.toy import loop\ndef test_loop():\n    loop(1)\n"
    )
    data = measure(project)
    assert data["caught"] == 2
    assert [m["outcome"] for m in data["sample"]] == ["timeout", "timeout", "survived"]


def test_rules(project):
    (project / "src/chronos2/toy/__init__.py").write_text(
        "def f(x, y):\n    if True and False or x != y:\n        raise ValueError\n"
        "    return x + y - x * 2.5 / y\n"
    )
    (project / "tests/toy/test_toy.py").write_text("def test_empty():\n    pass\n")
    rows = measure(project)["survivors"]
    assert len(rows) == 11
    assert {("2.5", "3.5"), ("2.5", "-2.5"), ("raise ValueError", "pass"),
            ("x != y", "x == y"), ("True and False", "True or False")} <= pairs(rows)


def test_refuses_failing_baseline(project):
    (project / "tests/toy/test_toy.py").write_text("def test_broken():\n    assert False\n")
    before = snapshot(project)
    result = subprocess.run(
        [sys.executable, "-B", "-m", "tools.sabotage.run", "toy",
         "--root", project, "--budget", "1", "--seed", "2", "--output", project.parent],
        check=False, cwd=ROOT, capture_output=True, text=True, timeout=90,
    )
    assert snapshot(project) == before
    assert result.returncode != 0
    assert "test_broken" in result.stderr
    assert not (project.parent / "survivors.json").exists()

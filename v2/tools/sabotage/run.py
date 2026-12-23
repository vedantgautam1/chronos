"""From v2: python -B -m tools.sabotage.run stats --seed 2 --budget 150 --output /tmp/g2"""

import argparse
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .mutate import mutations
from .report import report


def run(root, module, budget, seed, output, jobs):
    root = root.resolve()
    if not module.isidentifier() or output.resolve().is_relative_to(root):
        raise ValueError("Use a module name and an output directory outside the source tree")
    if Path(tempfile.gettempdir()).resolve().is_relative_to(root):
        raise ValueError("Temporary copies must be outside the source tree")
    folder = root / "src/chronos2" / module
    if not folder.is_dir() or not (root / "tests" / module).is_dir():
        raise ValueError("Missing module or matching tests")
    candidates = [(dict(file=str(path.relative_to(root)), **info), code)
                  for path in sorted(folder.rglob("*.py")) for info, code in mutations(path)]
    if len(candidates) > budget:
        candidates = random.Random(seed).sample(candidates, budget)

    def trial(candidate=None, limit=None):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "v2"
            ignore = shutil.ignore_patterns(".venv", "__pycache__", "*.pyc", ".pytest_cache", ".ruff_cache")
            shutil.copytree(root, work, ignore=ignore)
            if candidate:
                info, code = candidate
                (work / info["file"]).write_bytes(code)
            env = dict(os.environ, PYTHONPATH=str(work / "src"), TZ="UTC")
            cmd = [sys.executable, "-B", "-m", "pytest", "-q", f"tests/{module}"]
            start = time.monotonic()
            try:
                result = subprocess.run(cmd, check=False, cwd=work, env=env, capture_output=True,
                                        timeout=limit)
            except subprocess.TimeoutExpired:
                return dict(info, outcome="timeout")
            # Failures and collection errors can both expose a mutation.
            if result.returncode and (not candidate or result.returncode not in (1, 2)):
                raise RuntimeError((result.stdout + result.stderr).decode(errors="replace"))
            if not candidate:
                return 3 * (time.monotonic() - start)
            return dict(info, outcome="caught" if result.returncode else "survived")

    limit = trial()
    with ThreadPoolExecutor(jobs) as pool:
        report(output, seed, list(pool.map(lambda item: trial(item, limit), candidates)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1)
    run(**vars(parser.parse_args()))

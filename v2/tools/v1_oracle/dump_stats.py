"""The v1 oracle for the statistics core: v1's own answers, written to a file.

Run in the **v1** environment, from the repository root:

    uv run python v2/tools/v1_oracle/dump_stats.py

It calls v1's 17 statistics functions (``src/chronos/moirai/statistics.py``;
``years_to_significance`` is v1's ``atropos_years``) on fixed inputs and writes
``v2/tests/known_answers/v1_oracle/stats.json``. v2's
``tests/stats/test_v1_parity.py`` then checks that the port reproduces every
answer. v2 never imports v1: this file is the only bridge, and CI's
``v1-oracle`` job reruns this script in the v1 environment and fails if the
committed file differs, which is what proves the file came from v1.

Inputs: for each function, seeds 1000-1049 each start a fresh
``numpy.random.default_rng(seed)``, which draws that call's arguments from the
ranges below (``stats_inputs.py`` does the drawing, for both sides). Floats are
written by ``repr``. Build B06's spec, Deliver 3.

**Two lines here pin the linear-algebra library, and they come first.**
numpy hands dot products and matrix products to OpenBLAS, which picks a
different machine-code kernel for each processor family, and different
kernels add the same numbers in a different order. Measured on 1 Dec 2026 in
this repository's v1 environment (numpy 2.5.1, OpenBLAS 0.3.33) on one
machine: one 5,000-term dot product came out ``-0.0006538957913743732`` with
the kernel OpenBLAS chose itself, ``...731`` with ``OPENBLAS_CORETYPE=Haswell``
and ``...73`` with ``Sandybridge``. CI reruns this script on whatever
processor GitHub assigns and compares the file byte for byte, so the kernel is
fixed here, before numpy loads: Haswell is OpenBLAS's AVX2 kernel, which
any x86-64 processor with AVX2 runs instruction for instruction the same. One
thread, so a product is never split across threads differently. (An ARM machine, such as a Mac, ignores the setting and
will not reproduce the file byte for byte; the CI runner is x86-64.)
"""

import os

os.environ["OPENBLAS_CORETYPE"] = "Haswell"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

# Everything below is imported after the pin above, which must precede numpy.
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import scipy
import stats_inputs  # the sibling module; a script's own folder is on sys.path

# ---------------------------------------------------------------------------
# THE RANGES. Written before the first run and not changed after it.
# The first block is the spec's (B06, Deliver 3); the second block's ranges
# the spec leaves to this script.
# ---------------------------------------------------------------------------

SEEDS = list(range(1000, 1050))

RANGES = {
    # --- the spec's
    "returns_mean": 1e-4,  # returns: normal, mean 1e-4 ...
    "returns_sd": 2e-3,  # ... sd 2e-3 (the AR(1) innovations' sd)
    "returns_length": [500, 5000],  # length 500-5,000, inclusive
    "ar1_phi": [0.0, 0.3, 0.6],  # AR(1) series, phi from this set
    "N": [1.0001, 2, 10, 280, 5000],  # trial counts for sr_star and dsr
    "V": [1e-6, 1e-3],  # cross-trial Sharpe variance, uniform
    "T": [100, 50000],  # observations, integer, inclusive
    # --- this script's
    "sr_annual": [0.1, 3.0],  # lo_se_sharpe's SR; years_to_significance's SR
    "sr_per_bar": [-0.05, 0.15],  # psr/dsr sr_hat (non-annualised)
    "sr_bench": [-0.05, 0.10],  # psr's benchmark Sharpe
    "skew": [-3.0, 1.0],  # psr/dsr skewness
    "kurt": [3.0, 12.0],  # psr/dsr raw kurtosis (normal = 3)
    "lo_q": [2, 500],  # lo_eta's aggregation q, inclusive
    "lo_rho": [-0.9, 0.9],  # lo_eta's AR(1) rho, uniform ...
    "lo_rho_zero_share": 0.2,  # ... or exactly 0 this share of the time
    "nw_lag": [0, 30],  # newey_west's m, inclusive
    "nw_weights_m": [1, 100],  # nw_weights' m, inclusive
    "bootstrap_p": [0.01, 1.0],  # pr_lemma1_variance / bootstrap p, uniform
    "trials": [2, 20],  # mean_pairwise_correlation's rows, inclusive
    "common_loading": [0.0, 1.0],  # weight of the shared series in each row
    "rho_bar": [0.0, 1.0],  # effective_trials' mean correlation
    "M": [1, 5000],  # effective_trials' trial count, inclusive
    "alpha": [0.001, 0.10],  # years_to_significance's alpha
    "power": [0.50, 0.99],  # years_to_significance's power
}

# ---------------------------------------------------------------------------
# Which v1 this is. The commit is v1-final's tip; v1 is frozen there, and the
# v1_frozen guard keeps src/ identical to it on every branch. A shallow CI
# checkout has no history to ask, so the script proves it instead: it hashes
# the statistics module it actually imported, the way git hashes a file, and
# refuses to write anything if that is not v1-final's.
# ---------------------------------------------------------------------------

V1_COMMIT = "6b2b62854ccfe0a93cd4782b1cf5b144473f2af4"  # branch v1-final
V1_MODULE = "src/chronos/moirai/statistics.py"
V1_MODULE_BLOB = "cc1514d9c8d3b64574afb5ff4f49d4b99ab55c92"  # git blob at V1_COMMIT

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT = REPO_ROOT / "v2" / "tests" / "known_answers" / "v1_oracle" / "stats.json"

# v1's name for each function, where it differs from v2's.
V1_NAME = {"years_to_significance": "atropos_years"}


def git_blob_sha(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_v1():
    from chronos.moirai import statistics as v1  # v1, in the v1 environment

    here = Path(v1.__file__).resolve()
    if here != (REPO_ROOT / V1_MODULE).resolve():
        raise SystemExit(f"imported v1 statistics from {here}, not {V1_MODULE}")
    blob = git_blob_sha(here)
    if blob != V1_MODULE_BLOB:
        raise SystemExit(
            f"{V1_MODULE} hashes to {blob}, not v1-final's {V1_MODULE_BLOB}; "
            "v1 is frozen, so this is a halt, not a regeneration"
        )
    return v1


def build():
    v1 = load_v1()
    # The ranges as the parity test will read them back: through JSON.
    ranges = json.loads(json.dumps(RANGES))
    cases = {}
    for name in stats_inputs.FUNCTIONS:
        fn = getattr(v1, V1_NAME.get(name, name))
        rows = []
        for seed in SEEDS:
            args, kwargs = stats_inputs.draw(name, seed, ranges)
            recorded_args = [stats_inputs.encode_arg(a) for a in args]
            recorded_kwargs = {k: stats_inputs.encode_arg(v) for k, v in kwargs.items()}
            out = fn(*args, **kwargs)
            rows.append(
                {
                    "seed": seed,
                    "args": recorded_args,
                    "kwargs": recorded_kwargs,
                    "out": stats_inputs.encode_out(out),
                }
            )
        cases[name] = rows
    header = {
        "what": (
            "v1's answers for the 17 statistics functions, for v2's parity "
            "test (B06). Written by v2/tools/v1_oracle/dump_stats.py in the v1 "
            "environment; regenerated and diffed by CI's v1-oracle job."
        ),
        "v1_commit": V1_COMMIT,
        "v1_module": V1_MODULE,
        "v1_module_blob": V1_MODULE_BLOB,
        "v1_names": V1_NAME,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "blas_pin": {
            "OPENBLAS_CORETYPE": os.environ["OPENBLAS_CORETYPE"],
            "OPENBLAS_NUM_THREADS": os.environ["OPENBLAS_NUM_THREADS"],
        },
        "seeds": SEEDS,
        "ranges": RANGES,
        "floats": "repr of the Python float",
    }
    return header, cases


def render(header, cases):
    """One header entry and one case per line: deterministic, small, and a
    diff names the case that changed."""
    lines = ["{", ' "header": {']
    keys = sorted(header)
    for i, key in enumerate(keys):
        comma = "," if i < len(keys) - 1 else ""
        lines.append(f"  {json.dumps(key)}: {json.dumps(header[key], sort_keys=True)}{comma}")
    lines.extend([" },", ' "cases": {'])
    names = list(cases)
    for i, name in enumerate(names):
        lines.append(f"  {json.dumps(name)}: [")
        rows = cases[name]
        for j, row in enumerate(rows):
            comma = "," if j < len(rows) - 1 else ""
            lines.append("   " + json.dumps(row, separators=(",", ":")) + comma)
        lines.append("  ]" + ("," if i < len(names) - 1 else ""))
    lines.extend([" }", "}"])
    return "\n".join(lines) + "\n"


def main():
    header, cases = build()
    text = render(header, cases)
    json.loads(text)  # it must parse
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    total = sum(len(rows) for rows in cases.values())
    print(f"dump_stats.py: wrote {OUT.relative_to(REPO_ROOT)} ({len(cases)} functions, {total} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

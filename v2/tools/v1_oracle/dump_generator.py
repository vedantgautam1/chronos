"""v1 oracle for B19: v1's generator on the touchstone frames and five extras.

Run in the **v1** environment, from the repository root:

    uv run python v2/tools/v1_oracle/dump_generator.py

It writes ``v2/tests/known_answers/v1_oracle/generator.json``. For each case
in ``oracle_generator_cases.py`` it records the arguments, the number of bars,
v1's ``snapshot_hash`` of the frame v1's generator makes, and v1's
``realized_annualized_sharpe`` of it (as ``repr`` of the float, read back
exactly by JSON). Before writing anything it checks the five touchstone cases
against the constants in v1's own ``touchstones.py``, so the cases cannot
drift from what the touchstones build.

The output carries nothing that depends on the machine, so the CI
``v1-oracle`` job can re-run this and require an unchanged file -- which is
also what would show a change in numpy's random streams in the v1
environment.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from chronos.moirai.calibration import touchstones as ts
from chronos.moirai.calibration.generator import (
    generate_frame,
    generate_regime_frame,
    realized_annualized_sharpe,
)
from chronos.oceanus.model import Timeframe
from chronos.oceanus.store import snapshot_hash
from oracle_generator_cases import CASES, build_kwargs

OUT = (
    Path(__file__).resolve().parents[2]
    / "tests"
    / "known_answers"
    / "v1_oracle"
    / "generator.json"
)
GENERATE = {"frame": generate_frame, "regime": generate_regime_frame}


def _n_bars(start, end) -> int:
    return int((end - start) / Timeframe.H1.duration)


def _v1_touchstone_args() -> dict:
    """The arguments v1's ``build_t_*`` pass to the generator, from v1's own
    constants (the same arithmetic as ``touchstones.py``)."""
    margin = timedelta(weeks=3)
    ta_start = ts.datetime(2020, 1, 1, tzinfo=ts.timezone.utc) - margin
    ta_end = ts.datetime(2023, 1, 1, tzinfo=ts.timezone.utc) + margin
    tb_start, tb_end = ts._tb_frame_window()
    td_start = ts._TD_BASE_START - ts._TD_MARGIN
    td_end = ts._TD_BASE_END + ts._TD_MARGIN
    return {
        "T-a1": {
            "bull_sharpe": ts.TA1_BULL_SHARPE, "bear_sharpe": ts.TA1_BEAR_SHARPE,
            "half_life_days": ts.TA1_HALF_LIFE_DAYS, "n_bars": _n_bars(ta_start, ta_end),
            "seed": ts.TA1_FRAME_SEED, "start": ta_start,
        },
        "T-a2": {
            "bull_sharpe": ts.TA2_BULL_SHARPE, "bear_sharpe": ts.TA2_BEAR_SHARPE,
            "half_life_days": ts.TA2_HALF_LIFE_DAYS, "n_bars": _n_bars(ta_start, ta_end),
            "seed": ts.TA2_FRAME_SEED, "start": ta_start,
        },
        "T-b": {
            "target_sharpe": ts._TB_TARGET_SHARPE, "n_bars": _n_bars(tb_start, tb_end),
            "seed": ts._TB_FRAME_SEED, "start": tb_start,
        },
        "T-c": {
            "target_sharpe": ts._TB_TARGET_SHARPE, "n_bars": _n_bars(ts._TC_START, ts._TC_END),
            "seed": ts._TC_FRAME_SEED, "start": ts._TC_START,
        },
        "T-d": {
            "target_sharpe": ts._TB_TARGET_SHARPE, "n_bars": _n_bars(td_start, td_end),
            "seed": ts._TD_FRAME_SEED, "start": td_start,
        },
    }


def _check_touchstones() -> None:
    v1 = _v1_touchstone_args()
    ours = {c["name"]: build_kwargs(c, Timeframe) for c in CASES if c["group"] == "touchstone"}
    if ours != v1:
        raise SystemExit(f"touchstone cases differ from v1's touchstones.py:\n{ours}\n{v1}")


def oracle() -> dict:
    _check_touchstones()
    cases = []
    for case in CASES:
        frame = GENERATE[case["kind"]](**build_kwargs(case, Timeframe))
        cases.append(
            {
                "name": case["name"],
                "group": case["group"],
                "kind": case["kind"],
                "kwargs": case["kwargs"],
                "n_bars": len(frame),
                "hash": snapshot_hash(frame),
                "realized_sharpe": realized_annualized_sharpe(frame),
            }
        )
    return {
        "about": (
            "v1's chronos.moirai.calibration.generator on the cases in "
            "v2/tools/v1_oracle/oracle_generator_cases.py: v1's "
            "chronos.oceanus.store.snapshot_hash of each frame and v1's "
            "realized_annualized_sharpe, written by "
            "v2/tools/v1_oracle/dump_generator.py in the v1 environment (B19)."
        ),
        "cases": cases,
    }


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(oracle(), indent=1) + "\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

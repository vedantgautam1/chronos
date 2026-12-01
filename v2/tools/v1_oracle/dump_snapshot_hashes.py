"""v1 oracle for B12: v1's snapshot hash of twenty synthetic bar frames.

Run in the **v1** environment, from the repository root:

    uv run python v2/tools/v1_oracle/dump_snapshot_hashes.py

It writes ``v2/tests/known_answers/v1_oracle/snapshot_hashes.json``. For each
seed 2000-2019 it records the frame's identifying counts, v1's hash of the
frame (``hash``), and v1's hash of what v1's own store holds after storing it
and loading it back (``stored_hash``: the still-forming bar is dropped and the
rest goes through Parquet). Plus v1's hash of the empty frame its store returns
when nothing is stored. The output carries nothing that depends on the machine
or the library versions, so the CI ``v1-oracle`` job can re-run this and
require an unchanged file.

``--time`` instead times v1's ``snapshot_hash`` on ``timing_frame()`` (one
million bars) and prints the seconds and the hash; it writes nothing.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

from chronos.oceanus.model import Timeframe
from chronos.oceanus.store import load_stored, snapshot_hash, store_bars
from oracle_bar_frames import ORACLE_SEEDS, frame_features, oracle_frame, timing_frame

OUT = (
    Path(__file__).resolve().parents[2]
    / "tests"
    / "known_answers"
    / "v1_oracle"
    / "snapshot_hashes.json"
)
SYMBOL = "ORACLE/BARS"


def oracle() -> dict:
    frames = []
    with tempfile.TemporaryDirectory() as tmp:
        empty = load_stored(SYMBOL, Timeframe.H1, root=Path(tmp) / "empty")
        for seed in ORACLE_SEEDS:
            frame = oracle_frame(seed)
            root = Path(tmp) / str(seed)
            store_bars(SYMBOL, Timeframe.H1, frame, root=root)
            stored = load_stored(SYMBOL, Timeframe.H1, root=root)
            frames.append(
                {
                    "seed": seed,
                    **frame_features(frame),
                    "hash": snapshot_hash(frame),
                    "stored_hash": snapshot_hash(stored),
                }
            )
    return {
        "about": (
            "v1's chronos.oceanus.store.snapshot_hash of the frames built by "
            "v2/tools/v1_oracle/oracle_bar_frames.py, written by "
            "v2/tools/v1_oracle/dump_snapshot_hashes.py in the v1 environment (B12)."
        ),
        "empty_frame_hash": snapshot_hash(empty),
        "frames": frames,
    }


def time_v1() -> None:
    frame = timing_frame()
    start = time.perf_counter()
    digest = snapshot_hash(frame)
    seconds = time.perf_counter() - start
    print(f"v1 snapshot_hash, {len(frame):,} bars: {seconds:.3f} s, {digest}")


def main(argv: list[str]) -> int:
    if "--time" in argv:
        time_v1()
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(oracle(), indent=1, sort_keys=True) + "\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

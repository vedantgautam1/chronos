"""Synthetic bar frames for B12's snapshot-hash oracle.

Two programs build these frames: ``dump_snapshot_hashes.py``, run in the
**v1** environment, which hashes each one with v1's own code; and v2's tests,
which rebuild the same frame and hash it with v2's. So this module imports
neither v1 nor v2, and the oracle frames come only from
``random.Random(seed).random()`` -- the one method of the random module whose
sequence Python promises to keep across versions -- and plain float
arithmetic. Both environments therefore build identical frames, and
``frame_features`` gives a check of that which does not depend on either hash.

Not a ``dump_*`` script: the CI ``v1-oracle`` job does not run it.
"""

from __future__ import annotations

import random

import numpy as np
import pandas as pd

ORACLE_SEEDS = tuple(range(2000, 2020))
MIN_BARS, MAX_BARS = 10, 5000
COLUMNS = ("open_time", "open", "high", "low", "close", "volume", "is_final")

_STEPS = (60, 300, 900, 3600, 14_400, 86_400)  # bar lengths, in seconds
# Price levels. The first and last sit in repr's exponent ranges (below 1e-4,
# at or above 1e16), where a formatter other than repr is most likely to differ.
_SCALES = (2e-05, 0.003, 1.0, 100.0, 65_000.0, 3e16)
_FIRST_OPEN = 1_420_070_400  # 2015-01-01T00:00:00Z, in seconds since 1970


def oracle_columns(seed: int) -> dict[str, list]:
    """The frame for ``seed`` as plain Python lists, one per column.

    Every frame has 10 to 5,000 bars (the first seed exactly 10, the last
    exactly 5,000), at least one zero-volume bar, at least one flat bar whose
    four prices repeat the previous close, exactly one ``is_final = False``
    row, and decimal sums such as ``0.1 + 0.2`` that a binary float cannot
    hold exactly.
    """
    u = random.Random(seed).random
    n = {ORACLE_SEEDS[0]: MIN_BARS, ORACLE_SEEDS[-1]: MAX_BARS}.get(seed)
    if n is None:
        n = MIN_BARS + int(u() * (MAX_BARS - MIN_BARS + 1))
    step = _STEPS[int(u() * len(_STEPS))]
    scale = _SCALES[int(u() * len(_SCALES))]
    first = _FIRST_OPEN + int(u() * 50_000) * step
    not_final = int(u() * n)
    tick = scale / 1000.0

    cols: dict[str, list] = {name: [] for name in COLUMNS}
    close = scale * (1.0 + u())
    for i in range(n):
        open_ = close
        r = u()
        if i == 1 or r < 0.05:  # a flat bar: all four prices repeat the last close
            high = low = close = open_
        else:
            close = open_ * (1.0 + (u() - 0.5) * 0.01)
            if i == 2 or r < 0.30:  # snapped to a tick: k * tick is rarely exact
                close = max(1, int(close / tick)) * tick
            high = max(open_, close) * (1.0 + u() * 0.002)
            low = min(open_, close) * (1.0 - u() * 0.002)
        v = u()
        if i == 3 or v < 0.10:
            volume = 0.0
        elif i == 4:
            volume = 0.1 + 0.2
        elif v < 0.30:
            volume = 0.1 * int(u() * 50) + 0.2
        elif v < 0.40:
            volume = float(int(u() * 1000))
        else:  # 1e-6 to 1e2: repr switches to exponent form below 1e-4
            volume = u() * 10.0 ** int(u() * 9 - 6)
        cols["open_time"].append(first + i * step)
        cols["open"].append(open_)
        cols["high"].append(high)
        cols["low"].append(low)
        cols["close"].append(close)
        cols["volume"].append(volume)
        cols["is_final"].append(i != not_final)
    return cols


def oracle_frame(seed: int) -> pd.DataFrame:
    """``oracle_columns(seed)`` as a frame: UTC ``open_time``, float64, bool."""
    cols = oracle_columns(seed)
    frame = pd.DataFrame(
        {name: pd.Series(cols[name], dtype="float64") for name in COLUMNS[1:6]}
    )
    frame.insert(0, "open_time", pd.to_datetime(cols["open_time"], unit="s", utc=True))
    frame["is_final"] = pd.Series(cols["is_final"], dtype="bool")
    return frame


def frame_features(frame: pd.DataFrame) -> dict[str, int]:
    """Counts that identify a frame without hashing it."""
    prices = frame[["open", "high", "low", "close"]]
    return {
        "n_bars": len(frame),
        "n_not_final": int((~frame["is_final"].astype(bool)).sum()),
        "n_zero_volume": int((frame["volume"] == 0.0).sum()),
        "n_flat": int(prices.eq(prices["open"], axis=0).all(axis=1).sum()),
        "n_point_one_plus_point_two": int((frame["volume"] == 0.1 + 0.2).sum()),
        "first_open_unix": int(frame["open_time"].iloc[0].timestamp()),
        "last_open_unix": int(frame["open_time"].iloc[-1].timestamp()),
    }


def timing_frame(n: int = 1_000_000, seed: int = 12) -> pd.DataFrame:
    """A large frame for timing: one-minute bars at full float precision.

    Full-precision random-walk prices are the slow case for repr (17
    significant digits); real exchange prices sit on a tick and format faster.
    Built with numpy because only its size and kind matter, not its exact bytes.
    """
    rng = np.random.default_rng(seed)
    close = 65_000.0 * np.exp(np.cumsum(rng.normal(0.0, 1e-3, n)))
    open_ = np.concatenate(([65_000.0], close[:-1]))
    high = np.maximum(open_, close) * (1.0 + rng.random(n) * 1e-3)
    low = np.minimum(open_, close) * (1.0 - rng.random(n) * 1e-3)
    volume = rng.random(n) * 10.0
    volume[::10] = 0.0
    is_final = np.ones(n, dtype=bool)
    is_final[-1] = False
    return pd.DataFrame(
        {
            "open_time": pd.date_range("2020-01-01", periods=n, freq="min", tz="UTC"),
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "is_final": is_final,
        }
    )

"""B22B: the `research` survivors G2's sabotage run marked "test owed" (11 rows).

Each test names the rows it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Every test fails with its
rows' change applied and passes on the real code.

``bitstamp_results.summarize`` reads only the B21 store, found from its own
file's location (``bitstamp_input.ROOT``). To give it a store without writing
into the repository or patching a delivered module, ``_relocated`` imports an
unchanged copy of the three ``chronos2/research`` modules from a temporary
folder, as a separate package, so its store is ``<tmp>/data/b21``; the real
modules are never touched. Under the sabotage driver the copy is taken from
the mutated source, so the change under test is the one exercised.

The four ``bitstamp_input.py`` rows (lines 24, 25, 27 and 28, the checks on
the downloaded file) have no test here: ``stage`` reads a fixed folder outside
the repository (``/var/lib/chronos-codex/inbox/...``) and nothing else, so no
test can reach those checks without patching the module or writing into that
system folder. The build report and ``G2-owed-closed.md`` say so.
"""

from __future__ import annotations

import importlib
import shutil
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import chronos2.research.bitstamp_results as real_results
from chronos2.oceanus.door import DataIntegrityError
from chronos2.oceanus.loaders.bitstamp_minute import KEY
from chronos2.oceanus.schema import BAR_COLUMNS
from chronos2.oceanus.store import store_bars

YEAR = datetime(2020, 1, 1, tzinfo=UTC)
MINUTES_2020 = 366 * 1440  # 2020 is a leap year


def _relocated(tmp_path, monkeypatch):
    """``summarize`` from an unchanged copy of the research modules whose store
    is ``tmp_path/data/b21``."""
    source = Path(real_results.__file__).resolve().parent
    folder = tmp_path / "v2" / "src" / "chronos2" / "research"
    folder.mkdir(parents=True)
    for name in ("bitstamp_input.py", "bitstamp_results.py", "cost_feasibility.py"):
        shutil.copyfile(source / name, folder / name)
    for name in ("bitstamp_results", "bitstamp_input", "cost_feasibility"):
        # the copy's modules leave sys.modules when the test ends
        monkeypatch.delitem(sys.modules, f"_b22b_research.{name}", raising=False)
    package = types.ModuleType("_b22b_research")
    package.__path__ = [str(folder)]
    monkeypatch.setitem(sys.modules, "_b22b_research", package)
    module = importlib.import_module("_b22b_research.bitstamp_results")
    assert module.ROOT == tmp_path / "data" / "b21"
    return module.summarize, module.ROOT


def _minutes(n, times=None):
    times = pd.date_range(YEAR, periods=n, freq="1min") if times is None else times
    close = 7000.0 * np.exp(np.cumsum(np.random.default_rng(2020).normal(0.0, 0.0005, n)))
    return pd.DataFrame({"open_time": times, "open": close, "high": close * 1.0002,
                         "low": close * 0.9998, "close": close, "volume": 1.0, "is_final": True},
                        columns=BAR_COLUMNS)


def test_an_incomplete_year_is_refused(tmp_path, monkeypatch, capsys):
    """Closes `bitstamp_results.py:36`, remove raise:
    `raise ValueError(f"Incomplete Bitstamp clock grid in {y}")`. One day of 2020 is not the year."""
    summarize, root = _relocated(tmp_path, monkeypatch)
    store_bars(root, KEY, _minutes(1440))
    with pytest.raises(ValueError, match="Incomplete Bitstamp clock grid in 2020"):
        summarize()


def test_a_complete_year_passes_the_grid_check(tmp_path, monkeypatch, capsys):
    """Closes `bitstamp_results.py:35`: comparison 1 `len(frame) != (end - start).days * 1440` -> `==`;
    Mult `(end - start).days * 1440` -> `/ 1440`; increment `1440` -> `1441`; negate `1440` -> `-1440`;
    and Sub `end - start` -> `end + start`.

    Every minute of 2020 (366 x 1440 = 527,040 bars) passes the check, so the
    run goes on to 2021, where the store has nothing and the door refuses."""
    summarize, root = _relocated(tmp_path, monkeypatch)
    store_bars(root, KEY, _minutes(MINUTES_2020))
    with pytest.raises(DataIntegrityError, match="no stored bars in that range"):
        summarize()
    assert "### 2020 · Nano BTC" in capsys.readouterr().out


def test_a_full_count_that_is_still_partial_is_refused(tmp_path, monkeypatch, capsys):
    """Closes `bitstamp_results.py:35`, Or:
    `fp.partial or len(frame) != (end - start).days * 1440` -> `... and ...`.

    527,040 bars, but not the grid: minute 1,000 is missing (a gap, so the door
    marks the read partial) and an extra bar opens half a minute after minute
    5,000, so the count is still 366 x 1440."""
    summarize, root = _relocated(tmp_path, monkeypatch)
    grid = pd.date_range(YEAR, periods=MINUTES_2020, freq="1min")
    extra = pd.DatetimeIndex([YEAR + timedelta(minutes=5000, seconds=30)])
    times = grid.delete(1000).append(extra).sort_values()
    assert len(times) == MINUTES_2020
    store_bars(root, KEY, _minutes(MINUTES_2020, times))
    with pytest.raises(ValueError, match="Incomplete Bitstamp clock grid in 2020"):
        summarize()

"""B22B: the `research` survivors G2's sabotage run marked "test owed" (11 rows, all closed).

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
the downloaded file) are closed by the last four tests. ``stage`` reads a fixed
folder outside the repository, so, under the one exception the spec makes to
README rule 5 (B22B Deliver 5, amended 30 Dec, option (c)), those tests patch
exactly four names of that module with ``monkeypatch``: ``INBOX`` and ``ROOT``
(temporary folders), ``PINS`` and ``load_bitstamp_minute``. ``stage`` itself
runs as delivered. No other test in this file patches anything.
"""

from __future__ import annotations

import importlib
import shutil
import sys
import types
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import chronos2.research.bitstamp_results as real_results
from chronos2.oceanus.door import DataIntegrityError
from chronos2.oceanus.loaders._common import LoadResult
from chronos2.oceanus.loaders.bitstamp_minute import KEY
from chronos2.oceanus.schema import BAR_COLUMNS
from chronos2.oceanus.store import load_stored, store_bars
from chronos2.research import bitstamp_input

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


# --- research/bitstamp_input.py lines 24, 25, 27 and 28 (amended 30 Dec, option (c)) ---
# The one exception to README rule 5 (spec, Deliver 5): these tests patch, with
# monkeypatch only, the module's INBOX, PINS, ROOT and load_bitstamp_minute, and
# nothing else. INBOX and ROOT are temporary folders. stage() runs as delivered.

def _staged(tmp_path, monkeypatch, pin=None, loader=None):
    """A five-minute Bitstamp-layout file for 2020 in a temporary inbox, staged
    into a temporary store; PINS holds only 2020, pinned to ``pin`` or, by
    default, to the file's own fingerprint."""
    inbox, root = tmp_path / "inbox", tmp_path / "data" / "b21"
    inbox.mkdir()
    start = int(YEAR.timestamp())
    lines = ["timestamp,open,high,low,close,volume"]
    lines += [f"{start + 60 * k},7000.0,7001.0,6999.0,7000.5,1.0" for k in range(5)]
    path = inbox / "bitstamp_btcusd_1min_2020.csv"
    path.write_text("\n".join(lines) + "\n")
    digest = sha256(path.read_bytes()).hexdigest()
    monkeypatch.setattr(bitstamp_input, "INBOX", inbox)
    monkeypatch.setattr(bitstamp_input, "ROOT", root)
    monkeypatch.setattr(bitstamp_input, "PINS", {2020: digest if pin is None else pin})
    if loader is not None:
        monkeypatch.setattr(bitstamp_input, "load_bitstamp_minute", loader)
    return path, digest, root


def test_a_file_matching_its_pin_is_loaded(tmp_path, monkeypatch, capsys):
    """Closes `bitstamp_input.py:24`, comparison 1:
    `sha256(path.read_bytes()).hexdigest() != expected` -> `==`.

    A file whose fingerprint matches its pin goes through the real loader into
    the temporary store without an error."""
    _, digest, root = _staged(tmp_path, monkeypatch)
    bitstamp_input.stage()
    assert capsys.readouterr().out.split() == ["Bitstamp,", "not", "Kraken", "2020", "5", digest]
    assert len(load_stored(root, KEY)) == 5


def test_a_file_not_matching_its_pin_is_refused_before_loading(tmp_path, monkeypatch):
    """Closes `bitstamp_input.py:25`, remove raise:
    `raise ValueError(f"Bitstamp SHA-256 mismatch for {year}")` -> `pass`.

    A file whose fingerprint doesn't match its pin is refused, and the loader
    is never called."""
    calls = []
    _staged(tmp_path, monkeypatch, pin="0" * 64, loader=lambda *a, **k: calls.append(a))
    with pytest.raises(ValueError, match="Bitstamp SHA-256 mismatch for 2020"):
        bitstamp_input.stage()
    assert calls == []


def test_a_load_reporting_the_pin_finishes(tmp_path, monkeypatch, capsys):
    """Closes `bitstamp_input.py:27`, comparison 1: `loaded.sha256 != expected` -> `==`.

    A load that reports the pinned fingerprint finishes without an error."""
    seen = []

    def loader(path, *, root):
        seen.append((path, root))
        return LoadResult(None, 5, sha256(path.read_bytes()).hexdigest(), "snapshot")

    path, digest, root = _staged(tmp_path, monkeypatch, loader=loader)
    bitstamp_input.stage()
    assert seen == [(path, root)]
    assert capsys.readouterr().out.split()[-1] == digest


def test_a_load_reporting_another_fingerprint_is_refused(tmp_path, monkeypatch, capsys):
    """Closes `bitstamp_input.py:28`, remove raise:
    `raise ValueError(f"Bitstamp file changed during load for {year}")` -> `pass`.

    The file matches its pin when checked, but the load reports another
    fingerprint (as if the file changed in between): refused, nothing printed."""
    _staged(tmp_path, monkeypatch, loader=lambda path, *, root: LoadResult(None, 5, "f" * 64, "s"))
    with pytest.raises(ValueError, match="Bitstamp file changed during load for 2020"):
        bitstamp_input.stage()
    assert capsys.readouterr().out == ""

```yaml
id: B23
title: "Spike prep: pinned NautilusTrader in its own uv project, Kraken bars into its catalog, v1's MA crossover as a Nautilus strategy"
size: M
model: sonnet
who: founder          # by hand on the founder's Mac: the real Kraken file can't be in this public repo
needs: [G2]
ticks: 3
touches:
  - v2/spike/pyproject.toml                             # new: its own uv project; nautilus_trader==1.231.0, chronos2 by path
  - v2/spike/uv.lock                                    # new
  - v2/spike/.gitignore                                 # new: data/ and the catalog never committed
  - v2/spike/README.md                                  # new: how to install and run, what the spike is
  - v2/spike/src/chronos_spike/__init__.py              # new
  - v2/spike/src/chronos_spike/catalog.py               # new: door bars -> Nautilus bars -> ParquetDataCatalog, and the counts
  - v2/spike/src/chronos_spike/ma_crossover.py          # new: v1's MA crossover as a Nautilus Strategy
  - v2/spike/src/chronos_spike/run_real.py              # new: the founder's run on the real Kraken file
  - v2/spike/tests/test_catalog.py                      # new
  - v2/spike/tests/test_calendar_edges.py               # new
  - v2/spike/tests/test_ma_crossover.py                 # new
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []   # v2/pyproject.toml is unchanged. The spike's own project adds nautilus_trader==1.231.0 (see "The library" below)
```

# B23 — Spike prep

*Phase 2 opens with G2 (#237). This is the first of the NautilusTrader spike's builds (master doc §9 step 3; V2-D04). It proves the engine installs, reads our data and runs v1's test strategy. B24 compares it with v1 and checks the fills, and B25 plugs in our costs. Files touched: 12, all new except BUILD_NOTES.*

*Amended 30 Dec 2026, after installing 1.231.0 and running it. Three additions, all stricter: the spike uses v2's exact library versions, its files follow v2's lint rules, and its tests must be run by a second session before the merge.*

## Why

NautilusTrader is the engine front-runner, final only after the spike passes (V2-D04). Before any criterion can be tested, three things must hold:
- a pinned Nautilus installs beside v2 without leaking into `chronos2`;
- our bars reach its data catalog unchanged;
- v1's milestone strategy runs on it.

**Why a separate uv project** (the card; V2-D45): `v2/spike/` has its own `pyproject.toml` and `uv.lock`. Nautilus never enters `chronos2`'s dependencies or lock, so dropping the spike later means deleting one folder.

**Why `who: founder`:** the data. The repository is public, and Kraken's terms license its data "only for your own benefit" and restrict making it "available to any third party" [Certain — read, kraken.com/legal/global-terms §8–9, 29 Dec]. So the real file stays on the founder's Mac, and the real-data check runs there.

**Not a reason: the library.** A pull request touching `v2/spike/` can't merge without the founder, whoever builds it. CODEOWNERS' default line (`*  @vedantgautam1`) makes the founder its owner, and `chain.py`'s `merge_blocker` refuses any founder-owned path [Certain — read, v2-build's `.github/CODEOWNERS` and `v2/tools/loop/chain.py`, 29 Dec].

## The library (checked 29 Dec against PyPI and the docs, not memory)

- **`nautilus_trader==1.231.0`** (approved by the founder at this pin, 29 Dec): the latest stable release (2 Aug 2026), LGPL-3.0-or-later, Requires-Python `>=3.12,<3.15`. It has cp314 wheels for `manylinux_2_35_x86_64`, `manylinux_2_35_aarch64` and `macosx_26_0_arm64`, and no Intel-Mac wheel [Certain — read, pypi.org/project/nautilus_trader, 29 Dec].
- **Not `2.0.0rc12`** (26 Dec), a pre-release. **The docs at nautilustrader.io/docs/latest now describe the 2.x line**, and the installation page says 1.x (1.231.0) supports Python 3.12–3.14 [Certain — read]. So every Nautilus behaviour this spike relies on is **checked by running it on 1.231.0**, never taken from the 2.x docs. Each one goes in the report tagged [Certain — run].
- Python 3.14, as v2 (V2-D45). The founder's Mac (macOS 26, Apple Silicon), GitHub's `ubuntu-24.04` (glibc 2.39) and the VPS (Ubuntu 24.04) all take the wheels.
- `chronos2` is a path dependency of the spike project (`{ path = "..", editable = true }`), so the spike reads bars through the door and costs through `chronos2.costs`, exactly as v2 does.
- **v2's versions, pinned.** A fresh lock would take pandas 3.1.2 and pyarrow 27.0.0 where v2 has 3.1.1 and 26.0.1. So `[tool.uv] constraint-dependencies` pins every package `chronos2` needs at run time to the version in `v2/uv.lock`: today numpy 2.5.5, pandas 3.1.1, psycopg and psycopg-binary 3.3.9, pyarrow 26.0.1, scipy 1.18.1, and python-dateutil and tzdata at theirs. With these pins the project locks and installs on the founder's Mac, `ml4t-backtest==0.2.0` (B24) included [Certain — run, 30 Dec].

## The file from the founder

**Kraken's hourly (60-minute) OHLCVT CSV for the pair `XBTUSD`**, from Kraken's "Downloadable historical OHLCVT" set:
- the full archive `Kraken_OHLCVT_Full.zip`, history through 30 Sep 2026, five parts at `assets.kraken.com/marketing/institutions/`, reassembled SHA-256 `bc273e9027470b07d790a7fa4df9bb43f0dfc527c20c6ecae48402e123e7b1c7` [Certain — read, support.kraken.com article 360047124832, 29 Dec];
- no header row; columns timestamp, open, high, low, close, volume, trades; only intervals with trades [Certain — read]. This is B15's `kraken_ohlcvt` layout. B15 marked it unverified against a real file (`VERIFIED_AGAINST_REAL_FILE = False`), and this build's real run is the first check.

The founder puts the CSV anywhere outside the repository and passes its path to `run_real.py`. The CSV's name inside the archive isn't documented, so the founder names whichever file is `XBTUSD` at 60 minutes. It is never committed (`v2/spike/.gitignore`).

**The window:** `[2023-01-01T00:00:00Z, 2025-01-01T00:00:00Z)`. It is wholly before BTC's seal (V2-D38, 1 Apr 2026), and the door refuses anything sealed.

## Read first

- Master doc §9 step 3 (the six criteria), V2-D04, V2-D43, V2-D45.
- `BUILD_NOTES.md` §5: the 24/7 edge trap, the macOS wheel note, "pin the version".
- v1 `src/chronos/strategies/ma_crossover.py`: the strategy to re-implement, read only. v2 never imports `chronos`.
- `v2/src/chronos2/oceanus/loaders/kraken_ohlcvt.py`, `oceanus/door.py` (B14, B15, B22A).
- Nautilus 1.231.0's own source and examples for `ParquetDataCatalog`, `BarType`, `Bar`, `Strategy`, `BacktestEngine`, `CurrencyPair`. Use the installed package, not the 2.x docs.

## Deliver

1. **`v2/spike/` as its own uv project.** `requires-python = ">=3.14,<3.15"`. Its dependencies are `nautilus_trader==1.231.0` and `chronos2` by path, with `pytest` and `ruff` in a dev group. `uv lock` is run on the Mac and the lock committed. It has **no `[tool.ruff]` section**, so v2's lint applies: CI's `ruff check .` runs from `v2/` and covers `v2/spike/` too. `README.md` covers how to install (`cd v2/spike && uv sync --frozen`), how to test (`TZ=UTC uv run pytest -q`), what each module is, and that nothing here is imported by `chronos2`.
2. **`catalog.py`**:
   - `door_bars_to_nautilus(frame, bar_type, price_precision, size_precision) -> list[Bar]`. A door frame is open-stamped, and Nautilus wants `ts_init` at the bar's **close**. So `ts_event = ts_init = open + interval`. This is the one place that shift happens, and the report says so.
   - `write_catalog(path, instrument, bars)` and `count_bars(path, bar_type, start, end) -> int`. `count_bars` counts what the catalog returns for `[start, end)`. There's no documented count method, so it counts the query's result.
   - The instrument is `XBTUSD.KRAKEN` as a `CurrencyPair` (BTC/USD spot). Its precisions are fitted to the data: `price_precision` 1, `size_precision` 8, unless the real file's decimals show otherwise. If they do, that is recorded, not halted on.
3. **`ma_crossover.py`**: v1's logic on Nautilus.
   - Long-only spot. Fast MA of the last `fast` closes against the slow MA of the last `slow` closes, from closed bars only.
   - Buy with `fraction` of free quote balance, quantised down to 1e-8 BTC, when fast > slow and flat. Sell everything when fast < slow and long. Otherwise nothing.
   - Defaults `fast=20`, `slow=50`, `fraction=0.95`, as v1. `0 < fast < slow` or it raises.
4. **`run_real.py`** (the founder runs it on the Mac): `uv run python -m chronos_spike.run_real --kraken-csv <path>`. It:
   - loads the CSV through B15's loader into a temporary door root;
   - reads the window through the door, writes the catalog under `v2/spike/data/`, and prints both counts;
   - runs the MA strategy on 1.231.0 over the window, with zero fees (B24 compares, B25 prices);
   - prints the number of fills, the first and last fill (time, side, quantity, price) and the final balance;
   - writes the same to `v2/spike/data/b23-real-run.json`. That file is not committed: the report quotes it.
5. **BUILD_NOTES §5:** what the install did on each platform, the open-to-close timestamp shift, and each Nautilus behaviour found by running it.

## Steps

1. The tests below (red).
2. The project, its lock, `catalog.py` → the catalog and edge tests green.
3. `ma_crossover.py` → the strategy tests green.
4. `run_real.py`, then **the founder runs it on the Mac** with the Kraken file. The report quotes its output.
5. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

All on synthetic bars made in the tests, except the last item. The spike's tests run from `v2/spike/` (`TZ=UTC uv run pytest -q`). v2's own suite, lint and guards must pass from `v2/` as always.

- **Install:** `uv sync --frozen` in `v2/spike/` succeeds on Python 3.14 on the Mac (macOS 26, arm64), and on Linux x86_64 (GitHub `ubuntu-24.04` or the VPS). `python -c "import nautilus_trader; print(nautilus_trader.__version__)"` prints `1.231.0` on both. The report quotes both.
- **The same versions as v2** (`test_catalog.py`): the test reads `v2/uv.lock` and `v2/spike/uv.lock`, walks `chronos2`'s run-time dependencies, and fails if any has a different version in the two.
- **Lint:** `uv run ruff check .` from `v2/` passes with the spike's files in place.
- **Bar counts equal the door's** (`test_catalog.py`): 500 synthetic hourly bars through B15's loader into a temporary door root. The door's frame for `[start, end)` and `count_bars` for the same `[start, end)` give the same count. The same holds for a sub-window starting and ending mid-series, and for a series with 7 missing hours.
- **Open and close stamps:** the first Nautilus bar's `ts_init` equals the door's first open plus one hour, exactly in nanoseconds. Its OHLCV equal the door's as Decimal strings at the chosen precisions.
- **The 24/7 edges** (`test_calendar_edges.py`): a backtest whose data starts on Saturday 2024-03-02 00:00 UTC and ends on Sunday 2024-03-10 23:00 UTC completes, with every bar delivered to the strategy. So does one across a missing Friday 22:00–23:00 UTC hour, Coinbase's 17:00–18:00 ET pause in winter (BUILD_NOTES §5). The strategy counts bars received, and it equals bars written.
- **The strategy** (`test_ma_crossover.py`): on a down-then-up series built as v1's milestone test builds it (`TrendingFake`: 200 bars, `fast=5`, `slow=20`, `fraction=0.9`), the first fill is a buy after the golden cross, and the position never goes negative. On a series that falls, rises, then falls again, it also sells the whole position after the death cross and ends flat. With `fast >= slow` it raises. On a flat series it never trades.
- **The real file** (the founder's run, step 4): the counts printed by `run_real.py` for the window are equal (door = catalog), and the run completes. Only the report records this. CI can't run it, because the file isn't in the repository.

## Not in this build

Comparing with v1, the fill tests and ml4t-backtest (B24). Costs in the engine (B25). IBKR (B26). The spike's tests in CI: they need a workflow change, which is founder-owned (`.github/`). Until then, **nothing on GitHub runs them**, so before the founder merges, a session that didn't build it runs them on the Mac at the pull request's head commit. It posts the commit, the command and the last line of the output on the pull request. No such comment, or any failure: no merge.

## Halt if

- `nautilus_trader==1.231.0` won't install on Python 3.14 on either platform. Report the error; don't switch versions or Python.
- The real file's layout differs from B15's loader, for example a header row or millisecond timestamps. Report it; B15's loader changes in its own build.
- Bar counts differ between door and catalog.
- A package can't be held at v2's version. Report which one; don't loosen the pin.
- Anything would need `v2/pyproject.toml` or `v2/uv.lock` to change.

## For the gate

Nautilus's install on both platforms. The real-file counts. Whether B15's Kraken layout held on a real file (a later build can set `VERIFIED_AGAINST_REAL_FILE` with evidence). Nautilus behaviours found by running 1.231.0.

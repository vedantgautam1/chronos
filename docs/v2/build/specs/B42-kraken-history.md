```yaml
id: B42
title: "Load the full Kraken 1-minute history; real-file check of the loader"
size: S
model: haiku
who: founder          # by hand on the founder's Mac: the files are there and may not leave it
needs: [G2]
ticks: 2
touches:
  - v2/src/chronos2/oceanus/loaders/kraken_history.py   # new: check, load, report
  - v2/src/chronos2/oceanus/loaders/kraken_ohlcvt.py    # the flag, and the layout's tag in the docstring
  - v2/tests/oceanus/loaders/test_kraken_history.py     # new
  - v2/tests/oceanus/loaders/evidence/kraken_ohlcvt.json  # new
  - v2/tests/oceanus/loaders/test_kraken_loader.py      # may_modify: one assertion
  - v2/tests/oceanus/loaders/test_loader_evidence.py    # may_modify: one assertion
  - docs/v2/COMPONENTS.md                               # §1, the Kraken row
  - docs/v2/BUILD_NOTES.md                              # §4: what the real files showed
may_modify_tests:
  - v2/tests/oceanus/loaders/test_kraken_loader.py      # test_the_real_file_flag_starts_false: False becomes True
  - v2/tests/oceanus/loaders/test_loader_evidence.py    # test_both_flags_are_false_until_a_real_file_is_checked: [False, False] becomes [True, False]
adds_dependencies: []
```

# B42 — Load the full Kraken 1-minute history

*From the card in `BUILD_CARDS.md`. Files touched: 8, exactly S's cap. Written 31 Dec 2026 after checking the real files on the founder's Mac.*

***Draft.** The trial on the real files was stopped part-way when the founder paused this work. "Tried on 31 Dec" says what ran and what didn't.*

## Why

Every real result depends on this history, and no Kraken file has been loaded yet. The layout B15 coded came from a support page, so its flag `VERIFIED_AGAINST_REAL_FILE` is still `False`.

## Two rules above everything else

1. **The data stays on this Mac.** Kraken licenses it for the holder's own benefit only (B23's spec, which read the terms), and the repository is public. No file, row, price or volume enters the repository, a report, a pull request, a log on GitHub or an outside service. File names, SHA-256s, row counts, times and gap counts may.
2. **No price or volume from 1 April 2026 00:00 UTC onward is ever shown,** to a person or to a session: not on screen, not in an error message, not in a file other than the store itself (V2-D38). The files hold six months of sealed bars, so nobody opens them: no `tail`, no `head`, no viewer, no notebook.

**Two places in today's code would break rule 2** [Certain — read]:
- `load_candles` puts the prices of an impossible bar in its `LoaderError`.
- `validate` puts both closes in an outlier's message. `clean` puts all five numbers in its own.

The new module handles both (Deliver 1). The door is safe: it refuses any read past the seal before touching the store.

## The files

In `~/kraken-data`, with `SHA256SUMS.txt`. All 14 files matched it on 31 Dec [Certain — run]. This build uses two:

| | `XBTUSD_1.csv` | `ETHUSD_1.csv` |
|---|---|---|
| SHA-256 | `4e4f3fea9de2655e8da4751efbbf72c4c319447c337adf079c1bcd70a0c91e17` | `32c972ca99523a18cccbe55b55b6d9e41097eba13e05b12dfe406c6c5b7b9ae2` |
| Rows | 5,029,226 | 4,521,632 |
| First bar opens | 2013-10-06 21:34 UTC | 2015-08-07 14:03 UTC |
| Last bar opens | 2026-09-30 23:59 UTC | 2026-09-30 23:59 UTC |
| Rows before the seal | 4,765,864 | 4,259,942 |
| Rows from the seal on | 263,362 | 261,690 |
| Holes before the seal | 263,179 | 440,700 |
| Minutes missing in them | 1,799,242 | 1,340,815 |
| Outliers before the seal (a close more than 25% from the last one) | 8 | 55 |

Rows per year, from each file:

| Year | XBTUSD | ETHUSD |
|---|---|---|
| 2013 | 8,825 | — |
| 2014 | 12,140 | — |
| 2015 | 17,785 | 1,834 |
| 2016 | 140,433 | 92,482 |
| 2017 | 430,414 | 361,987 |
| 2018 | 455,046 | 414,625 |
| 2019 | 466,937 | 376,492 |
| 2020 | 496,855 | 431,274 |
| 2021 | 520,026 | 511,935 |
| 2022 | 520,793 | 473,608 |
| 2023 | 522,946 | 461,093 |
| 2024 | 520,917 | 493,731 |
| 2025 | 523,238 | 512,006 |
| 2026, to 30 Sep | 392,871 | 390,565 |

All counted on 31 Dec by a separate script that uses neither B15's loader nor its checks, and prints no price [Certain — run]. They are this build's known answers.

- **The layout holds:** no header, seven columns, whole-second times on the minute, no duplicate, no backwards step, no impossible bar.
- **The early years are thin.** 2013 to 2015 hold a few percent of all minutes, and ETH's 2015 about 1%. Kraken leaves out minutes with no trade. Nothing is filled.

## Read first

- V2-D38, `BUILD_NOTES.md` §1 and §4, `COMPONENTS.md` §1 "Kraken".
- `oceanus/loaders/_common.py`, `kraken_ohlcvt.py`, `oceanus/door.py`, `validate.py`. `tests/oceanus/test_boundary.py`: only the door and `loaders/` may import the store.

## Deliver

1. **`loaders/kraken_history.py`,** run as `python -m chronos2.oceanus.loaders.kraken_history --folder ~/kraken-data --root <store>`. No default for either. In this order:
   - **Refuse a repository.** If `--folder` or `--root`, or any folder above either (links resolved), holds a `.git`, stop: nothing is read or written.
   - **Check both files before loading either.** Each file's SHA-256 must equal the one in `SHA256SUMS.txt` and the one above, which is pinned in the module. A missing file, a missing line or a mismatch stops it.
   - **Load each** through `load_kraken_ohlcvt` as `XBTUSD` and `ETHUSD`, 1 minute, one after the other.
   - **Report** (below).
   - **Any error raised while loading or reading** ends in one line naming the file, the error's type and, for a `LoaderError`, the row number and the kind of problem. Never its text, and never a traceback (`raise SystemExit(...) from None`).
2. **The report,** printed and written to `<root>/reports/kraken/`:
   - `summary.json`, per file: name, SHA-256, rows, first and last open, rows per year, rows before the seal and from it on, snapshot hash, version, holes, missing minutes, the three longest holes before the seal, outliers before the seal (count and times).
   - `gaps_<pair>.csv`: every hole before the seal, one per line: start, end (half-open), minutes missing.
   - **Where each number comes from:** everything about bars before the seal is read back through `get_bars(..., purpose="research")` from the first bar to the seal, **one calendar year per call**. A hole that crosses a year's end comes back as two that touch, so touching holes are joined before anything is counted. Of the sealed part, only two things are reported: how many rows there are (the file's rows less those read back) and the last open time (`available_range`).
   - Rows per year for 2026 are split at the seal.
   - Outliers come from `validate` on the frame the door returned, using `at` only, never `message`.
3. **The evidence:** `evidence/kraken_ohlcvt.json` with B15's seven required keys, for `XBTUSD_1.csv`, plus the same facts for `ETHUSD_1.csv` under `also_checked`. `checked_by` names the session and the founder's Mac. Then `VERIFIED_AGAINST_REAL_FILE = True`, and the docstring's [Likely] becomes [Certain — run] with the date.
4. **Two existing assertions change,** because they say the flag is still false. The functions keep their names (the `earlier-tests` check refuses a renamed function), with a comment saying why. The rule that a true flag needs its evidence file isn't touched.
5. **`COMPONENTS.md`** §1: the Kraken row says the loader met real files, and when. **`BUILD_NOTES.md`** §4: the layout confirmed, the thin early years, the load's time and memory, and the two messages that print prices.

## Steps

1. `test_kraken_history.py`, on synthetic files only, committed red.
2. The module → green.
3. **The founder's Mac:** run it on the real files into the store, then run it a second time. The session reads only what the module prints.
4. The evidence, the flag, the two assertions, the two documents. The report, CHANGELOG, status `needs_review`.

## Known answers and checks

On synthetic files. Each has bars on both sides of the seal, and every sealed bar's prices and volume carry a marker number that appears nowhere else:

- Two good files: both load, and the report's counts, holes and times are the ones the test planted, one hole across a year's end included.
- **The marker never appears** in stdout, stderr or any file under `reports/`: for good files, with an outlier planted after the seal, and with an impossible bar after the seal (that one also loads nothing and exits non-zero). The same impossible-bar case run on `load_kraken_ohlcvt` directly does show the marker in its error, so the test is seen to be able to fail.
- No price or volume from before the seal appears there either.
- One byte changed in the second file: refused before the first is loaded, and the store is still empty. The same for a file missing from the folder, or from `SHA256SUMS.txt`.
- `--root` or `--folder` inside a folder with `.git`, or reached through a link into one: refused, nothing written.
- A second run: no new version, the same snapshot hashes, the same report.
- `get_bars` for research past the seal, on the loaded series: `SealedDataError`.

**On the real files (step 3),** quoted in the report:
- Every figure in the two tables above, exactly.
- The holes in each `gaps_<pair>.csv` number 263,179 and 440,700, and their minutes add up to 1,799,242 and 1,340,815.
- The second run writes nothing, and the snapshot hashes are unchanged.
- `git status` in every checkout on the Mac shows no data file.

**Tried on 31 Dec** with B15's loader as it is, in a throwaway store [Certain — run]:

- **`XBTUSD_1.csv` loaded:** 419 seconds and 3.4 GB of memory at peak, on a busy Mac. The stored version is 146 MB.
- **Reading all of it back through the door in one call hadn't finished** after about ten more minutes, when it was stopped. The likely cause [Likely — read, not measured]: `door._gap` searches every bar again for each hole, and there are 263,179 holes. ETH has 440,700. So Deliver 2 reads one year at a time.
- **Not tried:** loading `ETHUSD_1.csv`, the yearly reads, the refusal past the seal on the real series, and the second load. Before this spec leaves draft, they should be.

**Existing tests this breaks:** the two assertions of Deliver 4, no others.

## Not in this build

- The 5-minute to daily files. B23 uses the hourly one by itself.
- Kraken's trade files (B36). Filling a hole, or removing an outlier.
- Making the loader or the door faster.
- Deciding from which year the history is good enough for research. That belongs to the research spec that uses it.

## Halt if

- A real figure differs from the tables above, by even one row.
- Anything from the seal onward was shown. Say what and where it was shown, without repeating it.
- The Mac has under 5 GB of disk free, or the load runs out of memory.
- Another existing test would have to change.

## For the gate

`COMPONENTS.md` §1: Kraken loaded. The status board: Oceanus has real history. For the founder: how thin the early years are, before any research window is chosen.

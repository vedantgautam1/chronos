```yaml
id: B22B
title: "The tests G2's sabotage run found missing: the 183 product survivors marked 'test owed' and the 18 in the guards and the loop (V2-D66)"
size: M
model: opus
who: loop             # level 3 (it adds files under v2/tests/tools/): it merges only with the founder's approval
needs: [B22A]
ticks: 3
touches:
  - v2/tests/core/test_g2_owed_core.py                  # new: each name distinct, because the test folders aren't packages and pytest imports by file name
  - v2/tests/costs/test_g2_owed_costs.py
  - v2/tests/stats/test_g2_owed_stats.py
  - v2/tests/slippage/test_g2_owed_slippage.py
  - v2/tests/moirai/test_g2_owed_moirai.py
  - v2/tests/oceanus/test_g2_owed_oceanus.py
  - v2/tests/mnemosyne/test_g2_owed_mnemosyne.py
  - v2/tests/fixtures/test_g2_owed_fixtures.py
  - v2/tests/research/test_g2_owed_research.py
  - v2/tests/tools/guards/test_g2_owed_guards.py
  - v2/tests/tools/loop/test_g2_owed_loop.py
  - docs/v2/build/sabotage/G2-owed-closed.md            # new: every survivor, the test that now catches it
may_modify_tests: []
adds_dependencies: []
```

# B22B — The owed tests

*Amended 30 Dec 2026: the founder's answer to B22B's halt, **option (c)**: "Spec change: let a test point the Bitstamp script's inbox folder at a temporary folder, closing the four rows, and accept the larger size."*
- *In `test_g2_owed_research.py` only, tests may patch `INBOX`, `PINS`, `ROOT` and `load_bitstamp_minute` in `research/bitstamp_input.py`, to close its lines 24, 25, 27 and 28 (Deliver 5). No other patching, and no product code changes.*
- *The build's current size is accepted: 1,145 lines of test code, 1.9 times M's cap. Going over a line cap is recorded, not a halt (V2-D54). The file cap still halts.*

*The founder's decision on the G2 write-up, 27 Dec (O-30 option (b), V2-D66): the owed tests in their own build, alongside B43. Only tests: no product code, guard or loop code changes.*

## Why

The G2 auditor made 1,028 small deliberate changes to the product code. The tests noticed 728. Of the 300 they missed, **183 need a test**, most of them refusals of bad input that exist but are never exercised. The one that matters most: the slippage charge (`costs/model.py` line 80) could be divided instead of multiplied, and every product test would still pass.

In the guards and the loop, outside B22's reach, a draw of 80 changes left **18 that need a test**. Four of those matter most:
- a move of `main` that brings no new gate report;
- a `gate/` branch aimed at `main`;
- an earlier-tests run that crashes without naming a failure;
- a pull request from a fork.

Each one is listed, with its file, line and change, in `docs/v2/build/gates/G2-sabotage.md` [Certain — read].

## Read first

- `docs/v2/build/gates/G2-sabotage.md`: every row marked **test owed**.
- `v2/tools/sabotage/` (B22's change-maker), and `docs/v2/build/sabotage/G2-stats.md` for how a run is made.
- For each folder, the module the survivors are in, and that folder's existing tests (to reuse their helpers, never to edit them).

## Deliver

1. **One test per owed survivor, or one test that catches several.** Every row marked **test owed** in `G2-sabotage.md` gets a test that fails with that row's change applied and passes without it.
   - Each goes in the new file `touches` names for its folder (`v2/tests/costs/test_g2_owed_costs.py`, `v2/tests/tools/guards/test_g2_owed_guards.py`, …), beside that folder's existing tests, so it can use that folder's fixtures, such as the trial store's database. **Every name is different:** the test folders aren't Python packages and pytest's default import mode imports each file by its bare name, so two files called `test_g2_owed.py` stop the whole suite collecting (Codex reproduced it, #233).
   - Each test names the row it closes (file, line, change) in its docstring.
2. **The proof, row by row.** B22's change-maker applies each owed row's change again, by file, line and operator, and runs the new tests on it. The tool is used as it stands; any driver this build writes lives in the test folder or the report, never in `v2/tools/`.
   - Every owed row must now be caught.
   - The guards and the loop are outside B22's tool. For their 18 rows, a small driver in `test_g2_owed_guards.py` and `test_g2_owed_loop.py` applies each change to a temporary copy, never to the repository.
3. **`docs/v2/build/sabotage/G2-owed-closed.md`:** every owed row, and the test that now catches it, with the run's output summary. A row whose change turns out to make no difference after all (an equivalent mutant) is listed with the reason. It gets no test, and the auditor's answer is not changed silently.
4. **The slippage multiplier first:** a test on `costs/model.py` line 80 that fails when `*` becomes `/`, using B16's hand-worked trade (slippage 0.18).
5. **The four Bitstamp rows (amended 30 Dec, option (c)):** `research/bitstamp_input.py` lines 24, 25, 27 and 28, the two fingerprint checks on the downloaded price files. `stage()` reads one fixed folder outside the repository, so a test can't reach them otherwise.
   - **The one exception to README rule 5:** in `v2/tests/research/test_g2_owed_research.py`, and in no other file, a test may patch these four names of that module: `INBOX`, `PINS`, `ROOT` and `load_bitstamp_minute`. Each patch is undone when its test ends (`monkeypatch`). **No other patching.** The one existing test in `v2/tests/oceanus/test_g2_owed_oceanus.py` that temporarily replaces Python's own `Path.iterdir`, to stage a second writer, is allowed and stays as it is; everything else stays banned.
   - `INBOX` and `ROOT` point at temporary folders, so a test never reads or writes the real inbox or `data/`.
   - The checks themselves run as delivered: `stage()` is called, never copied or edited.
   - `G2-owed-closed.md` then lists the four rows as caught, and its driver no longer expects them to be open.

## Steps

1. Read every owed row; group them by module.
2. Write the tests folder by folder: each test is red on its mutant and green on the real code.
3. The row-by-row run (Deliver 2).
4. `G2-owed-closed.md`, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- `costs/model.py:80`, `*` → `/`: caught. B16's worked trade gives slippage `0.18`, not a division.
- `timeutil.py:47`, `start >= end` → `start > end`: caught (an empty range is refused).
- `timeutil.py:55`, `start <= ts` → `start < ts`: caught (a time exactly at a range's start is inside it).
- `research/bitstamp_input.py` (amended 30 Dec), each caught with its row's change applied:
  - line 24, `!=` → `==`: a file whose fingerprint matches its pin is loaded without an error;
  - line 25, `raise` → `pass`: a file whose fingerprint doesn't match its pin → `ValueError`, "SHA-256 mismatch", and the loader is never called;
  - line 27, `!=` → `==`: a load that reports the pinned fingerprint finishes without an error;
  - line 28, `raise` → `pass`: a load that reports another fingerprint → `ValueError`, "changed during load".
- The four that matter in the guards and the loop are each caught:
  - a move of `main` with no new `G<n>-report.md` → `branch_kind` fails;
  - `gate/g9` into `main` → refused;
  - earlier-tests crashing without naming a failure → a failure, not a pass;
  - a pull request from a fork → `branch_kind` fails.
- The full suite passes; no existing test file changed (`frozen_files` passes).
- The number of owed rows closed, plus those shown equivalent, equals 183 + 18. No row is left open.

## Not in this build

Any change to the code under test. A failing new test that reveals a real defect is a finding: halt, don't fix it here. Survivors marked **covered** or **same behaviour**. A new sabotage draw.

## Halt if

- A new test fails on the real code: that is a defect, not a missing test. Report it with the row.
- A row can't be caught without patching a module an earlier build delivered (README rule 5), beyond the four names Deliver 5 allows.
- The build would touch more files than M's cap (14). **Going over a line cap is not a halt** (V2-D54; amended 30 Dec): the current size is accepted, and the report records the final figure and the multiple.
- The row-by-row run takes more than about 30 minutes on the runner.

## For the gate

`G2-owed-closed.md`. G3's auditor re-runs the same draw (seed 2) and should find no owed survivor left.

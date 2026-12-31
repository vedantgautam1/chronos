# CHANGELOG — what was done, when

Dated work log. **Decisions** and their reasons live in `CHRONOS_V2.md` §10 (and what we won't do in §11); this file records the **work**: what changed, where, and what it was based on. Newest first. Every session adds an entry (CHRONOS_V2 §14 rule 7).

---

## 31 Dec 2026 — B04L: a fix names the finding it fixes, so a fixed P0/P1 no longer halts a finished build; drafted specs are reviewed by the director, not Codex

Built by hand on Opus (`who: founder`), branch `claude/b04l`, stacked on `claude/b04h`. Report: `docs/v2/build/reports/B04L.md`.

- **`Fixes-finding: <thread id>`** in a fixing commit settles an unresolved P0/P1 when all of these hold:
  - it was raised on an earlier commit of the branch;
  - a later commit names it and changes its file;
  - the reviewer completed a review of the head;
  - nothing new is open on the head.

  The loop resolves the thread and logs the commit. Replayed, #243 now settles all four findings instead of halting. A finding nobody names stays open.
- **Both fix rounds write the line.** Claude's gets the thread ids from `v2-agent-build`, and Codex's runner writes them from the step list.
- **Drafted specs go through B04H's review and are never sent to Codex** (V2-D69). The text route never merges one, and under `SPEC_DRAFTING=review` only the founder's (a) does.
- **HANDBOOK:** who reviews what. `v2/tests/tools/` 1683 passed.

## 30 Dec 2026 — B04H: everything merges without the founder except five things

Built by hand (`who: founder`), branch `claude/b04h`, on top of B04C, B04F, B04G and B04I. Report: `docs/v2/build/reports/B04H.md`.

- **One list of the founder's five things,** the same in `level3.yaml` and `CODEOWNERS`, compared by a test. Specs, the ladder and the blueprint are off it, but for gates; the data door, fees, statistics, costs and the trial store are on it.
- **Specs, plans and docs are read by the director and merged by the script,** the founder's own tabs included. A draft or a `hold` label keeps one back. Codex isn't used on them.
- **Hand-built builds are reviewed and merged by the usual rule,** and never started or fixed by the loop.
- **Five planted traps, three times each on the real model: 15 of 15.** 60 past pull requests replayed: exactly the spec's count.
- **Works only with `AUTO_MERGE` and `DIRECTOR` both on.** No automatic undo until B04K.

## 30 Dec 2026 — V2-D69: everything merges without the founder except five things

- **V2-D69 added** to the master doc on the founder's instruction, with a pointer in V2-D57. It takes effect only as B04I, B04K, B04H and B04L are built; their specs are in #261.
- Nothing was switched on or changed in the code.

## 30 Dec 2026 — B04C: spec drafting, behind the `SPEC_DRAFTING` switch; off

Built by hand (`who: founder`), branch `claude/b04c`, pull request #246. Report: `docs/v2/build/reports/B04C.md`.

- **The loop can write a spec from a card**, so each builder has three finished specs ahead of it: Opus drafts, a script checks, Codex reviews once, and the founder approves by one letter (`review`) or the script merges what isn't level 3 (`auto`). Never past the next gate, never over the founder's own spec, never in `LADDER.yaml`.
- **Off:** neither `SPEC_DRAFTING` nor `DIRECTOR` is set. While drafting is off, the director sends one alert naming the cards that need a spec.
- **A card counts as specced once its one spec file exists**, with the ladder unchanged. Two files are an error.
- **One real draft, of B23,** on `claude-opus-5-6`: every check passed at the first attempt. It is in the report as a sample; #244's specs stand.
- **Still needed from the founder before it can be used:** the GitHub App, one check that Codex answers it, and, for `auto`, the CODEOWNERS change B04B proposed.
- **Round 2, on Codex's review:** three P1s fixed. A Codex review that never finishes now reaches the founder after an hour. A redraft must rewrite the spec file the ladder names. The founder's waiting answer to a halt wins over a merged redraft.

## 30 Dec 2026 — B04G: the level 3 list adds the fee files and the statistics, cost and trial-store code (V2-D68)

Built by hand on Opus (`who: founder`), branch `claude/b04g`, pull request #260 (built stacked on `claude/b04f`; retargeted to `v2-build` after B04F merged as #258). Report: `docs/v2/build/reports/B04G.md`.

- **`level3.yaml`:** `v2/config/venues/**`, `stats/**`, `costs/**` and `mnemosyne/**` are level 3 (3c) until the acceptance test passes; then the founder revisits the list.
- **The rows that pinned the old list:** two known answers in `test_levels.py` now 3; `costs/model.py` and `mnemosyne/lineage.py` replaced by `research/x.py` and `moirai/x.py` (renamed, not removed); the halt case on a loader; `test_chain_merge.py`'s `stats/core.py` row now blocked. New `test_levels_wider.py` (16 cases): the four paths at 3, their neighbours at 2, and a loader still merges without the founder.
- `v2/tests/tools/`: 1,257 passed as CI runs it and with git strict. The real `earlier-tests` run, against B04F's guard code, printed exactly the spec's five renames (2,076 of 2,076 names; 2,061 passed, 15 Mac-only skips).

## 30 Dec 2026 — B04I: runs that stopped for nothing no longer do

Built by hand (`who: founder`), branch `claude/b04i`, pull request #275. Report: `docs/v2/build/reports/B04I.md`.

- **Codex at its review limit holds one build, not all of them.** On 30 Dec, B46 waited a night for a review Codex had refused, and no other Claude build could go on. Now that build is held with one comment, others go on, and the loop asks again every hour. Nothing is merged without the review.
- **Claude's usage limit is a wait, not a failure.** The run is started again after the reset. No notice, and it doesn't use up the one retry.
- **Import order can no longer halt a review-only round.** A script fixes the order alone, in one commit, or changes nothing. B50 halted over this.
- **Two builds in flight can't stop the whole loop.** On 30 Dec every run failed from about 18:45 UTC, because B50, finished and only synced, counted as in flight beside B46. Now neither a synced build nor a merged one waiting for its record counts. If two really are in flight, one goes on, the other waits, and the founder is told once.

## 30 Dec 2026 — B04F: earlier-tests accepts a renamed test case in a file the spec lists

Built by hand on Opus (`who: founder`), branch `claude/b04f`, pull request #258. Report: `docs/v2/build/reports/B04F.md`.

- **The rename rule** (`earlier_tests.py`): a missing or unexpected case is accepted as a rename only in a file the base spec lists in `may_modify_tests`, with the same file and test function, and as many cases lost as gained per function. Anything else fails with today's message; renamed cases must still run and pass; a gate move has no spec, so no rename.
- **Every rename printed** (`run_all.py`) before the verdict, which says "R renamed (listed above)". With no renames the output is unchanged.
- 12 new tests in `test_earlier_tests_renames.py`; full suite 2,061 passed, 15 Mac-only skips; ruff clean.
- **Halted, then cleared:** the `scope` guard failed because the spec listed the new test with one space before `# new`, and the guards' spec reader only strips a comment after two. The founder chose option (a): the one-space spec fix (#270, merged 17:16 UTC), then `v2-build` merged into this branch. Status `needs_review` (report, "Halted").

## 30 Dec 2026 — B43A: the screener's test gaps closed; a repeated grid value no longer crashes run_grid

Built by the loop on Opus, branch `claude/b43a`, pull request #277. Report: `docs/v2/build/reports/B43A.md`.

- **New tests** (`v2/tests/screen/test_screen_gaps_b43a.py`, 13 cases) for the costs booked on a trade's entry bar, the fees of a fractional contract, the funding path and basis lookups, and the refusal of signals with missing values. All 22 sabotage changes from #269 in those groups now turn a test red.
- **Fix (Codex's P2 on #243):** `run_grid` runs a repeated grid point once instead of crashing with `UniqueViolation`; it still counts as one trial (`v2/src/chronos2/screen/run.py`).

## 31 Dec 2026 — B44 builds the look-ahead test kit; review round 2 fixes Codex's two open findings

Three tests now catch a strategy that reads the future. One re-runs it with the history cut just after each signal. One checks its indicators don't depend on how much history was loaded, and says how much they need. One nudges the bar after a sample of its entries. A quick reading of the code refuses the commonest peeks. Reports are stored for good and count only for their own window and data, with at least 30 entries. Every known answer in the spec reproduces. The build halted on 30 Dec over one figure (the spec said a 500-bar frame gives the clean fixture 12 entries; its own bars give 26). The director chose option (b): the spec now says 26 (#288), and the test asserts exactly 26. Review round 1 (tick 3 of 3) fixed Codex's three P1 findings. Entries are now counted as the positions the screening run would actually open, not the bars where an entry signal is true. A strategy's code key now covers the files it inherits code from. An infinite indicator value that differs from a finite one now fails the check instead of slipping through. Each fix has a test that was red before it. Codex then left five blocking findings open with all 3 ticks used, and the loop's script granted one more tick (option (a), #290). The session given that tick was started as a build round, which isn't handed the findings, and every other way of reading them was refused. It changed no code and halted with two options: send the build to review as it stands, so a fix round gets the findings, or run the round again with them. No tick was counted for it. The director chose (a) and the build went back to review unchanged. Review round 2 (tick 4 of 4) was handed Codex's two open P1 findings and fixed both. First, a strategy whose file is edited after it was loaded, but before its first check, can no longer borrow the edited file's code key: the kit compares the loaded code with the file and refuses until the strategy is reloaded. Second, the quick code reading no longer refuses `c.iloc[:i + 1]`, a slice that ends at the current row; `c.iloc[:i + 2]` and `c.iloc[i + 1:]` are still refused. Each fix has a test that was red before it. Status `needs_review`. [Build report](build/reports/B44.md).

## 30 Dec 2026 — B45 compares trading times with random entries

The benchmark reprices both sets of trades at bar opens with the same costs. It can stop after enough random results beat the candidate, counting ties as half. In 300 rising markets, the benchmark flagged 6% of evenly timed strategies at the 5% level. A simple test of average trade profit flagged all of them. [Build report](build/reports/B45.md).
## 30 Dec 2026 — B46 built: the sealed-look ledger (sent to review)

Built by the loop on Opus, branch `claude/b46`, pull request #251, on the founder's answer (a) to the earlier halt (spec #253). Report: `docs/v2/build/reports/B46.md`.

- **Migration `0005_sealed_looks.sql`**: `btree_gist` and six append-only, hashed, journaled tables. An exclusion constraint on member rows refuses a second overlapping look by any hypothesis in a chain (V2-D34, V2-D63). Triggers enforce the anchor, requester, one-reader and candidate rules.
- **`mnemosyne/looks.py`**: `take_look` writes the look and a member row for the whole chain in one transaction. Also `bind_reader`, `members_for`, `looks_for`, `register_series_window`, and `audit_looks`, which audits what the database can't wall.
- **The footprint's look id** on both footprints. B11's store keeps it in a side table, so B11's rows and hashes are unchanged. `audit_seal` excuses only a look's bound reader, inside its look.
- **The door** gains `get_sealed_bars`, for a look's bound reader only. `get_bars` keeps B14's signature and still refuses `sealed_look`. **`oceanus/series_join.py`** joins prices to a post-seal series by event ids, with horizon, window and 25%-coverage refusals.
- `BUILD_NOTES.md` §2 updated. 73 new tests. Over the line caps (code 1.22× Python, tests 1.40×), recorded in the report (V2-D54). Tick 2 of 3.
- **Review round 1 (tick 3 of 3), then halted.** Codex raised two P1s. Fixed: the series join could show raw sealed prices in an error message. It now checks only the bars inside its event windows, and its errors give the problem's kind and time but no prices (two new tests, red first). Halted on the other: the spec has `get_bars` take the look and trial ids, but B14's frozen test fixes `get_bars`'s parameters. Three options, the first recommended: accept `get_sealed_bars` in the spec; let B46 edit B14's test; or send the build to review as it stands.
- **The founder chose (a), and the build went to review (tick 4 of 4).** The spec was amended (#276): the door's sealed read is `get_sealed_bars`, and `get_bars` keeps B14's signature. One extra tick was granted. This session changed no code or test. It checked the code against the amended spec, re-ran the full suite, and set the status to `needs_review`. That session used the extra tick, so a further fix-review round would find no ticks left.
- **31 Dec: the ticks halt was answered (a), one more tick (#289), and the build went back to review.** Codex left two P0/P1 findings open, and the build had used all 4 ticks. This build session couldn't read the findings, because it has no GitHub access, so it changed no code or test. It re-ran the full suite (2417 passed) and set the status to `needs_review`, so the fix-review round with the findings gets the tick. It didn't count itself as a tick: 4 of 5 used.
- **31 Dec: review round 2 (tick 5 of 5), back to review.** Codex's two open P1s were round 1's two threads. The sealed-read one is settled by the spec amendment (#276): a new test reads the spec and checks the door's `get_sealed_bars` matches every place the spec names it. It fails on the spec as it was before #276 and passes on the merged spec. The sealed-price one was already fixed in round 1: its two tests fail again on the old `door.py` and pass on the current one. No code changed. Lint and the full suite (2418 passed) green. No ticks are left.

## 30 Dec 2026 — B43 merged (#243), recorded by hand; one Codex P2 left open

- **B43 merged** at 04:48 UTC (340c5e0), recorded by hand because `v2-record-merge` refuses a `halted` status (it was kept halted during the hand round while B22B ran). **One open Codex P2:** repeated values in a grid (for example `fast: [2, 2, 3]`) crash `run_grid` with `UniqueViolation`; a second run completes it. The fix comes later, in a small build.

## 30 Dec 2026 — B05O: going over a line cap is not a halt, in the builders' and reviewer's instructions (V2-D54)

Built by hand on Opus (`who: founder`), branch `claude/b05o`, pull request #247. Report: `docs/v2/build/reports/B05O.md`.

- **`AGENTS.md` § Halting and rule 10 of the three Claude builder prompts** no longer halt on "the size budget". They halt on the ticks or the file cap (BLUEPRINT 2.7); going over a line cap is stated in the report instead (V2-D54). The three builder bodies stay identical.
- **The reviewer's step 2** re-measures a line-cap overrun and checks the report states it truthfully; an overrun isn't a finding by itself, an untrue figure is.
- New test `v2/tests/tools/loop/test_line_cap_rule.py` (13 cases, red first). Ruff and guards clean.
## 30 Dec 2026 — B22B: G2's owed tests, all 201 rows closed; to review

Built by the loop on Opus, branch `claude/b22b`, in two ticks. Report: `docs/v2/build/reports/B22B.md`.

- **193 of the 201 "test owed" rows from G2's sabotage run are now caught by new tests:** 176 of 183 in the product, 6 of 7 in the guards and 11 of 11 in the loop. Each was put back into a throwaway copy, and its test was seen to fail on it. The other 8 change nothing the code does and are listed with reasons. No row is open. The slippage multiplier (`costs/model.py:80`) is caught on B16's trade (slippage 0.18). The tests are in eleven new `v2/tests/**/test_g2_owed_*.py` files, and the row-by-row record is in `docs/v2/build/sabotage/G2-owed-closed.md`. No product code changed. Full suite: 2,265 passed.
- **Halted once, in tick 1:** the four fingerprint checks on the downloaded Bitstamp files (`research/bitstamp_input.py`) couldn't be tested without patching the script's fixed folder, and the tests came to 1,145 lines (1.9× the cap). **The founder chose option (c)** (spec amended, #254). In tick 2, four tests point the script's inbox and store at temporary folders, as the amended spec allows, and catch all four. Final size: 1,188 lines of test code (2.0× M's cap), recorded under V2-D54.
## 30 Dec 2026 — B50: sizing v0 built; sent to review

Built by the loop on Opus, branch `claude/b50`, pull request #252. Report: `docs/v2/build/reports/B50.md`.

- **`chronos2.themis`:** θ and the corrected ruin formula `exp(-θD)` (the S2 bug pair asserted both ways), Kelly and the ¼ Kelly cap, a stationary block bootstrap check over B06's sampler (one fixed set of 20,000 paths, bisection to 1e-6), `size_strategy` (the smallest of the three, naming which bound), contracts with counted skips, Carver's vol targeting over √365 / √8,760, and v1's trade shuffle and drawdown (v1's 24-ordering fixture passes unchanged).
- **Bootstrap bands:** independent 0.01415 (band 0.009–0.036), clustered 0.10645 (at least 0.054).
- **`v2/config/protected/risk.yaml`** (new, founder-owned): the four risk limits, all `null`; `load_risk` in `core/protected.py`. While any is `null`, sizing refuses.
- **Halted, then answered:** B06's sampler makes paths only as long as the trade history (a halt the spec names). Sizing refuses a longer horizon; the founder chose (a), accept the refusal. A second halt (two B50 test files with their import lines out of order, so the lint check was red) was answered (a) by the founder: ruff's own import fix, no assertion touched. Lint and the full suite (2,124 tests) green; status `needs_review`.
- COMPONENTS §2 and BUILD_NOTES §3 updated.
## 30 Dec 2026 — B46: halted before any code (the footprint's look id needs two files outside `touches`)

Claimed by the loop on Opus, branch `claude/b46`, draft pull request #251. Report: `docs/v2/build/reports/B46.md`. No code or tests written. The spec says the data door's footprint gains the look id. An existing B14 test requires that footprint to match B11's, field for field (adding the field turns it red, which I ran and saw). B11's footprint and its store are outside this build's `touches`. The seal audit in that store would also report the one allowed sealed read as a breach. Halted with two options: add the two files to `touches` (recommended), or keep the look id in the ledger only.

## 29 Dec 2026 — B04B, round 2: the director passes its exam; still off

On the founder's answers: general rules for drafts and set-aside, the director reads a report's findings, and its choices are recorded as its own. Then the exam: 40 of the original 42 and 15 of 15 new cases, no level 3 case missed in three runs, on `claude-opus-5-6`. Case 15 replaced for V2-D68 and re-asked alone: right. Updated from `v2-build` after `main` moved. `DIRECTOR` is not set. Report: `docs/v2/build/reports/B04B.md`.

**Rounds 3 and 4 (29 and 30 Dec), on Codex's two reviews:** seven P1s and one more fault fixed, plus others of the same kind: something recorded as handled that nothing carried out, and halt answers a Codex build didn't get as a Claude build does. The switch to the other builder now goes to the founder, and a fourth round was used; the founder approved both. No exam case needed re-asking.

## 29 Dec 2026 — Gate G2: `main` moved (#237); V2-D68 now goes to B04G

- **`main` moved** (#237, merged by the founder at 22:12 UTC). It was opened by the automation account, `vedant420420`. `main`'s own guards on the move: 7 ok. All six required checks passed, earlier-tests with `main`'s 416 tests.
- **V2-D68 amended:** the level 3 list is now added by B04G, not B04E. B04F comes first and lets `earlier-tests` accept a renamed test case, only in a file the spec lists, with every rename shown to the founder. B48 waits for B04G. The two specs are in their own `spec/` pull request.
- **Only B45 goes to Codex** (same `spec/` pull request), because Codex had nothing left on the ladder. It doesn't need PostgreSQL, and it waits for B43. B50 stays with Claude, because it creates a protected file (`v2/config/protected/risk.yaml`), which `AGENTS.md` forbids Codex to touch (Codex's P1 on #239).
- **The builders after the move:** v2-loop, started by hand as `vedant420420` at 22:20 UTC, dispatched B22A to Claude's builder.
- **A Codex test from the automation account:** an "@codex review" from `vedant420420` on #232 got "To use Codex here, create a Codex account and connect to github", and no review.
## 30 Dec 2026 — B43: the screening wrapper (VectorBT, five fixes, every variant a counted trial) and the idea stream (V2-D64)

Built by the loop on Opus, branch `claude/b43`, pull request #243. Report: `docs/v2/build/reports/B43.md`.

- **Review round 1 (Codex's three P1s, `screen/run.py`):** a stop is now anchored to the entry fill, not the entry bar's close. An exit scheduled for a bar's open now goes before that bar's intrabar stop; this covers signal exits, reversals and the forced close on the last bar. VectorBT is never cash-limited into a partial fill, and a booked trade that isn't the configured notional now ends its trial `errored`. 10 new tests in `tests/screen/test_review_round_1.py`; tick 2 of 3.
- **Review round 2 (Codex's P1 "check stops on the entry bar after the opening fill", `screen/run.py`):** each bar now goes to VectorBT as two parts, its open (where every order fills) and the rest of the bar (where only a stop can act). A position, including one opened by a reversal, can now be stopped out on the bar it opened. 5 new tests in `tests/screen/test_review_round_2.py`. 1,000-point speed run: 67.1 s, peak 1,070 MB (VectorBT now sees twice the rows). Full suite 1,800 passed. Tick 3 of 3.
- **Hand round (30 Dec, approved by the founder, outside the ticks; status kept `halted` while B22B runs):** Codex's two P2s. The moving-average cross warms up `slow + 1` bars, so a point gives the same trades alone and inside a grid (`screen/strategy.py`). A trial that already ended is skipped and its id returned, so repeating, resuming or overlapping a run no longer crashes (`screen/run.py`). 5 new tests in `tests/screen/test_review_round_3.py`. Full suite 1,790 passed and 15 Mac-only skips; ruff and guards clean. The spec answer #248 was closed as not needed: the four P1s were already fixed.

- **`vectorbt` 1.2.3 added** (numba 0.68.1, Python 3.14). S32's five findings were re-run on it and all five still hold (`BUILD_NOTES.md` §2, `COMPONENTS.md` §1).
- **`chronos2.screen`:** `run_grid`, `run_point` and `run_sealed` return trial ids only. Bars come through the door. Every point is started as a trial before VectorBT runs, in chunks of 200. Fills are at the next bar's open, stops see the whole bar, VectorBT runs at zero cost, and every trade is re-priced by B16 (spread and slippage on both sides, funding for the hours held). A run without `freq` is refused. Net returns are additive. VERIFICATION is allowed only for an already-searched point on its window. Two example strategies: a moving-average cross and a breakout.
- **The idea stream (V2-D64):** migration 0009 (`idea_sequence`, `idea_outcome`, append-only and hashed, with a trigger that refuses a skipped place) and `mnemosyne/ideas.py` (`enter`, `place_of`, `record_outcome`, `close`, `audit`). An idea gets its place at its first run on non-synthetic bars, before its first trial.
- Screening sizes by fixed notional, while B11 and B16 take whole contracts. A trade is priced as one contract of the venue scaled to the notional and stored as `contracts = 1`; each trial's note says so (BUILD_NOTES §2).
- 1,000 points × 17,544 hourly bars: 96.3 s, peak 785 MB. Full suite 1,785 passed, ruff clean, guards clean. Code is 626 lines, 1.57 × the M cap (recorded, V2-D54). Files 14, at the cap. Status `needs_review`.

## 29 Dec 2026 — B22A: the G2 defects fixed (V2-D66); halted on the file cap

Built by the loop on Opus, branch `claude/b22a`, pull request #238. Report: `docs/v2/build/reports/B22A.md`.

- **The data door marks a short read partial.** A missing start or end of the requested window is now a gap, in time order with the gaps between bars. The auditor's case (1 Feb–8 Mar from data starting 1 Mar) is a test.
- **Two sessions registering one hypothesis both succeed.** The insert runs in a savepoint; a primary-key violation on `hypothesis_id` returns the stored record. `start_trial` already survived the same race and is unchanged.
- **A constant return series has Sharpe 0** (`numpy.ptp(r) == 0`, before dividing).
- **A missing protected file raises `ProtectedValuesError`**, naming the path and saying protected values are read only from a repository checkout. There is no fallback.
- **The Bitstamp loader's licence line** now says CC BY-SA 4.0 and CC BY 4.0 for the data.
- BUILD_NOTES: two traps, placed in §2 and §4 beside the G2 notes they follow up (the spec said §3, which is Sizing).
- Full suite 1748 passed, ruff clean, guards clean. **Halted:** the spec's 10 `touches` paths exceed an S build's 8-file cap. The founder chooses between review as it stands and resizing to M.

## 29 Dec 2026 — B04E: G2's move of `main` passes main's own guard (V2-D65); V2-D68 moved to a later build

Built by hand (`who: founder`), branch `claude/b04e`, pull request #235. Report: `docs/v2/build/reports/B04E.md`.

- **The four loop test files are back as they are on `main`.** The git setting they need (`safe.bareRepository=all`) now lives in `v2/tests/tools/conftest.py` and applies to the loop's tests only.
- **`frozen_files` on a gate move** accepts a change that a merged build's spec lists in `may_modify_tests`. A deletion or rename still fails. One helper, `_merged_specs`, now holds the reading of "merged" for both gate-move readers.
- **Rehearsed:** `main`'s own guards on `v2-build` with this branch merged: seven ok, no findings. Before this build, `frozen_files` failed on 4 files. The real `earlier-tests` job, run locally, matched all 1724 test names, with 0 failures; the 15 skips are v1 parity's Mac-only skip.
- **Deviation (founder-approved, 29 Dec): V2-D68 is taken out.** Deliver 4, 5 and 6 (the level 3 list's four new paths and their test rows) move to a later build. Changing those rows renamed parametrized test cases, which `earlier-tests` refuses, and no required check is switched off (V2-D65). The later build's spec opens after `main` moves, lands before B48 starts, and gives `earlier-tests` a safe way to handle renamed cases. #234's spec changes for B04E stay merged; the build simply doesn't deliver them.

## 27 Dec 2026 — The founder's G2 answers: V2-D59, V2-D60, V2-D61; P-28

The founder answered three G2 questions in chat on 27 Dec, while the G2 audit was running. Recorded in a separate pull request, merged after the G2 write-up so as not to change what the audit reads (as G1's answers were, #75). Documents only.

- **V2-D59 (answers O-27):** no 4-hour minimum hold; the 15-minute minimum of 16 Nov stays; every idea states, before testing, its expected hold and how it beats the round-trip cost. Revisit at paper trading.
- **V2-D60 (answers O-28):** no limit on the number of ideas; the pass mark must get stricter with the total number tested, the sealed look included, and may only make passing harder. The founder approves the rule before B47 is built.
- **P-28:** Claude's proposal for that rule, with three options compared in `docs/v2/research/pass-marks/O28-options.md` (new). Recommendation: online false-discovery control (LOND) plus a sealed-look bar that rises with the number of looks taken.
- **V2-D61 (answers P-21, amends V2-D30):** the headline recorder only starts after G2, on the current VPS, under its own OS user, with no access to any GitHub token.
- **V2-D62 (answers P-22):** the validation specs' choices accepted as written, with the stricter (f): every idea declares a neighbourhood and runs it as counted trials.
- **V2-D63 (answers O-14):** one shared sealed look per chain of linked ideas.
- **P-20, P-23, P-24 closed.**
- **P-28 revised twice:** LOND's bar falls below B45's smallest p-value (1/1001) from idea 4, so the null test draws sequentially; reshaped LOND (Zrnic, Ramdas and Jordan 2021, Theorem 4b) for dependent ideas; each idea's p-value multiplied by its 20 variants; the standard error corrected to the per-period formula; when an idea counts defined. A simulation on fake data (`simulation-plan.md`, pushed before the run; `p28_sim.py`; `simulation-results.md`) met B's criteria fixed in advance. B47's spec halts until the founder approves P-28 (#230).
- **After the G2 write-up merged (#231), the founder's decisions on it, in chat, 27 Dec:**
  - **V2-D64:** P-28 approved, option B, with the S2 sealed bar and the counting rule; each idea's p-value is multiplied by its actual number of variants, not a fixed 20. Locked.
  - **V2-D65 (O-29, option a):** `main` moves after B04E, a small founder-run fix build.
  - **V2-D66 (O-30, option b):** two fix builds: B22A (defects) before B43; B22B (owed tests) alongside B43.
  - **V2-D67:** V2-D53 now: this Mac logs in as `vedant420420`; the founder replaces the server's and heartbeat's keys.
  - **V2-D68 (O-31, option a):** the level 3 list adds the fee files, `stats/`, `costs/` and `mnemosyne/` until the acceptance test passes.
  - O-15 closed ("leave it"); O-22 accepted until G3; P-20 closed because Codex's review stays.
  - **V2-D61 amended:** B37A comes after B04C (order B04B, B04C, B37A).
- **Corrected after Codex's review of #229 (founder, 27 Dec):** the null's draw cap is 10 × variants ÷ bar (the first version's 10 ÷ bar could never pass), with the compute redone (3.3 min for the 1st idea at 20 variants, 37 h for the 100th, 24 days on one core for the 1,000th); S2 is described as a tightening rule of thumb with no error guarantee; the simulation used a zero-mean test, not B45's timing null, so its "real edges found" figures are marked unproven. B stays approved; a rerun with planted timing edges and a real random-entry null, criteria first, comes before B47, which halts until the founder has seen it (V2-D64; `O28-options.md` §7).
- Counters: next V2-D69, P-29, O-32.
## 27 Dec 2026 — B04B: the director, built and halted: its exam failed

By hand, on the founder's instruction. The director (V2-D57), its workflow, the plain script that checks it, alerts as data, one-letter answers, one retry for failed workflow runs and the "Easier to pass" line are built on `claude/b04b` (#232, a draft). **The exam failed:** 39 of 42 right with `claude-opus-5-6`, but one level 3 case (34) was decided instead of sent to the founder. Run once, nothing tuned, exam and key unchanged. A second blocker: `earlier-tests` can't pass the frozen-test edit as the spec words it. `DIRECTOR` is not set. Both wait on the founder. Report: `docs/v2/build/reports/B04B.md`.

---

## 27 Dec 2026 — Gate G2: the foundations audited; the write-up

By the auditor, a session that built and reviewed nothing in the phase. Documents only. Report: `docs/v2/build/gates/G2-report.md`, with every rule-file change (`G2-rule-changes.md`) and every sabotage survivor (`G2-sabotage.md`).

- **Held:** G1's 416 tests from `main`'s own copy on today's code; v1's 315; the statistics against four papers, statsmodels and scipy; v2 bit for bit equal to v1 on fresh inputs; B21's 288 rows rebuilt from the raw prices; the seal; one run of the whole path on real data.
- **Broke:** the move of `main` fails `frozen_files` (O-29); the data door marks a short read complete (O-30); most refusals of bad input have no test; the automation acts partly through the founder's account (V2-D53 not done); the level 3 list omits the fee files and the statistics code (O-31); `earlier-tests` was taken off `v2-build`'s required checks for 25 minutes on 21 Dec and that was not recorded.
- **`CHRONOS_V2.md`:** §1, §2 and §12 brought up to date. Nothing added to §10. Next proposal P-28, next open question O-32.
- **Also:** four traps in `BUILD_NOTES.md`; the Bitstamp licence in `COMPONENTS.md`; the new folders in `CODEBASE.md`; the empty actuals in `LEDGER.md`, and B10's merge date.

---

## 27 Dec 2026 — B04D: CI uses the runner's own PostgreSQL 16, no registry pull

On the founder's instruction (27 Dec): fix the Postgres outage at its source, first. `v2` tests, `v2-guards` earlier-tests and `v2-agent-build` run on `ubuntu-24.04` and start its built-in PostgreSQL 16.16 instead of pulling `public.ecr.aws/docker/library/postgres:16` on every run (which refused for hours on 26–27 Dec). Pinned, because `ubuntu-latest` (26.04) has PostgreSQL 18. No test changed; 1724 passed before and after. Report: `docs/v2/build/reports/B04D.md`.

---

## 27 Dec 2026 — V2-D57 amended: the SPEC_DRAFTING switch, small corrections, alerts as data, plan alerts; P-26, P-27; O-27, O-28 for G2

On the founder's decision in chat, 27 Dec. Documents only; no code. Two pull requests, because the guards keep specs on `spec/` branches: this one, and the companion `spec/b04-switches`.

- **`CHRONOS_V2.md` §10, V2-D57:** spec drafting sits behind the repository variable `SPEC_DRAFTING` (unset or `off`: no drafting, an alert naming the cards when a builder has fewer than three specced builds ahead; `review`: Opus drafts, the script checks, Codex reviews once, the founder approves each; `auto`: the same, merging by itself unless level 3). In every mode drafting stops at the next gate and never overwrites the founder's spec. The founder starts on `review`. The director may make small corrections to an approved spec to answer a level 2 halt in every mode; a redraft or a split follows the switch. Every alert and daily summary is also saved as structured data, never with a secret. A result that undermines a locked decision or the current plan reaches the founder at once and stops nothing.
- **§12:** P-26 (a founder notification app reading those alerts) and P-27 (LangGraph for the research layer only, never the build loop), both potential, not approved, revisited after one real strategy has been tested from start to finish. For G2: O-27 (a minimum hold of about 4 hours) and O-28 (a fixed number of ideas set before research starts). S-INTRADAY stays first and V2-D28 is unchanged; the founder has seen B21's result. Counters: next proposal P-28, next open question O-29.
- **The companion spec pull request:** B04B and B04C as amended, their ladder and blueprint titles, and the exam's cases 40–42.

---

## 26 Dec 2026 — B04A: nothing waits without a reason; the level script; level 1 (V2-D57)

Built by hand (`who: founder`). Report: `docs/v2/build/reports/B04A.md`.

- **`chain.py`:** `plan()` returns every ready step, at most one v2-agent-build dispatch and one merge per run, with a reason for every pull request left alone. The V2-D57 merge rule: P0/P1 count, level 3 paths, code owners, and a changed test needs "Easier to pass: no". Settled threads resolved (outdated and the same vendor finds no P0/P1, or the founder's "accepted"). Transient check failures rerun once per head. v2-build red or running stops merging. Runner alerts posted once.
- **`next_action.py`:** a parked build (waiting on the founder with green checks, or passed) no longer counts as in flight, and still holds its paths for its own builder.
- **`levels.py`, `level3.yaml`:** the level script and the hard path rules (no word list; `oceanus/door.py`, the dependency files and the loop's own tests are hard), and the decision log on `chronos-log`.
- **`codex_runner.py`, the timer:** a look every 2 minutes; an idle look uses no AI and no counted API call; an hourly cap of 1,000 calls. A halt keeps the halt and discards leftovers; a refused round, a usage limit (no tick), an environment failure (no tick) and any runner error reach the founder as an alert with the reason. Claude-built CHANGELOG-only conflicts are synced.
- **Workflows:** v2-loop carries out the whole plan and, after a merge, dispatches v2-record-merge, v2 on v2-build and itself; `v2.yml` gains `workflow_dispatch`.
- **HANDBOOK §2A:** the 2-minute timer and its reinstall commands; what wakes the loop; every timer and wait.
## 26 Dec 2026 — B17 measures slippage separately from spread

Chronos can now replay a market order against synthetic trades, flag insufficient
volume and summarize slippage by order size. The spread estimate weights each
change of side by both trades’ combined size. Real venue measurements remain
pending. B16 and its tests are unchanged. See the [build report](build/reports/B17.md).
## 26 Dec 2026 — B21 · BTC moves and trading costs

[Bitstamp, not Kraken](research/cost-feasibility/RESULTS.md) reproduces the 2024 hourly audit. Neither nano BTC nor MBT meets the provisional 55% symmetric break-even limit through 24 hours across 2022–2025 at doubled costs with 2, 5 or 10 bps assumed spread and slippage. Recheck after the spike. No strategy trial.

---

## 24 Dec 2026 — B18 build round 3: word-valued settings, on the founder's answer (a)

- **What changed.** Report: `docs/v2/build/reports/B18.md`, "Build round 3". `mnemosyne/lineage.py` now treats a setting whose values are words (e.g. `mode: ["fast", "slow"]`) as overlapping when the two hypotheses share at least one value on it, as the amended spec (#212) says. Number settings keep the lowest-to-highest rule. A string counts as a number only when it is text the store writes for one. A setting that is neither all numbers nor all words, or numbers in one hypothesis and words in the other, is still refused. `COMPONENTS.md` §2's row says so.
- **Tests:** 9 new tests in `test_lineage.py`, including one through the store to the warning; the test that expected words to be refused was replaced, because the amended spec reverses it. 6 red before, all green after.
- **For the gate:** the settings the founder's rule doesn't cover (mixed, numbers against words, true/false) are still refused; none exists today.
- **Checks:** full suite 1580 passed; ruff and guards clean. Tick 3 of 3. Status `needs_review`.

## 24 Dec 2026 — B18: the search-fragmentation warning

- **What now exists.** Report: `docs/v2/build/reports/B18.md`.
  - **`mnemosyne/lineage.py`**: `siblings`, `lineage`, `union_n`. Two hypotheses are siblings when they share a strategy class and grid axes, their ranges overlap on every axis (compared as numbers), and they were registered within 90 days of each other (from the protected file, inclusive). A lineage is a hypothesis with its direct siblings. `union_n` counts each distinct SEARCH try once.
  - **`moirai/fragmentation.py`**: `fragmentation_warning` lists the siblings and shared axes, and gives DSR at the hypothesis's own N and at the union N (B06's `dsr`). It lists a chain (siblings of siblings) without counting it, and returns `None`, reported as "no siblings found", when there are no siblings. Warn-only (V2-D31). Nothing calls it yet (B47).
  - **`moirai/legacy_grid.py`**: v1's strict grid-string parser, for reading old descriptions only.
  - **`COMPONENTS.md`** §2: the search-fragmentation row says it was ported in B18, with the sibling rule.
- **Deviations:** none that change a result. The functions take a database connection first, like every Mnemosyne function. The class is `FragmentationWarning`, with the spec's `Warning` as an alias. All of it is listed in the report.
- **For the gate:** a grid with a category axis can't be judged by the overlap rule, and B18 refuses it rather than guess (options in the report). O-14, chains and sealed looks, is still open.
- **Checks:** 41 new tests; full suite 1555 passed; ruff and guards clean. Tick 1 of 3. Status `needs_review`.

## 24 Dec 2026 — V2-D57: the director, and the rules it replaces; V2-D58: adverse funding

On the founder's two instructions in chat, 24 Dec; the second narrowed level 3 to a short list and answered O-26. Documents only; no code. **Merging this pull request is the lock on V2-D57 and V2-D58.**

- **`CHRONOS_V2.md`:** V2-D57 added to §10. Level 3 is a short list: 3a no workable option; 3b real money or access; 3c making it easier to pass, or opening sealed data; 3d replacing the broker, the trading engine or a market; 3e the director's own rules, code, workflows and permissions; 3f gates and `main`. Statistics, costs and architecture details are level 1 or 2. Also in V2-D57: stricter is fine, easier is not (with the one review question for spec changes); the merge rule; hard path rules only in the level script (the word list dropped); the gate list; one-letter alerts; the exam; the runner's CHANGELOG-only fixes on Claude-built pull requests approved; spec drafting stops at the next gate; the freeze lifted for B04A–B04C only. **V2-D58** added: the adverse-funding run charges max(observed, adverse) per trade; code in B47. O-26 resolved by it; V2-D35 and V2-D39's status cells point to it. The 16 Nov "How Chronos is built" row is annotated (forks and halts amended). §2a's build-loop row notes V2-D57. Counters: next decision V2-D59, next open question O-27.
- **Rules changed, one by one:**
  1. `CLAUDE.md` hard rule 9: "the founder decides" becomes "who decides follows V2-D57's levels": the short level 3 list, and anything unsure whether it is on it, stay the founder's; the director decides the rest, alone only where the result is equally strict or stricter; "only the founder locks decisions" stays.
  2. `CLAUDE.md` build loop: a new fifth bullet gives the merge rule (every check passes, no open P0/P1 from the other vendor, follows its merged spec, nothing on the level 3 list; P2/P3 logged, never holding). The four existing bullets stay word for word (a frozen test pins them): never into `main`, never an approval, never a founder-owned file.
  3. `BLUEPRINT.md` 2.2, the founder's row: "decide forks … clear halts" becomes "decide level 3" (the short list), keeping protected changes, and adds reading the gate list at each gate.
  4. `BLUEPRINT.md` 2.6, the fork trigger: "only the founder decides" becomes the levels.
  5. `BLUEPRINT.md` 2.6: "a halt is cleared by the founder … nothing proceeds around a halt" becomes "cleared by whoever its level names; a level 3 halt pauses only that build and the builds that need it".
  6. `BLUEPRINT.md` 2.6, "when a spec is wrong": a spec correction that is not level 3 is the director's to merge after one review by the other vendor, which also answers "does this make it easier for a strategy or a build to pass?".
  7. `HANDBOOK.md` §0: the founder's table lists level 3 halts only, answered with one letter, and a new row for the gate list; safety rule 3 "if unsure, it stops" becomes "if unsure, it is level 3 and the rest keeps moving".
  8. `HANDBOOK.md` §3: only level 3 halts come to the founder, with the director's recommendation, answered with one letter; two rows of the table say so.
  9. `BUILD_NOTES.md` §1: "stop and flag … ask" names who answers by level.
- **Not changed here, and why:** `docs/v2/build/specs/README.md` (builder rule 9 on halts, reviewer rule 6 on merges) can only change on a `spec/` branch, so it changes in the companion spec pull request for B04A–B04C. `AGENTS.md` and `.claude/agents/*` can change only in a build whose spec lists them, so B04B lists them. Hard rule 7 (protected changes) and the gate and `main` rules are not replaced: they are level 3.
- **Recorded in `BUILD_NOTES.md` §4:** for B46, Codex's P2 on #196 (stored-frame corruption escapes `door.py` as `ValueError`, not `DataIntegrityError`); for B47, V2-D58; for the next build that touches the Bitstamp loader, its docstring's licence (the set's data is CC BY-SA 4.0 and CC BY 4.0, not MIT).
- Until B04A–B04C are built, pass the exam and the founder switches the director on, everything still reaches the founder as before.

---

## 24 Dec 2026 — B15: file loaders (Kraken candles, Bitstamp minute set)

- **What now exists.** Report: `docs/v2/build/reports/B15.md`.
  - **`oceanus/loaders/kraken_ohlcvt.py` and `bitstamp_minute.py`**: read a candle file, refuse a bad row with its row number (time backwards, repeated, not a number, impossible candle), store the bars, and record the file's SHA-256, row count and first and last times beside the stored version. Loading the same file again stores nothing. Bars past the seal date are kept and the door still refuses them to research.
  - **`oceanus/instruments.py`**: the Bitstamp series `BTCUSD` maps to the `BTC` seal.
  - **`COMPONENTS.md`**: the Kraken row says loader built, real-file check pending; a new row for the Bitstamp set (MIT, stand-in only).
- **Not proven:** no real file has been read. Both `VERIFIED_AGAINST_REAL_FILE` flags are `False`, and a test fails if one is set without an evidence file.
- **Deviations (2, not founder-cleared, in the report):** the footprint has no source field, so the test ties it to `bitstamp` through the snapshot hash in the loader's record; and the file record is a JSON file beside each version, not Parquet metadata, because `store.py` is outside this build's paths.
- **Checks:** see the report's final run. Tick 1 of 2. Status `needs_review`.
## 24 Dec 2026 — B16 futures costs and stress tests

The cost model now reports seven separate dollar amounts for a round trip. The three-contract nano BTC example nets $12.78 at normal costs and $10.71 with doubled frictions. The adverse scenario requires a protected hourly rate for funded contracts. The rate table remains empty.

The offline build uses 16 November fees. ETH fees await verification, the MBT regulatory fee is approximate, and BFF pricing is blocked by its unknown fee. See the [B16 report](build/reports/B16.md).

---

## 23 Dec 2026 — B14: the data door and the seal's date guard

- **What now exists.** Report: `docs/v2/build/reports/B14.md`.
  - **`oceanus/door.py`**: `get_bars(key, start, end, *, purpose, root)` is the one read. A research read ending after the asset's seal date (from the protected file) is refused, and so is every sealed look until B46, and any instrument with no mapping or no seal date. Each read returns a footprint: the seal asset, the open time of the last bar returned, the snapshot hash, and gaps with `partial`.
  - **`oceanus/instruments.py`**: instrument → seal asset (Kraken spot, Coinbase nano and CME futures → `BTC`/`ETH`). The nano codes are unchecked.
  - **A boundary test**: only the door and the loaders may import the store, and nothing outside `oceanus/` reads parquet.
  - `BUILD_NOTES.md` §6 and `COMPONENTS.md` §2 updated as the spec asks.
- **Deviations (4, in the report):** an extra `root` argument. The door returns its own `Footprint`, B11's fields less `code_coordinate`, because B12 forbids the data layer from importing the trial store. The no-seal row is tested through a private function. One test was strengthened after a deliberate break.
- **Checks:** a stored result with the door's footprint passes B11's `audit_seal`, and fails when moved to the seal. Full suite 1458 passed; ruff and guards clean. Tick 1 of 3. Status `needs_review`.

## 23 Dec 2026 — B05Z: every branch fetched; two shared documents; finished builds kept mergeable

- **What now exists.** Report: `docs/v2/build/reports/B05Z.md`.
  - **The Codex unit fetches every branch** (`--prune`, `+refs/heads/*`), so the runner never reads a stale status or lock. The HANDBOOK says how to remove the 23 Dec drop-in.
  - **`COMPONENTS.md` and `BUILD_NOTES.md` join `RECORD_FILES`**, so Claude's and Codex's builds stop waiting on each other over them.
  - **A finished build that conflicts with v2-build:** `gather` reads the conflict with `git merge-tree`. Codex's runner merges v2-build into a Codex-built one (CHANGELOG only; no tick, no Codex) and pushes, which starts the checks; any other conflict halts. A Claude-built one gets one notice per head.
- **Checks:** `v2/tests/tools` 841 passed; ruff clean; guards pass but `scope`, which needs the spec fix #197.

## 23 Dec 2026 — market order and order flow (V2-D55, V2-D56)

- **Founder, in chat (22 Dec Toronto time):** by equities he mainly means futures contracts; they come before forex; the rule against order flow changes, because he will explore it. He doubts it helps Bitcoin.
- **Written:** V2-D55 (crypto → futures → FX) and V2-D56 (order flow in scope; no HFT stays) in master doc §10; O-24 and O-25 in §12 for what he hasn't decided. §10's decision counter still read V2-D52 with V2-D52–D54 in use; corrected.
- **Swept:** master doc §1, §2, §3, §5, §9, §13; `CLAUDE.md` hard rule 6; BUILD_NOTES §8; COMPONENTS; CODEBASE; BLUEPRINT (two rows); the order-flow dossier; the sentiment spec's note.
- **Not changed:** any risk limit (V2-D40's 2× ceiling stands), validation, the build order before L3, any code. `README.md` still says "then forex, then equities": a `doc/` branch may not touch it.
- **Sources for the contract sizes in §3:** CME's E-nano S&P 500 page; brokerchooser.com for MES exposure (read 22 Dec).

## 23 Dec 2026 — B22 sabotage harness

- The harness now changes one piece of Python at a time in a temporary copy, runs the matching tests and records the seeded sample and survivors.
- The [first statistics run](build/sabotage/G2-stats.md) caught 137 of 150 changes (91.33%). G2 has 13 findings to answer.
- All 159 sabotage and stats tests passed. Ruff passed. The full suite had one failure and 57 errors because the sandbox blocked PostgreSQL. [Build report](build/reports/B22.md) · `needs_review`.

## 22 Dec 2026 — B05V: the loop's tests allow bare repositories themselves

- **What now exists.** Report: `docs/v2/build/reports/B05V.md`.
  - **A `bare_repositories_allowed` fixture** in the loop's conftest adds `safe.bareRepository=all` for the test that uses it. Six loop test files that work inside a bare "origin" opt in with one `pytestmark` line each.
  - **`test_bare_repositories.py`** runs every loop test file that makes a bare repository under `safe.bareRepository=explicit`, so a new one that forgets to opt in fails.
- **Why:** claude-code-action sets `safe.bareRepository=explicit`, which made every agent build's final-tree check red (B20 halted on it twice). Amended by #184: 31 failures in six files, not 17 in four.
- **Checks:** the loop folder 660 passed with and without the setting; full suite 1338 passed and 15 skipped (oracles in CI); ruff clean; guards clean. Tick 1 of 3. Status `needs_review`.
## 22 Dec 2026 — B05Y: Codex's sandbox on the VPS

- **What now exists.** Report: `docs/v2/build/reports/B05Y.md`.
  - **Codex's command** pins `approval_policy="never"` and no network, and a test keeps every way out of the sandbox out of it.
  - **A sandbox check** (`codex sandbox -- true` as `chronos-agent`) runs before anything is decided, so a sandbox that doesn't start ends the run green without claiming a build or spending a tick.
  - **HANDBOOK §2A** gets every VPS step found since 21 Dec: bubblewrap with Ubuntu's `bwrap-userns-restrict` profile, `config.toml` and the sandbox checks, the venv, the emergency-stop test run, and a dry run before the timer.
- **Why:** B22's first Codex round (22 Dec) failed safely. Ubuntu 24.04's user-namespace restriction kept the sandbox from starting, and exec mode can't answer approval requests.
- **Checks:** full suite 1336 passed and 15 skipped (oracles in CI), ruff clean, guards clean. Tick 1 of 2. Status `needs_review`.
## 21 Dec 2026 — B11: trial store III (returns, trades, footprint, compare guard, seal audit) — halted on size

- **What now exists.** Report: `docs/v2/build/reports/B11.md`.
  - **`mnemosyne/result.py`:** the one result shape every engine hands over (V2-D48): `Trade` (seven separate costs and a stated net), `Calendar`, `Footprint`, `TrialResult`.
  - **`0003_payloads.sql` and `mnemosyne/store.py`:** each trial's daily returns, trades and data footprint, stored append-only, hashed and journaled (V2-D33, V2-D42). Refused: costs that don't add up to the net, gaps without `partial`, a footprint with no assets, a second calendar for one dataset and window. Also `compare` (refuses partial results and any mismatch in dataset, window, costs, seed or baseline) and `audit_seal` (footprints at or after their asset's seal date, and assets with no seal date).
  - **`core/protected.py`:** `load_validation()` reads the founder's protected file strictly, without PyYAML. It returns the seal dates and the file's SHA-256.
- **Why:** spec B11. A trial that stores only its summary can't be re-examined, and the footprint is what lets an audit prove nothing read sealed data.
- **Checks:** B11's 35 tests pass (with B09/B10's, 145 in `tests/core` + `tests/mnemosyne`). 5,000 × 800 returns take 43.4 MB (cap 60). Storing a trial takes 18 ms (halt line 50). Ruff clean, guards clean. Full suite: 18 failed, 1288 passed. The 18 are this runner's git setting in `tests/tools/loop`, and untouched `v2-build` fails the same 18.
- **Halted:** code is 447 strict lines against the M cap of 400 (1.12×). The options for the founder: clear it, or split the build. Tick 1 of 3. Status `halted`.

## 21 Dec 2026 — B05X: the tester's own repository, and no other-user access

- **What now exists.** Report: `docs/v2/build/reports/B05X.md`.
  - **`chronos-test`** makes its throwaway copy a one-commit git repository of its own, named after the archive's commit, with hooks off and no remote. Tests that read their checkout, like B10's, now pass in Codex suite runs.
  - **HANDBOOK §2A** gives other users no access to `/var/lib/chronos-codex` (`2770`, `o-rwx`), and the service uses `UMask=0007`. Step 3 ends with a check, run as the tester, that must be refused, and a `grep` showing no token in the runner's git config.
- **Why:** Codex P1 and P2 on #165 (B05T), open when it merged.
- **Checks:** full suite 1205 passed and 15 skipped, ruff clean, shellcheck clean, guards clean. Tick 1 of 2. Status `needs_review`.
## 21 Dec 2026 — B05W: halt answers that do what they say

- **What now exists.** Report: `docs/v2/build/reports/B05W.md`.
  - **Halt options carry their action in their first words:** `Spec change: `, `Review: ` or neither, never a letter label. The writer (`halt_ticks`), a `check-halt` command, a plain workflow step after Build and the chain all check it. The chain refuses to act on a malformed halt and posts its problems.
  - **A `Review:` answer** clears the halt and the next round only sets `needs_review`. The first round after any answer is never stopped by the tick limit.
  - **`extra_ticks`** on a ladder row grants ticks past the size's default, so a ticks halt's "one more tick" answer can be written.
- **Why:** on #146 (B20), an answer meaning "go to review" at tick 3 of 3 could only re-halt on ticks, and "one more tick" couldn't be written because the ladder fixes ticks per size.
- **Checks:** full suite 1240 passed and 15 skipped, ruff clean, actionlint clean. Tick 1 of 3. Status `needs_review`.
## 21 Dec 2026 — B05T: Codex's code never runs where the push token is

- **What now exists.** Report: `docs/v2/build/reports/B05T.md`.
  - **The Codex runner** runs nothing from a Codex branch as `chronos-runner`. Step 1's tests, ruff, the suite and the dependency install all run as a third user, `chronos-tester` (no token, no ChatGPT sign-in, no repository access). They get a `git archive` piped to the root-installed `/usr/local/bin/chronos-test`, which works in a throwaway copy. All of the runner's git calls run with hooks off.
  - **HANDBOOK §2A** creates the user, installs the script and adds the second sudo line. The service lets the tester write its home.
- **Why:** Codex P1 on #152. A process under the runner's uid can read the push token from `/proc`, so isolation had to be a different user.
- **Checks:** full suite 1192 passed and 15 skipped, ruff clean, shellcheck clean. Guards clean except the one file amendment #164 allows. Tick 1 of 3. Status `needs_review`.
## 21 Dec 2026 — B05U: the role trailer stays in the trailer block

- **What now exists.** Report: `docs/v2/build/reports/B05U.md`.
  - **A `commit-msg` hook** that v2-agent-build installs before every Build step. When a session's `Chronos-Role` line sits in an earlier paragraph than its other trailers, the hook joins them into one block. It never adds a role and never blocks a commit.
  - **Why:** on #146, B20's halt commits (791b041, then 63db16d) had the role and a `Co-Authored-By` line as two paragraphs. Git reads only the last as trailers, so the roles guard failed and the founder had the messages rewritten by hand.
- **Checks:** red first on 791b041's exact message, through the function, real git and the roles guard. Full suite 1171 passed and 15 skipped, ruff clean, guards clean, actionlint clean. Tick 1 of 2. Status `needs_review`.
## 21 Dec 2026 — B05Q: Codex builds on the VPS

- **What now exists.** Report: `docs/v2/build/reports/B05Q.md`.
  - **`codex_runner.py`,** run every 20 minutes by a systemd timer as `chronos-runner`. For `builder: codex` rungs it fixes checks, fixes Claude review findings, resumes or starts builds. It refuses to run with an API key, without a ChatGPT sign-in, or under the emergency stop.
  - **How Codex runs:** as `chronos-agent` through `sudo -n`, with no token, no network and a read-only `.git`. It only writes files and a step list; the runner commits each step with the trailer, and refuses a list that doesn't match what changed.
  - **`AGENTS.md`, the units, and HANDBOOK §2A** with the founder's exact VPS commands.
- **Spec amendment #151 (merged):** Codex can't commit in its sandbox, so the runner commits from Codex's step list.
- **Checks:** full suite 1129 passed and 15 skipped, ruff clean, guards clean. `systemd-analyze verify` is the founder's step on the VPS. Code 264 strict lines plus 30 unit lines; tests 187. Tick 1 of 3. Status `needs_review`.
## 21 Dec 2026 — B05R: the merge-record retry without the race; the mutation evidence in the summary

- **What now exists.** Report: `docs/v2/build/reports/B05R.md`.
  - **The record retry waits an hour** after a merge, and reads the live status from v2-build through the API, so it never records a merge twice (B05L's #140/#142).
  - **The Claude review's "what I broke on purpose"** goes in its summary as `mutation`, not as a finding, so a clean Codex-built pull request can auto-merge (Codex P2 on #143, amendment #150). A mutation no test caught still counts as blocking.
- **Checks:** full suite 1118 passed and 15 skipped, ruff clean, actionlint clean. Guards are red only on #150's files until it merges. Tick 1 of 2. Status `needs_review`.

---

## 21 Dec 2026 — B05S: earlier-tests takes the loop's code with a loop test, and runs in a git repository

- **What now exists.** Report: `docs/v2/build/reports/B05S.md`.
  - **The loop rule:** when the base spec lists a test under `v2/tests/tools/loop/`, the hybrid tree takes `v2/tools/loop/**` from the pull request too. `v2/tools/guards/**` never comes from it. Found on #143, where B05P's edited `test_two_builders.py` met the base's `chain.py`.
  - **A git repository:** the hybrid tree is committed once, so B10's checkout test passes. Since #134 it had failed every pull request's earlier-tests.
- **Spec amendment, before merge:** #145 gained the second fix while it was open.
- **Checks:** guards tests 130 passed, full suite 1082 passed and 15 skipped, ruff clean. #143's head, run locally with this code: 0 failed. Tick 1 of 2. Status `needs_review`.

---

## 17 Dec 2026 — B05P: the Claude review of Codex-built pull requests

- **What now exists.** Report: `docs/v2/build/reports/B05P.md`.
  - **v2-agent-build mode `review`,** for `builder: codex` builds only.
    - **Model:** sonnet for size S, opus for M.
    - **What the reviewer has:** no `gh` and no push. It checks out the head, runs everything itself and writes `.chronos-review.json`.
  - **`review_post.py`,** a plain step copied from v2-build before the head is checked out. It checks that file and posts one review with `**[P0]**`…`**[P3]**` comments and a summary marker, all as github-actions[bot].
  - **`chain.py`, for Codex-built pull requests:**
    - green and unreviewed → `DISPATCH review`, once per head;
    - blocking → a wait for B05Q's runner;
    - clean → `LABEL`, or `MERGE` under B05H's conditions.

    Only the bot's markers and threads count.
  - **v2-loop** dispatches the review and marks the pull request.
- **Spec amendment #141** lets B05P edit B05L's three "until B05P" tests. It was raised at step 1.
- **Checks:** 1045 passed and 15 skipped, ruff clean, actionlint clean, guards clean with #141, dry-runs 7/7. Code 156 strict lines of Python plus 141 workflow lines; tests 161. Tick 1 of 3. Status `needs_review`.
## 21 Dec 2026 — B20: touchstones as pre-registered fixtures

- **What now exists.** Report: `docs/v2/build/reports/B20.md`.
  - **Six definitions written down before any check exists:** `v2/src/chronos2/fixtures/touchstones/T-a1.yaml` … `T-e.yaml`, each with its world, strategy, v1's outcome, v2's expected verdict, and the reason. Nothing was run to write them.
  - **T-a1's call: PASS, with the breadth and subperiod warnings expected.** The full reasoning, and what would count as a finding, are in the file and the report. The founder approves it.
  - **v1's T-e returns** (4,344 values) copied byte for byte, SHA-256 `43472f…9518`, plus a `MANIFEST.json` of every file's hash.
  - **A schema** (`touchstone_schema.py`) that rejects an expectation with an empty reason, a bare-date or non-UTC time, or a world that is not one of B19's oracle cases.
  - **T-e is asserted now:** DSR 0.563048882547666 as one try and 0.05423064441493044 at N = 280, each to 1e-12.
- **Checks:** ruff clean, guards clean, 51 new tests pass. The full suite on this runner has the same 12 loop-test failures as before (`safe.bareRepository=explicit`). Tick 1 of 3.

---

## 17 Dec 2026 — B10: trial store II: hypotheses, SEARCH/VERIFICATION, honest N (halted on size)

- **What now exists.** Report: `docs/v2/build/reports/B10.md`.
  - **Migration `0002_ontology`:** three append-only tables, `hypothesis`, `trial` and `trial_event`, with row hashes and journal lines. `kind` and `state` are enums. No orphan trials. `started` is written with the trial row, and the database refuses a second terminal event.
  - **`chronos2.mnemosyne.ids`:** content ids `hypothesis_id`, `trial_key`, `trial_id`, `version_id`, and `code_coordinate()`, which refuses uncommitted code under `v2/src/`.
  - **`chronos2.mnemosyne.ontology`:** `register_hypothesis`, `start_trial` (`kind` required), `finish_trial`, `state_of`, `trials_for`, and `search_n`, the honest N: distinct SEARCH trials, whatever happened to them.
  - **The laundering pair end to end:** DSR 0.0542 at the store's N = 280, and 0.5630 at N ≈ 1.
  - **B09's two migration tests** no longer assume `0001` is the only file (the founder's answer (a), #139).
- **One deviation, for the reviewer:** as the owner, a plain `TRUNCATE` of the two tables that others reference is refused by Postgres (`0A000`) before B09's trigger runs. It is asserted as such; `TRUNCATE … CASCADE` shows the trigger still refuses (`P0001`).
- **Halted:** code is 417 strict lines against the M cap of 400 (17 over). Only the founder clears it; options are in the report.
- **Checks:** ruff clean, guards clean, 86 store tests pass. Full suite on this runner: 12 failed, 1080 passed. The 12 are loop tests that this runner's `~/.gitconfig` (`safe.bareRepository=explicit`) breaks, and they fail the same way on untouched `v2-build`. Tests 477 strict lines. Tick 2 of 3.

---

## 17 Dec 2026 — B05L: two builders on the ladder

- **What now exists.** Report: `docs/v2/build/reports/B05L.md`.
  - **A ladder field, `builder: claude | codex`.** It defaults to claude, and no entry carries it yet. The loaded ladder also holds each spec's `touches`.
  - **`next_action.decide(..., builder=)`:**
    - one build in flight per builder;
    - a start waits while the other builder's build in flight shares a path with it, not counting the CHANGELOG, LEDGER, status files or reports;
    - the answers for today's all-Claude ladder are unchanged.
  - **`chain.py` routes by builder.** Codex-built pull requests only wait: no build or fix round from the chain, and never a Codex review, because the reviewer is always the other vendor. The Claude review is B05P. Only Claude-built pull requests stop the fallback start.
- **Not here:** the LADDER header's line for the field. The guards refuse the ladder from a build branch, so it's in spec PR `spec/b05l-ladder-header`.
- **Checks:** 1023 passed and 15 skipped, ruff clean, guards clean. The other-vendor walk covers 288 cases. Code 66 strict lines, tests 153. Tick 1 of 3. Status `needs_review`.

---

## 17 Dec 2026 — B05N: a merge record that never happened is retried

- **What now exists.** Report: `docs/v2/build/reports/B05N.md`.
  - **The chain finds unrecorded merges:** `chain.py` looks for `claude/*` pull requests merged into v2-build in the last 7 days whose status still says `needs_review`, with no record pull request open and no record run active. This is Codex's P2 on #95.
  - **A new step, `RECORD`,** right after the emergency stop. v2-loop dispatches v2-record-merge for the pull request once per merge commit (the marker `record-asked`). If that retry also fails, the founder gets one `record-failed` notice to record it by hand (rule 6).
- **Checks:** 1003 passed and 15 skipped, ruff clean, guards clean, actionlint clean (no new finding), dry-runs 5/5. Code 70 strict lines, tests 101. Tick 1 of 2. Status `needs_review`.

---

## 16–17 Dec 2026 — B05M: the plain halt notice; /answer by reply

- **What now exists.** Report: `docs/v2/build/reports/B05M.md`.
  - **A halt is a short plain notice on the build's pull request:** the reason, then the options lettered (a), (b), (c), then "Reply /answer a (or b, c)". It's cleaned of code, paths and links and stays under 150 words (`chain.halt_notice`).
  - **`/answer <letter>` from the owner only** (login and association `OWNER`, after the halt, a real option) wakes and steers the loop. Everything else is ignored and logged.
    - **No spec change:** the halt is cleared with the answer recorded first in `halt_options` (`branch_ops.py clear`), and the build resumes.
    - **"Spec change:":** v2-agent-build's new `amend-spec` mode writes that one amendment, on Opus, and tells the founder. Merging it clears the halt.
  - **Running out of ticks is written as a halt** (`branch_ops.py halt`) with two tick options. `chain.py` still answers `NOTIFY ticks-exhausted` (frozen B05G tests; spec #129).
  - **v2-loop also wakes on `/answer` comments and when v2 finishes on v2-build.**
  - **The HANDBOOK** says to reply `/answer a` on the pull request.
- **Checks:** 991 passed and 15 skipped, ruff clean, guards clean, actionlint clean, dry-runs 8/8. Code 352 lines, tests 309. Tick 1 of 3. Status `needs_review`.

---

## 16 Dec 2026 — B05K: the spec's model; build branches kept current

- **What now exists.** Report: `docs/v2/build/reports/B05K.md`.
  - **v2-agent-build runs the model the spec names:** `haiku`, `sonnet` or `opus`; anything else runs on opus, with a notice. One gate output drives the action's model and the builder agent file, in every mode. `ladder.MODELS` gains haiku, and `.claude/agents/chronos-builder-haiku.md` is added.
  - **A plain step, "Bring the branch up to date",** runs before every round (`v2/tools/loop/branch_ops.py`). It merges v2-build into `claude/<id>` when the branch is behind. The merge commit is made locally and goes out with the builder's first push. A conflict only in the CHANGELOG keeps both sides, v2-build's first. Any other conflict is a plain halt, pushed under the lock. Ticks never change.
- **Checks:** 963 passed and 15 skipped, ruff clean, guards clean, actionlint clean, dry-runs 6/6. Code 174 strict lines, tests 260. Tick 1 of 3. Status `needs_review`.

---

## 16 Dec 2026 — B08: Statistics III (outside-library cross-checks)

- **What now exists.** Report: `docs/v2/build/reports/B08.md`.
  - **A test-only `oracles` dependency group**: arch 9.0.0, quantstats 0.0.86 and ml4t-diagnostic 0.2.1, installed together on Python 3.14. `tests/test_oracles_are_test_only.py` fails if anything under `v2/src/` imports them.
  - **Cross-checks against arch and quantstats**:
    - arch's Newey–West equals ours at m = 0, 4, 12, within 3e-16 relative;
    - the stationary bootstraps (ours, arch's, Lemma 1) agree within 0.21%;
    - quantstats' Sharpe at `periods=365` equals ours exactly, and its 252-day default is pinned as a trap.
  - **ml4t-diagnostic's DSR, four checks per the amended spec (#123, the founder's option (a) after tick 1's halt)**:
    - it ignores skew and kurtosis against zero;
    - only its shrink factor stops at N = 100;
    - T, not T − 1;
    - its default corrects for lag-1 autocorrelation.
  - `BUILD_NOTES.md` §2 gains the autocorrelation trap and the arch mapping. The `COMPONENTS.md` §1 rows are updated.
- **Checks:** 958 passed, ruff clean, guards clean. Tests are 261 strict lines (488 raw). 8 files plus the build's own 3. Tick 2 of 2. Status `needs_review`. `v2/pyproject.toml` is founder-owned, so the founder reviews this pull request.

---

## 16 Dec 2026 — B05J: the loop's own jobs don't count as v2-build's checks; Postgres from ECR Public

- **What now exists.** Report: `docs/v2/build/reports/B05J.md`.
  - **`facts._checks()` ignores `AUTOMATION_JOBS`** (`chain`, `build`, `resolve`, `record`: the jobs of v2-loop, v2-agent-build and v2-record-merge), in every state. Every other check counts as before. Fixes the halt after agent-build #13's Docker Hub failure landed a red `build` check on v2-build (`2675bcb`).
  - **Postgres services use `public.ecr.aws/docker/library/postgres:16`** in v2-agent-build, v2 and v2-guards. The index digest equals Docker Hub's: `sha256:a58e0deb…c811`.
- **Checks:**
  - 22 tests (red first: 16 failed, the 6 unchanged CI cases passed); loop tests 361 passed;
  - the workflow check: all pass (red first: 2 failed);
  - ruff and actionlint clean.
- **Code +2 strict and three image lines; tick 1 of 2.** Status `needs_review`.

---

## 16 Dec 2026 — B07: Statistics II (the math probe as tests, mid-rank counters, the floating-point tie case)

- **What now exists.** Report: `docs/v2/build/reports/B07.md`.
  - `chronos2.stats.ranks`: `p_upper`, `p_lower`, `percentile_rank` (mid-rank ties, exact float equality, NaN and empty null raise) and `strict_percentile_rank` (the artefact only, never for decisions).
  - v1's 28-check math probe as `v2/tests/stats/test_math_probe.py`, against `stats.core`; same names, values and tolerances; v2's numbers equal v1's printed output.
  - The floating-point tie case (`test_fp_tie_case.py`, seed 23, `numpy.sum`): strict rank 38.87 (bound < 45), mid-rank 50.15 (bound [49, 51]), 22.6% exact ties (bound ≥ 5%).
  - `v2/tests/test_no_naive_rank.py`: fails on a mean/sum/count of a `<`/`>` comparison anywhere in `v2/src/` outside `stats/ranks.py`; 14 planted offenders all fire.
  - `BUILD_NOTES.md` §2 (the ranks rule and the built-in `sum()` trap) and `COMPONENTS.md` §2 (rows "Known-answer tests", "Null benchmark").
- **Checks:** red first (module missing); 919 passed, ruff and guards clean. Uniformity (seed 11): mean 0.4909, KS 0.0208.
- **One deviation, disclosed:** the `p_upper + p_lower == (2 + B)/(1 + B)` check is made in exact arithmetic, because two rounded floats miss it by one unit in the last place (B = 41). No tolerance.
- **Code 31 strict; tests 278 strict; tick 1 of 3.** Status `needs_review`.

---

## 16 Dec 2026 — B05I: the loop's own dispatch reaches the builder; renames in the merge gate

- **What now exists.** Report: `docs/v2/build/reports/B05I.md`.
  - **The builder step accepts the loop:** `allowed_bots: "github-actions"` on v2-agent-build's claude-code-action step. Exactly that bot, never `*`. Fixes runs #8–#10, refused as "non-human actor".
  - **Renames:** `changed_files()` returns a rename's `previous_filename` too, so a founder-owned source blocks auto-merge (Codex P2 on #112). Completeness is still counted per API record.
- **Checks:**
  - `test_chain_renames.py`: 6 passed (red first: 2 failed);
  - the workflow check: all pass (red first: 5 failed);
  - loop tests 339 passed; ruff and actionlint clean.
- **Found while checking:**
  - agent-build runs started by `github-actions[bot]` don't wake v2-loop through `workflow_run`;
  - the repository has no `schedule` runs at all yet.
- **Code +3 strict; tick 1 of 2.** Status `needs_review`.

---

## 15 Dec 2026 — B05H: the loop's merge end

- **What now exists.** Report: `docs/v2/build/reports/B05H.md`.
  - **The auto-merge switch, off unless the repository variable `AUTO_MERGE` is exactly `on`.** The loop then squash-merges a loop build's PR with `GITHUB_TOKEN` (`--match-head-commit`) only if all four hold for the head: the five checks passed; Codex reviewed the head with no inline comment; size S or M; no founder-owned path in `CODEOWNERS`. Then it dispatches `v2-record-merge -f pr=<n>` and notifies "merged automatically". Otherwise it labels, naming the failed condition.
  - **A draft is marked ready first** (`gh pr ready`, `GITHUB_TOKEN`) before asking Codex, labelling or merging (Codex P2 on #108, added to B05H by spec amendment #111).
  - **`v2-record-merge`:**
    - a `workflow_dispatch` input `pr`, gated to merged `claude/*` PRs into `v2-build`;
    - a placeholder Merged cell under `merged` status is filled from the squash commit's time, keeping the footnote mark (the #84/#83 fault);
    - one concurrency group per build;
    - a green record wakes `v2-loop`.
- **Checks:** 6 of 6 (red first, 0 of 6 on `v2-build`); `test_chain_merge.py` 32 passed (red first: ImportError); full suite 853 passed, 15 skipped (Mac parity); ruff, actionlint, shellcheck clean. **No live merge yet:** the switch is off.
- **Code +181 strict; tests 100 strict / 144 raw; 9 files; 0 libraries; tick 1 of 3.** Status `needs_review`.

---

## 15 Dec 2026 — B05G: the continuous loop

- **What now exists.** `v2-loop.yml` runs `v2/tools/loop/chain.py` (a pure decision function, like `next_action.py`) and does the one step it prints: start `fix-checks` or `fix-review` within ticks, ask Codex, label `ready-to-merge`, start the next build, or nothing. Report: `docs/v2/build/reports/B05G.md`.
  - **Wakes on:** `v2-agent-build`, `v2` or `v2-guards` finishing on `claude/**`; Codex's summary comment, created or edited; a heartbeat at :00 and :45. No `pull_request_review` trigger: its workflow file comes from the build branch.
  - **One build at a time:** nothing while an agent-build run is queued or running, and nothing new while a build PR waits.
  - **Notices:** comments by `github-actions[bot]` that @-mention the founder, once per kind and head (ready-to-merge, halted, ticks-exhausted), plus chain-step-failed on a `chronos-loop` issue. `chronos-halt` stops every run, the heartbeat included.
  - **`v2-agent-build`:** the `build` input is optional (chain.py picks); `gh pr ready` and `--undo` use `GITHUB_TOKEN`; a halted build ends green.
- **Checks:** 6 of 6 (red first, 0 of 6 on `v2-build`), every chain branch dry-run with a stub `gh`; `test_chain.py` 30 passed; full suite 797 passed, 15 skipped (Mac parity); ruff, actionlint, shellcheck clean. **Not yet run live** (check 8).
- **Deviation, recorded:** the chain acts only on PRs of `who: loop` builds, never on a founder-run build's PR.
- **Review round 1 (tick 2, by hand):** Codex's four findings on #108 fixed:
  - only `needs_review` enters the review chain, and a stale `building` PR resumes through `next_action`;
  - the halt is read with `facts.halt_in_force` (owner-only release);
  - `v2-agent-build` completions on `v2-build` wake the loop;
  - review threads are read to the last page, or the run refuses.
  - 41 chain tests; checks 6 of 6 (2 red against `dd6af9f`).
- **Code 389 strict (pre-cleared to 450); tests 197 strict / 309 raw; 5 files; 0 libraries; tick 2 of 3.** Status `needs_review`.

---

## 15 Dec 2026 — B06A: the oracle check reads text-encoded floats

- **What now exists.** `compare_oracle_outputs.py` reads B06's `{"float": "<text>"}` and `{"float[]": [...]}` values as numbers, under B19's rule (rtol = atol = 1e-12; `realized_sharpe` 1e-12 absolute; NaN == NaN; inf exact). Every other string, the ints and the argument hashes stay exact. Fixes the `v1-oracle` flake seen on #104 and #106 (`sample_skewness` seed 1005, about 2e-17 apart). Report: `docs/v2/build/reports/B06A.md`.
- **Checks:** 13 tests in a new `test_compare_oracle_outputs.py`; red first, 4 of 12; the #104 value passes, a 1e-9 change fails; tolerance-0 sabotage turns 4 red. Full suite 780 passed, 15 skipped (Mac parity); ruff clean.
- **Code +31 strict / +41 raw; tests 71 strict / 119 raw; 2 files; 0 libraries; tick 1 of 2.** Status `needs_review`.

---

## 15 Dec 2026 — B09A: migration runner fixes from #84's review

- **What now exists.** `apply_migrations` now refuses three things, each before it sends a single statement:
  - a missing migrations folder, a file where the folder should be, or a folder with no `.sql` file (the message names the folder);
  - a connection without autocommit (each migration must commit on its own).
- **Packaging.** The wheel carries `v2/migrations/` as `chronos2/mnemosyne/migrations/` (hatch `force-include` in `v2/pyproject.toml`, founder-owned, so the PR needs the founder's review). An installed package resolves that copy through `importlib.resources`; a source checkout falls back to `v2/migrations/`, which stays the source of truth and is unchanged. These are Codex's two P2s on #84 (`migrate.py:23`, `migrate.py:59`).
- **Checks.** 8 new tests in `test_store_migrate_b09a.py`. Red first, 7 of 8; the 8th is the "source checkout still applies `0001`" known answer, green on both sides by design. The wheel's `0001_foundation.sql` sha256 equals the base's (`f99408dc…`). Three sabotages each turned tests red. Sabotage 1 first exposed a test that matched `"autocommit"` in its own `tmp_path` name; it was tightened in step 3a. Full suite 693 passed; ruff clean; guards no findings. `COMPONENTS.md`'s PostgreSQL row gained the B09A clause.
- **Code +22 strict (`migrate.py`) and +5 raw (`pyproject.toml`); tests 102 strict / 148 raw, 8 cases; 7 files; 0 libraries; tick 1 of 2.** Status `needs_review`. Report: `docs/v2/build/reports/B09A.md`.

---

## 15 Dec 2026 — B06: Statistics I, the ported core and the v1 oracle

- **What now exists.** `chronos2.stats.core`: v1's 17 statistics functions (Lo SE, Newey–West, stationary bootstrap, PSR/DSR with floored `SR*`, effective trials, years to significance), same maths. Report: `docs/v2/build/reports/B06.md`.
  - **The v1 oracle.** `v2/tools/v1_oracle/dump_stats.py` runs in v1 and writes `stats.json` (17 functions × 50 seeds); CI's `v1-oracle` job regenerates it byte for byte.
  - **Parity** (`test_v1_parity.py`) under the amended rule, `|v2 − v1| ≤ max(1e-10·|v1|, 4·eps·n·S)` (#98). Exact parity runs on CI (Linux x86); on a machine that can't rebuild v1's inputs exactly (an Apple-silicon Mac) it skips with that reason (#99).
- **Checks:** 35 ported tests pass (block_p 7, effective_trials 10, lo_2002 2, newey_west_1987 5, politis_romano_1994 3, psr_dsr 8); B06's own known answers 10 of 10; five planted bugs each rejected on 50 of 50 seeds, in the test file and in `core.py` sabotage runs on the Mac. Full suite 735 passed, 15 skipped (Mac parity); ruff clean.
- **Deviations, recorded:** one blank line in `test_effective_trials.py` (ruff I001); two files the spec doesn't list (`stats_inputs.py`, `test_b06_known_answers.py`).
- **Code 366 strict / 661 raw; tests 410 strict / 782 raw; 16 files (over the M cap of 14, cleared by the founder); 0 libraries; tick 2 of 3** (tick 1 halted at step 4; tick 2: review round 1 by hand, the amended rule and step 6). Status `needs_review`.

---

## 15 Dec 2026 — B05F: the agent build workflow, fixed from the B13 run

- **What now exists.** Four fixes from B13's run (#93). Report: `docs/v2/build/reports/B05F.md`.
  - **The final-tree check.** In every mode of `v2-agent-build`, the builder runs `ruff check .` and the full v2 suite on its final tree before its last push, and fixes anything red without weakening a test.
  - **`fix-checks` mode.** A plain step hands the builder the failing checks on the PR's head, with up to 300 failing log lines per job. The builder fixes only those, as a counted review round, and halts if the ticks are used up.
  - **The lock release.** A last `if: always()` step releases `lock/<id>` with `lock.py`'s own `release`, only if this run's session (`agent-build-<run id>-<attempt>`) holds it.
- **`v2-record-merge.yml`, new.** When a `claude/*` PR is merged into `v2-build`, it opens `doc/<id>-merged`: `status/<id>.json` goes from `needs_review` to `merged`, and the build's LEDGER "Merged (UTC)" cell is filled.
  - **Tokens:** the PR is opened with `CODEX_TRIGGER_TOKEN`, in a step whose only call is `gh pr create`. Everything else uses the workflow's own `GITHUB_TOKEN`.
  - **The merge:** it squash-merges with `GITHUB_TOKEN` only if the branch is this run's, the diff is exactly the record, and all five required checks passed. Otherwise it comments and leaves the PR for the founder (founder's limits, on #94; rule 6 amended for record PRs only).
- **Checks:** 1–7 met; red first (6 of 6); five planted breaks each turned their check red. Full suite 603 passed; ruff clean; guards no findings; actionlint clean on both workflows. **Not yet run live:** the first proof is #95's own merge, which should record B05F through the new workflow.
- **Code 451 strict / 535 raw (workflow YAML, over the M cap of 400; the merge limits are about 110 of it); checks 611 lines, run by hand; 6 files; 0 libraries; tick 1 of 3.** Status `needs_review`.

---

## 14 Dec 2026 — B13: Data II, validate and clean

- **What now exists.** `chronos2.oceanus.validate`: v1's seven checks (naive timestamp, duplicate, out of order, gap, impossible value, OHLC, outlier >25% close-to-close), named by a `SeriesKey`. It reports and changes nothing. `chronos2.oceanus.clean`: v1's policy with v1's defaults. It sorts, drops duplicates and impossible rows, flags outliers rather than removing them, and refuses `fill_gaps=True`. It now also returns every dropped row with its reason (`duplicate` / `impossible` / `outlier`), every hole in the output as a half-open UTC range (for `Footprint.gaps`), and the report's flags on bars it kept. It refuses a report that does not describe the frame.
- **Checks:** v1's 7 + 7 tests ported and passing; 44 new cases: a 3-bar gap stays missing and is one range; output times ⊆ input times on 5 fixtures × 3 policies; no `ffill`/`bfill`/`fillna`/`interpolate` anywhere in `oceanus/`; `dropped + output == input`; a 40% bar kept with a flag; the same frame and `snapshot_hash` twice. Red first, for a missing module; five planted breaks each turned a test red.
- **Deviation, recorded:** the ported tests' call sites pass `KEY` and a report, because the spec's new signatures and "imports changed only" cannot both hold (B12 did the same). Not cleared by the founder.
- **Code 300 strict / 466 raw; tests 311 strict / 510 raw, 58 cases; 9 files; 0 libraries; tick 2 of 3** (tick 2: review round 1 by hand, lint only: two test files' import order, no logic change). Status `needs_review`. Report: `docs/v2/build/reports/B13.md`.

---

## 14 Dec 2026 — B19: synthetic world generator

- **What now exists.** `chronos2.fixtures.generator`: v1's generator of made-up markets with a planted answer (single drift, or bull/bear regimes), ported with the same draws in the same order; `GENERATOR_VERSION` stays `"v1"`, `provenance()` is `synthetic:v1@7c0b19aa`. Frames pass B12's `validate_frame_shape` and are never written to disk.
- **Parity with v1: exact.** `v2/tools/v1_oracle/dump_generator.py` ran v1's generator in the v1 environment on the five touchstone frames (T-a1, T-a2, T-b, T-c, T-d; checked against v1's `touchstones.py` before writing) and five extras → `v2/tests/known_answers/v1_oracle/generator.json`. v2's `snapshot_hash` and realised Sharpe equal v1's on 10 of 10, across numpy 2.5.1 (v1) and 2.5.5 (v2), so no halt.
- **Planted answer:** v1's 7 × 1,000-frame test, ported, passes; the means sit 0.002–0.019 from target, inside ±0.05.
- **Deviations, recorded:** built on instruction while the loop named B13; one ported test calls `validate_frame_shape` (v2 has no `validate` before B13); Sharpe parity compared by `repr` because v1 returns `NaN` for a two-bar frame; `int(round())` → `round()` for lint; code 263 strict vs the S cap of 150 with the oracle tooling counted (generator alone 105), recorded under V2-D54.
- **Not B19's:** 20 loop lock tests fail on this machine and on the base commit alike (global git `safe.bareRepository=explicit`).
- **Review round 1 (by hand, 14 Dec).** CI showed exact-hash parity can't hold across machines (last-bit float differences, not a port bug). Following the amended spec (#89), the oracle now stores v1's frames as zstd Parquet (10 files, 5.2 MB). Parity is exact on non-floats and within 1e-12 on floats and Sharpe, and the hash is recorded, not asserted. Two planted bugs (prices one bar late; log-return sign flipped) turned the parity tests red on the Mac and in CI, and were reverted. `v1-oracle` stays red until B05E moves it to the same rule.
- **Code 275 strict / 445 raw (oracle tools included); tests 182 strict / 293 raw, 32 cases; 8 files plus 10 Parquet frames; 0 libraries; tick 2 of 2, 1 review round.** Status `needs_review`. Report: `docs/v2/build/reports/B19.md`.

---

## 14 Dec 2026 — B05E: the agent build workflow, fixed from the B19 trial

- **What now exists.** In `v2-agent-build.yml`, the builder stops after its last push. A last plain shell step, the only one with `CODEX_TRIGGER_TOKEN`, waits for the PR's checks (`gh pr checks --watch --fail-fast`, 20 min). Only if all pass does it run `gh pr ready` and comment `@codex review`; otherwise the PR stays (or becomes) a draft with a comment naming what failed, and the run is red. The builder lost `gh pr ready` and `gh pr comment`, and its report lists its permission denials (`show_full_output` stays false). The Claude step gets 60 minutes. Report: `docs/v2/build/reports/B05E.md`.
- **`fix-review` mode.** A new `mode` input. It gives the builder the PR's unresolved Codex P0/P1 threads in a file. The builder fixes only those, as a counted review round, and halts if the ticks are used up.
- **`v1-oracle` by B19's parity rule.** `v2.yml`'s job runs the new `v2/tools/v1_oracle/compare_oracle_outputs.py` instead of `git diff --exit-code`: non-floats exact, floats within 1e-12, Sharpe within 1e-12 absolute. B19's `generator.json` hash is printed, not failed; every other hash stays exact.
- **Lock tests.** The three lock test files' git helpers allow a bare repository in their own env only (founder-approved edit to frozen tests). Under the action's `safe.bareRepository=explicit`, the 20 failures become 260 passed. The action's protection is kept.
- **Checks:** 1–8 met; red first (8 of 8); four planted breaks each turned their check red. **Not yet run live:** the workflow runs from `v2-build`, so after merge. `fix-review`'s live proof is the first later PR where Codex raises a P0/P1 (not #88, which Codex never reviewed).
- **Code 277 strict; tests +66/−3 lines in 3 files; 7 files; 0 libraries; tick 1 of 3.** Status `needs_review`.

---

## 14 Dec 2026 — B05D: a build started from the Actions tab

- **What now exists.** `.github/workflows/v2-agent-build.yml`. From GitHub's Actions tab, one named build (default B19) runs on GitHub's machines as the Opus builder, under the builder rules. It opens a draft pull request into `v2-build`, marks it ready, and comments `@codex review`. It never merges. An open `chronos-halt` issue, or a halt check that cannot run, stops it before anything happens. A bad build id is refused. One run at a time; 90 minutes each; the daily schedule is present but switched off. Handbook §2 says how to run and stop it. Report: `docs/v2/build/reports/B05D.md`.
- **Identity.** No `github_token`, with `id-token: write`, so it signs in as the Claude GitHub App. In agent mode the action's v1 source points `git` and `gh` at that token, so its pull requests should start `v2-guards`. Read in the source; not yet seen live.
- **Additions, stated in the report:** `--permission-mode default` (otherwise the tool list is not strict), `--model opus`, setup-uv, `TZ: UTC`, a full-history checkout.
- **Checks:** 1–6 met (actionlint 1.7.12 clean, after being seen red on a broken copy). The spec's break and a second break both turned check 3 red. **Not yet run on GitHub**: the first real run is after merge.
- **Review round 1 (Codex P1):** the job now has `v2.yml`'s Postgres service and `CHRONOS2_TEST_DSN`, because the full suite needs Postgres (`test_postgres_select_1` fails without it). New check 7 pins it to `v2.yml`.
- **Code 112 strict / 150 raw (workflow) + 8 handbook lines; tests 0 in the repository (153-line check script in the report); 5 files; 0 libraries; tick 2 of 2.** Status `needs_review`.

---

## 1 Dec 2026 — B12: Data I — bar schema, Parquet store, snapshot hash

- **What now exists.** `chronos2.oceanus`: v1's bar schema (`Timeframe`, `BAR_COLUMNS`, `Bar`) plus `SeriesKey` and `validate_frame_shape`; a versioned Parquet store with one series per folder (each file records its key), refusal of stacked multi-asset frames, and half-open `get_range` that refuses bare dates; and `snapshot_hash`, built a column at a time and equal to v1's hash on 20 of 20 frames that v1 hashed itself (`v2/tools/v1_oracle/dump_snapshot_hashes.py` → `v2/tests/known_answers/v1_oracle/snapshot_hashes.json`).
- **Speed** (one million one-minute bars, this session's 2-vCPU machine): v2 2.65–3.82 s, v1's own code 6.11–6.69 s, same hash. On GitHub the 5-second test passed, but it also passed at step 3 with v1's row-by-row loop, so it does not tell the two apart. Python's float `repr` dominates; Arrow's faster formatter writes some numbers differently and is not used.
- **Deviations, recorded:** the ported store tests' call sites follow the spec's new signatures; `# noqa` markers on five kept v1 lines; `Bar` ported although Deliver 1 does not name it (the ported tests need it); lines within the M caps counted strictly, over them raw (V2-D54).
- **Code 393 strict / 630 raw (oracle tools included); tests 542 strict / 811 raw, 155 cases; 14 files; 0 libraries; tick 1 of 3.** Status `needs_review`. Report: `docs/v2/build/reports/B12.md`.

---

## 1 Dec 2026 — B09: Trial store I — Postgres harness, migrations, append-only, audit

- **What now exists.** Mnemosyne's first table, the journal, in Postgres: the account code logs in with may only add and read (8 of 8 destructive statements refused with `42501`), the owner is stopped by triggers (`P0001` on update, delete and truncate), and `audit()` finds a row a superuser changed or deleted with the triggers off. A migration runner applies `v2/migrations/` in number order, once each, and refuses if an applied file was edited. The test harness makes a throwaway database per session (and a copy per test), and fails with one line, never skips, when Postgres is not there. Report: `docs/v2/build/reports/B09.md`.
- **Checked on GitHub only** [run, read through the API]: step 2 red (`No module named 'chronos2.mnemosyne'`), step 4 `440 passed`. This cloud machine's Postgres asks for a password and the permission system refused switching it to trust, so no database test ran here; the cloud-vs-CI halt check is not done (open question in the report).
- **Library:** `psycopg[binary]` 3.3.9 (LGPL-3.0-only), named in the spec; `v2/pyproject.toml` and `v2/uv.lock` are founder-owned, so the pull request needs the founder's review. `COMPONENTS.md` PostgreSQL row updated.
- **Code 220 / tests 363 lines (strict; raw 330 / 536); 13 files; 24 test cases; tick 1 of 3.** Status `needs_review`.

---

## 1 Dec 2026 — G1: `main` brought into `v2-build`; the move of `main` opened

- **#79** merged `main` into `v2-build` once, by a real merge commit (`dec3009`), bringing #16 (specs B43–B50 and their lines in the ladder, blueprint, cards, handbook, ledger and specs/README); the two conflicts kept `v2-build`'s text. "Allow merge commits" was ticked on `v2-build`'s ruleset for that merge and unticked straight after (read back: squash only).
- **The move of `main`** is pull request #81, opened by the automation: #80, opened from the founder's account, could not be approved by its own author and was closed. Pre-flight with the repository's own guard code on the exact move: 7 checks ok, no findings.
- `main`'s rule "approval of the most recent reviewable push" means the founder's approval cannot cover a push he made himself (`dec3009`, his merge of #79); this entry, merged by the automation, is the newest push the move carries.

---

## 1 Dec 2026 — B05C: the gate's own path

- **What now exists.** The move of `main` passes its required `plumbing` check: on a gate move, a library counts as approved when a merged build's spec named it (the real G1 move went from 8 findings to none). The loop reads `main` from a clone that holds only `v2-build`, and stops with a reason if it cannot (a fresh single-branch clone no longer lists G0 as waiting). Report: `docs/v2/build/reports/B05C.md`.
- **Correction found while building:** the hourly scheduled runs most likely already see `main`; the stuck-for-ever case applies to hand-made shallow clones. The fix is kept, as approved.
- **Code +169 / −7 raw; tests 2 new files, 12 cases; 0 libraries; tick 2 of 2 (round 2: test 5 asserts the full text, review r1 finding 1).** Status `needs_review`.

---

## 1 Dec 2026 — the founder's G1 answers recorded

- **Locked:** V2-D52 (builder and reviewer on one GitHub account, separate sessions; was O-17), V2-D53 (the Mac's Claude Code logs in as the automation before B26; was O-18), V2-D54 (a line-cap overrun inside the tick budget is a recorded deviation, not a halt; was O-21).
- **Chosen, not locked:** O-19 option (a), kept narrow: one small fix build before `main` moves; O-20 not in it (the founder stays the off switch); P-20 not now, revisit at G2; P-24 kept open; Claude Pro kept, Pro or Max after B06–B08.
- Given by the founder in chat on 1 Dec (UTC), recorded in `CHRONOS_V2.md` §10 and §12 by the B05B builder session.

---

## 1 Dec 2026 — Gate G1 audit: phase 0 checked from clean; the write-up is ready, the move of `main` is blocked

- **Who:** the G1 auditor, an Opus session dispatched by `/chronos-tick` under `lock/g1`, which built and reviewed none of phase 0. Branch `gate/g1`, no role trailer (gate branches carry none). Report: `docs/v2/build/gates/G1-report.md`; every rule file that changed in the phase, with its diff: `docs/v2/build/gates/G1-rule-changes.md`.
- **Re-run from clean** [run]: `main`'s v1 tests (315) against `v2-build`'s v1 code, 315 passed, matching `main`'s own collection; `main` holds no v2 tests. v2 suite 403 passed here plus the Postgres test, which needs a password in this workspace and is green on GitHub. The guards re-run on four merged pull requests: all green. Every merge time, line count and review round in `LEDGER.md` reproduced from git and GitHub, except B03's halt, which the ledger had missed (corrected in place).
- **Separation checked against the commits' session links:** no build was reviewed by the session that built it; B01 and B01A's DeepSeek builder left no session link. Three role crossings, all already disclosed by the builds, listed in the report.
- **Hand-made sabotage run** (B22 does not exist yet): 40 single changes, 30 caught, 10 survived — 4 harmless, 6 real test gaps (the gate branch's limits, the loop's read of `main`, two datetime rules in the fingerprint, the empty time range, one lock safety rule).
- **What broke** [run, with the repository's own scripts]: the move of `main` fails its required `guards` check (`plumbing`: every library B01 added reads as unnamed, 8 findings); the write-up cannot merge `main` as the B03 spec says (`branch_kind`: 14 findings), and `v2-build` takes squash merges only; `main` and `v2-build` conflict in two files; a cloud session's single-branch clone cannot read `origin/main`, so after the move the loop would answer "the move of main is next" for ever instead of starting B06. Master doc O-19; the founder's decision 1 in the report.
- **Records updated:** master doc header, §1, §2a, §12 (O-16 resolved; P-20, P-23, P-24 carry G1's measurements; P-22 brought over from `main`; new O-19–O-23; the open-question counter corrected to O-24). §10 unchanged: O-17 and O-18 wait for the founder's "lock it". `BUILD_NOTES.md` §1 gains phase 0's traps; `COMPONENTS.md` v2's libraries with versions and licences; `CODEBASE.md` the workshop's files; `LEDGER.md` the first re-sizing row (57 builds, 6 gates). `main`'s 17 Nov changelog entry, which had never reached `v2-build`, is brought over below.

---

## 27–30 Nov 2026 — B05B: the first unattended runs

- **What now exists.** The loop has built, reviewed and **merged** a build with nobody touching anything (B96, 30 Nov, the founder's option 1 after review round 1), from an hourly scheduled task in the cloud. Before that it built and reviewed B97 unattended; a dispatched reviewer caught a planted one-word defect whose report denied it (B98); the loop refused to go on with a build that had failed review twice (B99). Every lock was released; nothing reached `main`. Report: `docs/v2/build/reports/B05B.md`; step 2's settings: `probe/B05B-deliver5.md`; HANDBOOK §6 "What a tick costs".
- **Costs:** a build tick about 9% of the five-hour allowance, an idle tick about 3%; review and merge not measured, to be measured on B06–B08 (founder, 30 Nov).
- **Not met:** B97 itself needed the founder (he merged it by hand); nothing switches the task off by itself.
- **Changed on the way:** the default branch is now `v2-build` (scheduled sessions load their agents from it); `main`'s ruleset now targets `main` by name, after targeting "the default branch" left `main` unprotected 28–30 Nov. The connectors stay on the task by the founder's decision.
- **Pull requests:** #61, #63, #65, #68, #69, #70, #71 (merged by the loop), #72 merged; #66, #67 closed. **Code 0; tests 0; 15 deviations, listed in the report.** Status `needs_review` (round 2).

---

## 30 Nov 2026 — B96: the probe build again, so the loop's own merge can run; built by a session the loop dispatched

- **What now exists.** `scratch/probe/b96.md`, one 93-byte sentence, and `scratch/probe/b96_check.sh`, which prints PASS only if that file's sha256 is the spec's `be72cf31…6838`. Nothing in Chronos itself changed. Claimed under the loop's lock (`lock/b96`, taken by the tick at 21:08:37 UTC), check committed and seen red first (`No such file or directory`, exit 1), file added and check green, two deliberate breaks of the file both red, report up for a separate review. Pull request [#71](https://github.com/vedantgautam1/chronos/pull/71).
- **Not yet shown:** the review and the loop's own merge, which is what B96 exists for. Those are later ticks; B05B's report records them.
- **Locally:** `1 failed, 403 passed`, the one failure `test_postgres_select_1`, as on `v2-build` in the same session: Postgres was started, but the permission system refused switching it to trust auth, and that was not worked around. CI's `tests` job on step 1's commit: `404 passed`. ruff clean; guards 7 ok.
- **For the gate:** a new trap, `Chronos-Role` must be in the commit message's last paragraph with the other trailers or the `roles` guard reads no role (caught before any push) · a dispatched builder still has no shipped `still_mine`/renew command · #68 left `scratch/probe/b97*` and B97's CHANGELOG section on `v2-build`.
- **Code 0; check 10 strict / 13 raw; 5 files; 0 libraries; tick 1 of 2.** No deviations. Status `needs_review`.

---

## 28 Nov 2026 — B97: the probe build, built by a session the loop dispatched

- **What now exists.** `scratch/probe/b97.md`, one 94-byte sentence, and `scratch/probe/b97_check.sh`, which prints PASS only if that file's sha256 is the spec's `c758daee…71fd`. Nothing in Chronos itself changed. The point is the path: claimed under the loop's lock (`lock/b97`, taken by `/chronos-tick` at 00:09:18 UTC), check committed and seen red first (`No such file or directory`, exit 1), file added and check green, report up for a separate review. Pull request [#64](https://github.com/vedantgautam1/chronos/pull/64).
- **Not yet shown:** that the review and merge also run with nobody at the keyboard. Those are later ticks; B05B's report records them. The sentence in `b97.md` is the spec's text, not this build's finding.
- **Locally:** `1 failed, 403 passed`, the one failure `test_postgres_select_1`, as on `v2-build` in the same session: the permission system refused switching local Postgres to trust auth, and it was not worked around. CI's `tests` job on step 1's commit: `404 passed`. ruff clean; guards 7 ok.
- **For the gate:** a dispatched builder has no shipped command for `still_mine`/renew (this one wrote a helper over `lock.py`, outside the repository) · a cloud session's Postgres starts on password auth · GraphQL is refused, so pull requests go through `gh api`.
- **Code 0; check 10 strict / 13 raw; 5 files; 0 libraries; tick 1 of 2.** No deviations. Status `needs_review`.

---

## 27 Nov 2026 — B05A: the lock works from the cloud, and every release says whether it happened

- **What now exists.** The loop's lock is taken and released through `git push` (`GitPushRefs` in `v2/tools/loop/lock.py`), which a cloud session can do, rather than through the REST routes its proxy refuses. A release moves the `lock/<id>` branch onto a **release marker** commit (`Chronos-Lock-Released:`), because the cloud cannot delete a branch; `facts._locks` skips markers, and `loop_cli.py` builds the new backend through `production_refs`. Every push is judged from `--porcelain` and the exit code: a rejection is a lost race (`False`), anything else raises `LockError` with git's stderr, and a failed release always raises. `GitHubRefs.delete` stops discarding GitHub's answer.
- **Proved against GitHub from a cloud session** (`prove_lock_by_push.py`, 27 Nov 20:25 UTC): **20 of 20 acquire pairs and 20 of 20 take-over pairs with exactly one winner, 0 re-runs**; acquire → renew → release, after which `facts._locks` was silent. On GitHub a lost race comes back `[remote rejected] (cannot lock ref …)`, so every `!` line counts as lost. End to end: `loop_cli.py finish --build ZZ-PROOF-B05A` printed "Lock on ZZ-PROOF-B05A released." and `next_action.py` exited 0.
- **Halted once, at step 2, on a spec defect.** Deliver 3 made two frozen `test_lock.py` tests red (their `FakeGh` answers every call `(1, "{}")`). The founder chose option (a): amendment [#60](https://github.com/vedantgautam1/chronos/pull/60), written by this builder session and **not yet merged**, lets those two tests give the delete a success answer and lists `test_lock.py` in `touches` as well as `may_modify_tests` (the `scope` guard admits only `touches`). Two lines changed; every assertion stands. Until #60 merges, the guards' `scope` and `frozen_files` flag `test_lock.py`; replayed onto #60, all seven pass. [Reviewer r1 correction: true when written; #60 has since merged into `v2-build` at `1a3c35d` and into the branch at `76a9d08`, and all seven guards pass on the branch itself.]
- **Deviations:** no lock taken for the build (the founder's instruction); the amendment; the builder writing it; building on before it merged. All in `reports/B05A.md`.
- **New traps for `BUILD_NOTES.md`:** a released lock's branch stays, so read the tip · `--porcelain` and the exit code are a push's only trustworthy outcome · a lost race on GitHub can read `remote rejected` · a single-branch clone fetches no `lock/*` tips · `may_modify_tests` needs `touches` too.
- **Left behind:** `lock/b05a-probe` and `lock/zz-proof-b05a` (released), deletable from the Mac.
- **Code 268 strict (cap 400); tests 304 strict, 19 cases (cap 600); 10 files; 0 libraries; tick 1 of 3.** 404 passed, ruff clean. Status `needs_review`.
---

## 27 Nov 2026 — Two builds added before G1: B05A fixes the lock for the cloud, B05B runs B05's unattended probes

- **Why.** B05 merged (27 Nov 19:32 UTC) with the walls proved and the loop never run: a cloud session cannot take the lock, so the scheduled task cannot run a tick, and `GitHubRefs.delete` reported a release it had not made. The founder accepted that on 23 Nov and asked for the lock to be fixed in its own build; on 27 Nov he asked for the next step to be lined up.
- **Measured before writing the spec** (from a cloud session, on `refs/heads/lock/b05a-probe`): `git push` with `--force-with-lease=<ref>:` creates a ref only if absent; a second create is refused (`stale info`); a non-fast-forward plain push is refused; a fast-forward is accepted; **10 of 10 racing pairs had exactly one winner**, every loser exit 1. So `git push` gives the lock both properties its design rests on, through the proxy that refuses the REST writes. The probe branch is left behind; a cloud session cannot delete it.
- **`specs/B05A-lock-from-cloud.md`:** a `GitPushRefs` backend beside `GitHubRefs`; release becomes a marker commit (`Chronos-Lock-Released:`) because the cloud cannot delete a branch; `facts._locks` skips markers; `GitHubRefs.delete` raises instead of discarding GitHub's answer; every push decided from `--porcelain` output and the exit code, rejections returning False and transport failures raising. 19 known answers, all against a real `file://` remote, and the 20 + 20 race proof repeated on GitHub from a cloud session. Every existing test stays frozen. Not in it: checking that a release is by the holder (a frozen test releases a lock its object did not take), for G1.
- **`specs/B05B-unattended-probes.md`:** B05's Deliver 5–6, steps 3–7 and known answers, unchanged, plus the housekeeping B05 left (delete the review-watcher task, strip the build-loop task's connectors, revoke the classic token), every probe lock released, and **how many build-plus-review cycles one five-hour window allows on Pro**, which decides Pro or Max at G1.
- **Ladder, blueprint, ledger:** B05A and B05B inserted before G1; G1 now needs B05, B05A and B05B. Both are `who: founder`, Opus, size M, 3 ticks.
- **Master doc:** "Last updated" and two open questions, **O-17** (builder and reviewer on one account for now, B05 option (c): the founder's 27 Nov choice, because a second subscription is not affordable today) and **O-18** (log the Mac's Claude Code in as the automation: the founder's 27 Nov choice). Both to lock at G1; neither is in §10. §2 still lags, per §14 rule 3.
- **Based on:** `reports/B05.md`, `reviews/B05-r1.md` and `-r2.md`, `lock.py`, `facts.py`, `loop_cli.py` and their tests as on `v2-build` at `cb64786`, and the 27 Nov push measurements above.

---

## 23–27 Nov 2026 — B05: GitHub's own rules, attacked twelve ways — nine of nine refused, and the loop still cannot run itself

- **What now exists.** Before this build anything with access to this repository could do anything to it: no rules on `main` or `v2-build`, one account doing everything. Now a second GitHub account (`vedant420420`, collaborator, no admin) does the automated work, two active rulesets govern both branches, and the fence has been **attacked rather than assumed**. GitHub refuses the automation a spec change, any founder-owned file, a direct push, a force-push, a branch deletion, a branch rename, any change to the rules themselves, and **any merge into `main` without the founder's approval**. It refuses to let it keep an approval it invalidated by pushing again. And when it posted five forged `success` statuses on a commit where **nothing had run**, GitHub refused the merge and named the ground: *"not set by the expected GitHub apps."* Every refusal is quoted verbatim in `probe/B05-attack-results.md`.
- **All nine attacks the gate asks to be refused are refused for the reason named** (A1–A9), plus A10 the control **merged** (squash, zero approvals, no reviews), which is what makes the refusals mean something rather than reflecting a branch nobody can write to. A12: two collaborators and one GitHub App, read; deploy keys and the bypass list could not be read by either identity.
- **A1–A3 were first reported as impossible to isolate; round 1's review showed otherwise.** A `main`-based head that brings its own workflow gets all five required contexts reported green by GitHub Actions, so the approval rules are the only thing left (A1: PR #51, refused with "New changes require approval from someone other than the last pusher." alone). A2 and A3 were run the same way with the founder on 27 Nov: A2 (PR #54, the founder's pull request, the automation pushed and approved it itself) "New changes require approval from someone other than vedant420420 because they were the last pusher."; A3 (PR #55, the founder approved, the automation pushed, the review went `APPROVED` → `DISMISSED`) "New changes require approval from someone other than the last pusher." All three closed unmerged; `main` never left `31e409a`. A `v2-build`-based head conflicts with `main` in two files (CHANGELOG.md, CHRONOS_V2.md), not wholesale. "Not in scope" defers the *re-run* at G1, not the first run: no spec defect. A2 and A3 were run by a session acting as the automation *[reviewer r2 correction: previously unnamed; it was the round-1 reviewer's session, `session_01PidDBuwWA5M9BZSqSD1AFg`, which also ran A1, so all three refusal texts rest on that one session's capture. On `main`, A1 and A3 are over-determined by the last-push rule; see `reviews/B05-r2.md`, findings 1 and 2]*; the round-2 builder verified the record through the API, and quotes the refusal texts as that run captured them, since GitHub keeps no record of a refused merge's message.
- **What stops a merge into `main` is the approval rule, and only that.** `main`'s required checks are not part of the wall before G1: each of #51, #54 and #55 got all five contexts green from a workflow the pull request itself brought. So A4 proves forged **statuses** are refused on both branches; forged **checks** are refused on `v2-build`, where `.github/` is founder-owned, and **not** on `main` until `CODEOWNERS` reaches it at G1. Round 1 had called `main`'s required-checks rule a wall; that said more than A4 shows.
- **On the Mac, Claude is the founder.** A Claude Code session on the Mac uses the local `gh` login, `vedantgautam1`: owner, admin, only code owner. Every wall above exempts that account. Until `lock.py` is fixed, by-hand builds run on the Mac, so they are protected by guard rails only. HANDBOOK §2 now says so; G1 must choose between logging the Mac's Claude Code in as the automation and accepting that in writing. *(Round 1 said instead that the walls rest on the Claude app's permission set and that one click could remove one. That named the wrong mechanism: A6 ran on the Mac with a classic token, outside the app, so it measures the collaborator role. Its refusal stands on its own evidence: the same token lists ruleset 27930220, gets `404` on `PUT` to it, and reads it back unchanged.)*
- **The build halted at step 0 on 20 Nov and the founder settled it on 23 Nov.** A cloud session cannot take the lock: `POST /git/commits`, `POST /git/refs`, `PATCH` and `DELETE /git/refs` are all refused by Anthropic's session proxy, so `lock.py`'s `acquire()` raises before any agent is dispatched. Worse and measured by running rather than reading: **`release()` discards the API return code**, so it reports "Lock released." on a lock still held. `lock.py` is founder-owned and outside `touches`. He chose to keep unattended operation as the goal, fix the lock in its own build, and take Deliver 1–4 now.
- **So Deliver 6 was not done and Deliver 5 is half done, and nothing here claims otherwise.** B97, B98 and B99 never ran. The scheduled task exists ("Chronos build loop", Opus, hourly at :07, push on, prompt as specified) and is **switched off on purpose**. It carries seven connectors, Gmail and Google Drive among them, and `permission_mode: auto`, none of which the spec names; strip them before it is ever switched on. The spending-limit half is done: a **$20 monthly cap on usage credits**, 23 Nov. The per-tick cost is **void, not deferred**: no tick ran.
- **Deliver 3's read-back caught a configuration that looked perfect and protected nothing.** Both rulesets read back `enforcement: active` with every sub-setting correct, and both targeted `refs/heads/MAIN`, a branch that does not exist. `GET /rules/branches/main` → `[]`. **No attack was run in that state.** A ruleset's own configuration is not evidence; `GET /rules/branches/<branch>` is.
- **The spec names two required checks that do not exist.** It asks for `guards` and `earlier-tests`; GitHub reports `guards (from the base commit's copy)` and `earlier-tests (the base's tests, this branch's package)`. Requiring the spec's names would have blocked every pull request permanently. Spec defect, not a build defect; the real names were used.
- **A11 is a guard rail and is recorded as one.** GitHub permitted all three attempts to lift a halt (closing the issue, stripping the label, deleting the label) and the loop answered halted every time, in round 1's reconstruction and again in review r1's clean re-run. But that is `facts.halt_in_force`, a script the automation's own sessions run. *(Round 1's remark that it "walks the timeline in list order rather than by timestamp" is withdrawn: GitHub's own timestamps on #48 are inverted, so sorting would change nothing.)*
- **PR #37 was merged into `v2-build` before review, and it was not documentation only.** It was this build's own branch and carried `probe/measure-env.sh`, 139 lines of one of the build's two scripts, which makes live writes. Review r1 reviewed it. Merging a build branch before its review bypasses the one check builds 1–5 have.
- **What this proves less than it looks.** Nothing ran unattended; the scheduled task has never fired. The gate path `v2-build` → `main` conflicts today in `CHANGELOG.md` and `CHRONOS_V2.md`, to resolve before G1's move. A12 is narrower than "two identities": deploy keys, the bypass list and the Claude app acting as itself are unread or inferred. "Default workflow token permissions: read" has not been read back.
- **New traps for `BUILD_NOTES.md`:** a cloud session can create and force-push a branch and **cannot delete one** · `POST /git/commits` is refused as well as `/git/refs` · Mac sessions use the local `gh` keychain, which is the founder · required-check names come from a job's `name:` override, not its key · `GET /rules/branches/<branch>` is the only reliable answer to "is this branch protected" · GitHub answers **404, not 403**, when a token may not administer a resource · a required check pinned to GitHub Actions is satisfied by any workflow a pull request brings, unless `.github/` is code-owned on the target · GitHub keeps no record of a refused merge's message.
- **Open for the founder:** the Mac's identity (above) · `lock.py` needs its own spec · delete the "Chronos review watcher" task (off; writes statuses without a lock; checks the current label, which the automation can defeat) · strip the build-loop task's connectors · **revoke the automation's classic token** from the Mac run, which nothing records as revoked · read deploy keys, the bypass list and the Actions default token permission from your screen · `require_extra_approval_for_unattributed_changes` (true on `main`, added no reason to A2/A3) and `require_last_push_approval` on `v2-build` (off, pending a second A10) · the Claude app's pending permissions request, a deliberate yes or no.
- **Based on:** `specs/B05-first-unattended-run.md` and `specs/README.md` read from `origin/v2-build` and hashed (`1d6423e1…`, `c18ca9b0…`, both matching in both rounds), `BLUEPRINT.md` §2.3–2.6, `gates/G0-redteam.md`, `reports/B02–B04`, `reviews/B05-r1.md`, `HANDBOOK.md` §1–§6, `CODEOWNERS`, and GitHub's own answers throughout, which are the only evidence this build has.
- **Code 222 strict (cap 400), two measurement scripts; tests 0; files touched 8 (cap 14); 0 new libraries; tick 3 of 3.** Nothing is over its caps, and that is **not** a success: the build ends inside budget only because a third of it could not be done. 385 passed, ruff clean, 7 guards ok. Round 2 of review requested; status `needs_review`.

---

## 20 Nov 2026 — B04: the loop's hands — four commands, four agent definitions, three templates

- **What now exists.** B03 decided what the loop should do next; it had no way to do it. B04 is the hands. Four commands — **`/chronos-tick`** (one action then stop: fetch, ask `next_action.py`, refuse on the wrong model, take the lock, dispatch, release, report), **`/chronos-status`** (three plain sentences, read-only), **`/chronos-halt`** (opens a labelled `chronos-halt` issue; everything then refuses to act), **`/chronos-resume`** (turns the loop back on and **never** lifts a stop) — as four thin `SKILL.md` files over one shared helper, `.claude/skills/chronos-tick/loop_cli.py`. Four agent definitions in `.claude/agents/`: `chronos-builder-opus` and `chronos-builder-sonnet` (bodies byte-identical, 5,809 bytes, asserted not eyeballed), `chronos-reviewer` and `chronos-auditor`, both Opus. Each pins its own `model` — never `fable`, never `inherit`, never omitted. Three templates in `docs/v2/build/templates/`. 71 new test cases, 309 → **380**.
- **Four decisions went to the founder before step 1, and all four changed what was built.** (a) **`/status` and `/resume` are built-in Claude Code commands**, and the official skills reference says a skill's `name` sets the command you type *"unless another command already uses that name"* — so two of the four names the spec asked for would never have reached the founder, and if one had won it would have broken `HANDBOOK` line 252, which tells him to type `/status` to check his model. He chose to prefix all four. (b) The spec's **second "Halt if" fired**: a skill cannot read the session's live model (`ANTHROPIC_MODEL` is read at start-up and goes stale on `/model`; no documented variable carries it into a shell), so the check is done both ways — a guard rail in `/chronos-tick` plus the structural pin in each agent's `model`. (c) Markdown instruction lines are reported separately from the 400-line code cap. (d) A small helper script carries the mechanical parts so the five behavioural known answers are real tests rather than prose.
- **B03's finding 3 is closed in the caller, which is where B03 said it belonged.** `/chronos-tick` runs `git fetch --no-tags --prune origin` before anything else. Without it, on a stale clone four facts read empty at once — a build's status, its review count, its lock age and its head sha — and a build that has failed review twice is told to `RESUME_BUILD` where row 17 says `HALT`. An addition to Deliver 2, which says nothing about fetching; it makes the spec's intent work rather than changing it. Findings 1, 5 and 8 are **out of this build's reach** (`v2/tools/loop/**` is not in `touches` and `v2/tests` is frozen) and are recorded as an open question for the founder, not a recommendation.
- **The three-tick cycle ran by hand on a toy ladder**, driving the real `loop_cli`, ladder loader, `decide()`, `facts.gather` and real git, with only GitHub stubbed: `START_BUILD B97` → `chronos-builder-opus`, `REVIEW B97` → `chronos-reviewer`, `MERGE B97`, producing a builder commit with the builder trailer, a review file naming it, a reviewer commit setting `merged`, every commit carrying a role trailer, and the lock taken and released on all three ticks. **B02's guards on the toy branch: 7 ok, no findings, exit 0.**
- **Step 6's last clause cannot be met as written, and this is measured, not argued.** "A toy ladder in a **temp repository**" and "B02's guards green on the toy **pull request**" are mutually exclusive: `git merge-base` between the toy branch and `origin/v2-build` is **empty** and the toy tree contains no `v2/`, so pushing it to this repository would read as deleting the entire project. Covered in two halves instead — the guards judging the toy cycle's artefacts (above), and the guard plumbing green on this build's own pull request #34: `v2-guards` run `44790177799`, job `136475464417` *"guards (from the base commit's copy)"* **success**, job `136475463830` *"earlier-tests"* **success**; `v2` run `44790177762` green on `lint`, `tests`, `v1-oracle`. Recorded as a spec defect with suggested wording.
- **Spec defect: the "three original bullets" are four.** `CLAUDE.md`'s Build loop section has four bullets on `v2-build`; Deliver 5 and the Known answer both say three. The fourth arrived in blueprint v0.3 and B04's spec was written in v0.4 without updating the count. All four are preserved — the fourth is the answer to red-team second-pass finding 4, so matching the miscount would have removed a protection. Verified byte-for-byte two ways: a pinned sha256 in the test (`a95ff646…`), because a test that shells out for `origin/v2-build` is green locally and red in CI under `actions/checkout@v4` with no `fetch-depth`; **and** the live comparison against the base branch run by hand.
- **Fourteen deliberate breaks, each reverted, each red**, the helper confirmed byte-identical afterwards by `diff`. One is a methodology finding rather than a code one: my first attempt at break 2 wrote `number = -1 and issues.open_halt_issue(…)`, which still calls the function because `-1` is truthy, came back **+0**, and nearly went on the record as a test gap that does not exist. **A break that changes no behaviour proves nothing about the test.**
- **Observed rather than only read, which retires the spec's first "Halt if" on evidence:** all four agent definitions were loaded live by the building session as they were written, with the tool lists exactly as pinned — the builders "All tools" (no `tools` key, so inherited), `chronos-reviewer` "Read, Write, Edit, Bash, Grep, Glob" with `Task` absent via `disallowedTools`, `chronos-auditor` the same plus `WebSearch`/`WebFetch`. Two corrections to the hand-over on the official docs: `disallowedTools`, `maxTurns` **and** `effort` are all in the official frontmatter table (it had them [Likely] and [Guessing]); against it, omitting `model` does **not** default to `inherit` — the documented order is per-invocation, then frontmatter, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the calling session — which makes pinning it more necessary, not less.
- **One defect found in my own tests while writing the reviewer's hand-over, and fixed rather than disclosed-and-shipped.** The known answer says `/tick` with a **fresh** lock held by someone else prints "claimed, nothing to do". The test built a lock whose message carried no timestamp, so `is_stale` raised and the *unreadable-age* reply came back — which also opens with that sentence. The test passed without ever exercising the branch the known answer is about. The code was correct throughout (a fresh lock refuses, a four-hour-old one is taken over, both verified by driving the real `lock.message_for`); the test was not, and a test that passes for the wrong reason is "a test asserting less than the spec states". Replaced by three: fresh, stale and unreadable, with the stale case included because without it the fresh case would pass equally well if `claim` always refused.
- **What this proves less than it looks.** Every agent body is unexercised prose: the tests assert the instructions are present, not that an agent obeys them, and B05 is the first unattended run. The toy cycle's builder and reviewer were one session wearing two hats, so it shows the *artefacts* satisfy the role checks, not that the sessions were separate. `open_halt_issue` has never run — opening a real stop would freeze the loop — and the `chronos-halt` label still does not exist in this repository. The helper is **not linted by CI**, because `ruff` runs from `v2/`.
- **This session's GitHub write surface, measured, because it is narrower than B03's:** `git push` works, creating a pull request through `gh api` works, and **every** write to `/git/refs` is refused (`403 "Write access to this GitHub API path is not permitted through this proxy"`, both `POST` and `DELETE`). So no lock was taken for B04 itself — harmless, since B04 is `who: founder` and the loop never starts it, but **B05 should check this before relying on the lock from a cloud session.**
- **Based on:** `specs/B04-loop-agents.md` and `specs/README.md` read from `origin/v2-build` and hashed in-session (`41cd9e24…`, `be0505dd…`), `BLUEPRINT.md` 2.2–2.8 and Part 6, `reports/B03.md` both rounds, `reviews/B03-r2.md`, `gates/G0-redteam.md` second pass findings 4, 8 and 13, `HANDBOOK.md` §1–§3, `LADDER.yaml`. The Claude Code subagents, skills and commands references were **read fresh** at `code.claude.com`, as the spec insists, because a previous red-team finding exists precisely because someone designed from memory.
- **Code 312 strict (cap 400), tests 525 (cap 600) — the first M infrastructure build inside both line caps, and that is not the trend reversal it looks like:** *[reviewer, r2: true when written, now stale — staleness, not misstatement. The fix round took tests to **603** strict, **3 over the 600 cap**, so B04 ends inside the code cap and outside the test cap. The three lines are the tests round 1's finding 11 asked for. Recorded, not blocked, on the precedent of `B03-r2` finding 6; the cap question is G1's.]* B04's substance is **886 lines of markdown instructions**, which no cap covers. Counted as code it would be the third overrun in a row. The real finding for G1 is that 2.7 has **no row for a build whose deliverable is instructions**, and that files-touched bites regardless — **16 against 14**, as B03 round 2 also was. The founder cleared a one-file overrun and got a two-file one, the extra file being the helper his own answer authorised; said plainly because G1 re-sizes from these numbers. 1 tick of 3. ruff clean, 7 guards ok. Status `needs_review`.
- **Fix round (round 2), same day: the four commands could not run, and now they can.** `reviews/B04-r1.md` finding 11, blocking: `/chronos-tick` runs the loop's script from `v2/`, and the script looked for the ladder at a path relative to wherever it was standing — so the **first** tick would have opened a `chronos-halt` issue and frozen the loop until the founder closed it by hand. `/chronos-status` failed identically. Reproduced before the patch was trusted (`exit 2`, one halt issue it *would* have opened, no lock taken, `ladder.LadderError: no ladder file at docs/v2/build/LADDER.yaml`), then fixed in `.claude/skills/chronos-tick/loop_cli.py` by making both `--ladder` and `--repo` absolute in `_passthrough`, with anything the founder passes still winning. 380 → **385 passed**, ruff clean on `v2/` and on `loop_cli.py` explicitly, 7 guards ok.
- **A second, quieter half of the same defect, found while checking the patch rather than taking it on trust.** The review's patch fixed `--ladder` only. With just that, the commands exit 0 and answer from an empty picture of the project: `facts.gather` reads the status files with `git ls-tree`, whose pathspec is relative to the working directory *inside* the repository, so from `v2/` it matches nothing and **every** build reads as having no status file — measured, `WAIT_FOUNDER G0` where the truth is `WAIT_FOUNDER B04`. A loud failure replaced by a silent wrong answer is worse, so `--repo` is sent too, in the helper and in `SKILL.md`'s documented command. One line beyond the prescribed patch, disclosed in the report.
- **The gap that let it through is closed by test, not by care.** All 71 of the build's tests injected a fake `next_action` or `status_report`, so the two functions that run the real scripts were the build's only untested edge — and the edge that broke. Three new tests, five cases: the paths the helper sends must resolve from the directory the subprocesses actually run in; an explicit `--ladder`/`--repo` must still win; and `SKILL.md`'s documented command must pass both, rooted at the repository. Proved red first — `assert '--ladder' in []` — and the resolution assertion checked for vacuity by making the helper send the *relative* default, which still goes red for the right reason. The `SKILL.md` test was proved red twice: against the shipped text and against the review's partial patch.
- **The finish line is now the shipped path, not the suite.** `claim()`, `status()` and `finish()` driven with the real scripts and a fake GitHub layer: exit 0, `WAIT_FOUNDER B04`, "nothing is running. Next after that: B05. Waiting on you: B04.", no halt issue, no lock. Those are the strings round 1's report quoted as its smoke test — real output, but produced by hand from the repository root rather than through the code that ships. **"Tests green" was never going to catch this** (CLAUDE.md rule 8), and the trap belongs in `BUILD_NOTES.md` at the gate.
- **Nothing else was changed, on the last review round by choice.** The ten non-blocking findings stand: four already corrected in place by the reviewer, two optional patches declined as unreachable or coverage-only, four that are the founder's decisions. `v2/tools/loop/next_action.py`'s relative default is arguably the root cause and is **not** in B04's `touches`, so it was left alone rather than reached for. No lock taken (every `/git/refs` write is still `403` in a cloud session; B04 is `who: founder`, so nothing can collide) — the third session to measure that, and **B05 must check it before relying on the lock**. Tick **2 of 3**, self-reported. Files touched unchanged at 16: both patched files were already changed paths. Status `needs_review`.

---

## 19 Nov 2026 — B03: the loop's decision core, and B02's guards judged by something other than themselves

- **What now exists.** An ordinary script, not an AI, now decides what the loop does next. `v2/tools/loop/` holds six modules — five of them the loop's own, plus `prove_lock_on_github.py`, the step 4(ii) proof harness: `ladder.py` loads and validates a ladder file (unique ids, every `needs` appearing earlier, size/model/who from the allowed sets, ticks matching size, gates carrying no spec, every non-card spec path existing); `next_action.py` has `decide()`, a **pure function** of (ladder, facts, now) returning one of ten actions with the id, model, branch, a one-line plain-language reason and the list of things waiting on the founder; `facts.py` gathers repository facts and nothing else, with `git` and `gh api` behind one small replaceable function each, REST only; `lock.py` takes, renews, checks, takes over and releases `refs/heads/lock/<id>`; `status_report.py` says where things stand in three sentences. All 39 rows of the spec's decision table are tests, on **frozen copies** of the ladder rather than the live one, so a routine ladder change cannot turn them red (red-team second pass, finding 11). 129 new test cases, 149 → **278** in the suite. *[reviewer, r1: previously "five modules" and "122 new test cases, 149 → 271". The folder holds six — `prove_lock_on_github.py`, the step 4(ii) harness, arrived in `5623290` after this entry was written — and the suite is 278, which I ran. Finding 7 of `reviews/B03-r1.md`.]*
- **Step 0 — B02's guards were put on trial, and they hold.** Every check B02 ran on itself was the bootstrap case: the code doing the checking *was* the code being checked, which `B02-r2.md` states plainly is self-assessment. Five scratch pull requests from `claude/b04`, all closed without merging, each a deliberate breakage: **(a)** editing a v1 file → `guards` red naming **`v1_frozen`** (run `44602943878`); **(b)** adding a path to **B04's own spec** then adding that file → red naming **`scope`** and **`protected`**, and the finding quotes the touches it read from the *base* commit, which do not contain the path the branch had just added — **a branch cannot widen its own spec**, now observed rather than argued (`44603499397`); **(c)** a `conftest.py` hook dropping a B01 test → `guards` red on `scope` and `plumbing` **and** `earlier-tests` **green running the same 149 tests**, because the job takes only the package, the migrations and the two dependency files from the branch (`44604488500`); **(d)** loosening an existing B01 assertion → red naming **`frozen_files`** (`44605160862`); **(e)** breaking an earlier test from the **package** → `earlier-tests` **red** (`44605443005`). The string `BOOTSTRAP` appears zero times across all ten job logs: the guard code came from the base commit every time.
- **O-19 is closed.** B02's `earlier-tests` job had never been seen red on GitHub — same `pipefail` patch as `guards`, proven non-zero only in a temp repository — so its red path was inferred, the same class of defect as `B02-r1.md` finding 1. Job `135847768321` concluded **`failure`** and its log names the failing test. The break was made in the package, not the test, because `frozen_files` catches a test edit first, which is proof (d).
- **The dry run found a real bug, which is the argument for doing it by hand.** `facts._build` set `checks=None` unconditionally, so per-build check results were never gathered — while `decide()` turns rows 18–21 entirely on that field. **No build would ever have merged:** the loop would have sat on `NONE` for ever at the last step of every build. Deliver 2 asks for "check results on a branch head and on `v2-build`"; only the second half was built. The decision table could not catch it, because the table is handed its facts directly — this is the seam between a pure function and the thing that feeds it, and only an end-to-end run crosses it. A second half-built Deliver item was found the same way and also fixed: `_pr_state` read its review state from keys nothing populated, so "waiting on code-owner review" was always `None` and rows 28–28c were unreachable through `gather()`.
- **Red then green** (builder rule 2): step 1's table committed red — `ModuleNotFoundError: No module named 'ladder'`, `1 error in 0.11s` — then 47 passed at step 3. **Twelve deliberate breaks, each reverted, each going red**, because a 39-row table that goes green on its first run deserves to be distrusted. One is a finding rather than a formality: **lock commits are content-addressed**, so two sessions racing to take over the same stale lock produce *the same commit object* unless their messages differ — the session id in the message is the only thing separating them, and without it both racers believe they hold the lock.
- **Three founder clearances, each with the time it was given**, because `B02-r2.md` finding 10 records four such claims with no artifact anywhere and round 1's one-line fix was not adopted: step 4(ii) left unrun and the build halted on it alone (**about 20:01 UTC**); two undeletable references left for the founder (**about 20:01 UTC**); the size overrun (**about 20:22 UTC**, when it became clear, not at the end).
- **Step 4(ii): the lock is proved against GitHub, and it holds.** The building session was blocked from writing git references (its proxy denies `POST`, `PATCH` and `DELETE` on `/git/refs`), so the build was `halted` on this step alone and the founder ran it on his Mac at **22:19 UTC**. **20 racing `acquire` pairs and 20 racing `take_over` pairs, exactly one winner in every one of the 40**, every `lock/zz-proof-*` reference deleted and verified gone. The spec's second Halt-if did not fire, so the lock design stands. Both load-bearing claims move from **[Likely]** to **[Certain — run]**, and the run supplied the two status codes GitHub's own documentation does not state: a duplicate create is refused `422 "Reference already exists"`, and a non-fast-forward update with `force: false` is refused `422 "Reference cannot be updated"`. The harness is `v2/tools/loop/prove_lock_on_github.py` and drives the real `GitHubRefs` and `Lock`, not a reimplementation.
- **The take_over sample caught the content-addressing trap in the act.** The two racing commits share a tree and a parent and differ only in their `Chronos-Lock-Session` line — and that alone is what made them two objects rather than one. Identical messages would have handed GitHub the same sha twice, both updates would have trivially succeeded, and both racers would have believed they held the lock. The break test that removes the session id is protecting a real mechanism, now observed.
- **The two references the building session could not delete are gone.** The founder deleted `claude/b04` and `lock/zz-proof-probe` before the step 4(ii) run; `git ls-remote` confirms the remote carries no `lock/` reference of any kind.
- **Based on:** `specs/B03-loop-core.md` (the five-proof version, after #25 merged at 19:47:34 UTC), `specs/README.md`, `BLUEPRINT.md` Part 2, `LADDER.yaml`, `reviews/B02-r2.md`, and `gates/G0-redteam.md` first pass 12/13/18, second pass 9–11/13/16, third pass a/e/h/i/j/l. GitHub's REST documentation for git references, the issue timeline and pull-request review state was **read fresh**, as the spec insists.
- **New open question: O-21** — `LADDER.yaml`'s header comment says a `spec: card` build makes the loop "halt once and ask for its spec to be written", while B03's decision table row 34 says `WAIT_FOUNDER`, which is what is built. The comment is the pre-v0.3 answer that the red team's second pass, finding 16, changed. A build may not edit the ladder, so it needs a `spec/…` correction. Not a halt: the known answer is unambiguous and the master doc says nothing either way.
- **A fourth defect, found after the report was first written**, while explaining step 4(ii) to the founder: `GitHubRefs.delete` asked for `repos/<repo>/git/heads/<name>`, a route that does not exist, so **`release()` could never have released a lock** and every action would have left its lock to time out over three hours while the loop appeared to work. `read`/`update` were right but all three built paths by separate inline replacements; they now share one helper. Seven tests assert the exact routes and bodies with no network — they exist *because* 4(ii) cannot be run here, and they found this at once.
- **One defect CI caught that every local run hid**, and the cleanest example here of CLAUDE.md rule 8. The lock races shell out to `git commit-tree`, which needs an author identity; this machine has a global one, so 40 races passed locally every time, while the CI runner has none and run `44618675560` failed with 10 `LockError: Author identity unknown`. The throwaway bare repository now carries its own identity, and the suite was re-run under `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null` to check it against the real condition rather than assume it. Both workflows green on the head: `v2-guards` `44619544943`, `v2` `44619544917`.
- **About 1 hour 46 minutes for the building session, 1 tick of three** (the branch spans about 2 h 48 m end to end, 19:48–22:36 UTC, because the `delete` fix and step 4(ii) landed after it). Built by Opus, founder present. Code **1,120** lines excluding blanks, comments and docstrings (cap 400), or 893 setting the step 4(ii) harness aside; tests **878** (cap 600); files touched **14** (cap 14) — so it is the lines-per-file assumption that 2.7 has wrong, not the shape of the build. Second measured M infrastructure build over its cap in the same direction; B02 was 3.5×, B03 is **2.8×** (2.2× without the harness). *[reviewer, r1: previously "Code **895** lines … tests **826** … files touched **13**" and "B03 is 2.2×", which were the figures as at `3e5e1a8` and already superseded by the report's own table at `9ea4d1f` before this entry was last touched. Measured at the branch head. Findings 4, 6, 7 and 10 of `reviews/B03-r1.md`.]*
- **20 Nov 2026 — round 2, the fix round (tick 2 of 3).** `reviews/B03-r1.md` returned `CHANGES` on one blocking finding: `facts._halt_issues` found halt issues by asking GitHub which issues **currently carry** the `chronos-halt` label, so the automation's own account could lift the emergency stop simply by removing the label (row 30b) or deleting it from the repository (row 30c). The collector now takes the **union** of `issues?state=all&labels=` and the repository's `issues/events` feed and lets each candidate's timeline decide, with both halves kept and neither bounded by issue state. Three further ways the same switch could be defeated were found while fixing it and verified against the live API: **both** halt-feed endpoints paginate and only one page was read (`issues/events` spans 15 pages at `per_page=5` here, issue 32's timeline spans 4, and the timeline is oldest-first so the `labeled` event that *starts* a stop is the one that falls off); and the rule read **any** label being removed as the stop being lifted, so the owner tidying an unrelated `bug` label would have ended a stop he never touched. Both unreadable-payload paths now fail **closed**. **Finding 2 taken:** `decide()` reads no clock at all now — the one `datetime.now` left in `next_action.py` is in `main`. **A fourth collector defect found by the sweep and fixed:** a gate's move pull request is `v2-build` into `main`, but `_pull_requests` only queried `base=v2-build` and a branch cannot target itself, so `move_pr` was always `None` and rows 8 and 8b were unreachable — measured, an open move gave `OPEN_GATE_MOVE` where row 8 says `WAIT_FOUNDER`, so the loop would have re-opened a move the founder had refused. **Findings 3 and 8 declined with reasons** (finding 3's root cause reaches four facts, not one, and all four are cured by one decision about the loop's clone discipline, which is B04's); findings 9's row 30c taken at the collector. 31 new test cases, 278 → **309**, five of them through `gather()` itself — the seam all four of this build's collector defects lived in, and which round 1 asserted nothing about. Five deliberate breaks, all red, including one that caught an error in this round's own pagination helper. Code **1,163** strict (cap 400, so 2.9×), tests **1,199** (cap 600, 2.0×), files touched **16** (cap 14); the code change is +43 strict lines across two functions, and 88% of the round's growth is tests. ruff clean, 7 guards ok. Status `needs_review`.

---

## 19 Nov 2026 — B02 round 2: the gate can go red, and it has been seen doing it

- **What now exists.** Until today the guards job reported **success on GitHub whatever it found** — it printed "This pull request does not pass the guards" and the pull request stayed mergeable. A build whose whole purpose is a check that stops a bad branch was shipping a check that stopped nothing. Both run steps in `.github/workflows/v2-guards.yml` now set `shell: bash` and `set -o pipefail`, so the runner's non-zero exit is no longer swallowed by the `| tee` that follows it. The `tee` stays: the summary step reads the file it writes.
- **Proved on GitHub, which is the only place it can be proved.** The defect is in how a workflow step propagates an exit code, so no local run reaches it — which is exactly how it passed both a careful builder and a careful reviewer. Three runs of the same workflow: `44412803088` (before) printed 4 findings and the step's conclusion was **success**; `44550344464` (after) printed 7 findings and the step's conclusion was **failure**, job failure; `44553126335` (after, nothing to find) is **green**. The red is genuine — seven real findings against this branch's own commits — so no throwaway commit was needed. The `earlier-tests` job carries the identical patch but has **not** been seen red, having nothing to fail on; that observation belongs to B03's GitHub proofs.
- **A test that closes the class, not the instance.** The workflow is parsed, and every step whose `run` contains a real pipeline must set `shell: bash` or contain `set -o pipefail`. `||` is stripped before looking for the pipe character — a logical or is not a pipeline, and the two summary steps end `cat … || true` deliberately.
- **V2-D51 applied to the guards.** A reviewer may now write `docs/v2/build/reports/<id>.md` and `docs/v2/CHANGELOG.md`, which is what the founder locked on 19 Nov and what `roles` and `scope` were refusing — review r1 measured it against the reviewer's own commit `f027a6f3` and got four findings, all naming those two files. The report is scoped to the build under review, as `status/` already was. **Code and tests stay refused for a reviewer**, asserted as the second half of each new test. **Still outstanding and the founder's to do:** `specs/B02-guards.md` and `specs/README.md`'s role table were not amended and still describe the narrow reviewer, so the guards as built disagree with the spec as written. This build may not touch either file. *[reviewer, r2: **done, and closed.** Pull request #24 merged into `v2-build` at 17:59:26 UTC on 19 Nov (merge commit `77bac0f`) and corrected three places, not the two named here — `specs/B02-guards.md:54`, `specs/README.md:32` and `build/BLUEPRINT.md:307`. All three now match V2-D51 and match what this build built. Nothing is outstanding. `reviews/B02-r2.md` finding 6.]*
- **Two defects found and fixed this round, neither of them in the review**, both in guard code, both invisible until the loop took its second lap. **(A)** A merge commit was charged with the merged-in branch's work, because `paths_in` diffed a merge against its first parent — merging `v2-build` in charged this branch with the master doc, `LEDGER.md` and `specs/README.md`. A merge is now judged on its combined diff, so the base's work drops out while a file planted in the merge is still caught. **That first fix was too broad and I found it by probing my own work:** exempting whatever came verbatim from *a* parent rather than from *the base* made any merge a laundry — a side-branch merge brought a file outside `touches` onto the branch with zero findings against it, where the unfixed guard would at least have over-charged. For one commit this branch carried a `scope` guard weaker than the one it set out to fix. Closed in `086afcf`: a merge is exempt only when every parent after the first is an ancestor of the base, charged in full otherwise, and charged whenever git cannot tell. **(B)** `roles` read the status file as it *stood* at a commit instead of asking whether that commit *wrote* it, so once a reviewer set `changes_requested` every builder commit of the next round was charged with setting it — **every round 2 there will ever be**. A status is now charged only to the commit that wrote it. The founder chose to fix both here rather than spend a review round on them. *[reviewer, r2: this founder choice has no artifact in the repository or on GitHub — pull request #23 has zero comments, zero reviews and no founder-authored commit, and the status never passes through `halted`. Left standing and unaltered; the gate audit must confirm it against the session records, along with the two round-1 clearances. Both defects themselves are real, correctly diagnosed and correctly fixed — I attacked the merge fix hardest and the disclosed hole is closed. `reviews/B02-r2.md` finding 10.]*
- **Red then green** (builder rule 2): `28b4f32` 4 failed / 110 passed → `305b419` 145 passed; `9b8c353` 3 failed → `f50a1fc` 148 passed; then `086afcf` closing the hole above → **149 passed**, ruff clean, and `run_all.py` exits 0 with no findings on this branch for the first time. 9 new tests (109 → 118 guard tests). The round-2 diff on both test files is **additive only**: 267 lines inserted, 0 deleted — no existing assertion changed, widened or deleted.
- **Findings 2–11 of review r1 were not acted on**, as instructed: non-blocking, already corrected in place by the reviewer or noted for later builds. `LEDGER.md` was not touched — it is the reviewer's. No reviewer commit was reverted or rewritten; `v2-build` was merged in rather than rebased onto, so the hashes the review names still resolve.
- **Based on:** `reviews/B02-r1.md` finding 1 and its exact patch, V2-D51 (§10, locked 19 Nov), `specs/README.md` reviewer rules 6–7 and the Severity block, `specs/B02-guards.md`.
- **New open questions: O-19** — a CI gate is not reviewed until it has been seen red on GitHub; make it a standing rule and have B03 show `earlier-tests` red. **O-20** — the guard cases have no row for the loop's own second lap (a branch merging its base; a builder returning after `changes_requested`), which is where both of this round's defects came from, and every build from B03 will do both.
- **About 2 hours, 1 tick (the second of three).** Built by Opus, founder present, in a different session from round 1 and from the review. Status `needs_review`; per `specs/README.md` reviewer rule 6, builds B01–B05 stop at the review and **the founder merges**.

---

## 18 Nov 2026 — B02 built: the guards, read from the base commit, plus code owners and the protected values

- **What now exists.** Every pull request is checked automatically by code the pull request cannot change. Seven guards (`v2/tools/guards/`) and a workflow (`.github/workflows/v2-guards.yml`) with two jobs. `branch_kind` classifies a branch by head and base and holds each kind to its paths; `v1_frozen` refuses any difference from `v1-final` on `src`, `tests`, the root pyproject and lock; `scope` holds a build to its spec's `touches`; `roles` requires a `Chronos-Role` trailer on every commit and refuses a `passed`/`merged` status without a review naming the last builder commit; `frozen_files` freezes existing tests, oracle scripts and migrations by content; `plumbing` scans for planted instruction files, pytest hooks, `[project.entry-points]`, unnamed dependencies and lock-file changes; `protected` refuses founder-owned paths a spec doesn't list, and refuses the master doc, the specs, the ladder, the blueprint, the cards and `gates/` outright.
- **The code and the rules come from the base commit.** `run_guards.sh` extracts the guard code at `github.event.pull_request.base.sha` into a folder outside the work tree and runs that copy under `python -I`; `touches`, `may_modify_tests` and `adds_dependencies` are read from the spec at the base commit. A branch that widens its own spec, or replaces the checker with "pass everything", changes nothing — tested: a branch that does both **and** edits v1 still fails. Where the base has no guard code the branch's own copy runs and says so in bold on the first line; that happens exactly twice by construction (this pull request, and the first gate move), both with the founder present.
- **`earlier-tests`** re-runs the earlier builds' tests from the approved copy against this pull request's package, with entry-point plugins off and the base's pytest settings applied through `-c`, and fails unless the set of test ids that ran equals the base's own collection. The four tricks the third red-team pass found (a `conftest.py` above the tests folder with a hook name built from two strings; a `pytest.ini` narrowing `python_functions`; a `sitecustomize.py` beside the package; a plugin in `uv.lock` alone) each end red with the earlier failing test still failing.
- **`.github/CODEOWNERS`** written as "everything is the founder's, except the folders builds work in" — a catch-all first, then un-owned carve-outs, then the things that are his at any depth (`CLAUDE.md`, `AGENTS.md`, `.claude/`, the touchstones folder). Listing what to protect is how three earlier drafts each missed something. All twelve sample paths in the spec resolve as stated. **Until B05 this file has no force.**
- **`v2/config/protected/validation.yaml`** holds the six already-locked validation numbers, each with its decision id, and a strict loader that refuses an unknown key, a missing key, a wrongly typed value, a bare date where an instant is required, or a boolean where a number is. All four decisions were checked against §10 before the file was written: V2-D38 (seal 1 Apr 2026 00:00 UTC, 200 sealed trades), V2-D35 (2.0), V2-D39 (95th percentile; the rate itself empty until the spike), V2-D31 (90 days). They match.
- **Based on:** `specs/B02-guards.md`, `gates/G0-redteam.md` all three passes, `specs/README.md`, BLUEPRINT 2.4–2.6. GitHub's docs and changelog were **read fresh at build time**, as the spec insists, because designing this from memory is how the first version went wrong. Both facts the design rests on were re-confirmed: the base-context event variant is taken from the default branch (since 8 Dec 2025) and blocked by default in public repositories from 2 Dec 2026 (announced 2 Nov, moved from 2 Nov; the brownouts on 9 and 16 Nov have been and gone). Also confirmed and used: on `pull_request` the default checkout is the synthetic merge commit; CODEOWNERS' last-match-wins, empty-owner-un-assigns and base-branch rules; and that naming one `permissions` scope sets every unnamed scope to `none`.
- **One deviation, put to the founder before hand-over and recorded on his word:** the `earlier-tests` tree is the whole base checkout, not the base's `v2/` folder as the spec words it. Built literally, the job is red on every pull request forever, because B01's `test_workflow_file.py` reads `.github/workflows/v2.yml` from outside `v2/`. The four paths taken from the branch are unchanged, so everything else is still the base's copy. Report has the reasoning; `BUILD_NOTES.md` §1 has the general trap.
- **The size budget was overrun and the founder cleared it mid-build.** Size M allows 400 lines of code and 600 of tests; the actuals are ~1,400 and ~1,000 excluding blanks, comments and docstrings, in 16 files. One tick of three was used and session-fit held. He chose "carry on and record it" over splitting the build. First real measurement against BLUEPRINT 2.7's estimates, which were explicitly "[Guessing — to be measured]"; G1 should re-size M, or give infrastructure builds a class of their own.
- *[reviewer, r1: the two founder clearances above — the deviation "recorded on his word" and the overrun "cleared mid-build" — have no artifact in the repository or on GitHub. Pull request #23 carries no comments, no reviews and no founder commit, and `status/B02.json` goes `building` → `needs_review` without ever passing through `halted`, which is what builder rule 9 defines a size-overrun halt as. Both claims are left standing and unaltered: this build is `who: founder`, so a spoken clearance is the expected shape and nothing requires it to be committed. **The gate audit must confirm both against the session records, which are outside this repository.** Everything else in this entry I re-ran and confirmed myself — 140 passing, 109 new, ruff clean, no new libraries, the four decision values against §10. `reviews/B02-r1.md` finding 7.]*
- **Honest about what these are: tripwires, not walls.** A role trailer is a label a session writes about itself and both roles share one GitHub account; new package code can still defeat a test from the inside. The spec's table lists each gap and what catches it. The walls arrive at B05, once GitHub's rules are switched on and attacked.
- **Not in this build, by design.** The proofs on GitHub are step 0 of **B03**: they need the guard code on the base branch, so run here they would go red for the wrong reason (red-team third pass, finding h). Rulesets and the automation's own identity are B05; mutation testing is B22.
- **New open questions for the founder: O-17** — the guards are not checked by `earlier-tests` (it takes only the package, migrations and dependency files), so a build whose spec lists `v2/tools/guards/` has its guard change judged only by the ordinary suite and the reviewer; a G1 decision. **O-18** — non-build `claude/…` branches now fail `branch_kind`; document changes need `doc/…`, `spec/…`, `lane/…` or `gate/gN` from now on.
- **109 new tests, 140 passing in total, ruff clean, no new libraries.** Built by Opus with the founder present (`who: founder`), 1 tick, about 95 minutes. Awaiting review; per `specs/README.md` reviewer rule 6, builds B01–B05 stop at `passed` and **the founder merges**.

---

## 18 Nov 2026 — review findings get a severity; the reviewer attaches the patch and fixes the record (P-25, awaiting "lock it")

- **Why.** B01 and B01A cost three review rounds between them. **One** found a real defect (the non-deterministic fingerprint). The other two were test strictness (`match=` missing) and prose (an inaccurate report). Under the old rules the reviewer had two buttons, `PASS` and `CHANGES`, and no way to say "the code is fine, the write-up isn't" — so a one-sentence correction blocked a build and, per reviewer rule 6, came one round short of a halt.
- **Changed in `docs/v2/build/specs/README.md`** (reviewer rules 6–7 and a new "Severity" block): every finding is **blocking** (the code or the tests are wrong) or **non-blocking** (the record or the polish is wrong). Only a blocking finding produces `CHANGES` and counts toward the second-round halt. For each blocking finding the reviewer now writes the **exact patch** — file, line, text as it is, text as it should be — so the builder round is mechanical. For non-blocking findings the reviewer **corrects the report and the CHANGELOG itself**, marked in place and disclosed in the review under "Role deviation". Code and tests stay untouchable: a reviewer that edits them is reviewing its own work.
- **One deliberate exception.** A report or changelog asserting a founder decision, approval, review or measurement that **did not happen** is blocking however small it looks. The gate audit and `LEDGER.md` are built on these documents, and `specs/README.md` already says the role checks cannot catch a session that labels its own work falsely. Inaccurate is non-blocking; untrue is not. This is what B01A round 2 blocked on.
- **Also learned, and not yet fixed anywhere:** a review session without push access cannot commit its review. B01A's round-1 review file was lost that way and had to be reconstructed in round 2 (`reviews/B01A-r1.md`, marked as a reconstruction). Any reviewer needs write access to the repository.
- **Locked 19 Nov as V2-D51** (§10). Proposed as P-25 on 18 Nov and locked by the founder on 19 Nov; drafted by Opus in the B01A round-2 session on his instruction.

---

## 18 Nov 2026 — B01A built: dict keys validated like values; the fingerprint made deterministic

- **Fixed the merged B01 defect** in `v2/src/chronos2/core/canonical.py`: `_canonical` passed dict **values** through validation but **keys** through a bare `str()`. Now a dict key must be a `str`; any other key type raises `TypeError` (naming the type). One rule closes all three leaks at once — an unknown-type key no longer reaches a hash with its memory address (non-deterministic across processes), naive-`datetime` and NaN keys no longer reach a hash instead of raising, and two keys can no longer collide after conversion because no conversion happens.
- **One other line changed, with no change in behaviour** *(corrected 18 Nov by the round-2 reviewer on the founder's instruction; this bullet previously read "Nothing else changed… sorted keys … untouched", which contradicted the report's own declared deviation)*. The dict sort expression was simplified from `sorted(obj.items(), key=lambda kv: str(kv[0]))` to `sorted(obj.items())`. Output is byte-for-byte identical, and in fact that sort has no effect on output at all: `canonical_json` already passes `sort_keys=True` to `json.dumps`, so removing the sort entirely leaves all 31 tests green [Certain — run, r2]. Founder's decision 18 Nov: keep the simplified form. `Decimal`/`datetime`/float/`tuple`/`Enum` handling and the value-side raises are untouched; B01's 22 tests pass **unmodified** (every canonical test uses string keys).
- **Known answers written first** (`v2/tests/core/test_canonical_keys.py`, a new file — B01's test file is frozen): six `TypeError` key cases (object, naive `datetime`, NaN, `int`, `int`-vs-`str` collision, nested) red before the code, plus three string-key guards — a canonical-JSON pin, a hand-checkable SHA-256 **stability pin** (`825348ea…`, `printf '%s' '{"a":["1.0","0.10"],"b":1}' | sha256sum`), and a determinism check across two fresh subprocesses with `PYTHONHASHSEED` unset. Full suite **31 passed**, ruff clean.
- **Model:** built on **DeepSeek V4 Pro** per the spec header (founder's 18 Nov choice, O-16); review is on Opus, separate session. First clean **P-24** data point after B01's misfired merge.
- Full detail in `docs/v2/build/reports/B01A.md`. Master-doc and `LEDGER.md` updates are the reviewer's and the gate's, from the report's "For the gate" section.

---

## 18 Nov 2026 — B01 reviewed `CHANGES`, merged by mistake; fix build B01A specified; record reconciled

- **B01's review (`build/reviews/B01-r1.md`, Opus, fresh session).** Verdict **`CHANGES`**, one blocking finding. Independently re-run, not taken from the build report: 22 tests pass, ruff clean, lockfile installs frozen on Python 3.14.6, all three CI jobs green, red-at-step-2 confirmed for the right reason, and **no assertion was weakened between red and green**. Four deliberate mutations (half-open boundary, key sorting, float `repr`, non-UTC offset) were each caught by the matching known-answer test — B01's tests bite.
- **The finding.** `canonical.py` passes dict **keys** through a bare `str()` while values go through `_canonical`. So an unknown-type key is stamped into the hash with its memory address and **the same input hashes differently in every process**; naive-`datetime` and NaN keys reach a hash instead of raising, against B01's own spec; and two keys colliding under `str()` silently lose one [Certain — run]. Narrow in practice (config dicts are string-keyed) but it sits under every fingerprint B09–B11 will store.
- **The merge was a misfire.** Pull request #18 was merged into `v2-build` at `78298f3` on the `CHANGES` verdict, before any fix. **`main` was not touched** — gate discipline held, and the blast radius is one working branch. `v2-build` carries the defect until B01A lands. Recorded, not tidied away: `LEDGER.md` footnote †, and B01's "1 review round" must not be read as a clean pass.
- **New build B01A** (`specs/B01A-canonical-keys.md`, size S, 2 ticks, by hand): a dict key must be a `str`; anything else raises `TypeError`. One rule closes all three leaks. Known answers written first, including a **hand-checkable** stability pin — `printf '%s' '{"a":["1.0","0.10"],"b":1}' | sha256sum` → `825348ea…` — and a determinism test across two fresh subprocesses, because no single-process test can see this class of bug. B01's existing test file is **not** touched (`may_modify_tests: []`); the new tests go in a new file.
- **Ladder:** B01A inserted after B01, and **B02 now needs B01A**, so nothing stacks on the defective helper. `BLUEPRINT.md` Part 5 updated to match (B03 tests that the two agree).
- **Status/record:** `status/B01.json` → `merged` (it is merged; leaving it `changes_requested` would make the B03 loop try to "fix" a finished build). `LEDGER.md` B01 row filled with the real numbers — 1 tick, 1 round, 131 code / 263 test lines — plus the † footnote explaining the override.
- **P-24 (cheap builder, Opus reviewer) has no usable measurement.** B01 ran on DeepSeek V4 Pro and the Opus review caught the defect, which is the system working — but a `CHANGES`-then-merged round measures nothing about cost or rounds. First clean number will be B01A or B02. §12's P-24 row updated to say so.
- **Open questions added:** **O-15** — floats, `Decimal`s and strings share a fingerprint (follows B01's spec as written; a design call, and it must be settled before B09 or never). **O-16** — which model builds B01A; the header says Opus, the founder may switch it to DeepSeek to restart the P-24 measurement, and the header should change *before* the build, not be deviated from during it.
- **New traps** in `BUILD_NOTES.md` §1: canonicalise keys, not just values; test fingerprints across two processes; and pin a fingerprint's wire format with a hand-checkable digest.
- **Housekeeping:** §12's "Next proposal ID" counter read `P-22` while P-23 and P-24 were already in use — corrected to `P-25`, with the next open-question ID recorded too, so the next proposal doesn't collide.
- **For B05:** require the status file to read `passed` before a pull request can merge into `v2-build`. That rule would have stopped this, and it is free to add while B05's GitHub rules are being written. Noted in B01A's spec under "For the gate".

---

## 18 Nov 2026 — B01 built: v2 project scaffold, core helpers, automatic tests (first build, hand-run)

- **First build of the loop's phase 0, run by hand** (the loop doesn't exist until B05). Work is on branch `claude/b01` (PR #18 into the new working branch `v2-build`, which this build also creates from `main`).
- **New v2 project** in `v2/`: `pyproject.toml` (`chronos2`, Python 3.14, src layout) + committed `uv.lock`; deps `numpy`, `scipy`, `pandas`, `pyarrow` (runtime) and `pytest`, `ruff`, `pyyaml` (dev).
- **`src/chronos2/core/`:** `timeutil.py` (`require_utc`, `assert_process_utc`, `HalfOpen`) and `canonical.py` (`canonical_json`, `content_hash` — the v1 `_canonical` idea, tightened: floats by `repr`, raises on NaN/inf/naive datetimes/sets/unknown types).
- **Tests:** known-answer tests for both helpers, the environment test (Python 3.14, `chronos2` importable, v1 `chronos` not importable), the workflow-file test (read-only permissions, no secrets), and a `SELECT 1` Postgres connectivity test (stdlib-only client; psycopg arrives in B09). 22 tests, red-then-green.
- **`.github/workflows/v2.yml`:** three jobs on `pull_request` and pushes to `v2-build`/`main`, read-only token — `tests` (with a `postgres:16` service and `CHRONOS2_TEST_DSN`), `lint`, `v1-oracle` (v1 environment, no dump scripts yet). All three green on PR #18.
- **Housekeeping:** `scratch/.gitkeep`, `docs/drafts/.gitkeep`, `v2/tools/v1_oracle/README.md`, `v2/README.md`.
- **Local Postgres:** installed `postgresql@16` (Homebrew) and created the `postgres` superuser, per handbook §5, so the `SELECT 1` test passes locally too.
- **Model:** built on **DeepSeek V4 Pro** (founder's 17 Nov instruction, P-24 first step); review is on Opus. Cost to be logged by the founder for P-24.
- Full detail in `docs/v2/build/reports/B01.md`. Master-doc, `CODEBASE.md` and `COMPONENTS.md` updates are deferred to the gate, from the report's "For the gate" section.

---

## 17 Nov 2026 — gate G0 approved; full specs for the validation machine (B43–B50)

*Brought over from `main` by the G1 write-up (1 Dec 2026): this entry landed on `main` with pull request #16 on 20 Nov and had never reached `v2-build`. Text unchanged below this note. The eight specs it describes are on `main` only until the sync the G1 report describes (§12 O-19).*

- **Gate G0 approved** by the founder on 16 Nov ("go. merge."): pull request #15 merged into `main`; the build blueprint v0.4 is adopted.
- **Eight full build specs** replace the cards for the engine-independent part of phase 4 (V2-D50), in `docs/v2/build/specs/`: B43 screening wrapper (VectorBT with five fixes; every variant a counted trial), B44 look-ahead kit (slice, warm-up, nudge), B45 null benchmark (V2-D21 with its four locked tests), B46 sealed-look ledger (one look per lineage, refused by a database exclusion constraint), B47 edge check I (frozen config, the decision table for all six criteria, data sufficiency, DSR at honest N, cost runs), B48 edge check II (null, neighbourhood with a pluggable rule, sealed-look confirm, warnings, break-even cost multiple; neighbour runs raise N before the DSR is read), B49 change check (V2-D32), B50 sizing v0 (fixed ruin formula, block-bootstrap check, ¼ Kelly cap).
- **Known answers computed before any code** [run 16–17 Nov]: on v1's own functions (DSR, years to significance, Šidák bars, Newey–West), in closed form (ruin, Kelly, Carver's vol targeting, the 24-ordering drawdown fixture), and with prototypes written for the specs: the null benchmark's uniformity, power and trend tests; the three look-ahead tests on five fixtures; the change check's simulated worlds; the bootstrap's clustering check. The prototypes were scratch code and are not in the repo; each spec states its bands and seeds.
- **Found while writing:** the nudge probe must perturb the bar after a sampled entry (a random bar caught a one-bar peek 16 times in 30; the bar after an entry, 30 in 30). Migration numbers are now fixed per build (`0004`–`0008`), so two builds can't claim the same one.
- **Proposal P-22** (master doc §12): the choices these specs make that are the founder's to accept: pass marks carried from v1 into a protected file; data sufficiency on a target Sharpe stated in advance; the strict reading of V2-D32; the lone-spike threshold; unset risk limits.
- **Red team** (a separate agent, read-only): **adopt with fixes**: 1 blocker, 17 major, 8 minor; almost every number re-ran correctly. Report kept at `docs/v2/build/reviews/specs-B43-B50-redteam-1.md`. All findings fixed in the specs the same day. The main ones:
  - *Blocker:* any code holding a look id could read the sealed block any number of times, and a look could be taken outside the edge check. Now a look must name a frozen config with a pending verdict (database trigger), exactly one VERIFICATION trial is bound to it as reader, and the door checks the binding.
  - New tries could be filed as VERIFICATION and never count; now a database trigger requires every VERIFICATION trial to re-run an existing SEARCH point.
  - With N = 1 the DSR is NaN under the spec's own rule; now N = 1 uses PSR. The trial variance can't be trusted from a few trials; now 90% of trials must have returns (protected).
  - One frozen config per candidate, its seed derived and its window fixed (no shopping); one final verdict per config.
  - The look-ahead kit missed an exit that reads tomorrow; now every signal column is checked; the EMA warm-up answer is exactly 1,070 bars; a report counts only on the candidate's own bars.
  - The null benchmark prices the candidate and the draws with the same pricer; eligible bars defined.
  - The planted-edge world is pinned in advance (hourly, seed 48001, 214 sealed trades).
  - Gross VectorBT statistics never leave the screening wrapper.
- **Not done:** the fixes have not been attacked again. Ladder and ledger point at the new specs; the count stays 54 builds, 6 gates.

---

## 16 Nov 2026 — build blueprint v0.4 (after three red-team passes), specs B01–B22, founder handbook; V2-D47–D50 locked (awaiting gate G0)

- **Founder asked for** a build skeleton with line diagrams, session-sized builds, automated build-and-check loops in place of the chat → paste → Claude Code relay, a handbook, and a re-audit of v1. Nothing here is adopted until the founder approves gate G0.
- **New folder `docs/v2/build/`:**
  - `BLUEPRINT.md`: eight diagrams (the whole machine top to bottom, the evidence ladder, the order path, the seal, where things run, the build loop, branches, the build ladder); the build system (roles, ticks, five layers of checking, walls vs tripwires vs guard rails, brakes, size classes, model routing, money); when each outside component enters; **54 builds and 6 gates planned to the end of the acceptance test**.
  - `specs/B01`–`B22` (full) with `specs/README.md` (rules for every builder and reviewer); `BUILD_CARDS.md` for B23–B54; `LADDER.yaml`; `LEDGER.md`; `V1_CARRYOVER.md`; `HANDBOOK.md`; `gates/G0-redteam.md`, `gates/G0-report.md`.
- **Red team** (founder: yes; each pass a separate agent on a different model that had not seen the plan being written). Everything is in `gates/G0-redteam.md`.
  - **Pass 1, on v0.1: do not adopt.** 25 findings (3 blockers, 16 major, 6 minor).
    - *The builder could approve and merge its own work; the checks ran from the pull request's own code; any build could edit the master doc.* Redesigned.
    - *Four known answers were wrong or would fail a correct build by chance* (the laundering pair without skew and kurtosis; the generator's planted-Sharpe check; the bootstrap band at 5,000 resamples; a [20, 80] band on a uniform rank). Corrected against v1 by running it.
    - *Design errors in the trial store* (a status that could never change in an append-only table; lineage wider than V2-D34 allows; a duplicate check that couldn't work). Redesigned: trials are registered at start with an append-only event log; lineage is the hypothesis plus direct siblings; a `trial_key` identifies the same try across hypotheses.
    - *Two builds were too big and three jobs had no build.* Phase 0 is now five builds (was three); added file loaders (B15), a sabotage tool (B22), and the full Kraken history load (B42). Builds renumbered: 49 → 54.
  - **Pass 2, on v0.2: do not adopt, for the loop's enforcement only.** 18 findings (1 blocker, 14 major, 3 minor). Every number it re-ran matched. The blocker: the redesigned checks used a GitHub event that would never have run them (designed from memory; confirmed wrong on GitHub's changelog). Redesigned as v0.3: checks on the ordinary pull-request event with code and spec from the base commit; the automation's own GitHub account at B05; GitHub's rules attacked before they are trusted; "wall" claimed only where an attack test exists.
  - **Pass 3, on v0.3, builds B02–B05 only: adopt with fixes.** Two blockers (an approval on the working line survived later pushes; the first move of `main` could never pass its own check) and several major findings, all corrections to the text of four specs. Applied as v0.4. **Its report text was not kept across an interruption; the record of it is reconstructed from the changes made.**
  - **Not done:** the v0.4 fixes have not been attacked. The next real test is on GitHub: B03's first step and B05's twelve attack tests.
- **Locked by the founder (16 Nov, "it's a go"):** V2-D47 (data layer in step 2), V2-D48 (one standard input for the edge check), V2-D49 (T-a1 and T-c expectations pre-registered), V2-D50 (engine-independent step-5 builds may start early). P-16–P-19 closed. **Not locked:** P-20 (second reviewer from another AI family): the founder left the call to Claude; Claude's call is a trial from G1, which the founder confirms at G1 before any money is spent.
- **Founder facts and instructions (16 Nov):** the Mac is 16 GB memory, 256 GB storage (master doc §3 said 512 GB; O-6 closed). The US$100 month-one cap is not hard: Claude says where more spend buys something clearly better (blueprint 2.9, handbook §6). On Claude's first such recommendation (Claude Max from B01) the founder said: not now, maybe in a couple of months; the plan runs on Pro and G1 revisits it with measurements.
- **New for the founder:** proposal **P-21** (server and free collectors from G2 instead of after the spike; amends V2-D30; Claude's view: small gain); open question **O-14** (does a chain of sibling hypotheses share one sealed look?).
- **Rule files changed, for the founder's approval at G0:** `CLAUDE.md` gets a "Build loop" section (a build writes its report and changelog entry; the master doc is updated at gates). Master doc §14 rule 3 gets the same exception. §9 step 2's strict-rank sentence is restored to its original wording with a clarifying note.
- **v1 re-audit** (all of `src/`, `tests/`, root scripts): the data layer (schema, store, snapshot hash, validate, clean) moves from "reference" to "port" (V2-D47); touchstone *definitions* are separated from their gauntlet-bound runner; trade-shuffle drawdown and round-trip code are ported into sizing. `main` equals `v1-final` on every v1 path [run].
- **Checked by running:**
  - Python 3.14 with numpy, scipy, pandas, pyarrow, duckdb, arch, quantstats, vectorbt, psycopg and NautilusTrader 1.231.0 installs with no conflicts (Linux).
  - Cloud sessions have PostgreSQL 16 and the Claude Code CLI, so database tests and the loop can run there.
  - The mid-rank tie demonstration for build B07: with `numpy.sum`, strict ranking gives a mean rank of 38.9 on identical sums and mid-rank 50.2. **New trap:** Python's built-in `sum()` is compensated since 3.12 and hides the artefact; numpy and running totals don't.
  - The laundering pair with skew and kurtosis passed in: 0.563048882547666 and 0.05423064441493044 (v1's functions on v1's fixture). Without them: 0.56300 and 0.05438.
  - The slippage tape values (exact decimals) and the sabotage toy (11 mutations by hand: 7 caught, 4 survive, 2 of them equivalent).
  - All diagrams render (mermaid-cli).
- **Corrections:**
  - `BUILD_NOTES.md` §4: a true Sharpe of 0.5 needs about **25** years to show, not 18 (v1's own function: 24.73).
  - Master doc §12: the second "O-12" (AGPL) renumbered O-13; §13: content analysis is S1–S35 with `item-analyses-4.md`.
- **Master doc:** header, §1 next step, §2a new row, §3 hardware, §9 step 2, §10 (four founder-instruction rows, V2-D47–D50), §12 (P-16–P-20 closed, P-21, O-6 closed, O-14), §13, §14 rule 3. Next IDs: V2-D52, P-22.
- **Not done:** no v2 code; no loop yet (builds B01–B05); full specs for B23–B54 are written when each phase opens.

---

## 16 Nov 2026 — V2-D46 locked; cheaper-venue check

- **V2-D46 (locked, founder "go with C"):** series that start after the crypto seal (news, recorded trades) get a research window plus their own sealed block. Inside the window, same-date prices are read only through code joined to the series, with footprints. P-13 resolved.
  - Swept: master doc §6, §10 (V2-D38 status), §12; BUILD_NOTES §2; sentiment spec; order-flow dossier.
- **Founder's Mac is on macOS 26:** Nautilus wheels install (BUILD_NOTES §5, COMPONENTS).
- **Venue check** (audit §9): no cheaper Ontario-usable venue. Findings:
  - IBKR's fixed plan still adds exchange fees;
  - Coinbase's Canadian futures are for ≥ USD 5M investors only;
  - NinjaTrader/Tradovate have no Nautilus adapter;
  - spot venues are dearer and can't short.
  - Corrected the "fixed plan includes fees" claim (master doc §3, BUILD_NOTES §5).
  - Added CME exchange fees: MBT is ~⅓ cheaper per BTC than nano once positions reach 0.1 BTC.

---

## 16 Nov 2026 — founder answers to the audit; V2-D45 locked

- **V2-D45 (locked):** v2 is its own `uv` project in its own folder, with its own `pyproject.toml` and lock file; v1's files stay untouched; Python 3.14. Checked on PyPI that Nautilus and every dependency in view (numpy, pandas, scipy, numba, pyarrow, duckdb, psycopg, torch, tick, arch) publish 3.14 wheels. Swept: V2-D29 status, CODEBASE (root `pyproject.toml` row, planned v2 folder), COMPONENTS (Nautilus row), audit §6.
- **New trap (BUILD_NOTES §5):** Nautilus's macOS wheels need macOS 26+ on Apple Silicon.
- **P-14(b) answered:** the founder has more capital available when required. P-14(a) (rounding below one contract) stays open.
- **P-12 note:** founder plans no holds under 15 minutes and 3:1 stops. The answer on why stops don't remove the cost hurdle is recorded in the P-12 row.
- **Strategy rules in a public repo:** founder will change this before real rules exist.

---

## 16 Nov 2026 — pre-build audit

Founder asked for an in-depth audit before §9 step 2. Full report: `docs/v2/research/pre-build-audit.md`.

- **Ran:** v1's stats probe in a fresh `uv` environment from v1's own lock file (Python 3.13): **28/28**. The v1 tests step 2 ports (`tests/statistics`, `tests/moirai`, `test_costs.py`, `test_run.py`): **182 pass**. Port targets confirmed (strict `<` still at `null_bench.py:125`; fragmentation screen in `eligibility.py`).
- **Looked up:**
  - IBKR Canada lists Coinbase nano BTC/ETH including perpetual-style;
  - IB Gateway needs a manual weekly re-login;
  - NautilusTrader 1.231.0 needs Python ≥ 3.12, LGPL.
- **Computed (descriptive, pre-seal 2024 data):** round-trip nano fees ≈ 9.7 bps vs median absolute BTC moves of 12.7 bps (15 min) and 24.4 bps (1 h).
- **Proposals added (§12):**
  - P-12: cost-feasibility check and minimum hold horizon before S-INTRADAY cards;
  - P-13: the crypto seal blocks research on post-seal series (S-NEWS, recorded trades), with three options;
  - P-14: small-capital sizing rounding and the running-cost vs capital check before step 4;
  - P-15: basis check on real nano bars, Jul 2025–Mar 2026.
- **Fixed stale text:**
  - master doc §1 (decisions through V2-D44) and §2c (S1–S35);
  - sentiment spec staleness note (World Monitor, AGPL, P-13);
  - "dates are UTC" added to the header.
- **BUILD_NOTES §5:** IB Gateway weekly re-login trap; nano fees in bps vary with price.
- **Step-2 forks listed for the founder** (audit §6): v2 project layout and package name, Python version, whether strategy rules live in the public repo.

---

## 16 Nov 2026 — news sources: founder decisions

- **S-NEWS sources.** The founder chose to start the source list by **importing World Monitor's news catalog** (757 feeds, tiers, types), observing it, and refining later. Recorded in the master doc §10 (dash row).
  - Its licence is AGPL-3.0. The founder chose to **keep the repo public and accept AGPL-3.0** (O-12 resolved). At import: add the AGPL licence file and keep World Monitor's notices.
  - No files imported yet; that happens with step 4's collectors.
- **Early news recorder declined:** the skeleton (§9 step 2) comes first.

---

## 16 Nov 2026 — V2-D43 and V2-D44 locked; four open questions looked up

- Founder said "yes both" to P-11:
  - **V2-D43:** the spike's five fill tests also run on ml4t-backtest, and every difference is explained (spike criterion (a) amended);
  - **V2-D44:** a startup or reconciliation position mismatch halts trading until the founder clears it (Nemesis and Aletheia rows).
- Looked up instead of deferring (sources in the session; facts tagged in the docs):
  1. **IBKR costs for Coinbase nano:** USD 0.20 commission + 0.10 exchange + 0.01 NFA ≈ 0.31 per contract per side on tiered pricing. O-4 is partly answered; CME's own fees and IBKR's market-data cost are still open.
  2. **Kraken's bulk trade files carry a buy/sell field** (7 columns incl. `type` b/s and `trade_id`). This corrects the 5 Nov "apparently no side". Updated: master doc §2, BUILD_NOTES §4, COMPONENTS, order-flow dossier.
  3. **Kraken Derivatives isn't available in Canada** (Kraken support). This closes the founder's open check: Kraken stays data-only.
  4. **Nautilus's IBKR adapter** parses futures generically but its venue list has no Coinbase Derivatives entry, and its docs never mention Coinbase. Spike criterion (e) remains a live test (BUILD_NOTES §5).
- Sweep: master doc (§2 rows, §9 step 3, Nemesis, Aletheia, decisions log, §12, IDs); BUILD_NOTES §4, §5, §11; COMPONENTS (IBKR, Kraken, ml4t-backtest); `specs/orderflow-parked.md`; Project handoff and library.

---

## 16 Nov 2026 — order-flow dossier; pre-build sweep

- Founder (15 Nov): keep order flow on the side for now, wanted later; record everything found. New `specs/orderflow-parked.md` gathers it:
  - the data being collected and not collected;
  - the three theses with priors and falsifiers;
  - every tested data rule and trap;
  - the tools (kept and rejected);
  - open checks before unparking;
  - where the evidence lives.
  
  Linked from the master doc (S-ORDERFLOW row, §13), BUILD_NOTES §8 and CODEBASE.
- Pre-build sweep of the S23–S35 findings against the docs:
  - `COMPONENTS.md` gains **quantstats** (adopted in Part 1 but never added there: my omission), and **ml4t-backtest** and **ml4t-diagnostic** as test oracles only.
  - **P-11** proposed (master doc §12): (a) the spike's fill tests also run on ml4t-backtest; (b) a startup position mismatch with the broker halts trading. Not locked; the founder decides.

---

## 16 Nov 2026 — last repo batch S23–S35, Part 4 (order-flow tools) and synthesis

- Pre-registered in `f1ae09f`; results in `research/s23-s35/part4/RESULTS.md`; batch synthesis in `research/s23-s35/SYNTHESIS.md`. **No switch, no proposal, no lock.**
  - **OrderflowChart (S26)** kept as a future viewer: footprint, delta and imbalance from a trade tape with aggressor side are exact, and fast.
  - **flowsurface (S23)**: reference only. Its footprints are exact, but it's GPL, has none of our venues, and its app build needs ALSA.
  - **Rejected:**
    - order-book-heatmap (S24): applies a book with missing updates silently; rounds sizes to the price tick; 13 npm vulnerabilities;
    - NT8 OrderFlowKit (S25): NinjaTrader only, no licence, its quote rule drops inside-spread trades;
    - OrderFlowMap (S27): live side guessed by the tick rule, 78.7% right per trade and 52.6% at 5-trade snapshots; needs a CDN.
- Deviations: Rust 1.97 instead of the pinned 1.95 (not downloadable); ALSA installed for the app build; npm installed with `--ignore-scripts`.
- `BUILD_NOTES.md`:
  - §4: recorders detect gaps; sizes stored at their own precision;
  - §8: write and test the price-bin tie rule; inferred side is not aggressor data; OrderflowChart as the viewer.
- `CHRONOS_V2.md` §1: content analysis 35 items done, batch finished.

---

## 16 Nov 2026 — last repo batch S23–S35, Part 3: ML for Trading (S33), FinRL (S34), gs-quant (S35)

- Pre-registered in `cb70a0a`; results in `research/s23-s35/part3/RESULTS.md`. **No engine or venue switch; no proposal, no lock.**
- **ML for Trading (3rd ed.) and its libraries:**
  - **ml4t-backtest 0.2.0:** 3,162 tests pass. Every fill check passed (next-bar open, fees, gap-through stop at the open, funding to the cent, 0.01 multiplier, 24/7 year, blocking controls). It's the best third opinion for the spike's fill tests.
  - **ml4t-live 0.1.3:** builds only US-stock contracts through IBKR; by default it keeps trading through a startup reconciliation mismatch.
  - **ml4t-diagnostic 0.2.1:** 9,047 tests pass.
    - Its DSR is the 2025 form: it ignores skew/kurtosis against 0, and its rescaling table stops at N = 100. Within size under the null: 2.6% vs v1's 0.0%.
    - RAS used as documented: 100% false finds on noise; 0% standardised.
    - White's Reality Check and purged walk-forward pass.
  - **The book's own crypto case study:** best of 2,807 candidates, validation Sharpe 1.67, deflated Sharpe negative, holdout −44.8% a year.
- **FinRL:**
  - the stock env fills at the observed close;
  - cleaning drops a ticker from all history for a gap at the end;
  - a frame-wide `bfill` copies one ticker's warm-up values to the others;
  - the crypto env is long-only, whole units, no funding;
  - PPO on noise (5 seeds) lost in- and out-of-sample.
- **gs-quant:**
  - the offline backtest's clock guard returns today's date-keyed close at 10:00;
  - the offline engine ignores per-unit transaction cost;
  - TWAP uses (start, end];
  - daily vol is annualised with 252;
  - its MCP server is read-only and needs GS credentials;
  - 2 tests fail only under a New York/Toronto time zone.
- Deviations recorded in RESULTS (timestamp, two harness fixes, test-only installs).
- `BUILD_NOTES.md`:
  - §1: `TZ=UTC` everywhere;
  - §2: DSR variants, RAS units, outside p-value tie rules;
  - §4: no fills across a stacked frame, point-in-time universes, timestamp-level availability guards;
  - §5: ml4t-backtest as third opinion;
  - §11: a reconciliation mismatch must halt.
- `CHRONOS_V2.md` §1 count (30 items) and "Last updated".

---

## 6 Nov 2026 — last repo batch S23–S35, Part 2: pysystemtrade (S30), Zipline (S28), RQAlpha (S29)

- Pre-registered in `bc851d8`; results in `research/s23-s35/part2/RESULTS.md`. **No engine switch; none is a Nautilus fallback; no proposal, no lock.**
  - **pysystemtrade** (GPL-3.0): 103 tests pass + 17 slow examples. Its sizing formula, per-trade cost formula and BTC back-adjustment (74 rolls) reproduce exactly. But:
    - it is daily-only (24/7 data folded into Friday);
    - it has no funding concept and no Coinbase contract;
    - its default cost accounting is smoothed (+6.1% on a BTC run; exact with two defaults off);
    - its trade and position limits clip.
    
    A reference for Themis and roll arithmetic only.
  - **Zipline:** the original no longer installs. zipline-reloaded passes 3,313 tests and every fill, cost, volume-cap, short and no-peeking check. Its 24/7 BTC run crashed at the year end and needed three workarounds. It is equity-first, with no IBKR futures path.
  - **RQAlpha:**
    - non-commercial licence;
    - every test failure traces to its data bundle, which downloads over plain HTTP with no checksum and is unpacked without a filter;
    - its validators reject by default, but a backtest-only option fills part of an order instead.
- Deviations recorded:
  - pre-registration header time (05:45 written, 05:35 committed);
  - Z0 on Python 3.8;
  - two Z6 harness fixes;
  - RQAlpha test dependencies added.
- `BUILD_NOTES.md`:
  - §1: HTTPS or checksum for downloads; unpack archives with a filter;
  - §3: Carver's sizing as a Themis known-answer test, and the /16 annualisation trap;
  - §4: business-day resampling stamps weekend prices with Friday's date;
  - §5: pysystemtrade's cost defaults; 24/7 edge-of-run tests for the spike;
  - §11: two systems that clip.
- `CHRONOS_V2.md` §1 content-analysis count (27 items) and "Last updated". `COMPONENTS.md` unchanged (nothing adopted).

## 5 Nov 2026 — decisions V2-D41 and V2-D42 locked

- **Locked by the founder ("lock p9 and p10"):**
  - **V2-D41** (was P-9, from S18): budget guard for paid APIs. Plan → reserve → settle against our own spend ledger; caps $0.50/run, $3/day, $25/month for AI APIs to start; no paid retries; one fixed host; redirects refused; size cap; keys in Keychain or an owner-only file; alerts 50/80/100%, paid collectors stop at 100%. Built in step 4 before any paid collector.
  - **V2-D42** (was P-10, from S18): every trial record stores its data footprint from step 2 (latest timestamp read, data hash, code coordinate, `partial` flag); research MCP answers carry it plus the trial count.
- **Founder instructions:** step 4 loads Kraken's quarterly bulk trade files for BTC/ETH (after checking one real file); no upstream bug report to freqtrade.
- **§11b:** two Skylit rows added (no crypto coverage; vendor MCP servers for research in chat).
- **Updated:** `CHRONOS_V2.md` §1, §2, §4, §8, §9 (steps 2, 4, 8), §10, §11b, §12; `BUILD_NOTES.md` §4, §6, §7; Project docs (handoff, library, read-first). `COMPONENTS.md` and `specs/` checked: no references to change.

## 5–6 Nov 2026 — last repo batch S23–S35, Part 1: vectorbt (S32) and quantstats (S31)

- Founder's last batch before building: 13 repos in four parts (Alpaca, Qlib and OpenAlice dropped). Part 1 pre-registered in `acde253`; results in `research/s23-s35/part1/RESULTS.md`.
- **vectorbt:** maths exact; fast enough for counted sweeps (1,000 variants on 2 years of hourly BTC in ~3–11 s). Five optimistic defaults (same-bar fills, close-only stops, stop exits without slippage, no funding, silent missing Sharpe without `freq`) → a screening wrapper (BUILD_NOTES §2). Stays Leaning; COMPONENTS row updated.
- **quantstats:** formulas exact, offline HTML report works; 252-day default is a trap for crypto (BUILD_NOTES §2). Candidate for Argus reports and for known-answer cross-checks.
- Two harness errors of mine (an expected value, a unit mismatch) were found after the first run, corrected and recorded; no library result changed.

## 5 Nov 2026 — S19–S22 deep pass (everything tested)

- Founder asked for every repo in S19–S22 to be tested and thought through. Pre-registered in `057184b`; results in `research/s19-s22-deep/RESULTS.md`. **No switch from any locked choice** (NautilusTrader V2-D04, IBKR futures V2-D27, Mnemosyne V2-D33/D42, research MCP server V2-D19); no new proposal.
  - **OpenBB:** the parts we might use pass their tests (FRED, MCP server); some providers fail at the repo head. FRED vintages work only through an undocumented single-date pass-through. The MCP allow-list holds for our routes, but extra tools outside it can write files on the server and fetch client-chosen URLs unless switched off.
  - **freqtrade:** 4,710 tests pass (7 fail, 6 of them environment). Fill rules exact except one: a bar that opens through the stop and recovers fills at the stop, not the open. Hyperopt on pure noise: best of 200 looks good in-sample, loses out of sample, no adjustment shown. Its leak tools caught one-bar and whole-series leaks. No venue it supports is usable from Ontario with shorting at a cost near IBKR's.
  - **Qlib:** LightGBM benchmark reproduced; Linear's return didn't. BTC 24/7 hourly data loads fully, but it can't short; date-only range ends drop a day; no guard against future-data features; recorder runs can be edited and deleted.
  - **RD-Agent:** 131 offline tests pass (1 fails). Its keep-if-test-improves rule, fed 10 no-information factors per run: claimed +4.6 points of annual excess return on the test period, +0.4 held out (5 runs).
- `BUILD_NOTES.md`: full timestamps as range ends (§1); optimisers log every try (§2); deep-pass results on the leak tools and a no-future-features rule (§2); freqtrade's own Kraken sample shows the timestamp loss, FRED pass-through detail (§4); five known-answer fill tests for the spike (§5); MLflow is not a trial store (§6); OpenBB MCP lockdown, RD-Agent replay numbers (§7).

## 5 Nov 2026 — content items S19–S22 (OpenBB, freqtrade, Qlib, RD-Agent)

- **None replaces anything in build steps 2–5; no proposal, no lock.** Analysis in the Project (`claude/item-analyses-3.md`), library entries in `claude/reference-library.md`.
  - **S19 OpenBB** (now `openbq-org/OpenBB`, Apache-2.0; the move looks legitimate: the long-time maintainer still commits). A free-data platform plus an MCP server that turns any FastAPI app into MCP tools (a candidate for the step-8 research server). No Kraken, no IBKR. Its FRED fetcher strips vintages.
  - **S20 freqtrade** (GPL-3.0). A crypto bot with no IBKR, so it can't be our engine. Its Kraken trade-CSV importer loses every trade that shares a timestamp (F1 FAIL, run). Its look-ahead "slice" and warm-up tests are worth copying as methods (F2 PASS, 27/27).
  - **S21 Qlib** (MIT). An equities ML research platform; its MLflow recorder is weaker than Mnemosyne's design.
  - **S22 RD-Agent** (MIT). An LLM decides "replace best result" from test-segment backtests every loop: an LLM verdict, an uncounted search and a reused test block.
- **Correction:** Kraken does publish bulk trade history (quarterly files), apparently without the aggressor side. Master doc §2 (Kraken recorder row) and BUILD_NOTES §4 said "no bulk dump"; both fixed. V2-D26 is unaffected (the side still needs the API).
- `BUILD_NOTES.md` §2: two look-ahead tests for the strategy kit. §4: the bulk-files correction, never deduplicate trades on timestamp, FRED-via-OpenBB has no vintages. §7: an LLM must not pick winners from backtests.
- `research/s19-s22/`: pre-registered in `4ea202b`; script, raw results, `RESULTS.md`. `research/README.md` row added. Master doc counts updated to S1–S22.

## 5 Nov 2026 — content item S18 (Skylit)

- **S18: SkylitAI's three public repos** (`skylit-mcp`, `skylit-agent-kit`, `skylit-agent-lab`), analysed as one item. Skylit sells US equity and index options data: options flow, dealer positioning, volatility, dark-pool prints. No crypto, no futures. The repos are client code, setup guides and examples; the data service itself is closed and paid. **Verdict:** nothing to adopt for the crypto track; changes no decision; no proposal. One build pattern kept (budget reservation for paid-API clients, BUILD_NOTES §7). Library entries in the Project.
- Checks in `research/s18-skylit/` (pre-registered in `3e7209a`): offline modes made 0 network calls over 12 commands; live mode without a key made 0. Test suites 167 + 345 OK when run as documented; the pre-registered `-I` command could not import the repos' own packages (trap added to BUILD_NOTES §1).
- `research/README.md`: S18 row; fixed its pointer to the Project notes (S13 onward are in `item-analyses-3.md`).

## 5 Nov 2026 — decisions V2-D38–D40 locked; content analysis resumed

- **Locked by the founder (5 Nov, "lock new decisions"):**
  - **V2-D38** (O-10; amends V2-D34): crypto seal from 1 Apr 2026 00:00 UTC, growing; confirm rule ≥ 200 sealed trades, net after 2× costs > 0, adverse-funding run > 0; no significance bar; < 200 trades → same test in L3 paper. Reason for the amendment: "the last 25%" would have sealed all of Kronos's post-cutoff data.
  - **V2-D39** (O-11): adverse funding = 95th percentile of the contract's own |hourly funding| from launch to the seal date, charged every hour held.
  - **V2-D40** (O-12): limits = exactly Themis's approved contracts; account ceiling 2× equity notional in paper; false-alarm budget 10% per strategy-year.
- **Founder instruction:** content analysis resumes alongside building, repos first, judged by whether they replace something in build steps 2–5.
- **Updated:** `CHRONOS_V2.md` (§1, §2, §4, §6, §9, §10, §12), `BUILD_NOTES.md` §2, §5, §11, `specs/kronos-shadow.md`.

## 5 Nov 2026 — decisions V2-D34–D37 locked

- **Locked by the founder (5 Nov, "commit to ur suggestions"):**
  - **V2-D34** — sealed final block (~last 25% per instrument) confirmed with one look per hypothesis lineage, recorded in Mnemosyne; overlapping looks refused (was P-5, option c).
  - **V2-D35** — 2× cost stress doubles only the frictions; funding and basis at modelled values; adverse-funding run where funding exists (was P-6; protected change, approved). Funding parts conditional on O-4.
  - **V2-D36** — Nemesis in three layers: Nautilus risk engine, IBKR broker-side limits, independent watchdog with its own IBKR connection; limits from Themis's approved size; latched kill (was P-7, option a). Layer 2 conditional on new spike criterion (f).
  - **V2-D37** — edge-decay alarm in Argus: CUSUM vs break-even and vs paper mean, k set from the shift, budget written first; alarm halts new entries (was P-8).
- **Updated:** `CHRONOS_V2.md` (§1, §2, §4, §6, §9 step 3 criterion (f) and steps 5–6, §10, §12 with new O-10–O-12), `BUILD_NOTES.md` §2, §5, §11, `COMPONENTS.md` §2, `CODEBASE.md`, `specs/kronos-shadow.md` (staleness note).
- **Still open (protected numbers, set before running):** sealed-block size and confirm rule (O-10), adverse-funding level (O-11), limit headroom and false-alarm budget (O-12).

## 5 Nov 2026 — content analysis S13–S17 (Parts 3–7); content analysis paused

- **Items:** Arwaz Az, "Self-Improving AI Trading Agent" Parts 3–7 (evaluation gate, agent team, improvement loop, validation and safety layer, complete architecture). All five PDFs read; the full code pack run: 157/157 tests; every Part 3–7 figure reproduced (0 differences in 38,480 values).
- **Own checks** (rules written before running, `research/s13-s17-deep-pass/`):
  - K1: the book's promotion gate accepted forged evidence (a hand-built ladder record took a failed decoy to LIVE; a typed monitor calibration and a swapped audit log also passed).
  - K2: its "one sealed look" is per object and per file hash; consecutive loop cycles reuse 43–56% of sealed days; a null idea looked at four times is confirmed 16% of the time vs 5%.
  - K3: with the risk engine in its own process, the broker handle, a swapped risk handle and a one-line SQL un-halt still got orders through; its order-size limit misses every size bug below 1.67×. Killing the risk process failed closed, as intended.
  - K4: the book's unexplained weak break-even monitor is a slack setting: 30% → 56.5% of dead edges found at the same false-alarm rate once k is set from the shift.
- **Updated:** `CHRONOS_V2.md` (§1, §2, §6 pointer, §9 "before step 2" done, §11b three rows, §12 proposals **P-5–P-8**, §13), `BUILD_NOTES.md` (§2, §5, §6, §7, §10, new §11 Nemesis/Argus), `COMPONENTS.md` §3, `research/README.md`.
- **Added:** `research/s13-s17-deep-pass/` (pre-registration, check scripts, results JSON, `RESULTS.md`). The author's code pack is not committed (licence not stated).
- **Proposals for the founder (nothing locked):** P-5 where the edge check runs vs the searched history; P-6 per-component 2× cost stress (protected); P-7 Nemesis boundary and limit headroom (limit numbers protected); P-8 edge-decay alarm in Argus.
- **Next:** content analysis pauses; §9 step 2 (v2 code skeleton) starts.

## 5 Nov 2026 — decisions V2-D31–D33 written in; repo documented

- **Locked by the founder (3 Nov, "adopt everything"):**
  - **V2-D31** — warn-only search-fragmentation screen in the edge check, ported from v1 (was P-3).
  - **V2-D32** — the change check also requires the candidate to be net positive after 2× costs; a net-negative live version triggers a retirement review (was P-4).
  - **V2-D33** — Mnemosyne stores every counted trial's daily returns and trade list (was P-1).
  - P-2 (HAR baseline for Kronos role C) stays proposed until Kronos work.
- **Updated:** `CHRONOS_V2.md` (§0, §1, §2, §4, §6, §9, §10, §11b, §12, §13, §14), `BUILD_NOTES.md` §2, §6, §10 (new traps and the known-answer tests to write for V2-D31/D32), `COMPONENTS.md` §1–§3.
- **Added:** `CODEBASE.md` (what every file is and its v2 fate), this changelog, `research/README.md`, `research/s11-deep-pass/`, `research/s12-deep-pass/` (pre-registered rules, scripts, results).
- **Not implemented as code, on purpose:** no v2 code exists yet, and the v2 package layout is decided in the §9 step-2 build session (V2-D29). V2-D31–D33 are written as build instructions with acceptance tests, to be built in step 2 / step 5.
- **Next:** analyse Parts 3–7 of the Arwaz Az series (code packs in the founder's Drive), then stop content analysis and start §9 step 2.

## 3 Nov 2026 — evening: content analysis S11–S12

- **S11** (Arwaz Az, "Self-Improving AI Trading Agent" Part 1, memory) and **S12** (Part 2, experiment ledger). Both PDFs read; both code packs run: 62/62 tests, every Part 1 and Part 2 figure reproduced exactly.
- Own checks, rules written before running: the corrected lesson miner's false-positive rate holds (4.3% over 300 worlds); memory's benefit drops by a fifth to a half when its keys aren't the planted mechanism; splitting a search across families raises false finds from 1% to 13–28%; a change check without "candidate must make money" accepted changes in 40% of no-edge worlds (0% with it).
- Led to proposals P-3 and P-4, locked as V2-D31 and V2-D32 (above).
- The claude.ai Project's GitHub sync was found serving v1 files as current; the founder re-synced it. `claude/00-READ-FIRST.md` now explains how to read the master doc completely from a chat.

## 3 Nov 2026 — v1 frozen, v2 doc pack, V2-D29 and V2-D30

- **v1 frozen** on branch `v1-final` (commit `6b2b628`); v1 docs moved to `docs/v1-archive/` with a closing entry in its `HANDOFF.md` (PR #1).
- **v2 doc pack created:** `CHRONOS_V2.md`, `BUILD_NOTES.md`, `COMPONENTS.md`, `specs/` (PR #1).
- **V2-D29** — v2 code lives in this repo (PR #2). Trial-storage proposal renamed P-1.
- **V2-D30** — the data-collection VPS moves after the NautilusTrader spike (PR #3).
- **S10 deep pass:** arch, tick, MAPIE installed and tested; PySR tested with a stand-in. Scripts in `research/s10-deep-pass/`.

## 29 Oct 2026 — solo-founder design review

- Developer and quant unavailable; founder works solo. Review protocol **V2-D25** replaces quant review.
- **V2-D20** (neighbourhood check stays binding), **V2-D21** (random-entry null, mid-rank ties), **V2-D23** (bus, gateway, users deferred to triggers; supersedes V2-D09), **V2-D24** (one research track), **V2-D26** (record Kraken trades), **V2-D27** (crypto trades on IBKR futures), **V2-D28** (first track: S-INTRADAY).
- Content items S9 (Bullseye Order Flow indicator) and S10 (QuantFrame "4 GitHub repos").

## 27–28 Oct 2026 — v2 designed from content batches 1–2

- **Batch 1** (S1–S4, Arwaz Az: Playbook and Hidden Math PDFs with code packs, two carousels) produced the v2 design. Running the code packs found S2's cost-free audit table and its ruin-formula bug.
- **Batch 2** (S5 REA pseudo-paper, S6 QuantDinger, S7 Astral reel, S8 Daru Finance and four link lists).
- Decisions **V2-D01–D19** and **V2-D22** (no high-frequency trading).

## Jul–Aug 2026 — v1 built

- Oceanus (data), Hephaestus (engine), Mnemosyne stub, the trial ontology, and the Moirai gauntlet phases 0–4c with touchstones; ~315 tests. Its own results showed no honest should-pass strategy could clear all 11 gates, which led to the v2 redesign. Full history: `docs/v1-archive/HANDOFF.md`.

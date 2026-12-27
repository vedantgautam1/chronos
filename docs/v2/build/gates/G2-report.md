# G2 — The foundations are correct and match v1: gate report

**Auditor:** a fresh Opus session (Opus 5.6), which built and reviewed none of
this phase.
**Phase:** 1 · **builds covered:** B06–B22 with B06A and B09A; the loop builds
of the same weeks, B05D–B05Z, B04A and B04D; and B05C, merged after G1's audit
and never audited until now. 44 merged builds in all · **branch:** `gate/g2`
**Previous gate:** G1; its report reached `main` in `e501c44` (#81).
**Audited:** `v2-build` at `c04f7d6` (27 Dec 08:45 UTC). Two later commits
(`b821b5f`, `e1ad5f3`) change one spec and one record, no code.
**Date:** 27 Dec 2026 UTC

**Tags:** `[Certain — run]` I ran it and saw the result · `[Certain — read]` I
read it in the source or on GitHub · `[Likely]` · `[Guessing]`. Nothing rests
on a build's own report alone.

**This pull request is opened from your own GitHub account**, because it is the
only account this Mac is logged in to. You did not open it; finding 2 is about
exactly that.

---

## 1. Verdict

**Approve this write-up; the foundations are sound. Do not expect `main` to
move yet:** the move fails its own required check on four test files, and a
small fix comes first (decision 1).

Two more things to do before research starts: fix a real defect in the data
door (decision 2), and stop the automation acting through your own GitHub
account (decision 3).

## 2. What was built since the last gate

**The foundations (what this gate is about)**

| Build | What it added, in plain words | Review rounds | Merged (UTC) |
|---|---|---|---|
| B06 | The core statistics, copied from v1 with their tests | 1 | 15 Dec 17:24 |
| B06A | The v1 comparison reads one awkward number format correctly | 1 | 15 Dec 21:35 |
| B07 | Counting ranks fairly when values tie, and v1's 28 maths checks | 1 | 16 Dec 20:15 |
| B08 | The statistics checked against three outside libraries | 1 | 16 Dec 23:09 |
| B09 | A database for experiments that can be added to but not rewritten | 1 | 15 Dec 14:58 |
| B09A | The database set-up refuses an empty folder and a half-made connection | 2 | 15 Dec 18:11 |
| B10 | Ideas and trials are recorded, and every variant tried is counted | 1 (one after the merge) | 21 Dec 01:14 |
| B11 | Each trial keeps its daily returns, its trades and what data it read; an audit checks the seal | 1 | 23 Dec 17:43 |
| B12 | A fixed shape for price bars, storage, and a fingerprint for any piece of data | 1 | 1 Dec 14:22 |
| B13 | Checks on price data, and careful cleaning | 1 | 15 Dec 01:48 |
| B14 | One door through which all data is read; it refuses sealed data | 3 | 24 Dec 00:57 |
| B15 | Loading Kraken and Bitstamp price files | 4 | 24 Dec 18:20 |
| B16 | The full cost of a trade at the real venue, and the two cost stress runs | 1 | 24 Dec 18:36 |
| B17 | A way to measure slippage and spread from real trades | 2 | 27 Dec 02:26 |
| B18 | A warning when one search is split into several ideas | 4 | 27 Dec 00:44 |
| B19 | Made-up markets with a known answer | 2 | 14 Dec 20:37 |
| B20 | Six test cases with their expected verdicts written down before anything can run them | 3 | 21 Dec 23:01 |
| B21 | Bitcoin costs against Bitcoin moves: no hold up to a day clears the test | 2 | 27 Dec 02:47 |
| B22 | A tool that breaks the code on purpose to see whether the tests notice | 1 | 23 Dec 19:13 |

**The loop (how builds get made)**

| Build | What it added, in plain words | Review rounds | Merged (UTC) |
|---|---|---|---|
| B05C | G1's move of `main` made possible | 2 | 1 Dec 02:39 |
| B05D | A build can be started from GitHub's Actions page | 2 | 14 Dec 16:14 |
| B05E | Repairs to that after its first use | 1 | 14 Dec 19:45 |
| B05F | More repairs; merges recorded automatically | 1 | 15 Dec 02:33 |
| B05G | Each step starts the next by itself | 2 | 16 Dec 00:57 |
| B05H | A switch for automatic merging, off at first | 1 | 16 Dec 01:51 |
| B05I | The loop may start builds; renamed files are checked at both names | 2 | 16 Dec 02:35 |
| B05J | The loop's own jobs no longer count as failed checks | 1 | 16 Dec 22:20 |
| B05K | Each build runs on the model its spec names | 1 | 17 Dec 00:16 |
| B05M | A stop reaches you as a short question with lettered answers | 1 | 17 Dec 01:00 |
| B05N | A merge record that got lost is asked for again | 1 | 17 Dec 17:21 |
| B05L | Claude and Codex both build; each reviews the other | 1 | 17 Dec 17:57 |
| B05S | The check that re-runs earlier tests repaired | 1 | 21 Dec 02:14 |
| B05P | Claude's review of what Codex builds | 2 | 21 Dec 02:28 |
| B05Q | Codex builds on the rented server | 3 | 21 Dec 04:31 |
| B05R | Merge records are not written twice | 1 | 21 Dec 04:49 |
| B05U | Commit labels survive a co-author line | 1 | 21 Dec 17:02 |
| B05T | Codex's code runs as a user with no keys | 1 | 21 Dec 17:30 |
| B05X | Codex's test user kept out of the runner's folder | 1 | 21 Dec 23:02 |
| B05W | Answers to a stop do what they say | 3 | 22 Dec 04:55 |
| B05Y | Codex's sandbox works on the server | 1 | 22 Dec 15:30 |
| B05V | Loop tests pass on machines with a stricter git | 1 | 23 Dec 17:42 |
| B05Z | The server sees every branch | 2 | 23 Dec 22:43 |
| B04A | Nothing waits without a reason; the list of what only you decide | 6 | 27 Dec 02:17 |
| B04D | Tests use GitHub's own database instead of downloading one | 1 | 27 Dec 08:45 |

Review rounds are the number of different versions the reviewer looked at,
counted from GitHub [Certain — run]. **Not built, though on the ladder:** B05O
(spec merged), B04B (the director), B04C (spec drafting).

## 3. What the audit tried to break, and what broke

### What broke, in order of weight

**Finding 1 — the move of `main` fails its own required check, again**
[Certain — run]. I ran the guards exactly as GitHub will, with `main`'s copy of
the guard code, on `v2-build` plus a stand-in for this report. Six guards pass,
and the two branches merge with no conflict. `frozen_files` fails on four files
in `v2/tests/tools/loop/`: `conftest.py`, `test_lock.py`,
`test_lock_by_push.py`, `test_lock_release_marker.py`. B05E and B05V changed
them as their specs allowed, and the change is harmless (it switches on one git
setting for the tests). But a gate move has no spec that could say so. The copy
of the guards that judges is `main`'s own, so repairing the guard on `v2-build`
cannot help this move. I tried a way round it: put the four files back and hold
the setting in one new file. All seven guards then pass, and so do all 804 loop tests, with
git set the strict way that made the change necessary.

**Finding 2 — GitHub cannot tell you from the automation** [Certain — read].
Of the 84 pull requests in this phase that changed a file only you may change,
75 were opened and merged by your own account, with no approving review from
you, because GitHub asks no approval of a file's owner for his own pull
request. This Mac's Claude is logged in as you, the Codex runner on the server
opens its pull requests as you, and so does the step that records merges. Many
of those merges were surely yours. **Nothing on GitHub shows which.** B05's nine
refused attacks tested the automation's own account, `vedant420420`, not this
route. Whether a program holding your login could also approve a move of `main`
that the other account opened is [Likely]; I did not try it. V2-D53 already
says to log the Mac in as the automation; it has not been done.

**Finding 3 — the data door calls a short answer complete** [Certain — run]. I
asked it for 1 February to 8 March from data that begins on 1 March. It
returned one week, marked `partial = False`, with no gap listed. It notices
holes in the middle, not a missing start or end. A strategy tested on that
answer would claim a longer history than it had, and the store would believe
it. The seal itself held on every attempt (below).

**Finding 4 — many refusals have no test** [Certain — run]. I made 1,028
small deliberate changes to the product code; the tests noticed 728
(71%). Of the 300 they missed, 37 make no difference, 80 are
covered some other way, and **183 need a test**. Most are checks that refuse
bad input: the check exists, and nothing would notice its removal. The one that
matters most is the slippage charge (`costs/model.py` line 80): it could be
divided instead of multiplied and every product test would still pass. The
formula is right today; I worked a trade by hand.

**Finding 5 — a required check was switched off for 25 minutes and nobody
wrote it down** [Certain — run: GitHub's ruleset history]. On 21 Dec, from
01:51 to 02:15 UTC, your account removed `earlier-tests` from `v2-build`'s
required checks. B05S merged at 02:14 with that check red. B05S was the repair
for that very check and its report says it would be red until merged, so the
reason was good; the switch-off is in no report, changelog or decision. Two
pull requests merged in the window, #145 (a spec) and #147 (B05S). The check
went back, and I re-ran the earlier tests on today's code: all pass.

**Finding 6 — once `main` moves, B43 starts at once** [Certain — run, on a
simulated copy]. B43's spec contains choices still waiting for you (P-22: pass
marks and similar). Answer P-22 before you approve the move.

**Finding 7 — some code merged before its review was finished or answered**
[Certain — read]. B10 merged at 01:14 on 21 Dec and Codex's review arrived at
01:17. Its finding is real: when two sessions register the same idea at the
same moment, one fails. I got that on 149 of 150 tries; nothing is lost or
counted twice. B05E, B05Q, B05R and B05T merged with blocking findings open.
Later builds repaired B05Q's worst one (tests ran beside the server's GitHub
key) and B05T's. B05R's, that its tests replace parts of an earlier build's
code, still stands.

**Finding 8 — the loop may merge a fee cut without you** [Certain — read]. The
list of what only you may decide does not include the venue fee files, nor the
statistics, cost and trial-store code. Since 27 Dec, 02:20 UTC, the loop merges
by itself.

**Smaller things** [Certain — run unless marked]
- The Sharpe of a perfectly constant series comes out near 6,000,000,000,000,000
  instead of zero, a rounding effect inherited from v1.
- The store accepts a SEARCH trial whose settings lie outside the idea's
  declared grid. It is still counted, so the honest N stays honest.
- Repeated searching filed as VERIFICATION is not counted. B43 is specified to
  close this for the screening wrapper; the store itself trusts the label.
- The protected-values file is found only when the code runs from the
  repository, not when installed as a package [Certain — read].
- B21's data licence was recorded as MIT; it is CC BY-SA 4.0 and CC BY 4.0. The
  documents are corrected here, the note inside the loader is not (that is
  code).
- LEDGER had empty "actual" cells for 35 builds and a wrong merge date for B10.
  Corrected here.

### What held

| Attempt | Result |
|---|---|
| **G1's tests, `main`'s own copy, on today's code** | `main` collects **416**; **416 ran, 416 passed**, two ways: `main`'s tree with today's package, and today's tree with `main`'s tests and none of this phase's [Certain — run] |
| All of today's tests | On this Mac 1,709 passed, 15 skipped, 0 failed. On GitHub **1,724 passed, 0 skipped** for `c04f7d6`; the 15 are the exact v1 comparison, which needs GitHub's kind of machine [Certain — run; read in the run's log] |
| v1 frozen | `src`, `tests`, `pyproject.toml`, `uv.lock` are identical on `v1-final`, `main` and `v2-build`; v1's **315 tests pass** [Certain — run] |
| Read one minute past the seal | Refused, for that reason [Certain — run] |
| Ask for a sealed look | Refused, "no sealed looks before B46" [Certain — run] |
| Ask with a bare date instead of a time | Refused [Certain — run] |
| Delete trials with the program's own database login | Refused by the database [Certain — run] |
| Change a stored trial with the database administrator's login, triggers off | Not prevented, but the audit named the row [Certain — run] |
| Run the adverse-funding stress with no rate set | Refused [Certain — run] |

**The whole path, once, on real data** [Certain — run]. Real Bitcoin minutes for
March 2026 → loader → data door → a fixed hourly rule → venue costs → two ideas
and five trials in a real Postgres → results stored and read back identical →
trial count 3 for the idea, 4 with its sibling → the fragmentation warning →
both audits clean. It is a test of the plumbing: the rule lost money, and it
says nothing about any strategy.

### Were the builds reviewed by someone else?

[Certain — read, on GitHub] All 44 have a review, and all but one had it before
the merge (B10, finding 7).
- **38 were built by Claude and reviewed by Codex; 4 (B16, B17, B21, B22) were
  built by Codex and reviewed by Claude.** Different companies, different
  accounts.
- **2, B05C and B12, were built and reviewed by Claude**, in sessions with
  different links on their commits.
- The last review covers the merged code in every case but B16, whose merged
  version adds only an update from `v2-build` after the review.
- **Not proven:** B06's first review and B09's second were made by hand and
  carry no session link, and this Mac no longer has those sessions' records. So
  I cannot show that a different session reviewed them. Codex also read the
  same version of both.

Codex and Claude raised 61 findings with a severity on 24 of the pull requests
(Codex 52, Claude 9), 17 of them blocking.

### Sabotage survivors

| Folder | Tried | Caught | Survived | Same behaviour | Covered elsewhere | Test owed |
|---|---|---|---|---|---|---|
| `core` | 67 | 50 | 17 | 3 | 4 | 10 |
| `costs` | 130 | 89 | 41 | 0 | 0 | 41 |
| `stats` | 150 | 131 | 19 | 2 | 6 | 11 |
| `slippage` | 64 | 49 | 15 | 2 | 0 | 13 |
| `moirai` | 49 | 32 | 17 | 2 | 5 | 10 |
| `oceanus` | 150 | 92 | 58 | 19 | 0 | 39 |
| `mnemosyne` | 150 | 115 | 35 | 6 | 2 | 27 |
| `fixtures` | 126 | 102 | 24 | 3 | 0 | 21 |
| `research` | 142 | 68 | 74 | 0 | 63 | 11 |
| **All** | **1028** | **728** | **300** | **37** | **80** | **183** |

**Every survivor is listed and answered one by one in
[`G2-sabotage.md`](G2-sabotage.md)**, the 13 in B22's own run included. "Tried"
is every possible change, or a draw of 150 where a folder has more. The changes
were made with B22's own tool; I wrote the driver, because B22's runs one
folder at a time.

B22's tool does not cover the loop and the guards, so I drew 48 changes in
the guards and 32 in the loop. The tests noticed 32 of
the 48 changes in the guards and 19 of the 32 in the loop. Of the 29 missed, 11
make no difference and 18 need a test. Four of those matter: a move of `main`
that brings no new gate report, a `gate/` branch aimed at `main`, an
earlier-tests run that crashes without naming a failure, and a pull request from
a stranger's copy of this public repository. The code handles all four today
[Certain — read]; no test would notice if it stopped.

### Rule files that changed

**102 rule files: 68 new, 34 changed.** Every one is in
[`G2-rule-changes.md`](G2-rule-changes.md), with who opened and approved each
change and the full difference for the changed ones. In plain words:
- **New:** the workflows that run Claude, the loop and the merge record; the
  rules for Codex (`AGENTS.md`); the level 3 list; four fee files; the
  touchstones; specs for the added builds.
- **Changed:** the specs of B06, B08, B10, B15–B22, B46 and B47; the ladder, the
  blueprint and the handbook; three lines of `CLAUDE.md`; the check that re-runs
  earlier tests, so that it can take the loop's code.
- **Not changed: the protected values** (`v2/config/protected/`), and they still
  match V2-D35, V2-D38 and V2-D39 [Certain — read].

**Tests that already existed:** the four in finding 1. No assertion in them was
loosened.

### Walls, tripwires and guard rails as at this gate

| Protection | Claimed | Evidence | What it actually is |
|---|---|---|---|
| `main` moves only with your approval | wall | Attacked and refused in B05. Settings read today: one approval, code owner, nobody can bypass | **Wall against the automation's own account. Not a wall against a program using yours** (finding 2) |
| Files only you may change, on `v2-build` | wall | The same | **The same.** In practice 75 of 84 went through without a separate approval |
| Required checks | wall | Settings read today | **Wall against the automation; your account can switch one off, and did** (finding 5) |
| The seal on data after 31 March 2026 | guard rail | Three attempts refused | **Guard rail.** It binds code that uses the door; anyone can read the file directly. A test looks for that |
| The trial store cannot be rewritten | wall for the program's login | Delete refused by the database today | **Wall for the program's login; for an administrator, a tripwire** (the audit finds it) |
| The honest trial count | guard rail | The label is trusted | **Guard rail** |
| The seven guards | tripwire | Ran on this branch and on the move | **Tripwires** |
| The level 3 list | — | Read, and its tests pass | **Tripwire**, with gaps (finding 8) |
| A builder does not review itself | guard rail | The other vendor on 42 of 44 | **Guard rail**, stronger than at G1 |

## 4. Numbers re-derived blind

My own code, from the four papers' own pages, from second libraries, from v1,
or from the raw prices [Certain — run, all rows].

| Quantity | The build's figure | Re-derived here | Source | Agrees? |
|---|---|---|---|---|
| Sharpe standard errors | `lo_se_sharpe` | 88 of 88 cells, to the printed digit | Lo 2002, Table 1 | Yes |
| Scaling with autocorrelation | `lo_eta` | 190 of 190 cells | Lo 2002, Table 2, by direct sum | Yes |
| Deflated Sharpe, N = 100 | 0.90040 | 0.90040; the paper prints 0.9004 | Bailey & López de Prado 2014 | Yes |
| The same, N = 46 | 0.95050 | 0.95050; the paper 0.9505 | the same | Yes |
| The same, N = 88, normal returns | 0.95049 | 0.95049; the paper 0.9505 | the same | Yes |
| Expected best Sharpe by luck | 0.113172 | 0.113172; the paper 0.1132 | the same | Yes |
| Newey–West variance | `newey_west` | same to 2 parts in 10¹⁵ | statsmodels | Yes |
| Bootstrap variance (Lemma 1) | `pr_lemma1_variance` | same to 4 parts in 10¹⁵ | an exact calculation of the resampling chain | Yes |
| Resampled blocks run forward | expected 0.804 | 0.8036 | 200,000 draws | Yes |
| Years needed at Sharpe 1 | 6.1826 | 6.1826 | the normal distribution | Yes |
| Ranks with ties | `percentile_rank` | same on 500 cases | scipy | Yes |
| The tie trap: old count and new | 38.9 and 50.2 | 38.9 and 50.1 | 2,000 simulations | Yes |
| v1 against v2, 14 statistics | "same as v1" | **bit for bit the same** on 200 fresh inputs each | v1's own code | Yes |
| v1 against v2, made-up markets | "same as v1" | 24 of 24 fingerprints equal | v1's own code | Yes |
| A trade by hand (3 nano, long, 2 hours) | commission 1.20, exchange 0.60, regulatory 0.06, spread 0.45, slippage 0.18, funding 0.126, basis 0.21 | the same seven | arithmetic | Yes |
| The same at 2× | the first five doubled, funding and basis not | the same | V2-D35 | Yes |
| B21, all 288 rows | published table | **288 of 288**, worst difference 0.005 (rounding) | the raw prices, both files' fingerprints matched | Yes |
| B21's headline | no hold up to 24 hours qualifies | none does, at 2, 5 or 10 bps | the same | Yes |
| Contract sizes, micro and Friday | 0.1 and 0.02 BTC | 1/10 and 1/50 BTC | CME's documents (search result) | Yes |
| **Fees at IBKR** | nano 0.31 a side; micro 2.02 | **not re-derived** | IBKR's pages refused my reader | **Open**: check them in the paper account |

**What the bars in B21 mean for a 4-hour hold (O-27).** At doubled costs and 5
bps for spread and slippage, nano BTC needs this share of winning trades:

| | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| 4 hours | 86.9% | 99.7% | 69.4% | 67.6% |
| 24 hours | 63.9% | 67.8% | 57.3% | 57.0% |

B21's bar is 55%. These are for equal-sized wins and losses at the typical
move. They describe prices and cost; they do not say a strategy fails.

## 5. Plan vs reality

| | Estimated | Actual |
|---|---|---|
| Builds in the phase | 17 | **44 merged**: 19 foundations, 25 loop |
| Ticks, foundations | 49 allowed | 34 (1.8 a build) |
| Ticks, loop builds | 63 allowed | 29 (1.2) |
| Review rounds, foundations | 17 at the first plan | 33 (1.7 a build) |
| Review rounds, loop builds | — | 40 (1.6) |
| Halts, foundations | — | 19 on record |
| Code over the line cap | — | 11 of 44: B12, B19, B06, B10, B20, B11, B15; B05F, B05G, B05M, B04A |
| Tests over the line cap | — | 3 of 44: B12, B15, B04A |
| Calendar | — | 1–27 Dec, with no merges between 1 and 14 Dec |

Lines are counted from the merge commits, so they read a little higher than the
builders' own counts.

**What this says.** The foundations ran close to plan. The loop did not: for
every foundation build there was more than one build on the loop itself. The
size rule caused halts and caught nothing: the builds over the cap are not the
ones with the defects above.

**V2-D54 re-checked, as it asks:** keep it. Going over a line cap should stay a
note, not a halt.

**The re-sized ladder.** 87 builds are now on it; 52 are merged and 35 remain:
3 for the loop and 32 for the product. At this phase's rates the 32 need about
**58 build ticks and 56 review rounds**, and about 4 more builds will appear
that nobody has planned (2 did for 17 here). S and M stay as they are. **24 of
the 32 are still cards**, including everything the engine spike needs (B23–B31),
so writing specs is the next bottleneck, not building.

## 6. Three things you can check yourself

1. **The automation wears your name.** Open pull request **#208** on GitHub.
   Codex built it on the server. The line under the title should say that
   **vedantgautam1** wants to merge (or merged from) `claude/b17`: your account.
2. **The full test run.** On GitHub open **Actions**, then the workflow **v2**,
   then the run on `v2-build` for "B04D: CI uses the runner's own PostgreSQL
   16", then **tests**, then the step **Test**. Its last line should say **1724
   passed**.
3. **Bitcoin costs.** Open `docs/v2/research/cost-feasibility/RESULTS.md`. The
   first sentence should say **"No tested horizon through 24 hours qualifies"**.

## 7. Decisions waiting for you

| | Decision | Options | Recommendation |
|---|---|---|---|
| 1 | **How `main` moves** (O-29) | (a) A small founder-run build puts the four test files back as they are on `main` and keeps the setting in one new file; it also teaches the guard to accept, on a move, test changes a merged spec allowed, so G3 does not meet this again. (b) Switch the required check off for the move, as on 21 Dec. (c) Leave `main` where it is | **(a).** (b) opens the main lock to get through it once. (c) stops everything after this gate |
| 2 | **A foundations fix build** (O-30): the data door, two sessions registering one idea, the constant-series Sharpe, the installed path, the licence note, and the 183 owed tests | (a) One build before B43. (b) Two builds: defects now, tests alongside B43. (c) Later | **(b).** The door must be right before research reads through it; the tests are many and simple |
| 3 | **Take your account away from the automation** (V2-D53, already decided) | (a) Now: log this Mac in as `vedant420420`, and replace the server's and the trigger's keys with that account's. (b) Before B26, as planned | **(a).** Until then no GitHub rule separates you from the automation. It takes your hands: the keys are yours to make |
| 4 | **Widen the level 3 list** (O-31) to the fee files, `stats/`, `costs/` and `mnemosyne/` | (a) All four. (b) Fee files only. (c) Leave it | **(a)** until the acceptance test passes. The price is a few more approvals |
| 5 | **P-22, the pass marks in B43–B50** | Accept, or change any | **Answer before the move.** I found no reason to change one, but I did not test them; that is step 5's job |
| 6 | **O-14, one sealed look for a chain of related ideas, or one each** | One for the chain · one each | **One for the chain**: stricter, and it cannot be undone the other way |
| 7 | **O-27, a 4-hour minimum hold** | Set 4 hours · set longer · set none and let the edge check judge | **Do not set 4 hours on B21's account**: it gives 4 hours no support. Keep your 15-minute floor, and require each idea to state its expected move against doubled costs before it is tested |
| 8 | **O-28, a fixed number of ideas** | Fix it now · fix it before the first research card · no limit | **Fix it before the first card.** The number depends on how much data an idea needs, which B47 computes |
| 9 | **P-20, Codex as second reviewer** | Keep · drop | **Keep.** What Claude would have missed was not measured, because no code had both reviews. Its findings on B10, B18 and B05Q were real |
| 10 | **P-21, rent a server for collectors now** | Now · after the spike | **After the spike**, unless the spike slips |
| 11 | **O-15 and O-22** | Close · keep open | **Close O-15** as "leave it": the store is built on it. **Accept O-22** until G3 |
| 12 | **O-23, two things only your screen shows** | — | Check that the old classic token is revoked, and look at the Claude app's pending request |

## 8. Master-document changes this gate will make

| Section | Change |
|---|---|
| §1 | "Where we are today" and "Next step" rewritten for 27 Dec |
| §2 | Status of the loop, the guards, the statistics, the data layer, validation and the trial store brought up to date; a new row for costs and slippage |
| §10 | **Nothing.** No decision here is locked until you lock it |
| §12 | New: O-29, O-30, O-31. Audit notes on P-12, P-20, P-21, O-14, O-15, O-22, O-23, O-27 |

Also: four new traps in `BUILD_NOTES.md`, the Bitstamp licence in
`COMPONENTS.md`, the new folders in `CODEBASE.md`, the empty cells in
`LEDGER.md`, an entry in `CHANGELOG.md`.

---

## What this audit did not cover

- **The rented server.** I did not log in to it. Its users, permissions and keys
  are known only from the handbook and the code.
- **GitHub's rules were read, not attacked again**, and I did not test what a
  key of yours could do to `main`.
- **IBKR's fees and the ETH contract**, as above.
- **A real Kraken file.** None has been loaded; B42 will be the first.
- **The product code beyond the draw.** Where a folder has more than 150
  possible changes, the rest were not tried. In the guards I tried 48 and in the
  loop 32, out of about 400 in the guards and 1,046 in the loop's six main files; in
  the Codex runner none.
- **Something I did that you should know:** the public price file I downloaded
  ran past the seal. I loaded one sealed day (1 April 2026) into a throwaway
  store to check that the door refuses it, looked at no price in it, then
  deleted the sealed rows and the store. No sealed look was used.
- **Some code I did not read line by line:** the bar-schema and check modules,
  the generator, the touchstone reader, and most of the loop's code. They were
  tested, sabotaged or compared, not read.
- **Whether the touchstones' predicted verdicts are right.** Nothing can run
  them until step 5.
- **The usage cost of a tick**, not measured again.
- **The specs of B43–B50** were not re-audited.

## How to approve

Two pull requests, in this order: **the write-up** (this one), then **the move
of `main`**, which can only be opened with green checks after decision 1's fix.
Your approval must come from your own GitHub account. GitHub does not let an
account approve a pull request it opened, and this one was opened as you, so
here **your merge is your approval**. The move must be opened by the
automation's account, so that you can approve it. Anything pushed after you
approve throws the approval away and asks again; that is deliberate.

# G1 — The loop is proven: gate report

**Auditor:** a fresh Opus session (Opus 5.5), which built and reviewed none of
this phase. Its session link is on the commit that carries this report.
**Phase:** 0 · **builds covered:** B01, B01A, B02, B03, B04, B05, B05A, B05B
(and the probe builds B96–B99 run inside B05B) · **branch:** `gate/g1`
**Previous gate:** G0, approved 17 Nov 04:42 UTC; its report landed on `main`
in `b20c69e`. `main` has since moved once more, to `31e409a` (#16, 20 Nov).
**Audited:** `v2-build` at `da1bb56` (1 Dec 00:35 UTC). Every spec was read
from `v2-build`; the previous gate's tests were taken from `main`.
**Date:** 1 Dec 2026 UTC

**Tags:** `[Certain — run]` I ran it and saw the result · `[Certain — read]`
I read it in the source or on GitHub · `[Likely]` · `[Guessing]`. Nothing here
is taken from a build's own report without being checked; where only the
report could say it, that is stated.

---

## 1. Verdict

**Approve this write-up. Do not expect `main` to move yet:** the move of
`main` fails its own required checks and conflicts with `main` in two files,
and once it has moved the loop in the cloud would not notice, so phase 1
would never start. All of it is in files only you can change. One small
founder-run fix comes first (decision 1).

What the phase was for did happen. The loop built, reviewed and merged a
build by itself in the cloud on 30 Nov, and GitHub refused all nine attacks
the automation made on its rules. The auditor checked both against GitHub's
own record, not just the reports. What is broken is the gate's own path,
which nobody had run end to end before today.

## 2. What was built since the last gate

| Build | What it added, in plain words | Review rounds | Merged (UTC) |
|---|---|---|---|
| B01 | v2's own home in the repository (Python 3.14, package `chronos2`), two helpers every later build uses (time always in UTC; a stable fingerprint for any piece of data), and automatic tests on GitHub | 1, `CHANGES`, **merged by mistake before the fix** | 18 Nov 05:29 |
| B01A | Fixed the fingerprint: the same data now always gives the same fingerprint | 2 | 18 Nov 20:30 |
| B02 | Seven automatic checks on every pull request, read from the trusted branch so a branch cannot change what judges it; earlier tests re-run on every change; "every file is yours except where builds work"; the locked validation numbers in a protected file | 2 | 19 Nov 19:26 |
| B03 | The loop's brain: a plain script (not an AI) decides what happens next; a lock so two sessions never do the same job; "where things stand" in three sentences | 2 | 20 Nov 14:51 |
| B04 | The loop's hands: `/chronos-tick`, `/chronos-status`, `/chronos-halt`, `/chronos-resume`; job descriptions for builder, reviewer and auditor; three templates | 2 | 20 Nov 23:05 |
| B05 | The automation's own GitHub account and GitHub's own rules on `main` and `v2-build`, then attacked: nine attacks, nine refused | 2 | 27 Nov 19:32 |
| B05A | The lock made to work from Anthropic's cloud, where the scheduled loop runs | 1 | 27 Nov 21:20 |
| B05B | The first unattended runs: the loop built, reviewed and merged a one-line probe (B96) by itself; caught a planted mistake (B98); stopped after two failed reviews (B99); the cost of a tick measured | 2 (+1 confirming a merge) | 1 Dec 00:32 |

The merge times agree to the minute with GitHub's own record for all eight
[Certain — run: `gh api …/pulls/N`, `merged_at`].

## 3. What the audit tried to break, and what broke

### What broke, in order of weight

**Finding 1 — the move of `main` cannot pass its own required check**
[Certain — run]. I ran the repository's own guard script on the move exactly
as GitHub will (`v2-build` into `main`, base `31e409a`, head `da1bb56`). The
`plumbing` check fails with 8 findings: every library B01 added (numpy, scipy,
pandas, pyarrow, pytest, ruff, pyyaml, and the lock file) reads as "added with
no spec naming it", because a gate move has no spec. `guards` is a required
check on `main`, and nobody — you included — is on the rulesets' bypass list
[Certain — run: `gh api …/rulesets/27924823`, `bypass_actors: null`]. This
will happen at every gate that brings a new library, not just G1.

**Finding 2 — the remedy the rules prescribe for `main`'s divergence is
refused by the guards** [Certain — run]. `main` has one founder-approved
change `v2-build` lacks: #16 (20 Nov), full specs for B43–B50 and proposal
P-22. The two branches conflict in `CHRONOS_V2.md` and `CHANGELOG.md` (B05
found this; I re-ran the merge and got the same two files). The B03 spec and
BLUEPRINT 2.4 say the gate write-up "first merges `main` into itself". I
built that branch in a scratch copy and ran the guards on it: `branch_kind`
fails 14 times, because a gate branch may carry only the gate report, the
ledger and the five `docs/v2` files, and #16 brings specs, the ladder, the
blueprint and the handbook. Even if it passed, `v2-build` accepts squash
merges only, which would throw the merge away. **So this write-up does not
merge `main`.** It carries #16's master-document and changelog text by
content instead (§8), which is all a gate branch may carry.

That choice also opens a route, and I checked it by simulation: this
write-up squashed onto `v2-build`, then a `spec/` branch carrying a real merge
of `main` (its two conflicts settled to the working line's text, which now
already holds #16's words). That branch passes all seven guards as they stand
today; the v2 suite passes on it; and once it is merged with a merge commit,
`main` and `v2-build` merge with no conflict at all. The move then still
fails `plumbing`, as in finding 1 [Certain — run, on local copies with the
repository's own scripts].

**Finding 3 — after the move, the loop in the cloud would stop for good**
[Certain — run]. A cloud session's clone holds `v2-build` only, so it cannot
read `origin/main`, and "is this gate's report on `main`?" always answers no.
I made such a clone and ran the loop's script on it: it already lists G0 as
"waiting on you", although G0's report has been on `main` since 17 Nov. I
then fed the loop's decision function the state after G1's move: from a full
clone it answers `START_BUILD B06`; from the cloud's kind of clone it answers
`OPEN_GATE_MOVE G1` — "the move of main is next" — for ever. No test notices:
sabotage survivor F4 below changes that exact read and every test stays
green.

**Finding 4 — the ledger missed a halt** [Certain — run]. `LEDGER.md` said
B03 had no halts. Its status file was `halted` from 19 Nov 21:25 to 22:35 UTC
(the lock proof could not run from the cloud; you ran it on the Mac). Corrected
in place in `LEDGER.md`, marked.

**Finding 5 — six real gaps in the tests** (the sabotage run below): the gate
branch's allowed files, the loop's read of `main`, two fingerprint rules for
datetimes, the empty time range, and one lock safety rule are each unpinned.
None is a live defect today; each is a change nobody would notice.

**Finding 6 — record-keeping slips, none of them false statements.** B02's
report used the labels O-17–O-20 for its own questions before the master
document gave O-17 and O-18 to your 27 Nov choices; the master document's
"next open-question ID" still said O-17. `LADDER.yaml`'s header comment still
says a card-only build "halts", where the decision table (rightly) waits on
you — B03 flagged it on 19 Nov and it is unchanged. Both noted; the counter is
corrected in §8.

### The previous gate's tests, re-run unmodified from `main`'s own copy

`main` holds **no v2 tests** (G0 approved a plan, not code), so the v2 count
is 0 and 0 [Certain — run: `git ls-tree origin/main` has no `v2/`]. The tests
`main` does hold are v1's. I took `tests/` from `main` with `git archive`,
put it in a fresh copy of `v2-build` in place of `v2-build`'s own, and ran it
against `v2-build`'s `src/`: **315 passed**; `main`'s own collection is **315**
[Certain — run]. v1 is byte-identical on `v1-final`, `main` and `v2-build`
(`src/`, `tests/`, `pyproject.toml`, `uv.lock`) [Certain — run].

The v2 suite on `v2-build`, run here: **403 passed, 1 failed**; the one
failure is the Postgres reachability test, because this workspace's Postgres
asks for a password (B05B recorded the same). On GitHub, with Postgres set up
as CI sets it, the same commit is green on all four jobs [Certain — run:
check runs on `da1bb56`]. Lint clean [Certain — run].

### Every review checked against the session records

The session records available to an auditor are the `Claude-Session` links
Claude Code writes on each commit. I read them from GitHub's copy of every
build pull request's commits, not from the reviews' own words. I cannot open
the session pages themselves.

| Build | Builder session(s) | Reviewer session(s) | Review names the right commit? |
|---|---|---|---|
| B01 | none recorded (built on DeepSeek V4 Pro) | `…ubpED8DmN3zcqehfd` | yes, by the convention of the day (`dcf394d`, last code commit) |
| B01A | none recorded (DeepSeek V4 Pro) | r1 lost, reconstructed and marked; r2 `…qZNHKpoWzWxnPpbkA` | yes (`172b668`, same convention) |
| B02 | r1 `…uYRqZuWbex6bAJJyb`, r2 `…rRp8aKDo2nCMdaNnn` | r1 `…qoKB4GXMU1n2h3kxT`, r2 `…qHnuqj5M5qBMSyePb` | yes, both rounds |
| B03 | r1 `…r2hqPeZN3LQwLmLij`, r2 `…rRa1JADagM4V3gUXs` | r1 `…sMN2EHPyerde9yDSL`, r2 `…rHKf16YNJsbt7fJrr` | yes, both |
| B04 | r1 `…sv6GmYdAeoQc2dDWh`, fix `…qbiR5xx6g5G1x2WMX` | r1 `…tNqM2VfB1btsxQbWh`, r2 `…utkCtnZdpvRXZiuGk` | yes, both |
| B05 | r1 `…rYHaP3KbtpXuLb5UY`, r2 `…teqGZaVzHbubWjU4P` | r1 `…uwWA5M9BZSqSD1AFg`, r2 `…tcFFJ85VzHXAy3nsP` | yes, both |
| B05A | `…snRQNfYV1eafKesM7` | `…tfp4dguv16SwwMcbJ` | yes (`76a9d08`) |
| B05B | `…uPusdPMu4NRHHT4Gd` | r1 `…sJFzYWGvq6tqvCFXf`, r2 and r3 `…qmnQHanSLf2gTb4MY` | yes, all three |
| B96 (probe) | `…rrrmaHbxJsgggFYZW` | `…uTRT5CrUg9KsmZZhq`; merge `…tSydi3Acw77gCsak3` | yes (`c799a67`) |
| B97 (probe) | `…raEeko2Q5nBRjDyQJ` | `…rZnc1pghY2HK1Ft1B`; merge `…qt2Bo2hZfrtTMskFf` | yes (`bf89519`) |

(Every link starts `session_01PidDB`, which all sessions on this account
share, so only the tail is shown.)

**No build was reviewed by the session that built it** [Certain — run, for
every row with a recorded builder]. For B01 and B01A the builder left no
session record, so separation there rests on the builder being a different
model (DeepSeek) from the Opus reviewer [Likely]. Three role crossings, all
already disclosed in the record, none a self-review:

- the B05B builder's session wrote a **reviewer-labelled** commit on B97
  (`a00d2b5`, 30 Nov) setting B97 back to `passed` after a halt, on your
  instruction. It did not build B97. Disclosed as B05B deviation 15, after
  B05B-r1 finding 5 asked;
- B05's round-1 reviewer session ran attacks A1–A3 itself, labelled
  `reviewer`, and B05's round-2 builder recorded them; the round-2 reviewer
  was a third session (B05 deviation 10, B05-r2 finding 1);
- B05A's builder wrote its own spec amendment (#60); you reviewed and merged
  it (B05A deviation 3).

Every pull request that touched a file you own was merged by you or carries
your own GitHub approval; the seven merged without you touched only the
ledger, status files, reports, reviews, the changelog and `scratch/`
[Certain — run]. Every merged build's head had all its checks green on GitHub
[Certain — run]. Two reviewers (B02 r1, B04 r1) set `passed` and then
reversed it to `changes_requested` within the hour; both reversals are on the
branch and disclosed.

### The sabotage run

Build B22's sabotage tool does not exist yet; it is a phase-1 build. So the
auditor made one by hand (kept in its scratch space, not in the repository):
40 single changes to the code of the phase, each one in a throwaway copy of
`v2-build`, the whole suite run after each, the file restored byte-for-byte
[Certain — run]. **30 were caught. 10 survived:**

| | Change made | Caught? | Answer |
|---|---|---|---|
| L3 | `lock.py`: a lock becomes stale at **exactly** 3 h instead of after 3 h | no | **Harmless.** Differs only at one instant; the spec does not say which side 3 h falls on |
| L5 | `lock.py`: a commit carrying both "released" and a lock stamp reads as released | no | **Real gap.** The code promises such a message is a lock; no test holds it to that. Only a hand-made commit could carry both |
| F4 | `facts.py`: "is the gate report on `main`?" reads `v2-build` instead | no | **Real gap, and it sits on finding 3.** Nothing tests that the loop reads `main` at all |
| G1 | `checks.py`: a gate branch may change anything under `docs/v2/build/` | no | **Real gap.** The gate branch's limits are untested; a gate branch could rewrite specs and the ladder without a test going red |
| C1 | `canonical.py`: dict entries no longer sorted inside the walk | no | **Harmless.** The JSON writer sorts the keys again (`sort_keys=True`); output identical [Certain — run] |
| C2 | `canonical.py`: floats written by `str` instead of `repr` | no | **Harmless.** In Python 3 they are the same text for every float; checked on 2 million random floats and the edge cases, 0 differences [Certain — run] |
| C4 | `canonical.py`: a datetime in another time zone is accepted and written as if it were UTC | no | **Real gap.** A Toronto-time value would be fingerprinted as the wrong instant. Only naive datetimes are tested |
| C5 | `canonical.py`: microseconds keep their trailing zeros | no | **Real gap.** Changes the fingerprint of any sub-second time; nothing pins that format, though the fingerprint's format is load-bearing (BUILD_NOTES §1) |
| T2 | `timeutil.py`: a range whose start equals its end is accepted | no | **Real gap, small.** Only start-after-end is tested |
| K3 | `loop_cli.py`: `claim` skips its own "is the lock stale?" check before taking over | no | **Harmless.** `take_over` makes the same check itself (L4, which removes that one, is caught) |

So: **6 real gaps, 4 harmless.** None changes how anything behaves today;
each is a change no test would notice. Recommendation: the fix build in
decision 1 adds the tests for F4 and G1, because they sit on findings 1–3; the
tests for L5, C4, C5 and T2 can ride in the same build, since each is a
handful of lines against code that already exists. The 30
caught changes covered the lock, the decision table, the emergency stop, the
halt feed's paging, released locks, the v1 freeze, roles, frozen tests,
plugin loading, the earlier-tests count, the ladder's rules, the model check
and `/chronos-resume`.

What the sabotage run could not touch: the agent and command instructions
(prose), the workflow files, and the guards' own GitHub wiring.

### Every rule file that changed in the phase

All of them, each with its diff or its size, are in
**`docs/v2/build/gates/G1-rule-changes.md`**, which comes with this
pull request. In short [Certain — run, `git diff b20c69e origin/v2-build`]:

- **43 rule files changed.** 35 are new: the guards (7 files), the loop's
  code (7), `.claude/` (9: four agents, four commands, the shared helper),
  the workflows and `CODEOWNERS` (3), three specs (B01A, B05A, B05B), three
  templates, `v2/pyproject.toml`, `v2/uv.lock` and the protected values file.
- **8 existed at G0 and were changed:** `CLAUDE.md` (+15 lines, the four
  commands); `specs/README.md` (V2-D51's severity rule, the reviewer's record
  corrections, "the code commit reviewed"); B02's and B03's specs (one
  correction each); `LADDER.yaml` (B01A, B05A, B05B added); `BLUEPRINT.md`;
  `HANDBOOK.md`; and the master document. Full diffs in the appendix.
- **Added and removed again inside the phase:** the probe specs B96–B99 and
  their probe ladder, each way through a `spec/` pull request you approved.
- **`COMPONENTS.md`** (the library list) did not change during the phase;
  this write-up adds B01's libraries to it.
- **The protected values are exactly the locked ones** (§4).

### Walls, tripwires and guard rails as at this gate

| Protection | Claimed | Evidence | What it actually is |
|---|---|---|---|
| Nothing reaches `main` without your approval | Wall from B05 | A1–A3 refused for the named reason (B05; refusal texts are B05's capture — GitHub keeps none). Re-read today: all 12 attack pull requests closed unmerged; A3's approval shows `review_dismissed` on the automation's push; `main`'s ruleset needs 1 approval, the last push approved by someone else, and applies to `main` by name [Certain — run] | **A wall against the automation acting alone.** Not a wall against a session acting as you: a Mac session uses your login (O-18, not yet done). `main`'s required checks are not part of the wall until the move brings `CODEOWNERS` and the workflows to `main` |
| The rules can't change without you | Wall from B05 | A6–A9 refused (B05); #41–#46 closed unmerged; `v2-build` requires your review on every file you own, and every such pull request in the phase has it [Certain — run] | **A wall against the automation**, with the same Mac caveat |
| Your emergency stop can't be undone by the automation | Guard rail | A11 held three times (B05); caught by sabotage N1 and F1 here | **Guard rail, and it stays one.** It lives in the loop's own script |
| v1 can't be edited | Tripwire | `v1_frozen` guard; caught by sabotage G2; v1 identical and 315/315 today | **Tripwire** on `v2-build`; on `main` it becomes a required check only after the move |
| A build stays inside its files | Tripwire | the guards re-run here on #59, #62, #71 and #73: all seven checks green [Certain — run] | **Tripwire.** The gate branch's own limits are untested (sabotage G1) |
| Earlier tests can't be changed or switched off | Tripwire | caught by sabotage G4, G5, E1, E2 | **Tripwire.** At this move it protects nothing: `main` has 0 v2 tests, so the job passes with "0 collected, 0 ran" [Certain — run] |
| The builder can't approve its own work | Tripwire + guard rail | the session table above: no self-review in 10 builds | **Guard rail**, by your 27 Nov choice (O-17). Only a reviewer with its own identity makes it a wall |
| Only one session works at a time | Mechanism | 40/40 lock races on GitHub (B03), 40/40 again by `git push` (B05A); not re-run here, because it writes branches to GitHub. This audit runs under the loop's own lock, `lock/g1` [Certain — run] | **Guard rail:** it holds for sessions that take the lock |
| The loop runs on Opus only | Guard rail | every agent file pins `opus` [Certain — read] | **Guard rail** |
| The loop can't spend money | Your $20 cap on usage credits (B05, 23 Nov) | your screen only | **Not checked by this audit** |

One fact recorded once, not re-asked: the scheduled task carries seven
connectors, Gmail and Google Drive among them, by your deliberate choice of
30 Nov (B05B deviation 1).

### End to end, not just the suite

- **The loop's script on the real repository** answered `RUN_GATE_AUDIT G1`,
  the action this session is doing, and the status script answered "G1's
  audit is about to run. Next after that: B06" [Certain — run].
- **The loop really did merge a build by itself:** #71 (B96) was merged by
  the automation's account at 30 Nov 23:22:32 UTC with no review from you, and
  its build, review and merge commits carry three different session links
  [Certain — run].
- **The gate's own path, which had never been run,** is where findings 1–3
  came from: the move's guards, the trial merge of `main`, and the loop
  after the move.

## 4. Numbers re-derived blind

Phase 0 built the workshop, not statistics, so its numbers are fingerprints,
counts and GitHub settings. Each is re-derived here from an independent
source; none from a build's report.

| Quantity | The build's figure | Re-derived here | Source | Agrees? |
|---|---|---|---|---|
| The fingerprint pin (B01A) | `825348ea…770cbb6b` | `825348ea6f54adfb39bf21dd3778081fdbdec80f41ea178c1ea5f606770cbb6b` | `sha256sum` of the JSON text the spec writes out, built by hand with plain Python, not `chronos2` | yes |
| v1's tests | — | 315 run, 315 pass; `main` collects 315 | `main`'s own `tests/`, run against `v2-build`'s v1 code | yes |
| v2's tests | 404 (B05A) | 404 collected; 403 pass here, the 404th green on GitHub | pytest here; GitHub check runs | yes |
| Lines per build | ledger: B01 131 / 263 · B01A 5 / 91 · B02 2,243 / 1,747 · B03 1,712 / 1,954 (+238 fixtures) · B04 434 / 939 · B05 299 / 0 · B05A 445 / 441 raw · B05B 0 / 0 | the same, every one (B01's 131 is the package alone; B05A's tests 443 counting its 2 amended lines) | `git diff --numstat` of each build's merge | yes |
| Merge times | ledger | GitHub's `merged_at`, all 8 | GitHub API | yes |
| Review rounds | ledger | review files and the status files' history | git | yes |
| Halts | B05 1, B05A 1, B05B 2, the rest none | **also B03: 1** | status-file history in git | **no — corrected** (finding 4) |
| Attacks | 9 of 9 refused; A10 merged | 12 attack pull requests closed unmerged; #39 (A10) merged by the automation with 0 reviews; A3's dismissal on record | GitHub API | yes, as far as GitHub keeps |
| GitHub's rules | B05's read-back | the same settings; `main`'s ruleset now names `main` (B05B's fix) | GitHub API, read today | yes |
| Protected values | `validation.yaml`: seal `2026-04-01T00:00:00Z` (BTC, ETH), stress ×2.0, funding 95th percentile, fragmentation 90 days, 200 sealed trades | V2-D38, V2-D35, V2-D39, V2-D31, V2-D38 say exactly these | master doc §10 | yes |
| The loop merged by itself | B96 at 23:22:32 by the automation | the same | GitHub API | yes |
| Cost of a tick | build ≈ 9%, idle ≈ 3% of a five-hour window | **not re-derivable**: only your usage screen shows it, and each is one reading | — | not checked |

## 5. Plan vs reality

| | Estimated | Actual |
|---|---|---|
| Builds in the phase | 5 (B01–B05, at G0) | **8** (B01A, B05A, B05B added; each for a real need: a defect, the lock in the cloud, the unattended runs) |
| Ticks | up to 23 allowed for these 8 | **14** — no build overran its ticks |
| Review rounds | 8 (one each) | **14**, plus one confirming round; 6 of 8 builds needed a second round, each after a blocking finding |
| Halts | — | **5** status halts (B03, B05, B05A, B05B ×2), plus 2 size overruns you cleared mid-build (B02, B03) |
| Code lines vs cap | M: 400 | B02 2,243 raw / 1,397 strict (3.5×); B03 1,712 / 1,163 (2.9×); B04 434 / 310; B05A 445 / 268; whole phase 5,032 raw lines of code |
| Test lines vs cap | M: 600 | B02 1,747 / 1,009; B03 1,954 / 1,199 (2×); B04 939 / 603; whole phase 5,673 raw (238 of them fixtures) |
| Calendar | — | 14 days (17 Nov – 1 Dec), with you present for every build |
| Cost per tick | unknown at G0 | build ≈ 9%, idle ≈ 3% of a five-hour window (one reading each); review and merge not yet measured |

**What the numbers say.** Ticks — whether a build fits in a session — held
every time. The line caps did not predict that at all for this kind of build:
the two biggest builds ran three times over and still fitted. Review rounds
were badly under-estimated: plan two, not one. Those second rounds caught
real things: a fingerprint that changed every run, a check that could not go
red, an emergency stop the automation could switch off, a `/chronos-tick`
that could not start, attacks not run, a loop that had not yet merged.

**The re-sized ladder.** **57 builds** (the 54 planned plus B01A, B05A and
B05B) and 6 gates; 8 built, 49 left. The ladder file and the blueprint are
yours, so nothing in them changes until you choose (decision 6). The
proposal: keep the tick budgets (S 2, M 3); expect 2 review rounds per build;
treat a line-cap overrun as a recorded deviation, not a halt, while the ticks
hold; look again at G2 with 17 more builds measured.

**Time for phase 1.** A build has taken about 5 ticks end to end in this
phase (1.75 building, 1.75 reviewing, 0.75 fixing, 1 merging). At one tick an
hour that is at least 5 hours per build, so B06–B22 need at least about 85
hours of the loop running [Certain — arithmetic on the measured averages].
On one reading per kind of tick, five-hour windows are not what limits it;
the hourly schedule is [Likely]. Weekly limits and the review and merge
costs are unmeasured, and B08, B09 and B20 wait on your review, so expect
weeks, not days [Guessing].

## 6. Three things you can check yourself

1. **That the move of `main` really is blocked, as §3 says** — open
   `https://github.com/vedantgautam1/chronos/compare/main...v2-build` in a
   browser. Near the top it should say **"Can't automatically merge."**
2. **That the loop really merged a build by itself** — open pull request
   **#71** ("B96: probe, one whole build, unattended, merge included"). The
   line near the bottom should say **vedant420420 merged commit `2aa9919`
   into `v2-build`**, and there should be no review from you on it.
3. **That `main`'s protection is on `main` by name** — on GitHub, Settings →
   Rules → Rulesets → **main**. Under "Target branches" it should list
   **`main`**, not "Default". Under the pull-request rule, "Require approval
   of the most recent reviewable push" should be ticked.

## 7. Decisions waiting for you

| | Decision | Options | Recommendation |
|---|---|---|---|
| 1 | **How `main` gets to move** (findings 1–3, master doc O-19) | **(a)** One small build run by you, before the move, that: lets a gate move through `plumbing` (each library already passed your review on its own build); makes the loop read `main` from the cloud (fetch `main` in `/chronos-tick`, and a test that crosses that join); adds tests for the gate branch's limits; and, with "allow merge commits" switched on for `v2-build`, a `spec/` pull request that brings #16's specs over by a real merge of `main` (simulated in §3, finding 2: it passes today's guards). Then the move is clean. **(b)** By hand, once: take `guards` off `main`'s required checks for the move, give yourself a bypass on `v2-build` to settle the two-file conflict, then put both back. It moves `main`, but phase 1 still would not start, because finding 3 remains. **(c)** Leave `main` at G0: phase 1 cannot start, because B06 needs G1 on `main` | **(a).** Everything in it touches files you own, so it is yours to run, like B01–B05B. It also clears the same trap for G2 to G5 |
| 2 | **Lock O-17:** one GitHub account for builder and reviewer, separate sessions, the gate audit as the check | lock it as V2-D52 · or choose a reviewer identity now (a second subscription) | **Lock it.** This audit found no self-review in 10 builds. Cost: "a build can't approve itself" stays a guard rail between gates |
| 3 | **Lock O-18:** log the Mac's Claude Code in as the automation | lock it as V2-D53 and do it before the first Mac-run build (B26) · or accept in writing that Mac-run builds are guard rails only | **Lock it,** and do it before phase 2 |
| 4 | **P-20 and P-24:** a second-family reviewer ($20/month); a cheap builder (DeepSeek) | P-20: start now / not now · P-24: adopt / close | **P-20: not now** (your own reason on 27 Nov); revisit at G2. **P-24: close.** Its two builds each needed two Opus rounds and saved nothing measurable, and the loop has no DeepSeek path. P-23 (cheap chores): park until after G2 |
| 5 | **Self-switch-off, and who writes `halted`** (O-20) | add both to the fix build in decision 1 · keep yourself as the off switch | **Add them.** Each idle hour costs about 3% of a window, and every wait on you is idle hours |
| 6 | **Re-sizing** (O-21) | keep the line caps as halts · make a line-cap overrun a recorded deviation while ticks hold | **Recorded deviation;** plan 2 review rounds per build; re-check at G2 |
| 7 | **Claude Pro or Max** | decide now · after B06–B08 | **After B06–B08**, as you already chose on 30 Nov: review and merge ticks are measured there, and there is no full answer before that |

Smaller things, no decision needed now: the settings only your screen shows
(O-23 — the classic token, deploy keys, the bypass list, workflow token
permissions, the Claude app's pending permission request); the two known
gaps in the loop's own checks (O-22); O-15 (fingerprint of a number versus
its text) is due before B09; P-22 is due before B43; the stale comment at the
top of `LADDER.yaml`; and the leftover `lock/*` branches, which a Mac session
can delete.

## 8. Master-document changes this gate makes

| Section | Change |
|---|---|
| "Last updated" | 1 Dec 2026, gate G1 write-up: what was audited, what broke, what changed |
| §1 | "Where we are today" rewritten for 1 Dec: the workshop is built; the loop merged a build by itself; G1's write-up is ready but `main` cannot move yet (O-19); no trading code yet; v1 frozen and passing. Next step: approve G1, the fix, the move, then B06–B22. The count is 57 builds, 6 gates |
| §2a | "Build blueprint + build loop": approved at G0; built; run unattended once; audited at G1, with the blocked move and the measured tick costs. New row **"Guards and GitHub's rules"**: built; tripwires; walls against the automation, not against a session acting as you. "v2 code skeleton": **skeleton built**; statistics not started |
| §10 | **No new decision.** V2-D51, the only one locked in the phase, is already there. If you say "lock O-17 and O-18", the next session writes them as **V2-D52** (one account, separate sessions, the gate audit as the check; revisit when a second subscription is affordable) and **V2-D53** (the Mac's Claude Code acts as the automation; done before any Mac-run build). The open-question counter is corrected from O-17 to **O-24** |
| §12 | O-16 marked resolved. P-20, P-23 and P-24 carry G1's measurements and recommendations. **P-22** brought over from `main`, word for word. New: **O-19** (the gate path), **O-20** (switch-off and `halted`), **O-21** (line caps vs ticks), **O-22** (the loop's own check gaps), **O-23** (settings only your screen shows) |

Also in this pull request, from the build reports' "For the gate" sections
and this audit:

- `BUILD_NOTES.md`: 14 traps from phase 0;
- `COMPONENTS.md`: v2's libraries and their versions and licences;
- `CODEBASE.md`: the new `v2/`, `.claude/` and workflow files;
- `CHANGELOG.md`: this gate's entry, plus `main`'s 17 Nov entry brought over;
- `LEDGER.md`: B03's halt corrected, and the first re-sizing row.

## What this audit did not cover

- **The session pages themselves.** Separation is checked against the
  session links on commits. They are written by Claude Code, not by the
  builds' reports, but a session could in principle write a false one.
  B01's and B01A's builder left none.
- **The refusal texts of A1–A9.** GitHub keeps no record of a refused merge,
  so they rest on B05's capture. I checked what GitHub does keep: closed,
  never merged, approval dismissed.
- **The lock races against GitHub** were not re-run (they write branches
  there). The suite's local races pass, and this audit itself runs under
  the loop's lock.
- **Tick costs, the $20 credit cap, the scheduled task's settings and the
  O-23 settings**: only your screens show them.
- **The move pull request does not exist yet.** Findings 1 and 2 come from
  running GitHub's own scripts on the same commits locally, not from GitHub.
- **The sabotage run** used 40 hand-picked changes, not B22's systematic
  tool. Prose instructions, workflow files and GitHub's wiring were out of
  its reach.
- **The reviews were checked for existence, verdict, commit and session**,
  and their findings were checked against the ledger's summaries. Not every
  finding in the 15 review files was re-litigated.
- **The Postgres test was not run here** (this workspace's database wants a
  password); it is green on GitHub.

## How to approve

Two pull requests, in this order: **the write-up** (this report plus the
master-document changes — this is the one to read), then **the move of
`main`**. **This time the move will not go green until decision 1 is
done**; the write-up can be approved now. Approving has to come from your own
GitHub account. Anything pushed to either pull request after you approve
throws the approval away and asks again; that is deliberate.

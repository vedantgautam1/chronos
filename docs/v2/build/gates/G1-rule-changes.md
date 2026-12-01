# G1 — every rule file that changed in phase 0, with its diff

*Appendix to `G1-report.md` §3. Written by the G1 auditor on 1 Dec 2026 UTC from `git` and the GitHub API; nothing here is taken from a build's own report. "Rule file" means the files `BLUEPRINT.md` 2.5 and the auditor's instructions name: the guards, the workflows, `CLAUDE.md`, `.claude/`, the specs, the ladder, the blueprint, the cards, the handbook, the templates, the library list, the protected values, and the master document.*

**Range.** From gate G0's approval on `main` (`b20c69e`, 17 Nov 04:42 UTC) to the tip of `v2-build` when this audit started (`da1bb56`, 1 Dec 00:35 UTC). Changes that reached `main` but not `v2-build` are listed separately in part D.

**Who approved them.** Every pull request in the range that touched a founder-owned file was merged by the founder (#17–#38, before GitHub's rules existed) or carries the founder's own approval on GitHub (#57, #58, #59, #60, #62, #63, #64, #68, #70, #72, from B05 on, when the rules began to enforce it). The seven pull requests merged without his approval (#39, #56, #61, #65, #69, #71, #73) touched only paths `CODEOWNERS` leaves to builds: the ledger, status files, reports, reviews, the changelog and `scratch/` [Certain — run: `gh api …/pulls/N/files` and `…/reviews` for each].

---

## A. Rule files created in the phase (new; read them whole on GitHub)

| File | Lines | Created by | Changed later by |
|---|---|---|---|
| `.claude/agents/chronos-auditor.md` | 90 | #34 | — |
| `.claude/agents/chronos-builder-opus.md` | 108 | #34 | — |
| `.claude/agents/chronos-builder-sonnet.md` | 108 | #34 | — |
| `.claude/agents/chronos-reviewer.md` | 125 | #34 | — |
| `.claude/skills/chronos-halt/SKILL.md` | 54 | #34 | — |
| `.claude/skills/chronos-resume/SKILL.md` | 51 | #34 | — |
| `.claude/skills/chronos-status/SKILL.md` | 47 | #34 | — |
| `.claude/skills/chronos-tick/SKILL.md` | 121 | #34 | — |
| `.claude/skills/chronos-tick/loop_cli.py` | 444 | #34 | #59 |
| `.github/CODEOWNERS` | 61 | #23 | — |
| `.github/workflows/v2-guards.yml` | 141 | #23 | — |
| `.github/workflows/v2.yml` | 73 | #18 | — |
| `docs/v2/build/specs/B01A-canonical-keys.md` | 147 | #19 | — |
| `docs/v2/build/specs/B05A-lock-from-cloud.md` | 153 | #57 | #60 |
| `docs/v2/build/specs/B05B-unattended-probes.md` | 80 | #57 | — |
| `docs/v2/build/templates/gate-report.md` | 138 | #34 | — |
| `docs/v2/build/templates/report.md` | 176 | #34 | — |
| `docs/v2/build/templates/review.md` | 158 | #34 | #36 |
| `v2/config/protected/validation.yaml` | 41 | #23 | — |
| `v2/pyproject.toml` | 28 | #18 | — |
| `v2/tools/guards/checks.py` | 881 | #23 | — |
| `v2/tools/guards/codeowners.py` | 88 | #23 | — |
| `v2/tools/guards/earlier_tests.py` | 276 | #23 | — |
| `v2/tools/guards/gitrepo.py` | 373 | #23 | — |
| `v2/tools/guards/protected_values.py` | 92 | #23 | — |
| `v2/tools/guards/run_all.py` | 216 | #23 | — |
| `v2/tools/guards/run_guards.sh` | 74 | #23 | — |
| `v2/tools/loop/facts.py` | 525 | #32 | #59 |
| `v2/tools/loop/ladder.py` | 167 | #32 | — |
| `v2/tools/loop/lock.py` | 474 | #32 | #59 |
| `v2/tools/loop/next_action.py` | 351 | #32 | — |
| `v2/tools/loop/prove_lock_by_push.py` | 206 | #59 | — |
| `v2/tools/loop/prove_lock_on_github.py` | 308 | #32 | — |
| `v2/tools/loop/status_report.py` | 112 | #32 | — |
| `v2/uv.lock` | 285 | #18 | — |

The protected values file (`v2/config/protected/validation.yaml`, 41 lines) is quoted in full in the report's §4, value by value against the master document's §10.

## B. Rule files that existed at G0 and were changed, with the full diff

### `CLAUDE.md` — changed by #34 

```diff
@@ -43,6 +43,21 @@ Builds follow `docs/v2/build/`: the build's spec (`specs/Bnn-*.md`) and the rule
 - Builder and reviewer are different sessions. The session that wrote the code doesn't review it.
 - Never create a `CLAUDE.md`, `AGENTS.md` or `.claude` folder below the repository root.
 
+### The commands, and who runs the work (built in B04)
+
+Four commands, all prefixed `chronos-`. **`/status` and `/resume` are built-in Claude Code commands and a skill cannot take a name a built-in already uses**, so every Chronos command carries the prefix — one rule to remember, and it stays safe if a later version adds a built-in `/tick` or `/halt`. Typing `/chronos-` filters the menu to exactly these four.
+
+| Command | What it does |
+|---|---|
+| `/chronos-tick` | One action, then stop: fetch, ask `v2/tools/loop/next_action.py` what is next, refuse if this session is on the wrong model, take the lock, dispatch the named agent, release the lock, print the status report. It never chooses the action itself and **never merges into `main`**. |
+| `/chronos-status` | Where things stand, in three plain sentences. Reads only. |
+| `/chronos-halt` | Opens a `chronos-halt` issue: every session, scheduled or by hand, then refuses to act. |
+| `/chronos-resume` | Turns the loop back on — and **never closes a `chronos-halt` issue**. Only the founder's own account lifts a stop. |
+
+The commands are `.claude/skills/chronos-*/SKILL.md`, over one shared helper, `.claude/skills/chronos-tick/loop_cli.py`. **The agents are defined in `.claude/agents/`**: `chronos-builder-opus.md` and `chronos-builder-sonnet.md` (same body, different `model`), `chronos-reviewer.md` and `chronos-auditor.md`, both Opus. Each pins its own `model` — never `fable`, never `inherit`, never omitted — so the model an action runs on comes from the agent definition rather than from whatever the calling session happens to be. Dispatch is a Task-tool call with `subagent_type`; running `claude <agent-name>` in a shell does not work.
+
+Templates for the documents each role writes are in `docs/v2/build/templates/`.
+
 ## At the end of every session
 
 *(Sessions outside the build loop: planning, research, content analysis, gate write-ups.)* In the same commit as the work:
```

### `docs/v2/build/specs/README.md` — changed by #17 #21 #22 #24 #25 #36 

```diff
@@ -4,6 +4,10 @@ One file per build. A build session reads: `CLAUDE.md` (automatic), the master d
 
 *Revised 16 Nov after three red-team passes (`gates/G0-redteam.md`): roles are separated by what each may write, the checking code and the spec are read from the base branch, builds no longer touch the master doc, and this file says which protections are tripwires.*
 
+*Revised 18 Nov after B01/B01A took three review rounds for one real defect (**V2-D51**, locked 19 Nov): findings now carry a severity, only a blocking finding produces `CHANGES`, and the reviewer attaches the patch and corrects the record itself. See reviewer rules 6–7 and "Severity".*
+
+*Revised 20 Nov, the founder's choice on `B04-r1` finding 10, after the same trap caught reviewers on B02, B03 and B04 round 1: reviewer rule 5 now says plainly that "the code commit reviewed" is the last **builder** commit, whatever it touched, which is what B02's `roles` guard enforces; and builder rule 7 now says to end a build on the commit that carries the code, so the two readings name one commit. The guard is unchanged — it is the safer behaviour and was not loosened.*
+
 ## The header
 
 ```yaml
@@ -27,7 +31,7 @@ Every commit on a build branch ends with a trailer, `Chronos-Role: builder` or `
 | Role | May change | May set the status to |
 |---|---|---|
 | **Builder** | the spec's `touches` · `docs/v2/build/reports/<id>.md` · one new section at the top of `docs/v2/CHANGELOG.md` · `docs/v2/build/status/<id>.json` | `building`, `needs_review`, `halted` |
-| **Reviewer** | `docs/v2/build/reviews/<id>-r<n>.md` · `docs/v2/build/status/<id>.json` · `docs/v2/build/LEDGER.md` | `changes_requested`, `passed`, `merged`, `halted` |
+| **Reviewer** | `docs/v2/build/reviews/<id>-r<n>.md` · `docs/v2/build/status/<id>.json` · `docs/v2/build/LEDGER.md` · and, as record corrections for non-blocking findings only (rule 7): `docs/v2/build/reports/<id>.md` · the build's own section of `docs/v2/CHANGELOG.md` | `changes_requested`, `passed`, `merged`, `halted` |
 
 Nobody on a build branch may change: the master doc, a spec, the ladder, the blueprint, the cards or `gates/`, **whatever a spec lists**. And unless the build's own spec lists the path in `touches` (only the founder builds B01, B02 and B04, the two that add libraries, B08 and B09, and B20 do): `CLAUDE.md`, `.claude/`, `.github/`, `v2/tools/guards/`, `v2/config/protected/`, `v2/pyproject.toml`, `CODEOWNERS`, the touchstones folder. Those are founder-owned: from B05 a pull request touching one can't merge without the founder's review. Nobody, ever, creates a `CLAUDE.md`, `AGENTS.md` or `.claude` folder below the repository root.
 
@@ -43,7 +47,7 @@ Nobody on a build branch may change: the master doc, a spec, the ladder, the blu
 4. **Stay inside `touches`.** Needing another file means the spec is wrong: halt.
 5. **Never:** edit anything under `src/`, `tests/`, the root `pyproject.toml` or `uv.lock` (v1 is frozen) · change, rename or delete any test file that already exists on `v2-build` (new tests go in new files; the header's `may_modify_tests` is the only exception) · skip, deselect or xfail a test · define a pytest hook (`pytest_*`) or add a pytest option · patch or replace, from a test file or a conftest, anything in a module an earlier build delivered · create a `CLAUDE.md`, `AGENTS.md` or `.claude` folder · loosen a tolerance or a threshold · choose or change a seed after seeing a result · add a dependency the spec doesn't list · import `chronos` (v1) from v2 code · write a review file · merge anything.
 6. **Conventions** (CLAUDE.md): tz-aware UTC everywhere; half-open `[start, end)` ranges with full timestamps, never bare dates; Decimal for money, float64 for series maths; every money amount is configuration; run with `TZ=UTC`.
-7. **Finish.** All of these pass locally from `v2/`: `TZ=UTC uv run pytest -q`, `uv run ruff check .`, `uv run python tools/guards/run_all.py`. Then write `reports/<id>.md` from the template, add the CHANGELOG section, set the status to `needs_review`, mark the pull request ready.
+7. **Finish.** All of these pass locally from `v2/`: `TZ=UTC uv run pytest -q`, `uv run ruff check .`, `uv run python tools/guards/run_all.py`. Then write `reports/<id>.md` from the template, add the CHANGELOG section, set the status to `needs_review`, mark the pull request ready. **End the build on the commit that carries the code:** put the report, the CHANGELOG section and the status file in the same commit as your last code change, rather than adding a documentation-only commit after it. Then "the last builder commit" and "the last commit that changed code" are one commit, and reviewer rule 5's field cannot be filled wrongly. A trailing documentation commit is what created that trap three times (B04 round 2 ended this way on purpose, and `status/<id>.json`'s `head` field then cannot name the commit containing it — leave it `null` and say so in the report; nothing in the loop reads it).
 8. **The report is for a non-technical reader first.** First paragraph: what now exists that didn't before, in plain words. Then: red-then-green evidence; every deviation from the spec (there should be none); "For the gate" (status-board changes, new traps, adopted libraries, open questions); the actuals (ticks used, lines of code and tests, wall-clock time).
 9. **Halt, don't improvise,** when: the spec is ambiguous or wrong · two reasonable designs would give different results · a known answer can't be reproduced · the size budget won't hold · anything conflicts with the master doc · a protected value would have to change. Halting = set the status to `halted` with a one-paragraph reason and the options you see, push, stop.
 
@@ -55,9 +59,19 @@ The reviewer is a different session from the builder, on Opus, and has not seen
 2. Read the diff against the spec **as it is on `v2-build`**, step by step. Every "Deliver" item exists; every "Known answers" item is a test that asserts exactly the stated value and tolerance; nothing outside `touches` changed.
 3. **Break one thing on purpose.** Pick the function the build is about, change one operator or constant locally, and confirm a test goes red. Revert. If nothing goes red, the build fails review.
 4. Check the hard rules (CLAUDE.md 1–10) and the standing rules above. Look specifically for: anything in the diff that changes how tests run or what they import (a new `conftest.py`, an autouse fixture, a test that assigns into another module, source code that behaves differently under test); a tolerance wider than the spec's; a seed not in the spec; a test that asserts something weaker than the spec; a skipped, deselected or xfail test; look-ahead; a bare date used as a range end; a local-time read.
-5. Write `reviews/<id>-r<round>.md`: the code commit reviewed (its hash), verdict `PASS` or `CHANGES`, findings as a numbered list (each with file, line, what is wrong, what the spec says), and what you broke in step 3 and which test caught it.
-6. `PASS` → set the status to `passed`. When the automatic checks are green on that commit: add one last commit that writes the ledger row and sets the status to `merged`, wait for green again, then squash-merge into `v2-build`. (If a session dies between that commit and the merge, the next tick sees `merged` on an unmerged branch and finishes the merge.) **If the pull request touches founder-owned files, stop after that last commit:** GitHub won't merge it without the founder's review, and anything pushed after he approves cancels his approval. The loop lists it as waiting on him and merges it, without pushing, once he has approved. `CHANGES` → set `changes_requested`. A second `CHANGES` on the same build → `halted`.
-7. The reviewer never edits code or tests, even for a one-character fix.
+5. Write `reviews/<id>-r<round>.md`: the code commit reviewed (its hash), verdict `PASS` or `CHANGES`, findings as a numbered list (each with file, line, what is wrong, what the spec says), and what you broke in step 3 and which test caught it. **"The code commit reviewed" means the last commit carrying `Chronos-Role: builder`, whatever that commit touched** — that is what B02's `roles` guard compares against before it accepts a `passed` or `merged` status, and filling the field with the last commit that changed *code* turns the guards red. It has caught reviewers on B02, B03 and B04 round 1 (`reviews/B04-r1.md` finding 10; the founder chose this wording on 20 Nov). Record the last commit that changed code or tests as a second field, as `templates/review.md` asks, and say whether code and tests are identical at both.
+6. `PASS` → set the status to `passed`. **Builds B01–B05: stop here; the founder merges** (until B05 nothing on GitHub stops a wrong merge, so he is the check; HANDBOOK §1A). **Then somebody records the merge,** because "done" means `status/<id>.json` with state `merged` on `v2-build` (B03's rule) and nothing here used to assign that write for B01–B05 — which is why B01A and B02 both sat merged-in-fact and `passed`-on-paper. The reviewer does it if still in session when the founder merges; otherwise the next session of any kind does, as a `doc/…` pull request that sets the state to `merged` and fills the build's "Merged (UTC)" cell in `LEDGER.md`. It is a `doc/…` branch because the build branch is gone by then. From B06: when the automatic checks are green on that commit: add one last commit that writes the ledger row and sets the status to `merged`, wait for green again, then squash-merge into `v2-build`. (If a session dies between that commit and the merge, the next tick sees `merged` on an unmerged branch and finishes the merge.) **If the pull request touches founder-owned files, stop after that last commit:** GitHub won't merge it without the founder's review, and anything pushed after he approves cancels his approval. The loop lists it as waiting on him and merges it, without pushing, once he has approved. `CHANGES` → set `changes_requested`. A second `CHANGES` on the same build → `halted`. **Only a blocking finding can produce `CHANGES`** (see "Severity" below), so only blocking findings count toward that second-round halt.
+7. The reviewer never edits code or tests, even for a one-character fix. Two things it **does** do instead: for every blocking finding it writes the **exact patch** into the review — the file, the line, the text as it is and the text it should be — so the builder round is mechanical rather than a re-diagnosis; and it **corrects the record itself** for non-blocking findings, which means it may edit `docs/v2/build/reports/<id>.md` and the build's `docs/v2/CHANGELOG.md` section where they are inaccurate. Every such correction is marked in place, says what the text previously said and why it was wrong, and is listed in the review under a "Role deviation" heading so the gate audit finds a reason rather than an anomaly. Code and tests remain untouchable: a reviewer that edits them is reviewing its own work.
+
+### Severity: what blocks and what doesn't
+
+Each finding is **blocking** or **non-blocking**, and the review says which.
+
+**Blocking** — the code or the tests are wrong: a "Deliver" item missing or wrong; a "Known answers" item with no test, or a test asserting less than the spec states (a bare `pytest.raises` where the spec names the message, a widened tolerance, a seed not in the spec); a test weakened between red and green; a skipped, deselected or xfail test; a change outside `touches`; a protected value, threshold or limit changed; look-ahead, a bare date as a range end, a local-time read; anything that changes how tests run or what they import. These produce `CHANGES`, with the patch attached per rule 7.
+
+**Non-blocking** — the code is right and the record or the polish is not: the report or CHANGELOG inaccurate, incomplete or self-contradictory; a cosmetic code change that is provably behaviour-preserving (say so and show the evidence); a test that could be tighter but is not wrong; a weakness in the **spec** rather than the build; anything for the gate. The reviewer records these, fixes what falls inside rule 7, and **still passes the build**. Paperwork never costs a build round.
+
+**One exception, and it is deliberate: a false statement in the record is blocking.** A report or changelog that asserts a founder decision, an approval, a review or a measurement that did not happen is blocking however small it looks, because the gate audit and `LEDGER.md` are built on these documents and the role checks cannot catch a session that labels its own work falsely. Inaccurate is non-blocking; untrue is not.
 
 **What the role checks can and can't do.** They reject: a commit with no role trailer; a builder commit that writes a review file or sets `passed`/`merged`; a reviewer commit that touches code; a `passed` or `merged` status with no review file naming the current code commit. A trailer is a label a session puts on its own commit, and builder and reviewer act with the same GitHub account, so these checks catch a session doing the wrong role's work by mistake. They can't catch a session that labels its commits falsely. The separation between builder and reviewer comes from the loop starting a fresh session for each action; the gate audit checks it afterwards against the session records; and it becomes a wall only if the founder gives the reviewer its own identity (BLUEPRINT 2.5; a decision at G1).
 
```

### `docs/v2/build/specs/B02-guards.md` — changed by #24 

```diff
@@ -51,7 +51,7 @@ So the guards run on the ordinary `pull_request` event. The consequence, stated
      - `v2-build` into `main` → **gate move** (requires `docs/v2/build/gates/G<n>-report.md` for the next gate in the diff).
      - Anything else → fail. Only branches in this repository count; a pull request from a fork always fails.
    - `scope` (build branches): every changed path is allowed for the role of the commit that changed it (`specs/README.md` table), with `touches` read from the spec **at the base commit**.
-   - `roles`: every commit carries a `Chronos-Role` trailer; builder commits don't touch `reviews/` or `LEDGER.md` and don't set status `passed`/`merged`/`changes_requested`; reviewer commits touch nothing but `reviews/`, `status/`, `LEDGER.md`; status `passed` or `merged` requires a review file with verdict `PASS` whose "code commit reviewed" equals the last builder commit. **A trailer is a label a session puts on its own commit. This guard catches a session doing the wrong role's work by mistake; it can't catch one that labels its commits falsely.**
+   - `roles`: every commit carries a `Chronos-Role` trailer; builder commits don't touch `reviews/` or `LEDGER.md` and don't set status `passed`/`merged`/`changes_requested`; reviewer commits touch nothing but `reviews/`, `status/`, `LEDGER.md`, `reports/<id>.md` and the build's own section of `docs/v2/CHANGELOG.md` (the last two are the record corrections V2-D51 gives the reviewer; the guard checks the path set only — the rule that each correction is marked in place and disclosed under "Role deviation" is `specs/README.md` reviewer rule 7, and the gate audit checks it); status `passed` or `merged` requires a review file with verdict `PASS` whose "code commit reviewed" equals the last builder commit. **A trailer is a label a session puts on its own commit. This guard catches a session doing the wrong role's work by mistake; it can't catch one that labels its commits falsely.**
    - `frozen_files`: no file that exists at the base commit under `v2/tests/`, `v2/tools/v1_oracle/` or `v2/migrations/` may be changed, renamed or deleted, unless the base spec lists it in `may_modify_tests`. New files may be added. This is a comparison of file lists and contents; it is what stops a later build from quietly weakening an earlier build's assertion or emptying an earlier build's oracle script (several builds share those folders, so `scope` alone doesn't).
    - `plumbing` (text scans of the pull request's files, never importing them; each is a tripwire with known ways around it, listed in "What these guards don't stop"):
      - no file named `CLAUDE.md`, `CLAUDE.local.md` or `AGENTS.md`, and no `.claude` folder, anywhere except the repository root (an instruction file placed in a source folder would be read by later sessions working there);
```

### `docs/v2/build/specs/B03-loop-core.md` — changed by #25 

```diff
@@ -47,11 +47,12 @@ This replaces the founder as the message bus. The important design choice: **an
 7. `v2/tests/tools/loop/fixtures/ladder_a.yaml` (a frozen copy of today's `LADDER.yaml`) and `ladder_b.yaml` (the same, with B23 and B24 given spec paths). **The decision table runs on these copies, not on the live ladder**, so a later, routine change to the real ladder can't turn this build's tests red.
 
 ## Steps
-0. **B02's proofs on GitHub** (they need B02's guard code on the base branch, which is true only now). Four scratch pull requests into `v2-build`, each from a branch named `claude/b04` cut fresh from `v2-build` (B04's spec is on the base branch and B04 hasn't started, so `scope` has something real to read), each closed without merging and its branch deleted, URLs in this build's report:
+0. **B02's proofs on GitHub** (they need B02's guard code on the base branch, which is true only now). **Five** scratch pull requests into `v2-build`, each from a branch named `claude/b04` cut fresh from `v2-build` (B04's spec is on the base branch and B04 hasn't started, so `scope` has something real to read), each closed without merging and its branch deleted, URLs in this build's report:
    (a) edits `src/chronos/__init__.py` → **guards** red, naming `v1_frozen`;
    (b) edits B04's spec to add `v2/src/chronos2/core/x.py` to `touches`, then adds that file → **guards** red, naming `scope` (and `protected`, for the spec);
    (c) adds `v2/conftest.py` whose hook drops one B01 test → **guards** red naming `scope`, **and earlier-tests** green with the same number of tests run as on `v2-build` (the dropped test still ran);
-   (d) loosens one assertion in an existing B01 test file → **guards** red, naming `frozen_files`.
+   (d) loosens one assertion in an existing B01 test file → **guards** red, naming `frozen_files`;
+   (e) changes `v2/src/chronos2/core/` so that one existing B01 test fails against it — the **package**, not the test, since an existing test file is frozen → **earlier-tests** red: the job's conclusion is `failure`, and its log names the failing test. (`guards` goes red too, on `scope`; that is not what this proof is for.) **This is the one proof that exercises the second job end to end.** B02's `earlier-tests` job carries the same `pipefail` patch as `guards` and its runner is proven to exit non-zero in a temp repository, but on GitHub it has only ever been green, so its red path is inferred rather than observed — review `B02-r2.md` finding 9, and **O-19**: a CI gate is not reviewed until it has been seen red on GitHub. Breaking an earlier test from the test file would mean editing a frozen file, which is why this breaks the package instead.
    In each, the **guards** job log shows the guard code came from the base-commit checkout, with no bootstrap notice.
 1. Commit the decision table below as a parametrised test (red).
 2. `ladder.py` + its validation tests.
@@ -124,7 +125,7 @@ Also:
 Agents, skills, the `/tick` command (B04) · scheduling (B05).
 
 ## Halt if
-- Any of step 0's four proofs isn't red (or, for (c), green) for the reason stated: then B02's guards don't do what B02's tests said, and that is fixed before anything else is built.
+- Any of step 0's five proofs isn't red (or, for (c), green) for the reason stated: then B02's guards don't do what B02's tests said, and that is fixed before anything else is built. For (e) specifically, a **green** `earlier-tests` job on a package change that fails an earlier test means the second job's red path does not work on GitHub, which is the same class of defect as review `B02-r1.md` finding 1 — halt and say so.
 - Step 4's proof on GitHub shows two winners in either race, or GitHub accepts a non-fast-forward update with `force: false`. Then the lock design is wrong; propose the alternative (for example, a lock held as an issue assigned through the API) and stop.
 
 ## For the gate
```

### `docs/v2/build/LADDER.yaml` — changed by #19 #57 

```diff
@@ -41,11 +41,14 @@ ladder:
 
   # ---------- Phase 0 · the workshop ----------
   - {id: B01, title: "v2 project scaffold, core helpers, automatic tests", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [G0], spec: specs/B01-scaffold.md}
-  - {id: B02, title: "The guards: tripwire checks on every pull request, protected values, code owners", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B01], spec: specs/B02-guards.md}
+  - {id: B01A, title: "canonical.py: dict keys validated like values; the fingerprint made deterministic", phase: 0, size: S, model: opus, who: founder, ticks: 2, needs: [B01], spec: specs/B01A-canonical-keys.md}
+  - {id: B02, title: "The guards: tripwire checks on every pull request, protected values, code owners", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B01A], spec: specs/B02-guards.md}
   - {id: B03, title: "The loop's decision core: ladder reader, next action, locks", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B02], spec: specs/B03-loop-core.md}
   - {id: B04, title: "The loop's hands: agent definitions, commands, templates", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B03], spec: specs/B04-loop-agents.md}
   - {id: B05, title: "The automation's own GitHub identity, GitHub rules, attack tests, first unattended run", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B04], spec: specs/B05-first-unattended-run.md}
-  - {id: G1,  gate: true, title: "The loop is proven", phase: 0, needs: [B05]}
+  - {id: B05A, title: "The lock, made to work from the cloud: taken and released by git push, every refusal reported", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B05], spec: specs/B05A-lock-from-cloud.md}
+  - {id: B05B, title: "The first unattended runs: B05's probes and the measured cost of a tick", phase: 0, size: M, model: opus, who: founder, ticks: 3, needs: [B05A], spec: specs/B05B-unattended-probes.md}
+  - {id: G1,  gate: true, title: "The loop is proven", phase: 0, needs: [B05, B05A, B05B]}
 
   # ---------- Phase 1 · foundations (master doc §9 step 2) ----------
   - {id: B06, title: "Statistics I: the ported core, its known-answer tests, the v1 oracle", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [G1], spec: specs/B06-stats-core.md}
```

### `docs/v2/build/BLUEPRINT.md` — changed by #17 #19 #24 #57 

```diff
@@ -304,7 +304,7 @@ flowchart TD
 | Role | Who | May write | May never do |
 |---|---|---|---|
 | **Builder** | A fresh AI session, model named in the spec | The files its spec lists; its report; its own status (`building`, `needs_review`, `halted`) | Edit v1. Touch earlier tests. Write a review. Set a build to passed or merged. Merge anything |
-| **Reviewer** | A different fresh session that has never seen the builder's reasoning. Always Opus | The review file; the status (`passed`, `changes_requested`, `merged`); the ledger row. Merges a passing build into the build branch | Change code or tests, even one character |
+| **Reviewer** | A different fresh session that has never seen the builder's reasoning. Always Opus | The review file; the status (`passed`, `changes_requested`, `merged`); the ledger row; and, for non-blocking findings only, corrections to the build's report and CHANGELOG section, marked in place and disclosed in the review (V2-D51). Merges a passing build into the build branch | Change code or tests, even one character |
 | **Checks (CI)** | GitHub, automatic, on every pull request | Decide pass or fail with no opinion involved | — |
 | **Founder** | You | Approve gates. Decide forks and protected changes. Approve any change to the rules themselves. Clear halts. Take over any build by hand | — (you can do anything; the system never *requires* more than this) |
 | **Auditor** (gates only) | A session that saw neither the building nor the reviewing | The gate report and the master-doc updates, in a pull request you approve | Change code |
@@ -427,17 +427,20 @@ These numbers are my estimates of what fits in one unhurried session with room t
 
 Honest count as planned: **54 builds and 6 gates to the end of the acceptance test** (master doc §9 steps 2–5). The first draft said 49; the red team found two builds too big to be one session (now split into four), and three jobs the plan needed but had no build for (file loaders, the sabotage tool, loading the full Kraken history). Of the 54, 22 are fully specified today; the rest have cards (`BUILD_CARDS.md`) and get full specs when their phase opens, because the engine spike can still change what they should say. Expect the count to move again at G1 and G2: that is the ledger doing its job, not the plan failing.
 
-### 2.8 Which model does what — decided by the spec, not by you
+### 2.8 Which model does what (revised 17 Nov: cheaper models allowed)
+
+The founder's instruction of 17 Nov: use cheaper models wherever they save money or allowance; the privacy of the code is not a concern. Proposal P-24 turns that into this routing. It is a proposal until the founder accepts it, and its saving is measured on build 1 before it becomes the default.
 
 | Work | Model | Why |
 |---|---|---|
-| Reviews, gate audits | **Opus**, always | The check must be at least as strong as the work |
-| Any build that touches code or tests under `v2/` | **Opus** | It affects results |
-| Docs-only or CI-wiring builds, report formatting | **Sonnet** | No effect on results; the reviewer is still Opus |
-| Planning, architecture, spec writing, red-teaming a plan | **Fable while the plan allowance lasts, else Opus** | Highest-stakes thinking; rare |
-| Anything in the loop | **Never Fable, never a local or third-party model** | On the Pro plan Fable is billed separately as usage credits [Certain — Anthropic support article, read 16 Nov]; an unattended loop must not be able to spend money |
+| Writing a build (code and tests) | **DeepSeek V4 Pro** via Claude Code, by default | A small fraction of Opus's price and none of the Pro allowance [Likely]. Tests and known answers judge the code, whoever wrote it |
+| A build that failed review twice | **Opus** | Escalation: don't spend a third round on the weaker model |
+| Reviews | **Opus**, always | The check must be at least as strong as the work. A reviewer from another model family than the builder also catches different mistakes |
+| Gate audits, specs, red-teams, planning | **Opus** (Fable if on Max) | Highest-stakes thinking; rare |
+| Chores: summaries, doc drafts, data-file checks | DeepSeek Flash, or free tiers through FreeLLMAPI | Cheapest; nothing here reaches code or a verdict |
+| Anything unattended that can spend money | A prepaid balance at the provider, capped | An unattended job must not be able to overspend |
 
-Every spec carries a `model:` line. The loop obeys it. When you run a build by hand, `/tick` first says "this build wants Opus; you are on X" and stops until it matches. You never have to judge it.
+**What doesn't change:** hard rule 1 (no AI of any make sizes positions, places orders or decides a validation verdict); a builder never reviews its own build; `main` moves only at gates.
 
 ### 2.9 Money
 
@@ -543,13 +546,16 @@ Nothing third-party enters the code base until the build named here, and never w
 |---|---|---|---|---|---|
 | **G0** | **This blueprint approved** | — | — | gate | — |
 | B01 | v2 project scaffold, core helpers, automatic tests | M | Opus | you+ (by hand: no loop yet) | G0 |
-| B02 | The guards: tripwire checks on every pull request, protected values, code owners | M | Opus | you+ (by hand) | B01 |
+| B01A | canonical.py: dict keys validated like values; the fingerprint made deterministic | S | Opus | you+ (by hand) | B01 |
+| B02 | The guards: tripwire checks on every pull request, protected values, code owners | M | Opus | you+ (by hand) | B01A |
 | B03 | The loop's decision core: ladder reader, next action, locks | M | Opus | you+ (by hand) | B02 |
 | B04 | The loop's hands: agent definitions, commands, templates | M | Opus | you+ (by hand) | B03 |
 | B05 | The automation's own GitHub identity, GitHub rules, attack tests, first unattended run | M | Opus | you+ (about 45 minutes of you) | B04 |
-| **G1** | **The loop is proven.** GitHub refuses what it should. Estimates re-sized from B01–B05. Plan and second-reviewer choice reviewed | — | Opus | gate | B05 |
+| B05A | The lock, made to work from the cloud: taken and released by git push, every refusal reported | M | Opus | you+ (by hand, in a cloud session) | B05 |
+| B05B | The first unattended runs: B05's probes and the measured cost of a tick | M | Opus | you+ (about 35 minutes of you) | B05A |
+| **G1** | **The loop is proven.** GitHub refuses what it should. Estimates re-sized from B01–B05B. Plan and second-reviewer choice reviewed | — | Opus | gate | B05B |
 
-B01–B05 are run by hand, with you present, because the loop and its walls don't exist until B05 has proved them.
+B01–B05B are run by hand, with you present, because the loop and its walls don't exist until B05 has proved them. B05A and B05B were added on 27 Nov: B05 proved the walls, but a cloud session could not take the lock, so the unattended run moved to B05B behind the lock fix in B05A.
 
 ### Phase 1 — Foundations (master doc §9 step 2)
 
```

### `docs/v2/build/HANDBOOK.md` — changed by #17 #34 #38 #62 

```diff
@@ -1,6 +1,6 @@
 # CHRONOS BUILD HANDBOOK — for the founder
 
-**Status: DRAFT v0.4, 16 Nov 2026 (UTC), revised after three red-team passes.** Sections marked *(planned)* describe commands that exist only after builds B04 and B05; those builds replace the wording with what really happens on screen.
+**Status: v0.6, 20 Nov 2026 (UTC). The plan was approved at gate G0 on 16 Nov.** Section **1A** is what you do *now*, for builds 1–5. **The four commands in §2 exist as of build B04** and §1–§3 describe what really happens on screen rather than what was planned; the scheduled task that runs them without you is build B05, so until that lands you type them yourself.
 
 You don't need to read code to run this. You need to know five things: where to look, how to start and stop the loop, what to do when it stops, how to approve a gate, and what to do when usage runs out.
 
@@ -32,13 +32,63 @@ Facts are tagged: [Certain] = verified · [Likely] · [Guessing]. Sources are at
 
 ---
 
+## 1A. Right now: running builds 1–5 by hand
+
+"B01" means build 1. Each build is one Claude Code chat's worth of work, with its own instruction file in `docs/v2/build/specs/`. Build 1 is the code skeleton.
+
+**Where to run it.** Two ways.
+- **On Opus (your Pro allowance):** Claude Code on the web or in the phone app, on the `chronos` repo. Runs in the cloud: start one before work, close your laptop, check at lunch [Likely].
+- **On DeepSeek (cheaper, proposal P-24; recommended to try on build 1):** Claude Code in the Mac's Terminal, pointed at DeepSeek. Doesn't touch your Claude allowance; costs cents to a few dollars per build [Guessing — build 1 measures it]. Setup below.
+
+Reviews are always on Opus, in a new chat on the web or app.
+
+**For each build (1, then 2, 3, 4, 5):**
+
+1. **Start it.** New chat, Opus, paste:
+   > Do build B01 from docs/v2/build/specs. Follow specs/README.md, builder rules.
+
+   Then leave it. It saves (commits and pushes) after every step.
+2. **If it gets cut off by the usage limit,** you don't have to do anything if the resume watcher is on (below). By hand, open a new chat and paste:
+   > Resume build B01 from the last commit on branch claude/b01. Follow specs/README.md, builder rules.
+3. **When it says it's finished,** open a **new** chat on Opus (never the chat that wrote the code) and paste:
+   > Review build B01 per specs/README.md, reviewer rules. Don't merge; tell me the verdict in plain words.
+4. **If the verdict is PASS:** on GitHub, open the pull request, read the first paragraph of the report, click **Merge**. For builds 1–5 you merge, not the reviewer: until build 5 nothing on GitHub stops a wrong merge, so you are the check.
+5. **If the verdict is CHANGES:** new chat, paste:
+   > Fix what the latest review of B01 found. Follow specs/README.md, builder rules.
+
+   Then review again (step 3). Two failed reviews in a row means the instructions are wrong: tell Claude "show me both reviews in plain words".
+
+Build 5 needs about 45 minutes of you clicking in GitHub and Claude settings; the build guides you.
+
+**Building on DeepSeek, step by step (Mac):**
+1. At platform.deepseek.com: sign up, add $10 of credit (prepaid, so it can't overspend), create an API key.
+2. One-time Mac setup with Claude's help (§5): the `chronos` repo in `~/chronos`, `uv`, the GitHub command-line tool signed in.
+3. In Terminal, **in a separate window you use only for this**, run (paste your key in place of `sk-…`):
+   ```
+   cd ~/chronos
+   ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic ANTHROPIC_AUTH_TOKEN=sk-… ANTHROPIC_MODEL='deepseek-v4-pro[1m]' claude
+   ```
+   These are DeepSeek's documented settings [Certain — DeepSeek's Claude Code guide]. Putting them on the one command line means only that window uses DeepSeek; **never** put them in `~/.zshrc`, or every Claude Code session becomes DeepSeek.
+4. Paste the same build prompt as above. When it's done, review on Opus in the cloud as usual.
+5. Write down what it cost (DeepSeek's usage page) and how many review rounds it needed. That's the number that decides P-24.
+
+**The resume watcher** (set up 17 Nov, **switched off**). A scheduled task, "Chronos resume watcher", that wakes every two hours in the cloud. If a build was cut off and nobody is working on it, it carries on from the last save. If a build is finished and has no review yet, it reviews it in a fresh session. It never merges builds 1–5, never touches `main`, and stops at once when there's nothing to do. **Switch it on when you start build 1** (Claude app → Scheduled tasks → Chronos resume watcher), and off when you're between builds: each wake-up uses a little of your allowance even when idle [Guessing on how much; build 5 measures it]. While your usage is used up, its wake-ups are refused; the first one after the reset picks the work up.
+
+**Your time, efficiently:**
+- Start a build first thing, or before bed. Check once. You don't need to watch.
+- One build per chat. Long chats get slow and forget.
+- Don't chat with Claude about other things on a day you want a build to finish: chats and builds share one allowance on Pro [Certain].
+- When a build halts with a question, answer in one sentence in a new chat ("For B03: take option b"). That is the whole job.
+
+---
+
 ## 1. Where to look
 
 | You want to know | Look at |
 |---|---|
-| What is it doing right now? | Type `/status` in any Claude session *(planned, B04)*. Three plain sentences |
+| What is it doing right now? | Type `/chronos-status` in any Claude Code session. Three plain sentences |
 | What got built? | GitHub → Pull requests → Closed. Each has a report whose first paragraph is written for you |
-| Is it waiting on me? | Your phone: one notification per gate or halt. Or `/status`. Or GitHub → Pull requests → "Review requested" |
+| Is it waiting on me? | Your phone: one notification per gate or halt. Or `/chronos-status`. Or GitHub → Pull requests → "Review requested" |
 | Is the plan slipping? | `docs/v2/build/LEDGER.md`: estimate vs actual for every build |
 | What was decided, ever? | `docs/v2/CHRONOS_V2.md` §10. Nothing else is a decision |
 | The plan itself | `docs/v2/build/BLUEPRINT.md` (diagrams first) |
@@ -47,29 +97,78 @@ The GitHub mobile app shows pull requests, reports and the diagrams. You never n
 
 ---
 
-## 2. Starting, stopping, taking over *(planned, B04–B05)*
+## 2. Starting, stopping, taking over
+
+**The four commands.** They all start `chronos-`, so typing `/chronos-` in any Claude Code session shows you exactly these four and nothing else:
+
+| Type this | And it |
+|---|---|
+| `/chronos-tick` | Does the next thing, once, then stops |
+| `/chronos-status` | Tells you where things stand, in three sentences |
+| `/chronos-halt` | Stops everything until you say otherwise |
+| `/chronos-resume` | Turns the loop back on |
+
+*Why the prefix:* `/status` and `/resume` are already Claude Code's own commands, and a command of ours cannot take a name one of its own already uses. That is also why `/status` still does what §7 says — shows you which model this session is on — and has nothing to do with Chronos.
+
+> **Where this stands today (B05, 23 Nov 2026).** The scheduled task now
+> exists — "Chronos build loop", hourly at :07, Opus, push notifications on —
+> and it is **switched off on purpose. Do not switch it on yet.**
+>
+> A session running in Anthropic's cloud cannot take the lock: the GitHub
+> routes it needs are blocked there, so every firing would stop with an error
+> before doing anything, and with notifications on that is an hourly buzz on
+> your phone. Worse, *releasing* a lock silently does nothing while reporting
+> success, so a status report would tell you the sign came down when it is
+> still hanging.
+>
+> Both live in `v2/tools/loop/lock.py` and both need a small build of their
+> own. **Until that is done, run builds by hand from the Mac** (§1A), where
+> every route works and the lock behaves. B05's report has the measurements.
+>
+> **But know what a Mac session is.** Claude Code on your Mac uses your Mac's
+> own GitHub login, which is **you**: `vedantgautam1`, the owner, the admin and
+> the only code owner. Every wall B05 built is a wall against the *automation*
+> account and lets *you* through, so a Mac session gets through as well. It
+> can approve a pull request as you, merge your own files on `v2-build`, and
+> its approval plus the automation's push is everything `main` asks for. B05
+> measured this; it is not a guess. So **a build run on the Mac is protected
+> only by guard rails** (our own scripts and the session's instructions), not
+> by GitHub. The G1 gate has to choose one of two things: log the Mac's Claude
+> Code in as the automation account, or accept in writing that Mac-run builds
+> are guard rails only.
 
 **Stop the loop:** in the Claude app, open Scheduled tasks → "Chronos build loop" → switch it off. Or say to Claude: "pause the Chronos loop." Nothing is lost; the state lives in the repo.
 
-**Start it:** switch it on, or say "resume the Chronos loop."
+*Also in your scheduled tasks, and not part of the loop:* "Chronos review watcher", created 17 Nov and currently off. It reviews finished builds every two hours and writes statuses directly, without taking a lock. If both it and the build loop were on, they would collide. Decide which one you want before switching anything on.
 
-**Emergency stop for everything:** say "halt Chronos" to Claude, **or** do it yourself from the GitHub app on your phone: Issues → New issue → any title → add the label `chronos-halt`. While such an issue is open, every session, scheduled or manual, refuses to act. **Only you closing it releases it**: if any other account closes it or removes the label, the loop treats it as still in force. This works even if Claude is unavailable.
+**Start it:** switch it on, or type `/chronos-resume`, which checks nothing is halted and then tells you which switch to flip. It cannot flip that switch for you, and it will say so rather than pretending.
+
+**Emergency stop for everything:** type `/chronos-halt` (or say "halt Chronos" to Claude), **or** do it yourself from the GitHub app on your phone: Issues → New issue → any title → add the label `chronos-halt`. While such an issue is open, every session, scheduled or manual, refuses to act. **Only you closing it releases it**: if any other account closes it or removes the label, the loop treats it as still in force. This works even if Claude is unavailable.
+
+*This was tested properly in B05, not just believed.* The automation tried all three ways out — closing the issue, stripping the label off it, and deleting the label from the repository altogether. GitHub permitted all three, and the loop still answered "an emergency stop is in force" every time. One thing to know for when you do want to lift it: because the loop reads each issue's **history** rather than its current labels, an issue that the automation closed is still a stop. You have to reopen it and close it yourself, or remove the label yourself. Your action is the one that counts, and it has to actually happen.
+
+`/chronos-resume` will **not** lift a stop, and that is deliberate: an automation that can switch off its own emergency stop does not have one. It will tell you to close the issue yourself. If you ask it again, it will say the same thing.
 
 **The last resort, which nothing can override:** switch the scheduled task off in the Claude app, or remove the automation's account from the repository (GitHub → Settings → Collaborators). The labelled issue is the convenient stop; these two are the certain ones.
 
 **Take over by hand** (when you have time and want it faster, or usage is short and you want to choose what gets done):
 1. Open a Claude Code session on the repo (cloud, desktop app, or `claude` in the Mac terminal inside `~/chronos`).
-2. Type `/tick`. It does the next thing, exactly as the loop would.
-3. It will tell you first if you are on the wrong model ("this build wants Opus; you are on Sonnet") and stop until you switch. You don't have to remember which model.
-4. Repeat `/tick` as often as you like. The loop and you can't collide: whoever acts first takes a lock on that build, and the other is told "claimed, nothing to do."
+2. Type `/chronos-tick`. It does the next thing, exactly as the loop would, and then stops. One command, one action.
+3. It will tell you first if you are on the wrong model — "This build wants opus; you are on sonnet. Nothing was claimed and nothing was committed." — and stop until you switch with `/model`. You don't have to remember which model.
+4. Repeat `/chronos-tick` as often as you like. The loop and you can't collide: whoever acts first takes a lock on that build, and the other is told "claimed, nothing to do." **On the Mac. See the caveat below — this is not true in a cloud session today.**
+5. When it finishes it prints the same three sentences as `/chronos-status`, so you can see what it did and what is next without typing anything else.
+
+*One honest caveat on step 3:* the wrong-model warning works by the session comparing the model it is running as against the one the build asks for. There is no way for a command to look that up for itself, so this is a courtesy, not a lock. What actually pins the model is each agent's own definition in `.claude/agents/`: a build routed to the Opus builder runs on Opus whatever session dispatched it.
+
+*A second caveat, on step 4, measured in B05 and true until `lock.py` is fixed:* **do your by-hand ticks on the Mac, not in a cloud session.** A cloud session cannot take the lock at all — `/chronos-tick` stops with an error before it dispatches anything. That failure is loud, which is the safe direction. The quiet one is the other way round: if a cloud session ever does hold a lock, releasing it does nothing while still printing "Lock released." So the rule for now is simply that the Mac is where ticks happen, and the collision protection in step 4 is real there and absent in the cloud. The price, from the box above: on the Mac, Claude acts as you, so GitHub's walls do not apply to that session.
 
-**While the loop doesn't exist yet (builds B01–B05),** you start each by hand: open a session and say "Do build B01 from docs/v2/build/specs. Follow specs/README.md, builder rules." For the review, open a **new** session (new chat, so it has no memory of the build) and say "Review build B01 per specs/README.md, reviewer rules." Then you merge the pull request yourself on GitHub. These five builds are the only ones where you are the wall.
+**While the loop doesn't exist yet (builds 1–5),** see §1A.
 
 ---
 
 ## 3. When it halts
 
-A halt is the system working. You get one notification with the reason and the options.
+A halt is the system working. You get one notification with the reason and the options. At any point `/chronos-status` tells you what is halted and what is waiting on you, in three sentences; the reason and the options are written into the build's own status file, so nothing is lost if you come back days later.
 
 | It says | It means | You do |
 |---|---|---|
@@ -141,10 +240,10 @@ You don't choose; the spec does (BLUEPRINT 2.8). For the record:
 
 | Work | Model |
 |---|---|
-| Any build touching code or tests; every review; every gate audit | Opus |
-| Docs-only and wiring builds | Sonnet (reviewed by Opus) |
-| Planning, architecture, writing specs, red-teaming a plan | The strongest you have: Fable while your allowance lasts, else Opus |
-| The loop | **Never Fable.** Never a local or third-party model |
+| Writing builds | DeepSeek V4 Pro by default if you accept P-24 (BLUEPRINT 2.8); Opus otherwise, and for any build that failed review twice |
+| Every review; every gate audit | Opus |
+| Planning, architecture, writing specs, red-teaming a plan | Opus on Pro (Fable is billed extra on Pro since the launch offer ended, [Likely]); Fable if you're on Max |
+| The loop | **Never Fable on Pro** (billed extra). Cheap models only with a prepaid, capped balance |
 
 ### What the plans are
 - Your plan is **Pro, $20**. Chat and Claude Code share one allowance, limited per five hours and per week [Certain].
@@ -152,9 +251,25 @@ You don't choose; the spec does (BLUEPRINT 2.8). For the record:
 - **Fable on Pro is not in the allowance: it bills pay-as-you-go usage credits** [Certain]. A launch offer included it for a while; one write-up dates the end of that offer for Pro to 16 Nov 2026, 11:59 pm Pacific [Likely — single source]. After that, a long Fable session on Pro costs real money. On Max, Fable is inside the plan up to half of the weekly allowance [Certain — Anthropic help page, read 16 Nov].
 - A scheduled cloud run uses the same allowance as you do. When the allowance is gone, runs are rejected until it resets, unless usage credits are on [Certain].
 
-### Do this once, today
+### Do this once, today — **done, 23 Nov 2026**
 Claude → Settings → Usage: **set a monthly limit on usage credits** (suggest $0–20). Then nothing unattended can spend beyond it. If you use Fable for planning on Pro after the offer ends, this limit is your brake.
 
+Set on 23 Nov: **a $20 monthly cap on usage credits.** That is the ceiling on what anything unattended can cost you in real money, separate from the Pro allowance, which is time-based and resets on its own. If a scheduled run ever misbehaves, this is the number that bounds the damage.
+
+### What a tick costs — **a build tick and an idle tick measured; a review and a merge not yet**
+B05B ran the probes (`reports/B05B.md`). What it measured, read by you from Settings → Usage:
+
+| Tick | Share of the five-hour allowance | How sure |
+|---|---|---|
+| **Build** (B96, a one-line probe) | **about 9%** (17% → 26%, 30 Nov) | One reading at whole percent, so 8–10%; a real build will cost more, so this is a floor |
+| **Idle** (the loop wakes, finds nothing to do, stops) | **about 3%** (0% → 3%, 27 Nov) | One reading, 2–4% |
+| **Review** | **not measured** | |
+| **Merge** | **not measured** | |
+
+So **nobody can yet say how many builds fit in a five-hour window**, and nothing downstream should quote one. Two bounds hold: a build tick alone allows at most 10–12 builds per window even if review and merge were free; and the hourly schedule allows at most about 1.7 builds per five hours (three ticks each), so for now the schedule, not the allowance, sets the pace [Likely]. A task left on with nothing to do spends about 3% an hour. **Switch the task off whenever the loop is waiting on you.**
+
+**You decided on 30 Nov** that review and merge are measured on **the first real builds, B06–B08**: read Settings → Usage just before and just after each tick, and say "not measured" for any you miss. §6's rule for revisiting Max takes its input from those readings.
+
 ### Where more money helps (you said the $100 cap is soft)
 The full table with the weak point of each is in BLUEPRINT 2.9. In order:
 
@@ -170,7 +285,7 @@ The full table with the weak point of each is in BLUEPRINT 2.9. In order:
 
 **Not worth money** [Likely]: hardware for local AI models · a new Mac · pay-per-use credits as the loop's main fuel · the top Claude plan before the middle one has been measured.
 
-**While you are on Pro:** build and review on Opus (Fable costs extra on Pro once the launch offer ends [Likely]); remember the allowance is shared with your ordinary chats; and expect sessions to be cut off by the limit now and then. That is harmless: every build saves its work step by step and the next session picks up where it stopped. **The rule for revisiting, written now:** B05 measures what a build and a review cost. The G1 report states how many builds a week that allows on Pro and how long 54 builds would take. That number decides whether Max is worth it, not a feeling.
+**While you are on Pro:** build and review on Opus (Fable costs extra on Pro once the launch offer ends [Likely]); remember the allowance is shared with your ordinary chats; and expect sessions to be cut off by the limit now and then. That is harmless: every build saves its work step by step and the next session picks up where it stopped. **The rule for revisiting, written now:** a build and a review get measured for what they cost, and the G1 report states how many builds a week that allows on Pro and how long 54 builds would take. That number decides whether Max is worth it, not a feeling. **B05B took part of that measurement** (a build tick about 9%, an idle tick about 3%); review and merge are measured on B06–B08, by your decision of 30 Nov. The rule stands; its full input comes from those builds.
 
 ---
 
@@ -207,29 +322,50 @@ Yes, this works, and here is exactly how. But know what you're getting.
 ### Option C — a hosted open-weight model, pay per use
 The strongest open models are far too large for any laptop [Likely], but companies host them and charge per use, often cheaply. Claude Code can be pointed at such a service the same way as at Ollama. It costs money per use and it sends your prompts to another company. Not recommended in month one: Option A is stronger for a flat price, and Option B is free.
 
-### The side lane — the rule that makes B and C safe
+### Option D — cheap hosted models (DeepSeek, Qwen) running chores on their own (proposal P-23, not built)
+DeepSeek and Alibaba's Qwen both offer endpoints that Claude Code can talk to directly, by changing its address and key [Certain — DeepSeek's and Alibaba Cloud's own docs]. They cost cents to low dollars per million words processed, against tens of dollars for Opus [Likely — published prices vary by source and change often]. So they can run around the clock for very little. The question is what they should do.
+
+**They may write code** (your instruction of 17 Nov; see P-24 and "Building on DeepSeek" in §1A). **They never decide whether a build passes** or anything that trades money: hard rule 1 applies to every AI, Claude included.
+
+**What they could do well, cheaply:**
+- **A second-opinion review on every build's pull request**, posted as a comment, never an approval. This is proposal P-20's "reviewer from another AI family" at pennies instead of a $20 ChatGPT subscription.
+- Summaries of build reports and logs for you, in plain words.
+- Drafts of documentation, into `docs/drafts/` only.
+- Checks on data files you download (row counts, gaps, odd values), with the result as a note.
+
+**How it would run (the design; a build would make it real):**
+1. **A chore list**, `docs/v2/build/CHORES.yaml`. Opus sessions (builders, reviewers, planning chats) add chores as they notice them, each marked `tier: cheap` or `tier: opus`. Only chore types on a fixed allowed list can be `cheap`. That is the "Claude decides who gets which chore" part: Claude labels the work, and a plain script enforces the list, so a mislabelled chore still can't reach code.
+2. **A GitHub Actions job** (free on a public repository [Likely]) wakes every hour, takes the oldest open cheap chore, runs Claude Code pointed at DeepSeek or Qwen, and pushes the result to a `lane/` branch. The guards already refuse a `lane/` branch that touches anything outside `scratch/` and `docs/drafts/`.
+3. **Money:** a prepaid balance at the provider (for example $10), so it can't overspend; the key is stored as a GitHub secret.
+
+**Weakest parts, honestly:**
+- Chores alone don't speed up the build; the big saving is the cheap builder (P-24).
+- **API keys and account details must never be in a prompt** (privacy of the code itself isn't a concern, your call of 17 Nov).
+- It is one more moving part to maintain.
+
+**Recommendation:** start with the cheap builder on build 1 (§1A), by hand. The automatic chore list and the GitHub Actions job are one small build after G1.
+
+### The side lane — the rule that makes B, C and D safe
 Anything written by a tool other than the loop's own builder goes on a branch named `lane/<something>` and may only touch `scratch/` and `docs/drafts/`. The automatic guards refuse a `lane/` branch that touches anything else. Nothing from the lane becomes part of Chronos unless a proper build picks it up and it passes the same tests and the same Opus review as everything else.
 
 ---
 
 ## 8. Your list
 
-**Before approving G0:**
-1. Look at `BLUEPRINT.md` Part 1 (diagrams) and Part 5 (the ladder). Ask about anything that doesn't match your picture of Chronos.
-2. Read `gates/G0-report.md` (one page) and skim `gates/G0-redteam.md`: what the red team found and what was done.
-3. Approve G0 by merging the blueprint's pull request on GitHub.
+**Done:** gate G0 approved (16 Nov).
 
-**Before B01 starts:**
-4. Set the usage-credit limit (§6).
-5. *(Decided 16 Nov: stay on Pro for now; Max comes back at G1 with measurements.)* Use Opus, not Fable, for build and review sessions.
+**Now:**
+1. Set the usage-credit limit (§6), so nothing unattended can spend money.
+2. Start build 1 (§1A) and switch the resume watcher on.
 
-**Before B05 (15 minutes, any time):**
-6. Create a second, free GitHub account for the automation (for example `<yourname>-chronos-bot`) with its own email address. B05 walks you through adding it as a collaborator and connecting it. It is never the owner.
+**Before build 5 (15 minutes, any time):**
+3. Create a second, free GitHub account for the automation (for example `<yourname>-chronos-bot`) with its own email address. Build 5 walks you through adding it as a collaborator and connecting it. It is never the owner.
 
 **When convenient:**
-7. Download Kraken's BTC/USD 1-minute OHLCVT history to a folder on the Mac (B21 uses one file; B42 loads all of it).
-8. Answer proposal P-21 (the server from G2) and the sibling-chain question in BLUEPRINT Part 8.
-9. Check how much free space your external SSD has (§5).
+4. Read pull request #16 (instructions for builds 43–50) and the choices listed in proposal P-22. Not urgent: they matter before build 43.
+5. Download Kraken's BTC/USD 1-minute OHLCVT history to a folder on the Mac (build 21 uses one file; build 42 loads all of it).
+6. Answer proposal P-21 (the server from G2) and the sibling-chain question (O-14).
+7. Check how much free space your external SSD has (§5).
 
 ---
 
```

### `docs/v2/CHRONOS_V2.md` — changed by #17 #19 #21 #22 #58 

```diff
@@ -1,7 +1,7 @@
 # CHRONOS v2 — the master document
 
 **Read this first. Every Claude chat, every Claude Code session, every time.**
-Last updated: **16 Nov 2026** (build blueprint v0.4, revised after three red-team passes, awaiting gate G0; the founder accepted P-16–P-19 → V2-D47–D50; P-20 delegated, to confirm at G1; proposals P-12, P-14(a), P-15, P-21 await the founder; last decisions locked: V2-D47–V2-D50). Dates in this pack are UTC. Owner: the founder (Big Dawg / Vedant). Kept current by whoever changes anything (rules in §14).
+Last updated: **27 Nov 2026** (**B05 merged 27 Nov 19:32 UTC**: GitHub's walls proved by attack, nine of nine refused; the loop has still never run unattended because a cloud session cannot take the lock. **B05A** (the lock fixed for the cloud) and **B05B** (B05's unattended probes and the measured cost of a tick) added before G1. Founder's 27 Nov choices recorded as O-17 and O-18, to lock at G1. §2 still lags, per §14 rule 3; `LEDGER.md` is live. Before that, 19 Nov: **B01A reviewed `PASS` and merged 18 Nov 20:30 UTC** — the B01 fingerprint defect is fixed and `v2-build` no longer carries it; B01's misfired merge stays on the record at `LEDGER.md` †. B01A took 2 review rounds for 0 code defects in round 2, which produced **V2-D51** (review findings carry a severity), locked by the founder 19 Nov. **P-24 now has its first clean measurement** — and no scheduled next one: B02–B06 all say `model: opus`. Open questions O-15 and O-16 still open; O-16 is answered for B01A by its amended header. Before that, 16 Nov: build blueprint v0.4, revised after three red-team passes, awaiting gate G0; the founder accepted P-16–P-19 → V2-D47–D50; P-20 delegated, to confirm at G1; proposals P-12, P-14(a), P-15, P-21 await the founder; last decisions locked: V2-D47–V2-D50). **§2's status board deliberately lags the working branch between gates (§14 rule 3); `LEDGER.md` shows the live state.** Dates in this pack are UTC. Owner: the founder (Big Dawg / Vedant). Kept current by whoever changes anything (rules in §14).
 
 This one file answers: what Chronos is, what is built, what is not built, what we decided and why, what we rejected and why, what to watch out for when building, and where everything else lives. If anything else disagrees with this file, **this file wins** (see §0 for the order).
 
@@ -352,6 +352,7 @@ Format: ID · date · decision · status. Appended only when the founder says "l
 | V2-D48 | 16 Nov | **The edge check takes one standard input** (returns, trade list, cost components per trade) from any engine. The acceptance test runs on the screening wrapper for speed; a sample is re-run on the real engine to show both give the same verdicts. (Was P-17) | Locked |
 | V2-D49 | 16 Nov | **v2 expectations are pre-registered for touchstones T-a1 and T-c.** T-c (the deliberate look-ahead) must be caught by the look-ahead kit and never reach the edge check. T-a1's expectation is written with its reasoning in build B20, before anything runs, and the founder approves that pull request. (Was P-18) | Locked |
 | V2-D50 | 16 Nov | **Engine-independent parts of step 5 (builds B42–B50) may be built before the spike finishes.** Nothing from step 5 is trusted before its gate (G5). (Was P-19) | Locked |
+| V2-D51 | 19 Nov | **Review findings carry a severity, and the reviewer fixes the record itself.** Only a **blocking** finding (the code or the tests are wrong) produces `CHANGES` and counts toward the second-round halt; a **non-blocking** finding (the record or the polish is wrong) is recorded and the build still passes — paperwork never costs a build round. For every blocking finding the reviewer writes the **exact patch** (file, line, text as it is, text as it should be) so the builder round is mechanical. For non-blocking findings the reviewer corrects `reports/<id>.md` and the build's `CHANGELOG.md` section itself, marked in place and disclosed in the review under "Role deviation". **Code and tests stay untouchable** — a reviewer that edits them is reviewing its own work, and that separation is what caught the B01 defect. **One deliberate exception: a report or changelog asserting a founder decision, approval, review or measurement that did not happen is blocking however small** — the gate audit and `LEDGER.md` stand on those documents. Inaccurate is non-blocking; untrue is not. Rules in `build/specs/README.md`. (Was P-25) | Locked |
 | — | 28 Oct | Intensity scorer: Grok + Claude both during collection, choose at rule-freeze | Leaning |
 | — | 28 Oct | Point-in-time fundamentals from SEC XBRL company facts (free) | Leaning |
 | — | 3 Nov | v2 doc pack: `docs/v2/CHRONOS_V2.md` is the single master doc; repo is canonical; v1 frozen under branch `v1-final` | Done (founder instruction 3 Nov) |
@@ -362,8 +363,10 @@ Format: ID · date · decision · status. Appended only when the founder says "l
 | — | 16 Nov | **How Chronos is built** (replaces the chat → paste → Claude Code → paste relay). Specs live in the repo; an automated loop builds, a separate session reviews, automatic tests judge. **Builds merge into a working branch on their own when tests and reviewer pass; `main` moves only at gates the founder approves;** forks, protected changes and halts wait for the founder. Model per build is set in its spec and enforced (Opus for anything touching code, tests, reviews or audits). **Budget cap for month one: US$100 for everything; not a hard cap (founder, later on 16 Nov): Claude is to say where more spend buys something clearly better, and the founder decides each (blueprint 2.9). First such call (founder, 16 Nov): stay on Claude Pro for now; the larger plan maybe in a couple of months, revisited at G1 with measured build costs.** A separate agent red-teams a plan before it is adopted. Details: `docs/v2/build/BLUEPRINT.md` Part 2, `HANDBOOK.md` | Founder instruction 16 Nov (blueprint itself awaits gate G0) |
 | — | 16 Nov | **Re-audit v1 for anything more to reuse** (founder). Result: `docs/v2/build/V1_CARRYOVER.md`; the data-layer port it proposed was P-16, now V2-D47 | Founder instruction 16 Nov |
 | — | 16 Nov | **Second reviewer from a different AI family (was P-20).** The founder left the call to Claude ("if you feel it's required and it's good, then sure"; he has no such subscription today). Claude's call: yes, as a trial from gate G1, about US$20/month, kept only if a measured comparison at G2 shows it caught something Claude's reviewer missed. **The founder confirms at G1 before any money is spent; not locked until then.** The second red-team pass raised its value: a reviewer with its own GitHub identity is what would make "a build can't approve itself" a wall | Founder instruction 16 Nov (delegated; to confirm at G1) |
+| — | 17 Nov | **Cheaper models may build** (founder, 17 Nov, replacing the 16 Nov line "Opus for anything touching code"): "I absolutely have not ruled out other models … I want to use whatever I can that's going to benefit me". Non-Claude models (DeepSeek, Qwen, free tiers) may write code, run chores and review, wherever they save money or allowance. **Privacy of the code and prompts is not a constraint** (the repo is public; founder: "I don't care if somebody has my code"); API keys and account details still never go into a prompt. **Unchanged:** hard rule 1 (no AI of any make sizes positions, places orders or decides a validation verdict); a builder never reviews its own work; tests and known answers judge; `main` moves only at gates. The routing design is proposal P-24 | Founder instruction 17 Nov |
 
-**Next decision ID: V2-D51.** Next proposal ID: P-22.
+**Next decision ID: V2-D52.** Next proposal ID: P-26. Next open-question ID: O-17.
+*(The counter read "P-22" until 18 Nov while P-23 and P-24 were already in use — corrected to stop the next proposal colliding.)*
 
 ---
 
@@ -439,6 +442,13 @@ Full list with links: Project doc `claude/reference-library.md` §8.
 | P-20 | **Second-opinion reviewer from another AI family**, acting through its own GitHub identity. Founder delegated the call on 16 Nov; Claude's call is a trial from G1 (§10 instruction row) | Accepted as a trial; **founder confirms at G1** | Gate G1 |
 | P-21 | **Rent the server at gate G2 and start the free collectors then** (headlines, GDELT, the Kraken trade recorder), instead of after the spike. Amends V2-D30. Gain: a few more weeks of headline history, which can't be collected afterwards. Cost: about US$10–30/month sooner [Guessing], and some risk of rework if the spike changes the engine. The founder weighed the same trade-off on 3 Nov; what is new is that the budget cap is soft and that the spike waits on the founder's calendar. Claude's view: a small gain; worth it only if the spike slips | Proposed (blueprint 2.9) | Gate G2 |
 | O-14 | **Sealed looks and chains of siblings.** V2-D34 gives one sealed look per lineage (a hypothesis plus its V2-D31 siblings). With direct siblings only, a chain (A overlaps B, B overlaps C, A doesn't overlap C) is three lineages sharing members, so three looks. One look for the whole chain, or three? Build B18 reports chains and decides nothing (raised by the G0 red team) | Open | Before build B46 is specified |
+| P-23 | **Cheap hosted models (DeepSeek, Qwen) running chores around the clock.** A chore list that Opus sessions fill and label `cheap` or `opus`; a script enforces which chore types may be cheap; an hourly GitHub Actions job runs cheap chores on `lane/` branches only. First use: a second-opinion review comment on every build pull request (P-20's idea, at pennies instead of $20/month). Never code, never a verdict. Weak points: doesn't speed the main build; prompts go to Chinese providers (public repo; keys never in prompts). Claude's view: one small build after G1 (HANDBOOK §7, option D) | Proposed (17 Nov, founder asked) | G1 |
+| P-24 | **Cheap builder, Opus reviewer.** Every build is first written by DeepSeek V4 Pro through Claude Code (DeepSeek's documented Anthropic-compatible endpoint), run by a GitHub Actions job so it doesn't use the Claude Pro allowance and can run around the clock. Opus, on the Pro plan, reviews every build (a different model family from the builder, which is also a stronger review). Two failed reviews → the build is redone by Opus. Specs, red-teams and gate audits stay on Opus (or Fable on Max). Free tiers (e.g. FreeLLMAPI) only for chores, because their model can change silently. Weak points: a weaker builder means more review rounds, each costing Opus allowance, so the saving must be measured, not assumed; Actions pushes made with GitHub's built-in token don't trigger the checks, so the job needs the automation account's token from B05 [Likely]. First step: build B01 on DeepSeek from the founder's Mac, reviewed by Opus, with its cost recorded | **Proposed (17 Nov). First step run 18 Nov and it produced no usable measurement:** B01 was built on DeepSeek, reviewed `CHANGES` on one finding, then merged by mistake before the fix (`LEDGER.md` †). The review caught the defect, which is the system working; but "1 round" is not a clean pass, so nothing here yet says whether a cheap builder saves Opus allowance or spends more of it on extra rounds | Re-measure on B01A or B02; decide at G1 |
+| P-25 | **Findings have a severity, and the reviewer fixes the record itself.** Two changes to `specs/README.md` reviewer rules. (a) **Severity:** every finding is blocking (the code or the tests are wrong) or non-blocking (the record or the polish is wrong). Only a blocking finding produces `CHANGES`, so only blocking findings count toward the second-round halt; paperwork never costs a build round. One deliberate exception: a report or changelog asserting a founder decision, approval, review or measurement that did not happen is blocking however small, because the gate audit and `LEDGER.md` stand on those documents. (b) **The reviewer supplies the patch** for every blocking finding — file, line, text as it is, text as it should be — so the builder round is mechanical, and it corrects the report and CHANGELOG itself for non-blocking findings, marked in place and disclosed in the review. Code and tests stay untouchable: a reviewer that edits them reviews its own work. Why: of the three rounds spent on B01/B01A, one found a real defect and two were test strictness and prose. Under this rule B01A passes in one round (`reviews/B01A-r2.md`). Weak point: it moves judgement about what is "provably behaviour-preserving" onto the reviewer, who must show the evidence. Also from the same round: **a review session without push access cannot commit its review** — B01A's round-1 review file was lost that way and had to be reconstructed; any reviewer must have write access to the repository | **Resolved 19 Nov → V2-D51** | — |
+| O-15 | **Should the fingerprint distinguish a number from its text?** `content_hash` canonicalises floats and `Decimal`s to their string form, so `1.0`, `Decimal("1.0")` and the string `"1.0"` share a fingerprint [Certain — run, 18 Nov]. This follows B01's spec as written ("floats by `repr`", "`Decimal` → its string") and is **not** a defect — but it means a config where `"0.10"` and `Decimal("0.10")` mean different things would look unchanged. Options: leave it (simplest, and every caller so far is type-stable), or type-tag canonical values, which changes every fingerprint already stored and so must happen before B09 or never | Open | Before B09 (trial store) |
+| O-16 | **Which model builds B01A.** Its spec header says `model: opus`, matching every other spec. The 17 Nov instruction (§10) allows a cheaper builder, and B01A is a small, tightly specified, known-answer-first change — a fair test for P-24's missing measurement. Against: it is a correctness fix to the one helper every fingerprint depends on. The founder decides; change the header before the build starts, don't deviate during it | Open | Before B01A starts |
+| O-17 | **Builder and reviewer on one GitHub account, for now.** B05 proved GitHub's walls against the automation, but builder and reviewer act as the same account, so "a build can't approve itself" stays a guard rail (BLUEPRINT 2.5). **Founder, 27 Nov (chat): option (c) of B05's "Halt if" for now — same account, separate sessions, the gate audit as the control — because a second subscription is not affordable today; revisit later.** Recorded here, not in §10, until he locks it | Founder's choice made; to lock at G1 | G1 |
+| O-18 | **Claude on the founder's Mac acts as the founder.** B05 measured that a Mac Claude Code session uses the Mac's own `gh` login (`vedantgautam1`: owner, admin, sole code owner), so every wall lets it through (`reports/B05.md`, HANDBOOK §2). **Founder, 27 Nov (chat): log the Mac's Claude Code in as the automation account.** Not yet done; needed before any Mac-run build (phase 2's broker builds) | Founder's choice made; to lock at G1 | Before any Mac-run build |
 | P-2 | Add a HAR realised-variance baseline (5-min returns) to Kronos role C when the spec is re-checked for intraday bars | Proposed (S10) | Before Kronos work |
 | O-3 | Exact neighbourhood rule (size, allowed degradation) | Open → acceptance test | Step 5 |
 | O-4 | IBKR futures cost model. **Partly answered 16 Nov:** Coinbase nano ≈ USD 0.31 a side on tiered pricing (0.20 commission + 0.10 exchange + 0.01 NFA). Still open: CME fees for MBT/BFF; how IBKR passes Coinbase funding through (cash adjustment per settlement); IBKR market-data cost; confirm all in the paper account | Open → spike | Step 3 |
```

## C. Rule files added and then removed inside the phase (net change: none)

The probe builds B97, B98, B99 (added by #63, removed by #68) and B96 (added by #70, removed by #72), with their probe ladder `docs/v2/build/probe/LADDER.probe.yaml`. Each add and each removal was a `spec/…` pull request the founder approved. Their review files and reports are gone from `v2-build` but remain in the history of #64 and #71; the auditor read B96's and B97's session records from those pull requests' commits (report §3).

## D. Rule changes that reached `main` and are not on `v2-build`

Pull request #16 (`spec/phase4a`, merged into `main` by the founder on 20 Nov 23:05 UTC): full specs for B43–B50, a red-team report on them, the ladder and ledger pointing at them, `BLUEPRINT.md` 2.7 and the handbook saying so, `specs/README.md` gaining a "migration numbers" paragraph and a longer list of builds that may touch founder-owned paths, and proposal P-22 in the master document. 17 files, +1,107 / −21 lines (`git diff --stat 3500d52 origin/main`). This write-up carries the master-document and changelog parts of it (report §8); the rest cannot travel on a gate branch (report §3, finding 2).

Pull request #17 (`docs/handbook-now`, merged into `main` on 18 Nov 04:26 UTC) changed `BLUEPRINT.md` 2.8, `HANDBOOK.md`, `specs/README.md` and the master document. It is already on `v2-build` (it is `v2-build`'s starting point), so its diffs are inside part B above.

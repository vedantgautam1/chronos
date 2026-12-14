```yaml
id: B05E
title: "The agent build workflow, fixed from the B19 trial: the workflow, not the builder, waits for green checks, marks the PR ready and asks Codex"
size: M
model: opus
who: founder          # run by hand: both workflows are founder-owned
needs: [B05D]
ticks: 3
touches:
  - .github/workflows/v2-agent-build.yml
  - .github/workflows/v2.yml                         # the v1-oracle job only
  - v2/tools/v1_oracle/compare_oracle_outputs.py     # new: the parity comparison the v1-oracle job runs
  - v2/tests/tools/loop/test_lock.py                 # git helper's env only (founder-approved, 14 Dec)
  - v2/tests/tools/loop/test_lock_by_push.py         # git helper's env only (founder-approved, 14 Dec)
  - v2/tests/tools/loop/test_lock_release_marker.py  # git helper's env only (founder-approved, 14 Dec)
  - docs/v2/build/HANDBOOK.md
may_modify_tests:
  - v2/tests/tools/loop/test_lock.py
  - v2/tests/tools/loop/test_lock_by_push.py
  - v2/tests/tools/loop/test_lock_release_marker.py
adds_dependencies: []
```

# B05E — the agent build workflow, fixed from the B19 trial

*Amended 14 Dec (founder, PR #90). Three changes:*
- *the `v1-oracle` job in `v2.yml` moves from byte-identical to B19's parity rule;*
- *the lock tests, not the session, get the `safe.bareRepository` exception (an edit to frozen test files that the founder approved);*
- *the workflow gains a `fix-review` mode.*

## Why

B05D's workflow ran once for real, on 14 Dec (run 1, default `B19`, PR #88). It showed four problems [Certain — read from run 1's log, PR #88's timeline and CI runs #241–#244]:

1. **The builder asked for review before the checks had finished.** It marked #88 ready at 16:27:05 and commented `@codex review` at 16:27:06. The v2 `tests` job on that commit had started at 16:27:04 and failed at 16:28:30. The builder couldn't have waited anyway: its tool list has no way to read check results. The review request also went out as `claude[bot]`, and Codex didn't review. Its connector replied "To use Codex here, create a Codex account and connect to github".
2. **20 lock tests failed on the builder's runner but pass in `v2.yml`.** The cause is in `anthropics/claude-code-action` v1, in two places: its `docs/security.md`, and `prepareGitForSession` in `src/github/operations/session-guard.ts`. For the length of the Claude session, the action sets `safe.bareRepository=explicit` in the runner's **global** git config. It does this on purpose, as a safety setting. With it set, git refuses to work inside a bare repository unless `--git-dir` is passed. The lock tests use throwaway bare repositories as stand-in remotes and run `git -C <bare repo> …` from their own helpers, so they fail with `cannot use bare repository`.
   - **Reproduced on the Mac, 14 Dec, with that global setting** [Certain — run]:
     - without the fix, the 20 tests fail;
     - with the setting overridden *only in the env of the three test files' git helpers*, all 260 tests in `tests/tools/loop/` pass.
   - **The override:** `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_n=safe.bareRepository`, `GIT_CONFIG_VALUE_n=all`. Git reads the environment after the global file, so the override wins.
   - **What it leaves alone:** `lock.py` and everything else keep the setting.
3. **Exact reproduction of float oracles can't hold across machines** (B19, amended 14 Dec). `v2.yml`'s `v1-oracle` job re-runs every v1 dump script and requires the output to be byte-identical. It passed on #88 only because CI's runner computed the same last bits as the builder's.
4. **The session is invisible,** and has to stay so. The log shows 12 permission denials and a restored `.git/config`, and nothing else, because `show_full_output` is false. It stays false, because the repository is public and so are its logs.

There is also a gap the trial exposed. After Codex reviews, the only way to fix its findings is a session on the Mac. The founder wants the same workflow to do a fix round.

**The founder decided all of this on 14 Dec**, including approving the edit to three frozen test files. The edit changes how those tests call git, not what they assert. The secret `CODEX_TRIGGER_TOKEN` exists [Certain — run: `gh secret list`, 14 Dec]. Codex's review comments come from `chatgpt-codex-connector[bot]`, and each starts with a severity badge image whose alt text is `P0 Badge`, `P1 Badge`, … [Certain — read on PR #87, 14 Dec].

## Read first

- `docs/v2/build/specs/B05D-agent-build-workflow.md` and B05D's report: the workflow this changes, its identity reasoning and its checks.
- `.github/workflows/v2-agent-build.yml` and `.github/workflows/v2.yml` as they are on `v2-build`.
- `docs/v2/build/specs/B19-generator.md`, "Parity" (amended 14 Dec): the rule the `v1-oracle` job adopts.
- `docs/v2/build/specs/README.md`:
  - builder rules 1 and 7 (draft, then ready), which this workflow now does on the builder's behalf;
  - the reviewer rules on review rounds and ticks.
- `gh pr checks --help`, **read fresh at build time**: `--watch`, `--fail-fast`, the exit codes, and what it does when no checks have been reported yet.
- `anthropics/claude-code-action` v1's `docs/security.md`, the `safe.bareRepository` paragraph, read fresh.

## Deliver

1. **`.github/workflows/v2-agent-build.yml`.** Everything in B05D is kept, except:
   - **A second input, `mode`:** a `choice` of `build` or `fix-review`, default `build`. It reaches shell commands only through an environment variable, as `build` does.
   - **The builder's tools and prompt:**
     - `gh pr ready` and `gh pr comment` leave the allowed-tools list.
     - The prompt no longer asks the builder to mark the PR ready or to comment.
     - In `build` mode, the builder opens the draft pull request when it claims the build (rule 1). It stops after pushing its last commit, with the status `needs_review` (or `halted`).
     - The prompt says the workflow marks the PR ready and asks for review after the session, so the builder doesn't, and does not halt over rule 7's `gh pr ready`.
   - **The builder reports its permission denials.** The prompt tells the builder to add a "Permission denials" section to its report. The section lists every tool call that was refused during the session (what it tried, and what it did instead), or says "none". `show_full_output` stays false.
   - **The action's `safe.bareRepository` protection is kept.** The workflow sets no `GIT_CONFIG_*` and nothing else that loosens it.
   - **`fix-review` mode**, prepared by a plain shell step before the session, using the workflow's own token:
     - **It requires exactly one open pull request from `claude/<id>` into `v2-build`.** It also requires that `status/<id>.json` at its head be `needs_review` or `changes_requested`. Otherwise the job stops before the session.
     - **It collects the open findings:** the pull request's **unresolved** review threads whose first comment is by `chatgpt-codex-connector[bot]` and carries a `P0` or `P1` badge. Comments from anyone else, resolved threads and lower severities are not passed on. With none, the job stops before the session and says so.
     - **It hands them to the builder** by writing them (file, line, severity, body, comment link) to a file under `$RUNNER_TEMP`. The prompt names that file. The builder gains no new tool to read GitHub.
   - **In `fix-review` mode, the prompt tells the builder to:**
     - take the lock and check out the existing `claude/<id>`, not a new branch;
     - count this as a review round, one tick, against the spec's `ticks`. If the ticks used, as `status/<id>.json` records them, already equal the spec's `ticks`, set the status to `halted` with the reason "ticks exhausted" and the options, push, and stop without fixing anything;
     - otherwise fix **only** the listed findings, each with a test or check that is red before and green after;
     - add a "Review round N" section to the report (each finding: what it said, what changed, the evidence), update the ticks and review-round counts, set `needs_review`, push, and stop.
   - **A time limit on the Claude step:** 60 minutes, which leaves time inside the job's 90 for the last step.
   - **A new last step, "Review request", a plain shell step** (not Claude), the same in both modes. It runs only if the gate said run and the Claude step succeeded. It is the **only** step that receives `secrets.CODEX_TRIGGER_TOKEN`. It:
     1. finds the run's pull request: the one open PR from `claude/<id>` into `v2-build`. If there isn't exactly one, the step fails and touches nothing;
     2. reads `docs/v2/build/status/<id>.json` at the PR's head commit. Unless the state is `needs_review`, it fails and touches nothing, so a halted build is not sent for review;
     3. waits for the PR's checks with `gh pr checks <n> --watch --fail-fast`, for at most **20 minutes**. That includes any wait for checks to be reported at all on a just-pushed commit;
     4. **if every check passed:** runs `gh pr ready <n>` (skipped if the PR is already ready), then `gh pr comment <n> --body "@codex review"`. Both run with `GH_TOKEN` set to `CODEX_TRIGGER_TOKEN`;
     5. **if any check failed, or the wait ran out:**
        - in `build` mode, leaves the PR a draft;
        - in `fix-review` mode, converts the PR back to a draft (`gh pr ready --undo`);
        - in both modes, comments on the PR with the workflow's own token, naming which checks failed or saying the wait ran out, with a link to the run. Then it fails, so the run shows red.
2. **`.github/workflows/v2.yml`, the `v1-oracle` job only.** The byte-identical check (`git diff --exit-code`) is replaced by **B19's parity rule**.
   - **What the job does:** it saves a copy of the committed `v2/tests/known_answers/v1_oracle/`, re-runs the dump scripts as now, and runs `v2/tools/v1_oracle/compare_oracle_outputs.py` on the two trees. The comparison runs in the v1 environment, which has numpy, pandas and pyarrow; no new library is added.
   - **The comparison:**
     - **Files:** the same file names in both trees. A file of any other type than those below must be byte-identical.
     - **Parquet:** column names, order and types exact; row count exact; every non-float column exact; every float column within `rtol=1e-12`, `atol=1e-12`, with NaN equal to NaN.
     - **JSON:** the same structure (keys, list lengths, value types). Strings, integers, booleans and nulls are exact. Floats are within `rtol=1e-12`, `atol=1e-12`, except `realized_sharpe`, which is within `1e-12` absolute. NaN equals NaN.
     - **The one exception:** B19's `generator.json` `cases[*].hash` is a recorded fingerprint. A difference there is printed, not failed (B19 amendment). Every other hash, including B12's `snapshot_hashes.json`, stays exact.
   - **Where it fails:** at the first difference, naming the file, the field or column, the row, and both values.

   `tests`, `lint`, the triggers and the permissions in `v2.yml` don't change.
3. **The three lock test files** listed in `touches`. In each, only the git helper's `env` changes: it adds the `safe.bareRepository=all` exception through `GIT_CONFIG_COUNT`/`KEY`/`VALUE`, appended after any entries already in the environment.
   - **What doesn't change:** no assertion, test, fixture, name, skip or tolerance.
   - **Where it applies:** to the tests' own git subprocesses only. It doesn't apply to `os.environ`, to `lock.py`, or to anything outside these files.
   - This is an edit to frozen test files, approved by the founder on 14 Dec. The reason: it changes how the tests call git, not what they assert.
4. **`docs/v2/build/HANDBOOK.md`**, the B05D section updated:
   - The builder stops after its last push. The workflow then waits for the checks, marks the PR ready and comments `@codex review` as the token's owner.
   - When a check fails, the PR stays (or becomes again) a draft, with a comment saying what failed, and the run shows red.
   - The builder's report lists its permission denials. The run's log shows only their count.
   - **How to run a fix round:** Run workflow with the build id and `mode: fix-review`. What it fixes: open P0/P1 findings from Codex only. A fix round costs a tick, and halts for you when ticks run out.
5. As for every build: `status/B05E.json`, `reports/B05E.md`, one CHANGELOG section.

## Steps

1. **The checks first** (as in B05D: the workflow parts have no test file, so their checks are a script run by hand and pasted into the report). Write checks 1–8. Run them against `v2-build` as it is: they fail.
2. **The lock test helpers.** Deliver 3. Check 6 passes.
3. **The comparison and the `v1-oracle` job.** Deliver 2. Check 7 passes.
4. **The agent build workflow.** Deliver 1. Checks 1–5 pass.
5. **The handbook.** Deliver 4.
6. **Finish:** check 8 passes; report, CHANGELOG and status in the last commit.

## Known answers and checks

Written before the code; these are the pass/fail rules.

1. **Both workflows parse, and actionlint is clean on both.**
   - In `v2-agent-build.yml`, B05D's triggers, concurrency, job timeout, permissions, Postgres service and env are unchanged, apart from the new `mode` input.
   - B05D's checks 1, 3, 4, 5 and 7, updated only where this spec changes what they pin, still pass.
   - In `v2.yml`, only the `v1-oracle` job differs from `v2-build`.
2. **The builder can't ask for review:**
   - `gh pr ready` and `gh pr comment` are in neither the allowed tools nor the prompt.
   - The prompt says the builder stops after its last push, and asks for the "Permission denials" section.
   - `show_full_output` is absent or false.
   - No step sets any `GIT_CONFIG_*`.
3. **The secret reaches one step only:** `CODEX_TRIGGER_TOKEN` appears in exactly one place, the review step's `env`.
4. **The review step's script, dry-run outside GitHub with a stub `gh`** (the B05D method), shows each of these, pasted:
   - checks pass → `gh pr ready` then `gh pr comment --body "@codex review"`, in that order, with the trigger token;
   - a check fails → no `ready`, no `@codex review`; one comment naming the failed check; non-zero exit. In `fix-review` mode, `gh pr ready --undo` too;
   - the wait runs out → the same as a failure, saying so;
   - no PR, or two PRs, from the branch → non-zero exit, nothing else called;
   - status `halted` → non-zero exit, nothing else called.
5. **The `fix-review` preparation step, dry-run with a stub `gh`** returning review threads, shows, pasted:
   - only unresolved P0/P1 threads by `chatgpt-codex-connector[bot]` reach the findings file. A P2, a resolved P1, and a P1-looking comment by another account are left out;
   - no open findings → the job stops before the session;
   - status other than `needs_review`/`changes_requested`, or not exactly one PR → the job stops before the session.

   The prompt for `fix-review` contains the ticks rule and the "fix only the listed findings" rule, quoted into the report.
6. **The lock tests pass under the action's setting.** With a global git config holding `safe.bareRepository=explicit`, `TZ=UTC uv run pytest -q tests/tools/loop/`:
   - fails on `v2-build` (20 failures);
   - passes after Deliver 3.

   Also, `git diff` of the three files against `v2-build` touches only the helpers' `env` lines. Both runs and the diff are pasted.
7. **The comparison applies the parity rule.** `compare_oracle_outputs.py` on a copy of the committed oracle tree, with one planted change each, gives, pasted:
   - a float moved by one ulp → pass;
   - a float moved by 1e-9 relative → fail, naming it;
   - a timestamp, an `is_final`, a string or an integer changed → fail;
   - a `realized_sharpe` moved by 2e-12 → fail;
   - `generator.json`'s `hash` changed → pass, printed;
   - a hash in `snapshot_hashes.json` changed → fail;
   - a file added or removed → fail.

   The real `v1-oracle` job is green on the build's PR.
8. **Guards pass locally,** and the full suite passes, as for every build.

**For the reviewer's break:**
- make the review step run `gh pr ready` before the wait, or ignore `--fail-fast`'s exit code: check 4 goes red;
- drop the `realized_sharpe` special case, or compare every hash exactly: check 7 goes red.

## Not in this build

Turning the schedule on. Any change to `v2.yml` outside the `v1-oracle` job, to `v2-guards.yml`, the guards, the loop, `lock.py`, the builder agent file, `CLAUDE.md` or the builder rules. Any change to lock tests beyond the helpers' `env`. A fix round that addresses P2 or lower, or anything Codex didn't raise. Any merge step.

## Halt if

Builder rule 9, and in particular:
- `gh pr checks` cannot wait for checks that have not been reported yet, and doing so needs more than a bounded loop in the same step;
- a lock test still fails under the action's setting after only the helpers' `env` changes;
- the review threads' resolved state or the badge can't be read with the workflow's own token;
- either workflow needs a permission it doesn't have;
- any path outside `touches` has to change.

## For the gate

The report pastes checks 1–7 and names who marks the PR ready and who comments: the owner of `CODEX_TRIGGER_TOKEN`. The founder's next runs of the workflow are the live proof:
- **a `build` run:** its PR stays a draft until its checks are green, then gains `@codex review` from that account, and the builder's report carries a "Permission denials" section;
- **a `fix-review` run** on a PR with open Codex P0/P1 findings: it fixes only those findings, as a counted review round.

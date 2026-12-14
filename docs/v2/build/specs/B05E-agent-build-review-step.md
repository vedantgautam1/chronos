```yaml
id: B05E
title: "The agent build workflow, fixed from the B19 trial: the workflow, not the builder, waits for green checks, marks the PR ready and asks Codex"
size: S
model: opus
who: founder          # run by hand: the workflow is founder-owned
needs: [B05D]
ticks: 2
touches:
  - .github/workflows/v2-agent-build.yml
  - docs/v2/build/HANDBOOK.md
may_modify_tests: []
adds_dependencies: []
```

# B05E — the agent build workflow, fixed from the B19 trial

## Why

B05D's workflow ran once for real, on 14 Dec (run 1, default `B19`, PR #88). It showed three problems [Certain — read from run 1's log, PR #88's timeline and CI runs #241–#244]:

1. **The builder asked for review before the checks had finished.** It marked #88 ready at 16:27:05 and commented `@codex review` at 16:27:06. The v2 `tests` job on that commit had started at 16:27:04, and failed at 16:28:30. The builder couldn't have waited anyway: its tool list has no way to read check results. The review request also went out as `claude[bot]`, and Codex didn't review: its connector replied "To use Codex here, create a Codex account and connect to github".
2. **20 lock tests failed on the builder's runner and pass in `v2.yml`.** The cause is in `anthropics/claude-code-action` v1: for the length of the Claude session it sets `safe.bareRepository=explicit` in the runner's **global** git config. This is a deliberate safety setting, documented in the action's `docs/security.md` and set by `prepareGitForSession` in `src/github/operations/session-guard.ts`. With it set, git refuses to work inside a bare repository unless `--git-dir` is passed. The lock tests use throwaway bare repositories as stand-in remotes and run `git -C <bare repo> …`, so they fail with `cannot use bare repository`. `v2.yml`'s runner has git's default (`all`), so they pass there. Reproduced on the Mac on 14 Dec: with that global setting, the 20 fail; with `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=safe.bareRepository`, `GIT_CONFIG_VALUE_0=all` in the environment, all 260 tests in `tests/tools/loop/` pass [Certain — run]. Git reads configuration from the environment after the global file, so the environment wins. The action keeps `GIT_CONFIG_*` entries the workflow set before it started, and removes only its own (`entriesBeforeAction` in the same file) [Certain — read in the action's source, tag `v1`, 14 Dec].
3. **What the session did is invisible.** The log shows 12 permission denials and a restored `.git/config`, and nothing else, because `show_full_output` is false. It stays false: the repository is public and so are its logs. The builder reports its own denials instead.

The founder decided all of this on 14 Dec. The secret `CODEX_TRIGGER_TOKEN` exists [Certain — run: `gh secret list`, 14 Dec].

## Read first

- `docs/v2/build/specs/B05D-agent-build-workflow.md` and B05D's report: the workflow this changes, its identity reasoning and its checks.
- `.github/workflows/v2-agent-build.yml` as it is on `v2-build`.
- `docs/v2/build/specs/README.md` builder rules 1 and 7 (draft, then ready), which this workflow now does on the builder's behalf.
- `gh pr checks --help`, **read fresh at build time**, for `--watch`, `--fail-fast`, its exit codes, and what it does when no checks have been reported yet.
- `anthropics/claude-code-action` v1's `docs/security.md` (the `safe.bareRepository` paragraph), read fresh.

## Deliver

1. **`.github/workflows/v2-agent-build.yml`**, everything in B05D kept except:
   - **The builder's tools and prompt:** `gh pr ready` and `gh pr comment` leave the allowed-tools list. The prompt no longer asks the builder to mark the PR ready or to comment. It says the builder opens the draft pull request when it claims the build (rule 1) and stops after pushing its last commit, with the status `needs_review` (or `halted`). It also says the workflow marks the PR ready and asks for review after the session, so the builder doesn't, and does not halt over rule 7's `gh pr ready`.
   - **The builder reports its permission denials:** the prompt tells the builder to add a section "Permission denials" to its report. The section lists every tool call that was refused during the session: what it tried, and what it did instead. If nothing was refused, the section says "none". `show_full_output` stays false.
   - **The runner matches `v2.yml` on `safe.bareRepository`:** the Claude step's `env` sets `GIT_CONFIG_COUNT: "1"`, `GIT_CONFIG_KEY_0: safe.bareRepository`, `GIT_CONFIG_VALUE_0: all`, with a comment saying why. This gives back, for the session, git's default, which the action turns off. The trade-off is written in the comment: implicit bare repositories are allowed again for this one trusted build session.
   - **A time limit on the Claude step:** `timeout-minutes` on that step leaves time inside the job's 90 for the review step: 60 minutes.
   - **A new last step, "Review request", a plain shell step** (not Claude). It runs only if the gate said run and the Claude step succeeded. It is the **only** step that receives `secrets.CODEX_TRIGGER_TOKEN`. It:
     1. finds the run's pull request: the one open PR from the gate's branch `claude/<id>` into `v2-build`. If there isn't exactly one, the step fails and touches nothing;
     2. reads `docs/v2/build/status/<id>.json` at the PR's head commit. Unless the state is `needs_review`, it fails and touches nothing. A halted build is not sent for review;
     3. waits for the PR's checks with `gh pr checks <n> --watch --fail-fast`, under a time limit inside the 90 minutes: **20 minutes**, including any wait for checks to be reported at all on a just-pushed commit;
     4. **if every check passed:** runs `gh pr ready <n>`, then `gh pr comment <n> --body "@codex review"`, both with `GH_TOKEN` set to `CODEX_TRIGGER_TOKEN`;
     5. **if any check failed, or the wait ran out:** leaves the PR as a draft. It comments on the PR, with the workflow's own token, which checks failed or that the wait ran out, with a link to the run. Then it fails, so the run shows red.
   - The pull request number, branch and build id reach shell commands only through environment variables, as in B05D.
2. **`docs/v2/build/HANDBOOK.md`**, the B05D section updated:
   - The builder stops after its last push. The workflow then waits for the checks, marks the PR ready and comments `@codex review` as the token's owner.
   - When a check fails, the PR stays a draft with a comment saying what failed, and the run shows red.
   - The builder's report lists its permission denials. The run's log shows only their count.
3. As for every build: `status/B05E.json`, `reports/B05E.md`, one CHANGELOG section.

## Steps

1. **The checks first** (as in B05D: no test file in `touches`, so the checks are a script run by hand and pasted into the report). Write checks 1–6. Run them against `v2-build` as it is: they fail.
2. **The workflow.** Deliver 1. Checks 1–6 pass.
3. **The handbook.** Deliver 2.
4. **Finish:** check 7 passes; report, CHANGELOG and status in the last commit.

## Known answers and checks

Written before the code; these are the pass/fail rules.

1. **The YAML parses,** and B05D's triggers, concurrency, job timeout, permissions, Postgres service and env are unchanged. B05D's checks 1, 3, 4, 5 and 7, updated only where this spec changes what they pin, still pass.
2. **actionlint is clean** on the file.
3. **The builder can't ask for review:** `gh pr ready` and `gh pr comment` are in neither the allowed tools nor the prompt. The prompt says the builder stops after its last push, and asks for the "Permission denials" section. `show_full_output` is absent or false.
4. **The secret reaches one step only:** `CODEX_TRIGGER_TOKEN` appears in exactly one place, the review step's `env`.
5. **The review step's script, dry-run outside GitHub with a stub `gh`** (the B05D method), shows each of these, pasted:
   - checks pass → `gh pr ready` then `gh pr comment --body "@codex review"`, in that order, with the trigger token;
   - a check fails → no `ready`, no `@codex review`; one comment naming the failed check; non-zero exit;
   - the wait runs out → the same as a failure, saying so;
   - no PR, or two PRs, from the branch → non-zero exit, nothing else called;
   - status `halted` → non-zero exit, nothing else called.
6. **The runner matches `v2.yml`:** the Claude step's env has the three `GIT_CONFIG_*` values above. With a global git config holding `safe.bareRepository=explicit`, `tests/tools/loop/` fails without that env (20 failures) and passes with it. Both runs pasted.
7. **Guards pass locally,** as for every build.

**For the reviewer's break:** make the review step run `gh pr ready` before the wait, or ignore `--fail-fast`'s exit code; check 5 goes red.

## Not in this build

Changing the lock tests to pass `--git-dir` (the other fix for item 2, which keeps the action's setting; not chosen). Turning the schedule on. Any change to `v2.yml`, `v2-guards.yml`, the guards, the loop, the builder agent file, `CLAUDE.md` or the builder rules. Any merge step.

## Halt if

Builder rule 9, and in particular:
- `gh pr checks` cannot wait for checks that have not been reported yet, and doing so needs more than a bounded loop in the same step;
- the action removes or overrides a `GIT_CONFIG_*` entry the workflow sets, so the session still has `safe.bareRepository=explicit` (seen in the action's source or documentation, read fresh);
- the review step needs a permission the job doesn't have;
- any path outside `touches` has to change.

## For the gate

The report pastes checks 1–6 and names who marks the PR ready and who comments: the owner of `CODEX_TRIGGER_TOKEN`. The founder's next run of the workflow is the live proof. Its PR should stay a draft until its checks are green, then gain `@codex review` from that account, and the builder's report should carry a "Permission denials" section.

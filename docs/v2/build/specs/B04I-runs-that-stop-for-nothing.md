```yaml
id: B04I
title: "Three routine stops handled by the loop: import order on a review-only round, a merge record that went stale, a Claude usage limit"
size: M
model: opus
who: founder          # built by hand: the loop's code and workflows are 3e (V2-D57)
needs: [B04B]
ticks: 3
touches:
  - v2/tools/loop/branch_ops.py                         # import-order: check, fix, prove, commit
  - v2/tools/loop/record_refresh.py                     # new: the record rebuilt on v2-build's tip
  - v2/tools/loop/usage_limit.py                        # new: reads the session's output file, prints one marker line
  - v2/tools/loop/chain.py                              # the marker read; a limited run waits, is re-run, is never "failed"
  - .github/workflows/v2-agent-build.yml                # two plain steps: import order, usage limit
  - .github/workflows/v2-record-merge.yml               # the refresh loop around the check-and-merge step
  - .github/workflows/v2-loop.yml                       # RERUN logs the run and its attempt
  - docs/v2/build/HANDBOOK.md                           # "What reaches you"
  - v2/tests/tools/loop/test_import_order_round.py      # new
  - v2/tests/tools/loop/test_record_refresh.py          # new
  - v2/tests/tools/loop/test_usage_limit.py             # new
may_modify_tests: []
adds_dependencies: []
```

# B04I — Runs that stop for nothing

*The founder's instruction of 30 Dec, "the loop stops needing the founder for routine things": items 3, 4 and 5, split from B04H. It doesn't need the director or B04C, so it can be built before B04H. Files touched: 11.*

## Why

**A review-only round can't fix import order** [Certain — B50, #252, 30 Dec].
- B50 halted at 04:45. The founder answered (a), "Review:".
- That round may change only the status and the report (`review_round_problems`). The final check found the lint tool red on import order in two of B50's own test files, with 2113 tests passing, so it halted again at 05:08.
- The founder answered twice more, at 05:14 and 05:22.

**A merge record goes stale when another merge lands first** [Certain — #255, 30 Dec].
- B05O merged at 04:48:28 and B43 at 04:48:48. B05O's record was written on B05O's merge commit, without B43.
- `earlier-tests` and `guards` then failed at 04:50, and the workflow left the record for the founder.
- The loop's one re-run couldn't help: the branch already existed, and "a branch this run didn't create is never reused".
- A session merged v2-build in by hand at 05:14, and the founder merged at 05:27.

**A Claude usage limit counts as a failed run** [Certain — the runs; Likely — that the cause was the limit].
- B22B's Build step failed in runs 52657469563, 52658626809 and 52663907418, starting at 01:47, 01:56 and 02:34 UTC. The founder got two "failed again after one retry" notices.
- The log shows `is_error: true`, one turn, no cost and no model used. It never shows the limit's text, because the action hides the session's output. `failed_runs` looks for that text in the log, so it can't find it.
- The action does save the full output, also when the session fails, to `$RUNNER_TEMP/claude-execution-output.json`, and sets `execution_file` [Certain — read, claude-code-action `v1`, 30 Dec].
- Even when a limit is recognised, a second attempt that hits it is reported as failed: `_failed_run` looks only at the attempt number.

## Read first

- `branch_ops.py`: `review_resume`, `review_round_problems`, the sync's own commit. `v2-agent-build.yml`: "Bring the branch up to date" (`before`), "Build", "Check the halt's options".
- `v2-record-merge.yml`, all of it, and B05F's and B05H's specs (the founder's limits of 15 Dec).
- `chain.py`: `failed_runs`, `run_failure`, `limit_until`, `_failed_run`, `_rerun_ids`, `_limited`.
- Claude Code's errors page (code.claude.com/docs/en/errors, "Usage limits") and the SDK's `SDKRateLimitEvent` and `SDKResultMessage`, fresh.

## Deliver

1. **Import order on a review-only round, fixed by a script before the session starts.** A new plain step after "Bring the branch up to date", only when its `review` output is set, with no token:
   - It runs the locked `ruff check`. Green: nothing to do. Any finding other than `I001`: it changes nothing, and the round goes on as today.
   - Every file with an `I001` must be one this branch added, or one it changed and may change. Otherwise it changes nothing.
   - It runs `ruff check --select I001 --fix` on exactly those files. It keeps the result only if the whole lint is then green, and each file's parsed code is the same once its import statements are set aside, with the same imports as before.
   - It commits as `Chronos-Role: builder`, with the message "import order only, by script", and outputs that commit as the new `before`. "Check the halt's options" uses it when it is set. The session's first push carries the commit, and `review_round_problems` stays as strict as it is.
   - The session runs the full suite after it, as today. The prompt says the script has already done this.
   - Codex's builds need nothing: its runner's review-only round doesn't run lint, and a red lint check gets a fix round.
2. **A stale record is rebuilt by its own run.** In `v2-record-merge.yml`, after a failed check or a conflict:
   - If v2-build's tip is not in the record's branch, the run fetches the tip and writes the same record again on it with `record_refresh.py`. The new commit has two parents, the old record and the tip, so the push needs no force.
   - It closes and reopens the pull request with the trigger token, because a push made with the workflow's own token starts no checks. This is that token's only new use. If the reopen fails, the record is left for the founder.
   - Then the same check-and-merge step runs again, comparing with the tip instead of the merge commit. Its rules don't change: the head is the commit this run pushed, the diff is exactly the record, and every required check passed.
   - At most three rebuilds. The job's time limit goes from 45 to 120 minutes, with 30 minutes for each wait as today.
   - If v2-build hasn't moved, a failed check is a real failure and is left for the founder at once, as today.
   - If the tip already holds the record, the run closes the pull request and ends green.
3. **A usage limit is a wait.**
   - A plain step after "Build", whenever Build failed, reads `execution_file` with `usage_limit.py`. It never prints the file, only one marker line: `chronos-usage-limit until=<UTC time>`.
   - It is a limit if the last result has `is_error` and one of these holds: its text matches `chain.LIMIT`, its `api_error_status` is 429, or a `rate_limit_event` says `rejected`.
   - The reset time comes from `resetsAt` if it falls within the next 8 days, read as seconds and then as milliseconds (the page gives no unit). Otherwise it comes from `limit_until` on the text, which waits 5 hours when it can't read a time.
   - If it isn't a limit, the step prints `chronos-model-error status=<number> reason=<terminal_reason>`, so the founder's notice says something. An expired token also ends with no cost and no model used, so that pattern alone is never treated as a limit.
   - `failed_runs` reads the marker first. A limited run holds every Claude dispatch until the reset, as B04B does for a limit it can see. It is then run again. It sends no `run-failed` notice, and its attempt doesn't count as the one retry.
   - `RERUN` logs `<run id>.<attempt>`, so each limited attempt can be re-run once. Old log lines with a plain id still count.
   - The director and the drafter already read the session's own error text, and don't change.

## Steps

1. `test_usage_limit.py` (red), Deliver 3 → green.
2. `test_record_refresh.py` (red), Deliver 2 → green.
3. `test_import_order_round.py` (red), Deliver 1 → green.
4. HANDBOOK, the whole of `v2/tests/tools/`, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **Usage limit:** output files made from the documented messages ("You've hit your session limit · resets 3:45pm", the weekly one, a 429, a `rejected` event) each give a marker with the right time. "You've used 85% of your session limit" on a run that worked gives none. An authentication error gives a model-error line and is treated as failed, as today.
- **B22B replayed:** three limited runs, one on its second attempt, give no notice and no dispatch before the reset, then one `RERUN` for the newest. A run that fails for another reason after a limited attempt still gets its one retry, then its notice.
- The output file's text never reaches the log: a made-up secret in it isn't in the step's output.
- **#255 replayed,** in a throwaway repository with a stand-in `gh`: the record written on the first merge, a second merge landing, the checks failing. One rebuild, a fast-forward push, the diff exactly the record against the tip, then the merge. With v2-build moving each time: three rebuilds, then left for the founder. With v2-build not moved: no rebuild. With someone else's commit on the branch: no rebuild and no merge.
- Two builds with neighbouring `LEDGER.md` rows, recorded at the same time, both end up recorded.
- **B50 replayed:** two test files with imports out of order: one commit, lint green, and `review_round_problems` from the new `before` is empty. No commit for each of: a second lint error; a file the branch didn't touch; an existing test file not in `may_modify_tests`; a sort that changes code other than imports.
- The two workflows run through `actionlint` and `shellcheck`, as B05F did.

**Existing tests this breaks: none expected** [Likely — read]. The nearest are `test_director.py` (the re-run tests and `RERUN_WORKFLOWS`), `test_halt_answers.py` (`test_the_workflow_hands_the_session_the_signal_and_enforces_it` needs `steps.sync.outputs.before` to stay in the halt check step), `test_facts_automation_checks.py` (job names), and `test_chain_record.py`. The first step runs them all before any code is written.

## Not in this build

Items 1 and 2 (B04H). Any other automatic lint fix: removing an unused import can change what runs. A record for a build merged while its status still said `halted` (B43's own record failed on that, 30 Dec): see the pull request's open questions.

## Halt if

- An existing test would have to change.
- Reopening the pull request with the trigger token doesn't start the required checks.
- `execution_file` is empty or missing on a real failed run. Report what the step sees.
- A limit can only be recognised by a pattern an expired token shares.

## For the gate

Every rebuilt record, every import-order commit, and every usage-limit wait since this build, with its reset time and when work started again.

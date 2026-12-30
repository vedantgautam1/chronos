```yaml
id: B04I
title: "Codex's review limit no longer blocks other builds; a Claude usage limit is a wait; import order is fixed on a review-only round"
size: M
model: opus
who: founder          # built by hand: the loop's code and workflows are 3e (V2-D57)
needs: [B04B]
ticks: 3
touches:
  - v2/tools/loop/branch_ops.py                         # import-order: check, fix, prove, commit
  - v2/tools/loop/usage_limit.py                        # new: reads the session's output file, prints one marker line
  - v2/tools/loop/chain.py                              # Codex's limit read, the hold, the re-ask; the Claude marker read
  - .github/workflows/v2-agent-build.yml                # two plain steps: import order, usage limit
  - .github/workflows/v2-loop.yml                       # RERUN logs the run and its attempt
  - docs/v2/build/HANDBOOK.md                           # "What reaches you"
  - v2/tests/tools/loop/test_codex_limit.py             # new
  - v2/tests/tools/loop/test_import_order_round.py      # new
  - v2/tests/tools/loop/test_usage_limit.py             # new
may_modify_tests: []
adds_dependencies: []
```

# B04I — Runs that stop for nothing

*The founder's instruction of 30 Dec, "the loop stops needing the founder for routine things": items 3 and 5, and first in priority a case added later that day, Codex's review limit. Item 4, the stale merge record, is B04J: all of them together would pass size M's 600 lines of tests. It doesn't need the director or B04C, so it can be built before B04H. Files touched: 9.*

## Why

**A Codex usage limit stopped every Claude build for a night** [Certain — #246, #251, #263 and the loop's logs, 30 Dec].
- Codex refused reviews at 05:28 (#246), 05:44 twice (#251), 06:01 (#263, a review it starts by itself) and 06:13 UTC (#251). Each time it posted: "You have reached your Codex usage limits for code reviews. You can see your limits in the [Codex usage dashboard](…)." **No reset time is given.**
- About two seconds earlier it set its summary comment to `"status":"failed"` for that head. `codex_state` turns every status except `completed` into "running". So from 06:13 to the last run I read, at 14:41, the loop said "#251 B46: Codex reviewing 276966e".
- It never asked again, because `asked_since_head` stayed true. B46 held the one Claude lane, so B22B and B50, both answered, waited: "clear waits; another Claude build holds the one Claude lane".
- Two traps in Codex's summary comment. On #251 it says `has_any_findings: true`, though Codex never reviewed that pull request. On #246 a refused second request turned a head Codex had reviewed at 05:17 into "failed". Only `completed` for the head is ever a review.
- OpenAI's pricing page sends people to the dashboard for the reset. It names a five-hour window on some plans and says weekly limits may also apply [Certain — read, 30 Dec]. The loop can't read the dashboard, so it can only learn of the reset by asking.

**A review-only round can't fix import order** [Certain — B50, #252, 30 Dec].
- B50 halted at 04:45. The founder answered (a), "Review:".
- That round may change only the status and the report (`review_round_problems`). The final check found the lint tool red on import order in two of B50's own test files, with 2113 tests passing, so it halted again at 05:08.
- The founder answered twice more, at 05:14 and 05:22.

**A Claude usage limit counts as a failed run** [Certain — the runs; Likely — that the cause was the limit].
- B22B's Build step failed in runs 52657469563, 52658626809 and 52663907418, starting at 01:47, 01:56 and 02:34 UTC. The founder got two "failed again after one retry" notices.
- The log shows `is_error: true`, one turn, no cost and no model used. It never shows the limit's text, because the action hides the session's output. `failed_runs` looks for that text in the log, so it can't find it.
- The action does save the full output, also when the session fails, to `$RUNNER_TEMP/claude-execution-output.json`, and sets `execution_file` [Certain — read, claude-code-action `v1`, 30 Dec].
- Even when a limit is recognised, a second attempt that hits it is reported as failed: `_failed_run` looks only at the attempt number.

**Two builds counted as in flight stopped every run of the loop** [Certain — the runs and B50's commits, 30 Dec; added the same day on the founder's instruction].
- From about 18:45 UTC every `v2-loop` run failed in "Decide": "one active loop build at a time, and B46, B50 are all active".
- B50 (#252) was parked as `ready-to-merge`. The Codex runner's CHANGELOG sync gave it a new head, 5b16b42. The marker names the exact head, so B50 was no longer parked. About then B46's halt was cleared to `building`.
- After #252 merged at 19:20 the runs still failed: a merged build counts as in flight until its record lands.

## Read first

- `branch_ops.py`: `review_resume`, `review_round_problems`, the sync's own commit. `v2-agent-build.yml`: "Bring the branch up to date" (`before`), "Build", "Check the halt's options".
- `chain.py`: `codex_state`, `_for_pull`, `parked`, `sync_waits`, `_plan`'s lane, `gather`'s `held`; `next_action.decide`'s `parked`. The comments on #246 and #251, as posted.
- `chain.py`: `failed_runs`, `run_failure`, `limit_until`, `_failed_run`, `_rerun_ids`, `_limited`.
- Claude Code's errors page (code.claude.com/docs/en/errors, "Usage limits") and the SDK's `SDKRateLimitEvent` and `SDKResultMessage`, fresh.

## Deliver

1. **Codex at its review limit: the build is held, the others go on, and the loop asks again.**
   - **Reading it.** `codex_state` returns `failed` for a failed review of the head. `gather` makes one new read, the repository's issue comments of the last 8 days. The limit is in force if the newest refusal, a comment by Codex's own account matching "usage limits for code reviews", is newer than every review Codex completed. It covers the whole repository, since the limit belongs to the account.
   - **Holding.** A Claude-built pull request in `needs_review`, with green checks, no conflict and no completed review of its head, is held while the limit is in force. The loop posts one comment on it with the marker `review-held:<head>`: "Codex is at its review limit. This build waits for its review; other builds go on. The loop asks again by itself. Nothing for you to do." It doesn't mention the founder. A new head that has never been asked about is held too, without asking.
   - **A held build is parked** (B04A). It takes no lane and stops no other build starting. A new build that needs it, or shares its files, still waits, as today. It counts as held from the run that sees the limit, before the comment is read back.
   - **It stays held after the reset, until that head is merged or replaced.** Another build may be running by then, and two unparked Claude builds stop the loop with an error [Certain — run, `next_action.decide`]. So for a held build:
     - a clean review leads to today's merge rule, or to `ready-to-merge`, whatever else is running;
     - open P0 or P1 findings lead to a fix round, which takes the lane. It waits while another build has it. When the lane is free, it goes before any `CLEAR` or new start, so it can't be pushed back for ever.
   - **Asking again.** One hour after the newest refusal, the loop posts `@codex review` on one held pull request, the oldest. If that is refused, it waits another hour. After six hours of refusals in a row it asks every three hours. Once Codex completes any review, the limit is over, and the next run asks for the others. It is the step and token of today's `REQUEST_REVIEW`.
   - **When another build merges first** and the held one's CHANGELOG conflicts, today's sync brings it up to date once the lane is free. That gives a new head, which is held or asked about by the same rules.
   - `v2-agent-build`'s own request after a finished build stays. If it is refused, the hour starts again.
   - **A review that failed with no refusal** within 2 minutes of it is asked for once more after an hour. If it fails again, the founder is told once.
   - **Never merged without the review.** No merge or `ready-to-merge` step accepts anything but `completed` for the head. That rule doesn't change.
   - Each wait is logged once as a `vendor-wait` for `codex-review`, with the time of the next ask. The name is separate from `codex`, the runner's own limit: that is a different allowance, so neither one stops the other.
   - It buys nothing. The loop has no way to buy credits and must not get one.
2. **Import order on a review-only round, fixed by a script before the session starts.** A new plain step after "Bring the branch up to date", only when its `review` output is set, with no token:
   - It runs the locked `ruff check`. Green: nothing to do. Any finding other than `I001`: it changes nothing, and the round goes on as today.
   - Every file with an `I001` must be one this branch added, or one it changed and may change. Otherwise it changes nothing.
   - It runs `ruff check --select I001 --fix` on exactly those files. It keeps the result only if the whole lint is then green, and each file's parsed code is the same once its import statements are set aside, with the same imports as before.
   - It commits as `Chronos-Role: builder`, with the message "import order only, by script", and outputs that commit as the new `before`. "Check the halt's options" uses it when it is set. The session's first push carries the commit, and `review_round_problems` stays as strict as it is.
   - The session runs the full suite after it, as today. The prompt says the script has already done this.
   - Codex's builds need nothing: its runner's review-only round doesn't run lint, and a red lint check gets a fix round.
3. **A Claude usage limit is a wait.**
   - A plain step after "Build", whenever Build failed, reads `execution_file` with `usage_limit.py`. It never prints the file, only one marker line: `chronos-usage-limit until=<UTC time>`.
   - It is a limit if the last result has `is_error` and one of these holds: its text matches `chain.LIMIT`, its `api_error_status` is 429, or a `rate_limit_event` says `rejected`.
   - The reset time comes from `resetsAt` if it falls within the next 8 days, read as seconds and then as milliseconds (the page gives no unit). Otherwise it comes from `limit_until` on the text, which waits 5 hours when it can't read a time.
   - If it isn't a limit, the step prints `chronos-model-error status=<number> reason=<terminal_reason>`, so the founder's notice says something. An expired token also ends with no cost and no model used, so that pattern alone is never treated as a limit.
   - `failed_runs` reads the marker first. A limited run holds every Claude dispatch until the reset, as B04B does for a limit it can see. It is then run again. It sends no `run-failed` notice, and its attempt doesn't count as the one retry.
   - `RERUN` logs `<run id>.<attempt>`, so each limited attempt can be re-run once. Old log lines with a plain id still count.
   - The director and the drafter already read the session's own error text, and don't change.
4. **Two builds in flight never stop the loop.** All in `chain.py`. `next_action.py` still refuses two in flight, as its tests say; `chain.py` stops handing it that state.
   - **A finished build that is only synced stays parked.** Its earlier heads count for the `ready-to-merge` and `review-held` markers if every step since was a merge of a commit on `v2-build` that differs from git's own merge in nothing but the CHANGELOG. Any other commit is new work, and it isn't parked.
   - The new head still needs green checks, Codex's review of that head, and everything else a merge needs today. If a check turns red or the review has an open P0 or P1, the fix takes the Claude lane, so it waits for a build in progress.
   - **A merged build waiting for its record is not in flight,** and not done for the builds that need it.
   - **Two in flight all the same:** the loop goes on with one, a build in progress before a finished one, then the ladder's order. The others get no Claude run, no halted build is cleared and no new build starts. The founder is told once for each pair, on the `chronos-loop` issue: which goes on, which waits and why.
   - Never two Claude builds started at once.

## Steps

1. `test_codex_limit.py` (red), Deliver 1 → green.
2. `test_usage_limit.py` (red), Deliver 3 → green.
3. `test_import_order_round.py` (red), Deliver 2 → green.
4. `test_codex_limit.py` (red), Deliver 4 → green.
5. HANDBOOK, the whole of `v2/tests/tools/`, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **30 Dec replayed,** from the comments as posted: B46 refused at 06:13, B22B and B50 halted and answered. The first run holds B46 with one comment and clears B22B. B50 waits for B22B, not for B46. Runs before 07:13 ask nothing. The next asks once, on #251.
- **The hold and the lane:** B46 held and B22B building: no error, and no second build. B46's review arrives with a P1: its fix waits for B22B, then goes before B50. It arrives clean: `ready-to-merge` at once, or the merge if `AUTO_MERGE` is on.
- **Never without the review:** for a held head, no mix of green checks, `has_any_findings` either way, `AUTO_MERGE` on and time passed gives `MERGE` or `ready-to-merge`. A head reviewed once and then "failed", as on #246, is asked about again.
- **Asking:** refusals for 12 hours give asks at hours 1 to 6, then 9 and 12, one pull request each. Two held builds: one ask, and the second only after a completed review. The refusal text posted by anyone but Codex's account changes nothing.
- A refusal on a pull request that isn't a build, as on #263, holds the builds too. A Codex-built pull request, reviewed by Claude, is never held.
- **Usage limit:** output files made from the documented messages ("You've hit your session limit · resets 3:45pm", the weekly one, a 429, a `rejected` event) each give a marker with the right time. "You've used 85% of your session limit" on a run that worked gives none. An authentication error gives a model-error line and is treated as failed, as today.
- **B22B replayed:** three limited runs, one on its second attempt, give no notice and no dispatch before the reset, then one `RERUN` for the newest. A run that fails for another reason after a limited attempt still gets its one retry, then its notice.
- The output file's text never reaches the log: a made-up secret in it isn't in the step's output.
- **B50 replayed:** two test files with imports out of order: one commit, lint green, and `review_round_problems` from the new `before` is empty. No commit for each of: a second lint error; a file the branch didn't touch; an existing test file not in `may_modify_tests`; a sort that changes code other than imports.
- **30 Dec, 18:45 replayed** through `gather`: B46 `building`, B50 synced from c6ce2da to 5b16b42: no error, B46 goes on, B50's new head is sent for review. B50 merged with no record: no error, B46 goes on. With no other build in flight, the next one starts while the record is on its way.
- **Two really in flight,** with an answered halt beside them: one dispatch, for the right one; no `CLEAR`, no start; one notice, and none on the next run. The waiting one's red check gets no fix run, whichever pull request is older.
- **What is a sync,** in a real git repository: a merge of `v2-build` that settles only the CHANGELOG is. The same merge with a code change in it, a plain commit, and a merge of a branch `v2-build` doesn't have are not.
- The two changed workflows run through `actionlint` and `shellcheck`, as B05F did.

**Existing tests this breaks: none expected.** With `codex_state` returning `failed` and the new read in `gather` tried on a copy, all 1,063 of the loop's tests passed [Certain — run, 30 Dec]; the rest is read, not run [Likely]. The nearest are `test_director.py` (the re-run tests and `RERUN_WORKFLOWS`), `test_halt_answers.py` (`test_the_workflow_hands_the_session_the_signal_and_enforces_it` needs `steps.sync.outputs.before` to stay in the halt check step), `test_facts_automation_checks.py` (job names), and `test_nothing_waits.py` (parking and the lane). The first step runs them all before any code is written.

**Size.** Deliver 4 takes the build past size M's line caps: about 402 lines of code (cap 400) and 667 of tests (cap 600). It stays in this build because the loop was down. It adds no file.

## Not in this build

Items 1 and 2 (B04H and B04L). Item 4, the stale merge record (B04J). Reading the reset time from OpenAI's dashboard. A request Codex never answers at all, with no refusal and no review: see the open questions. Any other automatic lint fix: removing an unused import can change what runs.

## Halt if

- An existing test would have to change, `next_action.py`'s refusal of two in flight included.
- Codex's refusal can't be told from a review by its account and text.
- A held build would have to be merged, or called reviewed, to get out of a wait.
- `execution_file` is empty or missing on a real failed run. Report what the step sees.
- A limit can only be recognised by a pattern an expired token shares.

## For the gate

Every Codex wait since this build: when it began, each ask, when the review came, and which builds ran meanwhile. Every Claude usage-limit wait, with its reset time and when work started again. Every import-order commit.

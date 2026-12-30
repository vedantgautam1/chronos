```yaml
id: B04K
title: "Every merge into v2-build is logged with its undo, and an automatic merge that turns v2-build red is reverted by the loop"
size: M
model: opus
who: founder          # built by hand: the loop, the guards and the workflows
needs: [B04I]         # the same files: chain.py, v2-loop.yml, HANDBOOK.md
ticks: 3
touches:
  - v2/tools/loop/revert.py                             # new: which merge, the reverse commit, the pull request
  - v2/tools/loop/chain.py                              # REVERT, and a reverted build that isn't started again
  - .github/workflows/v2-loop.yml                       # carries REVERT out; logs every merge
  - v2/tools/guards/checks.py                           # the revert/ branch kind: an exact reverse and nothing else
  - v2/tools/guards/earlier_tests.py                    # on such a branch, the tests from before that merge
  - v2/tools/guards/run_all.py                          # passes the branch kind on
  - docs/v2/build/HANDBOOK.md                           # "What reaches you", and how to undo a merge by hand
  - v2/tests/tools/loop/test_revert.py                  # new
  - v2/tests/tools/guards/test_revert_guard.py          # new
may_modify_tests: []
adds_dependencies: []
```

# B04K — The undo

*The founder's instruction of 30 Dec (V2-D69): "If v2-build goes red after an automatic merge, the loop reverts it and tells me. Every merge is logged with its undo." Split from B04H. Built after it: the founder decided on 30 Dec that a short time without automatic undo is fine. Files touched: 9.*

## Why

- Today a red v2-build stops merging and sends the founder one notice. Somebody then fixes it by hand [Certain — read, `_loop_notices`].
- **Our own checks would refuse an undo** [Certain — read]. Taking a build out removes its tests. `frozen_files` fails when an existing test file is gone, and `earlier-tests` runs the base's tests, the removed ones included. There is also no branch name for a revert: `branch_kind` refuses it.
- v2-build only takes pull requests with five green checks, and only squash merges. So the undo has to be a pull request too.

## Read first

- `chain.py`: `base_state`, `base_transient`, `_loop_notices`, `gather`'s `held`. `v2-loop.yml`: `MERGE`, `log_step`. `levels.py`: `log`.
- `guards/checks.py`: `branch_kind`, `frozen_files`, `roles`, `protected`. `guards/earlier_tests.py`.
- `v2-record-merge.yml`: how it opens a pull request whose checks start.

## Deliver

1. **Every merge is logged.** Each run compares v2-build's commits with the log and adds one line for each that isn't there: pull request, commit, who merged it, automatic or not, and `undo: git revert <commit>`. The founder's merges, records and tabs' merges are included. The first run starts from the newest commit and doesn't go back.
2. **Finding the merge to undo.** v2 failed on v2-build's head, and an automatic merge has landed since the last commit where v2 passed:
   - Its failed jobs are re-run once, whatever the cause, so that a passing fault undoes nothing.
   - Still red, with exactly one automatic merge of code or text since then: that one is undone, together with its record if that landed too.
   - Still red with more than one, or none: today's `base-red` notice, naming them. The loop doesn't guess.
3. **The undo is a pull request.** Branch `revert/<first 7 of the commit>` from v2-build's tip, made with `git revert`, one commit. It is opened with the trigger token, as record pull requests are, because the workflow's own token starts no checks. It is squash-merged by the script once the five checks pass on that head, although v2-build is red. This is the only merge allowed then.
4. **The guards accept an exact undo and nothing else.** On a `revert/` branch they work out the reverse of the named commit themselves and compare whole trees. Any other difference fails, one byte included. The commit must be an automatic merge in v2-build's history. Only then may `frozen_files` see tests go, and `earlier-tests` runs the tests as they were before that merge. A `revert/` branch can't undo anything the founder merged.
5. **Telling the founder,** once: what was undone, which check failed with its last error line, the link, and whether v2-build is green again. If the undo has a conflict, fails its checks or doesn't turn v2-build green: one alert, merging stays stopped, and there is no second undo.
6. **A build that was undone isn't started again.** It is held, and anything that needs it waits, until the founder says how to go on. Its branch is left as it is.
7. **HANDBOOK:** how to undo any merge by hand from its log line.

## Steps

1. `test_revert_guard.py` (red), the guards → green.
2. `test_revert.py` (red), `revert.py` and `chain.py` → green.
3. `v2-loop.yml`, run with a stand-in `gh`. HANDBOOK.
4. The whole of `v2/tests/tools/`, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **In a throwaway repository:** a build with a new test merges by itself and v2 turns red. One re-run, then a revert pull request whose tree equals the tree before the merge, then a merge and one notice. With its record merged after it: both undone. With a founder's merge after it: that one stays.
- A re-run that passes: nothing undone. Two automatic merges since green: a notice, no undo. A founder's merge that turned it red: a notice, no undo. A conflict: an alert.
- **The guards:** an exact undo passes. Each of these fails: one more byte; a second file; a commit that isn't in the history; one the founder merged; a new test removed under another branch name.
- An undone build gives no `START_BUILD`, `RESUME_BUILD` or `RECORD`, and a build that needs it waits.
- The log gains one line per merge, never two for the same commit, and each line's undo command works in the throwaway repository.
- `test_nothing_waits.py` and `test_director.py` ("base-red") pass unchanged: with no automatic merge since green, the notice is today's.

**Existing tests this breaks: none expected** [Likely — read]. The nearest are those two and `test_guards.py`'s `branch_kind` and `frozen_files` cases. The first step runs them before any code is written.

## Not in this build

Any wider merge rule (B04H). Undoing a merge made by the founder. Bringing an undone build back: that is by hand, the first time.

## Halt if

- An existing test would have to change.
- The guards can't prove an exact reverse by comparing trees.
- A revert pull request's checks don't start with the trigger token.

## For the gate

Every undo, with the failure that caused it. Any time v2-build was red and the loop didn't undo, and why.

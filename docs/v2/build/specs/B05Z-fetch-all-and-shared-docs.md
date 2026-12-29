```yaml
id: B05Z
title: "The Codex service fetches every branch before each run; COMPONENTS.md and BUILD_NOTES.md no longer stop the two builders running side by side; a finished Codex build with a CHANGELOG-only conflict is brought up to date by itself"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop and the VPS setup (23 Dec)
needs: [B05Y]
ticks: 2
touches:
  - v2/tools/loop/vps/chronos-codex.service           # the first ExecStartPre line
  - docs/v2/build/HANDBOOK.md                         # §2A: what the fetch is for; replacing the 23 Dec drop-in
  - v2/tools/loop/next_action.py                      # RECORD_FILES gains two paths
  - v2/tests/tools/loop/test_fetch_and_shared_docs.py   # new
  - v2/tools/loop/chain.py                            # Pull.conflict; the conflict notice (Claude-built)
  - v2/tools/loop/codex_runner.py                     # the sync rule and round (Codex-built)
  - v2/tests/tools/loop/test_review_ready_conflicts.py  # new
may_modify_tests: []
adds_dependencies: []
```

# B05Z — fetch every branch; two shared documents; finished builds kept mergeable

*Asked for by the founder on 23 Dec; part 3 added the same day, after B22 stalled. The id was reserved for the tester Postgres spec (#183, closed and deferred on 22 Dec); that spec gets a new id if it is ever revived. The founder's rule from 23 Dec: after B05Z, no more build-system builds unless one blocks a Chronos build.*

## Why

- **B22 sat for a day on a halt that was already cleared** [Certain — read, 23 Dec]:
  - `chronos-codex.service` fetches only `v2-build` before each run.
  - `facts.py` reads each build's status file (`_build`) and each lock's tip (`_locks`) from the runner's local `refs/remotes/origin/<branch>`. Only `ls-remote` (which branches exist) is live.
  - The runner's copy of `claude/b22` was last updated by its own halt push (31329fc, 22 Dec 15:33). The loop cleared the halt on GitHub (5ed6452, 16:22), which the runner never fetched. So every run printed `NONE: B22 is halted and waiting for you to clear it`.
  - The same goes for lock branches, and for any build branch the GitHub side changes after the runner's last push to it (review files, clears).
  - **Fixed on the VPS by hand, 23 Dec:** a drop-in, `/etc/systemd/system/chronos-codex.service.d/fetch-all.conf`, adds `ExecStartPre=/usr/bin/git fetch -q --prune origin +refs/heads/*:refs/remotes/origin/*`. B22 resumed on the next run (tick 2, 9f4ad92). This build puts the line in the repo's unit, so a fresh install has it and the drop-in can go.
- **The two builders mostly take turns** [Certain — read]:
  - `next_action._shared` keeps a Claude build and a Codex build from being in flight together when their specs' `touches` share a path. Only `RECORD_FILES` don't count: the CHANGELOG, LEDGER, status files and reports.
  - Nearly every spec also lists `docs/v2/COMPONENTS.md`, and many list `docs/v2/BUILD_NOTES.md`. So B14 can't start while B22 is in flight (both list BUILD_NOTES.md), and while B16 or B17 is in flight every Claude build but B21 waits on COMPONENTS.md.
  - Builds only add their own section to these two documents, so a clash is a merge of two added sections, like the CHANGELOG's.

- **A finished build stalls on a CHANGELOG conflict** [Certain — read, 23 Dec]:
  - B22 reached `needs_review` at fee0d07. B11 and B05V had merged meanwhile, each adding a CHANGELOG entry, so the pull request conflicted with v2-build.
  - GitHub runs no `pull_request` workflows on a conflicting pull request. Only the push-triggered `tests` job ran on fee0d07, the required checks never started, and the Claude review waits for green checks. B22 sat until the founder had v2-build merged in by hand (0712fa2).
  - `branch_ops.sync` already does the right merge: it resolves a CHANGELOG-only conflict (`resolve_changelog`, both entries, newest first) and halts on any other conflict. But it runs only before a build or fix round, and a finished build gets no round.
  - **Who can push the merge** [Certain — the workflow runs on claude/b22 and claude/b11]: the VPS runner's pushes start the required checks (every Codex push so far). The GitHub loop's own token doesn't: its pushes 5ed6452 and 5d05aed left the checks `action_required` or failed. **The founder's decision, 23 Dec:** Codex-built pull requests are merged automatically on the VPS. A Claude-built one gets a plain notice instead, and no token's use is widened.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/vps/chronos-codex.service`; `docs/v2/build/HANDBOOK.md` §2A steps 6 and 8.
- `v2/tools/loop/facts.py`: `gather`, `_locks`, `_build`.
- `v2/tools/loop/next_action.py`: `RECORD_FILES`, `_shared`, `_shares_paths`.
- `v2/tests/tools/loop/test_two_builders.py`: `test_shared_paths_wait`, `test_the_record_files_do_not_count`.
- `v2/tools/loop/branch_ops.py`: `sync`, `resolve_changelog`, `_halt`.
- `v2/tools/loop/chain.py`: `Pull`, `gather`, `_for_pull`, `_for_codex_pull`, `_notice`. `v2/tools/loop/codex_runner.py`: `work_for`, `run_round`, `main`.
- `.github/workflows/v2-loop.yml`, the Act step: a NOTIFY whose notice it doesn't know posts the step's `text` (no change needed there).

## Deliver

1. **The unit fetches every branch.** The first `ExecStartPre` line becomes:
   `ExecStartPre=/usr/bin/git fetch -q --prune origin +refs/heads/*:refs/remotes/origin/*`
   - It replaces the `v2-build`-only fetch, which it covers. The checkout, clean and `uv sync` lines after it don't change.
   - `--prune` drops copies of branches deleted on GitHub, so a deleted lock can't read as held.
   - The comment above it says why: the loop reads build and lock branches from `origin/*`.
2. **HANDBOOK §2A:**
   - one sentence at step 6 saying the unit fetches every branch, and why;
   - a short "Replacing the 23 Dec drop-in" note: after this build merges, copy the unit again, delete `/etc/systemd/system/chronos-codex.service.d/fetch-all.conf`, `daemon-reload`, and check with `systemctl cat chronos-codex.service | grep -c "git fetch"`, which must print 1.
3. **`RECORD_FILES` gains `docs/v2/COMPONENTS.md` and `docs/v2/BUILD_NOTES.md`.** The name stays, so no caller changes. Its comment says these two are shared documents that builds only add sections to. Nothing else in `next_action.py` changes.
4. **A new test file, `test_fetch_and_shared_docs.py`** (red first):
   - the unit's first `ExecStartPre` is exactly the line in Deliver 1, and no line fetches only `v2-build`;
   - a Claude build and a Codex build whose touches share only `docs/v2/COMPONENTS.md` and `docs/v2/BUILD_NOTES.md` both start;
   - two builds that share those two files **and** one source path still wait (the exemption is for those two files, nothing wider);
   - the HANDBOOK names the drop-in's path and the `grep -c` check.

5. **`Pull.conflict`** (`chain.py`): `none | changelog | other | unknown`, default `none`. `gather` fills it for each build pull request with `git merge-tree --write-tree --name-only --no-messages origin/v2-build origin/<branch>` in `repo_dir`:
   - exit 0 → `none`; exit 1 with exactly `docs/v2/CHANGELOG.md` conflicted → `changelog`; exit 1 with anything else → `other`;
   - any other exit, or no `repo_dir` → `unknown`, which changes nothing anywhere.
6. **Codex-built, `needs_review`, `changelog` or `other`: the runner brings it up to date** (`codex_runner.py`).
   - `work_for` gets a first rule, `sync`, for a Codex pull request in `needs_review` whose conflict is `changelog` or `other`.
   - A sync round uses **no tick** and is never stopped by the tick limit. It never starts Codex and never runs the tester.
   - It takes the lock, calls `branch_ops.sync(repo, build, "sync")`, and on `merged` pushes the merge commit under the lock, then releases it. For a CHANGELOG-only conflict that is the end: the push starts the checks, and the Claude review follows as now.
   - On any other conflict, `sync` itself writes the halt and pushes it (its existing behaviour, `_halt`), so **every other conflict still halts**, with the founder's notice as for any halt.
   - The log line says which: `B22: brought up to date with v2-build (CHANGELOG only), no tick` or `B22: conflicts with v2-build in <n> file(s): halted`.
7. **Claude-built, `needs_review`, `changelog` or `other`: one notice per head** (`chain.py`, `_for_pull`), before the checks are looked at.
   - The notice kind is `conflict`. Its text, for `changelog`: "#N (B…) can't run its checks: its CHANGELOG entry conflicts with v2-build. Merging v2-build into the branch fixes it (keep both entries, newest first)." For `other`: "#N (B…) conflicts with v2-build in files other than the CHANGELOG, so its checks can't run. It needs a merge by hand."
   - After the notice the pull request waits, as it does for pending checks. Nothing is pushed.
   - `_for_codex_pull` reads a conflict as waiting: "conflicts with v2-build; Codex's runner brings it up to date (B05Z)".
8. **A second new test file, `test_review_ready_conflicts.py`** (red first):
   - `conflict_with_base` on real temporary repositories: no conflict → `none`; CHANGELOG only → `changelog`; CHANGELOG and a code file → `other`; a missing ref → `unknown`;
   - `work_for` gives `sync` for a Codex pull request in `needs_review` with `changelog`, even with every tick used, and gives nothing new for `none` or `unknown`;
   - a sync round on real temporary repositories: CHANGELOG only → one merge commit with both entries, newest first, pushed, the status file's ticks unchanged, Codex not called; another file conflicted → the status is `halted` with the conflict options, and nothing else is pushed;
   - `chain.decide`: a Claude pull request in `needs_review` with `changelog` → one NOTIFY `conflict` whose text names the CHANGELOG; the same head again → no second notice; `none` → the step it gives today.

## Tests this change breaks

None [Certain — run, 23 Dec]: with Deliver 1 and 3 applied to v2-build at 2dadc5c, the 801 tests in `v2/tests/tools` pass. With a sketch of Deliver 5–7 applied to v2-build at 3df69b0 (`Pull.conflict` with its default, the merge-tree read in `gather`, the `sync` rule first in `work_for`, the notice in `_for_pull`), the 660 loop tests pass: every test builds `Pull` by keyword, so a new field with a default changes none of them, and the gather tests have no build pull requests, so no merge-tree read runs. No test pins the fetch line. `test_the_record_files_do_not_count` checks four paths still don't count, and they still don't. `test_shared_paths_wait` uses source paths only. So `may_modify_tests` is empty.

## Not in scope

- The tester's missing Postgres (the deferred spec).
- Fetching inside `facts.gather` itself. The GitHub workflows check out every branch already; only the VPS unit didn't.
- Who builds what (a separate spec moves B21 to Codex).
- An automatic merge for Claude-built pull requests. The founder chose a notice on 23 Dec, because the loop's own token can't start the checks.
- A conflict while a build is still being built: `sync` already handles that before every round.

## Done when

- The new tests failed first and pass; the rest of the suite, ruff and the guards pass.
- The report quotes the old and new fetch line and `RECORD_FILES`.
- The report shows one sync round on a real repository: the merge commit, the ticks unchanged, and the checks starting on the pushed head.
- The founder copies the unit to the VPS and removes the drop-in (HANDBOOK note). Until then the drop-in's extra fetch is harmless: it fetches the same refs twice.

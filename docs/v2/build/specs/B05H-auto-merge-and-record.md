```yaml
id: B05H
title: "The loop's merge end: an auto-merge switch (off by default), the record dispatches the next build, the record-merge fixes"
size: M
model: opus
who: founder          # run by hand: it changes founder-owned workflows and rule 6
needs: [B05G]
ticks: 3
touches:
  - .github/workflows/v2-loop.yml
  - .github/workflows/v2-record-merge.yml
  - v2/tools/loop/chain.py
  - v2/tests/tools/loop/test_chain_merge.py   # new file (amended 15 Dec): test_chain.py is B05G's and frozen
  - docs/v2/build/HANDBOOK.md
may_modify_tests: []
adds_dependencies: []
```

# B05H — the loop's merge end

*Founder priority, 15 Dec 2026, requirements 2c, 6 and 8 (B05G does the rest; see its header for why there are two builds). README rule 6 is amended in this spec's pull request, for the auto-merge switch only.*

*Amended 15 Dec 2026 (founder-approved), before the build started:*
- *Deliver 4 and check 8 are added: Codex's P2 on #108 (`v2-loop.yml:169`), which was left unfixed when B05G merged.*
- *`touches` names a new test file, `test_chain_merge.py`, in place of `test_chain.py`. B05G's merge put `test_chain.py` on `v2-build`, so `frozen_files` freezes it, and `may_modify_tests` is empty.*

## Why

After B05G the loop runs by itself up to "ready to merge", and the founder merges. Three gaps remain.

1. **The next build waits for the heartbeat.** After a merge is recorded, nothing dispatches the next build. The heartbeat finds it within 45 minutes (requirement 2c).
2. **A merge needs the founder, even for a small build with nothing to discuss.** The founder wants a switch, off by default, under which the loop merges such a build itself, within strict limits (requirement 6).
3. **`v2-record-merge` has two known faults** (requirement 8):
   - **It passes "already merged" whatever the Merged cell says.** From B06 on, the build branch writes its own `merged` status before the merge, with a placeholder Merged cell. The workflow ends green and leaves the placeholder. That happened on #84 (B09) and #83 (B06), and both needed a hand `doc/` PR (#100, #103) [Certain — run, 15 Dec].
   - **One concurrency group for all builds:** GitHub keeps one pending run per group and cancels older pending ones, so three merges close together lose a record (Codex P2 on #95) [Certain — read, GitHub's concurrency documentation; Codex on #95].

**A merge made with `GITHUB_TOKEN` starts no `pull_request` workflow**, so `v2-record-merge` wouldn't run after an automatic merge. The merge step has to dispatch it [Certain — read, docs.github.com, "GITHUB_TOKEN", 15 Dec].

## Read first

- `docs/v2/build/specs/README.md`, rule 6 as amended by this spec's pull request.
- `docs/v2/build/specs/B05F-agent-build-from-b13.md`, `B05G-continuous-loop.md`.
- `.github/workflows/v2-record-merge.yml`, `.github/workflows/v2-loop.yml`, `v2/tools/loop/chain.py`, `.github/CODEOWNERS`.

## Deliver

1. **The auto-merge switch** (requirement 6), in `chain.py` and `v2-loop.yml`.
   - **Off by default.** It is on only when the repository variable `AUTO_MERGE` is exactly `on`. Anything else, unset included, is off.
   - **When on,** B05G's `LABEL ready-to-merge` step becomes `MERGE` only if all of these hold, each read fresh for the head commit at merge time:
     - all five required checks passed on the head;
     - Codex completed a review **of the head commit**, and Codex left **zero** inline review comments on that commit, of any severity;
     - the build's ladder size is `S` or `M`;
     - **no founder-owned path** is touched. Founder-owned means: the last matching line of `v2-build`'s `.github/CODEOWNERS` for that path names an owner. The changed paths come from the pull request's file list. A list that can't be read counts as touched.
   - **Otherwise:** label `ready-to-merge` and notify, as in B05G, with the notice naming which condition failed.
   - **The merge:**
     - it is `gh pr merge --squash --match-head-commit <head sha>` with `GITHUB_TOKEN`;
     - then it dispatches `v2-record-merge` (Deliver 3) for that pull request number;
     - then it notifies "merged automatically", with the sha.
   - **README rule 6 amendment** (in this spec's pull request): the loop may squash-merge a `claude/*` pull request only under `AUTO_MERGE=on` and only within these four conditions.
2. **The record dispatches the next step** (requirement 2c). When `v2-record-merge` succeeds, it merges its record PR or finds nothing to do, and its last step runs `gh workflow run v2-loop.yml --ref v2-build`. On failure it doesn't dispatch, and B05G's chain-step-failed notice applies.
3. **`v2-record-merge.yml` fixes** (requirement 8).
   - **a. Also on `workflow_dispatch`,** with input `pr`. The gate checks the PR is merged, came from `claude/*` in this repository, and was merged into `v2-build`. Otherwise it stops red.
   - **b. "Already merged" passes only if the Merged cell holds a real time** (`YYYY-MM-DD HH:MM`, with any footnote mark after it).
     - If the status reads `merged` and the cell holds anything else, the run opens the record pull request with **only** that cell filled. It uses the squash commit's committer time in UTC, keeps the cell's footnote mark, and has the same merge limits as B05F.
     - The diff check accepts exactly that one-cell diff in this case.
   - **c. Per-build concurrency:** the group becomes `v2-record-merge-<build id>`, taken from the head ref or the dispatched PR. Records for different builds never cancel each other.

4. **A draft is never labelled ready-to-merge** (Codex P2 on #108, `v2-loop.yml:169`). If the agent run's 20-minute wait for checks runs out, it leaves the PR a draft, and every fix round turns it back into one. B05G's chain then asks Codex and labels it without clearing the draft. So, in `v2-loop.yml`:
   - **the step** runs `gh pr ready <n>` with `GITHUB_TOKEN` (the workflow's own token, never the trigger token) before the `@codex review` comment in the `REQUEST_REVIEW` path, and before the label in the `LABEL` path, and before the merge in Deliver 1's `MERGE` path;
   - **on a PR that's already ready,** it does nothing harmful. `gh pr ready` on a ready PR exits 0.
   - **If it fails,** the step fails. Nothing is labelled or merged, and B05G's chain-step-failed notice applies.

## Steps

1. **The checks first** (script plus `test_chain.py` additions); run against `v2-build` with B05G merged: they fail.
2. **Deliver 3** (record-merge fixes). Checks 4–6 pass.
3. **Deliver 2.** Check 3 passes.
4. **Deliver 1 and Deliver 4.** Checks 1, 2 and 8 pass.
5. **The handbook:** the switch, how to turn it on and off, and its four conditions.
6. **Finish:** report, CHANGELOG and status in the last commit.

## Known answers and checks

1. **`chain.py`'s merge gate, unit-tested.** Each test, given the facts, expects one result:
   - switch off → label;
   - on with every condition met → merge;
   - each condition failing on its own → label, naming that condition;
   - a P3-only Codex comment → label (zero comments of any severity);
   - a Codex review of an older commit → label;
   - a path under `/.github/` → label;
   - a path under `/v2/src/chronos2/` → allowed (no owner in CODEOWNERS);
   - `v2/pyproject.toml` → label;
   - an unreadable file list → label.
2. **`v2-loop.yml` merge path, dry-run with a stub `gh`:**
   - switch on, all conditions met: exactly `pr merge --squash --match-head-commit <sha>`, then `workflow run v2-record-merge.yml -f pr=<n>`, then one notice;
   - switch off: label and notice, no merge.
3. **Record success dispatches the loop:** dry-run of the record job ending green shows `workflow run v2-loop.yml`. Ending red shows none.
4. **The placeholder case,** dry-run with a stub `gh` and a throwaway repository:
   - status `merged`, cell `the squash commit's time ♦` → a record PR whose diff is that one cell, now `2026-12-15 17:24 ♦`;
   - cell already a real time → "nothing to do", green, no PR.
5. **Dispatch input:** `pr` of an unmerged PR, a `doc/*` PR, or a PR into `main` each stop red at the gate with no further call.
6. **Concurrency:** the group expression gives `v2-record-merge-B06` for a `claude/b06` merge and for `-f pr=83`. actionlint is clean.
7. **actionlint and shellcheck are clean;** guards pass locally; the full suite passes.
8. **Draft PRs are marked ready first,** dry-run with a stub `gh` that logs the token of each call:
   - `REQUEST_REVIEW` path: `pr ready <n>` with `GITHUB_TOKEN`, then the `@codex review` comment with the trigger token, in that order;
   - `LABEL` path: `pr ready <n>`, then the label, then the notice;
   - `MERGE` path: `pr ready <n>` before `pr merge`;
   - `pr ready` failing: no label, no comment, no merge, and the step ends red.

## Not in this build

- Any change to the five required checks, the ruleset or CODEOWNERS.
- Merging anything when `AUTO_MERGE` isn't `on`, or anything outside `claude/*` and B05F's record PRs.
- Turning the switch on. That is the founder's decision, in the repository settings.

## Halt if

- GitHub refuses `GITHUB_TOKEN`'s squash merge of a `claude/*` PR that meets all four conditions. That would mean the ruleset needs a change, which is the founder's.
- The CODEOWNERS rule can't be computed exactly as GitHub does (last match wins) for a path in the tests.
- Code goes over the M cap of 400 lines. The estimate is about 250. Raise it as soon as it's clear.

## For the gate

`HANDBOOK.md`: the auto-merge switch, and that the loop marks a draft ready before asking Codex, labelling or merging. The report lists the four conditions, with the test that covers each failing on its own.

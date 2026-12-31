```yaml
id: B04L
title: "A fix names the finding it fixes, so a fixed P0/P1 no longer halts a finished build; drafted specs are reviewed by the director, not Codex"
size: M
model: opus
who: founder          # built by hand: the loop's code and workflows
needs: [B04H]         # the director's review of a text pull request
ticks: 3
touches:
  - v2/tools/loop/chain.py                              # the settled-finding rule; draft_step without Codex
  - v2/tools/loop/drafter.py                            # a draft goes through B04H's review
  - v2/tools/loop/codex_runner.py                       # the Fixes-finding line in Codex's fix round
  - .github/workflows/v2-agent-build.yml                # fix-review: the thread ids, and the Fixes-finding line
  - docs/v2/build/HANDBOOK.md                           # who reviews what
  - v2/tests/tools/loop/test_settled_findings.py        # new
  - v2/tests/tools/loop/test_drafter.py                 # may_modify: the tests listed below
  - v2/tests/tools/loop/test_text_pulls.py              # may_modify: one case, below
may_modify_tests:
  - v2/tests/tools/loop/test_drafter.py                 # the tests that expect Codex to review a drafted spec
  - v2/tests/tools/loop/test_text_pulls.py              # its one case for a drafted spec: read, marked as a draft
adds_dependencies: []
```

# B04L — Named findings, and no Codex on specs

*The founder's instructions of 30 Dec: "a fix must name the finding it fixes: yes", and "Codex reviews code; the director reviews specs and plans" (V2-D69). Split from B04H to stay in size. Files touched: 8.*

## Why

**A fixed finding still halts the build** [Certain — #243, 30 Dec]. Codex reviewed B43's head `3d73759` at 01:37 and 01:40 UTC: "Didn't find any major issues". At 01:40 the loop halted B43 with "4 open Codex P0/P1 finding(s)". All four were fixed, in `72f5a42` and `adc0a43`.
- `settled_threads` settles a finding only if GitHub calls it outdated, meaning its lines moved. Two of the four were fixed elsewhere in `run.py`, so their lines didn't move.
- Those two also made the review count as "not clean" in `_pull`, which kept the two outdated ones open.
- The four were resolved by hand at 03:55. The spec fix written for that halt, #248, was not needed.

**B04C asks Codex to review every drafted spec** [Certain — read, #246]. V2-D69 gives specs to the director. A Codex review spent on a spec is one the code doesn't get: on 30 Dec the limit stopped every Claude build for a night (B04I).

## Read first

- `chain.py`: `settled_threads`, `_pull`, `THREADS`, `draft_step`, `draft_pulls`. `drafter.py`: `founders`. B04H as merged.
- `v2-agent-build.yml`: "Fix-review: collect open Codex P0/P1 findings" and the fix-review prompt. #243's threads.

## Deliver

1. **A fixed finding is settled when the fix names it** (the founder's answer, 30 Dec)**.**
   - A fix round adds one line per finding it fixed to the fixing commit's trailer block: `Fixes-finding: <thread id>`. "Fix-review: collect" gives the session each thread's id, and Codex's runner does the same.
   - An unresolved P0 or P1 whose lines didn't move counts as settled only if all of these hold:
     - its first comment was made on an earlier commit of this branch, not on the head;
     - a commit after that one, on the branch, names it in `Fixes-finding` and changes the file the finding is on;
     - the same vendor completed a review of the current head;
     - no unresolved P0 or P1 by that vendor was raised on the current head.
   - "The review is clean" in `_pull` no longer counts findings settled this way, so an outdated one isn't held open by them.
   - A settled finding goes through today's `RESOLVE`, and the log line names the commit that fixed it.
   - A finding with no fix named stays open and blocks, even if Codex didn't repeat it. Codex saying nothing is never proof by itself.
   - Same rule for Claude's findings on Codex's builds (`claude_blocking`).
2. **`THREADS`** also reads the first comment's `originalCommit { oid }`. A thread without it counts as open.
3. **A drafted spec is reviewed by the director.** `draft_step` no longer gives `ask`. A draft goes through B04H's review instead, and it is rewritten once when that says `fix`. `SPEC_DRAFTING` keeps its three values: under `review` the founder still approves each draft, and under `auto` B04H's merge rule applies.
4. **HANDBOOK:** Codex reviews Claude's code, Claude reviews Codex's code, and the director reviews specs, plans and docs.

## Steps

1. `test_settled_findings.py` (red), Deliver 1 and 2 → green.
2. The changed tests in `test_drafter.py` (red), Deliver 3 → green.
3. HANDBOOK, the whole of `v2/tests/tools/`, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **B43 replayed:** four P1 threads as on #243 (two outdated, two not), Codex clean on `3d73759`, and the fixing commits naming all four: 0 blocking, 4 settled, no halt. The same without the `Fixes-finding` lines: 4 blocking, as today.
- Still blocking, one case each: a finding raised on the head; one named only by a commit older than it; one whose naming commit doesn't change its file; one named by a commit that isn't on the branch; Codex's review running or on an older head; another new P1 open on the head; a thread with no `originalCommit`.
- A drafted spec never gives an `@codex review` comment, in any mode.
- A drafted spec can never be merged through the text route, whatever its review or the founder's letters say. With `SPEC_DRAFTING` set to `review`, it always waits for the founder. `Easier to pass: unsure` from the director's review sends it to the founder, as Codex's did.

**Existing tests this breaks** [Likely — read, on #246's branch; B04C isn't merged yet]. All are in `test_drafter.py`, and each expects Codex on a draft:
- `test_one_review_request_per_spec_pull_request`
- `test_codex_not_answering_brings_it_to_the_founder`
- `test_a_codex_review_that_never_finishes_reaches_the_founder_too`
- `test_serious_findings_are_revised_once_then_the_founders`
- `test_with_the_app_the_draft_is_a_pull_request_and_codex_is_asked_once`
- `test_a_rewrite_goes_on_the_same_branch_and_codex_is_not_asked_again`

And one outside it [Certain — run, 31 Dec]: `test_text_pulls.py`'s case for `spec/b60-draft` in `test_text_branches_of_this_repository_only`. B04H's review reads only what `text_pulls` returns, so a drafted spec is now read there, marked as a draft. The case expects exactly that, and the test still checks that only this repository's text branches are read.

The first step runs the file with `ask` removed and lists the exact ones. Each keeps its point, with the director as the reviewer, and none is dropped. Names with "codex" in them change one for one (B04F).

## Not in this build

Turning `SPEC_DRAFTING` on. Any change to who reviews code.

## Halt if

- A test outside `test_drafter.py` would have to change, or one in it would become weaker.
- A finding's id can't be put in the commit, or `originalCommit` is empty on real threads.

## For the gate

Every finding settled by a named fix, with the finding and the commit, for a person to read ten of them. Every drafted spec, with the director's review.

```yaml
id: B04H
title: "The loop merges a halt's spec fix itself when it isn't level 3, and a fixed P0/P1 finding no longer halts a finished build"
size: M
model: opus
who: founder          # built by hand: it changes what merges without the founder (3c, 3e, V2-D57)
needs: [B04C, B04F, B04I]   # B04C: same files, chain.py and HANDBOOK.md; B04F: two parametrized cases are renamed; B04I: Codex's review limit
ticks: 3
touches:
  - v2/tools/loop/chain.py                              # the spec-fix rule; the settled-finding rule; what each reads
  - v2/tools/loop/levels.py                             # spec_header_problems: what a spec fix may change in its header
  - .github/workflows/v2-loop.yml                       # SPEC_MERGE's text when the script, not the founder, merges
  - .github/workflows/v2-agent-build.yml                # fix-review: the thread ids, and the Fixes-finding line
  - v2/tools/loop/codex_runner.py                       # the same line in Codex's fix round
  - .github/CODEOWNERS                                  # two lines, below; and the comment that lists the specs
  - docs/v2/build/HANDBOOK.md                           # "What reaches you": which spec changes still come
  - v2/tests/tools/loop/test_spec_fix_merge.py          # new
  - v2/tests/tools/loop/test_settled_findings.py        # new
  - v2/tests/tools/guards/test_codeowners.py            # may_modify: one row
  - v2/tests/tools/loop/test_chain_merge.py             # may_modify: one row
may_modify_tests:
  - v2/tests/tools/guards/test_codeowners.py            # OWNED: B06-stats-core.md becomes specs/README.md
  - v2/tests/tools/loop/test_chain_merge.py             # B10-trial-ontology.md is no longer owned: True becomes False
adds_dependencies: []
```

# B04H — Spec fixes that merge themselves, and findings that are really fixed

*The founder's instruction of 30 Dec: "the loop stops needing the founder for routine things", items 1 and 2. Items 3 and 5 are B04I, and item 4 is B04J. All five together would pass size M's 600 lines of tests, and these two change what can merge without the founder, so they are reviewed apart. Files touched: 11.*

## Why

**A halt's spec fix always waits for the founder** [Certain — read]. `_for_spec` in `chain.py` merges one only on the founder's letter (a). With the director on, a reviewed spec fix below level 3 gets one `spec-ready` notice, and nothing merges it. GitHub would refuse anyway, because `.github/CODEOWNERS` gives every spec to the founder. On 30 Dec, #253 (B46) and #254 (B22B) waited for the founder until 05:07 and 05:08 UTC.

**Nobody asks Codex to review a spec fix** [Certain — read]. `REQUEST_REVIEW` exists only for builds. #248, #253 and #254 have no Codex comment or review. Without that, the rule below would never fire.

**A fixed finding still halts the build** [Certain — #243, 30 Dec]. Codex reviewed B43's head `3d73759` at 01:37 and 01:40 UTC: "Didn't find any major issues". At 01:40 the loop halted B43 with "4 open Codex P0/P1 finding(s)". All four were fixed, in `72f5a42` and `adc0a43`.
- `settled_threads` settles a finding only if GitHub calls it outdated, meaning its lines moved. Two of the four were fixed elsewhere in `run.py`, so their lines didn't move.
- Those two also made the review count as "not clean" in `_pull`, which kept the two outdated ones open.
- The four were resolved by hand at 03:55. The spec fix written for that halt, #248, was not needed.

## Read first

- `chain.py`: `SpecPull`, `_for_spec`, `spec_pulls`, `spec_review`, `merge_blocker`, `settled_threads`, `_pull`, `THREADS`, `_plan`. `levels.py`: `level_of`, `hard_matches`.
- `v2-loop.yml`: `SPEC_MERGE`, `REQUEST_REVIEW`, "Ask Codex". `v2-agent-build.yml`: "Fix-review: collect open Codex P0/P1 findings" and the fix-review prompt.
- `test_nothing_waits.py` ("the founder's case") and `test_director.py` ("spec changes that answer a halt"). Neither file changes.
- B04B's spec, "The code-owner rule"; B04F's spec (the rename rule); #243's threads.

## Deliver

1. **A spec fix merges by itself** when every line here holds. One that can't be read counts as not holding.
   - The `DIRECTOR` switch is on.
   - The branch is `spec/<id>-answer-<letter>-<head7>`, in this repository. That build's pull request is halted, its head starts with `<head7>`, and the recorded answer (founder's or director's) is `<letter>`. This keeps out a stale fix, such as #248.
   - The diff changes one file: that build's own existing spec, `docs/v2/build/specs/<ID>-*.md`. A fix that also changes `LADDER.yaml` or any other file waits for the founder.
   - `levels.level_of` gives less than 3, which already needs Codex's "Easier to pass: no" on this head.
   - **The spec's header stays inside its limits** (`levels.spec_header_problems(old, new)`, empty when fine). Only `touches` and `may_modify_tests` may change, and no path added to either matches a level 3 hard path. The level script sees only the spec's own path, so without this a fix could give a build a protected file.
   - Codex completed its review of the head, with no unresolved P0 or P1. All five required checks pass on the head. v2-build is green.

   The step is today's `SPEC_MERGE` with `by="script"`, level 2, logged with how to undo it. The founder's letters work as today. A fix that fails a line falls through to today's `spec-ready` or alert, and the notice names the line that failed.
2. **The loop asks Codex to review a spec fix.** With the director on, a `spec/<id>-answer-*` pull request with no Codex review of its head and no request since that head gets one `REQUEST_REVIEW`. It goes through the existing "Ask Codex" step, and it isn't sent while B04I says Codex is at its review limit. The `spec-unreviewed` notice stays for a request that brings no review within the hour.
3. **`.github/CODEOWNERS`**, at the end of the file, B04B's proposed lines word for word:
   ```
   # V2-D57: single build specs need no code-owner review; the level script and the review question decide
   /docs/v2/build/specs/B*.md
   ```
   The comment above that lists what stays the founder's says "the specs' README" instead of "the specs". `README.md`, the ladder, the blueprint, the cards and the gates keep their owner.
4. **A fixed finding is settled when the fix names it** (the founder's answer, 30 Dec)**.**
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
5. **`THREADS`** also reads the first comment's `originalCommit { oid }`. A thread without it counts as open.
6. **HANDBOOK:** the "A spec change to approve" row says which spec fixes still reach the founder, and how to undo one that merged by itself (revert its commit).

Existing names this build changes: `settled_threads`, `SpecPull`, `_for_spec`, `spec_pulls`, `THREADS`. New arguments and fields have defaults, so today's callers and tests keep working.

## Steps

1. `test_settled_findings.py` (red), Deliver 4 and 5 → green.
2. `test_spec_fix_merge.py` (red), Deliver 1 and 2 → green.
3. CODEOWNERS and its two rows. HANDBOOK. The whole of `v2/tests/tools/`.
4. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **B43 replayed:** four P1 threads as on #243 (two outdated, two not), Codex clean on `3d73759`, and the fixing commits naming all four: 0 blocking, 4 settled, no halt. The same without the `Fixes-finding` lines: 4 blocking, as today.
- Still blocking, one case each: a finding raised on the head; one named only by a commit older than it; one whose naming commit doesn't change its file; one named by a commit that isn't on the branch; Codex's review running or on an older head; another new P1 open on the head; a thread with no `originalCommit`.
- A spec fix with every line holding gives one `SPEC_MERGE` by the script. Each line broken in turn gives none: director off; build not halted; a different `<head7>` or letter; a second file; `LADDER.yaml`; "unsure"; no answer; an open P1; a red, pending or missing check; v2-build red.
- Headers: an added `v2/src/chronos2/research/x.py` passes. An added `v2/config/protected/x.yaml`, a changed `ticks`, `size`, `needs` or `adds_dependencies`, and a header that doesn't parse each go to the founder.
- The real #253 and #254 diffs, as fixtures: the header check gives the answer a person reading them gives, stated in the report.
- An unreviewed spec fix is asked about once per head, and never with the director off.
- `v2-loop.yml` run with the stand-in `gh`: the script's merge uses `--match-head-commit`, and a refused merge tells the founder once.

**Existing tests this breaks: two** [Certain — run, 30 Dec: the CODEOWNERS lines applied to v2-build `e9ad0e1`, and the nine test files that read CODEOWNERS or the changed rules run]. 121 passed and 2 failed in one group, 356 passed in the other:
- `test_codeowners.py::test_the_founder_owns_these_paths[docs/v2/build/specs/B06-stats-core.md]`. The row becomes `docs/v2/build/specs/README.md`, still owned. `B06-stats-core.md` is tested as not owned in `test_spec_fix_merge.py`.
- `test_chain_merge.py::test_founder_owned_is_the_last_matching_codeowners_line[docs/v2/build/specs/B10-trial-ontology.md-True]`. It becomes `False`.

Both are renamed cases, one for one, so `earlier-tests` accepts them once B04F is merged. No build can use this to edit a spec: the guards forbid a build branch from changing any spec, and that rule doesn't change.

## Not in this build

Items 3 and 5 (B04I). Item 4 (B04J). Turning DIRECTOR or SPEC_DRAFTING on. Merging a new spec (B04C). Any change to `level3.yaml`.

## Halt if

- An existing test other than the two listed would have to change.
- Codex doesn't review a spec fix when asked, or doesn't answer "Easier to pass" on one. Report what it posted.
- A finding's id can't be put in the commit, or `originalCommit` is empty on real threads.

## For the gate

Every spec fix the script merged, with its diff. Every finding settled by a named fix, with the finding and the commit, for a person to read ten of them.

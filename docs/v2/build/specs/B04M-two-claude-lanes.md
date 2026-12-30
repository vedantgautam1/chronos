```yaml
id: B04M
title: "Two Claude builds at once when their files don't overlap (behind CLAUDE_LANES), and a build is by hand only when someone must be present or it changes workflows or rule files"
size: M
model: opus
who: founder          # built by hand: the loop's code and workflows are 3e (V2-D57), and it changes .github/
needs: [B04H]
ticks: 3
touches:
  - v2/tools/loop/next_action.py                        # up to two Claude builds in flight; a start waits on any that shares a path
  - v2/tools/loop/chain.py                              # the lane count; a running session holds back only its own build
  - v2/tools/loop/ladder.py                             # HAND_ONLY: who: loop is refused for a spec that touches one
  - .github/workflows/v2-loop.yml                       # CLAUDE_LANES passed to the chain
  - .github/workflows/v2-agent-build.yml                # one concurrency group per build
  - docs/v2/build/LADDER.yaml                           # the header's note on who only; no entry changes
  - docs/v2/build/HANDBOOK.md                           # the CLAUDE_LANES switch, in "Switches"
  - v2/tests/tools/loop/test_two_claude_lanes.py        # new
  - v2/tests/tools/loop/test_who_hand_only.py           # new
may_modify_tests: []
adds_dependencies: []
```

# B04M: two Claude builds at once, and fewer builds by hand

*The founder's instruction of 30 Dec: "the loop runs two Claude builds at once when their files don't overlap, and builds I now do by hand move to the loop where that's safe. It comes after B04H." Files touched: 9.*

## Why

**One Claude build at a time.** The loop holds one Claude build in flight, whatever it touches. Four places enforce that today [Certain — read, `next_action.py`, `chain.py`, `v2-agent-build.yml` at `eb9b91c`]:
- `next_action.decide` raises `LoopError` when two Claude builds are in flight.
- `chain._plan` has one Claude "lane": a new start or a halt's clear waits while another Claude build holds it ("another Claude build holds the one Claude lane").
- Any `v2-agent-build` run in progress holds back every Claude dispatch (`agent_build_active`).
- The workflow has one concurrency group, `v2-agent-build`.

The paths rule already exists. B05L made a start wait while the other builder's build shares a path, and B04A did the same for a parked build of the same builder (`_shares_paths`, `RECORD_FILES` aside). So two Claude builds that share no path can safely run side by side by the same rule.

**Why many builds are by hand.** Today a build is `who: founder` for one of two kinds of reason:
- **Someone must be present:** the founder's accounts, Mac, files, API keys, money or calendar (B26–B30, B32, B36, B39, B41, B42, B52).
- **It changes the loop, the guards or the workflows** (B04C, B04F, B04G, B04H to B04L, and earlier B04 and B05 builds).

The second kind is not all equally risky:
- **A pull request's workflow files run on its own branch.** GitHub runs a same-repository pull request's workflows from its head, with the repository's secrets, before anyone reviews it [Likely — GitHub's documentation on `pull_request` events]. So a session that edits `.github/` is writing code that runs where the tokens are, unreviewed. The same goes for the files a session reads as its own rules: `CLAUDE.md`, `AGENTS.md`, `.claude/`. A loop session must not write those.
- **Loop and guard code is different.**
  - The guards and the earlier-tests job run the base branch's copy (B02), so a build can't change the checks on its own pull request.
  - The loop on the VPS runs `v2-build`'s copy, so a build's version of `v2/tools/loop/` runs only in tests until it merges.
  - Every path in `level3.yaml` (the loop, the guards, their tests, the protected values, dependency files) makes the pull request level 3, so it merges only with the founder's approval (B04A). CODEOWNERS holds the founder-owned ones too.

  So for these the founder's presence while building adds little; their approval at merge is what protects them.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `docs/v2/build/specs/B05L-two-builders.md` and `B04A-nothing-waits.md` (the lanes and the parked rule), and `B04H-merges-without-the-founder.md` (it changes `chain.py` and `v2-loop.yml` just before this). B04I and B04L also change `v2-agent-build.yml`.
- `v2/tools/loop/next_action.py` (`decide`, `_shares_paths`, `_shared`, `RECORD_FILES`), `chain.py` (`_plan`, `parked`, `gather`, `_runs_active`, `_limited`), `ladder.py` (`load`, `WHO`).
- `v2/tools/loop/level3.yaml`, and `.github/workflows/v2-loop.yml` (how `AUTO_MERGE` and `DIRECTOR` reach the chain).

## Deliver

### Part 1: two Claude lanes

1. **The switch.** A repository variable `CLAUDE_LANES`.
   - Exactly `2` gives two Claude lanes. Anything else, including missing, gives one lane: today's behaviour, unchanged.
   - `v2-loop.yml` passes it to the chain the way it passes `AUTO_MERGE`. `chain.Facts` gains `claude_lanes: int = 1`.
   - Codex keeps one lane.
2. **`next_action.decide(..., lanes=1)`.** With `lanes=1`, every answer is identical to today's, for every input. With `lanes=2`:
   - **In flight:** up to two Claude builds may be in flight.
     - Three raise `LoopError`.
     - So do two that share a path (`_shared`, `RECORD_FILES` aside): the message names both builds and the shared pattern.
   - **A start waits while a Claude build shares its paths.** `START_BUILD` for an entry waits (`NONE`) while any Claude build in flight or parked shares a path with it. The reason reads `"<id> waits: it touches what <other> (claude) touches."`, as B05L's does for the other builder.
   - **Which answer:** the first in-flight build's action wins when it is `RESUME_BUILD` or `HALT`, as today. Otherwise, with one build in flight, the answer is the first start that shares no path. If there is none, it is the in-flight build's action. Ladder order breaks ties.
3. **`chain` counts lanes.**
   - **Lanes:** the one-lane boolean becomes a count, with the same definition: a Claude pull request not halted and not parked holds a lane. A Claude start or clear takes a lane only while the count is below `claude_lanes`.
   - **Wait messages:**
     - with one lane, today's text exactly (`LANE_WAIT` and the in-flight wait);
     - with two lanes and both held, `"<who>: <kind> waits; two Claude builds hold both Claude lanes"`.
   - **Dispatch:** one dispatch per loop run stays. A second lane fills on the next run.
   - **A running session holds back only its own build.**
     - `agent_build_active` becomes the set of build ids with a `v2-agent-build` run in progress or queued, read from the run's name (`v2-agent-build <mode> <build>`).
     - A dispatch or a clear waits only on a run for the same build. A run whose build can't be read, or is empty, holds back every Claude dispatch, as today.
     - With one lane, any active run holds back every Claude dispatch, exactly as today.
   - **The usage limit:** `_limited` still stops every Claude dispatch.
4. **`v2-agent-build.yml`:** the concurrency group becomes `v2-agent-build-${{ inputs.build || 'next' }}`, still with `cancel-in-progress: false`. Each build has its own lock already (`lock/<id>`), so two runs never build one build.
5. **`HANDBOOK.md`** gains `CLAUDE_LANES` under its switches:
   - what `2` does;
   - that two sessions use Claude's allowance about twice as fast;
   - how to switch back (delete the variable or set it to `1`).

### Part 2: who builds by hand

6. **`ladder.HAND_ONLY`** = `.github/**`, `.claude/**`, `CLAUDE.md`, `**/CLAUDE.md`, `AGENTS.md`, `**/AGENTS.md`, `CODEOWNERS`.
   - `ladder.load` raises `LadderError` for an entry with `who: loop` whose spec's `touches` overlaps one of them. Overlap is B05L's: the same pattern, or one matching the other's literal path.
   - The message names the entry, the path and "who: founder".
   - Cards have no touches and are not checked.
7. **The rule, in the LADDER header** (a comment beside `who`):
   - `who: founder` means someone must be present (accounts, files, keys, money, calendar), or the spec touches a `HAND_ONLY` path;
   - everything else is `who: loop`. Level 3 still sends its merge to the founder.
8. **No entry moves in this build.** Every unmerged `who: founder` build was checked on 30 Dec:
   - B04C and B04H to B04L touch `.github/`;
   - B26–B30, B32, B36, B39, B41, B42 and B52 need someone present;
   - B04F and B04G are being built by hand now.

   The rule decides new specs, and any spec change that drops a `HAND_ONLY` path.

## Steps

1. Both test files, committed red.
2. `ladder.py` (`HAND_ONLY`; the live ladder still loads).
3. `next_action.py` (green; every existing loop test green).
4. `chain.py` and the two workflows (green).
5. The LADDER header, `HANDBOOK.md`, report, CHANGELOG and status. Then the full suite, ruff and guards; status `needs_review`.

## Known answers and checks

1. **One lane is today.** For the facts in every existing `next_action` and `chain` test, `lanes=1` and `claude_lanes=1` give the same answer and the same text. Every existing test stays green unchanged.
2. **`next_action` with `lanes=2`.** Claude entries A (touches `v2/src/a/**`), B (`v2/src/b/**`) and C (`v2/src/a/x.py`), all runnable:
   - nothing in flight → START A;
   - A in flight → START B;
   - A and B in flight → A's action;
   - A in flight and B done → C waits, with `"C waits: it touches what A (claude) touches."`;
   - A in flight with state `building` and no pull request (its action `RESUME_BUILD`) → RESUME A, not START B;
   - A, B and C all in flight → `LoopError`;
   - A and C both in flight → `LoopError` naming A, C and `v2/src/a/**`;
   - A and B sharing only `docs/v2/CHANGELOG.md` and a report → START B with A in flight;
   - A parked and B runnable → START B; C runnable → C waits on A.
3. **`chain` with `claude_lanes=2`:**
   - one Claude pull request open and building → the fallback START dispatches;
   - two open and building → no start, with the two-lane wait text;
   - one halted and one building → a CLEAR of the halted one takes the second lane;
   - a `v2-agent-build` run named `v2-agent-build build B19` in progress → a dispatch for B20 goes ahead, and one for B19 waits;
   - a run named `v2-agent-build build ` (no build) → every Claude dispatch waits;
   - `claude_until` in the future → no dispatch;
   - two dispatches ready in one run → the first goes and the second waits ("one v2-agent-build dispatch per run").
4. **The switch.** `CLAUDE_LANES` values `2` → 2; `1`, `3`, `two`, empty or missing → 1. Tested on the function that reads it.
5. **`HAND_ONLY`:**
   - `who: loop` with touches `.github/workflows/x.yml`, `.claude/agents/x.md`, `CLAUDE.md`, `v2/CLAUDE.md`, `AGENTS.md` or `CODEOWNERS` → `LadderError` naming the path and "who: founder";
   - `who: loop` with `v2/tools/loop/chain.py`, `v2/tools/guards/checks.py`, `v2/pyproject.toml` or `v2/config/protected/risk.yaml` → loads;
   - `who: founder` with `.github/**` → loads;
   - the live ladder loads, so no `who: loop` entry today touches a `HAND_ONLY` path. On 30 Dec B08, B09, B09A and B43 touch dependency files, B22B the loop's tests, and B47 and B50 protected files, all allowed.
6. **The workflow.** `v2-agent-build.yml`'s concurrency group is `v2-agent-build-${{ inputs.build || 'next' }}`, asserted by reading the file.
7. **Guards:** all pass. **Full suite and ruff:** green.

## Not in this build

- **Two Codex lanes.**
- **More than two Claude lanes.**
- **Reading Claude's allowance as a percentage.** The 70% stopping threshold (POLICY) stays the founder's call, through `CLAUDE_LANES`.
- **Splitting B04C or B04H to B04L** so that everything but their `.github/` part goes to the loop. That's a spec change for the founder; this build moves nothing.
- **Switching `CLAUDE_LANES` on:** the founder does it.

## Halt if

- Any existing test needs a change.
- The run name doesn't carry the build id on the version of GitHub's API the chain reads. Say what it does carry; don't guess.
- B04H's changes to `chain.py` or `v2-loop.yml`, or B04I's or B04L's to `v2-agent-build.yml`, conflict with this spec's reading of them.

## For the gate

- `CLAUDE_LANES` is a new founder switch (HANDBOOK). Record whether two lanes ran, and what it did to the allowance.
- **The `who` rule:** `HAND_ONLY` is the boundary between the loop's builds and the founder's. Revisit it if GitHub's handling of workflows on pull requests changes.

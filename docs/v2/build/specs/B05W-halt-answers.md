```yaml
id: B05W
title: "A 'Review:' halt answer sends the build to review without a tick, the first round after any answer is never stopped by the tick limit, a ticks halt's 'one more tick' answer can be written, and every halt's options carry the prefix the loop acts on"
size: M
model: opus
who: founder          # run by hand: it changes v2/tools/loop and .github/ (21 Dec)
needs: [B05M]
ticks: 3
touches:
  - v2/tools/loop/branch_ops.py
  - v2/tools/loop/chain.py
  - v2/tools/loop/next_action.py
  - v2/tools/loop/facts.py
  - v2/tools/loop/ladder.py                          # extra_ticks (amendment, 21 Dec)
  - v2/tools/loop/codex_runner.py                    # work_for reads the same allowance (amendment, 21 Dec)
  - .github/workflows/v2-agent-build.yml
  - v2/tests/tools/loop/test_halt_answers.py         # new
  - v2/tests/tools/loop/test_branch_ops_clear.py     # the two TICK_OPTIONS strings only (amendment, 21 Dec)
may_modify_tests:
  - v2/tests/tools/loop/test_branch_ops_clear.py      # only the two TICK_OPTIONS strings in test_halt_when_ticks_run_out (amendment, 21 Dec)
adds_dependencies: []
```

# B05W — halt answers that do what they say

*Amendment, 21 Dec 2026, raised during the build: B05M's `test_branch_ops_clear.py::test_halt_when_ticks_run_out` asserts the two `TICK_OPTIONS` strings word for word, and Deliver 7 changes them. This build may change exactly those two expected strings in that test, to the new ones, and nothing else in the file.*

*Found on #146 (B20), 21 Dec 2026. Asked for by the founder on 21 Dec.*

## Why

- **What happened** [Certain — read, B20's status on `claude/b20`, commit by commit]:

  | Tick | Round | Ended |
  |---|---|---|
  | 1 | build | `needs_review` |
  | 2 | fix-checks | halted: the earlier-tests guard bug (B05S) |
  | — | clear, then a resume round | halted: runner git setting (B05V); no tick used |
  | — | clear, then a resume round | `needs_review`; no tick used |
  | 3 | fix-review (Codex P1: 15 files vs the M cap of 14) | halted |
  | — | clear on the founder's answer (a), "build goes to review as is" | **halted at once: "all 3 ticks used"** |

  - **Clearing a halt never spent a tick,** and neither did a resume round after one. Only fix rounds cost a tick (the prompt: "This is a review round, and costs one tick").
  - **The bug:** `branch_ops.clear` always sets `building`, and `next_action` stops any `building` build at `ticks >= allowed`. So at tick 3 of 3, an answer that meant "go to review" could only produce the ticks halt. Option (a) was a "go to review" answer; nothing could act on it.
- **Codex P1 on #146** [Certain — read]: B20's option (c), "Founder re-sizes B20 in the ladder and blueprint… (spec amendment via amend-spec)", lacked the `Spec change: ` prefix. `chain._halted` checks that prefix, so choosing (c) would have cleared the halt without the amendment. The option also began with its own letter, `(c) `. The loop letters options itself, so even `(c) Spec change: …` would fail `startswith`.
- **A ticks halt can't be answered as offered** [Certain — run, 21 Dec]: `branch_ops.TICK_OPTIONS` offers `Spec change: give this build one more tick.` But `ladder.py` requires `ticks` to equal the size's default (`TICKS_FOR_SIZE = {"S": 2, "M": 3}`), so `ticks: 4` on an M build fails `LadderError: B20 is size M and so must allow 3 ticks, not 4`.
  - The founder's `/answer a` on B20's ticks halt dispatched amend-spec (run 50857082244). It ended without a branch or a pull request, and "Amend-spec: tell the founder" failed.
  - Opened by hand, the change fails three ladder tests. Merged, it would make the loop's ladder loader raise for every build.
  - So every ticks halt's spec-change answer is broken. Other `Spec change:` answers work (B10's #139).
- **Why a "Review:" answer can't skip the round:** the status must read `needs_review` on the branch head. `v2-record-merge` accepts only `needs_review` → `merged`, and GitHub's required checks must pass on the head commit.
  - A loop push uses the workflow token. On #146 its pull-request runs were held as "action required" and ran nothing (a853aa3, 21 Dec).
  - So a status commit pushed by the loop would leave a head no check runs on.
  - The agent's push (`claude[bot]`) starts checks normally. So a "Review:" answer leads to one short round in which the session sets `needs_review` and changes nothing else. It costs no tick, and no tick limit stops it.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/branch_ops.py`: `SPEC_CHANGE`, `TICK_OPTIONS`, `lettered`, `clear`, `halt_ticks`.
- `v2/tools/loop/chain.py`: `answer_of`, `_halted`, `halt_notice`.
- `v2/tools/loop/next_action.py`: the `building` branch (the tick halt).
- `v2/tools/loop/facts.py`: `STATUS_KEYS` (no new status key) and how a build's facts are read.
- `.github/workflows/v2-agent-build.yml`: "Amend-spec: collect the halt", the halt rules in the prompt, and "Install the role-trailer hook" (B05U), which shows how a plain step runs `branch_ops.py`.

## Deliver

1. **Three kinds of option, told apart by their first words** (`branch_ops`):
   - `Spec change: …`, as now. `amend-spec` writes the change, and the halt clears after it merges.
   - `Review: …` (new, `REVIEW = "Review: "`). The build's work is done as it stands. Chosen, it is cleared for review (2).
   - Anything else: the halt clears, and the build carries on.
2. **A "Review:" answer:**
   - `chain._halted` → `CLEAR` with `review=True`.
   - `branch_ops.clear(…, review=True)` records the answer as now. The `RECORD …: option (x), Review: …` entry, first in `halt_options`, is the signal. The state is `building`, as for any clear.
   - The resume round (4) sees that RECORD and does only this: it sets `needs_review`, records "sent to review on the founder's answer (x)" in the report, and pushes. No code, test or other file changes. If anything else needs doing, it halts instead.
3. **The tick limit never stops the first round after an answer** (`next_action`). A `building` build whose newest commit is the loop's clear (`<ID>: halt cleared on the founder's answer`) gets `RESUME_BUILD`, whatever its ticks. Any other `building` build at `ticks >= allowed` still gets the ticks halt.
   - *Why ticks stay as they are otherwise:* clears and resume rounds already cost nothing. The ticks that count are fix rounds, which are real attempts even when their halt's cause lay outside the build. The founder already answers the ticks halt with `Spec change: give this build one more tick`. Not counting a round would need the loop to judge whose fault a halt was, and the founder's answer already does that.
   - *The bound:* each such free round needs a founder's answer first, so the founder bounds them.
4. **The prompt** (v2-agent-build), in the halt rules:
   - every option starts with `Spec change: `, `Review: ` or neither. The words say what choosing it does;
   - no option starts with its own letter;
   - and a resume after a `Review:` answer does only what (2) says.
5. **The halt writer enforces it:** `branch_ops.halt_option_problems(options) -> list[str]`, empty when every non-RECORD option is valid. An option is invalid when it:
   - starts with a letter label (`(a) `, `a) `, `a. `);
   - mentions a spec change (`spec`, `amend`, `ladder`, `blueprint`, `touches`, `may_modify_tests`, `tick`, `re-size` or `resize`, any case) but doesn't start with `Spec change: `;
   - says it goes to review (`to review`, `for review`) but starts with neither `Review: ` nor `Spec change: `;
   - is empty.
   It is applied in three places:
   - **`halt_ticks`** checks its own options before writing, as a test pins.
   - **`branch_ops.py check-halt <status file>`:** prints each problem and exits 1. The prompt tells the session to run it before pushing a halt.
   - **A plain step after "Build"** ("Check the halt's options"), same condition as Build: if the branch head's status reads `halted`, it runs `check-halt` and fails the run with the problems.
6. **The reader refuses a bad halt too:** in `chain._halted`, a halt whose options fail `halt_option_problems` gets a notice listing the problems, not the lettered choice, and no answer to it is acted on. Founder's fix: answer nothing, and rewrite the options on the branch by hand. That's what this build ends the need for.

7. **Extra ticks a spec change can grant** (`ladder.py`, `next_action.py`, `branch_ops`; amendment, 21 Dec):
   - a ladder row may carry `extra_ticks: <n>`, an integer ≥ 1. Absent means 0. `ticks` still equals the size's default, so BLUEPRINT §2.7's table and `test_rejects_ticks_that_do_not_match_the_size` stand;
   - `Entry` gains `extra_ticks`. Everywhere the loop reads a build's allowance (`next_action`'s tick halt, `codex_runner.work_for`, the fix-round prompt's comparison), it uses `ticks + extra_ticks`;
   - `TICK_OPTIONS` say what to write: `Spec change: give this build one more tick (extra_ticks: 1 on its ladder row).` and the same with two;
   - the amend-spec prompt says a ticks answer is written as `extra_ticks` on the ladder row, never as a change to `ticks`;
   - the LEDGER's "Actual build ticks" still records what was used. The record of the grant is the spec pull request and the status's RECORD.

## Steps

1. Red: `test_halt_answers.py`, the known answers below. Commit.
2. `branch_ops`: `REVIEW`, `halt_option_problems`, `check-halt`, `clear(review=…)`, `halt_ticks` checking itself, and the new `TICK_OPTIONS`. `ladder.py`: `extra_ticks`. Commit.
3. `chain` (review clears, refusing a bad halt) and `next_action` (the free first round), with `facts` reading what it needs. Commit.
4. The workflow: the prompt and the check step. Commit.
5. Report, CHANGELOG, status. Commit.

## Known answers and checks

1. **B20's case, at the limit:**
   - a `building` build at `ticks == allowed` whose newest commit is the clear → `RESUME_BUILD`, not `HALT`;
   - the same build with a builder commit after the clear → `HALT`, as now.
2. **A "Review:" answer:**
   - halt options `["Review: the 15 files are within intent; send it to review as is.", "Spec change: give this build one more tick."]` with `/answer a` → `CLEAR`, review;
   - `branch_ops.clear` writes the RECORD naming `Review:` first, state `building`, ticks unchanged;
   - `next_action` then gives `RESUME_BUILD` at the limit.
3. **A "Spec change:" answer** is unchanged: `DISPATCH amend-spec`, then `CLEAR` when the spec pull request merges (B05M's tests stay green).
4. **`halt_option_problems`**, each a separate case:
   - B20's exact options as written (from `claude/b20` 44846f4) → three problems: (a) letter label, and "to review" without `Review: `; (b) letter label, and "tick" without `Spec change: `; (c) letter label, and "ladder", "blueprint", "spec", "amend" without the prefix;
   - the same three rewritten as `Review: …`, `Spec change: give this build one more tick…`, `Spec change: re-size B20…` → none;
   - `TICK_OPTIONS` and `CONFLICT_OPTION` → none;
   - an empty option → one; RECORD entries → ignored.
5. **`halt_ticks`** refuses to write if given a bad option: `BranchOpsError`, nothing committed.
6. **`check-halt`** exits 1 and prints the problems for B20's status as written; exits 0 for a fixed one and for a non-halted status.
7. **The reader:** a halted pull request with B20's options as written → a notice listing the problems, and `/answer c` is not acted on (no `CLEAR`, no `DISPATCH`).
8. **The workflow:** the check step comes right after "Build" with Build's condition and runs `branch_ops.py check-halt`. The prompt names the three kinds and forbids letter labels.
9. **Extra ticks:**
   - a ladder with `{id: B20, …, size: M, ticks: 3, extra_ticks: 1, …}` loads, and its entry allows 4;
   - `extra_ticks: 0`, `-1`, `"1"` and `true` each raise `LadderError`;
   - a `building` build at `ticks == 3` with `extra_ticks: 1` → `RESUME_BUILD`; at 4 → the ticks halt;
   - `codex_runner.work_for` uses the same allowance;
   - `TICK_OPTIONS` pass `halt_option_problems`;
   - `test_rejects_ticks_that_do_not_match_the_size` stays green, unchanged.
10. **Guards:** all seven pass. **Full suite and ruff:** green. **actionlint:** clean.

## Not in this build

- Counting ticks differently for fix rounds whose halt was not the build's fault. The founder's answer already decides that (3).
- Pushing the `needs_review` status from the loop itself. Its checks would not run (see Why).
- Rewriting B20's current halt. B20 is answered and moving.

## Halt if

- Telling "the newest commit is the clear" needs a new status key. `facts.py` refuses unknown keys, and adding one is a schema change for every build.
- A `Review:` resume round can't be kept to the status and report: for example, the guards need more on a resumed branch.

## For the gate

- What this changes: a founder's answer now does what its words say, at any tick count. A halt whose options are mislabelled can no longer be answered into the wrong action.
- What still bounds work: fix rounds cost ticks as before, and each free round follows a founder's answer.

```yaml
id: B05O
title: "The builders' and reviewer's instructions follow V2-D54: going over a line cap inside the tick budget is stated in the report and checked in review, not a halt"
size: S
model: opus
who: founder          # run by hand: it changes the builders' own instructions (23 Dec)
needs: [B05W]
ticks: 2
touches:
  - AGENTS.md                                    # Halting: the size clause
  - .claude/agents/chronos-builder-opus.md       # rule 10: the size clause and the overrun sentence
  - .claude/agents/chronos-builder-sonnet.md     # the same, word for word
  - .claude/agents/chronos-builder-haiku.md      # the same, word for word
  - .claude/agents/chronos-reviewer.md           # step 2: one sentence on line-cap overruns
  - v2/tests/tools/loop/test_line_cap_rule.py    # new
may_modify_tests: []
adds_dependencies: []
```

# B05O — the line-cap rule in the builders' instructions

*Asked for by the founder on 22 Dec, after B10 and B11 halted on line-cap overruns (417 and 447 code lines against M's 400). The founder chose to follow V2-D54 as locked.*

## Why

- **V2-D54** (master doc, locked 1 Dec, from G1): *a build that goes over its line caps while inside its tick budget records the overrun as a deviation and carries on; it no longer halts.* [Certain — read]
- **The instructions never caught up** [Certain — read on v2-build at 2dadc5c]:
  - `AGENTS.md`, which Codex reads, says halt when "the size budget won't hold";
  - the three builder prompts' rule 10 say halt when "the size budget will not hold", and "put a size overrun to the founder at the point it becomes clear".
  - So B10 and B11 halted, and the founder cleared each with "Review: accept".
- **The rule files are being fixed in #186** (BLUEPRINT 2.6 and 2.7, the report template). A `spec/` branch can't change `AGENTS.md` or `.claude/`, so those need this build.
- **What still halts:** running out of ticks (the loop does it, `next_action.py`) and going over the file cap (BLUEPRINT 2.7). Neither changes here.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `docs/v2/CHRONOS_V2.md`: V2-D54 and O-21.
- `docs/v2/build/BLUEPRINT.md` 2.6 and 2.7, as #186 leaves them.
- `AGENTS.md` § Halting; `.claude/agents/chronos-builder-opus.md` rule 10; `.claude/agents/chronos-reviewer.md` steps 2 and the Severity section.
- `v2/tests/tools/loop/test_agent_files.py` and `test_agent_build_model.py`: the three builder bodies must stay identical.

## Deliver

1. **`AGENTS.md` § Halting.** Replace "or the size budget won't hold" with: "or the build would go over its file cap (BLUEPRINT 2.7). Going over a line cap is not a halt (V2-D54): finish the round, and state the figure and the multiple in the report's actuals." Nothing else in the file changes.
2. **The three builder prompts, rule 10, word for word the same in all three:**
   - "the size budget will not hold" becomes "the ticks or the file cap will not hold (going over a line cap is not a halt: state it in the report, V2-D54)";
   - "Put a size overrun to the founder" becomes "Put a tick or file-cap overrun to the founder".
3. **`chronos-reviewer.md` step 2,** one added sentence: "If the build is over a code or test line cap (V2-D54), re-measure it, check the report states the figure and the multiple, and check the extra lines are the spec's own work. An overrun is not a finding by itself; a figure that is untrue is." The Severity section doesn't change: an untrue record is already blocking.
4. **A new test, `test_line_cap_rule.py`** (red first):
   - `AGENTS.md` and each builder prompt no longer contain "size budget";
   - each mentions "V2-D54" and "line cap";
   - each still names the file cap as a halt;
   - the reviewer prompt mentions "V2-D54".

## Tests this change breaks

None [Certain — read]. `test_agent_files.py` and `test_agent_build_model.py` require the three builder bodies to be identical, and Deliver 2 keeps them identical. No test reads "size budget" or rule 10's wording (`git grep` on v2/tests at 2dadc5c). So `may_modify_tests` is empty.

## Not in scope

- The caps themselves, BLUEPRINT and the report template (#186).
- The loop's tick halt, and any code in `v2/tools`.
- `CLAUDE.md`: it doesn't mention size overruns.

## Done when

- The new test failed first and passes; the rest of the suite, ruff and the guards pass.
- The three builder bodies are still identical (the existing tests prove it).
- The report quotes each changed sentence before and after.

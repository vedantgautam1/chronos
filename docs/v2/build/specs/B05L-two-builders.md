```yaml
id: B05L
title: "Two builders on the ladder: a build is Claude's or Codex's, one in flight each, and the reviewer is always the other vendor"
size: M
model: opus
who: founder          # run by hand: it changes v2/tools/loop (16 Dec)
needs: [B05M]          # built after B05N (#131), which also changes chain.py
ticks: 3
touches:
  - v2/tools/loop/ladder.py
  - v2/tools/loop/next_action.py
  - v2/tools/loop/chain.py
  - docs/v2/build/LADDER.yaml                        # the header's field list only
  - v2/tests/tools/loop/test_two_builders.py         # new
may_modify_tests: []
adds_dependencies: []
```

# B05L — two builders

*Founder decision, 16 Dec 2026 (the B05L research, approved): Codex builds some ladder builds, on the existing VPS, in parallel with Claude, with cross-review. The hard rules:*
- *the reviewer is always the other vendor;*
- *the review's model tier follows the build's size;*
- *no paid API credits.*

*This build is the ladder and loop half. B05P adds the Claude review mode, and B05Q the Codex runner on the VPS.*

## Why

- **One builder only:** the loop knows a single builder, Claude through v2-agent-build. `next_action` raises `LoopError` if two loop builds are in flight, and `chain.py` starts nothing new while any build pull request is open [Certain — read `next_action.py`, `chain.py` at `7c9bce4`].
- **Room for two:** independent chains exist. Today B10 (the trial store) and B20 (fixtures) are both runnable and share only `COMPONENTS.md` (the research report, 16 Dec).

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/ladder.py`, `next_action.py` (`decide`, `_in_flight`) and `chain.py` (`decide`, `_for_pull`, `gather`).

## Deliver

1. **The ladder field.**
   - **Values:** every entry may carry `builder: claude` or `builder: codex`. Missing means `claude`.
   - **Where it lives:** `ladder.BUILDERS = ("claude", "codex")`, and `Entry.builder` (default `"claude"`). Anything else is a `LadderError` naming the allowed values.
   - **The header** documents the field. No entry changes in this build: which builds Codex takes is a separate spec change, for the founder.
2. **`next_action.decide(ladder, facts, now, builder="claude")`.**
   - **One builder at a time:** only entries of that builder are started, resumed, reviewed or counted as in flight. Entries of the other builder are still read for `needs` (done is done, whoever built it).
   - **Unchanged:** with every entry `claude`, as today, the answer is identical to today's for every input.
   - **"One active loop build"** becomes one per builder.
3. **Files two builders must not share.**
   - **The rule:** before answering `START_BUILD` for an entry, `decide` reads the `touches` of the other builder's in-flight build, from its spec's front matter. If the two lists share a path pattern, the answer is `NONE`, with "waits: it touches what <id> (codex) touches".
   - **Excluded from the comparison:** `docs/v2/CHANGELOG.md`, `docs/v2/build/LEDGER.md`, `docs/v2/build/status/**` and `docs/v2/build/reports/**`.
   - **What overlapping means:** the same pattern, or one pattern matching the other's literal path.
4. **`chain.py` routes by builder.**
   - **Claude-built pull requests:** exactly as today.
   - **Codex-built pull requests:**
     - the chain never dispatches a build or fix round for them; B05Q's runner does those;
     - with checks green, its review is the Claude review (B05P's mode `review`), never `@codex review`. Until B05P merges, that's `NONE` with "waits: the Claude review mode is B05P";
     - a clean review labels or merges, as for any build.
   - **"Nothing new starts while a pull request is open"** applies per builder.
   - **The fallback start:** with no Claude pull request open, the chain asks `next_action` for `builder="claude"`.
5. **The reviewer is always the other vendor.**
   - **Each way round:** `chain.py` never requests a Codex review of a Codex-built pull request, and never a Claude review of a Claude-built one.
   - **Pinned by a test** that walks every step kind for both builders.

## Steps

1. The test file, committed red.
2. `ladder.py` (green).
3. `next_action.py` (green; all existing loop tests green).
4. `chain.py` (green).
5. LADDER header, report, CHANGELOG and status. Then the full suite, ruff and guards; status `needs_review`.

## Known answers and checks

1. **`ladder.load`:**
   - `builder: codex` → `Entry.builder == "codex"`;
   - no field → `"claude"`;
   - `builder: gpt` → `LadderError` with "allowed".
2. **`next_action` with a two-entry ladder** (A claude, B codex, both runnable):
   - `builder="claude"` → START A, and `builder="codex"` → START B;
   - A in flight → `builder="codex"` still starts B, but not if their `touches` share `v2/src/x/**` (then `NONE`, naming A);
   - sharing only the CHANGELOG or a report doesn't count;
   - two Claude builds in flight → `LoopError`, as today.
3. **The real ladder, unchanged:** for the facts in every existing `next_action` and `chain` test, the answers are unchanged, and every existing test stays green.
4. **`chain.decide`:**
   - **a Codex-built pull request:**
     - with a failed check → no DISPATCH;
     - with green checks → no `REQUEST_REVIEW` (the B05P wait reason instead);
   - **a Claude-built pull request:** unchanged;
   - **open pull requests:** a Codex one open doesn't stop the Claude fallback start; a Claude one open does.
5. **The walk for the other-vendor rule:** over both builders and every check state, Codex review state and blocking count, no step reviews a pull request with its own vendor.
6. **Guards:** all seven pass. **Full suite and ruff:** green.

## Halt if

- The `touches` overlap can't be read from a card. Cards can't start, so this shouldn't arise; halt if it does.
- Any existing test needs a change.

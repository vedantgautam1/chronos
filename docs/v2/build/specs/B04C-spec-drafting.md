```yaml
id: B04C
title: "Spec drafting (V2-D57): the latest Opus keeps three finished specs ahead of the builders where gates allow, Codex reviews each once, and the script merges one only when it is not level 3"
size: M
model: opus
who: founder          # built by hand: it adds a workflow mode and changes the loop (V2-D57)
needs: [B04B]
ticks: 3
touches:
  - v2/tools/loop/drafter.py                            # new: what to draft, the prompt, the checks on a draft, the merge rule
  - .github/workflows/v2-director.yml                   # a draft mode in the director's lane
  - .claude/agents/chronos-drafter.md                   # new: the drafter's instructions
  - v2/tools/loop/director.py                           # retry approach (3) calls the drafter
  - v2/tools/loop/chain.py                              # spec pull requests: review once, then merge or ask
  - v2/tools/loop/ladder.py                             # a `spec: card` entry whose spec file exists counts as specced, so a draft never edits LADDER.yaml
  - docs/v2/build/HANDBOOK.md                           # what the drafter does and when a spec comes to the founder
  - v2/tests/tools/loop/test_drafter.py                 # new
  - v2/tests/tools/loop/test_agent_build_model.py       # may_modify: the --model flags, now three
may_modify_tests:
  - v2/tests/tools/loop/test_agent_build_model.py       # test_one_model_flag_in_github_fed_by_the_gate: B04B made it two; v2-director.yml's draft mode adds a third literal "opus"
adds_dependencies: []
```

# B04C — spec drafting

*V2-D57, the founder's instructions of 24 Dec; the third and last of the three builds. Drafting stops at the next gate (the founder confirmed this on 24 Dec). Files touched: 9.*

## Why

B23 to B42 have only cards (`BUILD_CARDS.md`), and a card can't start (`spec: card` halts once and asks). After the step-2 builds, every builder would sit idle until someone writes specs by hand. V2-D57 asks for at least three runnable builds with finished specs ahead of the builders, where gates allow.

## Read first

- `docs/v2/build/specs/README.md` (a spec's sections and header); `BUILD_CARDS.md`; `LADDER.yaml`'s header.
- Specs B04A and B04B and their reports; `v2/tools/loop/levels.py`, `level3.yaml`, `director.py`.
- Two recent specs as examples of the form: `B21-cost-feasibility.md`, `B05Z-fetch-all-and-shared-docs.md`.
- The founder's memory rule, now in this spec: before a spec is opened, every existing test its change breaks is listed in both `touches` and `may_modify_tests`.

## Deliver

1. **What to draft.** `drafter.next_cards(ladder, statuses)` names the cards to draft so that, per builder, at least three ladder entries ahead of the builders have finished specs. **Where gates allow** means: an entry counts, and may be drafted, only if every gate in its `needs` chain is done or is the next gate not yet passed. Nothing is drafted past the next unpassed gate. Today that is B23–B31 and B42 (behind G2); B32–B41 wait for G3. Ladder order breaks ties.
2. **The draft.** In the director's lane, mode `draft`, at most one draft per run and one run in flight: the Claude Code CLI headless, `--model opus`, no GitHub token in reach (as B04B), reading the card, the master doc sections the card names, `specs/README.md`, the two example specs, and the files the card names. It writes `specs/<id>-<slug>.md` and nothing else: **it never edits `LADDER.yaml`** (the founder owns it). `ladder.load` treats a `spec: card` entry as specced when exactly one file `specs/<id>-*.md` exists (two → a load error naming both); every consumer of the ladder sees the path. The draft's `size`, `model` and `ticks` must equal the ladder row's; a draft that needs them changed comes to the founder as a one-letter alert. **The model actually used is read from the stream's `init` event and logged, with what the `opus` alias resolved to.**
3. **Checks on a draft, no AI, before any pull request:**
   - the header parses; `size`, `model`, `ticks` equal the ladder row's and `ladder.load` with the draft in place passes;
   - every section of a spec is present (Why, Read first, Deliver, Steps, Known answers and checks, Not in this build, Halt if, For the gate);
   - every `touches` path either exists on `v2-build` or is marked `# new`; two spaces before every `#` comment (the guards' parser);
   - **broken tests listed up front:** every existing test file under `v2/tests` that mentions a name the draft says it changes is in both `touches` and `may_modify_tests`, or the draft is sent back once;
   - its file count fits its size cap (BLUEPRINT 2.7, record files aside).
   A draft that fails twice is logged and set aside for a day (B04B's rule).
4. **The pull request.** Branch `spec/<id>-draft`, opened with the automation's GitHub App token as in B04B Deliver 3 (never the founder's); without the App, the draft is committed to `chronos-log` and the founder gets one notice with its link.
5. **Codex reviews each spec once:** one review request per spec pull request, on its first head. The chain never asks twice. The request is the `@codex review` comment. Today only the founder's trigger token can post it (B05G), which is the founder's account; V2-D57 forbids that for the director's work. So the request is posted by the App when Codex answers an App's comment, which the build checks once by hand and records [Guessing until then]. If Codex doesn't answer it, the spec pull request comes to the founder with the review not yet asked for, and the report says so. P0/P1 findings → the drafter revises once (a new head, no new review request); P2/P3 → logged.
6. **The merge rule.** A draft is level 3 when any of: `levels.level_of(kind="spec")` finds a hard path in its `touches` (B04A); the director, reading the draft against the short list, finds a level 3 item in it (spending, an account or a token, a new validation threshold or risk limit that is looser than the master doc's, sealed data, the broker, the engine or a market replaced, a gate); or Codex's one review answers `Easier to pass: yes` or `unsure`, or leaves the line out. **Otherwise** (level 1–2), after that review shows no open P0/P1 and the checks are green, the script squash-merges it with the workflow's own token and wakes what the founder's merge would (B04A). **Level 3:** labelled for the founder, with B04B's one-letter alert and the director's recommendation. Every spec merge is logged. *GitHub merges it only once the founder has made B04B's proposed CODEOWNERS change; until then the script labels it ready and the founder merges.*
7. **Retry approach (3).** `director.py`'s third approach (redraft or split) calls the drafter with the halt's report and the earlier spec; a split adds rows with ids the guards accept (B + two digits + one letter) and keeps `needs` consistent. Same checks, same merge rule.

## Steps

1. The tests, red: `next_cards` on a ladder fixture (three ahead per builder; nothing past the next unpassed gate; ladder order); each draft check on a passing and a failing fixture spec; the broken-tests check on a fixture where a test pins a renamed string; one review request per spec pull request; the merge rule (a spec touching `v2/src/chronos2/costs/**` with the review's "no" → merged after green checks, since costs are level 2; one touching `v2/config/protected/**` → labelled, never merged; one whose review says "unsure" or omits the line → labelled); `ladder.load` finding a drafted spec for a `spec: card` entry, and failing on two; no GitHub token in the draft step's environment. Run; paste the failing summary.
2. `drafter.py`, the agent file.
3. The workflow mode, `chain.py`, `director.py`; the frozen-test edit.
4. The HANDBOOK. **One real draft**, of B23, run by hand, attached to the report (not merged by this build). The report, CHANGELOG, status `needs_review`, with the last code.

## Known answers and checks

- With G2 not done and B17, B18 and B21 the only runnable step-2 builds, `next_cards` names B23 first and never B32.
- A draft whose `touches` includes `v2/pyproject.toml` (a new library) is level 3 and is never merged by the script.
- A draft for B33 whose Deliver sets a daily spending cap is level 3 (spending) even though no path says so: the director's reading catches it (B04B exam case 25).
- With `specs/B23-spike-prep.md` added and `LADDER.yaml` unchanged, `ladder.load` gives B23 that spec path and `next_action` can start it once G2 is done.
- A draft with one space before a `#` in `touches` fails the checks.
- The draft step's `env` has no GitHub token and its checkout sets `persist-credentials: false`.

## Not in this build

Any spec merged by this build itself; drafting past the next unpassed gate; any GitHub setting.

## Halt if

A draft can't be checked without a person · merging a spec would need the founder's account · CODEOWNERS or the ruleset blocks every script merge of a spec (say which setting in the report; the drafter then opens and the founder merges).

## For the gate

The B23 draft; how many of B23–B31 and B42 the level script calls level 3 (the founder merges those).

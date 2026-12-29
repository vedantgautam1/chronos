```yaml
id: B05M
title: "A halt reaches the founder as a short plain notice with lettered options; '/answer <letter>' on the pull request clears it, through a spec amendment when the option needs one"
size: M
model: opus
who: founder          # run by hand: it changes .github/, v2/tools/loop and the handbook (16 Dec)
needs: [B05K]
ticks: 3
touches:
  - .github/workflows/v2-loop.yml
  - .github/workflows/v2-agent-build.yml
  - v2/tools/loop/chain.py
  - v2/tools/loop/branch_ops.py
  - v2/tests/tools/loop/test_chain_answer.py         # new
  - v2/tests/tools/loop/test_branch_ops_clear.py     # new
  - docs/v2/build/HANDBOOK.md
may_modify_tests: []
adds_dependencies: []
```

# B05M — the halt notice and the answer by reply

*Founder priority, 16 Dec 2026, items 2 and 3 of the founder's B05K request (split off: see B05K). The halt format below is builder rule 9, amended by the same spec pull request.*

*Amended 16 Dec, during the build (the builder's halt point, raised early). Deliver 2 and known answer 2 asked `chain.py` to print a new step, `HALT`, where it prints `NOTIFY ticks-exhausted` today. Three tests in B05G's frozen `test_chain.py` pin `NOTIFY ticks-exhausted`. So the chain's answer stays as it is, and v2-loop's Act step turns that notice into the halt write. For the founder the result is unchanged: a real halt with the two tick options, then the plain notice.*

## Why

1. **The halt notice says nothing useful.** Today it reads "B08 halted on #121 (b9353fe). Its status file says why." The reason and options sit in a JSON file, written for a reviewer. B08's ran to about 250 words of library internals [Certain — `status/B08.json` at `b9353fe`].
2. **Answering takes a chat session.** HANDBOOK says to answer "in one sentence in a new chat". Then someone has to write the spec amendment, wait for the merge, edit the status file by hand and push it. B08's halt took exactly that, by hand, on 16 Dec (#123, then `ad33950`).
3. **Running out of ticks isn't a halt.** The chain posts "ticks-exhausted" and the status stays `needs_review`, so nothing can be answered.

## The halt format (builder rule 9, as amended)

- **`halt_reason`** is plain words: one sentence on what happened, then the question, ending in "?". At most 50 words. No code, no backticks, no file paths. The technical detail goes in the report, under "Halt".
- **`halt_options`** are plain words, at most three, each at most 25 words, with no code and no paths.
  - **Spec changes:** an option that needs the spec changed begins with exactly `Spec change: `.
  - **History:** entries that begin with `RECORD` are the record of earlier halts, not options.

## Read first

- `docs/v2/build/specs/README.md`, in full (rule 9 as amended).
- `v2/tools/loop/chain.py`, `.github/workflows/v2-loop.yml`, `.github/workflows/v2-agent-build.yml`, `v2/tools/loop/branch_ops.py` (B05K).
- HANDBOOK §3 ("When it halts") and the line on answering a halt.

## Deliver

1. **The notice.** `chain.halt_notice(build, reason, options, pr_url)` writes the comment for a halted build. v2-loop posts it on the build's pull request, once per head, as now.
   - **It reads:**
     - `@vedantgautam1 <id> halted.`, then the reason;
     - then a blank line and the options, one per line, lettered `(a)`, `(b)`, `(c)` in order, with `RECORD` entries skipped;
     - then `Reply /answer a (or b, c).`, naming only the letters there are;
     - then the pull request's link.
   - **It's cleaned:** text in backticks loses the backticks; anything shaped like a path (a `/` and a file extension, or a known extension such as `.py`, `.md`, `.json`, `.yaml`, `.yml`, `.toml`) becomes "a file"; no other link.
   - **It's capped:** the reason at 50 words and each option at 25, cut at a word with "…". With three options, the whole notice stays under 150 words.
   - **With no options:** it says "No options were given: reply on this pull request." and offers no `/answer`.
2. **Running out of ticks becomes a halt.** `chain.py` still answers `NOTIFY ticks-exhausted` where it does today: a fix round with all ticks used, or next_action's HALT. B05G's frozen tests pin that answer. v2-loop's Act step no longer posts that notice: it runs `branch_ops.py halt` for it instead.
   - **What's written:** the status on `claude/<id>` becomes `halted`, with:
     - the reason: "This build used all N of its ticks without finishing (<why>). Should it get more?";
     - the options: "Spec change: give this build one more tick." and "Spec change: give this build two more ticks.".
   - **How it's pushed:** with the builder trailer, under the lock, using the workflow's token.
   - **Then:** the next run posts the notice above.
3. **Answering.** A comment counts as an answer only if it meets all of these; latest wins:
   - **the text:** `/answer <letter>` alone (case-insensitive command, one letter);
   - **the author:** login exactly `vedantgautam1` **and** `author_association` exactly `OWNER`;
   - **the place:** an open loop build's pull request whose status at its head is `halted`;
   - **the time:** created after the head commit;
   - **the letter:** one of the lettered options.

   Every other `/answer` comment (another author, a stale one, an unknown letter, a build that isn't halted) is ignored, and logged in the run's output as "ignored /answer from <login> (<association>) on #<n>: <why>". It is never acted on.
   - **v2-loop wakes** on `issue_comment` `created` whose body starts with `/answer` on a pull request, whoever wrote it, so ignored answers are logged. The answer is read again from the pull request on every run, never from the event: a run dropped by the concurrency group loses nothing.
4. **What an answer does.**
   - **An option with no spec change:** step `CLEAR`. `branch_ops.py clear` sets the status back to `building` and `halt_reason` to null. `halt_options` becomes `["RECORD of the halt and the founder's answer, <UTC date>: option (<letter>), <option>. The halt's reason was: <reason>", …the old options]`. The commit carries the builder trailer and is pushed under the lock. Then v2-loop dispatches itself once, so the build resumes with its remaining ticks.
   - **An option that begins `Spec change:`**, where the pull request from `spec/<id lower>-answer-<letter>-<head7>` (the head of the halted status):
     - **doesn't exist, and the chain hasn't asked yet:** `DISPATCH` v2-agent-build with mode `amend-spec` and the letter. v2-loop marks the build's pull request with the hidden marker `spec-amend-<letter>:<head>`, in a one-line comment, so it's asked once.
     - **doesn't exist, but was asked, and no agent run is active:** a notice once: "The spec change for option (<letter>) wasn't opened. The run is linked."
     - **is open:** nothing; it waits for the founder.
     - **is merged:** `CLEAR`, as above. The record adds "spec amended by #<n>".
     - **was closed without merging:** a notice once: "The spec change #<n> for option (<letter>) was closed without merging; <id> stays halted."
5. **The `amend-spec` mode of v2-agent-build** (new; the inputs gain `answer`).
   - **The gate:** the letter must match `^[a-z]$`.
   - **A plain step collects the halt:** the build's pull request; the status at its head, which must be `halted`; and the chosen option, which must begin `Spec change:`. They go into a file the builder reads as data.
   - **The builder runs on Opus, whatever the spec's model** (BLUEPRINT 2.8: halt answers are Opus work). It makes branch `spec/<id lower>-answer-<letter>-<head7>` from v2-build. It changes only the build's spec file, and `LADDER.yaml` and the BLUEPRINT row if the option changes ticks, size or model (kept equal to the spec). It adds a dated amendment note naming the answer, and nothing beyond that one option. It runs the ladder tests, commits with the builder trailer, pushes, and opens a pull request into v2-build. The body carries `<!-- chronos-answer:<id>:<letter>:<head> -->`.
   - **The builder must not touch:** `claude/<id>`, the status file, code or tests. The B05K sync step doesn't run in this mode, and no tick is used.
   - **A plain step then tells the founder.** It finds that pull request and checks its changed files are within the paths above. It comments on the build's pull request: "@vedantgautam1 The spec change for <id>'s option (<letter>) is ready for your merge: #<n>. When you merge it, the halt clears and <id> carries on." If a path is outside, the comment says so instead. If there's no pull request, the run fails.
6. **v2-loop also wakes when v2 finishes on v2-build**, so a merged spec change is seen within minutes, not at the next heartbeat.
7. **HANDBOOK:** the line on answering a halt, and §3, say "reply `/answer a` on the pull request".

## Steps

1. The two test files, committed red.
2. `chain.py`: the notice, HALT, the answer, CLEAR and the spec pull request (green).
3. `branch_ops.py`: `halt` and `clear` (green).
4. The workflows, then the dry-runs.
5. HANDBOOK, report, CHANGELOG and status. Then the full suite, ruff, actionlint and guards; status `needs_review`.

## Known answers and checks

1. **The notice (`test_chain_answer.py`):**
   - B08's real halt text → under 150 words, with no backtick and no path left;
   - three options → `(a)`, `(b)`, `(c)` and "Reply /answer a (or b, c).";
   - `RECORD` entries are not lettered;
   - no options → no `/answer` line.
2. **The answer, through `decide` on canned facts:**
   - an owner `/answer b` with a no-spec option → `CLEAR`;
   - the same with a spec option and no pull request → `DISPATCH amend-spec b`;
   - asked once already → no second dispatch;
   - the spec pull request open → nothing;
   - merged → `CLEAR` with the pull request's number;
   - closed → one notice.
   - Ignored, and logged with the reason, in each of these cases:
     - **a non-owner `/answer a`:** a collaborator login, and also a correct login with association `MEMBER`;
     - **an unknown letter;**
     - **an answer older than the head;**
     - **an answer on a build that isn't halted.**
   - A fix round with no ticks left still gives `NOTIFY ticks-exhausted` (B05G's frozen tests). The dry-run below shows v2-loop turning it into the halt.
3. **`test_branch_ops_clear.py`,** on a real temporary repository with a bare origin:
   - `clear` gives `building`, null reason, the RECORD first, the old options kept, `ticks` unchanged, the trailer, and the lock released;
   - `halt` (ticks) gives the stated reason and the two options.
4. **Dry-runs with a stub `gh`,** through v2-loop's and v2-agent-build's own step scripts:
   - **a non-owner `/answer`:** ignored and logged, and nothing written or dispatched;
   - **an owner answer, no spec change:** the status cleared and pushed, and v2-loop dispatched;
   - **an owner answer, spec change:** `amend-spec` dispatched with the marker comment; the founder told of the spec pull request; after its merge, cleared;
   - **ticks run out:** halted, then noticed.
5. **actionlint:** no new finding. **Guards:** all seven pass. **Full suite and ruff:** green.

## Halt if

- GitHub doesn't send `author_association: OWNER` for the founder's own comments on this repository.
- The amendment builder can't be held to the spec file and the ladder by the plain check alone.

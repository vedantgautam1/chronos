# Switching the director on: a checklist

*Written 30 Dec 2026 from the code on `v2-build` at `e9ad0e1`, before B45 merged: `v2-director.yml`, `v2-loop.yml`, `director.py`, `chain.py`. **The director is off. Nothing here switches it on.** What it is and what reaches you: `HANDBOOK.md` §2B. If B04C (#246), B04H or B04I merges first, check this page again: they change the same code.*

**In short:** do it when you have an hour at the computer. The first run should decide nothing important: it reads recent build reports and stays quiet. If anything looks wrong, delete the `DIRECTOR` variable and cancel the running job.

## 1. Before

- [ ] **You have about an hour,** and Claude isn't near its usage limit. The director uses the same subscription as the builders.
- [ ] **You've read the exam result** (`reports/B04B.md`): 40 of 42 and 15 of 15, no level 3 case missed. The director's instructions haven't changed since. The script around it has; the saved answers were checked against the newer script.
- [ ] **No halt is waiting for you.** One you've already been told about stays yours, so the director won't touch it. On 30 Dec that is B22B and B50.
- [ ] **`v2-build` is green,** and no `chronos-halt` issue is open.
- [ ] **`SPEC_DRAFTING` is not set.** Try one new thing at a time.
- [ ] **You know `AUTO_MERGE` is `on`.** The director can't merge, but its answers let builds go on, and the loop's script merges those that pass.

Already in place (checked 30 Dec): the Claude credential it needs. The GitHub App isn't set up, and the director doesn't need it.

## 2. Switch on

1. On GitHub: **Settings → Secrets and variables → Actions → Variables → New repository variable.** Name `DIRECTOR`, value `on`: small letters, no spaces. `On` or `true` leaves it off, and the run still ends green.
2. **Actions → v2-director → Run workflow**, branch `v2-build`. Setting the variable starts nothing by itself, and running it by hand lets you watch.

## 3. A healthy first run

It should end green in under 20 minutes. Click the run, then the job called `chain`:

| Step | Healthy | Not healthy |
|---|---|---|
| **The switch** | Green, and the steps after it run | "The director is off": the value isn't exactly `on` |
| **Gather** | A short list such as `result:B46:… (level 2)` | Dozens of lines, or an error |
| **Decide** | `model claude-opus-…; 7 decision(s); error None`, with as many decisions as items | An error, or fewer decisions than items |
| **Check and act** | Green | Red, "not carried out: …" |
| **Mint the token, Open the pull request** | Skipped, always | They ran |

**What it will pick up.** I ran the gather step alone on 30 Dec, read-only. It found seven items, all build reports: B46, B45, B43, B05O, B04B, B22A and B04E. No halts. It reads the reports of builds in review or merged in the last two days, so your list will differ.

For a report it asks one thing: does this undermine a decision or the plan? Usually not, and then **it posts nothing**. You may get a few comments ending "Nothing has stopped."

**Then look at the `chronos-log` branch:**
- [ ] `log/` (this month's file) has one line per item, with `"actor": "director"`.
- [ ] The model named there is the one that sat the exam, `claude-opus-5-6`. If it's a newer Opus, switch off and run the exam again.
- [ ] `GATE_LIST.md` now exists, with only its introduction.

A second run by hand should say "No item.", unless something new happened. It decides each item once.

## 4. The first real halt

This is the real test. Watch the first one.

- [ ] A comment on the build's pull request starts "The director answered (b): …" and says it isn't your decision.
- [ ] The reason makes sense, and the option isn't on your list (money, accounts, an easier check, sealed data, the broker or engine, the director's own rules, gates or `main`).
- [ ] If it's about statistics, costs, validation, risk or architecture, it is in `GATE_LIST.md` with how to undo it.
- [ ] Afterwards the build's status says the **director** decided, not you.

**Your own letter on the same pull request wins, but only if you're quick.** The director wakes the loop as soon as it answers, so you have minutes, not hours.

## 5. What can go wrong

| What you see | What it means | What to do |
|---|---|---|
| **Decide is red** | No usable answer: a timeout (15 minutes), a crash, or a changed Claude Code (each run installs the newest). Nothing was decided. The loop retries that run once, then tells you | Once: wait. Twice: switch off. Every later event tries again and uses up your limit |
| **"Waited for a usage limit"** | It hit Claude's limit. **Claude's builds pause too**, until the reset. Codex carries on. It never pays for more | Wait |
| **Many alerts at once** | It sends you too much, or its answers are being refused | Look for `refused` in the log. More than two or three: switch off |
| **An alert says "no workable option was found", but there clearly is one** | That is also the wording when the script refuses a badly written answer. The real reason is in the log, under `refused` | Answer with a letter if options are shown |
| **A wrong answer to a halt** | The other vendor still reviews the code, but the build may be moving already | Section 6 |
| **The same comment twice** | It posted, then failed before writing its log line, so it did it again | Harmless once. Repeated: switch off |
| **A halt goes unanswered** | After six hours it is due to come to you, the next time the loop runs | Answer it with a letter |
| **No daily summary, no idle warnings** | They need GitHub's timer, which is unreliable (below). The summary is also skipped when there's nothing to say | Don't rely on them. Read the log |
| **Grey, "cancelled" director runs** | Only one run may wait at a time; a newer one replaces it | Normal |

**The timer.** Both workflows ask to run every 45 minutes. GitHub ran the loop's timer only every 5 to 8 hours on 28–30 Dec, and the director's **not once** in its first five hours. Halts don't depend on it: the director also wakes when a build or a check finishes. The idle check and the daily summary do depend on it. A summary run can also be lost if a newer run takes its place in the queue.

**Never yet seen on GitHub:** the decide and act steps. The exam ran on this Mac, and the rest ran against stand-ins. So expect the first problem to be plumbing, not judgement.

## 6. Stopping it

**Only the director:**
1. Delete the `DIRECTOR` variable, or change it to `off`.
2. **Actions → v2-director →** the running job **→ Cancel workflow.** Don't assume a run that has already started notices the change.

From then on nothing is decided. An answer it posted but the loop hasn't acted on stops counting, and that halt comes to you. Builds and merges carry on as before.

**Merges too:** change `AUTO_MERGE` to anything but `on`.

**Everything:** `/chronos-halt`, or open an issue with the label `chronos-halt`. No new run starts. **Runs already going don't stop:** cancel them under Actions (`v2-director`, `v2-loop`, `v2-agent-build`). Only your account can lift the stop, by closing the issue.

**What stopping doesn't undo:** answers already acted on, rounds already started, merges already made. For those:
- [ ] Cancel the build's running `v2-agent-build` job.
- [ ] Tell a session "undo the director's decision on B17", with the build's name. Each line in the log says how to undo it.
- [ ] A merged spec change needs a new pull request that takes it back.

## 7. After a day: keep it on?

**Keep it on if** every halt was answered or sent to you, you agree with the answers, and nothing on your list was decided without you.

**Switch it off, and don't switch it on again until it's explained, if:**
- it decided anything on your level 3 list, even once;
- anything says you decided something you didn't;
- two runs in a row were red;
- it answered using words from a comment by someone who isn't you.

```yaml
id: B04O
title: "Only level 3 reaches the founder: a LEVEL 3 title and a red label while it waits for them, a mention for nothing else, and an alert when the loop has started nothing for 2 hours"
size: M
model: opus
who: founder          # built by hand: the loop's code and workflows
needs: [B04L]         # chain.py, drafter.py, codex_runner.py and v2-agent-build.yml as B04L leaves them
ticks: 3
touches:
  - v2/tools/loop/chain.py                              # the level of every notice, the title and label, the stall alert
  - v2/tools/loop/director.py                           # who is mentioned, a halt's level, the daily summary
  - v2/tools/loop/drafter.py                            # which of a draft's notices are the founder's
  - v2/tools/loop/codex_runner.py                       # wakes the loop every 30 minutes
  - .github/workflows/v2-loop.yml                       # MARK and UNMARK, the wake-up, the failed-step notice
  - .github/workflows/v2-agent-build.yml                # the spec change's notice
  - docs/v2/build/HANDBOOK.md                           # "What reaches you"
  - v2/tests/tools/loop/test_level3_only.py             # new
  - v2/tests/tools/loop/test_director.py                # may_modify: the two tests below
may_modify_tests:
  - v2/tests/tools/loop/test_director.py                # a halt is no longer level 3 because of its build's paths
adds_dependencies: []
```

# B04O — Only level 3 reaches the founder

*The founder's instructions of 31 Dec. Files touched: 9, so it is an M by the size rule (an S has at most 8), though the change is small. Everything below was read on B04H's branch at `7c3653f`, before B04H and B04L merged. Read it again as merged.*

## Why

- **54 mentions on 30 Dec (UTC)** [Certain — counted through GitHub's API]. 20 were "A v2-loop step failed". Others said "merged automatically" or "nothing to do". The few that needed an answer were lost among them.
- **B46's halt of 31 Dec asked the founder for one more round** [Certain — read, #251]. It said "this one is yours because it would make a check easier to pass, or open sealed data". None of its options did. `chain.halt_hard` makes any halt with a "Spec change:" option level 3 when its **build** touches a listed path.
- **Nobody is told when the loop goes quiet.** `v2-loop.yml` asks GitHub to run it every 45 minutes. From 24 to 31 Dec GitHub ran it every 3 to 11 hours [Certain — the scheduled runs' times]. So a 2-hour alert also needs a better clock.

## What is level 3

Only these:
1. **V2-D69's five:** (a) money, accounts, keys, live trading; (b) opening sealed data; (c) making a test, a cost or a pass mark easier; (d) the director's own rules, the checks, the workflows, who can merge; (e) gates and `main`.
2. **A halt nobody can recommend a way out of.**
3. **The stall alert** (Deliver 6).

Not level 3: a halt whose build merely touches a protected path, and one more round.

## Read first

- `chain.py`: `Step`, `_notice`, `_label`, `merge_blocker`, `halt_hard`, `halt_level`, `_auto_tick`, `_text_told`, `text_pulls`, `parked`, `_loop_notices`, `_plan`, `main`.
- `director.py`: `Hands.comment`, `alert`, `_tell`, `_refuse`, `check`, `_approach_problem`, `halt_items`, `summary`. `drafter.py`: every `@{owner}`.
- `v2-loop.yml`: "Notify that a chain step failed" and every `@%s`. `codex_runner.py`: `main`, `idle`, `alert`.

## Deliver

1. **One place decides who is mentioned: `chain.addressed(text, owner)`.**
   - A level 3 notice carries a hidden marker, `<!-- chronos-level3:<head> -->`. Without it, `addressed` removes the opening `@owner `. The texts themselves stay as they are, so today's tests of them stay too.
   - Every comment goes through it: `director.Hands.comment` (the drafter uses it too), and `chain.py --plan`, which hands `v2-loop.yml` finished text. The workflow stops writing `@` itself. The two `@$FOUNDER` lines in `v2-agent-build.yml` follow the same rule.
   - A notice that isn't level 3 is still posted on its page, because the loop reads those comments to say things once. It mentions nobody.
   - Only the loop's own accounts' markers count, as for the director's markers today.

2. **Every notice has a level, in one table in `chain.py`.** A kind that isn't in the table is treated as level 3, and a test fails until it is added.

   | Level 3: mentioned | Not: the daily summary only |
   |---|---|
   | the director's level 3 alert; a halt left with no recommendation (the director off, or silent past its grace time); malformed halt options | a halt the director answers |
   | a build set aside: no way on is left | an idle Codex; two builds in flight; a held review |
   | a text the review says is the founder's, or that nobody could judge | a text left a day without its fix |
   | ready to merge, where only the founder may merge it: a listed or owned path, "Easier to pass" not "no", size L, unreadable files, `AUTO_MERGE` off | ready to merge, waiting for v2-build's checks or for its turn; merged automatically |
   | GitHub refused the merge and wants their approval | a spec change closed or not opened; a missing merge record; a conflict |
   | the Codex runner can't run at all (its sign-in or its token: `kind: environment`) | the runner's other errors; a run that failed twice; a Codex review that failed twice; v2-build red |
   | a halt answer's spec change, only where the script can't merge it | the same, where it can |
   | the stall alert | a result that bears on the plan; cards that need a spec; the summary itself |

   - A draft is level 3 when it holds one of the five, or when `SPEC_DRAFTING` is `review`: that value means the founder approves each.
   - The other-vendor alert stays level 3, as the founder set it on 29 Dec.
   - Notices added by B04J to B04N, if merged first, get their row. An undo that failed (B04K) is level 3.

3. **The title and the label.** While a pull request waits for the founder, its title starts with `LEVEL 3, NEEDS YOU: ` and it has the label `level-3`, red (`b60205`).
   - It waits when the level 3 marker is there for its head (or for a head a sync replaced, as in `parked`) and nothing has answered it.
   - Answered means: the founder's letter, a merge, a close, or a new head with other work on it. Then both come off.
   - Two new steps, `MARK` and `UNMARK`, only when the page differs from what it should be. The step carries the finished title, so the shell never edits one. `UNMARK` goes before any merge in the same run, so the loop's own merges never put the prefix in v2-build's history.
   - Closed and merged pull requests that still have the label are read too, with one call, and cleared.
   - The prefix is never added twice. Anything else in the title is left as it is.
   - The director's alerts are posted with a token that wakes nothing, so `director.py` starts `v2-loop` once after posting any.
   - A level 3 notice with no pull request has no title to change: it is a mention on the `chronos-loop` issue.

4. **Every reader of a pull request's title gets it without the prefix,** through `chain.plain_title`.

   | Where | What it does with the title | With the prefix |
   |---|---|---|
   | `chain.text_pulls` → `_text_told` | quotes it in the notice | plain |
   | `director.review_items` → `review_shown` | gives it to the director's review, which must judge the change, not a label saying it is the founder's | plain, from the same place |
   | `director.spec_items` | "A spec change: …" | plain |
   | `chain.failed_runs`, `failed_run_text` | the **run's** title, which for a run started by a pull request or a comment is the pull request's title; finds the build with `\bB\d+[A-Z]?\b` | still finds it ("LEVEL 3" doesn't match); the text shown is plain |
   | GitHub's squash merge | the commit's subject, when the founder merges by hand | stays unless they edit it; nothing reads it |

   Checked and found to read no title [Certain — read]: the guards, `facts.py`, `next_action.py`, `status_report.py`, `v2-record-merge.yml` (it goes by branch), `codex_runner.py` and `drafter.py` (they only write one), and the four commands. No workflow runs on an edited title.

5. **A halt's level comes from its options, not from its build's paths.**
   - `halt_level` is 2. `halt_items` no longer sends `hard`, and `check` no longer refuses a new option for the build's paths. The director judges each option, as now, and escalates when every workable one is on the list or none works.
   - What still protects those paths: the spec change is read by the director's separate review (B04H), and the build's own pull request waits for the founder because of what it changes.
   - `halt_hard` stays for drafts.
   - **One more round is never level 3.** On a halt whose only options are the two for more ticks, the script still answers the first by itself (B04A). After that the director answers. Those answers don't count as an approach, twice per build. If it escalates within those two, the script takes option (a) instead and logs it. After them, today's order of approaches applies.

6. **The stall alert.** If work is waiting and the loop has started nothing for 2 hours: one level 3 notice on the `chronos-loop` issue, naming each waiting item and what it waits for, in plain words.
   - **Started** is the newest of: a `v2-agent-build` run (one in progress counts as now); a Codex round; or a dispatch, clear, merge, review request or re-run in the log. A notice, a label or waking a workflow doesn't count.
   - **Waiting** is what `_plan` lists as waiting. These don't count: a hand-built build, a draft, a pull request labelled `hold`, and anything waiting for a usage limit to reset (Claude's, or Codex's runner or reviews).
   - After a limit resets, the 2 hours start from the reset.
   - Something waiting for the founder's answer does count. The alert then says so.
   - Once per stall. The next one needs something to have started in between. None while `chronos-halt` is open.

7. **A clock that keeps time.** The Codex runner's timer fires every 2 minutes. At the start of a look, if its last wake-up was 30 minutes ago or more, it sends one `repository_dispatch` of type `chronos-wake`, and `v2-loop.yml` runs on it.
   - It needs no new permission: the runner's token has Contents write, which is what GitHub asks for [Certain — GitHub's documentation, 31 Dec].
   - A wake-up that fails is printed and tried again on the next look. It never stops a round. GitHub's own schedule stays as the fallback.

8. **When the loop itself is broken.** The stall check can't run if the loop fails first. So the "step failed" job looks at the last `v2-loop` run that succeeded. Over 2 hours ago: one level 3 notice, once until a run succeeds. Otherwise it posts nothing, and the summary counts the failed runs.

9. **The daily summary** mentions nobody and gains three parts:
   - **Told without a mention:** the last day's notices that weren't level 3, one line each with its link, from `alerts/` and the log.
   - **Waiting now:** each waiting item and why, so nothing is lost by not being mentioned.
   - **Merged by the script** also counts `text-merge`, which it misses today.

10. **HANDBOOK**, "What reaches you": the table above in the founder's words; the label; the stall alert. One line on GitHub's side: comments without a mention can still send email for pull requests the founder opened or wrote on, and a filter on "mention" is what makes the inbox quiet.

## Steps

1. `test_level3_only.py` (red): `addressed`, the table, `plain_title` → green.
2. A halt's level and the extra rounds, with the two tests in `test_director.py` → green.
3. `MARK` and `UNMARK`, the stall alert, the summary, the runner's wake-up → green.
4. The two workflows, run with a stand-in `gh`. HANDBOOK.
5. The whole of `v2/tests/tools/`, report, changelog, status `needs_review`.

## Known answers and checks

- **30 Dec replayed:** the 54 notices of that day, copied as a fixture without links, each with its level written down first. The 20 failed steps give no mention.
- **B46's two halts:**
  - *31 Dec, 00:52, only the two options for more rounds:* no alert and no title change. The director's (a) is carried out.
  - *30 Dec, 15:59, the build touching listed paths:* the halt reaches the director as level 2.
  - The same halt with every workable option marked `3c`: a level 3 alert.
- **More rounds:** the script's one, then the director's two, then the order of approaches. An escalation inside those two becomes option (a), with a log line.
- **Title and label:** marked once; a second run gives no step; the founder's letter gives `UNMARK` before the merge in the same run; a new head with work on it, a merge or a close clears both; a sync's new head keeps both; a title that already has the prefix isn't given a second; a title someone edited keeps the edit.
- **Titles:** with the prefix on, the director's review is given exactly the same `pull.json` as without it, and a failed run of `LEVEL 3, NEEDS YOU: B46: sealed-look ledger` still names B46.
- **Stall:** 1 h 59 min: nothing. 2 h: one alert. The next run: none. Started, then quiet for 2 h again: a second. Only Claude's limit, or only Codex's: none. A limit that reset 1 h 59 min ago: none; 2 h ago: one. Only hand-built builds waiting: none. A build in progress for 2 h 30 min: none.
- **Wake-up:** looks at 0, 2, 28 and 30 minutes send at 0 and 30. A refused call is tried at the next look, and the round goes on.
- **Broken loop:** last success 1 h ago: no comment. 2 h 5 min ago: one, and no second until a run succeeds.
- **A forged marker** in anyone else's comment, or in a build's halt text, gives no mention, no title and no label.
- No text sent to `gh` by either workflow has `@` before the founder's name without the level 3 marker, asserted on every step kind. `@codex review` is unchanged.

**Existing tests this breaks: two** [Certain — run, 31 Dec, on a throwaway copy of B04H's branch: `addressed`, `plain_title` and the halt's level changed, then the loop's tests that read them]. Both in `test_director.py`:
- `test_a_halts_level_is_its_options_paths`: the "Spec change:" option on a protected path becomes 2, not 3.
- `test_an_answer_the_loop_would_ignore_is_refused_not_recorded`: that correction and that relabel are accepted. The test keeps its point with an option the director itself marks `3c`, which is still refused.

Both now expect less than before, which is the founder's to allow: it is their instruction of 31 Dec, and this build's pull request waits for them. Taking the mention out of the texts themselves would have broken about 70 cases, so Deliver 1 doesn't.

## Not in this build

Changing `.claude/agents/chronos-director.md`, its exam, or the level 3 list. V2-D57's text in the master doc, which says a result that undermines the plan is told at once: by the founder's instruction it now goes in the summary, and that line is changed in a `doc/` pull request. Fixing what makes a step fail.

## Halt if

- A test outside the two named would have to change, or a third would become weaker.
- The runner's token is refused for the wake-up. Don't ask for a wider token: that is the founder's.
- A notice can't be placed in the table by the three lines under "What is level 3".

## For the gate

Mentions per day before and after. Every level 3 notice with what answered it and how long it waited. Every stall alert with its cause.

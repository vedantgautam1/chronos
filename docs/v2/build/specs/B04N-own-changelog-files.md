```yaml
id: B04N
title: "Each build writes its own changelog file, so builds running side by side stop clashing on the shared CHANGELOG"
size: M
model: opus
who: founder          # built by hand: it changes the guards, CODEOWNERS and the rule files (3e)
needs: [B04H]
ticks: 3
touches:
  - v2/tools/guards/checks.py                           # scope, roles: the build's own file; the shared one refused
  - v2/tools/loop/next_action.py                        # RECORD_FILES
  - v2/tools/loop/drafter.py                            # RECORDS
  - .github/CODEOWNERS                                  # the new folder has no owner
  - .claude/agents/chronos-builder-opus.md              # rules 5 and 9
  - .claude/agents/chronos-builder-sonnet.md            # the same body
  - .claude/agents/chronos-builder-haiku.md             # the same body
  - .claude/agents/chronos-reviewer.md                  # what it may correct
  - AGENTS.md                                           # Codex's copy of the rule
  - CLAUDE.md                                           # "Build loop", first point
  - docs/v2/build/templates/report.md                   # the record files' names
  - docs/v2/build/templates/review.md                   # "Role deviation"
  - docs/v2/changelog/README.md                         # new
  - v2/tests/tools/guards/test_own_changelog.py         # new
may_modify_tests: []
adds_dependencies: []
```

# B04N — Each build writes its own changelog file

*The founder's instruction of 30 Dec. By hand, after B04H. Files touched: 14, exactly M's cap.*

## Why

Every build adds its entry at the same place, the top of `docs/v2/CHANGELOG.md`. So when one build merges, the others in progress conflict with it, GitHub can't run their checks, and a sync round has to repair them.

- All 13 build pull requests among the last 60 merged into `v2-build` changed that file [Certain — run, 30 Dec].
- Six open build branches were tried against `v2-build` the same day: B04C, B04F, B04G, B04I, B46 and B50. Two conflict, B04G and B46, both in the CHANGELOG only [Certain — run].
- B04M lets two Claude builds run at once, which makes it more frequent.

Two builds that write two different files can't conflict there.

## Read first

- `specs/README.md`, in full. B04H as merged (`CODEOWNERS`, `level3.yaml` and their test).
- `guards/checks.py`: `_builder_extra`, `_reviewer_allowed`, `scope`, `roles`. `guards/gitrepo.py`: `paths_in` (what a merge commit is charged with).
- `next_action.py`: `RECORD_FILES`. `drafter.py`: `RECORDS`.

## What reads the CHANGELOG today, and what breaks

Read and tried on 30 Dec on `00a848b`: B04H's branch, with B04C, B04F, B04G and B04I merged in and none of B04H's own code yet.

**Breaks if nothing is done about it:**

| Where | What happens | This build |
|---|---|---|
| `checks.py`, `scope` | a build's own file is refused as outside `touches` | allows exactly `docs/v2/changelog/<ID>.md` |
| `checks.py`, `roles` | a reviewer correcting that file is refused | allows it |
| `CODEOWNERS` | a new folder falls under "everything is the founder's", so **every build would wait for the founder** | the folder gets no owner |
| `next_action.py`, `RECORD_FILES` | two specs that both list the folder wait for each other | adds `docs/v2/changelog/**` |
| `drafter.py`, `RECORDS` (B04C) | the file counts towards a drafted spec's 8 or 14 | adds `docs/v2/changelog/*` |
| Three builder prompts, the reviewer's, `AGENTS.md`, `CLAUDE.md`, two templates | they send the entry to the shared file | reworded |
| `specs/README.md`, `BLUEPRINT.md` | the same, and no build may edit either | Deliver 6 |

**Breaks if the shared file is simply swapped for the new one in the guards** [Certain — run]: three existing tests in `test_guards.py`:
- `test_scope_allows_the_builders_own_report_changelog_and_status`
- `test_roles_lets_a_reviewer_correct_the_record_but_never_the_code`
- `test_scope_lets_a_reviewer_correct_the_record_but_never_the_code`

So would every open build that has already written its entry: `scope` judges every commit on a branch, old ones included. Deliver 1 avoids both.

**Doesn't break, and stays as it is:**
- **The conflict repair:** `branch_ops.sync` and `resolve_changelog`, `chain.conflict_with_base` and its notices, `codex_runner.claude_sync_round`, the sync step in `v2-agent-build.yml`, and `sync` in `level3.yaml`. Builds in progress still need it (see "Not in this build").
- **`branch_kind`:** a `doc/` branch may already write anywhere in `docs/` outside the specs, and a gate branch still writes the shared file.
- **`v2-agent-build.yml`'s spec-answer prompt** ("write no … changelog"): still true.
- **`v2-record-merge`, the director and the auditor's prompt:** none reads the CHANGELOG.
- **The tests that name the CHANGELOG:** `test_codeowners`, `test_levels`, `test_two_builders`, `test_branch_ops`, `test_review_ready_conflicts`, `test_nothing_waits`, `test_codex_runner`, `test_codex_test_isolation`, `test_director`, `test_drafter` and `test_guards`. With Deliver 1 to 3 tried on a copy, all 1,414 tests in the guards' and the loop's folders passed unchanged [Certain — run].

## Deliver

1. **The guards** (`checks.py`).
   - Builder and reviewer may both write `docs/v2/changelog/<ID>.md`: this build's id, in capitals, and no other build's.
   - **The shared file is refused, once the new folder exists.** An ordinary commit that changes `docs/v2/CHANGELOG.md` is refused by `scope` when its parent commit already holds `docs/v2/changelog/README.md`. The message names the file to write instead. A spec that lists the shared file in `touches` still may.
   - **Two exceptions, so that builds in progress keep working:** a commit made before the folder reached its branch, and a merge commit (bringing `v2-build` in rewrites the shared file).
2. **`RECORD_FILES`** gains `docs/v2/changelog/**`, and **`RECORDS`** gains `docs/v2/changelog/*`. The shared file stays in both.
3. **`CODEOWNERS`:** `/docs/v2/changelog/` with no owner, beside `/docs/v2/CHANGELOG.md`.
4. **`docs/v2/changelog/README.md`,** at most 25 lines:
   - One file per build, named by its id: `B45.md`. The first line is the heading used today (`# 30 Dec 2026 — B45: what now exists`), then the same few plain points. Later rounds add to the same file.
   - Entries from before this build, and work outside a build, are in `docs/v2/CHANGELOG.md`. Merge dates are in `LEDGER.md`.
   - A build that already has an entry in the shared file leaves it there and writes anything new in its own file.
5. **The prompts and templates** say "your own `docs/v2/changelog/<id>.md`" where they now name the CHANGELOG. The three builder bodies stay identical. In `CLAUDE.md` only the first point under "Build loop" changes: the end-of-session list for other sessions still names `CHANGELOG.md`.
6. **Two pull requests beside the build's own,** because a build may not edit these files. Both are opened when this build is `needs_review`, and merged straight after it:
   - `spec/`: `specs/README.md` (the table under "Who may write what", builder rule 7, reviewer rule 7, "Severity") and `BLUEPRINT.md` (the folder tree, the reviewer's row, "Rule changes need you", the three record files, "Master-doc rules still apply").
   - `doc/`: the master doc (§0's file list, §13's "What was done, when", §14 rule 7), `CODEBASE.md` and the CHANGELOG's own header. V2-D51's row is a locked decision and isn't reworded.

## Steps

1. `test_own_changelog.py`, committed red.
2. `checks.py`, `next_action.py`, `drafter.py`, `CODEOWNERS` → green, with no existing test edited.
3. The README, the prompts, the templates and `CLAUDE.md`. The two pull requests of Deliver 6.
4. All of `v2/tests/tools/`, ruff, the guards. The report, status `needs_review`, and this build's own entry in `docs/v2/changelog/B04N.md`, the first one.

## Known answers and checks

For B06, whose spec doesn't list the shared file:

| Case | Answer |
|---|---|
| builder or reviewer writes `docs/v2/changelog/B06.md` | no finding, from `scope` or `roles` |
| builder or reviewer writes `docs/v2/changelog/B07.md` | refused by `scope` |
| builder or reviewer changes `docs/v2/CHANGELOG.md`, folder present | one `scope` finding, naming `docs/v2/changelog/B06.md` |
| the same, when the spec's `touches` lists it | no finding |
| the same, before the folder exists | no finding |
| that branch then merges `v2-build` in twice, both sides having changed the shared file | no finding either time |
| after that, an ordinary commit to the shared file | one finding |
| two builds, each with its own file | `git merge-tree`: no conflict |
| the same two builds writing the shared file | conflict (shows the test can see one) |
| two specs that share only `docs/v2/changelog/**` | the second build starts |
| a drafted S spec with 8 files and its own changelog file | within its cap |
| `CODEOWNERS` for `docs/v2/changelog/B06.md` | no owner; B04H's list test green |
| the three builder prompts, the reviewer's and `AGENTS.md` | each names `docs/v2/changelog/`; none names `docs/v2/CHANGELOG.md` |

The guard and merge rows passed on a prototype, 10 cases [Certain — run, 30 Dec]. The last four rows weren't tried.

**Existing tests this breaks: none.**

## Not in this build

- **Removing the conflict repair.** It can go once no open build branch has an entry in the shared file. That is a later build, because its tests go with it.
- **Work outside a build** (`doc/` and gate sessions) keeps using `docs/v2/CHANGELOG.md`, so two of those can still clash with each other.
- Moving old entries. A script that joins the files into one page.
- `BUILD_NOTES.md` and `COMPONENTS.md`, which builds can also clash on.

## Halt if

- Any existing test would have to change.
- B04H as merged gives `docs/v2/changelog/` an owner, or puts it on the founder's list.
- A 15th file is needed. B04K, B04L and B04M also change some of these files; if one merged first, build on its version.

## For the gate

How many CHANGELOG conflicts and sync rounds happened after this build, against before. Whether the conflict repair can be removed.

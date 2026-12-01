```yaml
id: B05C
title: "The gate's own path: the move of main passes its checks, and the cloud loop reads main"
size: S
model: opus
who: founder          # run by hand: every file it changes is founder-owned
needs: [B05B]
ticks: 2
touches:
  - v2/tools/guards/checks.py
  - v2/tools/loop/facts.py
  - v2/tests/tools/guards/test_gate_move_plumbing.py
  - v2/tests/tools/loop/test_facts_main.py
may_modify_tests: []
adds_dependencies: []
```

# B05C — the gate's own path

## Why

The G1 audit (`gates/G1-report.md` §3, findings 1–3; master doc §12 O-19) ran the gate's path end to end for the first time and found it broken in three places [Certain — run by the auditor with the repository's own scripts]:

1. **The move of `main` fails its required `guards` check.** `plumbing` reads every library B01 added (numpy, scipy, pandas, pyarrow, pytest, ruff, pyyaml, and the lock file) as "added with no spec naming it", because a gate move (`v2-build` into `main`) has no spec of its own. Nobody is on the rulesets' bypass list. This recurs at every gate that brings a library.
2. **`main` and `v2-build` conflict in two files** (`CHRONOS_V2.md`, `CHANGELOG.md`), from #16 (20 Nov, on `main` only). The gate branch may not carry a merge of `main`, and `v2-build` accepts squash merges only, so no route the rules allow brings `main` in.
3. **After the move, the cloud loop never sees the gate as done.** A cloud session's clone holds `v2-build` only; `facts.py` decides "is this gate's report on `main`?" with `git ls-tree origin/main …`, which fails silently in such a clone, so the answer is always no: `OPEN_GATE_MOVE G1` for ever, and B06 never starts. It already shows: from a cloud clone the loop lists G0 as "waiting on you", though G0's report has been on `main` since 17 Nov. No test notices (the audit's sabotage survivor F4).

**The founder chose option (a), kept narrow** (1 Dec, master doc §12 O-19): one small build before the move, limited to what the move and the cloud loop's read of `main` need. The self-switch-off and the `halted` writer (O-20) are **not** in it. Neither are the audit's other test gaps (finding 5), except the one that is the same spot as finding 3.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `docs/v2/build/gates/G1-report.md` §3, findings 1–3, and the sabotage table's survivor F4.
- `v2/tools/guards/checks.py`: `branch_kind` (the `v2-build` → `main` case) and `plumbing` (`_pyproject_rules`, `_lock_rules`); `v2/tools/guards/run_guards.sh` header (the bootstrap rule: `main` has no guard code until G1 lands, so the G1 move runs the pull request's own copy).
- `v2/tools/loop/facts.py`: `MAIN_BRANCH`, the gate's `on_main`, and `gather`.

## Deliver

1. **`plumbing` lets a gate move through for libraries the phase already reviewed.** On the gate move only (head ref `v2-build`, base ref `main`, as `branch_kind` already recognises it), a dependency added in `v2/pyproject.toml`, and a package change in `v2/uv.lock`, counts as named when **the spec of a build whose status file on the head commit reads `merged`** names it in `adds_dependencies`. Those specs reached `v2-build` through founder-approved `spec/` pull requests, and each library already passed `plumbing` on its own build's pull request. A library that no such spec names still fails, with a message naming it. Every other branch kind behaves exactly as today.
2. **The loop reads `main` from a clone that holds only `v2-build`.** `facts.gather` makes `origin/main` available before it is read (fetch `refs/heads/main` into `refs/remotes/origin/main` when it is missing), and **if `main` cannot be read at all, the loop stops with a reason that names `main`**: it never answers `OPEN_GATE_MOVE`, and never lists a gate as waiting, because a read failed. The read of the gate report itself stays as it is.
3. The two test files in `touches`, written first.
4. As for every build: `status/B05C.json`, `reports/B05C.md`, one CHANGELOG section.

## Steps

1. **The tests first** (builder rule 2), both files, as "Known answers" states them. Commit; run; they fail for the stated reason.
2. **`plumbing`.** Deliver 1. Run step 1's guard tests: green. Run the guards on the real G1 move as GitHub would (base `main`, head this branch's base on `v2-build`): `plumbing` has no findings.
3. **`facts.py`.** Deliver 2. Step 1's loop tests: green. From a fresh single-branch clone of `v2-build` (`git clone --single-branch --branch v2-build`), `next_action.py` on the real ladder no longer lists G0 as waiting.
4. **Finish** (builder rule 7).

### What the founder does, outside this build, before the move

These are GitHub settings and pull requests only he can make; the builder guides him and reads each back.

1. **Bring `main` into `v2-build` once, by a real merge.** On `v2-build`'s ruleset, tick "Allow merge commits". The builder pushes a `spec/main-into-v2-build` branch carrying a real merge of `main`, its two conflicts settled to `v2-build`'s text (which already holds #16's words, brought over by content in #74). The founder approves it and merges it with **"Create a merge commit"**, then **unticks "Allow merge commits" again**. The builder reads both settings back.
2. **The move.** Once B05C is merged: the founder opens the pull request `v2-build` → `main` (GitHub → Pull requests → New → base `main`, compare `v2-build`), reads it, approves it, and merges it with "Create a merge commit".
3. **Switch the task on.** The next tick should answer `START_BUILD B06`.

## Known answers and checks

Written before the code; these are the pass/fail rules.

**`v2/tests/tools/guards/test_gate_move_plumbing.py`** (built on temporary git repositories, as the existing guard tests are):
1. A gate move (head `v2-build`, base `main`) that adds a library named in `adds_dependencies` by the spec of a build whose status reads `merged` on the head: **no `plumbing` finding**.
2. The same move adding a second library that no such spec names: **exactly one `plumbing` finding, and it names that library**.
3. The same move where the only spec naming the library belongs to a build whose status reads `passed`, not `merged`: **one finding** (a build not yet merged has not finished its review).
4. A `v2/uv.lock` change on a gate move whose added packages all belong to libraries named as in test 1: **no finding**; with one extra unnamed package: **one finding naming it**.
5. A build branch (`claude/b99`) adding an unnamed library, and a `doc/` branch changing `v2/uv.lock`: **findings exactly as today** (same count, same text).

**`v2/tests/tools/loop/test_facts_main.py`** (temporary repositories: a remote with `main` and `v2-build`, cloned with `--single-branch --branch v2-build`):
6. Gate G1's report on `main` in the remote, the clone holding only `v2-build`: `next_action` answers **`START_BUILD B06`**-shaped (the first build after the gate), **not `OPEN_GATE_MOVE`**. This pins the audit's survivor F4.
7. G1's report on `v2-build` but not on `main`: **`OPEN_GATE_MOVE G1`**, from both a single-branch and a full clone.
8. A remote with no `main` at all (or one the clone cannot fetch): the loop **stops with a reason containing `main`**, and the answer is neither `OPEN_GATE_MOVE` nor a `WAIT_FOUNDER` that lists a gate.

**On the real repository:**
9. `run_all.py` on the real G1 move (base `main` `31e409a`, head this build's base commit on `v2-build`): `plumbing` **0 findings**, where the audit measured 8.
10. `next_action.py --ladder <abs>/docs/v2/build/LADDER.yaml` from a fresh single-branch clone of `v2-build`: `waiting_on_founder` **does not contain `G0`**.
11. `TZ=UTC uv run pytest -q`, `uv run ruff check .`, `uv run python tools/guards/run_all.py` from `v2/`: as on `v2-build`, plus the new tests.

**For the reviewer's break:** change the gate-move check to accept a spec whose build reads `passed`; test 3 goes red. Remove the fetch of `main`; test 6 goes red.

## Not in this build

The self-switch-off and the `halted` writer (O-20). The audit's other test gaps (finding 5, except F4). Anything else in `checks.py` or `facts.py`. Any change to a ruleset or to the move's required checks. Merging `main` into `v2-build` (that is the founder's step above, on a `spec/` branch, not this build's code).

## Halt if

Builder rule 9, and in particular: Deliver 1 cannot be written without reading something a pull request could forge outside the founder's review · test 9 still shows findings other than the 8 the audit named · the fetch of `main` needs credentials or a network route a scheduled cloud session does not have · any path outside `touches` has to change.

## For the gate

G1's move waits for this build. Its report states test 9's and test 10's output, pasted, and the founder's two settings read back (merge commits on, then off).

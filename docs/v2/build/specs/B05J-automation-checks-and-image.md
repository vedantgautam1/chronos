```yaml
id: B05J
title: "next_action ignores the loop's own automation jobs when judging v2-build's checks; Postgres pulled from ECR Public"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop and three workflows (16 Dec)
needs: [B05I]
ticks: 2
touches:
  - v2/tools/loop/facts.py
  - v2/tests/tools/loop/test_facts_automation_checks.py     # new
  - .github/workflows/v2-agent-build.yml
  - .github/workflows/v2.yml
  - .github/workflows/v2-guards.yml
may_modify_tests: []
adds_dependencies: []
```

# B05J — the loop's own jobs don't count as v2-build's checks; Postgres from ECR Public

*Founder decision, 16 Dec 2026, after the loop stopped following B07's merge.*

## Why

1. **A failed automation run halts the whole loop.**
   - **What happened:** v2-agent-build #13 (B08, dispatched by v2-loop #53) failed in "Initialize containers" when Docker Hub refused the `postgres:16` pull ("failed to authorize: failed to fetch oauth token") [Certain — run log, 16 Dec 20:22 UTC].
   - **How that halted the loop:** agent-build runs on the `v2-build` ref, so its failed `build` job is a check run on v2-build's head commit (`2675bcb`). `facts._checks()` calls a commit red if any check run on it failed, timed out or was cancelled. So `next_action` answered HALT ("the checks are red on v2-build itself"), and v2-loop #54 did nothing [Certain — run log of #54; `next_action.py` run read-only on `2675bcb`].
   - **The code was green:** B07's merge commit `f38216c` passed tests, test, lint and v1-oracle, and record PR #118 passed all six checks [Certain — checks API].
   - **A second trigger:** queued v2-loop runs cancelled by its concurrency group leave `chain` check runs that read as `cancelled`, and that is red too [Likely — GitHub records cancelled queued runs; not yet seen on v2-build].
2. **Docker Hub is a single point of failure** for every workflow that starts a Postgres service. `public.ecr.aws/docker/library/postgres:16` is the Docker Official Image's mirror on Amazon ECR Public. Both registries served the same image index for `postgres:16`, `sha256:a58e0deb74f7f4e9241cabc21dc18b9ba9d1e6d311fe099edbfd52fc8692c811` [Certain — read both registries' manifest APIs, 16 Dec].

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/facts.py` (`_checks`, and where `base_checks` and a build's `checks` are set), `v2/tools/loop/next_action.py` (its use of `base_checks`).
- The `services:` blocks of `.github/workflows/v2-agent-build.yml`, `v2.yml` and `v2-guards.yml`.

## Deliver

1. **`facts._checks()` ignores the loop's own automation jobs.**
   - **The list:** one named module constant, `AUTOMATION_JOBS = ("chain", "build", "resolve", "record")`. Those are the job names of v2-loop, v2-agent-build and v2-record-merge. Its comment names each job's workflow.
   - **What's ignored:** check runs with those names, in every state: success, failure, cancelled or anything else.
   - **What still counts:** every other check run, judged exactly as today. A failed, timed-out or cancelled CI check is still red.
   - **If nothing is left after ignoring:** the answer is `pending`, as today for a commit with no check runs. `next_action` halts only on `red`, so the loop goes on.
2. **Postgres from ECR Public.** In each of the three workflows, the service's `image: postgres:16` becomes `image: public.ecr.aws/docker/library/postgres:16`. Nothing else in the `services:` blocks changes. A comment says why and records the digest check.

## Steps

1. The test file, committed red.
2. Deliver 1 (green).
3. Deliver 2, then the workflow check.
4. Report, CHANGELOG and status; full suite, ruff, actionlint and guards; status `needs_review`.

## Known answers and checks

1. **`test_facts_automation_checks.py`,** calling `facts._checks` with a canned `api`:
   - **`2675bcb`'s exact set** (`chain` success, `build` failure, `chain` success) → not `red` (`pending`);
   - **a failed `tests` check**, alongside passing `chain` runs → `red`;
   - **a cancelled `chain` check** beside passing `tests`, `lint` and `v1-oracle` → `green`;
   - **a cancelled `tests` check** → `red` (CI cancellations still count);
   - **each name in `AUTOMATION_JOBS`** failing alone beside green CI → `green`;
   - **a check named `build-docs`** or `chain2` failing → `red` (names match exactly, not by prefix).
   
   Red first: the first and third fail against today's `_checks`.
2. **The workflow check** (a script, run by hand, output pasted in the report):
   - every `services:` image in `.github/workflows/` is `public.ecr.aws/docker/library/postgres:16`, and no file still names `image: postgres:16`;
   - the three `services:` blocks are otherwise unchanged from `v2-build`;
   - the two registries' manifest digests for `postgres:16` are equal at build time (printed);
   - actionlint is clean.
3. **CI on the PR:** `tests`, `guards` and `earlier-tests` start their Postgres service from ECR Public and pass. (`guards` and `earlier-tests` run the base's copy of `v2-guards.yml`, so they still pull from Docker Hub on this PR. The report says so.)
4. Guards pass locally; the full suite passes.

## Not in this build

- Pinning the image by digest. It keeps tracking the `postgres:16` tag, as today.
- Any change to how `next_action` uses `base_checks`, or to the checks of a build's own pull request.

## Halt if

- The two registries' digests differ at build time.
- A CI check of the PR's own (not the base's) workflows can't pull from ECR Public.

## For the gate

The report names v2-agent-build #13, v2-loop #53 and #54, and the digest.

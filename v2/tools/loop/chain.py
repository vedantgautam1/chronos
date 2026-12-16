"""What the loop's chain does next (B05G) -- decided by an ordinary script.

``v2-loop.yml`` runs this whenever a step may have finished (a build run, a
check run, a Codex comment) and every 45 minutes, and does what it prints. As
with ``next_action.py``, ``decide`` is a pure function of the facts, with no
I/O (asserted by a test); ``gather`` reads the facts with ``gh``; ``main``
prints the step as JSON.

The order, first match wins (spec B05G, Deliver 1):

1. an emergency stop in force (``facts.halt_in_force``: read from the issues'
   timelines, released only by the owner)                -> NONE
2. a ``v2-agent-build`` run queued or in progress          -> NONE
3. for each open ``claude/*`` pull request of a loop build, in number order:
   status ``halted``                                       -> NOTIFY halted
   status not ready for review (``building``, none, ...): what next_action says
   about this build -- RESUME_BUILD -> DISPATCH build, HALT -> NOTIFY
   ticks-exhausted, anything else -> wait. Only ``needs_review`` (what a build
   and every fix round end on) goes on to the checks and Codex.
   a required check pending (or not reported yet)          -> wait
   a required check failed      -> DISPATCH fix-checks, or NOTIFY ticks-exhausted
   Codex done on the head, an unresolved P0/P1
                                -> DISPATCH fix-review, or NOTIFY ticks-exhausted
   Codex done on the head, none -> LABEL ready-to-merge (and notify)
   Codex not done: not asked since the head -> REQUEST_REVIEW, else wait
   The first pull request with something to do wins. Any open one that is only
   waiting means nothing new starts: one build at a time.
4. no open pull request: next_action says START_BUILD or RESUME_BUILD
                                -> DISPATCH build; anything else -> NONE

Every notice is sent at most once per kind and head commit: it carries the
hidden marker ``marker(kind, head)``, and ``decide`` skips a kind already sent.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import facts as facts_mod
import ladder as ladder_mod
import next_action

REQUIRED_CHECKS = (
    "tests",
    "lint",
    "v1-oracle",
    "guards (from the base commit's copy)",
    "earlier-tests (the base's tests, this branch's package)",
)
CODEX = ("chatgpt-codex-connector", "chatgpt-codex-connector[bot]")
NOTICE_AUTHOR = "github-actions[bot]"
STEP_KINDS = ("NONE", "DISPATCH", "LABEL", "NOTIFY", "REQUEST_REVIEW")
REVIEW_READY = ("needs_review",)
MAX_THREAD_PAGES = 20
PASS = {"success", "neutral", "skipped"}
STATE = re.compile(r"codex-review-state:v1 (\{.*?\}) -->", re.DOTALL)
MARK = re.compile(r"<!-- chronos-chain:([a-z-]+):([0-9a-f]{40}) -->")
BADGE = re.compile(r"!\[(P[01]) Badge\]")


class ChainError(RuntimeError):
    """A fact could not be read. Never guessed: the run fails and notifies."""


@dataclass(frozen=True)
class Pull:
    number: int
    build: str
    head: str
    state: str | None
    ticks: int
    ticks_allowed: int
    checks: Mapping[str, str]          # check name -> pass | fail | pending
    codex: str                         # none | running | completed, for the head
    blocking: int                      # unresolved Codex P0/P1 threads
    asked_since_head: bool             # "@codex review" posted after the head commit
    notices: frozenset[str]            # "kind:head" already sent


@dataclass(frozen=True)
class Facts:
    halt_open: bool
    agent_build_active: bool
    pulls: tuple[Pull, ...]
    next_kind: str | None = None
    next_id: str | None = None
    next_reason: str = ""


@dataclass(frozen=True)
class Step:
    kind: str
    build: str | None = None
    mode: str | None = None
    pr: int | None = None
    head: str | None = None
    notice: str | None = None
    reason: str = ""

    def as_dict(self) -> dict:
        return dataclasses.asdict(self)


def marker(kind: str, head: str) -> str:
    return f"<!-- chronos-chain:{kind}:{head} -->"


def _notice(p: Pull, kind: str, reason: str, step: str = "NOTIFY") -> Step | None:
    if f"{kind}:{p.head}" in p.notices:
        return None
    return Step(step, build=p.build, pr=p.number, head=p.head, notice=kind, reason=reason)


def _fix(p: Pull, mode: str, why: str) -> Step | None:
    if p.ticks >= p.ticks_allowed:
        return _notice(p, "ticks-exhausted", f"{why}, and all {p.ticks_allowed} ticks are used")
    return Step("DISPATCH", build=p.build, mode=mode, pr=p.number, head=p.head, reason=why)


def _for_pull(p: Pull, facts: Facts) -> tuple[Step | None, bool]:
    """(the step for this pull request or None, whether it is only waiting)."""
    if p.state == "halted":
        return _notice(p, "halted", f"{p.build} halted"), False
    if p.state not in REVIEW_READY:
        about_this = facts.next_id == p.build
        if about_this and facts.next_kind in ("RESUME_BUILD", "START_BUILD"):
            return Step("DISPATCH", build=p.build, mode="build", pr=p.number, head=p.head,
                        reason=f"status {p.state}, no run active: {facts.next_reason}"), False
        if about_this and facts.next_kind == "HALT":
            return _notice(p, "ticks-exhausted", facts.next_reason), False
        return None, True
    states = [p.checks.get(name, "pending") for name in REQUIRED_CHECKS]
    if "pending" in states:
        return None, True
    if "fail" in states:
        failed = [n for n in REQUIRED_CHECKS if p.checks.get(n) == "fail"]
        return _fix(p, "fix-checks", f"required checks failed: {', '.join(failed)}"), False
    if p.codex == "completed":
        if p.blocking:
            return _fix(p, "fix-review", f"{p.blocking} open Codex P0/P1 finding(s)"), False
        return _notice(p, "ready-to-merge", "checks green, Codex found no P0/P1", "LABEL"), False
    if p.codex == "none" and not p.asked_since_head:
        return Step("REQUEST_REVIEW", build=p.build, pr=p.number, head=p.head,
                    reason="checks green; Codex not asked about this head"), False
    return None, True


def decide(facts: Facts) -> Step:
    """The chain's next step, and why, in one line of plain words."""
    if facts.halt_open:
        return Step("NONE", reason="an issue labelled chronos-halt is open")
    if facts.agent_build_active:
        return Step("NONE", reason="a v2-agent-build run is in progress or queued")
    waiting = []
    for p in facts.pulls:
        step, wait = _for_pull(p, facts)
        if step is not None:
            return step
        if wait:
            waiting.append(f"#{p.number}")
    if waiting:
        return Step("NONE", reason=f"waiting on {', '.join(waiting)} (checks or Codex)")
    if facts.pulls:
        return Step("NONE", reason="every open build pull request has been dealt with")
    if facts.next_kind in ("START_BUILD", "RESUME_BUILD") and facts.next_id:
        return Step("DISPATCH", build=facts.next_id, mode="build", reason=facts.next_reason)
    return Step("NONE", reason=f"next_action: {facts.next_kind} {facts.next_reason}".strip())


# ------------------------------------------------------------------- reading


def codex_state(bodies: list[str], head: str) -> str:
    """none | running | completed, for ``head``, from Codex's summary comments."""
    for body in reversed(bodies):
        found = STATE.search(body)
        if not found:
            continue
        review = json.loads(found.group(1)).get("code_review") or {}
        if review.get("commit_sha") != head:
            return "none"
        return "completed" if review.get("status") == "completed" else "running"
    return "none"


def check_states(runs: list[dict]) -> dict[str, str]:
    """Each check's latest run reduced to pass | fail | pending."""
    latest: dict[str, dict] = {}
    for run in sorted(runs, key=lambda r: r["id"]):
        latest[run["name"]] = run
    return {
        name: "pending" if r["status"] != "completed" else ("pass" if r["conclusion"] in PASS else "fail")
        for name, r in latest.items()
    }


def notices_in(bodies: list[str]) -> frozenset[str]:
    return frozenset(f"{k}:{h}" for body in bodies for k, h in MARK.findall(body))


def blocking_threads(nodes: list[dict]) -> int:
    count = 0
    for t in nodes:
        first = (t.get("comments") or {}).get("nodes") or [{}]
        login = (first[0].get("author") or {}).get("login")
        if not t.get("isResolved") and login in CODEX and BADGE.search(first[0].get("body", "")):
            count += 1
    return count


def _gh(*args: str) -> str:
    done = subprocess.run(("gh", *args), capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ChainError(f"gh {' '.join(args[:3])} failed: {done.stderr.strip()[:200]}")
    return done.stdout


def _items(repo: str, path: str) -> list[dict]:
    out = _gh("api", "--paginate", f"repos/{repo}/{path}", "--jq", ".[]")
    return [json.loads(line) for line in out.splitlines() if line.strip()]


THREADS = """query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) { pullRequest(number: $number) {
    reviewThreads(first: 100, after: $after) { pageInfo { hasNextPage endCursor }
      nodes { isResolved comments(first: 1) { nodes { author { login } body } } } } } } }"""


def review_threads(repo: str, number: int) -> list[dict]:
    """Every review thread, read to the last page. A read that can't finish
    raises: a missed page could hide an open P0/P1 and label the PR ready."""
    owner, name = repo.split("/")
    nodes: list[dict] = []
    after = ""
    for _ in range(MAX_THREAD_PAGES):
        args = ["api", "graphql", "-F", f"owner={owner}", "-F", f"name={name}",
                "-F", f"number={number}", "-f", f"query={THREADS}"]
        if after:
            args += ["-f", f"after={after}"]
        conn = json.loads(_gh(*args))["data"]["repository"]["pullRequest"]["reviewThreads"]
        nodes += conn["nodes"]
        info = conn.get("pageInfo") or {}
        after = info.get("endCursor") or ""
        if not info.get("hasNextPage"):
            return nodes
        if not after:
            break
    raise ChainError(f"the review threads of #{number} could not be read to the last page; nothing declared")


def halt_from_timelines(repo: str, owner: str) -> bool:
    """The emergency stop as facts.py reads it: from every halt issue's
    timeline, ended only by the owner closing it or removing the label."""
    return facts_mod.halt_in_force(facts_mod._halt_issues(facts_mod._api, repo, "chronos-halt"), owner)


def _pull(repo: str, pr: dict, entry) -> Pull:
    number, head = pr["number"], pr["head"]["sha"]
    raw = _gh("api", "-H", "Accept: application/vnd.github.raw+json",
              f"repos/{repo}/contents/docs/v2/build/status/{entry.id}.json?ref={head}")
    status = json.loads(raw)
    runs = json.loads(_gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))["check_runs"]
    when = json.loads(_gh("api", f"repos/{repo}/commits/{head}"))["commit"]["committer"]["date"]
    comments = _items(repo, f"issues/{number}/comments?per_page=100")
    by = {c: [x for x in comments if x["user"]["login"] in c] for c in (CODEX, (NOTICE_AUTHOR,))}
    nodes = review_threads(repo, number)
    return Pull(
        number=number, build=entry.id, head=head, state=status.get("state"),
        ticks=int(status.get("ticks") or 0), ticks_allowed=int(entry.ticks or 0),
        checks=check_states(runs),
        codex=codex_state([c["body"] for c in by[CODEX]], head),
        blocking=blocking_threads(nodes),
        asked_since_head=any(c["body"].strip() == "@codex review" and c["created_at"] >= when
                             for c in comments),
        notices=notices_in([c["body"] for c in by[(NOTICE_AUTHOR,)]]),
    )


def gather(ladder, repo_dir: Path, repo: str, owner: str, ignore_run: str = "") -> Facts:
    if halt_from_timelines(repo, owner):
        return Facts(halt_open=True, agent_build_active=False, pulls=())
    active = False
    for status in ("queued", "in_progress", "waiting", "pending", "requested"):
        runs = json.loads(_gh("api", f"repos/{repo}/actions/workflows/v2-agent-build.yml/runs"
                                      f"?status={status}&per_page=100"))["workflow_runs"]
        active = active or any(str(r["id"]) != str(ignore_run) for r in runs)
    pulls = []
    for pr in sorted(_items(repo, "pulls?state=open&base=v2-build&per_page=100"), key=lambda p: p["number"]):
        ref = pr["head"]["ref"]
        entry = next((e for e in ladder if not e.gate and ladder.branch_for(e.id) == ref), None)
        if pr["head"]["repo"]["full_name"] == repo and entry is not None and entry.who == "loop":
            pulls.append(_pull(repo, pr, entry))
    nxt: dict = {}
    if not pulls or any(p.state not in (*REVIEW_READY, "halted") for p in pulls):
        nxt = next_action.decide(ladder, facts_mod.gather(ladder, repo_dir, repo, owner),
                                 datetime.now(UTC)).as_dict()
    return Facts(halt_open=False, agent_build_active=active, pulls=tuple(pulls),
                 next_kind=nxt.get("kind"), next_id=nxt.get("id"), next_reason=nxt.get("reason", ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the chain's next step as JSON.")
    parser.add_argument("--ladder", default="docs/v2/build/LADDER.yaml")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--github-repo", default="vedantgautam1/chronos")
    parser.add_argument("--owner", default="vedantgautam1")
    parser.add_argument("--ignore-run", default="", help="this run's id, when run from v2-agent-build")
    args = parser.parse_args(argv)

    ladder = ladder_mod.load(args.ladder, spec_root=Path(args.ladder).parent)
    step = decide(gather(ladder, Path(args.repo), args.github_repo, args.owner, args.ignore_run))
    print(json.dumps(step.as_dict(), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

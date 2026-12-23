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
   conflicting with v2-build (B05Z, ``conflict_with_base``) -> NOTIFY conflict, once
                                   per head (GitHub runs no check on a conflict);
                                   Codex-built: wait, the runner merges it
   a required check pending (or not reported yet)          -> wait
   a required check failed      -> DISPATCH fix-checks, or NOTIFY ticks-exhausted
   Codex done on the head, an unresolved P0/P1
                                -> DISPATCH fix-review, or NOTIFY ticks-exhausted
   Codex done on the head, none -> LABEL ready-to-merge (and notify), or, with
                                   AUTO_MERGE=on and merge_blocker() None, MERGE (B05H)
   Codex not done: not asked since the head -> REQUEST_REVIEW, else wait
   The first pull request with something to do wins. Any open one that is only
   waiting means nothing new starts: one build at a time.
4. no open pull request: next_action says START_BUILD or RESUME_BUILD
                                -> DISPATCH build; anything else -> NONE

The auto-merge switch (B05H) is off unless the repository variable AUTO_MERGE
is exactly ``on``. Then a pull request merges only if all four hold for its
head: the five required checks passed; Codex completed a review of the head
and left no inline comment on it, of any severity; the build's ladder size is
S or M; and no changed path is founder-owned (the last matching line of
v2-build's CODEOWNERS names an owner; an unreadable file list counts as owned).
Otherwise it is labelled, and the notice names the condition that failed.

Every notice is sent at most once per kind and head commit: it carries the
hidden marker ``marker(kind, head)``, and ``decide`` skips a kind already sent.

The halt notice and the answer (B05M). A halted build's notice is
``halt_notice``: one sentence, the question, the options lettered (a), (b),
(c), and "Reply /answer a (or b, c)", cleaned of code, paths and links and
capped under 150 words. ``answer_of`` reads the answer from the pull request's
comments on every run: ``/answer <letter>`` alone, by the owner (login AND
association OWNER), after the head commit, naming an option; anything else is
ignored and logged. An option with no spec change -> CLEAR; one that begins
"Spec change:" -> DISPATCH amend-spec once, then wait for the spec pull request
``spec/<id>-answer-<letter>-<head7>``: merged -> CLEAR, closed -> a notice.
Running out of ticks still answers NOTIFY ticks-exhausted (B05G's frozen tests);
v2-loop turns that notice into a halt written to the status file.

A merge that was never recorded (B05N, Codex's P2 on #95). A v2-record-merge
run that is cancelled, times out or fails leaves the build ``needs_review`` on
v2-build. ``merged_unrecorded`` reads every ``claude/*`` pull request of this
repository merged into v2-build in the last ``RECORD_DAYS`` days. One whose
status still says ``needs_review``, with no ``doc/<id>-merged`` pull request
open and no record run active, is unrecorded. For the oldest, right after the
emergency stop: RECORD once per merge commit (v2-loop dispatches the record),
then, if it is still unrecorded, the notice ``record-failed`` once.

Two builders (B05L). A pull request is Claude's or Codex's, as its ladder
entry's ``builder`` says. Claude-built ones go through the order above. For a
Codex-built one the chain never dispatches a build or fix round (Codex's
runner on the VPS does those, B05Q) and never asks Codex to review it: the
reviewer is always the other vendor. Halted, it is answered like any other.
Only Claude-built pull requests stop the fallback start, and the start asks
next_action for Claude's builds.

The Claude review (B05P). A Codex-built pull request with green checks and no
Claude review of its head -> DISPATCH review, once per head (the marker
``review-asked``); v2-agent-build's mode ``review`` runs the reviewer and
review_post.py posts its findings. ``claude_review_state`` reads the review
from github-actions[bot]'s summary markers for the head; its blocking findings
are the bot's unresolved threads starting ``**[P0]`` or ``**[P1]``. Blocking ->
wait (B05Q's runner fixes them); clean -> LABEL or MERGE, as for any build,
with the Claude review standing where Codex's does.
"""

from __future__ import annotations

import argparse
import dataclasses
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import branch_ops
import facts as facts_mod
import ladder as ladder_mod
import next_action

# The guards' CODEOWNERS evaluator (last match wins, an ownerless line removes
# ownership), loaded from its file: tools/guards is not on this script's path.
_spec = importlib.util.spec_from_file_location("chain_codeowners", Path(__file__).parents[1] / "guards/codeowners.py")
codeowners = sys.modules.setdefault("chain_codeowners", importlib.util.module_from_spec(_spec))
_spec.loader.exec_module(codeowners)

REQUIRED_CHECKS = (
    "tests",
    "lint",
    "v1-oracle",
    "guards (from the base commit's copy)",
    "earlier-tests (the base's tests, this branch's package)",
)
CODEX = ("chatgpt-codex-connector", "chatgpt-codex-connector[bot]")
NOTICE_AUTHOR = "github-actions[bot]"
STEP_KINDS = ("NONE", "DISPATCH", "LABEL", "NOTIFY", "REQUEST_REVIEW", "MERGE", "CLEAR", "RECORD")
MERGEABLE_SIZES = ("S", "M")
REVIEW_READY = ("needs_review",)
CONFLICTS = ("changelog", "other")  # B05Z: the Pull.conflict values that stop a pull request's checks
MAX_THREAD_PAGES = 20
PASS = {"success", "neutral", "skipped"}
CLAUDE_REVIEW = re.compile(r"<!-- chronos-claude-review:v1 (\{.*?\}) -->")
CLAUDE_BLOCKING = ("**[P0]", "**[P1]")
BOT_LOGINS = ("github-actions", NOTICE_AUTHOR)  # GraphQL drops "[bot]"
STATE = re.compile(r"codex-review-state:v1 (\{.*?\}) -->", re.DOTALL)
MARK = re.compile(r"<!-- chronos-chain:([a-z-]+):([0-9a-f]{40}) -->")
RECORD_DAYS = 7
# B05R: a merge younger than this is never recorded or reported. The record run is
# limited to 45 minutes, so a merge an hour old whose status still says needs_review
# really was not recorded.
RECORD_GRACE_MINUTES = 60
BUILD_REF = re.compile(r"claude/(b\d+[a-z]?)")
BADGE = re.compile(r"!\[(P[01]) Badge\]")
ANSWER = re.compile(r"/answer\s+([a-z])", re.IGNORECASE)
SPEC_CHANGE = branch_ops.SPEC_CHANGE
REVIEW = branch_ops.REVIEW  # B05W
REASON_WORDS, OPTION_WORDS = 50, 25
LINK = re.compile(r"https?://\S+?(?=[,.;:!?)]*(?:\s|$))")
PATHLIKE = re.compile(r"[\w.~-]*/[\w./~-]*\.\w+|\b[\w-]+(?:\.[\w-]+)*\.(?:py|md|json|yaml|yml|toml)\b")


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
    size: str = ""                     # the build's ladder size (B05H)
    codex_comments: int = 0            # Codex inline comments on the head commit, any severity
    files: tuple[str, ...] | None = None  # changed paths; None: not read, or unreadable
    reason: str = ""                   # halt_reason at the head (B05M)
    options: tuple[str, ...] = ()      # halt_options at the head, RECORD entries included
    answers: tuple[dict, ...] = ()     # "/answer" comments: login, association, body, created_at
    head_date: str = ""                # the head commit's date, ISO 8601
    url: str = ""                      # the pull request's link
    spec_pr: int | None = None         # the answer's spec pull request, if one exists
    spec_pr_state: str | None = None   # open | merged | closed
    builder: str = "claude"            # the ladder entry's builder (B05L)
    claude_review: str = "none"        # none | completed | blocking=n, for the head (B05P)
    claude_blocking: int = 0           # the bot's unresolved [P0]/[P1] threads
    claude_comments: int = 0           # the bot's inline comments on the head, any severity
    conflict: str = "none"             # B05Z: none | changelog | other | unknown, against v2-build


@dataclass(frozen=True)
class Merged:
    """A build pull request merged into v2-build lately, and whether it was recorded (B05N)."""

    number: int
    build: str
    merge_sha: str
    merged_at: str                     # ISO 8601, UTC
    status: str | None                 # status/<id>.json's state on v2-build
    record_pr_open: bool = False       # doc/<id>-merged is open
    notices: frozenset[str] = frozenset()  # "kind:sha" markers by this workflow on that pull request


@dataclass(frozen=True)
class Facts:
    halt_open: bool
    agent_build_active: bool
    pulls: tuple[Pull, ...]
    next_kind: str | None = None
    next_id: str | None = None
    next_reason: str = ""
    auto_merge: bool = False
    codeowners: str | None = None      # v2-build's CODEOWNERS; None: unreadable
    owner: str = "vedantgautam1"       # the only account whose /answer counts (B05M)
    merged: tuple[Merged, ...] = ()    # recent merges, recorded or not (B05N)
    record_run_active: bool = False    # a v2-record-merge run queued or in progress
    now: datetime | None = None        # when the facts were read (B05R); None: no grace applied


@dataclass(frozen=True)
class Step:
    kind: str
    build: str | None = None
    mode: str | None = None
    pr: int | None = None
    head: str | None = None
    notice: str | None = None
    reason: str = ""
    letter: str | None = None          # the founder's answer (B05M)
    spec_pr: int | None = None         # the merged spec pull request a CLEAR names
    text: str | None = None            # the notice's text, when chain.py writes it
    why: str | None = None             # ticks-exhausted: what the last round left undone
    ticks_allowed: int | None = None   # ticks-exhausted: the spec's ticks, for the halt write
    review: bool = False               # B05W: a CLEAR on a "Review:" answer

    def as_dict(self) -> dict:
        return dataclasses.asdict(self)


def marker(kind: str, head: str) -> str:
    return f"<!-- chronos-chain:{kind}:{head} -->"


def _notice(p: Pull, kind: str, reason: str, step: str = "NOTIFY", text: str | None = None,
            **extra) -> Step | None:
    if f"{kind}:{p.head}" in p.notices:
        return None
    return Step(step, build=p.build, pr=p.number, head=p.head, notice=kind, reason=reason, text=text,
                **extra)


def _clean(text: str, cap: int) -> str:
    """No backticks, paths or links; at most ``cap`` words, cut with an ellipsis."""
    text = LINK.sub("a link", text.replace("`", ""))
    text = PATHLIKE.sub("a file", text)
    words = text.split()
    return " ".join(words[:cap]) + "…" if len(words) > cap else " ".join(words)


def halt_notice(build: str, reason: str, options, pr_url: str, owner: str = "vedantgautam1") -> str:
    """The halt notice, in plain words, under 150 words with three options."""
    lettered = branch_ops.lettered(options)
    lines = [f"@{owner} {build} halted. {_clean(reason or '', REASON_WORDS)}".rstrip(), ""]
    if not lettered:
        lines += ["No options were given: reply on this pull request.", ""]
    else:
        letters = [chr(ord("a") + i) for i in range(len(lettered))]
        lines += [f"({x}) {_clean(o, OPTION_WORDS)}" for x, o in zip(letters, lettered, strict=True)]
        rest = f" (or {', '.join(letters[1:])})" if len(letters) > 1 else ""
        lines += ["", f"Reply /answer {letters[0]}{rest}.", ""]
    return "\n".join([*lines, pr_url])


def answer_of(p: Pull, owner: str) -> tuple[str | None, list[str]]:
    """(the founder's latest valid answer, or None; every ignored /answer, as a log line)."""
    letter, ignored = None, []
    lettered = branch_ops.lettered(p.options)
    for c in sorted(p.answers, key=lambda c: c.get("created_at") or ""):
        found = ANSWER.fullmatch((c.get("body") or "").strip())
        why = None
        if found is None:
            why = "not '/answer <letter>' alone"
        elif c.get("login") != owner or c.get("association") != "OWNER":
            why = "not the owner"
        elif p.state != "halted":
            why = f"{p.build} is not halted"
        elif (c.get("created_at") or "") <= p.head_date:
            why = "written before the halt's head commit"
        elif ord(found.group(1).lower()) - ord("a") >= len(lettered):
            why = f"there is no option ({found.group(1).lower()})"
        if why:
            ignored.append(f"ignored /answer from {c.get('login')} ({c.get('association')}) on #{p.number}: {why}")
        else:
            letter = found.group(1).lower()
    return letter, ignored


def _halted(p: Pull, facts: Facts) -> Step | None:
    problems = branch_ops.halt_option_problems(p.options)
    if problems:  # B05W: a mislabelled halt can't be answered into the wrong action
        text = (f"@{facts.owner} {p.build} halted, but its options can't be answered as written: "
                + "; ".join(_clean(x, OPTION_WORDS) for x in problems)
                + ". No answer to it will be acted on. Rewrite the options on the branch.\n\n" + p.url)
        return _notice(p, "halt-malformed", f"{p.build}'s halt options are malformed", text=text)
    letter, _ = answer_of(p, facts.owner)
    if letter is None:
        text = halt_notice(p.build, p.reason, p.options, p.url, facts.owner)
        return _notice(p, "halted", f"{p.build} halted", text=text)
    option = branch_ops.lettered(p.options)[ord(letter) - ord("a")]
    step = {"build": p.build, "pr": p.number, "head": p.head, "letter": letter}
    if option.startswith(REVIEW):
        return Step("CLEAR", **step, review=True,
                    reason=f"the founder answered ({letter}): send it to review as it stands")
    if not option.startswith(SPEC_CHANGE):
        return Step("CLEAR", **step, reason=f"the founder answered ({letter}), which needs no spec change")
    if p.spec_pr_state == "merged":
        return Step("CLEAR", **step, spec_pr=p.spec_pr,
                    reason=f"the spec change #{p.spec_pr} for ({letter}) is merged")
    if p.spec_pr_state == "open":
        return None
    if p.spec_pr_state == "closed":
        return _notice(p, "spec-amend-closed", f"spec change #{p.spec_pr} closed unmerged",
                       text=f"The spec change #{p.spec_pr} for option ({letter}) was closed without "
                            f"merging; {p.build} stays halted.")
    if f"spec-amend-{letter}:{p.head}" not in p.notices:
        return Step("DISPATCH", **step, mode="amend-spec", notice=f"spec-amend-{letter}",
                    reason=f"the founder answered ({letter}), which needs a spec change")
    return _notice(p, "spec-amend-missing", f"no spec pull request for ({letter})",
                   text=f"The spec change for option ({letter}) wasn't opened. The run is linked.")


def _fix(p: Pull, mode: str, why: str) -> Step | None:
    if p.ticks >= p.ticks_allowed:
        return _notice(p, "ticks-exhausted", f"{why}, and all {p.ticks_allowed} ticks are used",
                       why=why, ticks_allowed=p.ticks_allowed)
    return Step("DISPATCH", build=p.build, mode=mode, pr=p.number, head=p.head, reason=why)


def switch_on(value: str | None) -> bool:
    """AUTO_MERGE is on only when it is exactly "on"; anything else, unset included, is off."""
    return value == "on"


def merge_blocker(p: Pull, facts: Facts) -> str | None:
    """The first of the four auto-merge conditions that fails, in plain words, or None."""
    if any(p.checks.get(name) != "pass" for name in REQUIRED_CHECKS):
        return "not all five required checks passed on the head"
    vendor, review, comments = (("Codex", p.codex, p.codex_comments) if p.builder == "claude" else
                                ("Claude", "completed" if p.claude_review != "none" else "none", p.claude_comments))
    if review != "completed":
        return f"{vendor} has not completed a review of the head commit"
    if comments:
        return f"{vendor} left {comments} inline comment(s) on the head commit"
    if p.size not in MERGEABLE_SIZES:
        return f"the build's ladder size is {p.size or 'unknown'}, not S or M"
    if p.files is None or facts.codeowners is None:
        return "the changed files or CODEOWNERS could not be read, so a founder-owned path counts as touched"
    rules = codeowners.CodeOwners(facts.codeowners)
    owned = [f for f in p.files if rules.owners_of(f)]
    if owned:
        return f"it touches founder-owned paths: {', '.join(owned[:5])}"
    return None


def _ready(p: Pull, facts: Facts) -> Step | None:
    """Checks green and Codex clean of P0/P1: merge (switch on, all four hold) or label."""
    blocker = merge_blocker(p, facts) if facts.auto_merge else None
    if facts.auto_merge and blocker is None:
        return _notice(p, "merged-automatically", "AUTO_MERGE=on and all four conditions hold", "MERGE")
    vendor = "Codex" if p.builder == "claude" else "Claude"
    why = f"not merged automatically: {blocker}" if blocker else f"checks green, {vendor} found no P0/P1"
    text = None if p.builder == "claude" else (
        f"#{p.number} ({p.build}, Codex-built) is ready to merge: required checks green, "
        f"the Claude review found no P0/P1 on {p.head[:7]}.")
    return _notice(p, "ready-to-merge", why, "LABEL", text=text)


def conflict_text(p: Pull) -> str:
    """B05Z: the plain notice for a Claude-built pull request that conflicts with v2-build."""
    if p.conflict == "changelog":
        return (f"#{p.number} ({p.build}) can't run its checks: its CHANGELOG entry conflicts with v2-build. "
                "Merging v2-build into the branch fixes it (keep both entries, newest first).")
    return (f"#{p.number} ({p.build}) conflicts with v2-build in files other than the CHANGELOG, "
            "so its checks can't run. It needs a merge by hand.")


def _for_pull(p: Pull, facts: Facts) -> tuple[Step | None, bool]:
    """(the step for this pull request or None, whether it is only waiting)."""
    if p.state == "halted":
        return _halted(p, facts), False
    if p.state in REVIEW_READY and p.conflict in CONFLICTS:  # B05Z: no check runs on a conflict
        step = _notice(p, "conflict", f"conflicts with v2-build ({p.conflict})", text=conflict_text(p))
        return step, step is None
    if p.state not in REVIEW_READY:
        about_this = facts.next_id == p.build
        if about_this and facts.next_kind in ("RESUME_BUILD", "START_BUILD"):
            return Step("DISPATCH", build=p.build, mode="build", pr=p.number, head=p.head,
                        reason=f"status {p.state}, no run active: {facts.next_reason}"), False
        if about_this and facts.next_kind == "HALT":
            return _notice(p, "ticks-exhausted", facts.next_reason,
                           why="its last round left it unfinished", ticks_allowed=p.ticks_allowed), False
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
        return _ready(p, facts), False
    if p.codex == "none" and not p.asked_since_head:
        return Step("REQUEST_REVIEW", build=p.build, pr=p.number, head=p.head,
                    reason="checks green; Codex not asked about this head"), False
    return None, True


def _record(facts: Facts) -> Step | None:
    """B05N: the oldest merge never recorded: RECORD once, then record-failed once."""
    if facts.record_run_active:
        return None
    for m in sorted(facts.merged, key=lambda m: (m.merged_at, m.number)):
        if m.status != "needs_review" or m.record_pr_open:
            continue
        age = facts.now - datetime.fromisoformat(m.merged_at) if facts.now else None
        if age is not None and age.total_seconds() < RECORD_GRACE_MINUTES * 60:
            continue  # B05R: too young to judge; the record run may still be landing
        if f"record-asked:{m.merge_sha}" not in m.notices:
            return Step("RECORD", build=m.build, pr=m.number, head=m.merge_sha, notice="record-asked",
                        reason=f"#{m.number} ({m.build}) merged at {m.merged_at} and is not recorded")
        if f"record-failed:{m.merge_sha}" not in m.notices:
            return Step("NOTIFY", build=m.build, pr=m.number, head=m.merge_sha, notice="record-failed",
                        reason="the record was retried once and is still missing",
                        text=f"The merge record for {m.build} (#{m.number}) didn't happen after a retry. "
                             "Record it by hand (rule 6).")
    return None


def _for_codex_pull(p: Pull, facts: Facts) -> tuple[Step | None, str | None]:
    """B05L, B05P: (the step for a Codex-built pull request, or why it waits).
    Never a build, fix or Codex review round: the reviewer is the other vendor."""
    if p.state == "halted":
        return _halted(p, facts), None
    if p.state not in REVIEW_READY:
        return None, "Codex's runner works on it (B05Q)"
    if p.conflict in CONFLICTS:
        return None, "conflicts with v2-build; Codex's runner brings it up to date (B05Z)"
    states = [p.checks.get(name, "pending") for name in REQUIRED_CHECKS]
    if "fail" in states:
        return None, "a check failed; Codex's runner fixes it (B05Q)"
    if "pending" in states:
        return None, "checks"
    if p.claude_review == "none":
        if f"review-asked:{p.head}" in p.notices:
            return None, "the Claude review of the head is asked for"
        return Step("DISPATCH", build=p.build, mode="review", pr=p.number, head=p.head, notice="review-asked",
                    reason="checks green; no Claude review of this head yet"), None
    if p.claude_blocking:
        return None, f"{p.claude_blocking} open Claude P0/P1 finding(s); B05Q's runner fixes Codex-built pull requests"
    return _ready(p, facts), None


def decide(facts: Facts) -> Step:
    """The chain's next step, and why, in one line of plain words."""
    if facts.halt_open:
        return Step("NONE", reason="an issue labelled chronos-halt is open")
    record = _record(facts)
    if record is not None:
        return record
    if facts.agent_build_active:
        return Step("NONE", reason="a v2-agent-build run is in progress or queued")
    waiting, others = [], []
    for p in facts.pulls:
        if p.builder != "claude":  # B05L: Codex-built
            step, why = _for_codex_pull(p, facts)
            if step is not None:
                return step
            if why:
                others.append(f"#{p.number} ({why})")
            continue
        step, wait = _for_pull(p, facts)
        if step is not None:
            return step
        if wait:
            waiting.append(f"#{p.number}")
    also = f"; Codex-built: {', '.join(others)}" if others else ""
    if waiting:
        return Step("NONE", reason=f"waiting on {', '.join(waiting)} (checks or Codex){also}")
    if any(p.builder == "claude" for p in facts.pulls):
        return Step("NONE", reason=f"every open build pull request has been dealt with{also}")
    if (facts.next_kind in ("START_BUILD", "RESUME_BUILD") and facts.next_id
            and facts.next_id not in {p.build for p in facts.pulls}):
        return Step("DISPATCH", build=facts.next_id, mode="build", reason=facts.next_reason)
    return Step("NONE", reason=f"next_action: {facts.next_kind} {facts.next_reason}".strip() + also)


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


def codex_comments_on(comments: list[dict], head: str) -> int:
    """Codex's inline review comments made on ``head`` (any severity)."""
    return sum(1 for c in comments if (c.get("user") or {}).get("login") in CODEX
               and c.get("original_commit_id") == head)


def notices_in(bodies: list[str]) -> frozenset[str]:
    return frozenset(f"{k}:{h}" for body in bodies for k, h in MARK.findall(body))


def claude_review_state(comments: list[dict], head: str) -> str:
    """none | completed | blocking=n: the latest Claude review marker for ``head``
    from github-actions[bot] (B05P). Anyone else's marker, or one for another head, is ignored."""
    state = "none"
    for c in comments:
        if (c.get("user") or {}).get("login") not in BOT_LOGINS:
            continue
        for raw in CLAUDE_REVIEW.findall(c.get("body") or ""):
            try:
                mark = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if mark.get("head") == head and isinstance(mark.get("blocking"), int):
                state = f"blocking={mark['blocking']}" if mark["blocking"] else "completed"
    return state


def claude_blocking_threads(nodes: list[dict]) -> int:
    """Unresolved threads opened by github-actions[bot] with a [P0] or [P1] tag (B05P)."""
    count = 0
    for t in nodes:
        first = ((t.get("comments") or {}).get("nodes") or [{}])[0]
        login = (first.get("author") or {}).get("login")
        if not t.get("isResolved") and login in BOT_LOGINS and (first.get("body") or "").startswith(CLAUDE_BLOCKING):
            count += 1
    return count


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


def changed_files(repo: str, number: int) -> tuple[str, ...] | None:
    """The pull request's changed paths, or None if the list can't be read whole.

    A rename gives both paths, its ``filename`` and its ``previous_filename``
    (B05I, Codex P2 on #112): moving a founder-owned file out of its folder
    still touches it. Completeness counts API file records, not paths."""
    try:
        records = _items(repo, f"pulls/{number}/files?per_page=100")
        names = tuple(path for f in records for path in (f["filename"], f.get("previous_filename")) if path)
        total = json.loads(_gh("api", f"repos/{repo}/pulls/{number}"))["changed_files"]
    except (ChainError, KeyError, TypeError, ValueError):
        return None
    return names if len(records) == total else None


def spec_pull(repo: str, build: str, letter: str, head: str) -> tuple[int | None, str | None]:
    """The answer's spec pull request, from ``spec/<id>-answer-<letter>-<head7>``: (number, state)."""
    branch = f"spec/{build.lower()}-answer-{letter}-{head[:7]}"
    prs = _items(repo, f"pulls?state=all&head={repo.split('/')[0]}:{branch}&per_page=100")
    if not prs:
        return None, None
    pr = max(prs, key=lambda x: x["number"])
    return pr["number"], "merged" if pr.get("merged_at") else pr["state"]


def _allowed(entry) -> int:
    """B05W: the build's ticks plus any the founder granted (``extra_ticks``)."""
    return int(getattr(entry, "allowed", None) or entry.ticks or 0)


def _pull(repo: str, pr: dict, entry, auto_merge: bool = False, owner: str = "vedantgautam1") -> Pull:
    number, head = pr["number"], pr["head"]["sha"]
    raw = _gh("api", "-H", "Accept: application/vnd.github.raw+json",
              f"repos/{repo}/contents/docs/v2/build/status/{entry.id}.json?ref={head}")
    status = json.loads(raw)
    runs = json.loads(_gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))["check_runs"]
    when = json.loads(_gh("api", f"repos/{repo}/commits/{head}"))["commit"]["committer"]["date"]
    comments = _items(repo, f"issues/{number}/comments?per_page=100")
    by = {c: [x for x in comments if x["user"]["login"] in c] for c in (CODEX, (NOTICE_AUTHOR,))}
    nodes = review_threads(repo, number)
    answers = tuple(
        {"login": c["user"]["login"], "association": c.get("author_association"),
         "body": c["body"], "created_at": c["created_at"]}
        for c in comments if (c.get("body") or "").lstrip().lower().startswith("/answer"))
    inline = _items(repo, f"pulls/{number}/comments?per_page=100") if auto_merge else []
    builder = getattr(entry, "builder", "claude")
    pull = Pull(
        number=number, build=entry.id, head=head, state=status.get("state"),
        ticks=int(status.get("ticks") or 0), ticks_allowed=_allowed(entry),
        checks=check_states(runs),
        codex=codex_state([c["body"] for c in by[CODEX]], head),
        blocking=blocking_threads(nodes),
        asked_since_head=any(c["body"].strip() == "@codex review" and c["created_at"] >= when
                             for c in comments),
        notices=notices_in([c["body"] for c in by[(NOTICE_AUTHOR,)]]),
        size=entry.size or "",
        codex_comments=codex_comments_on(inline, head),
        files=changed_files(repo, number) if auto_merge else None,
        reason=status.get("halt_reason") or "",
        options=tuple(str(o) for o in status.get("halt_options") or ()),
        answers=answers, head_date=when, url=pr.get("html_url", ""),
        builder=builder,
        claude_review=claude_review_state(comments, head) if builder != "claude" else "none",
        claude_blocking=claude_blocking_threads(nodes) if builder != "claude" else 0,
        claude_comments=sum(1 for c in inline if (c.get("user") or {}).get("login") in BOT_LOGINS
                            and c.get("original_commit_id") == head),
    )
    letter, _ = answer_of(pull, owner)
    if letter and pull.state == "halted":
        number_, state_ = spec_pull(repo, entry.id, letter, head)
        pull = dataclasses.replace(pull, spec_pr=number_, spec_pr_state=state_)
    return pull


def merged_unrecorded(repo: str, repo_dir: Path, open_pulls: list[dict], now: datetime,
                      read_status=None) -> tuple[Merged, ...]:
    """Every claude/* pull request of this repository merged into v2-build in the
    last RECORD_DAYS days, with its status on this checkout (B05N). B05R: where the
    checkout says needs_review, ``read_status(repo, build)`` reads the live status
    instead (``gather`` passes ``live_status``); a read that fails raises."""
    since = now.timestamp() - RECORD_DAYS * 86400
    open_refs = {p["head"]["ref"] for p in open_pulls if (p["head"].get("repo") or {}).get("full_name") == repo}
    out = []
    for pr in _items(repo, "pulls?state=closed&base=v2-build&sort=updated&direction=desc&per_page=100"):
        when, head = pr.get("merged_at"), pr["head"]
        ref = BUILD_REF.fullmatch(head.get("ref") or "")
        if not when or ref is None or (head.get("repo") or {}).get("full_name") != repo:
            continue
        if datetime.fromisoformat(when).timestamp() < since:
            continue
        build = ref.group(1).upper()
        path = Path(repo_dir) / f"docs/v2/build/status/{build}.json"
        status = json.loads(path.read_text()).get("state") if path.is_file() else None
        if status == "needs_review" and read_status is not None:
            status = read_status(repo, build)
        notices: frozenset[str] = frozenset()
        if status == "needs_review":
            comments = _items(repo, f"issues/{pr['number']}/comments?per_page=100")
            notices = notices_in([c["body"] for c in comments if c["user"]["login"] == NOTICE_AUTHOR])
        out.append(Merged(number=pr["number"], build=build, merge_sha=pr["merge_commit_sha"], merged_at=when,
                          status=status, record_pr_open=f"doc/{ref.group(1)}-merged" in open_refs,
                          notices=notices))
    return tuple(out)


def live_status(repo: str, build: str) -> str | None:
    """B05R: the build's status on v2-build at this moment, through the API, never the checkout."""
    raw = _gh("api", "-H", "Accept: application/vnd.github.raw+json",
              f"repos/{repo}/contents/docs/v2/build/status/{build}.json?ref=v2-build")
    try:
        return json.loads(raw).get("state")
    except (json.JSONDecodeError, AttributeError) as exc:
        raise ChainError(f"the live status of {build} can't be read: {exc}") from exc


def _runs_active(repo: str, workflow: str, ignore_run: str = "") -> bool:
    active = False
    for status in ("queued", "in_progress", "waiting", "pending", "requested"):
        runs = json.loads(_gh("api", f"repos/{repo}/actions/workflows/{workflow}/runs"
                                      f"?status={status}&per_page=100"))["workflow_runs"]
        active = active or any(str(r["id"]) != str(ignore_run) for r in runs)
    return active


def conflict_with_base(repo_dir: Path | None, ref: str) -> str:
    """B05Z: how ``origin/<ref>`` would merge with ``origin/v2-build``, without touching
    any working tree: none | changelog | other, or unknown when it can't be read."""
    if repo_dir is None:
        return "unknown"
    done = subprocess.run(["git", "-C", str(repo_dir), "merge-tree", "--write-tree", "--name-only",
                           "--no-messages", "origin/v2-build", f"origin/{ref}"],
                          capture_output=True, text=True, check=False)
    if done.returncode == 0:
        return "none"
    lines = done.stdout.splitlines()
    # A ref that can't be read also exits 1, with nothing on stdout: a conflict always
    # prints the merged tree's id first, then the conflicted paths.
    if done.returncode != 1 or not lines or not re.fullmatch(r"[0-9a-f]{40,64}", lines[0]):
        return "unknown"
    names = [n for n in lines[1:] if n]
    if not names:
        return "unknown"
    return "changelog" if names == ["docs/v2/CHANGELOG.md"] else "other"


def gather(ladder, repo_dir: Path, repo: str, owner: str, ignore_run: str = "", auto_merge: bool = False) -> Facts:
    if halt_from_timelines(repo, owner):
        return Facts(halt_open=True, agent_build_active=False, pulls=())
    active = _runs_active(repo, "v2-agent-build.yml", ignore_run)
    open_pulls = _items(repo, "pulls?state=open&base=v2-build&per_page=100")
    now = datetime.now(UTC)
    merged = merged_unrecorded(repo, repo_dir, open_pulls, now, read_status=live_status)
    record_active = any(m.status == "needs_review" for m in merged) and _runs_active(repo, "v2-record-merge.yml")
    pulls = []
    for pr in sorted(open_pulls, key=lambda p: p["number"]):
        ref = pr["head"]["ref"]
        entry = next((e for e in ladder if not e.gate and ladder.branch_for(e.id) == ref), None)
        if pr["head"]["repo"]["full_name"] == repo and entry is not None and entry.who == "loop":
            p = _pull(repo, pr, entry, auto_merge, owner)
            pulls.append(dataclasses.replace(p, conflict=conflict_with_base(repo_dir, ref)))
    nxt: dict = {}
    own = [p for p in pulls if p.builder == "claude"]  # B05L: Claude's start, Claude's pull requests
    if not own or any(p.state not in (*REVIEW_READY, "halted") for p in own):
        nxt = next_action.decide(ladder, facts_mod.gather(ladder, repo_dir, repo, owner),
                                 datetime.now(UTC)).as_dict()
    owners = Path(repo_dir) / ".github/CODEOWNERS"
    return Facts(halt_open=False, agent_build_active=active, pulls=tuple(pulls),
                 next_kind=nxt.get("kind"), next_id=nxt.get("id"), next_reason=nxt.get("reason", ""),
                 auto_merge=auto_merge, codeowners=owners.read_text() if owners.is_file() else None,
                 merged=merged, record_run_active=record_active, now=now)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the chain's next step as JSON.")
    parser.add_argument("--ladder", default="docs/v2/build/LADDER.yaml")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--github-repo", default="vedantgautam1/chronos")
    parser.add_argument("--owner", default="vedantgautam1")
    parser.add_argument("--ignore-run", default="", help="this run's id, when run from v2-agent-build")
    parser.add_argument("--auto-merge", default=os.environ.get("AUTO_MERGE", ""),
                        help="the AUTO_MERGE repository variable; only exactly 'on' turns the switch on")
    args = parser.parse_args(argv)

    ladder = ladder_mod.load(args.ladder, spec_root=Path(args.ladder).parent)
    facts = dataclasses.replace(
        gather(ladder, Path(args.repo), args.github_repo, args.owner, args.ignore_run,
               switch_on(args.auto_merge)),
        owner=args.owner)
    for p in facts.pulls:  # B05M: every ignored /answer is logged, never acted on
        for line in answer_of(p, args.owner)[1]:
            print(line, file=sys.stderr)
    step = decide(facts)
    print(json.dumps(step.as_dict(), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

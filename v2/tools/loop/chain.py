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

The director (B04B, V2-D57). With the repository variable DIRECTOR exactly ``on``, a
halt waits for the director instead of notifying at once: its answer, a hidden marker by
github-actions[bot], counts only for a level 1-2 halt on the marker's own head, and the
founder's answer always wins. A halt the director has left for DIRECTOR_GRACE_HOURS goes
to the founder as before. After an alert the founder may answer with one letter. A failed
automation run is re-run once, then the founder is told; a vendor at its usage limit gets
no new work until its reset.

A drafted spec (B04C). ``draft_pulls`` reads the open ``spec/<id>-draft`` pull requests and
``draft_step`` says what one needs next: one review request ever, one revision of a P0/P1, one
reading by the director, then the merge or the founder's letter. drafter.py carries it out in the
director's lane, the only place that knows SPEC_DRAFTING; v2-loop never acts on a draft.

Codex's review limit (B04I). Codex refuses a review with a plain comment and marks it "failed";
no reset time is given. A build that needs its review then is HELD: parked, so other builds go
on, with one comment on it. An hour after the newest refusal (every three hours once refused
for six) one held build is asked about again. It stays held until its head is merged or
replaced, and is merged only on a completed review, as ever.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import branch_ops
import facts as facts_mod
import ladder as ladder_mod
import levels
import next_action
import review_post
from usage_limit import limit_until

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
STEP_KINDS = ("NONE", "TEXT_MERGE", "COMMENT", "SPEC_MERGE", "SPEC_CLOSE", "DISPATCH", "LABEL", "NOTIFY", "REQUEST_REVIEW", "HOLD", "MERGE", "CLEAR", "RECORD",
              "RESOLVE", "RERUN", "WAKE")  # B04A: resolve settled threads; re-run a flaky check once per
# head; WAKE: run v2 on v2-build when its head has no v2 run (a merge made with GITHUB_TOKEN starts none)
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
MINOR_BADGE = re.compile(r"!\[(P[23]) Badge\]")  # B04A: logged, never holds a pull request
# B04A: a failed check whose log holds one of these is re-run once per head before any fix round.
TRANSIENT = ("Data limit exceeded", "toomanyrequests", "TLS handshake timeout", "Could not resolve host")
ACCEPTED = re.compile(r"^\s*accepted\b", re.IGNORECASE)
FIXES = re.compile(r"^Fixes-finding:[ \t]*(\S+)[ \t]*$", re.MULTILINE)  # B04L: a fix names the finding it fixes
AGENT_MODES = ("build", "fix-checks", "fix-review", "review", "amend-spec")  # what v2-agent-build runs
ANSWER = re.compile(r"/answer\s+([a-z])", re.IGNORECASE)
# B04B: one option letter alone, with or without brackets or a full stop: an answer after an alert.
ONE_LETTER = re.compile(r"(?:\(([a-z])\)|([a-z]))\.?", re.IGNORECASE)
DIRECTOR_ANSWER = re.compile(r"<!-- chronos-director:answer:([a-z]):([0-9a-f]{40}) -->")
DIRECTOR_HANDOFF = re.compile(r"<!-- chronos-director:handoff:([a-z]):(claude|codex):([0-9a-f]{40}) -->")
DIRECTOR_ALERT = re.compile(r"<!-- chronos-director:alert:[0-9a-f]{40}:([0-9a-f]{40}) -->")
# B04H: the director's review of a text pull request, written only by director.py, once a comment.
REVIEW_MARK = re.compile(r"<!-- chronos-director:review:(merge|fix|founder|unreadable):([a-e-]):(no|yes|unsure|-):([0-9a-f]{40}) -->")
UNREADABLE = {"verdict": "unreadable", "letter": "-", "easier": "-"}
TEXT_REF = re.compile(r"(?:spec|doc|lane)/.+")
RECORD_REF = re.compile(r"doc/b\d+[a-z]?-merged")
TEXT_ANSWER = re.compile(r"spec/(b\d+[a-z]?)-answer-([a-z])-([0-9a-f]{7})")
TEXT_QUIET = timedelta(minutes=15)  # a session may still be pushing
TEXT_STALE = timedelta(days=1)      # a review that asked for changes, and nothing pushed since
SPEC_ANSWER_REF = re.compile(r"spec/(b\d+[a-z]?)-answer-[a-z]-[0-9a-f]{7}")
DRAFT_REF = re.compile(r"spec/(b\d+[a-z]?)-(?:draft|redraft-[0-9a-f]{7})")  # B04C
# B04C: the founder's letter on a draft; only after (b) may words follow, and they are the note for the drafter.
DRAFT_LETTER = re.compile(r"(?:/answer\s+)?\(?([a-c])\)?(?:[\s.:,;)-]+(.*))?", re.IGNORECASE | re.DOTALL)
SPEC_REVIEW_HOURS = 1              # B04B: a spec change Codex hasn't started on by then is told to the founder
DIRECTOR_GRACE_HOURS = 6           # a halt the director leaves this long goes to the founder
RERUN_WORKFLOWS = ("v2-agent-build.yml", "v2-record-merge.yml", "v2-director.yml")  # v2-loop's: the director's run
RERUN_HOURS = 24                   # a failed run older than this is history
CHECKS_STEP = "Review request"     # v2-agent-build fails here when the pull request's checks are red: a fix round's work
MODEL_STEPS = ("Build", "Decide")  # the steps that run Claude: the only ones whose log is read for a usage limit
# B04I: usage_limit.py's one line in a failed Build's log. The log also holds the workflow's own text: a real time only.
MODEL_LIMIT = re.compile(r"chronos-usage-limit until=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00)")
MODEL_ERROR = re.compile(r"chronos-model-error status=(?:\d+|none) reason=[a-z_-]+")
CODEX_REFUSED = re.compile(r"usage limits for code reviews", re.IGNORECASE)  # B04I: as posted on #246, #251, #263
CODEX_LIMIT_DAYS = 8               # how far back a refusal is read: longer than a weekly limit
LOG_DAYS = 10                      # a wait is read from the log until a day after its reset (Codex P1 on #275)
REVIEW_WAIT_HOURS = 1              # Codex gives no reset time: ask again this long after a refusal
REVIEW_LONG_AFTER_HOURS, REVIEW_LONG_WAIT_HOURS = 6, 3  # refused for six hours: every three
HOLD_TEXT = ("Codex is at its review limit. This build waits for its review; other builds go on. "
             "The loop asks again by itself. Nothing for you to do.")
LANE_WAIT = "CHANGELOG sync waits; another Claude build holds the one Claude lane"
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
    codex: str                         # none | running | failed (B04I) | completed, for the head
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
    handoff: tuple[str, str] | None = None  # B04B: (letter, builder) the director asked the founder to switch to
    spec_pr: int | None = None         # the answer's spec pull request, if one exists
    spec_pr_state: str | None = None   # open | merged | closed
    builder: str = "claude"            # the ladder entry's builder (B05L)
    claude_review: str = "none"        # none | completed | blocking=n, for the head (B05P)
    claude_blocking: int = 0           # the bot's unresolved [P0]/[P1] threads
    claude_comments: int = 0           # the bot's inline comments on the head, any severity
    conflict: str = "none"             # B05Z: none | changelog | other | unknown, against v2-build
    settled: tuple[str, ...] = ()      # B04A: ids of unresolved P0/P1 threads already settled (resolved, never counted)
    fixed_by: tuple[tuple[str, str], ...] = ()  # B04L: (thread id, the commit whose Fixes-finding line settled it)
    minor: tuple[str, ...] = ()        # B04A: unresolved P2/P3 findings, one line each: logged, never blocking
    flaky: tuple[tuple[str, str], ...] = ()  # B04A: (failed check, its workflow run id) whose log is a known transient
    modified_tests: tuple[str, ...] = ()  # B04A: existing test files the pull request changes or removes
    easier: str | None = None          # B04A: the other vendor's "Easier to pass:" answer for the head
    halt_level: int = 3                # B04B: the halt's level from what its options change; unjudged is the founder's
    director_answers: tuple[dict, ...] = ()  # B04B: the director's markers: letter, head
    alerted_at: str = ""               # B04B: when the founder was alerted about this head
    asks: tuple[str, ...] = ()         # B04I: when "@codex review" was posted since the head, oldest first
    hand: bool = False                 # B04H: built by hand (who: founder): read and merged, never started or fixed
    synced: tuple[str, ...] = ()       # B04I: its earlier heads, if only merges of v2-build came since (synced_from)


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
class TextPull:
    """B04H: an open pull request on a ``spec/``, ``doc/`` or ``lane/`` branch, whoever opened it."""
    number: int
    head: str
    ref: str = ""
    title: str = ""
    build: str | None = None           # the halted build its branch answers, if any
    draft: bool = False
    labels: tuple[str, ...] = ()
    head_date: str = ""
    checks: Mapping[str, str] = dataclasses.field(default_factory=dict)
    conflict: str = "none"
    files: tuple[str, ...] | None = ()
    mine: tuple[str, ...] = ()         # what in it is the founder's, each "<letter>: <what>" (levels.py)
    owned: bool = False                # CODEOWNERS gives one of its paths an owner
    review: Mapping[str, str] | None = None  # the director's, of this head: verdict, letter, easier
    reviewed_at: str = ""
    drafted: bool = False              # B04L: the loop's own drafted spec: only reviewed here; the drafter does the rest
    alerted_at: str = ""               # when the founder was told about this head
    answers: tuple[dict, ...] = ()
    notices: frozenset[str] = frozenset()


@dataclass(frozen=True)
class SpecPull:
    """B04B: an open spec change that answers a halt (``spec/<id>-answer-<letter>-<head7>``)."""
    number: int
    build: str
    head: str
    url: str = ""
    created_at: str = ""
    codex: str = "none"                # its review of this head: none | running | completed
    level: int = 3                     # the level script's, with that review's "Easier to pass" answer
    alerted_at: str = ""               # when the director alerted the founder about this head
    answers: tuple[dict, ...] = ()     # comments that may answer that alert, as Pull.answers
    notices: frozenset[str] = frozenset()


@dataclass(frozen=True)
class DraftPull:
    """B04C: an open pull request holding a drafted spec."""
    number: int
    build: str
    head: str
    ref: str = ""
    url: str = ""
    created_at: str = ""
    head_date: str = ""                # when its head was committed: a rewritten head gets its own hour
    reviewed: bool = False             # B04L: the director's review (B04H) of this head is in
    verdict: str = ""                  # that review's: merge | fix | founder | unreadable
    review: str = ""                   # its text, with the "Easier to pass" line
    blocking: int = 0                  # 1 when that review asks for changes
    findings: tuple[str, ...] = ()     # what it asks for
    checks: Mapping[str, str] = dataclasses.field(default_factory=dict)
    files: tuple[str, ...] | None = ()
    revised: bool = False              # rewritten once after the review
    sent_back: bool = False            # rewritten once on the founder's (b)
    read: bool = False                 # the director has read this head
    cleared: bool = False              # and, under auto, left it to the script to merge
    replaced: str = ""                 # a commit on v2-build that wrote this build's spec meanwhile
    alerted_at: str = ""
    answers: tuple[dict, ...] = ()
    notices: frozenset[str] = frozenset()

    @property
    def item_id(self) -> str:
        return f"draft:{self.number}:{self.head}:{'reviewed' if self.reviewed else 'unreviewed'}"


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
    base_green: bool = True            # B04A: the latest v2 run on v2-build's head passed (pending: False)
    base_head: str = ""                # B04A: v2-build's head, for the once-per-head base-red notice
    base_run: bool = True              # B04A: a v2 run exists for v2-build's head
    base_red: bool = False             # B04A: that run finished and failed (pending is not red, only not green)
    loop_notices: frozenset[str] = frozenset()  # B04A: markers already on the chronos-loop issue
    alerts: tuple[dict, ...] = ()      # B04A: the runner's alerts from the decision log: id, text, build
    parked_next: tuple[str, ...] = ()  # B04A: the builds chain handed next_action as parked
    flight: tuple[tuple[str, str], ...] = ()  # B04I: (build, status) of the Claude builds in flight, the one that goes on first
    director: bool = False             # B04B: DIRECTOR is exactly "on"
    claude_until: str | None = None    # B04B: Claude's usage limit resets then: no Claude dispatch before it
    failed_runs: tuple[dict, ...] = ()  # B04B: automation runs whose newest run failed (failed_runs())
    specs: tuple[SpecPull, ...] = ()   # B04B: open spec changes that answer a halt
    texts: tuple[TextPull, ...] = ()   # B04H: open text pull requests; read instead of ``specs`` with both switches on
    base_rerun: str | None = None      # B04B: v2's failed run on v2-build's head, if a transient line explains it
    codex_refusals: tuple[str, ...] = ()  # B04I: Codex's refusals since its last completed review; any: at its limit
    codex_refused_at: str | None = None   # B04I: its newest refusal, the limit over or not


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
    threads: tuple[str, ...] = ()      # B04A: RESOLVE's thread ids
    run: str | None = None             # B04A: RERUN's workflow run id
    attempt: int | None = None         # B04I: the failed attempt of that run, for the log's "<run id>.<attempt>"
    level: int | None = None           # B04A: the level script's level for this step
    minor: tuple[str, ...] = ()        # B04A: P2/P3 findings logged before a MERGE
    by: str | None = None              # B04B: who answered a halt: founder | director
    options: tuple[str, ...] = ()      # B04B: a halt notice's options, for the alert's data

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


def _founder_answer(p: Pull, owner: str) -> tuple[dict | None, str | None, list[str]]:
    """(the comment holding the founder's latest valid answer, its letter, every ignored one)."""
    chosen, letter, ignored = None, None, []
    lettered = branch_ops.lettered(p.options)
    for c in sorted(p.answers, key=lambda c: c.get("created_at") or ""):
        body, at = (c.get("body") or "").strip(), c.get("created_at") or ""
        found, short = ANSWER.fullmatch(body), ONE_LETTER.fullmatch(body)
        said = (found.group(1) if found else (short.group(1) or short.group(2)) if short else "").lower()
        why = None
        if not said:
            why = "not '/answer <letter>' alone"
        elif c.get("login") != owner or c.get("association") != "OWNER":
            why = "not the owner"
        elif p.state != "halted":
            why = f"{p.build} is not halted"
        elif at <= p.head_date:
            why = "written before the halt's head commit"
        elif short and not (p.alerted_at and at > p.alerted_at):
            why = "one letter alone counts only after an alert"
        elif ord(said) - ord("a") >= len(lettered):
            why = f"there is no option ({said})"
        if why:
            ignored.append(f"ignored /answer from {c.get('login')} ({c.get('association')}) on #{p.number}: {why}")
        else:
            chosen, letter = c, said
    return chosen, letter, ignored


def _director_answer(p: Pull, director: bool) -> str | None:
    """B04B: the director's letter: only with DIRECTOR on, on a level 1-2 halt, for this head."""
    if not director or p.state != "halted" or p.halt_level > 2:
        return None
    count = len(branch_ops.lettered(p.options))
    letters = [m["letter"] for m in p.director_answers
               if m.get("head") == p.head and ord(m["letter"]) - ord("a") < count]
    return letters[-1] if letters else None


def answer_of(p: Pull, owner: str, director: bool = False) -> tuple[str | None, list[str]]:
    """(the latest valid answer, or None; every ignored /answer, as a log line). The founder's
    own answer always wins over the director's on the same head (B04B)."""
    _, letter, ignored = _founder_answer(p, owner)
    return letter or _director_answer(p, director), ignored


def _letter(p: Pull, facts: Facts) -> tuple[str | None, str | None]:
    """(the answer, who gave it)."""
    _, letter, _ = _founder_answer(p, facts.owner)
    if letter:
        return letter, "founder"
    letter = _director_answer(p, facts.director)
    return letter, "director" if letter else None


def spec_letter(s: SpecPull | TextPull, owner: str) -> tuple[str | None, dict | None]:
    """B04B: (a, merge it, or b, close it; the comment): the founder's last reply to the alert on this head."""
    for c in sorted(s.answers, key=lambda c: c.get("created_at") or "", reverse=True):
        body = (c.get("body") or "").strip()
        found, short = ANSWER.fullmatch(body), ONE_LETTER.fullmatch(body)
        said = (found.group(1) if found else (short.group(1) or short.group(2)) if short else "").lower()
        if (said in ("a", "b") and c.get("login") == owner and c.get("association") == "OWNER"
                and s.alerted_at and (c.get("created_at") or "") > s.alerted_at):
            return said, c
    return None, None


def draft_letter(p: DraftPull, owner: str) -> tuple[str | None, str, dict | None]:
    """B04C: the founder's last letter on a draft since its alert: a merge, b back once with a note, c close."""
    for c in sorted(p.answers, key=lambda c: c.get("created_at") or "", reverse=True):
        found = DRAFT_LETTER.fullmatch((c.get("body") or "").strip())
        if not (found and c.get("login") == owner and c.get("association") == "OWNER"
                and p.alerted_at and (c.get("created_at") or "") > p.alerted_at):
            continue
        letter, note = found.group(1).lower(), (found.group(2) or "").strip()
        if (note and letter != "b") or (letter == "b" and p.sent_back):
            continue
        return letter, note, c
    return None, "", None


def draft_step(p: DraftPull, mode: str, now: datetime, owner: str, base_green: bool) -> tuple[str, str]:
    """B04C: (what a drafted spec's pull request needs now, its detail): replaced, merge, close, note,
    revise, read (by the director, once per head) or wait. Pure. B04L: never Codex: the director's review
    of each head (B04H) comes first, and a draft is rewritten once when it says fix."""
    if p.replaced:
        return "replaced", p.replaced
    letter, note, _ = draft_letter(p, owner)
    if letter == "c":
        return "close", ""
    states = [p.checks.get(name, "pending") for name in REQUIRED_CHECKS]
    # The founder's (b) and a finding opened since the clearing both come before it (Codex P1s on #246).
    clear = p.cleared and mode == "auto" and letter != "b" and not p.blocking and set(states) == {"pass"}
    if letter == "a" or clear:
        if f"spec-merge-refused:{p.head}" in p.notices:
            return "wait", "GitHub refused the merge; the founder was told"
        return ("merge", "") if base_green else ("wait", "v2-build's checks are red or not finished")
    if mode == "off":
        return "wait", "SPEC_DRAFTING is off"
    if letter == "b":
        return "note", note
    since = p.head_date or p.created_at
    late = bool(since) and now - datetime.fromisoformat(since) >= timedelta(hours=SPEC_REVIEW_HOURS)
    if not p.reviewed and not late:  # one that never comes times out too (Codex P1 on #246)
        return "wait", "the director's review"
    if p.blocking and not p.revised:
        return "revise", "\n\n".join(p.findings)
    if "pending" in states:
        return "wait", "its checks"
    # cleared under auto, then the switch went to review, or a finding came: the founder hasn't been asked (Codex P1s on #246)
    unasked = p.cleared and (mode == "review" or p.blocking > 0) and not p.alerted_at
    return ("wait", "the founder's answer, or the merge") if p.read and not unasked else ("read", "")


def _for_spec(s: SpecPull, facts: Facts) -> Step | None:
    """B04B: carry out the founder's letter on a spec change; with the director on, tell the founder once of one
    that nobody else would mention: never reviewed, or reviewed and not level 3 (merging those is B04C's)."""
    step = {"build": s.build, "pr": s.number, "head": s.head}
    letter, _ = spec_letter(s, facts.owner)
    if letter == "a":
        if f"spec-merge-refused:{s.head}" in s.notices:
            return None
        return Step("SPEC_MERGE", **step, letter="a", by="founder", level=3, reason=f"the founder answered (a): merge #{s.number}")
    if letter == "b":
        return Step("SPEC_CLOSE", **step, letter="b", by="founder", level=3, reason=f"the founder answered (b): close #{s.number}")
    if not facts.director or s.alerted_at:
        return None
    if s.codex == "completed" and s.level < 3:
        kind, why = "spec-ready", "reviewed, and nothing merges it by itself yet"
        text = f"Codex has reviewed the spec change for {s.build} (#{s.number}). Merge or close it on GitHub; {s.build} waits for it."
    elif s.codex == "none" and facts.now is not None and s.created_at and (
            facts.now - datetime.fromisoformat(s.created_at) >= timedelta(hours=SPEC_REVIEW_HOURS)):
        kind, why = "spec-unreviewed", "Codex hasn't started its review"
        text = (f"Codex hasn't reviewed the spec change for {s.build} (#{s.number}), and only you can ask it to. "
                f"{s.build} waits for it.")
    else:
        return None
    if f"{kind}:{s.head}" in s.notices:
        return None
    return Step("NOTIFY", **step, notice=kind, level=2, reason=f"#{s.number}: {why}", text=f"@{facts.owner} {text}")


def _waits_for_ladder(p: Pull, facts: Facts) -> bool:
    """B04B: the founder said yes to the other builder, and the ladder still names the old one."""
    letter, by = _letter(p, facts)
    return by == "founder" and p.handoff is not None and p.handoff[0] == letter and p.handoff[1] != p.builder


def _text_founder(t: TextPull) -> tuple[str, str] | None:
    """B04H: (the letter or "", why) when this reviewed text is the founder's to merge; None: the script's."""
    if t.files is None:
        return "", "its changed files couldn't be read"
    if t.mine:
        return t.mine[0][0], "; ".join(m[3:] for m in t.mine[:3])
    if t.review["verdict"] == "unreadable":
        return "", "the director's review gave no usable answer, twice"
    if t.review["verdict"] == "founder":
        return t.review["letter"], "the director's review on its page says what and why"
    if t.review["easier"] != "no":
        return "c", f"asked whether it makes a check easier to pass, the director's review says {t.review['easier']}"
    return None


def _text_told(t: TextPull, facts: Facts, notice: str, why: str) -> Step:
    text = (f"@{facts.owner} #{t.number} ({_clean(t.title, 12).replace('@', '')}) is yours: {why}.\n\n(a) Merge it.\n(b) Close it.\n\nReply with one letter."
            + (" GitHub will also want your approval, or your own click, on its page." if t.owned else ""))
    return Step("NOTIFY", build=t.build, pr=t.number, head=t.head, notice=notice, level=3, reason=f"#{t.number}: {why}", text=text,
                options=("Merge it.", "Close it."))


def _fits(t: TextPull, facts: Facts) -> bool:
    """A halt's answer still answers it: the build is halted, at that head, with that letter."""
    ref = TEXT_ANSWER.fullmatch(t.ref)
    if not ref:
        return True
    p = next((p for p in facts.pulls if p.build == ref.group(1).upper()), None)
    if p is None or p.state != "halted" or not p.head.startswith(ref.group(3)):
        return False
    letter = _letter(p, facts)[0] or ("a" if f"extra-tick:{p.head}" in p.notices else None)
    return letter == ref.group(2)


def _for_text(t: TextPull, facts: Facts) -> tuple[Step | None, str]:
    """B04H: (the step for a text pull request, or why it waits). The founder's own letter comes first.
    B04L: a drafted spec is only woken for its review here; the drafter carries out the rest, letters included."""
    step = {"build": t.build, "pr": t.number, "head": t.head}
    if t.drafted:
        return _for_draft_text(t, facts)
    letter, _ = spec_letter(t, facts.owner)
    if letter == "a" and f"spec-merge-refused:{t.head}" not in t.notices:
        return Step("SPEC_MERGE", **step, letter="a", by="founder", level=3, reason=f"the founder answered (a): merge #{t.number}"), ""
    if letter == "b":
        return Step("SPEC_CLOSE", **step, letter="b", by="founder", level=3, reason=f"the founder answered (b): close #{t.number}"), ""
    if t.draft or "hold" in t.labels:
        return None, "a draft, or labelled hold"
    if not t.head_date or facts.now is None or facts.now - datetime.fromisoformat(t.head_date) < TEXT_QUIET:
        return None, "its last commit is under 15 minutes old"
    failed = [n for n in REQUIRED_CHECKS if t.checks.get(n) == "fail"]
    if t.conflict in CONFLICTS or (failed and t.conflict == "none"):
        kind = "text-conflict" if t.conflict in CONFLICTS else "text-checks"
        what = ("conflicts with v2-build" if kind == "text-conflict" else f"fails its checks ({', '.join(failed)})")
        if f"{kind}:{t.head}" in t.notices:
            return None, what
        return Step("COMMENT", **step, notice=kind, level=1, reason=what,
                    text=f"This pull request {what}, so it isn't reviewed or merged yet. Whoever opened it: bring it up to date and push."), ""
    if t.conflict != "none" or any(t.checks.get(n) != "pass" for n in REQUIRED_CHECKS):
        return None, "its checks haven't finished"
    if t.review is None and t.files is not None:
        if _limited(facts):
            return None, f"its review waits: Claude is at its usage limit until {facts.claude_until}"
        return Step("WAKE", **step, mode="v2-director", level=1, reason=f"#{t.number} is ready for the director's review"), ""
    if t.alerted_at:
        return None, "waiting on the founder"
    fix, fits = t.files is not None and t.review["verdict"] == "fix", _fits(t, facts)
    if fix or not fits:
        why = "the director's review asks for changes" if fix else "the halt it answers has moved on"
        if facts.now - datetime.fromisoformat(t.reviewed_at or t.head_date) < TEXT_STALE:
            return None, why
        return _text_told(t, facts, "text-stale", f"{why}, and nothing was pushed for a day"), ""
    founders = _text_founder(t)
    if founders:
        letter, why = founders
        return _text_told(t, facts, "text-founder", f"{levels.FOUNDERS[letter]} ({why})" if letter in levels.FOUNDERS else why), ""
    if f"spec-merge-refused:{t.head}" in t.notices:
        return None, "GitHub refused the merge; the founder was told"
    return Step("TEXT_MERGE", **step, level=1, reason="reviewed by the director, checks green, nothing on the founder's list"), ""


def _for_draft_text(t: TextPull, facts: Facts) -> tuple[Step | None, str]:
    """B04L: a drafted spec's one review of each head, by the director, as B04H reviews any text; then nothing here."""
    if t.review is not None:
        return None, "a drafted spec, reviewed: the drafter carries it out"
    if t.draft or "hold" in t.labels:
        return None, "a draft, or labelled hold"
    if not t.head_date or facts.now is None or facts.now - datetime.fromisoformat(t.head_date) < TEXT_QUIET:
        return None, "its last commit is under 15 minutes old"
    if t.conflict != "none" or any(t.checks.get(n) != "pass" for n in REQUIRED_CHECKS) or t.files is None:
        return None, "a drafted spec: its review waits for green checks, and the drafter tells the founder of red ones"
    if _limited(facts):
        return None, f"its review waits: Claude is at its usage limit until {facts.claude_until}"
    return Step("WAKE", build=t.build, pr=t.number, head=t.head, mode="v2-director", level=1,
                reason=f"#{t.number} (a drafted spec) is ready for the director's review"), ""


HAND_STEPS = ("REQUEST_REVIEW", "HOLD", "LABEL", "MERGE", "RERUN")


def _for_hand(p: Pull, facts: Facts) -> Step | None:
    """B04H: a hand-built build is reviewed and merged by today's rule, and never started, resumed or fixed."""
    if p.state not in REVIEW_READY or p.conflict != "none":
        return None
    step, _ = _for_pull(p, facts)
    return step if step is not None and (step.kind in HAND_STEPS or step.notice == "review-failed") else None


def founder_answers(facts: Facts) -> list[dict]:
    """B04B: each halt the founder has answered, for the alert's data."""
    out = []
    for p in facts.pulls:
        comment, letter, _ = _founder_answer(p, facts.owner)
        if comment:
            out.append({"build": p.build, "head": p.head, "letter": letter,
                        "at": comment.get("created_at"), "link": comment.get("url")})
    for s in facts.specs:
        letter, comment = spec_letter(s, facts.owner)
        if comment:
            out.append({"kind": "spec", "build": s.build, "head": s.head, "letter": letter,
                        "at": comment.get("created_at"), "link": comment.get("url")})
    for t in facts.texts:
        if t.drafted:  # B04L: a draft's letters are the drafter's (b sends it back)
            continue
        letter, comment = spec_letter(t, facts.owner)
        if comment:
            kind = next((k for k in ("text-founder", "text-stale") if f"{k}:{t.head}" in t.notices), "spec")
            out.append({"kind": kind, "build": t.build, "head": t.head, "letter": letter,
                        "at": comment.get("created_at"), "link": comment.get("url")})
    return out


def halt_hard(options, touches) -> tuple[str, ...]:
    """B04B: the level 3 rules a halt's options reach. A halt's level comes from what an
    option would change (levels.py): a spec change, that spec's touches; anything else, no
    path. A touches folder that contains a hard path counts as reaching it."""
    if not any(o.startswith(SPEC_CHANGE) for o in branch_ops.lettered(options)):
        return ()
    out = list(levels.hard_matches(touches))
    for pattern, reason, why in levels.rules(str(levels.LIST_FILE))[0]:
        stem = re.split(r"[*?]", pattern)[0]
        out += [f"{reason}: {t} ({why})" for t in touches or () if stem and "*" in t and levels._glob(t).fullmatch(stem)]
    return tuple(dict.fromkeys(out))


def halt_level(options, touches) -> int:
    return 3 if halt_hard(options, touches) else 2


def _with_the_director(p: Pull, facts: Facts) -> bool:
    """B04B: this unanswered halt is the director's to answer or to alert the founder about."""
    if not facts.director or f"halted:{p.head}" in p.notices:
        return False
    if facts.now is None or not p.head_date:
        return True
    return facts.now - datetime.fromisoformat(p.head_date) < timedelta(hours=DIRECTOR_GRACE_HOURS)


def _auto_tick(p: Pull) -> str | None:
    """B04A (level 1): a ticks halt whose only options are B05W's one or two more ticks is
    answered "one more tick" by the script, once per build; then it goes to the founder.
    ``due``: answer it now; ``given-here``: the script answered this head; ``used``: it
    answered an earlier head of this build; None: not such a halt."""
    if f"extra-tick:{p.head}" in p.notices:
        return "given-here"
    if any(n.startswith("extra-tick:") for n in p.notices):
        return "used"
    return "due" if tuple(branch_ops.lettered(p.options)) == tuple(branch_ops.TICK_OPTIONS) else None


def _halted(p: Pull, facts: Facts) -> Step | None:
    problems = branch_ops.halt_option_problems(p.options)
    if problems:  # B05W: a mislabelled halt can't be answered into the wrong action
        text = (f"@{facts.owner} {p.build} halted, but its options can't be answered as written: "
                + "; ".join(_clean(x, OPTION_WORDS) for x in problems)
                + ". No answer to it will be acted on. Rewrite the options on the branch.\n\n" + p.url)
        return _notice(p, "halt-malformed", f"{p.build}'s halt options are malformed", text=text)
    letter, by = _letter(p, facts)
    auto = _auto_tick(p) if letter is None else None
    if auto == "due":
        return Step("DISPATCH", build=p.build, pr=p.number, head=p.head, letter="a", mode="amend-spec",
                    notice="extra-tick", level=1,
                    reason="out of ticks with only the tick options: the script answers (a), one more tick, "
                           "once per build (B04A, level 1)")
    if auto == "given-here":
        letter = "a"
    if letter is None:
        if _with_the_director(p, facts):
            return None
        text = halt_notice(p.build, p.reason, p.options, p.url, facts.owner)
        return _notice(p, "halted", f"{p.build} halted", text=text, options=tuple(branch_ops.lettered(p.options)),
                       level=p.halt_level)
    if _waits_for_ladder(p, facts):
        new = p.handoff[1].capitalize()
        return _notice(p, "handoff-waiting", f"({letter}) needs {p.build}'s builder changed on the ladder first",
                       text=f"@{facts.owner} {p.build}: I have your ({letter}). It starts once the ladder names {new} as "
                            f"{p.build}'s builder, which only you can change. No second reply is needed.")
    option = branch_ops.lettered(p.options)[ord(letter) - ord("a")]
    step = {"build": p.build, "pr": p.number, "head": p.head, "letter": letter, "by": by}
    who = {"director": "the director", "founder": "the founder"}.get(by, "the loop's script")
    if by == "founder" and p.handoff is not None and p.handoff[0] == letter:  # the ladder names the new builder
        return Step("CLEAR", **step, reason=f"{who} answered ({letter}), and the ladder names the new builder")
    if option.startswith(REVIEW):
        return Step("CLEAR", **step, review=True,
                    reason=f"{who} answered ({letter}): send it to review as it stands")
    if not option.startswith(SPEC_CHANGE):
        return Step("CLEAR", **step, reason=f"{who} answered ({letter}), which needs no spec change")
    if p.spec_pr_state == "merged":
        return Step("CLEAR", **step, spec_pr=p.spec_pr,
                    reason=f"{who} answered ({letter}), and its spec change #{p.spec_pr} is merged")
    if p.spec_pr_state == "open":
        return None
    if p.spec_pr_state == "closed":
        return _notice(p, "spec-amend-closed", f"spec change #{p.spec_pr} closed unmerged",
                       text=f"The spec change #{p.spec_pr} for option ({letter}) was closed without "
                            f"merging; {p.build} stays halted.")
    if f"spec-amend-{letter}:{p.head}" not in p.notices and auto != "given-here":
        return Step("DISPATCH", **step, mode="amend-spec", notice=f"spec-amend-{letter}",
                    reason=f"{who} answered ({letter}), which needs a spec change")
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
    """The first auto-merge condition that fails, in plain words, or None.

    V2-D57's merge rule (B04A, on B05H's switch): every required check passed on the head;
    the other vendor completed a review of the head and has no open P0 or P1 (a P2 or P3
    is logged and never holds the pull request); the build is size S or M; no changed path
    has a code owner (GitHub enforces that anyway); no changed path matches a level 3 hard
    rule (``levels.py``); and where it changes an existing test, the review answered
    "Easier to pass: no". The guards' scope check, one of the required checks, is what
    proves the build follows its merged spec."""
    if any(p.checks.get(name) != "pass" for name in REQUIRED_CHECKS):
        return "not all five required checks passed on the head"
    vendor, review, blocking = (("Codex", p.codex, p.blocking) if p.builder == "claude" else
                                ("Claude", "completed" if p.claude_review != "none" else "none",
                                 p.claude_blocking))
    if review != "completed":
        return f"{vendor} has not completed a review of the head commit"
    if blocking:
        return f"{vendor} has {blocking} open P0/P1 finding(s) on it"
    if p.size not in MERGEABLE_SIZES:
        return f"the build's ladder size is {p.size or 'unknown'}, not S or M"
    if p.files is None or facts.codeowners is None:
        return "the changed files or CODEOWNERS could not be read, so a founder-owned path counts as touched"
    rules = codeowners.CodeOwners(facts.codeowners)
    owned, hard = [f for f in p.files if rules.owners_of(f)], levels.hard_matches(p.files)
    if owned or hard:  # B04H: both, where both hold
        return " and ".join(([f"it touches founder-owned paths: {', '.join(owned[:5])}"] if owned else [])
                            + ([f"it touches a level 3 path ({hard[0]})"] if hard else []))
    if part := [f for f in p.files if f in levels.PARTLY]:
        return f"a build doesn't change {part[0]}: part of it is the founder's"
    if p.modified_tests and p.easier != "no":
        return (f"it changes existing tests ({', '.join(p.modified_tests[:3])}) and the review's "
                f"'Easier to pass' answer is {p.easier or 'missing'}, not no")
    return None


def _ready(p: Pull, facts: Facts) -> Step | None:
    """Checks green and the other vendor clean of P0/P1: merge (switch on, all hold) or label."""
    blocker = merge_blocker(p, facts) if facts.auto_merge else None
    if facts.auto_merge and blocker is None:
        return _notice(p, "merged-automatically", "AUTO_MERGE=on and every merge condition holds", "MERGE",
                       minor=p.minor, level=1)
    return _label(p, f"not merged automatically: {blocker}" if blocker else None)


def _label(p: Pull, why: str | None) -> Step | None:
    vendor = "Codex" if p.builder == "claude" else "Claude"
    why = why or f"checks green, {vendor} found no P0/P1"
    text = None if p.builder == "claude" else (
        f"#{p.number} ({p.build}, Codex-built) is ready to merge: required checks green, "
        f"the Claude review found no P0/P1 on {p.head[:7]}.")
    return _notice(p, "ready-to-merge", why, "LABEL", text=text)


def conflict_text(p: Pull) -> str:
    """B05Z: the plain notice for a Claude-built pull request that conflicts with v2-build."""
    if p.conflict == "changelog":
        return (f"#{p.number} ({p.build}) can't run its checks: its CHANGELOG entry conflicts with v2-build. "
                "Merging v2-build into the branch fixes it (keep both entries, newest first). "
                "Codex's runner on the VPS now makes that merge itself (B04A); nothing to do unless it says otherwise.")
    return (f"#{p.number} ({p.build}) conflicts with v2-build in files other than the CHANGELOG, "
            "so its checks can't run. It needs a merge by hand.")


def _rerun(p: Pull) -> Step | None:
    """B04A: a failed check whose log is a known transient line is re-run once per head."""
    if not p.flaky or f"rerun:{p.head}" in p.notices:
        return None
    runs = ",".join(sorted({run for _, run in p.flaky}))
    names = ", ".join(name for name, _ in p.flaky)
    return Step("RERUN", build=p.build, pr=p.number, head=p.head, notice="rerun", run=runs, level=1,
                reason=f"{names} failed on a known transient error; re-run once before any fix round")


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
        rerun = _rerun(p)
        if rerun is not None:
            return rerun, False
        failed = [n for n in REQUIRED_CHECKS if p.checks.get(n) == "fail"]
        return _fix(p, "fix-checks", f"required checks failed: {', '.join(failed)}"), False
    if p.codex == "completed":
        if p.blocking:
            return _fix(p, "fix-review", f"{p.blocking} open Codex P0/P1 finding(s)"), False
        return _ready(p, facts), False
    step = _unreviewed(p, facts)
    return step, step is None


def _why_waiting(p: Pull, facts: Facts) -> str:
    """B04A: one plain reason for a Claude-built pull request the plan doesn't act on."""
    if p.state == "halted":
        letter, _ = _letter(p, facts)
        if letter is None and _auto_tick(p) != "given-here":
            if _with_the_director(p, facts):
                return "halted: the director answers it, or alerts the founder"
            return "parked: waiting on the founder's answer"
        if _waits_for_ladder(p, facts):
            return "parked: waiting on the founder to change its builder on the ladder"
        if p.spec_pr_state == "open":
            return f"parked: waiting on the founder to merge the spec change #{p.spec_pr}"
        return "halted; its notice is sent"
    if sync_waits(p, facts.pulls, facts):
        return LANE_WAIT
    if p.state in REVIEW_READY and p.conflict in CONFLICTS:
        return f"conflicts with v2-build ({p.conflict}); its notice is sent"
    if p.state not in REVIEW_READY:
        return f"status {p.state or 'none'}; next_action: {facts.next_kind} {facts.next_id or ''} {facts.next_reason}".rstrip()
    pending = [n for n in REQUIRED_CHECKS if p.checks.get(n, "pending") == "pending"]
    if pending:
        return f"checks pending ({', '.join(pending)})"
    if any(p.checks.get(n) == "fail" for n in REQUIRED_CHECKS):
        return "checks failed and all its ticks are used; its notice is sent"
    if p.codex != "completed":
        due = next_ask(facts)
        if due is not None and held(p, facts) and not _spent(p, facts):
            return f"held: Codex is at its review limit; the loop asks again from {due:%H:%M} UTC"
        if p.codex == "failed":
            return f"Codex's review of {p.head[:7]} failed; the loop asks once more, then tells the founder" if len(
                _tries(p, facts)) < 2 else f"Codex's review of {p.head[:7]} failed twice; the founder is told"
        return f"Codex reviewing {p.head[:7]}"
    if f"ready-to-merge:{p.head}" in p.notices:
        return "parked: ready to merge, waiting on the founder"
    if f"merged-automatically:{p.head}" in p.notices:
        return "merged automatically; waiting for the merge to land"
    if p.blocking:
        return f"{p.blocking} open Codex P0/P1 finding(s) and all its ticks are used; its notice is sent"
    return f"waiting (status {p.state})"


def next_ask(facts: Facts) -> datetime | None:
    """B04I: when Codex may be asked again while at its limit; None: it isn't."""
    if not facts.codex_refusals:
        return None
    first, last = (datetime.fromisoformat(facts.codex_refusals[i]) for i in (0, -1))
    long = last - first >= timedelta(hours=REVIEW_LONG_AFTER_HOURS)
    return last + timedelta(hours=REVIEW_LONG_WAIT_HOURS if long else REVIEW_WAIT_HOURS)


def _tries(p: Pull, facts: Facts) -> list[str]:
    """B04I: the requests about this head that Codex didn't refuse for its limit."""
    return [at for at in p.asks if at > (facts.codex_refused_at or "")]


def _asked_lately(p: Pull, facts: Facts) -> bool:
    """B04I: asked within the hour and not refused: the answer is still to come."""
    tries = _tries(p, facts)
    return bool(tries) and (facts.now is None or facts.now - datetime.fromisoformat(tries[-1]) < timedelta(hours=REVIEW_WAIT_HOURS))


def _spent(p: Pull, facts: Facts) -> bool:
    """B04I: Codex's review of this head failed twice, and not for its limit: the founder is told, not Codex asked."""
    return p.codex == "failed" and len(_tries(p, facts)) > 1 and not _asked_lately(p, facts)


def _wants_review(p: Pull) -> bool:
    """A Claude-built head whose checks passed and that Codex isn't reviewing and hasn't reviewed."""
    return (p.builder == "claude" and p.state in REVIEW_READY and p.conflict not in CONFLICTS
            and all(p.checks.get(n) == "pass" for n in REQUIRED_CHECKS) and p.codex in ("none", "failed"))


def held(p: Pull, facts: Facts) -> bool:
    """B04I: Codex was at its limit when this head needed its review. It is parked from that moment and
    stays so until the head is merged or replaced: another Claude build may be running by the time the
    review comes, and two unparked ones stop next_action with an error. Nothing here says it is reviewed."""
    if p.builder != "claude" or p.state not in REVIEW_READY:
        return False
    if any(f"review-held:{h}" in p.notices for h in (p.head, *p.synced)):
        return True
    due = next_ask(facts)
    return (due is not None and facts.now is not None and facts.now < due
            and _wants_review(p) and not _asked_lately(p, facts))


def _ask_again(facts: Facts) -> Step | None:
    """B04I: at its limit, Codex is asked about one build at a time, once it is due: the one it was asked about least
    since the refusal, then the oldest, so a request it never answers can't hold up the others."""
    due = next_ask(facts)
    if due is None or facts.now is None or facts.now < due or any(_asked_lately(p, facts) for p in facts.pulls):
        return None
    waiting = [p for p in facts.pulls if _wants_review(p) and not _spent(p, facts)]
    if not waiting:
        return None
    p = min(waiting, key=lambda p: (len(_tries(p, facts)), p.number))
    return Step("REQUEST_REVIEW", build=p.build, pr=p.number, head=p.head,
                reason=f"Codex refused at {facts.codex_refused_at} for its review limit; asked again")


def _unreviewed(p: Pull, facts: Facts) -> Step | None:
    """The step for a head with green checks that Codex hasn't reviewed (B04I: or refused, or failed on)."""
    if p.codex not in ("none", "failed"):
        return None
    if facts.codex_refusals and not _spent(p, facts):  # asking is _ask_again's
        if not held(p, facts):
            return None
        return _notice(p, "review-held", "Codex is at its review limit: held, and other builds go on", "HOLD",
                       text=HOLD_TEXT, level=1)
    tries = len(_tries(p, facts)) or int(p.asked_since_head and not p.asks)
    if not tries:
        return Step("REQUEST_REVIEW", build=p.build, pr=p.number, head=p.head,
                    reason="checks green; Codex not asked about this head")
    if p.codex == "none" or facts.now is None or _asked_lately(p, facts):
        return None
    if tries == 1:
        return Step("REQUEST_REVIEW", build=p.build, pr=p.number, head=p.head,
                    reason="Codex's review failed for no reason it gave; asked once more")
    return _notice(p, "review-failed", "Codex's review failed twice",
                   text=f"Codex's review of #{p.number} ({p.build}) failed twice, and not for its usage limit. "
                        "The build waits. Comment \"@codex review\" there to try again.")


def parked(p: Pull, facts: Facts) -> bool:
    """B04A: a pull request waiting only on a person: halted with its notice sent and no
    answer yet (or its answer's spec change open for the founder to merge); or labelled
    ready-to-merge and not merged. A parked pull request never stops another build starting.
    B04I: a sync with v2-build gives a finished build a new head, not new work: it stays parked. What the new
    head needs before a merge (checks, review) is asked of it as of any other."""
    if p.state == "halted":
        letter, _ = _letter(p, facts)
        if letter is None and _auto_tick(p) != "given-here":
            if _with_the_director(p, facts) and _auto_tick(p) != "due":
                return True  # B04B: it waits on the director, and holds no other build
            return any(f"{k}:{p.head}" in p.notices for k in ("halted", "halt-malformed")) and _auto_tick(p) != "due"
        return p.spec_pr_state == "open" or _waits_for_ladder(p, facts)
    return held(p, facts) or (p.state in REVIEW_READY and any(f"ready-to-merge:{h}" in p.notices for h in (p.head, *p.synced)))


def sync_waits(p: Pull, pulls, facts: Facts) -> bool:
    """B04B (Codex P2 on #217): ``p`` is a parked Claude pull request with a CHANGELOG conflict
    and another Claude build holds the lane. Syncing it would unpark it: two in flight."""
    if p.builder != "claude" or p.conflict != "changelog" or not parked(p, facts):
        return False
    return any(q.builder == "claude" and not q.hand and q.number != p.number and q.state != "halted" and not parked(q, facts)
               for q in pulls)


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
            return Step("RECORD", build=m.build, pr=m.number, head=m.merge_sha, notice="record-asked", level=1,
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
        step = _halted(p, facts)
        return step, None if step is not None else _why_waiting(p, facts)
    if p.state not in REVIEW_READY:
        return None, "Codex's runner works on it (B05Q)"
    if p.conflict in CONFLICTS:
        return None, "conflicts with v2-build; Codex's runner brings it up to date (B05Z)"
    states = [p.checks.get(name, "pending") for name in REQUIRED_CHECKS]
    if "fail" in states:
        rerun = _rerun(p)
        if rerun is not None and "pending" not in states:
            return rerun, None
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
    step = _ready(p, facts)
    if step is None:
        return None, ("parked: ready to merge, waiting on the founder" if f"ready-to-merge:{p.head}" in p.notices
                      else "merged automatically; waiting for the merge to land")
    return step, None


def _resolve(p: Pull) -> Step | None:
    """B04A: threads already fixed or accepted, resolved with the loop's token (level 1)."""
    if not p.settled:
        return None
    named = "; ".join(f"{tid} fixed by {sha[:7]}" for tid, sha in p.fixed_by)
    return Step("RESOLVE", build=p.build, pr=p.number, head=p.head, threads=p.settled, level=1,
                reason=f"{len(p.settled)} P0/P1 thread(s) already settled: outdated and the reviewer's "
                       "review of the head has no P0/P1, accepted by the founder in the thread, or named by "
                       "a later commit's Fixes-finding line" + (f" ({named})" if named else ""))


def failed_run_text(run: Mapping, owner: str) -> str:
    """B04B: the alert for a run that failed and can't be retried again, in plain words."""
    title = str(run.get("title") or "")
    build = re.search(r"\bB\d+[A-Z]?\b", title)
    about = f" for {build.group(0)}" if build else ""
    again = "GitHub refused to run it again" if run.get("refused") else "it failed again after one retry"
    return (f"@{owner} The {run['workflow']} run{about} failed and {again}. The step that failed: "
            f"{_clean(run.get('step') or 'unknown', 15)}. Its last error: {_clean(run.get('error') or 'none printed', 35)}. "
            f"Nothing else has stopped. {run.get('url') or ''}").rstrip()


def _failed_run(run: Mapping, facts: Facts) -> Step | None:
    """B04B: a failed automation run is re-run once, then the founder is told, once per run id."""
    head = hashlib.sha1(f"run|{run['id']}".encode()).hexdigest()
    # B04I: an attempt that ended at Claude's usage limit is no failure: it neither uses up the one retry nor is told.
    if run.get("failures", run["attempt"]) > 1 or run["refused"]:
        if f"run-failed:{head}" in facts.loop_notices:
            return None
        return Step("NOTIFY", mode=run["workflow"], head=head, notice="run-failed", level=2,
                    reason=f"{run['workflow']} run {run['id']} failed after its one retry",
                    text=failed_run_text(run, facts.owner))
    if run["rerun"]:
        return None  # asked for already; GitHub hasn't finished it
    return Step("RERUN", mode=run["workflow"], head=head, notice="run-rerun", run=run["id"], level=1,
                attempt=run["attempt"],
                reason=f"{run['title'] or run['workflow']} failed ({run.get('step') or 'unknown step'}); re-run once")


def _limited(facts: Facts) -> bool:
    """B04B: Claude is at its usage limit now."""
    return bool(facts.claude_until) and (
        facts.now is None or datetime.fromisoformat(facts.claude_until) > facts.now)


def _two_text(facts: Facts) -> str:
    ids, (goes, *rest) = sorted(b for b, _ in facts.flight), (b for b, _ in facts.flight)
    how = "; ".join(f"{b} is {'finished, but not yet ready to merge' if state in REVIEW_READY else 'still being built'}"
                    for b, state in sorted(facts.flight))
    waits = " and ".join(rest)
    return (f"@{facts.owner} {' and '.join(ids)} are in progress at the same time, and only one Claude build may be. {how}. "
            f"The loop carries on with {goes}; {waits} waits, and goes on by itself after it. Nothing has stopped, and there is nothing for you to do.")


def _loop_notices(facts: Facts) -> list[Step]:
    """B04A: notices that belong to no pull request, on the chronos-loop issue, once each."""
    out = []
    for alert in facts.alerts:
        aid = str(alert.get("id") or "")
        if not re.fullmatch(r"[0-9a-f]{40}", aid) or f"runner-alert:{aid}" in facts.loop_notices:
            continue
        build = alert.get("build") or None
        out.append(Step("NOTIFY", build=build, head=aid, notice="runner-alert",
                        reason="the Codex runner reported an error",
                        text=f"@{facts.owner} The Codex runner on the VPS reported a problem"
                             f"{' with ' + build if build else ''}: {alert.get('text', '')}"))
    if len(facts.flight) > 1:
        ids = sorted(b for b, _ in facts.flight)
        aid = hashlib.sha1(f"two-in-flight|{'|'.join(ids)}".encode()).hexdigest()
        if f"two-in-flight:{aid}" not in facts.loop_notices:
            out.append(Step("NOTIFY", head=aid, notice="two-in-flight", level=1, reason=f"{' and '.join(ids)} are both in flight",
                            text=_two_text(facts)))
    for run in facts.failed_runs:
        step = _failed_run(run, facts)
        if step is not None:
            out.append(step)
    if not facts.base_run and facts.base_head:
        out.append(Step("WAKE", mode="v2", head=facts.base_head, level=1,
                        reason="v2-build's head has no v2 run (a merge made with GITHUB_TOKEN starts none)"))
    elif facts.base_red and facts.base_rerun:
        out.append(Step("RERUN", mode="v2", head=facts.base_head, notice="base-rerun", run=facts.base_rerun, level=1,
                        reason="v2 on v2-build failed on a known transient error; re-run once before any red notice"))
    elif facts.base_red and facts.base_head and f"base-red:{facts.base_head}" not in facts.loop_notices:
        out.append(Step("NOTIFY", head=facts.base_head, notice="base-red",
                        reason="v2 on v2-build is red",
                        text=f"@{facts.owner} v2-build is red at {facts.base_head[:7]}; merging stopped. "
                             "Fix v2-build first."))
    return out


def _plan(facts: Facts) -> tuple[list[Step], list[str]]:
    """Every step ready now, in order, and one plain reason per item it doesn't act on."""
    steps: list[Step] = []
    waits: list[str] = []
    record = _record(facts)
    if record is not None:
        steps.append(record)
    steps += _loop_notices(facts)
    steps += [s for s in (_for_spec(x, facts) for x in facts.specs) if s is not None]
    claude_in_flight = False
    goes, second = (facts.flight[0][0] if facts.flight else None), {b for b, _ in facts.flight[1:]}  # B04I
    by_pr = {p.number: p for p in facts.pulls}
    for p in facts.pulls:
        resolve = _resolve(p)
        if resolve is not None:
            steps.append(resolve)
        if p.hand:
            step = _for_hand(p, facts)
            steps += [step] if step else []
            waits += [] if step else [f"#{p.number} {p.build} (hand-built): {p.state}; the session that builds it goes on"]
            continue
        if p.builder != "claude":  # B05L: Codex-built
            step, why = _for_codex_pull(p, facts)
            if step is not None:
                steps.append(step)
            elif why:
                waits.append(f"#{p.number} {p.build} (Codex-built): {why}")
            continue
        if not parked(p, facts) and p.build not in second:
            claude_in_flight = True
        step, _wait = _for_pull(p, facts)
        if step is not None:
            steps.append(step)
        else:
            waits.append(f"#{p.number} {p.build}: {_why_waiting(p, facts)}")
    again = _ask_again(facts)
    if again is not None:
        steps.append(again)
    pulled = {p.build for p in facts.pulls}
    if facts.next_kind in ("START_BUILD", "RESUME_BUILD") and facts.next_id and facts.next_id not in pulled:
        if claude_in_flight and facts.next_id != goes:
            waits.append(f"{facts.next_id} (next on the ladder): waits, a Claude-built pull request is in flight")
        else:
            steps.append(Step("DISPATCH", build=facts.next_id, mode="build", reason=facts.next_reason))
    elif facts.next_kind and facts.next_kind not in ("START_BUILD", "RESUME_BUILD"):
        waits.append(f"the ladder: next_action {facts.next_kind} {facts.next_id or ''} {facts.next_reason}".rstrip())
    woken = False
    for t in facts.texts if facts.auto_merge and facts.director else ():
        step, why = _for_text(t, facts)
        if step is None or (step.kind == "WAKE" and woken):  # one director's run reads every one that is ready
            waits.append(f"#{t.number} {t.ref}: {why or 'its review is asked for'}")
            continue
        woken = woken or step.kind == "WAKE"
        steps.append(step)
    # B04I: the fix of a finished build that was parked (its late review came with a P0/P1, or a sync turned a check
    # red) goes before any other Claude build starts, and never beside one: it takes the lane.
    late = [s for s in steps if s.kind == "DISPATCH" and s.pr in by_pr and by_pr[s.pr].builder == "claude"
            and by_pr[s.pr].state in REVIEW_READY and parked(by_pr[s.pr], facts)]
    steps = late + [s for s in steps if s not in late]
    out: list[Step] = []
    dispatched = merged = False
    # One Claude build building at a time: a CLEAR or a new start takes the lane (Codex P2 on #217).
    # A halted build doesn't hold it; it is what a CLEAR brings back.
    lane = goes is not None or any(p.builder == "claude" and not p.hand and p.state != "halted" and not parked(p, facts) for p in facts.pulls)
    codex_lane = any(p.builder != "claude" and p.state == "building" for p in facts.pulls)  # the same for Codex
    for s in steps:
        claude_pull = s.pr in by_pr and by_pr[s.pr].builder == "claude"
        who = f"#{s.pr} {s.build}" if s.pr is not None else f"{s.build or s.mode}"
        agent_run = s.kind == "DISPATCH" or (s.kind == "RERUN" and s.mode == "v2-agent-build")
        if (agent_run or (s.kind == "RERUN" and s.mode == "v2-director")) and _limited(facts):
            waits.append(f"{who}: waits, Claude is at its usage limit until {facts.claude_until}")
            continue
        if facts.agent_build_active and (agent_run or (s.kind == "CLEAR" and claude_pull)):
            waits.append(f"{who}: {s.kind.lower()} {s.mode or ''} waits on the v2-agent-build run in "
                         "progress or queued".replace("  ", " "))
            continue
        if agent_run and goes and s.build != goes and (s.build in second or (second and s.kind == "RERUN" and goes not in s.reason)):
            waits.append(f"{who}: {s.mode} waits; {goes} is in progress too and goes first")
            continue
        takes_lane = (s.kind == "CLEAR" and claude_pull) or s in late or (
            s.kind == "DISPATCH" and s.mode == "build" and s.pr is None and s.build == facts.next_id)
        if takes_lane and s.build != goes:
            if lane:
                waits.append(f"{who}: {s.mode if s in late else s.kind.lower()} waits; another Claude build holds the one Claude lane")
                continue
            lane = True
        if s.kind == "CLEAR" and s.pr in by_pr and not claude_pull:
            if codex_lane:
                waits.append(f"{who}: clear waits; another Codex build holds the one Codex lane")
                continue
            codex_lane = True
        if agent_run:
            if dispatched:
                waits.append(f"{who}: {s.mode} waits; one v2-agent-build dispatch per run")
                continue
            dispatched = True
        if s.kind in ("MERGE", "SPEC_MERGE", "TEXT_MERGE"):
            why = ("v2-build's checks are red or not finished" if not facts.base_green else
                   "one merge per run; the next waits for v2-build's checks" if merged else None)
            if why:
                label = _label(by_pr[s.pr], f"not merged automatically: {why}") if s.pr in by_pr else None
                if label is not None:
                    out.append(label)
                else:
                    waits.append(f"#{s.pr} {s.build or 'text'}: merge waits: {why}")
                continue
            merged = True
        out.append(s)
    return out, waits


def plan(facts: Facts) -> tuple[Step, ...]:
    """B04A: every step that is ready now, in the order they should run. The emergency
    stop gives none. At most one DISPATCH (v2-agent-build runs one at a time) and one
    MERGE (the next waits for v2 on v2-build); a running v2-agent-build holds back only
    DISPATCH and a Claude-built pull request's CLEAR."""
    if facts.halt_open:
        return ()
    return tuple(_plan(facts)[0])


def decide(facts: Facts) -> Step:
    """The chain's next step, and why, in one line of plain words: ``plan(facts)[0]``, or
    NONE whose reason lists every item that waits, each with its reason (B04A)."""
    if facts.halt_open:
        return Step("NONE", reason="an issue labelled chronos-halt is open")
    steps, waits = _plan(facts)
    if steps:
        return steps[0]
    if waits:
        return Step("NONE", reason="nothing to do now. Waiting: " + "; ".join(waits))
    return Step("NONE", reason=f"nothing to do; next_action: {facts.next_kind} {facts.next_reason}".strip())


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
        # B04I: "failed" was read as running, so B46 waited a night for a review Codex had refused.
        # Only "completed" is a review: a refused request says has_any_findings without having looked (#251).
        return {"completed": "completed", "failed": "failed"}.get(review.get("status"), "running")
    return "none"


def codex_limit(comments: list[dict]) -> tuple[tuple[str, ...], str | None]:
    """B04I: (Codex's refusals newer than every review it completed, its newest refusal), from the
    repository's comments. The limit is the account's, so a refusal on any pull request counts."""
    mine = [c for c in comments if (c.get("user") or {}).get("login") in CODEX]
    refused = sorted(c["created_at"] for c in mine
                     if CODEX_REFUSED.search(c.get("body") or "") and not STATE.search(c.get("body") or ""))
    done = max((c.get("updated_at") or c["created_at"] for c in mine if (found := STATE.search(c.get("body") or ""))
                and (json.loads(found.group(1)).get("code_review") or {}).get("status") == "completed"), default="")
    return tuple(at for at in refused if at > done), refused[-1] if refused else None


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


def _severe(first: dict) -> str | None:
    """"Codex" or "Claude" for a thread opened with a P0/P1 by that vendor, else None."""
    login, body = (first.get("author") or {}).get("login"), first.get("body") or ""
    if login in CODEX and BADGE.search(body):
        return "Codex"
    if login in BOT_LOGINS and body.startswith(CLAUDE_BLOCKING):
        return "Claude"
    return None


def modified_tests(files: list[dict]) -> tuple[str, ...]:
    """Existing test files a pull request changes, removes or renames, from GitHub's file list.
    A rename counts by its old path too, so moving a test away can't skip the review question
    (Codex P2 on #217)."""
    def is_test(path: str | None) -> bool:
        return bool(path) and path.startswith("v2/tests/") and path.endswith(".py")

    out: list[str] = []
    for f in files:
        status = f.get("status")
        if status in ("added", None):
            continue
        old = f.get("previous_filename") if status == "renamed" else f.get("filename")
        if is_test(old):
            out.append(old)
    return tuple(out)


def settled_threads(nodes: list[dict], vendor: str, owner: str, review_clean: bool) -> tuple[str, ...]:
    """B04A: the ids of unresolved P0/P1 threads by ``vendor`` that are already settled:
    (i) outdated, and that vendor's review of the head reports no P0/P1 (``review_clean``);
    or (ii) the founder's own reply in the thread starts with "accepted". B18 halted on
    26 Dec on such a thread: outdated, settled by the founder's answer, Codex clean on the head."""
    out = []
    for t in nodes:
        comments = (t.get("comments") or {}).get("nodes") or [{}]
        if t.get("isResolved") or not t.get("id") or _severe(comments[0]) != vendor:
            continue
        accepted = any((c.get("author") or {}).get("login") == owner and ACCEPTED.match(c.get("body") or "")
                       for c in comments[1:])
        if accepted or (t.get("isOutdated") and review_clean):
            out.append(t["id"])
    return tuple(out)


def _first(t: dict) -> dict:
    return ((t.get("comments") or {}).get("nodes") or [{}])[0]


def _raised_on(t: dict) -> str:
    """B04L: the commit a thread's first comment was made on, or "" (then it counts as open)."""
    return (_first(t).get("originalCommit") or {}).get("oid") or ""


def fix_candidates(nodes: list[dict], vendor: str, head: str) -> list[dict]:
    """B04L: unresolved P0/P1 threads by ``vendor`` first raised on a known commit before the head."""
    return [t for t in nodes if not t.get("isResolved") and t.get("id") and _severe(_first(t)) == vendor
            and _raised_on(t) not in ("", head)]


def named_fixes(nodes: list[dict], vendor: str, head: str, commits: list[dict], reviewed: bool) -> dict[str, str]:
    """B04L: {thread id: the fixing commit} for unresolved P0/P1 threads by ``vendor`` settled by a named fix:
    raised on an earlier commit of this branch, not the head; a later commit on the branch names it in a
    ``Fixes-finding`` line and changes its file; ``vendor`` completed a review of the head (``reviewed``); and
    no unresolved P0/P1 by ``vendor`` was raised on the head. ``commits``: the branch's, oldest first, each
    {sha, fixes, files}. A finding nobody names stays open, whatever the reviewer says now."""
    order = {c["sha"]: i for i, c in enumerate(commits)}
    if not reviewed or head not in order or any(
            not t.get("isResolved") and _severe(_first(t)) == vendor and _raised_on(t) == head for t in nodes):
        return {}
    out = {}
    for t in fix_candidates(nodes, vendor, head):
        if _raised_on(t) not in order:
            continue
        fix = next((c["sha"] for c in commits[order[_raised_on(t)] + 1:]
                    if t["id"] in c["fixes"] and t.get("path") in c["files"]), None)
        if fix:
            out[t["id"]] = fix
    return out


def branch_commits(repo: str, number: int) -> list[dict]:
    """B04L: the pull request's commits, oldest first: {sha, fixes, files}. Files are read only for a commit that
    names a finding."""
    out = []
    for c in _items(repo, f"pulls/{number}/commits?per_page=100"):
        fixes = tuple(FIXES.findall((c.get("commit") or {}).get("message") or ""))
        files: tuple[str, ...] = ()
        if fixes:
            records = json.loads(_gh("api", f"repos/{repo}/commits/{c['sha']}")).get("files") or []
            files = tuple(p for f in records for p in (f.get("filename"), f.get("previous_filename")) if p)
        out.append({"sha": c["sha"], "fixes": fixes, "files": files})
    return out


def minor_findings(nodes: list[dict]) -> tuple[str, ...]:
    """B04A: unresolved P2/P3 threads, one line each (vendor, severity, file, line, first line), for the log."""
    out = []
    for t in nodes:
        first = ((t.get("comments") or {}).get("nodes") or [{}])[0]
        login, body = (first.get("author") or {}).get("login"), first.get("body") or ""
        found = MINOR_BADGE.search(body) if login in CODEX else (
            re.match(r"\*\*\[(P[23])\]", body) if login in BOT_LOGINS else None)
        if t.get("isResolved") or not found:
            continue
        text = re.sub(r"!\[P\d Badge\]\([^)]*\)|<[^>]+>|\*\*|\[P\d\]", "", body).strip().splitlines() or [""]
        vendor = "Codex" if login in CODEX else "Claude"
        out.append(f"{vendor} {found.group(1)} {t.get('path') or '?'}:{t.get('line') or '?'} {text[0].strip()[:120]}")
    return tuple(out)


def flaky_checks(repo: str, runs: list[dict], read=None) -> tuple[tuple[str, str], ...]:
    """B04A: (check, workflow run id) for each failed required check whose log holds a known
    transient line. A log that can't be read is not flaky: the fix round goes ahead."""
    read = read or (lambda job: _gh("api", f"repos/{repo}/actions/jobs/{job}/logs"))
    latest: dict[str, dict] = {}
    for run in sorted(runs, key=lambda r: r["id"]):
        latest[run["name"]] = run
    out = []
    for name in REQUIRED_CHECKS:
        run = latest.get(name)
        if not run or run.get("status") != "completed" or run.get("conclusion") in PASS:
            continue
        found = re.search(r"/actions/runs/(\d+)/job/(\d+)", run.get("details_url") or "")
        if not found:
            continue
        try:
            log_text = read(found.group(2))
        except ChainError:
            continue
        if any(line in log_text for line in TRANSIENT):
            out.append((name, found.group(1)))
    return tuple(out)


def director_marks(comments: list[dict], head: str) -> tuple[tuple[dict, ...], str]:
    """B04B: (the director's answers for ``head``, when the founder was first alerted about it),
    from github-actions[bot]'s comments only: anyone else's marker is ignored."""
    answers, alerted = [], []
    for c in comments:
        if (c.get("user") or {}).get("login") != NOTICE_AUTHOR:
            continue
        body = c.get("body") or ""
        answers += [{"letter": x, "head": h} for x, h in DIRECTOR_ANSWER.findall(body) if h == head]
        alerted += [c.get("created_at") or "" for h in DIRECTOR_ALERT.findall(body) if h == head]
    return tuple(answers), min(alerted, default="")


def handoff_of(comments: list[dict], head: str) -> tuple[str, str] | None:
    """B04B: (letter, builder) of the director's last alert asking for the other builder on ``head``."""
    found = [(x, b) for c in comments if (c.get("user") or {}).get("login") == NOTICE_AUTHOR
             for x, b, h in DIRECTOR_HANDOFF.findall(c.get("body") or "") if h == head]
    return found[-1] if found else None


def replies(comments: list[dict]) -> tuple[dict, ...]:
    """Every comment that may be an answer: ``/answer …``, or one letter alone. Who may answer is checked later."""
    return tuple(
        {"login": c["user"]["login"], "association": c.get("author_association"),
         "body": c["body"], "created_at": c["created_at"], "url": c.get("html_url")}
        for c in comments if (c.get("body") or "").lstrip().lower().startswith("/answer")
        or ONE_LETTER.fullmatch((c.get("body") or "").strip()))


def spec_review(repo: str, number: int, head: str, comments: list[dict]) -> tuple[str, str]:
    """B04B: (Codex's review state on a spec change's ``head``, that review's text with its "Easier to pass" line)."""
    bodies = [c["body"] for c in comments if c["user"]["login"] in CODEX]
    state = codex_state(bodies, head)
    if state != "completed":
        return state, ""
    reviews = [r.get("body") or "" for r in _items(repo, f"pulls/{number}/reviews?per_page=100")
               if (r.get("user") or {}).get("login") in CODEX and r.get("commit_id") == head]
    answer = codex_easier(reviews, bodies, head)
    return state, "\n".join(reviews) or (f"Easier to pass: {answer}" if answer else "")


def spec_pulls(repo: str, open_pulls: list[dict]) -> tuple[SpecPull, ...]:
    """B04B: this repository's open spec changes that answer a halt, with the founder's replies on them."""
    out = []
    for pr in open_pulls:
        ref = SPEC_ANSWER_REF.fullmatch(pr["head"].get("ref") or "")
        if not ref or (pr["head"].get("repo") or {}).get("full_name") != repo:
            continue
        number, head = pr["number"], pr["head"]["sha"]
        comments = _items(repo, f"issues/{number}/comments?per_page=100")
        state, review = spec_review(repo, number, head, comments)
        level = levels.level_of({"kind": "spec", "paths": changed_files(repo, number) or (), "review": review}).n
        out.append(SpecPull(
            number=number, build=ref.group(1).upper(), head=head, url=pr.get("html_url", ""), created_at=pr.get("created_at") or "",
            codex=state, level=level, alerted_at=director_marks(comments, head)[1], answers=replies(comments),
            notices=notices_in([c["body"] for c in comments if c["user"]["login"] == NOTICE_AUTHOR])))
    return tuple(out)


def draft_review(comments: list[dict], head: str) -> tuple[bool, str, str]:
    """B04L: (reviewed, verdict, the review's text) from the director's review of ``head`` (B04H's marker)."""
    review, at = review_of(comments, head)
    if review is None:
        return False, "", ""
    body = next((c.get("body") or "" for c in reversed(comments) if (c.get("created_at") or "") == at
                 and (c.get("user") or {}).get("login") == NOTICE_AUTHOR and head in (c.get("body") or "")), "")
    return True, review["verdict"], body


def draft_pulls(repo: str, repo_dir: Path, open_pulls: list[dict], log: list[dict]) -> tuple[DraftPull, ...]:
    """B04C: this repository's open drafted specs. What was done to one before is read from the decision log.
    B04L: what the director's review of the head said, not Codex."""
    out = []
    for pr in open_pulls:
        ref = DRAFT_REF.fullmatch(pr["head"].get("ref") or "")
        if not ref or (pr["head"].get("repo") or {}).get("full_name") != repo:
            continue
        number, head, build = pr["number"], pr["head"]["sha"], ref.group(1).upper()
        mine = [e for e in log if e.get("actor") == "drafter" and e.get("action") == "draft" and e.get("pr") == number]
        comments = _items(repo, f"issues/{number}/comments?per_page=100")
        reviewed, verdict, review = draft_review(comments, head)
        runs = json.loads(_gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))["check_runs"]
        spec = f"docs/v2/build/specs/{build}-*.md"
        start = facts_mod._git(repo_dir, "merge-base", "origin/v2-build", f"origin/{pr['head']['ref']}")
        if not start:
            raise ChainError(f"#{number}'s branch can't be compared with v2-build")
        p = DraftPull(
            number=number, build=build, head=head, ref=pr["head"]["ref"], url=pr.get("html_url", ""), created_at=pr.get("created_at") or "",
            head_date=json.loads(_gh("api", f"repos/{repo}/commits/{head}"))["commit"]["committer"]["date"],
            reviewed=reviewed, verdict=verdict, review=review,
            blocking=int(verdict == "fix"), findings=(review,) if verdict == "fix" else (), checks=check_states(runs),
            files=changed_files(repo, number), revised=any(e.get("kind") == "revise" for e in mine),
            sent_back=any(e.get("kind") == "note" for e in mine), alerted_at=director_marks(comments, head)[1],
            replaced=facts_mod._git(repo_dir, "log", "-1", "--format=%H", f"{start}..origin/v2-build", "--", spec),
            answers=tuple({"login": c["user"]["login"], "association": c.get("author_association"), "body": c["body"],
                           "created_at": c["created_at"], "url": c.get("html_url")} for c in comments),
            notices=notices_in([c["body"] for c in comments if c["user"]["login"] == NOTICE_AUTHOR]))
        reads = [e["action"] for e in log if e.get("actor") == "director" and e.get("item") == p.item_id and e.get("action") != "refused"]
        out.append(dataclasses.replace(p, read=bool(reads), cleared="draft-cleared" in reads))
    return tuple(out)


def codex_easier(reviews: list[str], comments: list[str], head: str) -> str | None:
    """B04B: Codex's "Easier to pass" answer for ``head``: from its reviews of it, or, when it
    found nothing and so posted none, from its summary comment about it (seen on #226)."""
    answer = levels.easier_to_pass("\n".join(reviews))
    if answer is None:
        for body in comments:
            found = STATE.search(body)
            if found and (json.loads(found.group(1)).get("code_review") or {}).get("commit_sha") == head:
                answer = levels.easier_to_pass(body) or answer
    return answer


def vendor_until(log: list[dict], vendor: str) -> str | None:
    """B04B: the newest logged reset time for ``vendor``, or None."""
    return next((e.get("until") for e in reversed(log)
                 if e.get("action") == "vendor-wait" and e.get("item") == vendor), None)


def _rerun_ids(log: list[dict], action: str) -> set[str]:
    return {i for e in log if e.get("action") == action for i in str(e.get("made") or "").split(",")}


def model_limit(step: str, text: str, ended: datetime) -> str | None:
    """B04I: when Claude's usage limit resets, if that is what stopped this attempt: usage_limit.py's
    line, else (a run from before it, or the director's) the log's own words."""
    if step not in MODEL_STEPS:
        return None
    if marked := MODEL_LIMIT.findall(text):
        return marked[-1]
    until = None if MODEL_ERROR.search(text) else limit_until(text, ended)
    return until.isoformat() if until else None


def _failures(repo: str, run: int, attempt: int, ended: datetime, limited: bool) -> int:
    """B04I: how many of a run's attempts failed for a reason other than Claude's usage limit."""
    earlier = [run_failure(repo, f"{run}/attempts/{n}") for n in range(1, attempt)]
    return attempt - limited - sum(bool(model_limit(step, text, ended)) for step, _, text in earlier)


def run_failure(repo: str, run: int | str) -> tuple[str, str, str]:
    """B04B: a failed run's (first failed step, last error line, failed jobs' log text)."""
    jobs = json.loads(_gh("api", f"repos/{repo}/actions/runs/{run}/jobs")).get("jobs") or []
    bad = [j for j in jobs if j.get("conclusion") not in (None, *PASS)]
    step = next((s.get("name") or "" for j in bad for s in j.get("steps") or []
                 if s.get("conclusion") not in (None, *PASS)), "")
    text = ""
    for j in bad:
        try:
            text += _gh("api", f"repos/{repo}/actions/jobs/{j['id']}/logs")
        except ChainError:
            continue  # the log is gone or not there yet: the step's name still says where
    errors = [e.strip() for e in re.findall(r"##\[error\](.*)", text)]
    told = [e for e in errors if e and not e.startswith("Process completed with exit code")]
    return step, (told or errors or [""])[-1], text


def failed_runs(repo: str, now: datetime, log: list[dict], workflows=RERUN_WORKFLOWS) -> tuple[dict, ...]:
    """B04B: the newest run of each title (workflow, mode and build) in ``workflows`` that ended in
    failure or timed out in the last RERUN_HOURS, and what was already done about it."""
    asked, refused = _rerun_ids(log, "rerun"), _rerun_ids(log, "rerun-refused")
    waited = vendor_until(log, "claude")
    reset = datetime.fromisoformat(waited) if waited else None
    out = []
    for workflow in workflows:
        try:
            got = json.loads(_gh("api", f"repos/{repo}/actions/workflows/{workflow}/runs?per_page=50"))
        except ChainError as exc:
            if "404" in str(exc) or "Not Found" in str(exc):
                continue  # GitHub knows a workflow only once its file has landed
            raise
        seen: set[str] = set()
        for r in sorted(got.get("workflow_runs") or [], key=lambda r: r["id"], reverse=True):
            title = r.get("display_title") or workflow
            if title in seen:
                continue
            seen.add(title)
            ended = datetime.fromisoformat(r["updated_at"])
            old = now - ended > timedelta(hours=RERUN_HOURS)
            # B04I: a weekly limit can outlast a day: a run it stopped is remembered until a day after the reset.
            if r.get("conclusion") not in ("failure", "timed_out") or (
                    old and not (reset and ended < reset and now - reset < timedelta(hours=RERUN_HOURS))):
                continue
            step, error, text = run_failure(repo, r["id"])
            if step == CHECKS_STEP:
                continue
            until, attempt = model_limit(step, text, ended), int(r.get("run_attempt") or 1)
            if old and not until:
                continue
            failures = _failures(repo, r["id"], attempt, ended, bool(until)) if attempt > 1 else int(not until)
            told = MODEL_ERROR.search(text) if step in MODEL_STEPS else None

            def done(ids: set[str], run=str(r["id"]), n=attempt, again=failures > 1) -> bool:
                # a line from before B04I has no attempt: it was the first one's
                return f"{run}.{n}" in ids or (run in ids and (n == 1 or again))
            out.append({"id": str(r["id"]), "workflow": workflow.removesuffix(".yml"), "title": title,
                        "attempt": attempt, "failures": failures, "url": r.get("html_url") or "",
                        "rerun": done(asked), "refused": done(refused),
                        "step": step, "error": told.group(0) if told else error, "until": until})
    return tuple(out)


def base_transient(repo: str, head: str, log: list[dict]) -> str | None:
    """B04B: the id of v2's failed run on v2-build's head, if its log holds a known transient
    line and no re-run was made or refused; else None (a real failure keeps B04A's red rule)."""
    got = json.loads(_gh("api", f"repos/{repo}/actions/workflows/v2.yml/runs?branch=v2-build&per_page=20"))
    mine = [r for r in got.get("workflow_runs") or [] if r.get("head_sha") == head]
    if not mine:
        return None
    run = max(mine, key=lambda r: r["id"])
    if (run.get("status") != "completed" or run.get("conclusion") in PASS or int(run.get("run_attempt") or 1) > 1
            or str(run["id"]) in _rerun_ids(log, "rerun") | _rerun_ids(log, "rerun-refused")):
        return None
    text = run_failure(repo, run["id"])[2]
    return str(run["id"]) if any(line in text for line in TRANSIENT) else None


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
      nodes { id isResolved isOutdated path line
              comments(first: 50) { nodes { author { login } body originalCommit { oid } } } } } } } }"""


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


def _pull(repo: str, pr: dict, entry, auto_merge: bool = False, owner: str = "vedantgautam1",
          director: bool = False) -> Pull:
    number, head = pr["number"], pr["head"]["sha"]
    raw = _gh("api", "-H", "Accept: application/vnd.github.raw+json",
              f"repos/{repo}/contents/docs/v2/build/status/{entry.id}.json?ref={head}")
    status = json.loads(raw)
    runs = json.loads(_gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))["check_runs"]
    when = json.loads(_gh("api", f"repos/{repo}/commits/{head}"))["commit"]["committer"]["date"]
    comments = _items(repo, f"issues/{number}/comments?per_page=100")
    by = {c: [x for x in comments if x["user"]["login"] in c] for c in (CODEX, (NOTICE_AUTHOR,))}
    nodes = review_threads(repo, number)
    answers = replies(comments)
    marks, alerted_at = director_marks(comments, head)
    options = tuple(str(o) for o in status.get("halt_options") or ())
    inline = _items(repo, f"pulls/{number}/comments?per_page=100") if auto_merge else []
    builder = getattr(entry, "builder", "claude")
    codex = codex_state([c["body"] for c in by[CODEX]], head)
    claude_review = claude_review_state(comments, head) if builder != "claude" else "none"
    vendor = "Codex" if builder == "claude" else "Claude"
    # B04L: a finding a later commit names as fixed, with the vendor's review of the head in and nothing new on it.
    reviewed = codex == "completed" if vendor == "Codex" else (
        claude_review == "completed" or claude_review.startswith("blocking="))
    fixes = (named_fixes(nodes, vendor, head, branch_commits(repo, number), reviewed)
             if reviewed and fix_candidates(nodes, vendor, head) else {})
    live = [t for t in nodes if not t.get("isOutdated") and t.get("id") not in fixes]
    clean = (codex == "completed" and not blocking_threads(live) if vendor == "Codex"
             else claude_review == "completed" or (bool(fixes) and not claude_blocking_threads(live)))
    settled = settled_threads(nodes, vendor, owner, clean)
    settled += tuple(tid for tid in fixes if tid not in settled)
    counted = [t for t in nodes if t.get("id") not in settled]
    states = check_states(runs)
    failed = any(states.get(n) == "fail" for n in REQUIRED_CHECKS)
    records = _items(repo, f"pulls/{number}/files?per_page=100") if auto_merge else []
    modified = modified_tests(records)
    reviews = [r.get("body") or "" for r in _items(repo, f"pulls/{number}/reviews?per_page=100")
               if (r.get("user") or {}).get("login") in CODEX and r.get("commit_id") == head] if (
        auto_merge and builder == "claude") else [c["body"] for c in by[(NOTICE_AUTHOR,)]
                                                  if f'"head": "{head}"' in (c.get("body") or "")]
    asks = tuple(sorted(c["created_at"] for c in comments if c["body"].strip() == "@codex review" and c["created_at"] >= when))
    pull = Pull(
        number=number, build=entry.id, head=head, state=status.get("state"),
        ticks=int(status.get("ticks") or 0), ticks_allowed=_allowed(entry),
        checks=states,
        codex=codex,
        blocking=blocking_threads(counted),
        asked_since_head=bool(asks), asks=asks,
        notices=notices_in([c["body"] for c in by[(NOTICE_AUTHOR,)]]),
        size=entry.size or "",
        codex_comments=codex_comments_on(inline, head),
        files=changed_files(repo, number) if auto_merge else None,
        reason=status.get("halt_reason") or "",
        options=options, halt_level=halt_level(options, getattr(entry, "touches", ())),
        director_answers=marks, alerted_at=alerted_at, handoff=handoff_of(comments, head),
        answers=answers, head_date=when, url=pr.get("html_url", ""),
        builder=builder,
        claude_blocking=claude_blocking_threads(counted) if builder != "claude" else 0,
        # Settled Claude findings settle the review too, so the runner (which reads this marker) and
        # the plan agree: no fix-review round on accepted code (Codex P2 on #217).
        claude_review=("completed" if builder != "claude" and settled and claude_review.startswith("blocking=")
                       and not claude_blocking_threads(counted) else claude_review),
        claude_comments=sum(1 for c in inline if (c.get("user") or {}).get("login") in BOT_LOGINS
                            and c.get("original_commit_id") == head),
        settled=settled, fixed_by=tuple(fixes.items()), minor=minor_findings(nodes),
        flaky=flaky_checks(repo, runs) if failed else (),
        modified_tests=modified,
        easier=(codex_easier(reviews, [c["body"] for c in by[CODEX]], head) if vendor == "Codex"
                else levels.easier_to_pass("\n".join(reviews))),
    )
    letter, _ = answer_of(pull, owner, director)
    if letter is None and f"extra-tick:{head}" in pull.notices:
        letter = "a"  # B04A: the script's own answer to a ticks halt
    if letter and pull.state == "halted":
        number_, state_ = spec_pull(repo, entry.id, letter, head)
        pull = dataclasses.replace(pull, spec_pr=number_, spec_pr_state=state_)
    return pull


def synced_from(repo_dir: Path | None, head: str) -> tuple[str, ...]:
    """B04I: ``head``'s earlier heads, newest first, for as long as each step was only a merge of v2-build: git's own
    merge of the two parents, with nothing different but the CHANGELOG both had written to. Unreadable: none."""
    out: list[str] = []
    while repo_dir is not None and len(out) < 20:
        ids = facts_mod._git(repo_dir, "rev-list", "--parents", "-n", "1", head).split()
        if len(ids) != 3:
            break
        _, mine, base = ids
        on_base = subprocess.run(["git", "-C", str(repo_dir), "merge-base", "--is-ancestor", base, "origin/v2-build"],
                                 capture_output=True, check=False).returncode == 0
        made = subprocess.run(["git", "-C", str(repo_dir), "merge-tree", "--write-tree", "--no-messages", mine, base],
                              capture_output=True, text=True, check=False)
        if not on_base or made.returncode not in (0, 1) or not made.stdout:
            break
        diff = subprocess.run(["git", "-C", str(repo_dir), "diff", "--name-only", made.stdout.split()[0], head],
                              capture_output=True, text=True, check=False)
        if diff.returncode != 0 or set(diff.stdout.split("\n")) - {"", "docs/v2/CHANGELOG.md"}:
            break
        out.append(mine)
        head = mine
    return tuple(out)


def _in_flight(ladder, loop, waiting) -> list[tuple[str, str]]:
    """B04I: next_action's Claude builds in flight, (build, status): the one in progress before a finished one, then
    the ladder's order. More than one is a state next_action refuses; the loop goes on with the first."""
    found = [(e.id, loop.build(e.id).state or "building") for e in ladder
             if not e.gate and e.builder == "claude" and not e.needs_the_founder and e.id not in waiting
             and not next_action._is_done(e, loop) and all(next_action._is_done_id(n, ladder, loop) for n in e.needs)
             and next_action._in_flight(e, loop)]
    return sorted(found, key=lambda x: x[1] in REVIEW_READY)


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


def file_at(repo_dir: Path, rev: str, path: str) -> str | None:
    if not rev:  # "git show :path" would read the index
        return None
    done = subprocess.run(["git", "-C", str(repo_dir), "show", f"{rev}:{path}"], capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else None


def founders_in(repo_dir: Path, files, head: str) -> tuple[str, ...]:
    """B04H: what in these changed files is the founder's: every path on the list, and part of two files."""
    out = [f"{x}: {f}" for f in files if (x := levels.letter_of(f))]
    part = [f for f in files if f in levels.PARTLY]
    base = facts_mod._git(repo_dir, "merge-base", "origin/v2-build", head) if part else ""
    for f in part:
        out += levels.founder_parts(f, file_at(repo_dir, base, f), file_at(repo_dir, head, f))
    return tuple(out)


def review_of(comments: list[dict], head: str) -> tuple[dict | None, str]:
    """B04H: (the director's review of ``head``, when it was posted). A comment with two markers is no answer."""
    for c in reversed(comments):
        found = REVIEW_MARK.findall(c.get("body") or "") if (c.get("user") or {}).get("login") == NOTICE_AUTHOR else []
        if any(h == head for *_, h in found):
            keys = dict(zip(("verdict", "letter", "easier"), found[0][:3], strict=True))
            return (keys if len(found) == 1 else dict(UNREADABLE)), c.get("created_at") or ""
    return None, ""


def text_pulls(repo: str, repo_dir: Path, open_pulls: list[dict], owners: str | None) -> tuple[TextPull, ...]:
    """B04H: the open text pull requests of this repository, but for records. B04L: the loop's own drafted specs too,
    marked ``drafted``: the director reviews them as it reviews any text."""
    out = []
    for pr in sorted(open_pulls, key=lambda p: p["number"]):
        ref, head, number = pr["head"].get("ref") or "", pr["head"]["sha"], pr["number"]
        if (not TEXT_REF.fullmatch(ref) or RECORD_REF.fullmatch(ref)
                or (pr["head"].get("repo") or {}).get("full_name") != repo):
            continue
        comments = _items(repo, f"issues/{number}/comments?per_page=100")
        files = changed_files(repo, number)
        review, at = review_of(comments, head)
        bot = [c for c in comments if (c.get("user") or {}).get("login") == NOTICE_AUTHOR]
        told = [c.get("created_at") or "" for c in bot
                if {f"text-founder:{head}", f"text-stale:{head}"} & notices_in([c.get("body") or ""])]
        answer = TEXT_ANSWER.fullmatch(ref)
        out.append(TextPull(
            number=number, head=head, ref=ref, title=pr.get("title") or "", build=answer.group(1).upper() if answer else None,
            draft=bool(pr.get("draft")), labels=tuple(x["name"] for x in pr.get("labels") or ()),
            head_date=json.loads(_gh("api", f"repos/{repo}/commits/{head}"))["commit"]["committer"]["date"],
            checks=check_states(json.loads(_gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))["check_runs"]),
            conflict=conflict_with_base(repo_dir, ref), files=files, mine=founders_in(repo_dir, files or (), head),
            owned=owners is None or any(codeowners.CodeOwners(owners).owners_of(f) for f in files or ()),
            review=review, reviewed_at=at, alerted_at=min([*told, *filter(None, [director_marks(comments, head)[1]])], default=""),
            answers=replies(comments), notices=notices_in([c.get("body") or "" for c in bot]),
            drafted=bool(DRAFT_REF.fullmatch(ref))))
    return tuple(out)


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


def base_state(repo: str) -> tuple[bool, str, bool, bool]:
    """B04A: (v2 passed on v2-build's head, the head, whether any v2 run exists for it,
    whether that run finished red). Any event counts; a run not finished is not green."""
    head = json.loads(_gh("api", f"repos/{repo}/branches/v2-build"))["commit"]["sha"]
    runs = json.loads(_gh("api", f"repos/{repo}/actions/workflows/v2.yml/runs?branch=v2-build&per_page=20"))
    mine = [r for r in runs.get("workflow_runs") or [] if r.get("head_sha") == head]
    if not mine:
        return False, head, False, False
    latest = max(mine, key=lambda r: r.get("id", 0))
    done = latest.get("status") == "completed"
    return done and latest.get("conclusion") == "success", head, True, done and latest.get("conclusion") != "success"


def loop_issue_notices(repo: str) -> frozenset[str]:
    """B04A: the markers already on the open chronos-loop issue (notices that belong to no pull request)."""
    issues = _items(repo, "issues?labels=chronos-loop&state=open&per_page=10")
    if not issues:
        return frozenset()
    number = min(i["number"] for i in issues)
    comments = _items(repo, f"issues/{number}/comments?per_page=100")
    return notices_in([c["body"] for c in comments if c["user"]["login"] == NOTICE_AUTHOR])


def recent_log(repo: str, now: datetime, hours: int = LOG_DAYS * 24) -> list[dict]:
    """The decision log on ``chronos-log`` (this month's file, and last month's when ``hours``
    reaches into it), oldest first. No branch or no file yet: none."""
    months = {f"{now:%Y-%m}", f"{now - timedelta(hours=hours):%Y-%m}"}
    out = []
    for month in sorted(months):
        done = subprocess.run(("gh", "api", "-H", "Accept: application/vnd.github.raw+json",
                               f"repos/{repo}/contents/log/{month}.jsonl?ref={levels.LOG_BRANCH}"),
                              capture_output=True, text=True, check=False)
        if done.returncode != 0:
            if "404" in done.stderr or "Not Found" in done.stderr:
                continue
            raise ChainError(f"the decision log can't be read: {done.stderr.strip()[:200]}")
        for line in done.stdout.splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def runner_alerts(repo: str, now: datetime, hours: int = 48) -> tuple[dict, ...]:
    """B04A: the Codex runner's alerts from the decision log, younger than ``hours``."""
    return _alerts_in(recent_log(repo, now, hours), now, hours)


def _alerts_in(log: list[dict], now: datetime, hours: int = 48) -> tuple[dict, ...]:
    def fresh(at: str) -> bool:
        return bool(at) and now.timestamp() - datetime.fromisoformat(at).timestamp() < hours * 3600
    return tuple(e for e in log if e.get("action") == "alert" and e.get("actor") == "runner"
                 and fresh(e.get("at") or ""))


def gather(ladder, repo_dir: Path, repo: str, owner: str, ignore_run: str = "", auto_merge: bool = False,
           for_runner: bool = False, director: bool = False) -> Facts:
    """Every fact ``plan`` needs. ``for_runner`` (B04A): only the open pull requests, which is
    all the Codex runner reads; no records, no next_action for Claude, no v2-build state, no
    notices or alerts. It keeps a busy runner run within the API budget."""
    if halt_from_timelines(repo, owner):
        return Facts(halt_open=True, agent_build_active=False, pulls=())
    active = False if for_runner else _runs_active(repo, "v2-agent-build.yml", ignore_run)
    open_pulls = _items(repo, "pulls?state=open&base=v2-build&per_page=100")
    now = datetime.now(UTC)
    merged = () if for_runner else merged_unrecorded(repo, repo_dir, open_pulls, now, read_status=live_status)
    record_active = any(m.status == "needs_review" for m in merged) and _runs_active(repo, "v2-record-merge.yml")
    pulls = []
    for pr in sorted(open_pulls, key=lambda p: p["number"]):
        ref = pr["head"]["ref"]
        entry = next((e for e in ladder if not e.gate and ladder.branch_for(e.id) == ref), None)
        if (pr["head"].get("repo") or {}).get("full_name") != repo or entry is None:
            continue
        hand = entry.who == "founder"
        if hand and (for_runner or pr.get("draft") or any(x["name"] == "hold" for x in pr.get("labels") or ())):
            continue
        if hand or entry.who == "loop":
            try:
                p = _pull(repo, pr, entry, auto_merge, owner, director)
            except (ChainError, ValueError):
                if hand:  # a branch pushed by hand may hold no status yet: it stops nothing
                    continue
                raise
            pulls.append(dataclasses.replace(
                p, conflict=conflict_with_base(repo_dir, ref), hand=hand,
                synced=synced_from(repo_dir, p.head) if p.builder == "claude" and p.state in REVIEW_READY else ()))
    nxt: dict = {}
    flight: tuple[tuple[str, str], ...] = ()
    who = Facts(halt_open=False, agent_build_active=False, pulls=(), owner=owner, now=now, director=director)
    if for_runner:
        return dataclasses.replace(who, pulls=tuple(pulls))
    since = f"{now - timedelta(days=CODEX_LIMIT_DAYS):%Y-%m-%dT%H:%M:%SZ}"
    refusals, refused_at = codex_limit(_items(repo, f"issues/comments?since={since}&per_page=100"))
    who = dataclasses.replace(who, codex_refusals=refusals, codex_refused_at=refused_at)  # B04I: parked() reads them
    waiting = frozenset(p.build for p in pulls if not p.hand and parked(p, who))  # B04A: waiting only on a person, or (B04I) Codex's limit
    own = [p for p in pulls if p.builder == "claude" and not p.hand and p.build not in waiting]  # B05L: Claude's start
    if not own or any(p.state not in REVIEW_READY for p in own):  # B04I: a halted one too: its clear needs the lane
        loop = facts_mod.gather(ladder, repo_dir, repo, owner)
        by_director = mark_directors_clears(loop, repo_dir)
        # B04I: merged, and its record not on v2-build yet: not in flight, and not done for what needs it.
        recording = frozenset(b for b, x in loop.builds.items() if x.pr == "merged" and not x.done and x.state in (*REVIEW_READY, "merged"))
        flight = _in_flight(ladder, loop, waiting | recording)
        # One finished build alone holds the lane through its pull request, or, if that was closed, not at all.
        flight = tuple(flight) if len(flight) > 1 or any(state not in REVIEW_READY for _, state in flight) else ()
        beside = waiting | recording | {b for b, _ in flight[1:]}
        nxt = whose_clear(next_action.decide(ladder, loop, datetime.now(UTC), parked=beside).as_dict(), by_director)
        if nxt.get("id") in recording:
            nxt["reason"] = f"{nxt['id']} is merged; its record hasn't landed on v2-build yet"
    owners = Path(repo_dir) / ".github/CODEOWNERS"
    owners = owners.read_text() if owners.is_file() else None
    texts = auto_merge and director  # B04H: then the director reads every text; else a halt's answer waits as before
    green, base_head, base_run, base_red = base_state(repo)
    log = recent_log(repo, now)
    failed = failed_runs(repo, now, log)
    until = max((u for u in (vendor_until(log, "claude"), *(r["until"] for r in failed)) if u),
                key=datetime.fromisoformat, default=None)
    return Facts(halt_open=False, agent_build_active=active, pulls=tuple(pulls),
                 next_kind=nxt.get("kind"), next_id=nxt.get("id"), next_reason=nxt.get("reason", ""),
                 auto_merge=auto_merge, codeowners=owners,
                 merged=merged, record_run_active=record_active, now=now,
                 base_green=green, base_head=base_head, base_run=base_run, base_red=base_red, loop_notices=loop_issue_notices(repo),
                 alerts=_alerts_in(log, now), parked_next=tuple(sorted(waiting)), flight=flight,
                 director=director, specs=() if texts else spec_pulls(repo, open_pulls),
                 texts=text_pulls(repo, repo_dir, open_pulls, owners) if texts else (), claude_until=until, failed_runs=failed,
                 base_rerun=base_transient(repo, base_head, log) if base_red else None,
                 codex_refusals=refusals, codex_refused_at=refused_at)


def vendor_waits(facts: Facts) -> list[dict]:
    """The usage-limit waits to log, once each. B04I: "codex-review" is Codex's GitHub reviews; "codex" is its runner."""
    out = [{"vendor": "claude", "until": r["until"]} for r in facts.failed_runs if r["until"]]
    due = next_ask(facts)
    if due is not None and any(held(p, facts) and p.codex != "completed" and not _spent(p, facts) for p in facts.pulls):
        out.append({"vendor": "codex-review", "until": due.isoformat()})
    return out


def mark_directors_clears(loop, repo_dir: Path) -> set[str]:
    """B04B: facts.py knows only the founder's clear (B05W); mark the builds the director's clear
    set going again too, and name them, so nothing reports the answer as the founder's."""
    found = set()
    for name, build in (loop.builds if loop else {}).items():
        subject = facts_mod._git(repo_dir, "log", "-1", "--format=%s",
                                 f"refs/remotes/origin/claude/{name.lower()}") if build.branch else ""
        if (subject or "").startswith(f"{name}: {review_post.DIRECTORS_CLEAR}"):
            loop.builds[name] = dataclasses.replace(build, cleared=True)
            found.add(name)
    return found


def whose_clear(action: dict, by_director) -> dict:
    """next_action's words for a cleared build, with the director named where it was the director's."""
    if action.get("id") not in by_director:
        return action
    return {**action, "reason": action["reason"].replace("the founder's answer", "the director's answer")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the chain's next step as JSON.")
    parser.add_argument("--ladder", default="docs/v2/build/LADDER.yaml")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--github-repo", default="vedantgautam1/chronos")
    parser.add_argument("--owner", default="vedantgautam1")
    parser.add_argument("--ignore-run", default="", help="this run's id, when run from v2-agent-build")
    parser.add_argument("--auto-merge", default=os.environ.get("AUTO_MERGE", ""),
                        help="the AUTO_MERGE repository variable; only exactly 'on' turns the switch on")
    parser.add_argument("--director", default=os.environ.get("DIRECTOR", ""),
                        help="the DIRECTOR repository variable (B04B); only exactly 'on' turns the director on")
    parser.add_argument("--plan", action="store_true", help="print every ready step (B04A), not just the first")
    args = parser.parse_args(argv)

    ladder = ladder_mod.load(args.ladder, spec_root=Path(args.ladder).parent)
    facts = dataclasses.replace(
        gather(ladder, Path(args.repo), args.github_repo, args.owner, args.ignore_run,
               switch_on(args.auto_merge), director=switch_on(args.director)),
        owner=args.owner)
    for p in facts.pulls:  # B05M: every ignored /answer is logged, never acted on
        for line in answer_of(p, args.owner)[1]:
            print(line, file=sys.stderr)
    steps = plan(facts)
    if args.plan:  # B04A: every ready step, for v2-loop to carry out in order
        print(json.dumps({"steps": [s.as_dict() for s in steps], "none": decide(facts).reason if not steps else "",
                          "answers": founder_answers(facts),
                          "waits": vendor_waits(facts)},
                         indent=2))
        return 0
    print(json.dumps(decide(facts).as_dict(), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

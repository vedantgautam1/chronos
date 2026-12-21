"""Bring a build branch up to date with v2-build before a round (B05K).

v2-agent-build runs this, a plain step and not Claude, after its gate and
before the Build step, copied out of the v2-build checkout and run isolated
(``python3 -I``). ``sync`` answers one of four states:

* ``new``      no ``claude/<id>`` on origin yet: nothing to do;
* ``current``  the branch already contains v2-build's head; it is checked out;
* ``merged``   one merge commit of v2-build into the local branch. A conflict
               only in ``docs/v2/CHANGELOG.md`` is resolved by keeping both
               sides, v2-build's lines first. The commit is **not pushed**: it
               goes out with the builder's first push, under the builder's own
               lock. A push with the workflow's token starts no check, so a
               head pushed here could be one no check ever runs on;
* ``halted``   any other conflict: the merge is aborted and the status file
               says ``halted``, in plain words, pushed under the lock (a halted
               status needs no checks).

A lock held by another live session stops everything (``BranchOpsError``).
``ticks`` is never changed.

B05M adds two writes v2-loop makes, both pushed under the lock with the
builder trailer: ``clear`` (the founder answered: the status goes back to
``building``, the answer recorded first in ``halt_options``) and
``halt_ticks`` (the build ran out of ticks: ``halted``, with two plain options).

B05U adds ``commit-msg <file>``, which v2-agent-build installs as the session's
git ``commit-msg`` hook (``core.hooksPath``). It keeps a ``Chronos-Role`` line the
session wrote in the commit's final trailer block (``fix_role_trailer``). On
#146, halt commit 791b041 had the role and a ``Co-Authored-By`` line as two
paragraphs. Git reads only the last paragraph as trailers, so the roles guard
found no role. The hook never adds a role and never blocks a commit.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # lock.py, beside this file

from lock import LOOP_IDENTITY, GitPushRefs, Lock, LockError, ref_for

BASE = "v2-build"
CHANGELOG = "docs/v2/CHANGELOG.md"
TRAILER = "Chronos-Role: builder"
SPEC_CHANGE = "Spec change: "
TICK_OPTIONS = (
    "Spec change: give this build one more tick.",
    "Spec change: give this build two more ticks.",
)
CONFLICT_OPTION = (
    "I resolve the conflict on the branch myself; the next round brings it up to "
    "date again and the build carries on."
)


ROLE_KEY = "Chronos-Role:"
TRAILER_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*: \S")


def fix_role_trailer(message: str) -> str:
    """Join the trailer paragraphs at the end of ``message`` into one, when a
    ``Chronos-Role:`` line is among them but not in the last (B05U).

    A trailer paragraph is one whose every line looks like ``Key: value``; the
    first paragraph (the subject) never counts. Git's ``#`` comment lines are
    set aside and put back after the trailers. In every other case the message
    comes back unchanged, byte for byte. A role is moved, never added.
    """
    lines = message.split("\n")
    cut = len(lines)
    while cut and (lines[cut - 1].startswith("#") or lines[cut - 1] == ""):
        cut -= 1
    body, tail = lines[:cut], lines[cut:]
    paragraphs: list[list[str]] = []
    for line in body:
        if line.strip() == "":
            if paragraphs and paragraphs[-1]:
                paragraphs.append([])
        elif paragraphs:
            paragraphs[-1].append(line)
        else:
            paragraphs.append([line])
    paragraphs = [p for p in paragraphs if p]
    start = len(paragraphs)
    while start > 1 and all(TRAILER_LINE.match(ln) for ln in paragraphs[start - 1]):
        start -= 1
    run = paragraphs[start:]
    if len(run) < 2 or any(ln.startswith(ROLE_KEY) for ln in run[-1]):
        return message
    if not any(ln.startswith(ROLE_KEY) for p in run for ln in p):
        return message
    kept = ["\n".join(p) for p in paragraphs[:start]]
    joined = "\n".join(ln for p in run for ln in p)
    comments = [ln for ln in tail if ln.startswith("#")]
    out = "\n\n".join([*kept, joined]) + "\n"
    return out + ("\n" + "\n".join(comments) + "\n" if comments else "")


def commit_msg(path: Path) -> None:
    """The ``commit-msg`` hook: rewrite the message file through ``fix_role_trailer``."""
    text = path.read_text()
    fixed = fix_role_trailer(text)
    if fixed != text:
        path.write_text(fixed)


class BranchOpsError(RuntimeError):
    """Nothing was changed: the run must stop."""


def lettered(options) -> list[str]:
    """The options the founder chooses from: ``halt_options`` without ``RECORD`` entries."""
    return [str(o) for o in options or () if not str(o).startswith("RECORD")]


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    run = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True,
        env={**os.environ, **LOOP_IDENTITY}, check=False,
    )
    if check and run.returncode != 0:
        raise BranchOpsError(f"git {' '.join(args)} failed: {(run.stderr or run.stdout).strip()}")
    return run


def resolve_changelog(text: str) -> str:
    """Each conflict block becomes v2-build's lines, then the branch's."""
    out: list[str] = []
    ours: list[str] = []
    theirs: list[str] = []
    part = None  # None, "ours", "base", "theirs"
    for line in text.splitlines(keepends=True):
        if line.startswith("<<<<<<< ") and part is None:
            part, ours, theirs = "ours", [], []
        elif line.startswith("||||||| ") and part == "ours":
            part = "base"
        elif line.rstrip("\n") == "=======" and part in ("ours", "base"):
            part = "theirs"
        elif line.startswith(">>>>>>> ") and part == "theirs":
            out += theirs + ours
            part = None
        elif part == "ours":
            ours.append(line)
        elif part == "theirs":
            theirs.append(line)
        elif part is None:
            out.append(line)
    if part is not None:
        raise BranchOpsError(f"{CHANGELOG} has a conflict block that does not close")
    return "".join(out)


def _lock(repo: Path, build: str, session: str, remote: str) -> Lock:
    return Lock(refs=GitPushRefs(repo, remote=remote), build_id=build, session=session)


def _held_elsewhere(lock: Lock) -> bool:
    try:
        return lock.refs.read(lock.ref) is not None and not lock.is_stale()
    except LockError as exc:
        raise BranchOpsError(f"the lock can't be read ({exc}): nothing runs") from exc


def _status_path(repo: Path, build: str) -> Path:
    return repo / f"docs/v2/build/status/{build}.json"


def _commit_status(repo: Path, build: str, status: dict, subject: str) -> None:
    path = _status_path(repo, build)
    path.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n")
    _git(repo, "add", str(path))
    _git(repo, "commit", "-q", "-m", f"{subject}\n\n{TRAILER}")


def _push_under_lock(repo: Path, build: str, branch: str, session: str, remote: str, action: str) -> None:
    lock = _lock(repo, build, session, remote)
    try:
        if not (lock.acquire(action) or lock.take_over(action)):
            raise BranchOpsError("the lock is held: nothing runs")
        if not lock.still_mine():
            raise BranchOpsError("the lock moved before the push: nothing pushed")
        _git(repo, "push", "-q", remote, f"HEAD:refs/heads/{branch}")
    except LockError as exc:
        raise BranchOpsError(f"the status could not be pushed under the lock: {exc}") from exc
    finally:
        if lock.mine is not None and lock.still_mine():
            lock.release()


def _history(status: dict) -> list[str]:
    return [str(o) for o in status.get("halt_options") or [] if str(o).startswith("RECORD")]


def _halt(repo: Path, build: str, branch: str, others: int, session: str, remote: str) -> None:
    status = json.loads(_status_path(repo, build).read_text())
    status["state"] = "halted"
    status["halt_reason"] = (
        "This build's branch can't take in the latest v2-build: both changed the same "
        f"lines in {others} file(s) besides the changelog. How should it go on?"
    )
    status["halt_options"] = [CONFLICT_OPTION, *_history(status)]
    _commit_status(repo, build, status, f"{build}: halted before the round: v2-build conflicts with the branch")
    _push_under_lock(repo, build, branch, session, remote, "sync")


def _at_head(repo: Path, build: str, head: str) -> tuple[str, dict]:
    """Check out ``claude/<build>`` at origin's tip, which must be ``head``; its status."""
    branch = f"claude/{build.lower()}"
    _git(repo, "fetch", "-q", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    tip = _git(repo, "rev-parse", f"origin/{branch}").stdout.strip()
    if tip != head:
        raise BranchOpsError(f"{branch} moved: its tip is {tip[:7]}, not {head[:7]}. Nothing written")
    _git(repo, "checkout", "-q", "-B", branch, tip)
    return branch, json.loads(_status_path(repo, build).read_text())


def clear(repo: Path, build: str, *, head: str, letter: str, session: str,
          push_remote: str = "origin", spec_pr: int | None = None) -> None:
    """The founder answered ``letter``: back to ``building``, the answer recorded first."""
    repo = Path(repo)
    branch, status = _at_head(repo, build, head)
    if status.get("state") != "halted":
        raise BranchOpsError(f"{build} is not halted (state {status.get('state')!r}). Nothing written")
    choices = lettered(status.get("halt_options"))
    index = ord(letter) - ord("a")
    if not (len(letter) == 1 and 0 <= index < len(choices)):
        raise BranchOpsError(f"{build} has no option ({letter}). Nothing written")
    when = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    amended = f"; spec amended by #{spec_pr}." if spec_pr else ""
    record = (f"RECORD of the halt and the founder's answer, {when}: option ({letter}), "
              f"{choices[index]}{amended} The halt's reason was: {status.get('halt_reason')}")
    status.update(state="building", halt_reason=None,
                  halt_options=[record, *[str(o) for o in status.get("halt_options") or []]])
    _commit_status(repo, build, status, f"{build}: halt cleared on the founder's answer ({letter}); status building")
    _push_under_lock(repo, build, branch, session, push_remote, "clear")


def halt_ticks(repo: Path, build: str, *, head: str, why: str, ticks_allowed: int, session: str,
               push_remote: str = "origin") -> None:
    """The build used all its ticks: ``halted``, with the two plain tick options."""
    repo = Path(repo)
    branch, status = _at_head(repo, build, head)
    status.update(
        state="halted",
        halt_reason=(f"This build used all {ticks_allowed} of its ticks without finishing ({why}). "
                     "Should it get more?"),
        halt_options=[*TICK_OPTIONS, *_history(status)],
    )
    _commit_status(repo, build, status, f"{build}: halted, all {ticks_allowed} ticks used")
    _push_under_lock(repo, build, branch, session, push_remote, "halt")


def sync(repo: Path, build: str, mode: str, *, session: str, push_remote: str = "origin") -> str:
    """Bring ``claude/<build>`` up to date with v2-build; answer the state."""
    repo = Path(repo)
    branch = f"claude/{build.lower()}"
    if _held_elsewhere(_lock(repo, build, session, push_remote)):
        raise BranchOpsError(f"{ref_for(build)}: the lock is held by a live session: nothing runs")
    _git(repo, "fetch", "-q", "origin", f"+refs/heads/{BASE}:refs/remotes/origin/{BASE}")
    if not _git(repo, "ls-remote", "--heads", "origin", branch).stdout.strip():
        return "new"
    _git(repo, "fetch", "-q", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    _git(repo, "checkout", "-q", "-B", branch, f"origin/{branch}")
    if _git(repo, "merge-base", "--is-ancestor", f"origin/{BASE}", "HEAD", check=False).returncode == 0:
        return "current"
    base_sha = _git(repo, "rev-parse", f"origin/{BASE}").stdout.strip()
    _git(repo, "-c", "merge.conflictStyle=merge", "merge", "-q", "--no-ff", "--no-commit",
         f"origin/{BASE}", check=False)
    conflicted = [p for p in _git(repo, "diff", "--name-only", "--diff-filter=U").stdout.split() if p]
    others = [p for p in conflicted if p != CHANGELOG]
    if others:
        _git(repo, "merge", "--abort")
        _halt(repo, build, branch, len(others), session, push_remote)
        return "halted"
    if CHANGELOG in conflicted:
        path = repo / CHANGELOG
        path.write_text(resolve_changelog(path.read_text()))
        _git(repo, "add", CHANGELOG)
    _git(repo, "commit", "-q", "-m",
         f"Merge {BASE} ({base_sha[:7]}) into {branch} before the {mode} round\n\n{TRAILER}")
    return "merged"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["commit-msg"]:  # B05U: the hook. Never blocks a commit.
        try:
            commit_msg(Path(argv[1]))
        except (IndexError, OSError, UnicodeDecodeError) as exc:
            print(f"commit-msg: left the message as it was ({exc})", file=sys.stderr)
        return 0
    parser = argparse.ArgumentParser(description="Bring a build branch up to date with v2-build.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "clear", "halt"):
        s = sub.add_parser(name)
        s.add_argument("--repo", default=".")
        s.add_argument("--build", required=True)
        s.add_argument("--session", required=True)
        s.add_argument("--push-remote", default="origin")
        if name == "sync":
            s.add_argument("--mode", required=True)
        else:
            s.add_argument("--head", required=True)
        if name == "clear":
            s.add_argument("--letter", required=True)
            s.add_argument("--spec-pr", type=int, default=None)
        if name == "halt":
            s.add_argument("--why", required=True)
            s.add_argument("--ticks-allowed", type=int, required=True)
    args = parser.parse_args(argv)
    common = {"session": args.session, "push_remote": args.push_remote}
    try:
        if args.command == "sync":
            state = sync(Path(args.repo), args.build, args.mode, **common)
        elif args.command == "clear":
            clear(Path(args.repo), args.build, head=args.head, letter=args.letter,
                  spec_pr=args.spec_pr, **common)
            state = "cleared"
        else:
            halt_ticks(Path(args.repo), args.build, head=args.head, why=args.why,
                       ticks_allowed=args.ticks_allowed, **common)
            state = "halted"
    except BranchOpsError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    print(state)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

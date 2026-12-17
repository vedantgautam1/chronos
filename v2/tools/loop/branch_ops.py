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
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # lock.py, beside this file

from lock import LOOP_IDENTITY, GitPushRefs, Lock, LockError, ref_for

BASE = "v2-build"
CHANGELOG = "docs/v2/CHANGELOG.md"
TRAILER = "Chronos-Role: builder"
CONFLICT_OPTION = (
    "I resolve the conflict on the branch myself; the next round brings it up to "
    "date again and the build carries on."
)


class BranchOpsError(RuntimeError):
    """Nothing was changed: the run must stop."""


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


def _halt(repo: Path, build: str, branch: str, others: int, session: str, remote: str) -> None:
    path = repo / f"docs/v2/build/status/{build}.json"
    status = json.loads(path.read_text())
    status["state"] = "halted"
    status["halt_reason"] = (
        "This build's branch can't take in the latest v2-build: both changed the same "
        f"lines in {others} file(s) besides the changelog. How should it go on?"
    )
    history = [o for o in status.get("halt_options") or [] if str(o).startswith("RECORD")]
    status["halt_options"] = [CONFLICT_OPTION, *history]
    path.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n")
    _git(repo, "add", str(path))
    _git(repo, "commit", "-q", "-m",
         f"{build}: halted before the round: v2-build conflicts with the branch\n\n{TRAILER}")
    lock = _lock(repo, build, session, remote)
    try:
        if not (lock.acquire("sync") or lock.take_over("sync")):
            raise BranchOpsError("the lock is held: nothing runs")
        if not lock.still_mine():
            raise BranchOpsError("the lock moved before the push: nothing pushed")
        _git(repo, "push", "-q", remote, f"HEAD:refs/heads/{branch}")
    except LockError as exc:
        raise BranchOpsError(f"the halt could not be pushed under the lock: {exc}") from exc
    finally:
        if lock.mine is not None and lock.still_mine():
            lock.release()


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
    parser = argparse.ArgumentParser(description="Bring a build branch up to date with v2-build.")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("sync")
    s.add_argument("--repo", default=".")
    s.add_argument("--build", required=True)
    s.add_argument("--mode", required=True)
    s.add_argument("--session", required=True)
    s.add_argument("--push-remote", default="origin")
    args = parser.parse_args(argv)
    try:
        state = sync(Path(args.repo), args.build, args.mode, session=args.session,
                     push_remote=args.push_remote)
    except BranchOpsError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    print(state)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

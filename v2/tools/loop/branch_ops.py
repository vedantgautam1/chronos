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

B05W: a halt's options are of three kinds, told apart by their first words:
``Spec change: `` (amend-spec writes it; the halt clears once it merges),
``Review: `` (the work is done as it stands; the halt clears and the next round
only sets ``needs_review``), or neither (the halt clears and the build carries
on). ``halt_option_problems`` refuses an option that starts with its own letter,
or whose words need a prefix it lacks. ``halt_ticks`` checks its own options, and
``check-halt <status file>`` checks a halt a session wrote.

B04I adds ``import-order``, run before a review-only round's session. Such a round may
change only the status and the report, so B50's halted twice over the order of imports in
two test files. If that is all lint finds, in files the branch may change, the script puts
them in order in one commit and prints it: the round is then held to what comes after it.
"""

from __future__ import annotations

import argparse
import ast
import itertools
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
RUFF = ("uv", "run", "-q", "--frozen", "ruff")  # the locked ruff, from v2/
SPEC_CHANGE = "Spec change: "
REVIEW = "Review: "  # B05W
TICK_OPTIONS = (  # B05W: a tick is granted as extra_ticks on the ladder row; ticks stays the size's
    "Spec change: give this build one more tick (extra_ticks: 1 on its ladder row).",
    "Spec change: give this build two more ticks (extra_ticks: 2 on its ladder row).",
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


LETTER_LABEL = re.compile(r"^\s*(?:\([A-Za-z]\)|[A-Za-z][.)])\s")
SPEC_WORDS = re.compile(
    r"\b(?:specs?|specification|amend\w*|ladder|blueprint|touches|may_modify_tests|ticks?|re-?si[sz](?:e|es|ed|ing))\b",
    re.IGNORECASE)
REVIEW_WORDS = re.compile(r"\b(?:to|for) review\b", re.IGNORECASE)


def halt_option_problems(options) -> list[str]:
    """B05W: one line per non-RECORD option that is malformed, naming its letter; empty if none."""
    problems = []
    for index, option in enumerate(lettered(options)):
        found = []
        text = option.strip()
        if not text:
            found.append("is empty")
        if LETTER_LABEL.match(option):
            found.append("starts with its own letter label; the loop letters the options itself")
        if not option.startswith(SPEC_CHANGE):
            words = sorted({w.lower() for w in SPEC_WORDS.findall(option)})
            if words:
                found.append(f"mentions a spec change ({', '.join(words)}) but doesn't start with "
                             f"{SPEC_CHANGE!r}")
            if REVIEW_WORDS.search(option) and not option.startswith(REVIEW):
                found.append(f"says it goes to review but doesn't start with {REVIEW!r}")
        if found:
            problems.append(f"({chr(ord('a') + index)}) {text[:60]!r} {'; '.join(found)}")
    return problems


SYNC_MERGE = re.compile(rf"^Merge {BASE} \([0-9a-f]{{7}}\) into claude/\S+ before the \S+ round$")
REVIEW_RECORD = re.compile(r"^RECORD of the halt and the founder's answer, \d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC: option \(([a-z])\), Review: ")


def review_resume(repo: Path, build: str, ref: str = "HEAD") -> str | None:
    """B05W (Codex P1 on #171): the letter of a ``Review:`` answer this round must act on, or None.

    True when the newest commit at ``ref`` that isn't the pre-round sync's own merge
    is the loop's clear, and the status's first entry records a ``Review:`` option.
    The sync merge is skipped, so the signal is the same before and after it."""
    log = _git(Path(repo), "log", "--first-parent", "-n", "20", "--format=%s", ref, check=False).stdout
    subject = next((s for s in log.splitlines() if not SYNC_MERGE.match(s)), "")
    if not subject.startswith(f"{build}: halt cleared on the founder's answer ("):
        return None
    shown = _git(Path(repo), "show", f"{ref}:docs/v2/build/status/{build}.json", check=False)
    try:
        options = json.loads(shown.stdout).get("halt_options") or [] if shown.returncode == 0 else []
    except ValueError:
        return None
    found = REVIEW_RECORD.match(str(options[0])) if options else None
    return found.group(1) if found else None


def review_round_problems(repo: Path, build: str, before: str, after: str) -> list[str]:
    """B05W: files a review-only round changed beyond the status and the report.

    Only the round's own commits count (``--first-parent --no-merges``): the sync
    merge, and the v2-build commits behind it, bring files that are not the round's."""
    allowed = {f"docs/v2/build/status/{build}.json", f"docs/v2/build/reports/{build}.md"}
    names = _git(Path(repo), "log", "--first-parent", "--no-merges", "--name-only", "--format=", f"{before}..{after}").stdout
    return sorted({n for n in names.splitlines() if n and n not in allowed})


def apart_from_import_order(source: str) -> str:
    """B04I: the parsed code with each run of imports replaced by the sorted names it imports: equal
    for two files that differ only in the order, grouping or layout of imports that stand together."""
    def names(stmt: ast.Import | ast.ImportFrom) -> list[tuple]:
        return [(getattr(stmt, "level", 0), getattr(stmt, "module", None) or "", isinstance(stmt, ast.Import), a.name, a.asname or "")
                for a in stmt.names]

    tree = ast.parse(source)
    for node in ast.walk(tree):
        for field, stmts in list(ast.iter_fields(node)):
            if not isinstance(stmts, list) or not any(isinstance(s, ast.Import | ast.ImportFrom) for s in stmts):
                continue
            out: list[ast.stmt] = []
            for imports, group in itertools.groupby(stmts, key=lambda s: isinstance(s, ast.Import | ast.ImportFrom)):
                run = list(group)
                out += [ast.Expr(ast.Constant(repr(sorted(n for s in run for n in names(s)))))] if imports else run
            setattr(node, field, out)
    return ast.dump(tree)


def _may_change(repo: Path, build: str, names: set[str]) -> bool:
    """B04I: each file is one this branch added, or changed; an earlier test only if v2-build's spec lists it."""
    changed = dict(line.split("\t", 1)[::-1] for line in
                   _git(repo, "diff", "--name-status", "--no-renames", f"origin/{BASE}...HEAD").stdout.splitlines())
    specs = _git(repo, "ls-tree", "--name-only", f"origin/{BASE}", "docs/v2/build/specs/").stdout.splitlines()
    spec = next((s for s in specs if s.startswith(f"docs/v2/build/specs/{build}-")), None)
    text = _git(repo, "show", f"origin/{BASE}:{spec}").stdout if spec else ""
    found = re.search(r"^may_modify_tests:(.*(?:\n[ \t]+.*|\n-.*)*)", text, re.MULTILINE)
    listed = set(re.findall(r"[^\s\[\],'\"]+", re.sub(r"(?m)(?:^|\s)#.*$", "", found.group(1)))) if found else set()
    return all(changed.get(n) == "A" or (changed.get(n) == "M" and (not n.startswith("v2/tests/") or n in listed)) for n in names)


def import_order(repo: Path, build: str, ruff: tuple[str, ...] = RUFF) -> str | None:
    """B04I: the commit that put the branch's imports in order, or None: nothing to do, or something
    this script may not decide, and then nothing is changed and the round goes on as before."""
    repo = Path(repo).resolve()

    def lint(*args: str) -> list[dict]:
        run = subprocess.run([*ruff, "check", "--output-format", "json", *args], cwd=repo / "v2",
                             capture_output=True, text=True, check=False)
        return json.loads(run.stdout)

    files: list[str] = []
    try:
        found = lint(".")
        if not found or {f["code"] for f in found} != {"I001"}:
            return None
        names = {str(Path(f["filename"]).resolve().relative_to(repo)) for f in found}
        if _git(repo, "status", "--porcelain", "--", *names).stdout or not _may_change(repo, build, names):
            return None
        files = sorted(names)
        before = {n: apart_from_import_order((repo / n).read_text()) for n in files}
        lint("--select", "I001", "--fix", *(str(repo / n) for n in files))
        if lint(".") or any(apart_from_import_order((repo / n).read_text()) != before[n] for n in files):
            return None
        _git(repo, "commit", "-qm", f"{build}: import order only, by script\n\n{TRAILER}", "--", *files)
        files = []
        return _git(repo, "rev-parse", "HEAD").stdout.strip()
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        print(f"import-order: left as it was ({type(exc).__name__})", file=sys.stderr)
        return None
    finally:
        if files:
            _git(repo, "checkout", "HEAD", "--", *files)


def check_halt(path: Path) -> list[str]:
    """B05W: the problems with a status file's halt; none unless it says ``halted``."""
    status = json.loads(Path(path).read_text())
    if status.get("state") != "halted":
        return []
    return halt_option_problems(status.get("halt_options"))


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
          push_remote: str = "origin", spec_pr: int | None = None, review: bool = False) -> None:
    """The founder answered ``letter``: back to ``building``, the answer recorded first.

    B05W: for a ``Review:`` answer the RECORD, which names the option, is the signal
    the next round reads; ``review=True`` only checks that the option is one."""
    repo = Path(repo)
    branch, status = _at_head(repo, build, head)
    if status.get("state") != "halted":
        raise BranchOpsError(f"{build} is not halted (state {status.get('state')!r}). Nothing written")
    choices = lettered(status.get("halt_options"))
    index = ord(letter) - ord("a")
    if not (len(letter) == 1 and 0 <= index < len(choices)):
        raise BranchOpsError(f"{build} has no option ({letter}). Nothing written")
    if review and not choices[index].startswith(REVIEW):
        raise BranchOpsError(f"{build}'s option ({letter}) doesn't start with {REVIEW!r}. Nothing written")
    when = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    amended = f"; spec amended by #{spec_pr}." if spec_pr else ""
    record = (f"RECORD of the halt and the founder's answer, {when}: option ({letter}), "
              f"{choices[index]}{amended} The halt's reason was: {status.get('halt_reason')}")
    status.update(state="building", halt_reason=None,
                  halt_options=[record, *[str(o) for o in status.get("halt_options") or []]])
    _commit_status(repo, build, status, f"{build}: halt cleared on the founder's answer ({letter}); status building")
    _push_under_lock(repo, build, branch, session, push_remote, "clear")


def halt_ticks(repo: Path, build: str, *, head: str, why: str, ticks_allowed: int, session: str,
               push_remote: str = "origin", options=TICK_OPTIONS) -> None:
    """The build used all its ticks: ``halted``, with the two plain tick options."""
    problems = halt_option_problems(options)  # B05W: the writer checks its own options
    if problems:
        raise BranchOpsError("the halt's options are malformed, nothing written: " + " | ".join(problems))
    repo = Path(repo)
    branch, status = _at_head(repo, build, head)
    status.update(
        state="halted",
        halt_reason=(f"This build used all {ticks_allowed} of its ticks without finishing ({why}). "
                     "Should it get more?"),
        halt_options=[*options, *_history(status)],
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
    if argv[:1] == ["check-halt"]:  # B05W: a halt a session wrote, before it is pushed
        if len(argv) != 2:
            print("usage: branch_ops.py check-halt <status file>", file=sys.stderr)
            return 2
        try:
            problems = check_halt(Path(argv[1]))
        except (OSError, ValueError) as exc:
            print(f"::error::check-halt: can't read {argv[1]}: {exc}", file=sys.stderr)
            return 1
        for problem in problems:
            print(f"::error::halt option {problem}")
        return 1 if problems else 0
    if argv[:1] in (["review-resume"], ["review-round"]):  # B05W, Codex P1 on #171
        p = argparse.ArgumentParser(prog=f"branch_ops.py {argv[0]}")
        p.add_argument("--repo", default=".")
        p.add_argument("--build", required=True)
        if argv[0] == "review-round":
            p.add_argument("--before", required=True)
            p.add_argument("--after", default="HEAD")
        a = p.parse_args(argv[1:])
        if argv[0] == "review-resume":
            print(review_resume(Path(a.repo), a.build) or "")
            return 0
        extra = review_round_problems(Path(a.repo), a.build, a.before, a.after)
        for name in extra:
            print(f"::error::a review-only round changed {name}; it may change only the status and the report")
        return 1 if extra else 0
    if argv[:1] == ["import-order"]:  # B04I
        p = argparse.ArgumentParser(prog="branch_ops.py import-order")
        p.add_argument("--repo", default=".")
        p.add_argument("--build", required=True)
        a = p.parse_args(argv[1:])
        print(import_order(Path(a.repo), a.build) or "")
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

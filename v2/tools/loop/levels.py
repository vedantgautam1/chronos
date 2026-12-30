"""The level script (B04A, V2-D57): what a path can prove, and the decision log.

V2-D57, as the founder narrowed it on 24 Dec: **level 3 is a short list**, and only it
goes to the founder: (3a) no workable option; (3b) real money or access; (3c) making it
easier to pass, or opening sealed data; (3d) replacing the broker, the trading engine or
a market; (3e) the director's own rules, code, workflows and permissions; (3f) gates and
``main``. Everything else is level 1 (the loop carries it out, no AI) or level 2 (the
director decides it and puts it on the gate list, B04B).

This script decides only **what a path can prove**. There is no word list: the founder
tested one and it missed B18's halt and flagged B10's and B11's "limit of 400 lines".
The hard path rules live in ``level3.yaml`` beside this file, each with its reason; the
director (B04B) and the review question cover the rest.

* ``level_of(item)``: 3 if a changed path matches a hard rule, the base is ``main``, the
  kind is unknown, or a required review question said yes, unsure or nothing; 1 for a
  level 1 kind; otherwise 2. Pure: no I/O but reading the list file.
* **A halt's level comes from the decision**, not the build: the paths of what an option
  would change (a spec change: that spec's ``touches``; a clear or a ``Review:``: none).
* ``easier_to_pass(review_text)``: the line ``Easier to pass: no|yes|unsure``.
* ``effective_level(...)``: a director may raise or lower the script's level with a
  logged reason, but never below 3 where a hard rule matched or the review question said
  yes or unsure, and never below the script's level without a reason.
* ``log(entry)``: one JSON line appended to ``log/<YYYY-MM>.jsonl`` on the branch
  ``chronos-log`` (created on first use, never merged anywhere).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import yaml

LIST_FILE = Path(__file__).resolve().parent / "level3.yaml"
LOG_BRANCH = "chronos-log"
FOUNDERS = {"a": "it is about money, accounts, keys or live trading", "b": "it could open sealed data",  # V2-D69
            "c": "it could make a test, a cost or a pass mark easier",
            "d": "it changes the director's own rules, the checks, the workflows or who can merge", "e": "it is about a gate or main"}
LADDER, BLUEPRINT = "docs/v2/build/LADDER.yaml", "docs/v2/build/BLUEPRINT.md"
PARTLY = (LADDER, BLUEPRINT)           # B04H: only what founder_parts finds in them is the founder's
KINDS = ("pull", "halt", "finding", "spec")
EASIER = re.compile(r"^\W*easier\s+to\s+pass\s*:\s*(no|yes|unsure)\b", re.IGNORECASE | re.MULTILINE)
PUSH_TRIES = 4


class LevelError(RuntimeError):
    """The list file can't be read, or the log can't be written. Never treated as level 1."""


@dataclass(frozen=True)
class Level:
    n: int
    reasons: tuple[str, ...] = field(default_factory=tuple)
    hard: bool = False                 # a hard path rule matched: never below 3


def _glob(pattern: str) -> re.Pattern:
    """``**`` crosses folders, ``*`` and ``?`` don't (as in the spec's touches)."""
    parts = re.split(r"(\*\*|\*|\?)", pattern)
    table = {"**": ".*", "*": "[^/]*", "?": "[^/]"}
    return re.compile("".join(table.get(p, re.escape(p)) for p in parts))


@lru_cache(maxsize=4)
def rules(path: str | Path = LIST_FILE) -> tuple[tuple[tuple[str, str, str], ...], frozenset[str]]:
    """(hard path rules as (pattern, reason, why), level 1 kinds), from the list file."""
    try:
        raw = yaml.safe_load(Path(path).read_text())
        hard = tuple((str(r["path"]), str(r["reason"]), str(r.get("why", ""))) for r in raw["hard_paths"])
        ones = frozenset(str(k) for k in raw.get("kinds_level1") or ())
    except (OSError, KeyError, TypeError, yaml.YAMLError) as exc:
        raise LevelError(f"{path} can't be read as the level 3 list: {exc}") from exc
    if not hard:
        raise LevelError(f"{path} lists no hard path rule")
    return hard, ones


def hard_matches(paths, list_file: str | Path = LIST_FILE) -> tuple[str, ...]:
    """One reason line per changed path that a hard rule matches."""
    hard, _ = rules(str(list_file))
    out = []
    for p in paths or ():
        for pattern, reason, why in hard:
            if _glob(pattern).fullmatch(p):
                out.append(f"{reason}: {p} ({why})")
                break
    return tuple(out)


def letter_of(path: str, list_file: str | Path = LIST_FILE) -> str | None:
    """B04H: the founder's letter, a to e, for a path on the list; None: it isn't on it."""
    rules(str(list_file))
    for rule in yaml.safe_load(Path(list_file).read_text())["hard_paths"]:
        if _glob(rule["path"]).fullmatch(path):
            return str(rule.get("letter") or "d")
    return None


def _ladder(text: str) -> tuple[str, dict, dict[str, dict]]:
    """(the text above the rows, every setting, the rows by id), through ladder.py's own checks."""
    import ladder  # here, not above: v2-loop runs this file alone to write the log

    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "LADDER.yaml").write_text(text)
        ladder.load(Path(tmp) / "LADDER.yaml")
    raw = yaml.safe_load(text)
    return text[:text.index("\nladder:")], {k: v for k, v in raw.items() if k != "ladder"}, {str(r["id"]): r for r in raw["ladder"]}


def _gates(rows: dict[str, dict], entry: str) -> set[str]:
    """Every gate a build waits for, directly or through another build."""
    found, queue = set(), [str(n) for n in rows[entry].get("needs") or ()]
    while queue:
        need = queue.pop()
        if rows[need].get("gate"):
            found.add(need)
        queue += [str(n) for n in rows[need].get("needs") or ()]
    return found


def _ladder_parts(old: str, new: str) -> list[str]:
    (head, settings, was), (head2, settings2, now) = _ladder(old), _ladder(new)
    out = ["d: the ladder's settings changed"] if (head, settings) != (head2, settings2) else []
    out += [f"e: gate {i}'s row changed" for i in sorted(was.keys() | now.keys())
            if any(r.get("gate") for r in (was.get(i, {}), now.get(i, {}))) and was.get(i) != now.get(i)]
    for i in (i for i in was if i in now and not was[i].get("gate") and not now[i].get("gate")):
        if (was[i].get("who"), now[i].get("who")) == ("founder", "loop"):
            out.append(f"d: {i} is no longer built by hand")
        if lost := sorted(_gates(was, i) - _gates(now, i)):
            out.append(f"e: {i} no longer waits for {', '.join(lost)}")
    return out


def _blueprint_rest(text: str) -> str:
    """The blueprint without the build rows of Part 5's tables."""
    part = re.search(r"^## Part 5 .*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if not part:
        raise ValueError("no Part 5")
    return text[:part.start()] + re.sub(r"^\| B\d+[A-Z]* \|.*\n", "", part.group(0), flags=re.MULTILINE) + text[part.end():]


def founder_parts(path: str, old: str | None, new: str | None) -> tuple[str, ...]:
    """B04H: what in a change to the ladder or the blueprint is the founder's, each as "<letter>: <what>".
    A file that can't be read is theirs. Every other path: the list decides, not this."""
    if path not in PARTLY:
        return ()
    try:
        if not old or not new:
            raise ValueError("nothing to compare")
        if path == LADDER:
            return tuple(_ladder_parts(old, new))
        return () if _blueprint_rest(old) == _blueprint_rest(new) else ("d: the blueprint changed outside its build rows",)
    except (ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError) as exc:
        return (f"d: {path.rsplit('/', 1)[-1]} can't be read ({type(exc).__name__})",)


def easier_to_pass(review_text: str | None) -> str | None:
    """``no`` | ``yes`` | ``unsure`` from the review's ``Easier to pass:`` line, or None.

    The last such line counts (a review may quote the question before answering it)."""
    found = EASIER.findall(review_text or "")
    return found[-1].lower() if found else None


def level_of(item: dict, list_file: str | Path = LIST_FILE) -> Level:
    """The script's level for an item: ``kind`` (pull, halt, finding, spec, or a level 1
    kind such as ``record``), ``paths`` (what it changes; for a halt, what the chosen
    option would change), ``base``, ``severity`` (a finding's), ``record`` (a record pull
    request), ``needs_review_question`` and ``review`` (the other vendor's review text)."""
    _, ones = rules(str(list_file))
    kind = item.get("kind")
    reasons: list[str] = []
    hard = hard_matches(item.get("paths") or (), list_file)
    if hard:
        reasons += hard
    if item.get("base") == "main":
        reasons.append("3f: the pull request's base is main")
    if kind not in KINDS and kind not in ones:
        reasons.append(f"unknown kind {kind!r}: a kind the script can't judge goes to the founder")
    if item.get("needs_review_question") or kind == "spec":
        answer = easier_to_pass(item.get("review"))
        if answer != "no":
            reasons.append(f"3c: the review question said {answer or 'nothing'} (yes, unsure or missing go to the founder)")
    if reasons:
        return Level(3, tuple(reasons), hard=bool(hard))
    if kind in ones:
        return Level(1, (f"a level 1 kind ({kind})",))
    if kind == "pull" and item.get("record"):
        return Level(1, ("a record pull request",))
    if kind == "finding" and str(item.get("severity", "")).upper() in ("P2", "P3"):
        return Level(1, (f"a {str(item['severity']).upper()} finding: logged, never holds a pull request",))
    return Level(2, ("no hard rule matched: the director decides it and puts it on the gate list",))


def effective_level(script_level: int, director_level: int | None, reason: str = "", hard: bool = False,
                    easier: str | None = None) -> int:
    """The level acted on. Raising is always allowed; lowering needs a reason, and never
    goes below 3 where a hard rule matched or the review question said yes or unsure."""
    floor = 3 if hard or easier in ("yes", "unsure") else 1
    if director_level is None:
        return max(script_level, floor)
    if director_level >= script_level:
        return max(director_level, floor)
    if not (reason or "").strip():
        return max(script_level, floor)
    return max(director_level, floor)


# ------------------------------------------------------------------- the log


def _git(repo: Path, *args: str, env: dict | None = None, stdin: str | None = None,
         check: bool = True) -> subprocess.CompletedProcess:
    done = subprocess.run(["git", "-C", str(repo), "-c", "core.hooksPath=/dev/null", *args],
                          capture_output=True, text=True, input=stdin, check=False,
                          env={**os.environ, **(env or {})})
    if check and done.returncode != 0:
        raise LevelError(f"git {' '.join(args[:2])} failed: {(done.stderr or done.stdout).strip()[:300]}")
    return done


def log_path(at: datetime) -> str:
    return f"log/{at.astimezone(UTC):%Y-%m}.jsonl"


def log(entry: dict, *, repo: str | Path = ".", remote: str = "origin", now: datetime | None = None) -> str:
    """Append ``entry`` (time added) as one JSON line to the month's file on ``chronos-log``
    and push it; returns the commit. Built with git's plumbing, so no working tree or
    branch of the caller's checkout changes. A push refused because someone else wrote
    first is retried on top of theirs; nothing is ever force-pushed."""
    repo = Path(repo)
    now = now or datetime.now(UTC)
    line = json.dumps({"at": now.astimezone(UTC).isoformat(), **entry}, sort_keys=True, ensure_ascii=False)
    path = log_path(now)
    ident = {"GIT_AUTHOR_NAME": "chronos-loop", "GIT_AUTHOR_EMAIL": "chronos-loop@chronos.invalid",
             "GIT_COMMITTER_NAME": "chronos-loop", "GIT_COMMITTER_EMAIL": "chronos-loop@chronos.invalid"}
    for _ in range(PUSH_TRIES):
        got = _git(repo, "fetch", "-q", remote, f"+refs/heads/{LOG_BRANCH}:refs/chronos/{LOG_BRANCH}", check=False)
        parent = _git(repo, "rev-parse", "-q", "--verify", f"refs/chronos/{LOG_BRANCH}", check=False).stdout.strip()
        if got.returncode != 0:
            parent = ""  # no such branch yet: created on first use
        old = _git(repo, "show", f"{parent}:{path}", check=False).stdout if parent else ""
        text = (old if not old or old.endswith("\n") else old + "\n") + line + "\n"
        blob = _git(repo, "hash-object", "-w", "--stdin", stdin=text).stdout.strip()
        with tempfile.TemporaryDirectory() as tmp:
            index = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
            if parent:
                _git(repo, "read-tree", parent, env=index)
            _git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=index)
            tree = _git(repo, "write-tree", env=index).stdout.strip()
        args = ["commit-tree", tree, "-m", f"log: {entry.get('action', 'entry')} {entry.get('item', '')}".strip()]
        if parent:
            args[2:2] = ["-p", parent]
        commit = _git(repo, *args, env=ident).stdout.strip()
        pushed = _git(repo, "push", "-q", remote, f"{commit}:refs/heads/{LOG_BRANCH}", check=False)
        if pushed.returncode == 0:
            return commit
    raise LevelError(f"the decision log couldn't be pushed to {LOG_BRANCH} after {PUSH_TRIES} tries")


def read_log(*, repo: str | Path = ".", remote: str = "origin", month: str | None = None) -> list[dict]:
    """Every entry of one month's file (default: this month), oldest first; [] if none."""
    repo = Path(repo)
    month = month or f"{datetime.now(UTC):%Y-%m}"
    if _git(repo, "fetch", "-q", remote, f"+refs/heads/{LOG_BRANCH}:refs/chronos/{LOG_BRANCH}",
            check=False).returncode != 0:
        return []
    shown = _git(repo, "show", f"refs/chronos/{LOG_BRANCH}:log/{month}.jsonl", check=False)
    return [json.loads(x) for x in shown.stdout.splitlines() if x.strip()] if shown.returncode == 0 else []


def main(argv: list[str] | None = None) -> int:
    """``levels.py log --json '<entry>'``: what v2-loop calls after each step it carries out."""
    import argparse

    parser = argparse.ArgumentParser(description="The level script's decision log.")
    parser.add_argument("command", choices=["log"])
    parser.add_argument("--json", required=True)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--remote", default="origin")
    args = parser.parse_args(argv)
    print(log(json.loads(args.json), repo=args.repo, remote=args.remote))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

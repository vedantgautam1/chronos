"""A stale merge record, written again on v2-build's tip (B04J).

v2-record-merge writes a build's record on that build's merge commit. If
another merge lands first, the record's branch lacks it, the checks fail, and
the record used to wait for the founder (#255, 30 Dec). This writes the same
record again on the tip, as a commit whose parents are the old record and the
tip, so the push is a fast-forward and needs no force.

    python3 -I record_refresh.py BUILD BASE RECORD TIP MODE VALUE

``BASE`` is the v2-build commit the record already holds (the merge commit, or
the tip of the last rebuild); ``RECORD`` the record's commit; ``TIP`` v2-build
now; ``MODE`` ``record`` (status needs_review -> merged and the Merged cell
filled) or ``fill`` (the cell only, status already merged); ``VALUE`` the cell's
time. It prints one line:

* ``same``: v2-build hasn't moved, so a failed check is a real failure;
* ``recorded``: the tip already holds the record, so there is nothing to merge;
* ``rebuilt <sha>``: the new record commit, created in the repository, not pushed.

Anything else (the tip's status in another state, a cell holding something else,
no single row) prints why on stderr and exits 1: the record is left for the founder.
Pure git plumbing: the working tree and the index are never touched.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

LEDGER = "docs/v2/build/LEDGER.md"
REAL = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?:\s*[^\w\s|]+)?")
BOT = {
    "GIT_AUTHOR_NAME": "github-actions[bot]",
    "GIT_AUTHOR_EMAIL": "41898282+github-actions[bot]@users.noreply.github.com",
    "GIT_COMMITTER_NAME": "github-actions[bot]",
    "GIT_COMMITTER_EMAIL": "41898282+github-actions[bot]@users.noreply.github.com",
}


class Refused(Exception):
    """The tip can't take this record: left for the founder."""


def git(*args: str, data: str | None = None, env: dict | None = None) -> str:
    done = subprocess.run(["git", *args], input=data, capture_output=True, text=True, check=False,
                          env={**os.environ, **(env or {})})
    if done.returncode != 0:
        raise Refused(f"git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout


def _row(lines: list[str], build: str) -> int:
    rows = [i for i, ln in enumerate(lines) if re.match(rf"^\|\s*{re.escape(build)}\s*\|", ln)]
    if len(rows) != 1:
        raise Refused(f"LEDGER.md at the tip has {len(rows)} rows for {build}, not one")
    return rows[0]


def plan(build: str, mode: str, value: str, status_text: str, ledger_text: str) -> tuple[str, str] | None:
    """The tip's status and LEDGER.md with the record applied, or None if the tip
    already holds it. Raises ``Refused`` for a tip in any other state."""
    status = json.loads(status_text)
    lines = ledger_text.split("\n")
    i = _row(lines, build)
    cells = lines[i].split("|")
    cell, state = cells[-2].strip(), status.get("state")
    if state == "merged" and REAL.fullmatch(cell):
        return None
    if mode == "record":
        if state != "needs_review" or cell:
            raise Refused(f"at the tip, status/{build}.json reads {state!r} and the Merged cell {cell!r}: "
                          "not 'needs_review' and empty")
        status["state"] = "merged"
        status_text = json.dumps(status, indent=2) + "\n"
    elif state != "merged":
        raise Refused(f"at the tip, status/{build}.json reads {state!r}, not 'merged', for a fill")
    cells[-2] = f" {value} "
    lines[i] = "|".join(cells)
    return status_text, "\n".join(lines)


def rebuild(build: str, base: str, record: str, tip: str, mode: str, value: str) -> str:
    if tip == base:
        return "same"
    status_path = f"docs/v2/build/status/{build}.json"
    planned = plan(build, mode, value, git("show", f"{tip}:{status_path}"), git("show", f"{tip}:{LEDGER}"))
    if planned is None:
        return "recorded"
    status_text, ledger_text = planned
    with tempfile.TemporaryDirectory() as tmp:
        index = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git("read-tree", tip, env=index)
        for path, text in ((status_path, status_text), (LEDGER, ledger_text)):
            blob = git("hash-object", "-w", "--stdin", data=text).strip()
            git("update-index", "--cacheinfo", f"100644,{blob},{path}", env=index)
        tree = git("write-tree", env=index).strip()
    message = (f"doc: record {build}'s merge, rebuilt on v2-build's tip {tip[:7]}\n\n"
               f"The same record, written again because v2-build moved; recorded by v2-record-merge (B04J).\n")
    sha = git("commit-tree", tree, "-p", record, "-p", tip, data=message, env=BOT).strip()
    return f"rebuilt {sha}"


def main(argv: list[str]) -> int:
    if len(argv) != 6 or argv[4] not in ("record", "fill"):
        print("usage: record_refresh.py BUILD BASE RECORD TIP record|fill VALUE", file=sys.stderr)
        return 2
    try:
        print(rebuild(*argv))
    except (Refused, ValueError, KeyError) as e:
        print(f"Not rebuilt: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

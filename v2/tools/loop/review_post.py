"""Post the Claude review of a Codex-built pull request (B05P) -- a plain step, not Claude.

The reviewer (claude-code-action, with no GitHub tool) writes its findings to a
file: ``{"head": <sha>, "findings": [{"severity", "path", "line", "title",
"body"}], "mutation": {"broke", "caught_by"}}``. This script checks the file, then posts:

- one pull request review (event COMMENT) at the head, with one inline comment
  per finding whose line is in the diff, each starting ``**[P1] <title>**``;
- a file-level comment, with the same start, for a finding whose line isn't;
- a summary comment carrying ``<!-- chronos-claude-review:v1 {"head": <sha>,
  "blocking": <n>} -->``, where n counts the P0 and P1 findings, plus one when
  the mutation the reviewer made on purpose was caught by no test; then a
  file-level ``**[P1] A mutation no test caught**`` comment is posted too.

B05R (Codex P2 on #143): the mutation is reported in the summary, never as a
finding. Every finding becomes a comment, and ``merge_blocker`` refuses
auto-merge on any comment, so a mandatory "what I broke" finding blocked every
Codex-built pull request.

B04B: on a spec change, or a build that modifies an existing test, the file also has
``"easier": "no" | "yes" | "unsure"`` (does this make it easier to pass?). Any other value
refuses the review; the answer is the summary's line ``Easier to pass: <answer>``, which
chain.py's merge rule reads.

Everything is posted with this workflow's own token, so it is authored by
github-actions[bot], the only author chain.py believes. A file that fails any
check -- another head, a head that moved, a severity outside P0-P3, a path
outside the diff, an empty title or body -- posts nothing, and the run fails.

It is copied out of v2-build's checkout before the pull request's head is
checked out, and run isolated (python -I): the code under review never runs it.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SEVERITIES = ("P0", "P1", "P2", "P3")
BLOCKING = ("P0", "P1")
EASIER = ("no", "yes", "unsure")
DIRECTORS_CLEAR = "halt cleared on the director's answer"  # B04B: what director.clear writes, never "the founder's"
DIRECTORS_RECORD = "RECORD of the halt and the director's answer (not the founder's, V2-D57)"
ANSWER_RECORD = re.compile(  # what branch_ops.clear and director.clear write first in halt_options
    r"RECORD of the halt and the (founder|director)'s answer.*? UTC: option \(([a-z])\), (.*?)"
    r"(?:; spec amended by #(\d+)\.)? The halt's reason was: ", re.DOTALL)
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
SHA = re.compile(r"[0-9a-f]{40}")


class ReviewError(ValueError):
    """The reviewer's file can't be posted as it is."""


def _gh(*args: str, input: str | None = None) -> str:
    done = subprocess.run(("gh", *args), input=input, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ReviewError(f"gh {' '.join(args[:3])} failed: {done.stderr.strip()[:300]}")
    return done.stdout


def directors_resume(repo: str | Path, build: str, ref: str = "HEAD") -> str | None:
    """B04B: ``branch_ops.review_resume`` for the director's answer: the letter of a ``Review:``
    option it chose, when its clear is the newest commit but the sync's own merge; else None."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import branch_ops

    log = branch_ops._git(Path(repo), "log", "--first-parent", "-n", "20", "--format=%s", ref, check=False).stdout
    subject = next((s for s in log.splitlines() if not branch_ops.SYNC_MERGE.match(s)), "")
    shown = branch_ops._git(Path(repo), "show", f"{ref}:docs/v2/build/status/{build}.json", check=False)
    if not subject.startswith(f"{build}: {DIRECTORS_CLEAR} (") or shown.returncode != 0:
        return None
    try:
        record = str((json.loads(shown.stdout).get("halt_options") or [""])[0])
    except ValueError:
        return None
    found = re.match(re.escape(DIRECTORS_RECORD) + r", [^:]+:\d{2} UTC: option \(([a-z])\), Review: ", record)
    return found.group(1) if found else None


def halt_answer(status: object) -> str:
    """B04B: one line telling the builder which option its halt was answered with, in the option's words, and who
    chose it; "" when the status's first entry is no such record, or is a ``Review:`` answer, which nobody builds on."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import branch_ops

    options = status.get("halt_options") if isinstance(status, dict) else None
    found = ANSWER_RECORD.match(str(options[0])) if isinstance(options, list) and options else None
    if not found or found.group(3).startswith(branch_ops.REVIEW):
        return ""
    by, letter, option, spec_pr = found.groups()
    who = f"the {by}"
    if by == "founder" and option == branch_ops.TICK_OPTIONS[0]:  # branch_ops.clear records the script's one tick as his
        who = "the founder or the loop's script"
    amended = f" The spec already has that change (#{spec_pr})." if spec_pr else ""
    return (f"This build halted and was answered: option ({letter}), chosen by {who}: \"{' '.join(option.split())}\"{amended} "
            "Do what that option says, within the rules and the spec, and don't halt on the same question again.")


def right_lines(patch: str) -> set[int]:
    """The new-side line numbers a review comment may sit on: added and context lines."""
    lines: set[int] = set()
    line = 0
    for row in (patch or "").splitlines():
        hunk = HUNK.match(row)
        if hunk:
            line = int(hunk.group(1))
        elif row.startswith(("+", " ")):
            lines.add(line)
            line += 1
    return lines


def validate(data: object, head: str, pr_head: str, files: dict[str, set[int]]) -> list[dict]:
    """The findings, checked; else ReviewError naming the first fault."""
    if not isinstance(data, dict):
        raise ReviewError("the file is not a JSON object")
    if data.get("head") != head:
        raise ReviewError(f"the file reviews head {data.get('head')!r}, not this run's head {head}")
    if pr_head != head:
        raise ReviewError(f"the pull request's head moved to {pr_head} since the review began")
    if "easier" in data and data["easier"] not in EASIER:
        raise ReviewError(f"easier is {data['easier']!r}, not one of {', '.join(EASIER)}")
    findings = data.get("findings")
    if not isinstance(findings, list):
        raise ReviewError("the file has no findings list")
    for i, f in enumerate(findings, 1):
        if not isinstance(f, dict):
            raise ReviewError(f"finding {i} is not an object")
        if f.get("severity") not in SEVERITIES:
            raise ReviewError(f"finding {i} has severity {f.get('severity')!r}, not one of {', '.join(SEVERITIES)}")
        if f.get("path") not in files:
            raise ReviewError(f"finding {i}'s path {f.get('path')!r} is not in the diff")
        for key in ("title", "body"):
            if not isinstance(f.get(key), str) or not f[key].strip():
                raise ReviewError(f"finding {i} has no {key}")
        line = f.get("line")
        if line is not None and (not isinstance(line, int) or isinstance(line, bool) or line < 1):
            raise ReviewError(f"finding {i}'s line {line!r} is not a positive number")
    return findings


def mutation_of(data: dict) -> dict:
    """B05R: the reviewer's mutation, checked; else ReviewError."""
    m = data.get("mutation")
    if not isinstance(m, dict) or not isinstance(m.get("broke"), str) or not m["broke"].strip():
        raise ReviewError("the file has no mutation: what was broken on purpose, and which test caught it")
    caught = m.get("caught_by")
    if caught is not None and not isinstance(caught, str):
        raise ReviewError("the mutation's caught_by is neither a test id nor null")
    return {"broke": m["broke"].strip(), "caught_by": (caught or "").strip() or None}


def uncaught_comment(mutation: dict, files: dict[str, set[int]], head: str) -> dict:
    """B05R (Codex P2 on #150): the P1 thread for a mutation no test caught. The chain blocks
    on unresolved bot [P0]/[P1] threads, not on the marker, so the poster opens it itself."""
    return {"commit_id": head, "path": next(iter(files)), "subject_type": "file",
            "body": f"**[P1] A mutation no test caught**\n\nBroke on purpose: {mutation['broke']}. "
                    "No test went red. Add the test that catches it."}


def _text(f: dict) -> str:
    return f"**[{f['severity']}] {f['title'].strip()}**\n\n{f['body'].strip()}"


def plan(findings: list[dict], files: dict[str, set[int]], head: str) -> tuple[dict, list[dict]]:
    """(the review, the file-level comments)."""
    inline, loose = [], []
    for f in findings:
        if f.get("line") in files[f["path"]]:
            inline.append({"path": f["path"], "line": f["line"], "side": "RIGHT", "body": _text(f)})
        else:
            loose.append({"commit_id": head, "path": f["path"], "subject_type": "file",
                          "body": _text(f) + (f"\n\n(line {f['line']}, outside the diff)" if f.get("line") else "")})
    n = len(findings)
    review = {"commit_id": head, "event": "COMMENT", "comments": inline,
              "body": f"Claude review of {head[:7]}: {n} finding(s)." if n else
                      f"Claude review of {head[:7]}: no findings."}
    return review, loose


def summary(findings: list[dict], head: str, model: str, size: str, mutation: dict | None = None,
            easier: str | None = None) -> str:
    blocking = sum(1 for f in findings if f["severity"] in BLOCKING)
    counts = ", ".join(f"{sum(1 for f in findings if f['severity'] == s)} {s}" for s in SEVERITIES)
    line = ""
    if mutation is not None:
        line = f"\n\nBroke on purpose: {mutation['broke']}. Caught by: {mutation['caught_by'] or 'no test'}."
        if not mutation["caught_by"]:
            blocking += 1
            line += " That counts as blocking."
    if easier is not None:
        line += f"\n\nEasier to pass: {easier}"
    marker = json.dumps({"head": head, "blocking": blocking})
    return (f"Claude review ({model}, for a size {size} build) of {head[:7]}: {counts}. "
            f"{blocking} blocking.{line}\n\n<!-- chronos-claude-review:v1 {marker} -->")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["directors-resume"]:
        print(directors_resume(".", argv[1]) or "")
        return 0
    if argv[:1] == ["halt-answer"]:
        try:
            status = json.loads(Path(f"docs/v2/build/status/{argv[1]}.json").read_text())
        except (OSError, ValueError):
            status = None
        print(halt_answer(status))
        return 0
    parser = argparse.ArgumentParser(description="Post the Claude review of a Codex-built pull request.")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--head", required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--tier", required=True, help="the reviewer's model")
    parser.add_argument("--size", required=True)
    args = parser.parse_args(argv)
    base = f"repos/{args.repo}"
    try:
        if not SHA.fullmatch(args.head):
            raise ReviewError(f"--head {args.head!r} is not a commit sha")
        try:
            with open(args.file) as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise ReviewError(f"the reviewer's file can't be read: {exc}") from exc
        pr_head = json.loads(_gh("api", f"{base}/pulls/{args.pr}"))["head"]["sha"]
        rows = [json.loads(x) for x in _gh("api", "--paginate", f"{base}/pulls/{args.pr}/files",
                                           "--jq", ".[]").splitlines() if x.strip()]
        files = {r["filename"]: right_lines(r.get("patch", "")) for r in rows}
        findings = validate(data, args.head, pr_head, files)
        mutation = mutation_of(data)
        review, loose = plan(findings, files, args.head)
        if not mutation["caught_by"]:
            loose.append(uncaught_comment(mutation, files, args.head))
    except ReviewError as exc:
        print(f"Nothing posted: {exc}", file=sys.stderr)
        return 1
    _gh("api", "-X", "POST", f"{base}/pulls/{args.pr}/reviews", "--input", "-", input=json.dumps(review))
    for comment in loose:
        _gh("api", "-X", "POST", f"{base}/pulls/{args.pr}/comments", "--input", "-", input=json.dumps(comment))
    _gh("api", "-X", "POST", f"{base}/issues/{args.pr}/comments", "--input", "-",
        input=json.dumps({"body": summary(findings, args.head, args.tier, args.size, mutation,
                                               data.get("easier"))}))
    print(f"Posted the Claude review of {args.head[:7]} on #{args.pr}: {len(findings)} finding(s).")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

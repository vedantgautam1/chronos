"""B04L: a fix names the finding it fixes (``Fixes-finding: <thread id>``), so a fixed P0/P1 no longer halts a
finished build when GitHub doesn't call it outdated.

#243, 30 Dec: Codex reviewed B43's head 3d73759 and found nothing, yet the loop halted B43 with "4 open Codex
P0/P1 finding(s)". All four were fixed (72f5a42, adc0a43); two of them on lines that didn't move, so GitHub
never called them outdated, and those two kept the other two open as well.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "v2" / "tools" / "loop"))

import chain
import codex_runner as cr

ROOT = Path(__file__).resolve().parents[4]
BUILT, FIX1, FIX2, HEAD = "1" * 40, "72f5a42" + "0" * 33, "adc0a43" + "0" * 33, "3d73759" + "0" * 33
RUN, GRID = "v2/src/chronos2/screen/run.py", "v2/src/chronos2/screen/grid.py"
CODEX_LOGIN, BOT = "chatgpt-codex-connector", "github-actions"


def thread(tid: str, path: str = RUN, on: str | None = BUILT, outdated: bool = False, by: str = "codex") -> dict:
    body = "**<sub><sub>![P1 Badge](https://x)</sub></sub> A finding" if by == "codex" else "**[P1]** A finding"
    first = {"author": {"login": CODEX_LOGIN if by == "codex" else BOT}, "body": body}
    if on is not None:
        first["originalCommit"] = {"oid": on}
    return {"id": tid, "isResolved": False, "isOutdated": outdated, "path": path, "line": 10, "comments": {"nodes": [first]}}


def commit(sha: str, files: tuple[str, ...], *fixes: str) -> dict:
    lines = "".join(f"Fixes-finding: {f}\n" for f in fixes)
    return {"sha": sha, "files": files, "message": f"B43 review round 1\n\n{lines}Chronos-Role: builder\n"}


B43_THREADS = [thread("T1", outdated=True), thread("T2", outdated=True), thread("T3"), thread("T4", GRID)]
B43_COMMITS = [commit(BUILT, (RUN, GRID)), commit(FIX1, (RUN,), "T1", "T2", "T3"), commit(FIX2, (GRID,), "T4"),
               commit(HEAD, ("docs/v2/build/reports/B43.md",))]


def review_state(head: str, status: str = "completed") -> str:
    return f'<!-- codex-review-state:v1 {json.dumps({"code_review": {"commit_sha": head, "status": status}})} -->\nNo major issues.'


def pull(monkeypatch, threads, commits, *, codex_on: str = HEAD, codex_status: str = "completed", builder: str = "claude",
         claude_review: bool = False) -> chain.Pull:
    """chain._pull for one pull request at HEAD, every GitHub read answered from these threads and commits."""
    by_sha = {c["sha"]: c for c in commits}
    comments = [{"user": {"login": f"{CODEX_LOGIN}[bot]"}, "body": review_state(codex_on, codex_status),
                 "created_at": "2026-12-30T01:40:00Z"}]
    if claude_review:
        mark = json.dumps({"head": HEAD, "blocking": 0})
        comments.append({"user": {"login": "github-actions[bot]"}, "created_at": "2026-12-30T01:40:00Z",
                         "body": f"Claude's review.\n\n<!-- chronos-claude-review:v1 {mark} -->"})

    def items(repo, path):
        if path.startswith("issues/"):
            return comments
        if path.endswith("/commits?per_page=100"):
            return [{"sha": c["sha"], "commit": {"message": c["message"]}} for c in commits]
        return []

    def gh(*args):
        path = args[-1]
        if "contents/docs" in path:
            return json.dumps({"state": "needs_review", "ticks": 2})
        if "check-runs" in path:
            return json.dumps({"check_runs": [{"id": i, "name": n, "status": "completed", "conclusion": "success"}
                                              for i, n in enumerate(chain.REQUIRED_CHECKS)]})
        sha = path.rsplit("/", 1)[-1]
        files = [{"filename": f} for f in by_sha.get(sha, {}).get("files", ())]
        return json.dumps({"commit": {"committer": {"date": "2026-12-30T01:30:00Z"}}, "files": files})

    monkeypatch.setattr(chain, "_items", items)
    monkeypatch.setattr(chain, "_gh", gh)
    monkeypatch.setattr(chain, "review_threads", lambda *a: threads)
    row = type("E", (), {"id": "B43", "size": "M", "ticks": 2, "builder": builder, "touches": ()})
    return chain._pull("o/r", {"number": 243, "head": {"sha": HEAD}, "html_url": ""}, row)


# ------------------------------------------------------------------ #243 replayed


def test_b43_replayed_the_four_named_fixes_settle_and_nothing_halts(monkeypatch):
    p = pull(monkeypatch, B43_THREADS, B43_COMMITS)
    assert p.blocking == 0 and sorted(p.settled) == ["T1", "T2", "T3", "T4"]
    step = chain._resolve(p)
    assert step.kind == "RESOLVE" and sorted(step.threads) == ["T1", "T2", "T3", "T4"]
    assert "72f5a42" in step.reason and "adc0a43" in step.reason, "the log line names the commit that fixed each one"


def test_b43_without_the_fixes_finding_lines_is_four_blocking_as_today(monkeypatch):
    bare = [commit(c["sha"], c["files"]) for c in B43_COMMITS]
    p = pull(monkeypatch, B43_THREADS, bare)
    assert p.blocking == 4 and p.settled == ()


# ------------------------------------------------------------------ still blocking, one case each


def one(monkeypatch, t: dict, commits: list[dict], **kw) -> chain.Pull:
    return pull(monkeypatch, [t], commits, **kw)


FIXED = [commit(BUILT, (RUN,)), commit(FIX1, (RUN,), "T1"), commit(HEAD, ("docs/v2/build/reports/B43.md",))]


def test_a_named_fix_settles_one_finding(monkeypatch):
    p = one(monkeypatch, thread("T1"), FIXED)
    assert p.blocking == 0 and p.settled == ("T1",)


def test_a_finding_raised_on_the_head_still_blocks(monkeypatch):
    commits = [commit(BUILT, (RUN,)), commit(HEAD, (RUN,), "T1")]
    assert one(monkeypatch, thread("T1", on=HEAD), commits).blocking == 1


def test_a_finding_named_only_by_a_commit_older_than_it_still_blocks(monkeypatch):
    commits = [commit(FIX1, (RUN,), "T1"), commit(BUILT, (RUN,)), commit(HEAD, ("docs/x.md",))]
    assert one(monkeypatch, thread("T1"), commits).blocking == 1


def test_a_naming_commit_that_does_not_change_the_findings_file_still_blocks(monkeypatch):
    commits = [commit(BUILT, (RUN,)), commit(FIX1, (GRID,), "T1"), commit(HEAD, ("docs/x.md",))]
    assert one(monkeypatch, thread("T1"), commits).blocking == 1


def test_a_finding_named_by_a_commit_not_on_the_branch_still_blocks(monkeypatch):
    """The naming commit isn't in the pull request's commits, so nothing on the branch names it."""
    commits = [commit(BUILT, (RUN,)), commit(HEAD, ("docs/x.md",))]
    assert one(monkeypatch, thread("T1"), commits).blocking == 1
    outside = [commit(BUILT, (RUN,)), commit(HEAD, ("docs/x.md",))]
    assert one(monkeypatch, thread("T1", on="9" * 40), outside + [commit(FIX1, (RUN,), "T1")]).blocking == 1, (
        "raised on a commit that isn't on the branch")


@pytest.mark.parametrize(("codex_on", "status"), [(HEAD, "running"), (FIX1, "completed"), (HEAD, "failed")])
def test_without_codexs_completed_review_of_the_head_it_still_blocks(monkeypatch, codex_on, status):
    assert one(monkeypatch, thread("T1"), FIXED, codex_on=codex_on, codex_status=status).blocking == 1


def test_another_new_p1_open_on_the_head_keeps_every_finding_open(monkeypatch):
    p = pull(monkeypatch, [thread("T1"), thread("T9", GRID, on=HEAD)], FIXED)
    assert p.blocking == 2 and p.settled == ()


def test_a_thread_with_no_original_commit_counts_as_open(monkeypatch):
    assert one(monkeypatch, thread("T1", on=None), FIXED).blocking == 1


def test_codex_saying_nothing_is_never_proof_by_itself(monkeypatch):
    """Not repeated on the head and Codex clean there, but no fix names it: open, as today."""
    unnamed = [commit(BUILT, (RUN,)), commit(FIX1, (RUN,)), commit(HEAD, ("docs/x.md",))]
    assert one(monkeypatch, thread("T1"), unnamed).blocking == 1


def test_the_same_rule_for_claudes_findings_on_codexs_builds(monkeypatch):
    p = one(monkeypatch, thread("T1", by="claude"), FIXED, builder="codex", claude_review=True)
    assert p.claude_blocking == 0 and p.settled == ("T1",)
    unnamed = [commit(c["sha"], c["files"]) for c in FIXED]
    assert one(monkeypatch, thread("T1", by="claude"), unnamed, builder="codex", claude_review=True).claude_blocking == 1


def test_no_candidate_reads_no_commits(monkeypatch):
    """A pull request with no finding to settle costs no more reads than before."""
    seen = []
    p = pull(monkeypatch, [], [])
    real = chain._items
    monkeypatch.setattr(chain, "_items", lambda repo, path: seen.append(path) or real(repo, path))
    assert p.blocking == 0 and not any(s.endswith("/commits?per_page=100") for s in seen)


def test_threads_query_reads_the_first_comments_original_commit():
    assert "originalCommit { oid }" in " ".join(chain.THREADS.split())


# ------------------------------------------------------------------ the fix rounds name what they fix


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout


class Recorder:
    def __call__(self, *a, **k):
        return 0, ""


def test_codexs_fix_round_writes_one_fixes_finding_line_per_finding_it_fixed(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    git(repo, "init", "-q")
    for name in ("a.txt", "b.txt"):
        (repo / name).write_text("x\n")
    steps = [{"subject": "B98 review round 1: the first finding", "paths": ["a.txt"], "fixes": ["PRRT_one"]},
             {"subject": "B98 review round 1: the report", "paths": ["b.txt"], "fixes": ["PRRT_unknown"]}]
    cr.commit_steps(repo, steps, False, Recorder(), findings=frozenset({"PRRT_one", "PRRT_two"}))
    messages = [m.strip("\n") for m in git(repo, "log", "--format=%B%x00", "--reverse").split("\0") if m.strip()]
    assert "Fixes-finding: PRRT_one\n" in messages[0] and messages[0].rstrip().endswith(cr.TRAILER.strip())
    assert "Fixes-finding" not in messages[1], "an id that wasn't one of the round's findings is never written"


def test_codexs_step_list_takes_fixes_only_as_a_list_of_ids():
    good = {"steps": [{"subject": "s", "paths": ["a.txt"], "fixes": ["PRRT_one"]}]}
    assert cr.plan_steps(good, ["a.txt"])[0]["fixes"] == ["PRRT_one"]
    with pytest.raises(cr.RunnerError, match="fixes"):
        cr.plan_steps({"steps": [{"subject": "s", "paths": ["a.txt"], "fixes": "PRRT_one"}]}, ["a.txt"])


def test_codexs_runner_gives_each_findings_thread_id(monkeypatch):
    threads = [thread("PRRT_one", by="claude"), thread("PRRT_old", by="claude", outdated=True), thread("PRRT_cx")]
    monkeypatch.setattr(cr.chain, "review_threads", lambda repo, number: threads)
    text = cr.review_findings("o/r", 7, HEAD)
    assert "PRRT_one" in text and "PRRT_old" not in text and "PRRT_cx" not in text
    assert cr.finding_ids(text) == frozenset({"PRRT_one"})
    assert "fixes" in cr.prompt_for(cr.Work("ROUND", "x", "B98", "fix-review", details=text), "spec")


def test_claudes_fix_round_gets_the_thread_ids_and_writes_the_line():
    import yaml
    steps = yaml.safe_load((ROOT / ".github/workflows/v2-agent-build.yml").read_text())["jobs"]
    text = json.dumps(steps)
    collect = next(s for job in steps.values() for s in job.get("steps", [])
                   if s.get("name") == "Fix-review: collect open Codex P0/P1 findings")["run"]
    assert "id isResolved" in " ".join(collect.split()) and "id: $t.id" in collect
    assert "Fixes-finding: <id>" in text

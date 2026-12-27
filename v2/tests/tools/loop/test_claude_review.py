"""B05P: the Claude review of a Codex-built pull request.

``review_post.py`` validates the reviewer's file and posts it, with a canned
``gh``; v2-agent-build's gate is run for mode ``review`` against a stub ladder;
``chain.decide`` reads the review for Codex-built pull requests.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import chain
import pytest
import review_post
import yaml
from chain import Facts, Pull

HEAD = "e" * 40
OLD = "f" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
REPO_ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "v2-agent-build.yml"
MUT = {"broke": "flipped a sign in x.py", "caught_by": "tests/test_x.py::test_x"}  # B05R amendment #150
PATCH = "@@ -0,0 +1,3 @@\n+a\n+b\n+c\n@@ -10,2 +20,3 @@\n x\n+y\n z\n"


# ------------------------------------------------------------ review_post.py


class FakeGh:
    def __init__(self, pr_head=HEAD, files=(("v2/src/x.py", PATCH),)):
        self.pr_head, self.files, self.posts = pr_head, files, []

    def __call__(self, *args, input=None):
        path = next(a for a in args if a.startswith("repos/"))
        if "-X" in args:
            self.posts.append((path, json.loads(input) if input else dict(
                a.split("=", 1) for a in args if "=" in a and not a.startswith("repos/"))))
            return "{}"
        if path.endswith("/files"):
            return "\n".join(json.dumps({"filename": f, "patch": p}) for f, p in self.files)
        return json.dumps({"head": {"sha": self.pr_head}})


def finding(sev="P1", path="v2/src/x.py", line=2, title="wrong sign", body="It adds; the spec says subtract."):
    return {"severity": sev, "path": path, "line": line, "title": title, "body": body}


def run_post(tmp_path, monkeypatch, data, gh=None):
    gh = gh or FakeGh()
    monkeypatch.setattr(review_post, "_gh", gh)
    f = tmp_path / "review.json"
    f.write_text(json.dumps(data))
    code = review_post.main(["--repo", "o/r", "--pr", "9", "--head", HEAD, "--file", str(f),
                             "--tier", "sonnet", "--size", "S"])
    return code, gh


def test_a_valid_review_is_posted_with_severity_tags_and_the_marker(tmp_path, monkeypatch):
    data = {"head": HEAD, "findings": [finding("P1"), finding("P3", line=21, title="name", body="Rename.")],
            "mutation": MUT}
    code, gh = run_post(tmp_path, monkeypatch, data)
    assert code == 0
    (rpath, review), (cpath, comment) = gh.posts
    assert rpath == "repos/o/r/pulls/9/reviews"
    assert review["event"] == "COMMENT" and review["commit_id"] == HEAD
    bodies = [c["body"] for c in review["comments"]]
    assert bodies[0].startswith("**[P1] wrong sign**") and bodies[1].startswith("**[P3] name**")
    assert [(c["path"], c["line"], c["side"]) for c in review["comments"]] == [
        ("v2/src/x.py", 2, "RIGHT"), ("v2/src/x.py", 21, "RIGHT")]
    assert cpath == "repos/o/r/issues/9/comments"
    assert f'<!-- chronos-claude-review:v1 {{"head": "{HEAD}", "blocking": 1}} -->' in comment["body"]


def test_a_line_outside_the_diff_becomes_a_file_comment(tmp_path, monkeypatch):
    code, gh = run_post(tmp_path, monkeypatch, {"head": HEAD, "findings": [finding("P0", line=99)], "mutation": MUT})
    assert code == 0
    paths = [p for p, _ in gh.posts]
    assert paths == ["repos/o/r/pulls/9/reviews", "repos/o/r/pulls/9/comments", "repos/o/r/issues/9/comments"]
    file_comment = gh.posts[1][1]
    assert file_comment["subject_type"] == "file" and file_comment["body"].startswith("**[P0] wrong sign**")
    assert gh.posts[0][1]["comments"] == []


def test_no_findings_is_a_clean_review(tmp_path, monkeypatch):
    code, gh = run_post(tmp_path, monkeypatch, {"head": HEAD, "findings": [], "mutation": MUT})
    assert code == 0
    assert '"blocking": 0}' in gh.posts[-1][1]["body"]


@pytest.mark.parametrize(("data", "gh", "why"), [
    ({"head": OLD, "findings": []}, None, "head"),
    ({"head": HEAD, "findings": []}, FakeGh(pr_head=OLD), "moved"),
    ({"head": HEAD, "findings": [finding("P5")]}, None, "severity"),
    ({"head": HEAD, "findings": [finding(path="v2/src/other.py")]}, None, "not in the diff"),
    ({"head": HEAD, "findings": [finding(title="")]}, None, "title"),
    ({"head": HEAD}, None, "findings"),
])
def test_an_invalid_file_posts_nothing(tmp_path, monkeypatch, capsys, data, gh, why):
    code, used = run_post(tmp_path, monkeypatch, data, gh)
    assert code != 0 and used.posts == []
    assert why in capsys.readouterr().err


def test_an_unreadable_file_posts_nothing(tmp_path, monkeypatch):
    gh = FakeGh()
    monkeypatch.setattr(review_post, "_gh", gh)
    code = review_post.main(["--repo", "o/r", "--pr", "9", "--head", HEAD, "--file", str(tmp_path / "none.json"),
                             "--tier", "opus", "--size", "M"])
    assert code != 0 and gh.posts == []


# ------------------------------------------------------------ the gate


def _steps():
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["build"]["steps"]


def _gate(tmp_path, row, mode="review"):
    specs = tmp_path / "docs/v2/build/specs"
    specs.mkdir(parents=True)
    (specs / "B99-x.md").write_text("```yaml\nid: B99\nmodel: haiku\n```\n")
    (tmp_path / "docs/v2/build/LADDER.yaml").write_text(f"ladder:\n  - {row}\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text("#!/usr/bin/env bash\necho 0\n")
    (bin_dir / "gh").chmod(0o755)
    out = tmp_path / "out"
    out.write_text("")
    gate = next(s for s in _steps() if s.get("id") == "gate")
    run = subprocess.run(["bash", "-c", gate["run"]], cwd=tmp_path, capture_output=True, text=True, check=False,
                         env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "BUILD": "B99",
                              "MODE": mode, "GH_TOKEN": "x", "GITHUB_REPOSITORY": "o/r", "GITHUB_OUTPUT": str(out)})
    return run, dict(line.split("=", 1) for line in out.read_text().splitlines() if "=" in line)


@pytest.mark.parametrize(("size", "model"), [("S", "sonnet"), ("M", "opus")])
def test_the_review_model_follows_the_size(tmp_path, size, model):
    run, out = _gate(tmp_path, f'{{id: B99, title: "x", size: {size}, model: haiku, builder: codex}}')
    assert run.returncode == 0, run.stderr
    assert out["model"] == model and out["mode"] == "review"
    assert "git push" not in out["tools"] and "gh " not in out["tools"]


def test_a_claude_built_build_is_never_reviewed_by_claude(tmp_path):
    run, _ = _gate(tmp_path, '{id: B99, title: "x", size: S, model: haiku}')
    assert run.returncode != 0 and "codex" in run.stderr.lower()


def test_build_mode_keeps_the_builders_tools(tmp_path):
    run, out = _gate(tmp_path, '{id: B99, title: "x", size: S, model: haiku}', mode="build")
    assert run.returncode == 0 and out["model"] == "haiku" and "Bash(gh pr create:*)" in out["tools"]


def test_the_poster_is_read_from_v2_build_before_the_head_is_checked_out():
    collect = next(s for s in _steps() if s.get("id") == "rv")["run"]
    assert collect.index("review_post.py") < collect.index("git checkout")
    post = next(s for s in _steps() if s.get("name") == "Review: post the findings")
    assert "python3 -I" in post["run"] and "RUNNER_TEMP" in post["run"]
    assert post["env"]["GH_TOKEN"] == "${{ github.token }}"


# ------------------------------------------------------------ chain


def pull(**kw):
    return Pull(**{"number": 9, "build": "B91", "head": HEAD, "state": "needs_review", "ticks": 1,
                   "ticks_allowed": 2, "checks": GREEN, "codex": "none", "blocking": 0,
                   "asked_since_head": False, "notices": frozenset(), "builder": "codex", **kw})


def decide(p, **kw):
    return chain.decide(Facts(halt_open=False, agent_build_active=False, pulls=(p,), **kw))


def test_a_green_codex_pull_gets_the_claude_review_once():
    step = decide(pull())
    assert (step.kind, step.mode, step.pr, step.head, step.notice) == ("DISPATCH", "review", 9, HEAD, "review-asked")
    assert decide(pull(notices=frozenset({f"review-asked:{HEAD}"}))).kind == "NONE"


def test_a_blocking_claude_review_waits_for_the_runner():
    step = decide(pull(claude_review="blocking=1", claude_blocking=1))
    assert step.kind == "NONE" and "B05Q" in step.reason


def test_a_clean_claude_review_labels():
    step = decide(pull(claude_review="completed"))
    assert (step.kind, step.notice) == ("LABEL", "ready-to-merge")
    assert "Claude" in step.text and "Codex found" not in step.text


def test_resolved_blocking_findings_label():
    assert decide(pull(claude_review="blocking=1", claude_blocking=0)).kind == "LABEL"


def test_auto_merge_reads_the_claude_review_for_codex_pulls():
    kw = {"auto_merge": True, "codeowners": ""}
    clean = pull(claude_review="completed", size="S", files=("v2/src/x.py",))
    assert decide(clean, **kw).kind == "MERGE"
    commented = pull(claude_review="completed", claude_comments=1, size="S", files=("v2/src/x.py",))
    step = decide(commented, **kw)
    assert step.kind == "MERGE"  # B04A (V2-D57): a logged P3 no longer holds the pull request
    assert decide(pull(codex="completed", size="S", files=("v2/src/x.py",)), **kw).kind != "MERGE"


def _comment(body, login="github-actions[bot]"):
    return {"user": {"login": login}, "body": body}


def _mark(head, blocking):
    return f'x <!-- chronos-claude-review:v1 {{"head": "{head}", "blocking": {blocking}}} -->'


def test_claude_review_state():
    assert chain.claude_review_state([], HEAD) == "none"
    assert chain.claude_review_state([_comment(_mark(HEAD, 0))], HEAD) == "completed"
    assert chain.claude_review_state([_comment(_mark(HEAD, 2))], HEAD) == "blocking=2"
    assert chain.claude_review_state([_comment(_mark(OLD, 0))], HEAD) == "none"
    assert chain.claude_review_state([_comment(_mark(HEAD, 0), login="someone")], HEAD) == "none"


def _thread(body, login="github-actions", resolved=False):
    return {"isResolved": resolved, "comments": {"nodes": [{"author": {"login": login}, "body": body}]}}


def test_only_the_bots_p0_p1_threads_block():
    nodes = [_thread("**[P0] a**"), _thread("**[P1] b**", login="github-actions[bot]"),
             _thread("**[P0] spoof**", login="someone"), _thread("**[P1] done**", resolved=True),
             _thread("**[P2] minor**")]
    assert chain.claude_blocking_threads(nodes) == 2

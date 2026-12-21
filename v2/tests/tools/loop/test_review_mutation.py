"""B05R known answer 3 (amendment #150): the mutation evidence goes in the summary.

B05P's reviewer had to add a P3 finding saying what it broke on purpose. Every
finding is posted as a comment, and ``merge_blocker`` refuses auto-merge on any
comment, so no Codex-built pull request could ever auto-merge (Codex P2 on #143).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import review_post

HEAD = "e" * 40
PATCH = "@@ -0,0 +1,3 @@\n+a\n+b\n+c\n"
WORKFLOW = Path(__file__).resolve().parents[4] / ".github" / "workflows" / "v2-agent-build.yml"


class FakeGh:
    def __init__(self):
        self.posts = []

    def __call__(self, *args, input=None):
        path = next(a for a in args if a.startswith("repos/"))
        if "-X" in args:
            self.posts.append((path, json.loads(input)))
            return "{}"
        if path.endswith("/files"):
            return json.dumps({"filename": "v2/src/x.py", "patch": PATCH})
        return json.dumps({"head": {"sha": HEAD}})


def post(tmp_path, monkeypatch, data):
    gh = FakeGh()
    monkeypatch.setattr(review_post, "_gh", gh)
    f = tmp_path / "review.json"
    f.write_text(json.dumps(data))
    code = review_post.main(["--repo", "o/r", "--pr", "9", "--head", HEAD, "--file", str(f),
                             "--tier", "sonnet", "--size", "S"])
    return code, gh


def test_a_caught_mutation_is_in_the_summary_and_leaves_no_comment(tmp_path, monkeypatch):
    mutation = {"broke": "x", "caught_by": "tests/t.py::test_a"}
    code, gh = post(tmp_path, monkeypatch, {"head": HEAD, "findings": [], "mutation": mutation})
    assert code == 0
    (rpath, review), (_spath, summary) = gh.posts
    assert rpath.endswith("/reviews") and review["comments"] == []
    assert "Broke on purpose: x. Caught by: tests/t.py::test_a." in summary["body"]
    assert f'{{"head": "{HEAD}", "blocking": 0}}' in summary["body"]


def test_a_mutation_no_test_caught_blocks(tmp_path, monkeypatch):
    code, gh = post(tmp_path, monkeypatch,
                    {"head": HEAD, "findings": [], "mutation": {"broke": "x", "caught_by": None}})
    assert code == 0
    body = gh.posts[-1][1]["body"]
    assert "Caught by: no test." in body
    assert f'{{"head": "{HEAD}", "blocking": 1}}' in body


@pytest.mark.parametrize("mutation", [None, "x", {"broke": "", "caught_by": "t"}, {"caught_by": "t"}])
def test_a_missing_or_empty_mutation_posts_nothing(tmp_path, monkeypatch, capsys, mutation):
    data = {"head": HEAD, "findings": []}
    if mutation is not None:
        data["mutation"] = mutation
    code, gh = post(tmp_path, monkeypatch, data)
    assert code != 0 and gh.posts == []
    assert "mutation" in capsys.readouterr().err


def test_the_review_prompt_asks_for_the_mutation_and_no_p3_finding():
    text = WORKFLOW.read_text()
    assert '"mutation"' in text
    assert "Add one P3 finding" not in text

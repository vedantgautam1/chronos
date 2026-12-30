"""B22B: the loop survivors G2's sabotage run marked "test owed" (11 rows).

Each test names the row it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change; the loop's code has moved
since, so the current line too). Every test fails with its row's change applied
and passes on the real code.

``chain.py:1137`` (runner alerts read from the log, ``return tuple(out)``) was
split by B04B into ``runner_alerts`` (now line 1551) and ``_alerts_in`` (now
1557); the row is closed on both returns.

GitHub is answered by a stub ``gh`` on ``PATH`` (as ``test_agent_build_model.py``
and ``test_claude_review.py`` do), which prints canned answers from a rules file;
nothing in the loop's modules is patched. ``lock.GitHubRefs`` takes its runner
as an argument.

The loop is outside B22's change-maker (it takes ``src/chronos2`` modules), so
the proof for these rows is the small driver at the bottom of this file (spec
B22B, Deliver 2). Run it from ``v2/``::

    TZ=UTC uv run python -I tests/tools/loop/test_g2_owed_loop.py

It copies ``v2/`` to a temporary folder outside the repository, applies each
row's change there with B22's ``mutate.py``, runs this file on the copy, and
prints one line a row. It never writes to the repository. It is not a test.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

if __name__ == "__main__":  # run as the driver's script: conftest.py has not set the path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "loop"))

import chain
import ladder as ladder_mod
import pytest
from chain import ChainError, answer_of
from lock import GitHubRefs, LockError

FIXTURES = Path(__file__).resolve().parent / "fixtures"
REPO = "o/r"
OWNER = "vedantgautam1"
HEAD = "a" * 40
HEAD_DATE = "2026-12-16T20:00:00Z"


@pytest.fixture
def gh(tmp_path, monkeypatch):
    """A stub ``gh``: the first rule whose every ``has`` string is in the
    joined arguments answers (``out``, ``err``, ``code``); no rule, exit 1."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    rules = tmp_path / "gh-rules.json"
    stub = bin_dir / "gh"
    stub.write_text(
        f"#!{sys.executable} -I\n"
        "import json, os, sys\n"
        "args = ' '.join(sys.argv[1:])\n"
        "for rule in json.load(open(os.environ['B22B_GH_RULES'])):\n"
        "    if all(s in args for s in rule['has']):\n"
        "        sys.stdout.write(rule.get('out', ''))\n"
        "        sys.stderr.write(rule.get('err', ''))\n"
        "        sys.exit(rule.get('code', 0))\n"
        "sys.stderr.write('no stub answer for: gh ' + args)\n"
        "sys.exit(1)\n"
    )
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{__import__('os').environ['PATH']}")
    monkeypatch.setenv("B22B_GH_RULES", str(rules))

    def answer(*pairs):
        rules.write_text(json.dumps([{"has": list(has), **reply} for has, reply in pairs]))

    return answer


def lines(*items) -> str:
    return "".join(json.dumps(i) + "\n" for i in items)


@pytest.fixture(scope="module")
def ladder_a():
    return ladder_mod.load(FIXTURES / "ladder_a.yaml")


def loop_entry(ladder):
    return next(e for e in ladder if not e.gate and e.who == "loop" and e.size == "M")


def pull_rules(entry, *, status):
    return [
        ([f"contents/docs/v2/build/status/{entry.id}.json?ref={HEAD}"], {"out": json.dumps(status)}),
        (["check-runs"], {"out": json.dumps({"check_runs": []})}),
        ([f"repos/{REPO}/commits/{HEAD}"],
         {"out": json.dumps({"commit": {"committer": {"date": HEAD_DATE}}})}),
        (["graphql"], {"out": json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {
            "nodes": [], "pageInfo": {"hasNextPage": False}}}}}})}),
        (["--jq"], {"out": ""}),
    ]


# ------------------------------------------------------------------- chain.py


def test_the_latest_answer_wins_whatever_order_github_lists_them():
    """Closes `chain.py:291` (now 342), Or: `c.get("created_at") or ""` -> `c.get("created_at") and ""`.

    The owner answered (a) at 21:00 and (b) at 22:00; GitHub listed (b) first.
    Sorted by time, (b) is the latest valid answer."""
    from test_chain_answer import comment, pull

    p = pull(answers=(comment("/answer b", at="2026-12-16T22:00:00Z"),
                      comment("/answer a", at="2026-12-16T21:00:00Z")))
    assert answer_of(p, OWNER)[0] == "b"


def test_the_pull_request_an_answer_opened_is_found(gh):
    """Closes `chain.py:945` (now 1355), return None:
    `return pr["number"], "merged" if pr.get("merged_at") else pr["state"]` -> `return None`."""
    gh((["--jq", "head=o:spec/b10-answer-a-aaaaaaa"],
        {"out": lines({"number": 11, "state": "closed", "merged_at": None},
                      {"number": 12, "state": "closed", "merged_at": "2026-12-17T00:00:00Z"})}))
    assert chain.spec_pull(REPO, "B10", "a", HEAD) == (12, "merged")


def test_a_status_file_without_ticks_counts_none_and_the_size_is_the_ladders(gh, ladder_a):
    """Closes `chain.py:987` (now 1397), increment: `0` -> `1` (`int(status.get("ticks") or 0)`),
    and `chain.py:994` (now 1404), Or: `entry.size or ""` -> `entry.size and ""`."""
    entry = loop_entry(ladder_a)
    gh(*pull_rules(entry, status={"build": entry.id, "state": "building"}))
    pr = {"number": 9, "head": {"sha": HEAD, "ref": ladder_a.branch_for(entry.id),
                                "repo": {"full_name": REPO}}}
    p = chain._pull(REPO, pr, entry)
    assert (p.ticks, p.size) == (0, "M")


def test_v2_builds_live_run_is_read(gh):
    """Closes `chain.py:1097` (now 1510), Or: `runs.get("workflow_runs") or []` -> `... and []`.
    A finished green run on v2-build's head is a green base."""
    gh((["branches/v2-build"], {"out": json.dumps({"commit": {"sha": HEAD}})}),
       (["actions/workflows/v2.yml/runs"], {"out": json.dumps({"workflow_runs": [
           {"id": 5, "head_sha": HEAD, "status": "completed", "conclusion": "success"}]})}))
    assert chain.base_state(REPO) == (True, HEAD, True, False)


def test_an_unreadable_decision_log_stops_the_step(gh):
    """Closes `chain.py:1127` (now 1540), remove raise:
    `raise ChainError(f"the decision log can't be read: {done.stderr.strip()[:200]}")`."""
    gh((["contents/log/"], {"code": 1, "err": "HTTP 502: Bad Gateway"}))
    with pytest.raises(ChainError, match="the decision log can't be read: HTTP 502"):
        chain.recent_log(REPO, datetime(2026, 12, 15, 12, tzinfo=UTC))


def test_the_runners_fresh_alerts_are_read_from_the_log(gh):
    """Closes `chain.py:1137`, return None: `return tuple(out)` -> `return None`, on both of the
    returns it became: `runner_alerts` (now 1551) and `_alerts_in` (now 1557)."""
    now = datetime(2026, 12, 15, 12, tzinfo=UTC)
    fresh = {"action": "alert", "actor": "runner", "at": (now - timedelta(hours=1)).isoformat()}
    stale = {"action": "alert", "actor": "runner", "at": (now - timedelta(hours=72)).isoformat()}
    other = {"action": "merge", "actor": "runner", "at": (now - timedelta(hours=1)).isoformat()}
    gh((["contents/log/2026-12.jsonl"], {"out": lines(stale, fresh, other)}))
    assert chain.runner_alerts(REPO, now) == (fresh,)


def _fork_pr(ladder, full_name):
    entry = loop_entry(ladder)
    return entry, {"number": 9, "head": {"sha": HEAD, "ref": ladder.branch_for(entry.id),
                                         "repo": {"full_name": full_name}}}


def test_a_pull_request_from_a_fork_is_ignored(gh, ladder_a):
    """Closes `chain.py:1156` (now 1577), comparison 1:
    `pr["head"]["repo"]["full_name"] == repo` -> `!=`.

    A pull request from someone else's copy of this public repository, on a
    loop build's branch name, is not one of the loop's pull requests. The same
    pull request from this repository is (the positive control)."""
    entry, fork = _fork_pr(ladder_a, "someone/r")
    open_pulls = ([f"repos/{REPO}/pulls?state=open"], {"out": lines(fork)})
    no_halt = ([f"repos/{REPO}/issues"], {"out": "[]"})
    gh(open_pulls, no_halt)
    assert chain.gather(ladder_a, None, REPO, OWNER, for_runner=True).pulls == ()

    _, own = _fork_pr(ladder_a, REPO)
    gh(([f"repos/{REPO}/pulls?state=open"], {"out": lines(own)}),
       *pull_rules(entry, status={"build": entry.id, "state": "building", "ticks": 1}), no_halt)
    assert [p.number for p in chain.gather(ladder_a, None, REPO, OWNER, for_runner=True).pulls] == [9]


def _git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def _checkout_with_origin(tmp_path):
    """A clone whose origin has main and v2-build, one commit each, no status files."""
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    _git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    _git("init", "-q", "-b", "main", str(work), cwd=tmp_path)
    for key, value in (("user.name", "Test"), ("user.email", "t@example.invalid"),
                       ("commit.gpgsign", "false")):
        _git("config", key, value, cwd=work)
    (work / "README.md").write_text("x\n")
    _git("add", "-A", cwd=work)
    _git("commit", "-q", "-m", "start", cwd=work)
    _git("remote", "add", "origin", str(origin), cwd=work)
    _git("push", "-q", "origin", "main", "main:v2-build", cwd=work)
    _git("fetch", "-q", "origin", cwd=work)
    return work


def test_with_no_pull_request_open_the_loop_asks_for_the_next_build(gh, ladder_a, tmp_path):
    """Closes `chain.py:1165` (now 1586), Or:
    `not own or any(p.state not in (*REVIEW_READY, "halted") for p in own)` -> `... and ...`.

    Nothing is open, so the next build is asked for: the facts carry a next action."""
    work = _checkout_with_origin(tmp_path)
    gh((["--jq"], {"out": ""}),
       (["actions/workflows/"], {"out": json.dumps({"workflow_runs": []})}),
       (["check-runs"], {"out": json.dumps({"check_runs": []})}),
       (["branches/v2-build"], {"out": json.dumps({"commit": {"sha": HEAD}})}),
       (["contents/log/"], {"code": 1, "err": "HTTP 404: Not Found"}),
       ([f"repos/{REPO}/issues"], {"out": "[]"}),
       ([f"repos/{REPO}/pulls"], {"out": "[]"}))
    facts = chain.gather(ladder_a, work, REPO, OWNER)
    assert facts.pulls == ()
    assert facts.next_kind is not None and facts.next_id is not None


# -------------------------------------------------------------------- lock.py


def _runner(post):
    def run(*args, body=None):
        if args[0] == f"repos/{REPO}/branches/v2-build":
            return 0, json.dumps({"commit": {"commit": {"tree": {"sha": "t" * 40}}}})
        if args[:3] == ("-X", "POST", f"repos/{REPO}/git/commits"):
            return post
        return 1, "unexpected"
    return run


def test_the_older_lock_route_returns_the_new_commit():
    """Closes `lock.py:274`, Or: `(json.loads(out) or {})["sha"]` -> `(json.loads(out) and {})["sha"]`."""
    refs = GitHubRefs(REPO, runner=_runner((0, json.dumps({"sha": "c" * 40}))))
    assert refs.commit("lock B10", None) == "c" * 40


def test_a_refused_lock_commit_on_the_older_route_raises():
    """Closes `lock.py:273`, remove raise: `raise LockError(f"could not write a lock commit: {out[:200]}")`."""
    refs = GitHubRefs(REPO, runner=_runner((1, "HTTP 422: Validation Failed")))
    with pytest.raises(LockError, match="could not write a lock commit: HTTP 422"):
        refs.commit("lock B10", None)


# --------------------------------------------------------------------------
# The row-by-row driver (Deliver 2). Not a test: run this file as a script.
# --------------------------------------------------------------------------

# (file under v2/tools/loop, audited line, current line, column, change, start of before)
ROWS = [
    ("chain.py", 1165, 1586, 7, "Or", "not own or any("),
    ("chain.py", 1097, 1510, 23, "Or", 'runs.get("workflow_runs") or ['),
    ("chain.py", 987, 1397, 41, "increment", "0"),
    ("lock.py", 274, 274, 16, "Or", "json.loads(out) or {}"),
    ("chain.py", 1137, 1551, 4, "return None", "return _alerts_in("),
    ("chain.py", 1137, 1557, 4, "return None", "return tuple(e for e in log"),
    ("lock.py", 273, 273, 12, "remove raise", 'raise LockError(f"could not write'),
    ("chain.py", 994, 1404, 13, "Or", 'entry.size or ""'),
    ("chain.py", 291, 342, 45, "Or", 'c.get("created_at") or ""'),
    ("chain.py", 945, 1355, 4, "return None", 'return pr["number"]'),
    ("chain.py", 1156, 1577, 11, "comparison 1", 'pr["head"]["repo"]["full_name"] == repo'),
    ("chain.py", 1127, 1540, 12, "remove raise", 'raise ChainError(f"the decision log'),
]


def _drive(rows, target):  # pragma: no cover - a script, run by hand
    import os
    import shutil
    import tempfile

    v2 = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(v2))
    from tools.sabotage.mutate import mutations

    folder, test_file = target
    tmp = Path(tempfile.mkdtemp(prefix="b22b-loop-"))
    assert not tmp.resolve().is_relative_to(v2.parent), "the copy must be outside the repository"
    work = tmp / "v2"
    shutil.copytree(v2, work, ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.pyc",
                                                            ".pytest_cache", ".ruff_cache"))

    def judge():
        done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", "-rfE", "-p",
                               "no:cacheprovider", test_file], cwd=work, capture_output=True,
                              text=True, env=dict(os.environ, TZ="UTC"), check=False)
        out = done.stdout.strip().splitlines() or [""]
        by = next((ln.split("::", 1)[-1].split(" - ")[0] for ln in out
                   if ln.startswith(("FAILED ", "ERROR "))), "")
        return done.returncode, f"{out[-1]}" + (f" [caught by {by}]" if by else "")

    code, tail = judge()
    if code != 0:
        raise SystemExit(f"the new tests fail on the unmodified copy: {tail}")
    caught = 0
    for name, audited, line, column, change, before in rows:
        path = work / folder / name
        original = path.read_bytes()
        hits = [code for info, code in mutations(path) if (info["line"], info["column"],
                info["mutation"]) == (line, column, change) and info["before"].startswith(before)]
        if len(hits) != 1:
            raise SystemExit(f"{name}:{line}:{column} {change}: {len(hits)} matches")
        path.write_bytes(hits[0])
        try:
            code, tail = judge()
        finally:
            path.write_bytes(original)
        caught += code in (1, 2)
        print(f"{name}:{audited} (now {line}:{column}) {change}: exit {code}, "
              f"{'caught' if code in (1, 2) else 'NOT CAUGHT'} -- {tail}")
    shutil.rmtree(tmp)
    print(f"{len(rows)} changes re-applied ({len({(r[0], r[1]) for r in rows})} rows): "
          f"{caught} caught, {len(rows) - caught} not caught")


if __name__ == "__main__":  # pragma: no cover
    _drive(ROWS, ("tools/loop", "tests/tools/loop/test_g2_owed_loop.py"))

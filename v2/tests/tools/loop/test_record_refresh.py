"""B04J: a merge record that went stale is rebuilt on v2-build's tip by its own run.

Two layers, both in throwaway repositories:

* ``record_refresh.py`` on its own: the same record written again on a newer tip,
  as a commit whose parents are the old record and the tip (so the push needs no
  force), or "same" / "recorded" when there is nothing to rebuild.
* The real ``v2-record-merge.yml`` steps, "Write the record" and "Merge the record,
  or leave it for the founder", run with bash against a bare repository and a
  stand-in ``gh``. The stand-in fails ``earlier-tests`` while the record's branch
  lacks v2-build's tip, as on #255, and can move v2-build each time a new head's
  checks are first read.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[4]
SCRIPT = REPO / "v2" / "tools" / "loop" / "record_refresh.py"
WORKFLOW = REPO / ".github" / "workflows" / "v2-record-merge.yml"
STATUS = "docs/v2/build/status/{}.json"
LEDGER = "docs/v2/build/LEDGER.md"
TABLE = "| Build | What | Merged (UTC) |\n|---|---|---|\n| B05O | line caps | |\n| B43 | screening | |\n"


def git(cwd, *args, env=None) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True,
                          env={**os.environ, **(env or {})})
    return done.stdout.strip()


def commit(cwd, message, files: dict[str, str]) -> str:
    for path, text in files.items():
        (cwd / path).parent.mkdir(parents=True, exist_ok=True)
        (cwd / path).write_text(text)
    git(cwd, "add", "-A")
    git(cwd, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", message)
    return git(cwd, "rev-parse", "HEAD")


def status(state="needs_review", build="B05O") -> str:
    return json.dumps({"build": build, "state": state, "ticks": 1}, indent=2) + "\n"


@pytest.fixture
def origin(tmp_path):
    """A bare 'GitHub' with v2-build holding B05O's and B43's merges, and a clone."""
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "v2-build", str(bare))
    work = tmp_path / "work"
    git(tmp_path, "clone", "-q", str(bare), str(work))
    git(work, "checkout", "-q", "-b", "v2-build")
    commit(work, "base", {LEDGER: TABLE, STATUS.format("B05O"): status(), STATUS.format("B43"): status(build="B43"),
                          "v2/tools/loop/record_refresh.py": SCRIPT.read_text()})
    git(work, "push", "-q", "origin", "v2-build")
    return bare, work


def refresh(cwd, *args):
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True,
                          check=False)
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def show(cwd, sha, path):
    return git(cwd, "show", f"{sha}:{path}")


def write_record(work, build="B05O", value="2026-12-30 04:48"):
    """The record as v2-record-merge writes it: status merged, the Merged cell filled."""
    rows = [re.sub(r"\|\s*\|$", f"| {value} |", ln) if ln.startswith(f"| {build} |") else ln
            for ln in (work / LEDGER).read_text().split("\n")]
    return commit(work, f"doc: record {build}'s merge", {LEDGER: "\n".join(rows),
                                                         STATUS.format(build): status("merged", build)})


# ------------------------------------------------------------------ record_refresh.py


def test_an_unmoved_tip_is_same(origin):
    _, work = origin
    base = git(work, "rev-parse", "HEAD")
    record = write_record(work)
    assert refresh(work, "B05O", base, record, base, "record", "2026-12-30 04:48") == (0, "same", "")


def test_a_moved_tip_gives_the_same_record_on_it_with_two_parents(origin):
    _, work = origin
    base = git(work, "rev-parse", "HEAD")
    record = write_record(work)
    git(work, "checkout", "-q", base)
    tip = commit(work, "B43 merged", {"v2/src/screen.py": "x = 1\n"})
    code, out, err = refresh(work, "B05O", base, record, tip, "record", "2026-12-30 04:48")
    assert code == 0, err
    kind, new = out.split()
    assert kind == "rebuilt"
    assert git(work, "rev-list", "--parents", "-n", "1", new).split()[1:] == [record, tip]
    assert git(work, "diff", "--name-only", tip, new).split() == [LEDGER, STATUS.format("B05O")]
    assert show(work, new, LEDGER) == show(work, record, LEDGER)
    assert json.loads(show(work, new, STATUS.format("B05O")))["state"] == "merged"
    assert show(work, new, "v2/src/screen.py") == "x = 1"


def test_a_tip_that_already_holds_the_record_is_recorded(origin):
    _, work = origin
    base = git(work, "rev-parse", "HEAD")
    record = write_record(work)
    assert refresh(work, "B05O", base, record, record, "record", "2026-12-30 04:48")[:2] == (0, "recorded")


def test_a_tip_with_another_state_is_refused(origin):
    _, work = origin
    base = git(work, "rev-parse", "HEAD")
    record = write_record(work)
    git(work, "checkout", "-q", base)
    tip = commit(work, "halted by hand", {STATUS.format("B05O"): status("halted")})
    code, out, err = refresh(work, "B05O", base, record, tip, "record", "2026-12-30 04:48")
    assert code == 1 and out == "" and "halted" in err


def test_fill_mode_rebuilds_only_the_cell(origin):
    _, work = origin
    commit(work, "B05O merged reading merged", {STATUS.format("B05O"): status("merged"),
                                                LEDGER: TABLE.replace("| B05O | line caps | |", "| B05O | line caps | — |")})
    base = git(work, "rev-parse", "HEAD")
    record = commit(work, "fill", {LEDGER: TABLE.replace("| B05O | line caps | |", "| B05O | line caps | 2026-12-30 04:48 |")})
    git(work, "checkout", "-q", base)
    tip = commit(work, "other", {"x.txt": "1\n"})
    code, out, err = refresh(work, "B05O", base, record, tip, "fill", "2026-12-30 04:48")
    assert code == 0, err
    new = out.split()[1]
    assert git(work, "diff", "--name-only", tip, new).split() == [LEDGER]


def test_neighbouring_rows_both_end_up_recorded(origin):
    _, work = origin
    base = git(work, "rev-parse", "HEAD")
    b05o = write_record(work, "B05O", "2026-12-30 04:48")
    git(work, "checkout", "-q", base)
    b43 = write_record(work, "B43", "2026-12-30 04:49")  # merged first: v2-build's tip
    code, out, err = refresh(work, "B05O", base, b05o, b43, "record", "2026-12-30 04:48")
    assert code == 0, err
    ledger = show(work, out.split()[1], LEDGER)
    assert "| B05O | line caps | 2026-12-30 04:48 |" in ledger and "| B43 | screening | 2026-12-30 04:49 |" in ledger


# ------------------------------------------------------------------ the workflow, with a stand-in gh

FAKE_GH = textwrap.dedent('''\
    #!{python} -I
    import json, subprocess, sys
    state_file = {state!r}
    s = json.load(open(state_file))
    a = sys.argv[1:]
    s["log"].append(" ".join(a))
    def git(*args, check=True):
        return subprocess.run(["git", "-C", s["origin"], *args], capture_output=True, text=True, check=check)
    def ref(name):
        done = git("rev-parse", "--verify", "-q", f"refs/heads/{{name}}", check=False)
        return done.stdout.strip() or None
    def save():
        json.dump(s, open(state_file, "w"))
    head, tip = ref(s["branch"]), ref("v2-build")
    def checks():
        if head not in s["seen"]:
            s["seen"].append(head)
            if s["moves"] > 0:  # another merge lands while this head's checks run
                s["moves"] -= 1
                tree = git("rev-parse", f"{{tip}}^{{{{tree}}}}").stdout.strip()
                new = subprocess.run(
                    ["git", "-C", s["origin"], "-c", "user.name=t", "-c", "user.email=t@t",
                     "commit-tree", tree, "-p", tip, "-m", f"another merge {{len(s['seen'])}}"],
                    capture_output=True, text=True, check=True).stdout.strip()
                git("update-ref", "refs/heads/v2-build", new)
        if s["no_checks_on_conflict"] and git("merge-tree", "--write-tree", tip, head, check=False).returncode != 0:
            return []  # as on GitHub: a conflicting head gets no pull_request runs
        fresh = git("merge-base", "--is-ancestor", tip, head, check=False).returncode == 0
        return [{{"name": "earlier-tests", "bucket": "pass" if fresh else "fail", "link": ""}},
                {{"name": "guards", "bucket": "fail" if s["guards_fail"] else "pass", "link": ""}}]
    out, code = "", 0
    if a[:2] == ["pr", "checks"]:
        result = checks()
        if "--watch" in a:
            code = 0 if all(c["bucket"] == "pass" for c in result) else 1
        else:
            out = json.dumps(result)
    elif a[:2] == ["pr", "view"]:
        names = git("diff", "--name-only", f"{{tip}}...{{head}}").stdout.split() if head else []
        clean = git("merge-tree", "--write-tree", tip, head, check=False).returncode == 0 if head else False
        out = json.dumps({{"headRefOid": head, "headRefName": s["branch"], "baseRefName": "v2-build",
                          "state": s["state"], "files": [{{"path": n}} for n in names],
                          "mergeable": "MERGEABLE" if clean else "CONFLICTING"}})
    elif a[:2] == ["api", "repos/o/r/rules/branches/v2-build"]:
        out = json.dumps([{{"type": "required_status_checks", "parameters": {{"required_status_checks": [
            {{"context": "earlier-tests"}}, {{"context": "guards"}}]}}}}])
    elif a[:2] == ["pr", "merge"]:
        want = a[a.index("--match-head-commit") + 1]
        if want != head or s["state"] != "OPEN":
            code = 1
        else:
            tree = git("merge-tree", "--write-tree", tip, head).stdout.split()[0]
            new = subprocess.run(["git", "-C", s["origin"], "-c", "user.name=t", "-c", "user.email=t@t",
                                  "commit-tree", tree, "-p", tip, "-m", "squash"],
                                 capture_output=True, text=True, check=True).stdout.strip()
            git("update-ref", "refs/heads/v2-build", new)
            s["state"] = "MERGED"
    elif a[:3] == ["api", "-X", "DELETE"]:
        git("update-ref", "-d", f"refs/heads/{{s['branch']}}")
    elif a[:2] == ["pr", "comment"]:
        s["comments"].append(a[a.index("--body") + 1])
    elif a[:2] == ["pr", "close"]:
        s["state"] = "CLOSED"
    elif a[:2] == ["pr", "reopen"]:
        if s["reopen_fails"]:
            code = 1
        else:
            s["state"] = "OPEN"
    save()
    if out:
        print(out)
    sys.exit(code)
    ''')


def step(name: str) -> str:
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["record"]["steps"]
    return next(s for s in steps if s.get("name") == name)["run"]


@pytest.fixture
def actions(tmp_path, origin):
    """Run the workflow's record steps: B05O merged at the first commit, its record
    written on it; then ``setup`` may move v2-build or add commits before the merge step."""
    bare, work = origin
    merge = git(work, "rev-parse", "HEAD")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "gh.json"
    fake = bin_dir / "gh"
    fake.write_text(FAKE_GH.format(python=sys.executable, state=str(state)))
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "GITHUB_REPOSITORY": "o/r",
           "GITHUB_SERVER_URL": "https://github.com", "GITHUB_RUN_ID": "1", "GH_TOKEN": "t",
           "TRIGGER_TOKEN": "tt", "PUSH_URL": str(bare), "WAIT_SECONDS": "60", "POLL_SECONDS": "0",
           "SETTLE_SECONDS": "0", "BUILD": "B05O", "BRANCH": "doc/b05o-merged", "PR_NUMBER": "247",
           "MERGE_SHA": merge, "MERGED_AT": "2026-12-30T04:48:28Z",
           # the git user by its own variables: GIT_CONFIG_* carries safe.bareRepository (tests/tools/conftest.py)
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def run(moves=0, stale=True, reopen_fails=False, guards_fail=False, setup=None, value=None,
            no_checks_on_conflict=False):
        out_file = tmp_path / "out.txt"
        out_file.write_text("")
        written = subprocess.run(["bash", "-c", step("Write the record")], cwd=work, capture_output=True, check=False,
                                 text=True, env={**env, "GITHUB_OUTPUT": str(out_file)})
        assert written.returncode == 0, written.stderr
        outputs = dict(line.split("=", 1) for line in out_file.read_text().splitlines())
        if stale:  # B43 merges 20 seconds later, before the record's checks run (#255)
            other = tmp_path / "other"
            git(tmp_path, "clone", "-q", "-b", "v2-build", str(bare), str(other))
            commit(other, "B43 merged", {"v2/src/screen.py": "x = 1\n"})
            git(other, "push", "-q", "origin", "v2-build")
        state.write_text(json.dumps({"origin": str(bare), "branch": "doc/b05o-merged", "state": "OPEN",
                                     "moves": moves, "seen": [], "reopen_fails": reopen_fails,
                                     "guards_fail": guards_fail, "no_checks_on_conflict": no_checks_on_conflict,
                                     "log": [], "comments": []}))
        if setup:
            setup(bare, outputs)
        merged = subprocess.run(["bash", "-c", step("Merge the record, or leave it for the founder")], cwd=work,
                                capture_output=True, text=True, check=False,
                                env={**env, "RECORD_SHA": outputs["sha"], "VALUE": value or outputs["value"],
                                     "MODE": outputs["mode"], "DOC_PR": "7"})
        return merged, json.loads(state.read_text()), outputs

    return run


def tip_of(bare, name="v2-build"):
    return git(bare, "rev-parse", f"refs/heads/{name}")


def test_255_replayed_one_rebuild_then_the_merge(actions, origin):
    bare, _ = origin
    done, gh, _ = actions()
    assert done.returncode == 0, done.stdout + done.stderr
    assert gh["state"] == "MERGED"
    assert sum("pr reopen" in x for x in gh["log"]) == 1
    tip = tip_of(bare)
    assert show(bare, tip, "v2/src/screen.py") == "x = 1"  # B43's merge kept
    assert json.loads(show(bare, tip, STATUS.format("B05O")))["state"] == "merged"
    assert "| B05O | line caps | 2026-12-30 04:48 |" in show(bare, tip, LEDGER)
    assert gh["comments"] == []


def test_the_rebuild_is_a_fast_forward_and_its_diff_is_the_record(actions, origin):
    bare, _ = origin
    pushed = {}

    def keep(bare_dir, outputs):
        pushed["record"] = outputs["sha"]
        pushed["tip"] = tip_of(bare_dir)
    done, _, _ = actions(setup=keep)
    assert done.returncode == 0, done.stdout + done.stderr
    short = re.search(r"Rebuilt the record on v2-build's tip \w+ as (\w+)", done.stdout).group(1)
    rebuilt = git(bare, "rev-parse", short)  # still in the repository after its branch was deleted
    assert git(bare, "rev-list", "--parents", "-n", "1", rebuilt).split()[1:] == [pushed["record"], pushed["tip"]]
    assert git(bare, "diff", "--name-only", pushed["tip"], rebuilt).split() == [LEDGER, STATUS.format("B05O")]


def test_after_a_rebuild_the_diff_is_still_checked(actions):
    """The exact-record check runs against the tip after a rebuild: a value that doesn't
    match what the record holds is never merged."""
    done, gh, _ = actions(value="2026-12-30 04:49")
    assert done.returncode == 1
    assert not any("pr merge" in x for x in gh["log"])
    assert "Merged (UTC) cell for B05O goes" in gh["comments"][0]


def test_v2_build_moving_every_time_three_rebuilds_then_the_founder(actions):
    done, gh, _ = actions(moves=4)
    assert done.returncode == 1
    assert gh["state"] == "OPEN"
    assert sum("pr reopen" in x for x in gh["log"]) == 3
    assert len(gh["comments"]) == 1 and "3 rebuilds" in gh["comments"][0]


def test_v2_build_not_moved_a_failed_check_is_left_at_once(actions):
    done, gh, _ = actions(stale=False, guards_fail=True)
    assert done.returncode == 1
    assert gh["state"] == "OPEN" and not any("pr reopen" in x for x in gh["log"])
    assert "'guards' did not pass" in gh["comments"][0]


def test_a_fresh_record_merges_as_today(actions):
    done, gh, _ = actions(stale=False)
    assert done.returncode == 0, done.stdout + done.stderr
    assert gh["state"] == "MERGED" and not any("pr reopen" in x for x in gh["log"])


def test_someone_elses_commit_on_the_branch_no_rebuild_no_merge(actions, origin):
    def foreign(bare_dir, outputs):
        tmp = Path(bare_dir).parent / "foreign"
        git(Path(bare_dir).parent, "clone", "-q", "-b", "doc/b05o-merged", str(bare_dir), str(tmp))
        commit(tmp, "not the run's", {"y.txt": "2\n"})
        git(tmp, "push", "-q", "origin", "doc/b05o-merged")
    done, gh, _ = actions(setup=foreign)
    assert done.returncode == 1
    assert gh["state"] == "OPEN" and not any("pr reopen" in x for x in gh["log"])
    assert "not" in gh["comments"][0] and "the commit this run pushed" in gh["comments"][0]


def test_a_tip_that_already_holds_the_record_closes_the_pull_request_green(actions, origin):
    def by_hand(bare_dir, outputs):
        tmp = Path(bare_dir).parent / "hand"
        git(Path(bare_dir).parent, "clone", "-q", "-b", "v2-build", str(bare_dir), str(tmp))
        write_record(tmp)
        git(tmp, "push", "-q", "origin", "v2-build")
    done, gh, _ = actions(setup=by_hand)
    assert done.returncode == 0, done.stdout + done.stderr
    assert gh["state"] == "CLOSED" and not any("pr merge" in x for x in gh["log"])


def test_a_failed_reopen_leaves_it_for_the_founder(actions):
    done, gh, _ = actions(reopen_fails=True)
    assert done.returncode == 1
    assert len(gh["comments"]) == 1 and "reopen" in gh["comments"][0]
    assert not any("pr merge" in x for x in gh["log"])


def test_two_neighbouring_records_both_end_up_recorded(actions, origin):
    """B43's record merges while B05O's waits: B05O's then conflicts on the next row."""
    def b43_recorded(bare_dir, outputs):
        tmp = Path(bare_dir).parent / "b43"
        git(Path(bare_dir).parent, "clone", "-q", "-b", "v2-build", str(bare_dir), str(tmp))
        write_record(tmp, "B43", "2026-12-30 04:49")
        git(tmp, "push", "-q", "origin", "v2-build")
    bare, _ = origin
    done, _, _ = actions(setup=b43_recorded)
    assert done.returncode == 0, done.stdout + done.stderr
    ledger = show(bare, tip_of(bare), LEDGER)
    assert "| B05O | line caps | 2026-12-30 04:48 |" in ledger and "| B43 | screening | 2026-12-30 04:49 |" in ledger


def test_the_job_has_120_minutes_and_each_wait_30():
    job = yaml.safe_load(WORKFLOW.read_text())["jobs"]["record"]
    assert job["timeout-minutes"] == 120
    assert 'WAIT_SECONDS:-1800' in step("Merge the record, or leave it for the founder")


def test_the_trigger_token_is_in_two_steps_only():
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["record"]["steps"]
    holders = [s["name"] for s in steps if "CODEX_TRIGGER_TOKEN" in json.dumps(s.get("env", {}))]
    assert holders == ["Open the record pull request", "Merge the record, or leave it for the founder"]



def test_a_conflict_with_no_checks_is_rebuilt_at_once(actions, origin):
    """Codex P1 on #281: a conflicting head gets no checks at all; the conflict alone
    sends it to the rebuild, without waiting out the 30 minutes for checks."""
    def b43_recorded(bare_dir, outputs):
        tmp = Path(bare_dir).parent / "b43"
        git(Path(bare_dir).parent, "clone", "-q", "-b", "v2-build", str(bare_dir), str(tmp))
        write_record(tmp, "B43", "2026-12-30 04:49")
        git(tmp, "push", "-q", "origin", "v2-build")
    bare, _ = origin
    done, gh, _ = actions(setup=b43_recorded, no_checks_on_conflict=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert gh["state"] == "MERGED" and sum("pr reopen" in x for x in gh["log"]) == 1
    assert sum(x.startswith("pr checks") for x in gh["log"]) < 10  # no 60-second wait (WAIT_SECONDS)
    ledger = show(bare, tip_of(bare), LEDGER)
    assert "| B05O | line caps | 2026-12-30 04:48 |" in ledger and "| B43 | screening | 2026-12-30 04:49 |" in ledger


def test_a_checkout_older_than_the_helper_still_rebuilds(actions, origin):
    """Codex P1 on #281: a retry for a build merged before B04J checks out a merge commit
    without record_refresh.py; the helper comes from v2-build's tip instead."""
    _, work = origin

    def old_checkout(bare_dir, outputs):
        (work / "v2/tools/loop/record_refresh.py").unlink()
    done, gh, _ = actions(setup=old_checkout)
    assert done.returncode == 0, done.stdout + done.stderr
    assert gh["state"] == "MERGED" and sum("pr reopen" in x for x in gh["log"]) == 1

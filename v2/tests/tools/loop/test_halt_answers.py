"""B05W known answers: halt answers that do what they say.

Found on #146 (B20), 21 Dec 2026. At tick 3 of 3 the founder answered (a), "build
goes to review as is"; the loop cleared the halt to ``building`` and at once halted
again on "all 3 ticks used". Then "Spec change: give this build one more tick"
could not be written, because the ladder fixes ``ticks`` per size.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import branch_ops
import chain
import facts as facts_mod
import ladder as ladder_mod
import pytest
from chain import Facts, Pull, decide
from conftest import FIXTURES
from facts import Build, Gate
from lock import GitPushRefs

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")  # B05V

REPO_ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "v2-agent-build.yml"
OWNER = "vedantgautam1"
HEAD = "a" * 40
HEAD_DATE = "2026-12-21T17:00:00Z"
LATER = "2026-12-21T18:00:00Z"
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}

# B20's options exactly as written (claude/b20 at 44846f4).
B20_OPTIONS = (
    ("(a) Founder accepts the 15-file count as within the build's intent (the 3 record files are "
    "not counted against the cap); build goes to review as is."),
    ("(b) Builder merges the two new test files (test_touchstone_te.py into test_touchstones.py) so "
    "the pull request changes 14 files; needs one more tick, which the build does not have, so the "
    "founder must grant it."),
    ("(c) Founder re-sizes B20 in the ladder and blueprint to allow 15 files (spec amendment via "
    "amend-spec)."),
)
B20_FIXED = (
    "Review: the 15-file count is within the build's intent; send it to review as is.",
    ("Spec change: give this build one more tick (extra_ticks: 1 on its ladder row), to merge the "
    "two new test files."),
    "Spec change: re-size B20 in the ladder and blueprint to allow 15 files.",
)
RECORD = "RECORD of an earlier halt and the founder's answer: option (a), Carry on."


# ------------------------------------------------------- 4. halt_option_problems

def test_b20s_options_as_written_have_three_problems():
    problems = branch_ops.halt_option_problems(B20_OPTIONS)
    assert len(problems) == 3
    a, b, c = problems
    assert a.startswith("(a)") and "letter" in a and "Review: " in a
    assert b.startswith("(b)") and "letter" in b and "tick" in b and "Spec change: " in b
    assert c.startswith("(c)") and "letter" in c
    for word in ("ladder", "blueprint", "spec", "amend"):
        assert word in c, word
    assert "Spec change: " in c


def test_b20s_options_rewritten_have_none():
    assert branch_ops.halt_option_problems(B20_FIXED) == []


@pytest.mark.parametrize("options", [branch_ops.TICK_OPTIONS, (branch_ops.CONFLICT_OPTION,)])
def test_the_loops_own_options_have_none(options):
    assert branch_ops.halt_option_problems(options) == []


@pytest.mark.parametrize("label", ["(a) ", "a) ", "a. ", "B) "])
def test_a_letter_label_is_a_problem(label):
    assert len(branch_ops.halt_option_problems([f"{label}Carry on without it."])) == 1


@pytest.mark.parametrize("text", ["", "   "])
def test_an_empty_option_is_one_problem(text):
    assert len(branch_ops.halt_option_problems([text, "Carry on."])) == 1


def test_record_entries_are_ignored():
    assert branch_ops.halt_option_problems([RECORD, "(z) RECORD-like but a choice"]) != []
    assert branch_ops.halt_option_problems(["Carry on.", RECORD]) == []


@pytest.mark.parametrize("text", [
    "Amend check 2 to compare the factor.",
    "Change the spec so check 2 is dropped.",
    "Add the file to touches.",
    "Let it modify the old test (may_modify_tests).",
    "Give it two more ticks.",
    "Resize it to M.",
])
def test_a_spec_change_without_its_prefix_is_a_problem(text):
    assert len(branch_ops.halt_option_problems([text])) == 1
    assert branch_ops.halt_option_problems([branch_ops.SPEC_CHANGE + text]) == []


@pytest.mark.parametrize("text", ["Send it to review as is.", "Put it up for review."])
def test_going_to_review_needs_the_review_prefix(text):
    assert len(branch_ops.halt_option_problems([text])) == 1
    assert branch_ops.halt_option_problems([branch_ops.REVIEW + text]) == []


def test_ordinary_words_are_not_spec_words():
    assert branch_ops.halt_option_problems(["A special case: carry on with the spectral test."]) == []


def test_tick_options_say_what_to_write():
    assert branch_ops.TICK_OPTIONS == (
        "Spec change: give this build one more tick (extra_ticks: 1 on its ladder row).",
        "Spec change: give this build two more ticks (extra_ticks: 2 on its ladder row).",
    )


# ------------------------------------------------------------- real git helpers

BUILD, BRANCH = "B99", "claude/b99"
STATUS = f"docs/v2/build/status/{BUILD}.json"


def git(repo: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, **IDENTITY}, check=False)
    assert run.returncode == 0, f"git {' '.join(args)}: {run.stderr}"
    return run.stdout.strip()


def make(tmp_path: Path, status: dict) -> tuple[Path, Path]:
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    (work / "a.txt").write_text("one\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    git(work, "checkout", "-q", "-b", BRANCH)
    (work / STATUS).parent.mkdir(parents=True)
    (work / STATUS).write_text(json.dumps(status, indent=2) + "\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B99: halted\n\nChronos-Role: builder")
    git(work, "push", "-q", "origin", BRANCH)
    git(work, "checkout", "-q", "v2-build")
    return origin, work


def status(state: str = "halted", options=B20_FIXED, ticks: int = 3) -> dict:
    return {"build": BUILD, "state": state, "ticks": ticks, "head": None,
            "halt_reason": "Size overrun: 15 files against the M cap of 14." if state == "halted" else None,
            "halt_options": list(options) if state == "halted" else []}


def status_on(origin: Path) -> dict:
    return json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))


def tip(origin: Path) -> str:
    return git(origin, "rev-parse", f"refs/heads/{BRANCH}")


# ---------------------------------------------------------- 2. clear(review=…)

def test_a_review_answer_is_recorded_first_and_leaves_ticks(tmp_path):
    origin, work = make(tmp_path, status())
    branch_ops.clear(work, BUILD, head=tip(origin), letter="a", session="t", review=True)
    after = status_on(origin)
    assert (after["state"], after["ticks"], after["halt_reason"]) == ("building", 3, None)
    assert re.match(r"RECORD of the halt and the founder's answer, .*: option \(a\), Review: ",
                    after["halt_options"][0])
    assert GitPushRefs(work).read("refs/heads/lock/b99") is None


def test_review_true_on_an_option_that_is_not_a_review_writes_nothing(tmp_path):
    origin, work = make(tmp_path, status())
    before = tip(origin)
    with pytest.raises(branch_ops.BranchOpsError, match="Review: "):
        branch_ops.clear(work, BUILD, head=before, letter="b", session="t", review=True)
    assert tip(origin) == before


# --------------------------------------------------------------- 5. halt_ticks

def test_halt_ticks_refuses_a_bad_option_and_commits_nothing(tmp_path):
    origin, work = make(tmp_path, status(state="building", ticks=3))
    before = tip(origin)
    with pytest.raises(branch_ops.BranchOpsError, match="letter"):
        branch_ops.halt_ticks(work, BUILD, head=before, why="its last round left it unfinished",
                              ticks_allowed=3, session="t", options=("(a) Carry on.",))
    assert tip(origin) == before


def test_halt_ticks_writes_the_tick_options(tmp_path):
    origin, work = make(tmp_path, status(state="building", ticks=3))
    branch_ops.halt_ticks(work, BUILD, head=tip(origin), why="x", ticks_allowed=3, session="t")
    after = status_on(origin)
    assert after["state"] == "halted"
    assert tuple(branch_ops.lettered(after["halt_options"])) == branch_ops.TICK_OPTIONS


# --------------------------------------------------------------- 6. check-halt

def _check_halt(tmp_path: Path, payload: dict) -> tuple[int, str]:
    path = tmp_path / "status.json"
    path.write_text(json.dumps(payload))
    done = subprocess.run(["python3", "-I", str(REPO_ROOT / "v2/tools/loop/branch_ops.py"), "check-halt",
                           str(path)], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout + done.stderr


def test_check_halt_fails_on_b20s_options_as_written(tmp_path):
    code, out = _check_halt(tmp_path, status(options=B20_OPTIONS))
    assert code == 1
    assert out.count("(a)") >= 1 and "(b)" in out and "(c)" in out


@pytest.mark.parametrize("payload", [status(options=B20_FIXED), status(state="building"),
                                     status(state="needs_review")])
def test_check_halt_passes_a_good_halt_and_any_other_state(tmp_path, payload):
    code, out = _check_halt(tmp_path, payload)
    assert code == 0, out


# ------------------------------------------------------------- 2, 3, 7. chain

def pull(**over) -> Pull:
    base = {"number": 146, "build": "B20", "head": HEAD, "state": "halted", "ticks": 3,
            "ticks_allowed": 3, "checks": GREEN, "codex": "completed", "blocking": 0,
            "asked_since_head": False, "notices": frozenset(), "size": "M",
            "reason": "Size overrun: 15 files against the M cap of 14.", "options": B20_FIXED,
            "answers": (), "head_date": HEAD_DATE, "url": "https://github.com/o/r/pull/146"}
    base.update(over)
    return Pull(**base)


def answer(letter: str) -> dict:
    return {"login": OWNER, "association": "OWNER", "body": f"/answer {letter}", "created_at": LATER}


def decided(p: Pull):
    return decide(Facts(halt_open=False, agent_build_active=False, pulls=(p,)))


def test_a_review_answer_clears_for_review():
    step = decided(pull(answers=(answer("a"),)))
    assert (step.kind, step.letter, step.review) == ("CLEAR", "a", True)


def test_a_plain_answer_clears_without_review():
    options = ("Carry on without the third library.", *B20_FIXED[1:])
    step = decided(pull(options=options, answers=(answer("a"),)))
    assert (step.kind, step.review) == ("CLEAR", False)


def test_a_spec_change_answer_still_dispatches_amend_spec():
    step = decided(pull(answers=(answer("b"),)))
    assert (step.kind, step.mode) == ("DISPATCH", "amend-spec")


def test_a_malformed_halt_gets_its_problems_and_no_answer_is_acted_on():
    step = decided(pull(options=B20_OPTIONS, answers=(answer("c"),)))
    assert step.kind == "NOTIFY"
    assert step.notice == "halt-malformed"
    assert "(a)" in step.text and "(b)" in step.text and "(c)" in step.text
    assert step.letter is None


def test_a_malformed_halt_without_an_answer_gets_the_same_notice():
    step = decided(pull(options=B20_OPTIONS))
    assert (step.kind, step.notice) == ("NOTIFY", "halt-malformed")


# -------------------------------------------------------------- 1, 9. next_action

NOW = datetime(2026, 12, 21, 18, 0, tzinfo=UTC)
PHASE0 = ("B01", "B01A", "B02", "B03", "B04", "B05")


def _ladder(tmp_path: Path, extra: int | None = None):
    text = (FIXTURES / "ladder_a.yaml").read_text()
    if extra is not None:
        old = "size: M, model: opus, who: loop, ticks: 3, needs: [G1], spec: specs/B06-stats-core.md}"
        assert text.count(old) == 1
        text = text.replace(old, old.replace("ticks: 3,", f"ticks: 3, extra_ticks: {extra},"))
    path = tmp_path / "ladder.yaml"
    path.write_text(text)
    return ladder_mod.load(path)


def _next(ladder, **build):
    builds = {**{i: Build(done=True) for i in PHASE0}, "B06": Build(branch=True, **build)}
    gates = {g: Gate(on_main=True, on_base=True) for g in ("G0", "G1")}
    from next_action import decide as next_decide
    return next_decide(ladder, facts_mod.Facts(builds=builds, gates=gates), NOW)


def test_the_first_round_after_a_clear_runs_at_the_limit(tmp_path):
    action = _next(_ladder(tmp_path), state="building", ticks=3, cleared=True)
    assert (action.kind, action.id) == ("RESUME_BUILD", "B06")


def test_a_builder_commit_after_the_clear_meets_the_limit_again(tmp_path):
    action = _next(_ladder(tmp_path), state="building", ticks=3, cleared=False)
    assert (action.kind, action.id) == ("HALT", "B06")


def test_extra_ticks_raise_the_allowance(tmp_path):
    ladder = _ladder(tmp_path, extra=1)
    assert ladder.get("B06").allowed == 4
    assert _next(ladder, state="building", ticks=3).kind == "RESUME_BUILD"
    assert _next(ladder, state="building", ticks=4).kind == "HALT"


@pytest.mark.parametrize("bad", ["0", "-1", '"1"', "true"])
def test_extra_ticks_must_be_a_positive_integer(tmp_path, bad):
    text = (FIXTURES / "ladder_a.yaml").read_text().replace(
        "ticks: 3, needs: [G1], spec: specs/B06-stats-core.md}",
        f"ticks: 3, extra_ticks: {bad}, needs: [G1], spec: specs/B06-stats-core.md}}")
    path = tmp_path / "ladder.yaml"
    path.write_text(text)
    with pytest.raises(ladder_mod.LadderError, match="extra_ticks"):
        ladder_mod.load(path)


def test_without_extra_ticks_the_allowance_is_the_sizes(tmp_path):
    assert _ladder(tmp_path).get("B06").allowed == 3


# ---------------------------------------------- the facts: is the newest commit the clear?

def test_the_newest_commit_being_the_clear_is_read_from_git(tmp_path):
    origin, work = make(tmp_path, status())
    git(work, "fetch", "-q", "origin")
    assert facts_mod.newest_is_clear(facts_mod._git, work, BRANCH, BUILD) is False
    branch_ops.clear(work, BUILD, head=tip(origin), letter="a", session="t")
    git(work, "fetch", "-q", "origin")
    assert facts_mod.newest_is_clear(facts_mod._git, work, BRANCH, BUILD) is True
    git(work, "checkout", "-q", BRANCH)
    git(work, "reset", "-q", "--hard", f"origin/{BRANCH}")
    (work / "b.txt").write_text("work\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B99: step 4\n\nChronos-Role: builder")
    git(work, "push", "-q", "origin", BRANCH)
    git(work, "fetch", "-q", "origin")
    assert facts_mod.newest_is_clear(facts_mod._git, work, BRANCH, BUILD) is False


def test_the_newest_commit_is_not_a_clear_when_there_is_no_branch(tmp_path):
    _, work = make(tmp_path, status())
    assert facts_mod.newest_is_clear(facts_mod._git, work, "claude/b98", "B98") is False


# ------------------------------------------- 9. codex_runner reads the same allowance

def test_the_chains_pull_takes_its_allowance_from_the_ladder_entry(tmp_path, monkeypatch):
    entry = _ladder(tmp_path, extra=2).get("B06")
    payload = json.dumps(status(state="needs_review", ticks=3) | {"build": "B06"})
    def gh(*args):
        url = args[-1]
        if "contents/" in url:
            return payload
        if "check-runs" in url:
            return json.dumps({"check_runs": []})
        return json.dumps({"commit": {"committer": {"date": HEAD_DATE}}})
    monkeypatch.setattr(chain, "_gh", gh)
    monkeypatch.setattr(chain, "_items", lambda repo, path: [])
    monkeypatch.setattr(chain, "review_threads", lambda repo, number: [])
    pr = {"number": 9, "head": {"sha": HEAD}, "html_url": ""}
    assert chain._pull("o/r", pr, entry).ticks_allowed == 5


# ------------------------------------------------------------------- 8. the workflow

def _steps() -> list[str]:
    return re.findall(r"^      - name: (.+)$", WORKFLOW.read_text(), re.MULTILINE)


def test_the_check_step_comes_right_after_build_with_its_condition():
    names = _steps()
    assert names[names.index("Build") + 1] == "Check the halt's options"
    text = WORKFLOW.read_text()
    build_if = re.search(r"- name: Build\n        id: build\n        if: (.+)\n", text).group(1)
    block = text[text.index("- name: Check the halt's options"):]
    block = block[:block.index("\n      - name: ", 10)]
    assert f"if: {build_if}\n" in block
    assert "branch_ops.py\" check-halt" in block or "branch_ops.py check-halt" in block


def test_the_prompt_names_the_three_kinds_and_forbids_letter_labels():
    text = WORKFLOW.read_text()
    assert "`Spec change: `" in text and "`Review: `" in text
    assert "never starts with its own letter" in text
    assert "check-halt" in text
    assert "extra_ticks" in text


def test_the_prompt_compares_ticks_with_the_allowance_not_the_spec():
    text = WORKFLOW.read_text()
    assert "with the spec's `ticks`" not in text
    assert text.count("plus its `extra_ticks`") >= 2


# ----------------------------- review round 1 (Codex on #171): P2, the resize matcher

@pytest.mark.parametrize("text", ["Carry on with the existing resistance calculation.",
                                  "Keep the residual check as it is."])
def test_words_that_only_start_like_resize_are_not_spec_words(text):
    assert branch_ops.halt_option_problems([text]) == []


@pytest.mark.parametrize("word", ["resize", "re-size", "resizes", "re-sized", "resizing"])
def test_resize_and_its_forms_are_spec_words(word):
    assert len(branch_ops.halt_option_problems([f"Carry on, but {word} it."])) == 1


# --------------- review round 1 (Codex on #171): P1, the Review: signal survives the sync

def _review_cleared_then_synced(tmp_path: Path) -> tuple[Path, Path, str]:
    """Codex's case: a Review: answer clears the halt, v2-build moves, the round's sync merges."""
    origin, work = make(tmp_path, status())
    branch_ops.clear(work, BUILD, head=tip(origin), letter="a", session="t")
    cleared = tip(origin)
    git(work, "checkout", "-q", "v2-build")
    (work / "moved.txt").write_text("v2-build moved\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "v2-build moves on")
    git(work, "push", "-q", "origin", "v2-build")
    assert branch_ops.sync(work, BUILD, "build", session="t") == "merged"
    assert git(work, "log", "-1", "--format=%s").startswith("Merge v2-build")
    return origin, work, cleared


def test_the_review_signal_survives_the_sync_merge(tmp_path):
    _, work, _ = _review_cleared_then_synced(tmp_path)
    assert branch_ops.review_resume(work, BUILD) == "a"


def test_the_review_signal_is_read_before_any_sync_too(tmp_path):
    origin, work = make(tmp_path, status())
    branch_ops.clear(work, BUILD, head=tip(origin), letter="a", session="t")
    git(work, "fetch", "-q", "origin")
    git(work, "checkout", "-q", "-B", BRANCH, f"origin/{BRANCH}")
    assert branch_ops.review_resume(work, BUILD) == "a"


def test_a_plain_answer_is_no_review_signal(tmp_path):
    options = ("Carry on without the third library.", *B20_FIXED[1:])
    origin, work = make(tmp_path, status(options=options))
    branch_ops.clear(work, BUILD, head=tip(origin), letter="a", session="t")
    git(work, "fetch", "-q", "origin")
    git(work, "checkout", "-q", "-B", BRANCH, f"origin/{BRANCH}")
    assert branch_ops.review_resume(work, BUILD) is None


def test_a_builder_commit_after_the_clear_ends_the_review_signal(tmp_path):
    _, work, _ = _review_cleared_then_synced(tmp_path)
    (work / "b.txt").write_text("work\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B99: step 4\n\nChronos-Role: builder")
    assert branch_ops.review_resume(work, BUILD) is None


def test_the_cli_prints_the_letter(tmp_path):
    _, work, _ = _review_cleared_then_synced(tmp_path)
    done = subprocess.run(["python3", "-I", str(REPO_ROOT / "v2/tools/loop/branch_ops.py"), "review-resume",
                           "--repo", str(work), "--build", BUILD], capture_output=True, text=True, check=False)
    assert (done.returncode, done.stdout.strip()) == (0, "a")


def _round(work: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text)
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B99: sent to review\n\nChronos-Role: builder")


def test_a_review_round_may_change_only_the_status_and_report(tmp_path):
    _, work, cleared = _review_cleared_then_synced(tmp_path)
    _round(work, {STATUS: json.dumps(status(state="needs_review")) + "\n",
                  f"docs/v2/build/reports/{BUILD}.md": "# B99\n\nSent to review on the founder's answer (a).\n"})
    assert branch_ops.review_round_problems(work, BUILD, cleared, "HEAD") == []


def test_a_review_round_that_changes_code_is_refused(tmp_path):
    _, work, cleared = _review_cleared_then_synced(tmp_path)
    _round(work, {STATUS: json.dumps(status(state="needs_review")) + "\n", "v2/src/x.py": "X = 2\n"})
    problems = branch_ops.review_round_problems(work, BUILD, cleared, "HEAD")
    assert problems == ["v2/src/x.py"]


def test_the_sync_merges_files_are_not_the_rounds(tmp_path):
    _, work, cleared = _review_cleared_then_synced(tmp_path)
    assert branch_ops.review_round_problems(work, BUILD, cleared, "HEAD") == []


def test_the_workflow_hands_the_session_the_signal_and_enforces_it():
    text = WORKFLOW.read_text()
    sync = text[text.index("- name: Bring the branch up to date"):]
    sync = sync[:sync.index("\n      - name: ", 10)]
    assert "review-resume" in sync and "review=" in sync and "before=" in sync
    assert "newest commit is the loop's" not in text
    assert "steps.sync.outputs.review" in text
    check = text[text.index("- name: Check the halt's options"):]
    check = check[:check.index("\n      - name: ", 10)]
    assert "review-round" in check and "steps.sync.outputs.before" in check


# ------------- review round 2 (Codex on #171): a tick grant adds to any earlier grant

def test_amend_spec_adds_a_grant_to_the_rows_existing_extra_ticks():
    text = WORKFLOW.read_text()
    amend = text[text.index("If the mode is amend-spec (B05M"):text.index("If the mode is review (B05P")]
    flat = " ".join(amend.split())
    assert "the number of ticks this answer adds" in flat
    assert "add it to the row's existing `extra_ticks` (0 if it has none)" in flat
    assert "never lower it" in flat

"""B05J: the loop's own automation jobs don't count as v2-build's checks."""

from __future__ import annotations

import facts
import pytest

CI = ("tests", "lint", "v1-oracle")
JOBS = ("chain", "build", "resolve", "record")  # v2-loop, v2-agent-build, v2-record-merge x2


def run(name, conclusion="success", status="completed"):
    return {"name": name, "status": status, "conclusion": conclusion}


def checks(*runs):
    return facts._checks(lambda path, repo: {"check_runs": list(runs)}, "o/r", "a" * 40)


def green_ci():
    return [run(n) for n in CI]


def test_2675bcb_exact_set_is_not_red():
    # v2-build at 2675bcb, 16 Dec: two v2-loop runs and agent-build #13's failed Docker pull.
    got = checks(run("chain"), run("build", "failure"), run("chain"))
    assert got != "red"
    assert got == "pending"


def test_a_failed_tests_check_is_red():
    assert checks(run("chain"), run("tests", "failure"), run("lint"), run("v1-oracle")) == "red"


def test_a_cancelled_chain_check_is_not_red():
    assert checks(run("chain", "cancelled"), *green_ci()) == "green"


def test_a_cancelled_ci_check_is_still_red():
    assert checks(run("tests", "cancelled"), run("lint"), run("v1-oracle")) == "red"


@pytest.mark.parametrize("job", JOBS)
@pytest.mark.parametrize("conclusion", ["failure", "timed_out", "cancelled"])
def test_each_automation_job_alone_never_turns_ci_red(job, conclusion):
    assert checks(run(job, conclusion), *green_ci()) == "green"


@pytest.mark.parametrize("name", ["build-docs", "chain2", "Build", "records"])
def test_names_match_exactly_not_by_prefix_or_case(name):
    assert checks(run(name, "failure"), *green_ci()) == "red"


def test_a_running_automation_job_does_not_hold_ci_pending():
    assert checks(run("build", None, "in_progress"), *green_ci()) == "green"


def test_the_list_is_the_three_workflows_job_names():
    assert facts.AUTOMATION_JOBS == JOBS

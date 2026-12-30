"""B04I: a Claude usage limit is a wait, not a failure.

B22B's runs of 30 Dec 2026 stopped at Claude's limit. GitHub's log said only ``is_error: true``: the
action keeps Claude's own words in a file, so the loop re-ran the build into the same limit and told
the founder it had failed. The messages are the ones on code.claude.com/docs/en/errors, read 30 Dec.
"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import chain
import pytest
import usage_limit
import yaml
from chain import Facts

ROOT = Path(__file__).resolve().parents[4]
NOW = datetime(2026, 12, 30, 1, 54, 38, tzinfo=UTC)
RESET = datetime(2026, 12, 30, 5, 0, tzinfo=UTC)
FIVE_HOURS = "2026-12-30T06:54:38+00:00"
SECRET = "sk-ant-oat01-made-up-secret"
TITLE = "v2-agent-build build B22B"


def result(text: str = "", **over) -> dict:
    return {"type": "result", "subtype": "success", "is_error": True, "result": text, "total_cost_usd": 0, "modelUsage": {}, **over}


def event(status: str, resets: float | None = None) -> dict:
    return {"type": "rate_limit_event", "rate_limit_info": {"status": status, **({"resetsAt": resets} if resets else {})}}


def read(*messages: dict) -> str:
    return usage_limit.marker(json.dumps([{"type": "system", "subtype": "init"}, *messages], indent=2), NOW)


# --- reading the session's own output ---------------------------------------------------------------


@pytest.mark.parametrize(("messages", "until"), [
    ([result("You've hit your session limit · resets 3:45pm")], FIVE_HOURS),
    ([result("You've hit your weekly limit · resets Mon 12:00am")], FIVE_HOURS),
    ([result("You've hit your session limit · resets 3:45pm (UTC)")], "2026-12-30T15:45:00+00:00"),
    ([result("API Error: Request rejected (429)", api_error_status=429)], FIVE_HOURS),
    ([event("rejected", RESET.timestamp()), result("You've hit your Opus limit · resets 5am")], RESET.isoformat()),
    ([event("rejected", RESET.timestamp() * 1000), result("You've hit your session limit")], RESET.isoformat()),
    ([event("rejected", (NOW + timedelta(days=9)).timestamp()), result("x")], FIVE_HOURS),
    ([event("rejected", (NOW - timedelta(hours=1)).timestamp()), result("x")], FIVE_HOURS)])
def test_a_limit_gives_one_marker_with_its_reset_time(messages, until):
    assert read(*messages) == f"chronos-usage-limit until={until}"


@pytest.mark.parametrize(("messages", "line"), [
    ([result("OAuth token has expired", api_error_status=401, terminal_reason="api_error")],
     "chronos-model-error status=401 reason=api_error"),
    ([event("allowed_warning", RESET.timestamp()), result("boom")], "chronos-model-error status=none reason=success"),
    ([result(subtype="error_max_turns", errors=["too many"], terminal_reason="max_turns")],
     "chronos-model-error status=none reason=max_turns"),
    ([result("You've used 85% of your session limit · resets 3:45pm", is_error=False)],
     "chronos-model-error status=none reason=success"),
    ([], "chronos-model-error status=none reason=no-result")])
def test_anything_else_is_an_error_line_and_no_limit(messages, line):
    assert read(*messages) == line


@pytest.mark.parametrize("text", ["", "not json", "{", "3"])
def test_an_unreadable_file_is_no_limit(text):
    assert usage_limit.marker(text, NOW) == "chronos-model-error status=none reason=no-result"


def test_lines_of_json_are_read_too():
    text = "\n".join(json.dumps(m) for m in (event("rejected", RESET.timestamp()), result("x")))
    assert usage_limit.marker(text, NOW) == f"chronos-usage-limit until={RESET.isoformat()}"


# --- the workflow's step --------------------------------------------------------------------------------


def _steps() -> list[dict]:
    return yaml.safe_load((ROOT / ".github/workflows/v2-agent-build.yml").read_text())["jobs"]["build"]["steps"]


def _step() -> dict:
    return next(s for s in _steps() if "usage_limit.py" in s.get("run", ""))


def test_the_step_runs_only_when_build_failed_and_holds_no_token():
    names = [s.get("name") for s in _steps()]
    assert names.index(_step()["name"]) > names.index("Build")
    assert "always()" in _step()["if"] and "steps.build.outcome == 'failure'" in _step()["if"]
    assert not [v for v in _step().get("env", {}).values() if "token" in str(v).lower() or "secrets" in str(v).lower()]
    assert not usage_limit.LIMIT.search(json.dumps(_step())), "GitHub prints the step's text into the log chain.py reads"


@pytest.mark.parametrize("named", [True, False])
def test_the_step_prints_the_marker_and_nothing_of_the_file(tmp_path, named):
    out = tmp_path / "claude-execution-output.json"
    out.write_text(json.dumps([{"type": "assistant", "message": SECRET},
                               result(f"You've hit your session limit {SECRET}", terminal_reason=SECRET)]))
    (tmp_path / "git").write_text('#!/bin/sh\n[ "$1" = show ] && cat "${2#abc:}"\n')  # `git show abc:<path>`, from this tree
    (tmp_path / "git").chmod(0o755)
    done = subprocess.run(["bash", "-c", _step()["run"]], cwd=ROOT, capture_output=True, text=True, check=False,
                          env={**os.environ, "RUNNER_TEMP": str(tmp_path), "GITHUB_SHA": "abc", "PATH": f"{tmp_path}:{os.environ['PATH']}",
                               "EXECUTION_FILE": str(out) if named else ""})
    assert done.returncode == 0, done.stderr
    assert SECRET not in done.stdout + done.stderr
    assert chain.MODEL_LIMIT.findall(done.stdout), done.stdout
    out.write_text(json.dumps([result("no", terminal_reason=SECRET, api_error_status=SECRET)]))
    assert SECRET not in usage_limit.marker(out.read_text(), NOW)


# --- what the loop does with it ---------------------------------------------------------------------------


class GitHub:
    """v2-agent-build's runs, and the log of each run's every attempt."""

    def __init__(self, monkeypatch, *runs: tuple[int, datetime, list[str]]):
        self.runs = {i: (ended, logs) for i, ended, logs in runs}
        monkeypatch.setattr(chain, "_gh", self)

    def __call__(self, *args) -> str:
        path = args[1]
        if "/workflows/" in path:
            return json.dumps({"workflow_runs": [
                {"id": i, "conclusion": "failure", "run_attempt": len(logs), "display_title": TITLE, "html_url": f"u{i}",
                 "updated_at": ended.isoformat()} for i, (ended, logs) in self.runs.items()]})
        if path.endswith("/logs"):
            run, attempt = path.split("/")[-2].split("-")
            return self.runs[int(run)][1][int(attempt) - 1]
        run = int(path.split("/runs/")[1].split("/")[0])
        attempt = path.split("/attempts/")[1].split("/")[0] if "/attempts/" in path else len(self.runs[run][1])
        return json.dumps({"jobs": [{"id": f"{run}-{attempt}", "conclusion": "failure",
                                     "steps": [{"name": "Build", "conclusion": "failure"}]}]})


LIMITED = f"echo until=<UTC>\n2026-12-30T01:54:39Z chronos-usage-limit until={RESET.isoformat()}\n##[error]result is_error:true"
BROKEN = "chronos-model-error status=401 reason=api_error\n##[error]result is_error:true"


def steps(now: datetime, log=()) -> list[tuple]:
    log = list(log)
    failed = chain.failed_runs("o/r", now, log, ("v2-agent-build.yml",))
    until = max((u for u in (chain.vendor_until(log, "claude"), *(r["until"] for r in failed)) if u), default=None)
    f = Facts(halt_open=False, agent_build_active=False, pulls=(), now=now, failed_runs=failed, claude_until=until)
    return [(s.kind, s.run, s.attempt) if s.kind == "RERUN" else (s.kind, s.notice) for s in chain.plan(f)]


def asked(made: str) -> dict:
    return {"action": "rerun", "made": made}


WAITED = {"action": "vendor-wait", "item": "claude", "until": RESET.isoformat()}


def test_b22b_replayed(monkeypatch):
    GitHub(monkeypatch, (1, NOW - timedelta(hours=2), [LIMITED]), (2, NOW - timedelta(hours=1), [LIMITED]), (3, NOW, [LIMITED, LIMITED]))
    assert steps(NOW) == steps(RESET - timedelta(minutes=1)) == []
    assert steps(RESET + timedelta(minutes=1)) == [("RERUN", "3", 2)]
    assert steps(RESET + timedelta(minutes=1), [asked("3.2")]) == [], "asked for: wait for GitHub"
    assert steps(RESET + timedelta(minutes=1), [asked("3.1")]) == [("RERUN", "3", 2)]
    assert steps(RESET + timedelta(minutes=1), [asked("3")]) == [("RERUN", "3", 2)], "an old line was the first attempt's"


def test_another_failure_after_a_limited_attempt_still_gets_its_one_retry(monkeypatch):
    GitHub(monkeypatch, (3, NOW, [LIMITED, BROKEN]))
    assert steps(RESET, [asked("3.1")]) == steps(RESET, [asked("3")]) == [("RERUN", "3", 2)]
    GitHub(monkeypatch, (3, NOW, [LIMITED, BROKEN, BROKEN]))
    assert steps(RESET, [asked("3.1"), asked("3.2")]) == [("NOTIFY", "run-failed")]


def test_an_authentication_error_is_a_failure_as_today(monkeypatch):
    GitHub(monkeypatch, (3, NOW, [BROKEN]))
    assert steps(NOW) == [("RERUN", "3", 1)]
    GitHub(monkeypatch, (3, NOW, [BROKEN, BROKEN]))
    assert steps(NOW, [asked("3")]) == [("NOTIFY", "run-failed")]
    [run] = chain.failed_runs("o/r", NOW, [], ("v2-agent-build.yml",))
    assert "status=401 reason=api_error" in chain.failed_run_text(run, "someone"), "the notice says something"


def test_a_refused_rerun_of_a_limited_run_is_told(monkeypatch):
    GitHub(monkeypatch, (3, NOW, [LIMITED]))
    assert steps(RESET, [{"action": "rerun-refused", "made": "3.1"}]) == [("NOTIFY", "run-failed")]


def test_a_weekly_limit_outlasts_the_day_a_failed_run_is_remembered(monkeypatch):
    week = NOW + timedelta(days=4)
    GitHub(monkeypatch, (3, NOW, [LIMITED.replace(RESET.isoformat(), week.isoformat())]))
    log = [{**WAITED, "until": week.isoformat()}]
    assert steps(NOW + timedelta(days=3), log) == []
    assert steps(week + timedelta(minutes=5), log) == [("RERUN", "3", 1)]
    GitHub(monkeypatch, (3, NOW, [BROKEN]))
    assert steps(week + timedelta(minutes=5), log) == [], "any other failure is history after a day"


def test_a_limited_director_run_waits_for_the_reset_too():
    run = {"id": "9", "workflow": "v2-director", "title": "v2-director", "attempt": 1, "failures": 0, "url": "", "rerun": False,
           "refused": False, "step": "Decide", "error": "", "until": RESET.isoformat()}
    f = Facts(halt_open=False, agent_build_active=False, pulls=(), now=NOW, failed_runs=(run,), claude_until=RESET.isoformat())
    assert chain.plan(f) == (), "or it would be re-run into the same limit every ten minutes"
    assert [s.kind for s in chain.plan(dataclasses.replace(f, now=RESET))] == ["RERUN"]


def test_the_loop_logs_the_attempt_and_reruns_the_run(tmp_path):
    run = next(s["run"] for s in yaml.safe_load((ROOT / ".github/workflows/v2-loop.yml").read_text())["jobs"]["chain"]["steps"]
               if "RERUN)" in s.get("run", ""))
    part = run[run.index("RERUN)") + len("RERUN)"):]
    part = part[part.index('if [ -z "$pr" ]'):part.index("did=")]
    for attempt, made in ((2, "3.2"), ("", "3")):
        out = tmp_path / f"out{attempt}"
        script = (f'set -euo pipefail\nfield() {{ case "$1" in run) echo 3 ;; attempt) echo "{attempt}" ;; esac; }}\n'
                  'gh() { echo "gh $*" >> "$OUT"; }\nlog_step() { echo "log $1 $2" >> "$OUT"; }\nR=o/r; pr=""\n'
                  f"for _ in 1; do\n{part}\ndone")
        subprocess.run(["bash", "-c", script], check=True, env={**os.environ, "OUT": str(out)})
        assert out.read_text().splitlines() == ["gh run rerun 3 --repo o/r --failed", f"log rerun {made}"]


@pytest.mark.parametrize("day", [3, 5, 6])
def test_a_wait_from_last_month_is_still_read(tmp_path, monkeypatch, day):
    """Codex P1 on #275: a limit of 31 December that resets on 5 January was forgotten on the 3rd."""
    ended, reset = datetime(2026, 12, 31, 8, tzinfo=UTC), datetime(2027, 1, 5, 12, tzinfo=UTC)
    (tmp_path / "2026-12.jsonl").write_text(json.dumps({**WAITED, "until": reset.isoformat()}) + "\n")
    (tmp_path / "gh").write_text(f'#!/bin/sh\nfor a in "$@"; do case "$a" in *contents/log/*) f="${{a##*/}}"; f="{tmp_path}/${{f%%\\?*}}"\n'
                                 '[ -f "$f" ] && exec cat "$f"; echo "HTTP 404" >&2; exit 1 ;; esac; done\n')
    (tmp_path / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    now = datetime(2027, 1, day, 11, tzinfo=UTC)
    log = chain.recent_log("o/r", now)
    assert chain.vendor_until(log, "claude") == reset.isoformat()
    GitHub(monkeypatch, (3, ended, [LIMITED.replace(RESET.isoformat(), reset.isoformat())]))
    assert steps(now, log) == ([] if now < reset else [("RERUN", "3", 1)])

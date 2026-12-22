"""B05Y known answers: Codex's sandbox on the VPS.

B22's first round (22 Dec) failed safely. Ubuntu 24.04's user-namespace restriction kept
Codex's bubblewrap sandbox from starting, and ``codex exec`` can't answer the approval
requests that followed. The runner now pins approvals off and the network off in Codex's
command, and checks that the sandbox starts before it claims anything or spends a tick.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import codex_runner as cr
import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
HANDBOOK = REPO_ROOT / "docs" / "v2" / "build" / "HANDBOOK.md"
SIGNED_IN = "Logged in using ChatGPT"
BROKEN = (1, "bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted\nmore\n")


# 1. The command.

def test_codex_exec_pins_approvals_off_and_no_network():
    argv = cr.codex_argv("/w")
    assert argv[:7] == ["sudo", "-n", "-u", "chronos-agent", "--", "codex", "exec"]
    assert argv[7:9] == ["--sandbox", "workspace-write"]
    pairs = [argv[i + 1] for i, a in enumerate(argv) if a == "-c"]
    assert 'approval_policy="never"' in pairs
    assert "sandbox_workspace_write.network_access=false" in pairs
    assert argv[-3:] == ["--cd", "/w", "-"]


@pytest.mark.parametrize("needle", [
    "danger-full-access", "--dangerously-bypass-approvals-and-sandbox", "--approve-for-me",
    "network_access=true", "--add-dir", "--full-auto",
])
def test_codex_exec_never_leaves_the_sandbox(needle):
    assert not any(needle in a for a in cr.codex_argv("/w"))


# 2. The sandbox check.

def test_a_sandbox_that_does_not_start_stops_the_run():
    why = cr.refusal({}, SIGNED_IN, halt_open=False, sandbox=BROKEN)
    assert why == ("Codex's sandbox doesn't start "
                   "('bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted'): no round.")


def test_a_sandbox_that_fails_silently_still_stops_the_run():
    assert "doesn't start ('nothing')" in cr.refusal({}, SIGNED_IN, halt_open=False, sandbox=(101, ""))


@pytest.mark.parametrize("sandbox", [None, (0, ""), (0, "inside-ok\n")])
def test_a_working_or_unchecked_sandbox_changes_nothing(sandbox):
    assert cr.refusal({"GH_TOKEN": "x"}, SIGNED_IN, halt_open=False, sandbox=sandbox) is None
    assert cr.refusal({}, SIGNED_IN, halt_open=True, sandbox=sandbox) == \
        "The emergency stop is in force: no round."


def test_the_key_and_the_sign_in_come_before_the_sandbox():
    assert "OPENAI_API_KEY" in cr.refusal({"OPENAI_API_KEY": "x"}, SIGNED_IN, halt_open=False,
                                          sandbox=BROKEN)
    assert "ChatGPT sign-in" in cr.refusal({}, "Not logged in", halt_open=False, sandbox=BROKEN)


def test_the_sandbox_comes_before_the_emergency_stop():
    assert "sandbox" in cr.refusal({}, SIGNED_IN, halt_open=True, sandbox=BROKEN)


def test_sandbox_status_runs_one_true_as_the_agent_with_the_clean_environment(monkeypatch, tmp_path):
    seen = {}

    def fake_run(argv, **kw):
        seen["argv"] = argv
        seen.update(kw)
        return subprocess.CompletedProcess(argv, 1, stdout="out\n", stderr="err\n")

    monkeypatch.setenv("GH_TOKEN", "github_pat_secret")
    monkeypatch.setattr(cr.subprocess, "run", fake_run)
    code, output = cr.sandbox_status(tmp_path)
    assert seen["argv"] == ["sudo", "-n", "-u", "chronos-agent", "--", "codex", "sandbox", "--", "true"]
    assert seen["env"] == cr.SUDO_ENV and "GH_TOKEN" not in seen["env"]
    assert seen["cwd"] == tmp_path
    assert seen["timeout"] == 60
    assert (code, output) == (1, "out\nerr\n")


def test_a_sandbox_check_that_hangs_counts_as_not_starting(monkeypatch, tmp_path):
    def fake_run(argv, **kw):
        raise subprocess.TimeoutExpired(argv, kw.get("timeout"))

    monkeypatch.setattr(cr.subprocess, "run", fake_run)
    code, output = cr.sandbox_status(tmp_path)
    assert code != 0 and "60" in output


def test_main_checks_the_sandbox_before_deciding_anything(monkeypatch, tmp_path, capsys):
    calls = []

    def fake_run(argv, **kw):
        calls.append(argv)
        if argv[5:7] == ["codex", "login"]:
            return subprocess.CompletedProcess(argv, 0, stdout=SIGNED_IN + "\n", stderr="")
        return subprocess.CompletedProcess(argv, 1, stdout=BROKEN[1], stderr="")

    def must_not_run(*a, **k):
        raise AssertionError("decided work although the sandbox doesn't start")

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(cr.subprocess, "run", fake_run)
    monkeypatch.setattr(cr.ladder_mod, "load", lambda *a, **k: [])
    monkeypatch.setattr(cr.chain, "gather", lambda *a, **k: type("F", (), {"halt_open": False})())
    monkeypatch.setattr(cr.next_action, "decide", must_not_run)
    monkeypatch.setattr(cr, "run_round", must_not_run)
    assert cr.main(["--repo", str(tmp_path)]) == 0
    assert ["sudo", "-n", "-u", "chronos-agent", "--", "codex", "sandbox", "--", "true"] in calls
    assert "Codex's sandbox doesn't start" in capsys.readouterr().out


# 3. The HANDBOOK.

def _section_2a() -> str:
    text = HANDBOOK.read_text()
    start = text.index("## 2A. Codex on the VPS")
    return text[start:text.index("## 3. When it halts", start)]


@pytest.mark.parametrize("line", [
    ("sudo install -m 0644 /usr/share/apparmor/extra-profiles/bwrap-userns-restrict "
    "/etc/apparmor.d/bwrap-userns-restrict"),
    "sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict",
    "sudo -u chronos-runner install -d -m 700 /var/lib/chronos-codex/.config",
    "sudo -u chronos-tester ls /var/lib/chronos-status-export",
    "sudo chmod 700 /home/chronos-agent/.codex",
    ("""sudo -u chronos-agent sh -c 'umask 077; printf "%s\\n" "approval_policy = \\"never\\"" """
    """"sandbox_mode = \\"workspace-write\\"" "" "[sandbox_workspace_write]" "network_access = false" """
    """> /home/chronos-agent/.codex/config.toml'"""),
    """sudo -H -u chronos-agent sh -c 'cd /tmp && codex sandbox -- sh -c "echo inside-ok"'""",
    ("""sudo -H -u chronos-agent sh -c 'cd /tmp && codex sandbox -- sh -c "getent hosts github.com """
    """|| echo no-network"'"""),
    ("sudo -H -u chronos-runner sh -c 'umask 0007; cd /var/lib/chronos-codex/repo && git checkout -q "
    "v2-build && uv sync -q --frozen --all-groups --directory v2'"),
])
def test_the_handbook_has_each_vps_step(line):
    assert f"   {line}\n" in _section_2a()


def test_step_1_installs_bubblewrap_and_the_apparmor_tools():
    section = _section_2a()
    step1 = section[section.index("1. **Install"):section.index("2. **Create the three users")]
    assert "bubblewrap apparmor-profiles apparmor-utils" in step1


def test_step_6_expects_the_emergency_stop_not_none():
    section = _section_2a()
    step6 = section[section.index("6. **Install the units"):section.index("7. **The dry run")]
    assert "The emergency stop is in force: no round." in step6
    assert "chronos-halt" in step6
    assert "the log ends `NONE: …`" not in step6


def test_the_dry_run_comes_before_the_timer():
    section = _section_2a()
    dry = section[section.index("7. **The dry run"):section.index("8. **Turn the timer on")]
    for needle in ("dryrun-ok.txt", "touch .git/probe", "/var/lib/chronos-codex/dryrun",
                   "rm -rf /var/lib/chronos-codex/dryrun", "systemd-run",
                   """-c 'approval_policy="never"' -c 'sandbox_workspace_write.network_access=false'"""):
        assert needle in dry
    assert "only after the dry run passes" in section[section.index("8. **Turn the timer on"):]

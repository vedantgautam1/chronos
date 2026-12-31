"""B05K Deliver 1: v2-agent-build runs the model the spec names.

The gate step's own script, read from the workflow file, is run against stub
specs with a stub ``gh`` on PATH (the halt check is its only ``gh`` call), and
its ``model`` output is read back. Plus: one ``--model`` in ``.github/``, fed by
the gate; the ladder and the Haiku agent file accept the third model.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import ladder as ladder_mod
import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "v2-agent-build.yml"
AGENTS_DIR = REPO_ROOT / ".claude" / "agents"
FIXTURES = Path(__file__).parent / "fixtures"


def _steps() -> list[dict]:
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["build"]["steps"]


def _step(step_id: str) -> dict:
    return next(s for s in _steps() if s.get("id") == step_id)


def _gate(tmp_path: Path, spec_text: str | None) -> tuple[dict[str, str], str]:
    """Run the gate step for build B99 with ``spec_text`` as its spec."""
    specs = tmp_path / "docs" / "v2" / "build" / "specs"
    specs.mkdir(parents=True)
    if spec_text is not None:
        (specs / "B99-a-test-build.md").write_text(spec_text)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text("#!/usr/bin/env bash\necho 0\n")  # no chronos-halt issue open
    gh.chmod(0o755)
    out = tmp_path / "github_output"
    out.write_text("")
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "BUILD": "B99",
        "MODE": "build",
        "GH_TOKEN": "stub",
        "GITHUB_REPOSITORY": "o/r",
        "GITHUB_OUTPUT": str(out),
    }
    run = subprocess.run(
        ["bash", "-c", _step("gate")["run"]], cwd=tmp_path, env=env,
        capture_output=True, text=True, check=False,
    )
    assert run.returncode == 0, run.stderr
    outputs = dict(line.split("=", 1) for line in out.read_text().splitlines() if "=" in line)
    return outputs, run.stdout + run.stderr


def _spec(model_line: str | None) -> str:
    lines = ["```yaml", "id: B99", 'title: "a test build"', "size: S"]
    if model_line is not None:
        lines.append(model_line)
    lines += ["who: loop", "ticks: 2", "```", "", "# B99", "", "model: sonnet  (prose, not the field)"]
    return "\n".join(lines) + "\n"


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("model: sonnet", "sonnet"),
        ("model: opus  # a comment", "opus"),
        ('model: "sonnet"', "sonnet"),
        ("model: haiku", "haiku"),
    ],
)
def test_a_valid_model_is_used(tmp_path, line, expected):
    outputs, log = _gate(tmp_path, _spec(line))
    assert outputs["model"] == expected
    assert "::notice::" not in log


@pytest.mark.parametrize("line", [None, "model: fable", "model: Sonnet"])
def test_a_missing_or_invalid_model_is_opus_with_a_notice(tmp_path, line):
    outputs, log = _gate(tmp_path, _spec(line))
    assert outputs["model"] == "opus"
    assert "::notice::" in log
    assert "B99-a-test-build.md" in log


def test_one_model_flag_in_github_fed_by_the_gate():
    flags = []
    for path in sorted((REPO_ROOT / ".github").rglob("*")):
        if path.is_file():
            flags += re.findall(r"--model\s+(\S+(?:\s+\S+\s+\}\})?)", path.read_text())
    # B04B: two flags. The gate's, and the director's lane, which is always the latest Opus. The
    # earlier-tests job runs this file beside the base's .github, where that lane may not exist
    # yet (the founder's decision, 27 Dec); test_director.py fails if it is ever missing.
    # B04C: a third, the drafter's step in the same lane, read the same way; test_drafter.py
    # fails if that step is ever missing.
    lane = REPO_ROOT / ".github/workflows/v2-director.yml"
    text = lane.read_text() if lane.exists() else ""
    assert flags == ["${{ steps.gate.outputs.model }}", *(["opus"] if text else []),
                     *(["opus"] if "drafter.py draft" in text else [])]


def test_the_prompt_names_the_gates_agent_file():
    prompt = _step("build")["with"]["prompt"]
    assert ".claude/agents/chronos-builder-${{ steps.gate.outputs.model }}.md" in prompt
    assert "chronos-builder-opus.md" not in prompt


def test_the_ladder_accepts_haiku_and_still_refuses_fable(tmp_path):
    assert set(ladder_mod.MODELS) == {"opus", "sonnet", "haiku"}
    text = (FIXTURES / "ladder_a.yaml").read_text()
    first = re.search(r"model: (opus|sonnet)", text)
    assert first, "the fixture has a model field"
    good = tmp_path / "good.yaml"
    good.write_text(text[: first.start()] + "model: haiku" + text[first.end():])
    assert any(e.model == "haiku" for e in ladder_mod.load(good))
    bad = tmp_path / "bad.yaml"
    bad.write_text(text[: first.start()] + "model: fable" + text[first.end():])
    with pytest.raises(ladder_mod.LadderError, match="allowed are"):
        ladder_mod.load(bad)


def _agent(name: str) -> tuple[dict, str]:
    text = (AGENTS_DIR / f"{name}.md").read_text()
    _, front, body = text.split("---\n", 2)
    return yaml.safe_load(front), body


def test_the_haiku_builder_file_matches_the_others():
    haiku_meta, haiku_body = _agent("chronos-builder-haiku")
    opus_meta, opus_body = _agent("chronos-builder-opus")
    assert haiku_body == opus_body
    assert haiku_meta["model"] == "haiku"
    assert haiku_meta["name"] == "chronos-builder-haiku"
    assert "haiku" in haiku_meta["description"].lower()
    assert set(haiku_meta) == set(opus_meta)

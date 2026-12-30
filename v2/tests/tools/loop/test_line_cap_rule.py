"""B05O — the builders' and reviewer's instructions follow V2-D54.

V2-D54 (locked 1 Dec, from G1): a build that goes over its line caps while
inside its tick budget records the overrun as a deviation and carries on; it
no longer halts. What still halts is running out of ticks and going over the
file cap (BLUEPRINT 2.7). These checks pin that the instructions the builders
and the reviewer read say so, and no longer say "size budget".
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
AGENTS_DIR = REPO_ROOT / ".claude" / "agents"

AGENTS_MD = REPO_ROOT / "AGENTS.md"
BUILDER_PROMPTS = tuple(
    AGENTS_DIR / f"chronos-builder-{model}.md" for model in ("opus", "sonnet", "haiku")
)
REVIEWER_PROMPT = AGENTS_DIR / "chronos-reviewer.md"

BUILDER_FILES = (AGENTS_MD, *BUILDER_PROMPTS)


def _text(path: Path) -> str:
    # Markdown wraps lines; join them so a phrase split over a line break still matches.
    return " ".join(path.read_text(encoding="utf-8").split())


@pytest.mark.parametrize("path", BUILDER_FILES, ids=lambda p: p.name)
def test_no_size_budget_halt(path: Path) -> None:
    assert "size budget" not in _text(path)


@pytest.mark.parametrize("path", BUILDER_FILES, ids=lambda p: p.name)
def test_line_cap_overrun_is_not_a_halt(path: Path) -> None:
    text = _text(path)
    assert "V2-D54" in text
    assert "line cap" in text


@pytest.mark.parametrize("path", BUILDER_FILES, ids=lambda p: p.name)
def test_file_cap_still_halts(path: Path) -> None:
    # The halt rule opens "Halt, don't improvise, when" (AGENTS.md) or
    # "Halt, do not improvise, when" (builder rule 10); its list of reasons
    # runs to the next "Halting".
    text = _text(path)
    start = text.index("Halt, d")
    end = text.index("Halting", start)
    assert "file cap" in text[start:end]


def test_reviewer_checks_line_cap_overruns() -> None:
    text = _text(REVIEWER_PROMPT)
    assert "V2-D54" in text
    assert "line cap" in text

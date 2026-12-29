"""B05Z Deliver 1-4: the Codex service fetches every branch; COMPONENTS.md and
BUILD_NOTES.md don't stop the two builders running side by side.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from facts import Build, Facts
from next_action import decide
from test_two_builders import load

ROOT = Path(__file__).resolve().parents[4]
UNIT = ROOT / "v2/tools/loop/vps/chronos-codex.service"
HANDBOOK = ROOT / "docs/v2/build/HANDBOOK.md"
FETCH_ALL = "ExecStartPre=/usr/bin/git fetch -q --prune origin +refs/heads/*:refs/remotes/origin/*"
DROP_IN = "/etc/systemd/system/chronos-codex.service.d/fetch-all.conf"
NOW = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)
FLIGHT = Build(state="building", ticks=1, branch=True)
SHARED = ["docs/v2/COMPONENTS.md", "docs/v2/BUILD_NOTES.md"]


def test_the_first_exec_start_pre_fetches_every_branch():
    pre = [ln for ln in UNIT.read_text().splitlines() if ln.startswith("ExecStartPre=")]
    assert pre[0] == FETCH_ALL
    fetches = [ln for ln in UNIT.read_text().splitlines() if "git fetch" in ln and not ln.startswith("#")]
    assert fetches == [FETCH_ALL], "exactly one fetch line, and none for v2-build alone"


def two(tmp, a, b):
    return load(tmp, [{"id": "B90", "touches": a}, {"id": "B91", "builder": "codex", "touches": b}])


def test_sharing_only_components_and_build_notes_both_start(tmp_path):
    lad = two(tmp_path, ["v2/src/a.py", *SHARED], ["v2/src/b.py", *SHARED])
    got = decide(lad, Facts(builds={"B90": FLIGHT}), NOW, builder="codex")
    assert (got.kind, got.id) == ("START_BUILD", "B91")
    back = decide(lad, Facts(builds={"B91": FLIGHT}), NOW)
    assert (back.kind, back.id) == ("START_BUILD", "B90")


def test_those_two_and_a_source_path_still_wait(tmp_path):
    lad = two(tmp_path, ["v2/src/a.py", *SHARED], ["v2/src/a.py", *SHARED])
    got = decide(lad, Facts(builds={"B90": FLIGHT}), NOW, builder="codex")
    assert got.kind == "NONE" and "it touches what B90 (claude) touches" in got.reason


def test_the_exemption_is_those_two_files_only(tmp_path):
    lad = two(tmp_path, ["docs/v2/CODEBASE.md"], ["docs/v2/CODEBASE.md"])
    got = decide(lad, Facts(builds={"B90": FLIGHT}), NOW, builder="codex")
    assert got.kind == "NONE"


def test_the_handbook_says_how_to_replace_the_drop_in():
    text = HANDBOOK.read_text()
    assert DROP_IN in text
    assert 'systemctl cat chronos-codex.service | grep -c "git fetch"' in text

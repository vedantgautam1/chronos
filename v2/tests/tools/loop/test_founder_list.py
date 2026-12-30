"""B04H (V2-D69): the founder's five things, written in two places that must agree.

``level3.yaml`` stops the script's merge; ``CODEOWNERS`` makes GitHub refuse one. Before this
build they differed: the data door, the fee files and the loop's own tests were on the list and
had no owner, so GitHub would have let a change to them through.
"""

from __future__ import annotations

from pathlib import Path

import levels
import pytest
from chain import codeowners

ROOT = Path(__file__).resolve().parents[4]
OWNERS = codeowners.CodeOwners((ROOT / ".github/CODEOWNERS").read_text())
LADDER, BLUEPRINT = "docs/v2/build/LADDER.yaml", "docs/v2/build/BLUEPRINT.md"
# The catch-all's own: v1, the root files, and files beside the package that would run code. Not on the list, still owned.
BESIDE = ("v2/conftest.py", "v2/src/conftest.py", "v2/src/sitecustomize.py", "v2/tools/new_tool.py")


def _files(*folders: str) -> list[str]:
    skip = {".venv", "__pycache__", ".ruff_cache", ".pytest_cache"}
    return sorted(str(p.relative_to(ROOT)) for f in folders for p in (ROOT / f).rglob("*")
                  if p.is_file() and not skip & set(p.parts) and p.suffix != ".pyc" and ".egg-info" not in str(p))


# --- one list, two places ---------------------------------------------------------------------------


def test_every_file_a_pull_request_can_change_is_owned_exactly_when_it_is_on_the_list():
    files = _files("docs/v2", "v2/src", "v2/tests", "v2/config", "v2/migrations", "v2/tools/guards", "v2/tools/loop",
                   "v2/tools/sabotage", "v2/tools/v1_oracle", ".github", ".claude")
    assert len(files) > 300
    differ = {p: OWNERS.owners_of(p) for p in files if bool(OWNERS.owners_of(p)) != bool(levels.hard_matches([p]))}
    assert differ == {}


@pytest.mark.parametrize("pattern", [r[0] for r in levels.rules()[0]])
def test_every_rule_on_the_list_has_an_owner(pattern):
    """Also for files that don't exist yet, in a folder the rule covers."""
    for path in {pattern.replace("**/", "").replace("**", "new.txt"), pattern.replace("**/", "a/b/").replace("**", "a/new.txt")}:
        assert levels.hard_matches([path]) and OWNERS.owners_of(path) == ["@vedantgautam1"], path


def test_every_owner_line_is_on_the_list():
    for rule in OWNERS.rules[1:]:
        if rule.owners:
            path = rule.pattern.strip("/") + ("/new.txt" if rule.pattern.endswith("/") else "")
            assert levels.hard_matches([path]), rule.pattern


@pytest.mark.parametrize("path", BESIDE)
def test_the_catch_all_keeps_what_nobody_named(path):
    assert OWNERS.owners_of(path) == ["@vedantgautam1"] and not levels.hard_matches([path])


@pytest.mark.parametrize("path", ["docs/v2/build/specs/B99-new.md", LADDER, BLUEPRINT, "docs/v2/build/BUILD_CARDS.md", "docs/v2/research/x.md",
                                  "docs/v2/CHANGELOG.md", "docs/v2/build/status/B99.json", "v2/src/chronos2/screen/run.py", "v2/tests/stats/test_x.py"])
def test_what_no_longer_waits_for_the_founder(path):
    assert not OWNERS.owners_of(path) and not levels.hard_matches([path])


@pytest.mark.parametrize(("path", "letter"), [
    ("v2/uv.lock", "a"), ("pyproject.toml", "a"), ("v2/src/chronos2/oceanus/door.py", "b"), ("v2/src/chronos2/oceanus/instruments.py", "b"),
    ("v2/config/protected/validation.yaml", "c"), ("v2/src/chronos2/fixtures/touchstones/a.json", "c"), ("v2/config/venues/x.yaml", "c"),
    ("v2/src/chronos2/stats/core.py", "c"), ("v2/tools/loop/chain.py", "d"), (".github/CODEOWNERS", "d"), ("v2/src/CLAUDE.md", "d"),
    ("v2/.claude/settings.json", "d"), ("docs/v2/CHRONOS_V2.md", "d"), ("docs/v2/build/gates/G3.md", "e"), ("docs/v2/CHANGELOG.md", None)])
def test_each_path_has_the_founders_letter(path, letter):
    assert levels.letter_of(path) == letter


def test_every_rule_has_a_letter_the_founder_gave():
    assert {levels.letter_of(r[0].replace("**", "x")) for r in levels.rules()[0]} == set("abcde") == set(levels.FOUNDERS)


# --- the two files that are partly the founder's --------------------------------------------------------


REAL_LADDER = (ROOT / LADDER).read_text()
HEAD = 'version: 0.2\nbuild_branch: v2-build\nbranch_prefix: claude/\nclaim_hours: 3\nmax_review_rounds: 2\nhalt_label: chronos-halt\nladder:\n'


def row(i: str, needs: str = "", who: str = "loop", title: str = "t", extra: str = "") -> str:
    return f'  - {{id: {i}, title: "{title}", phase: 1, size: S, model: opus, who: {who}, ticks: 2, needs: [{needs}], spec: card{extra}}}\n'


def gate(i: str, needs: str = "") -> str:
    return f'  - {{id: {i}, gate: true, title: "g", phase: 1, needs: [{needs}]}}\n'


OLD = HEAD + row("B01") + gate("G3", "B01") + row("B31", "G3") + row("B32", "B31") + row("B33", "B01", "founder")


@pytest.mark.parametrize(("new", "says"), [
    (OLD + row("B34", "B32"), None),                                               # a new build
    (OLD.replace('id: B32, title: "t"', 'id: B32, title: "another"'), None),        # a title
    (OLD.replace("needs: [B31], spec: card", "needs: [B31], spec: card, extra_ticks: 1"), None),  # one more tick
    (OLD.replace(row("B32", "B31"), row("B32", "B31", "founder")), None),            # to the founder: always allowed
    (OLD.replace(row("B33", "B01", "founder"), ""), None),                          # a build dropped
    (OLD.replace(gate("G3", "B01"), gate("G3")), "gate"),                           # what a gate needs
    (OLD.replace('gate: true, title: "g"', 'gate: true, title: "h"'), "gate"),
    (OLD + gate("G4", "B32"), "gate"),                                             # a gate added
    (OLD.replace(row("B31", "G3"), row("B31")), "G3"),                              # B31 no longer waits for G3, nor does B32
    (OLD.replace(row("B32", "B31"), row("B32", "B01")), "G3"),                      # the gate was behind another build
    (OLD.replace(row("B33", "B01", "founder"), row("B33", "B01")), "B33"),          # by hand no longer
    (OLD.replace("claim_hours: 3", "claim_hours: 9"), "settings"),
    ("# a new rule\n" + OLD, "settings"),
    (OLD + "auto: true\n", "settings"),
    (OLD.replace("size: S", "size: L"), "read"), ("ladder: [", "read"), (None, "read")])
def test_the_ladders_founder_parts(new, says):
    found = levels.founder_parts(LADDER, OLD, new)
    assert (found == ()) if says is None else (found and says in " ".join(found)), found


def test_the_real_ladder():
    assert levels.founder_parts(LADDER, REAL_LADDER, REAL_LADDER) == ()
    line = next(x for x in REAL_LADDER.splitlines() if "{id: B32," in x)
    assert "needs: [G3]" in line
    found = levels.founder_parts(LADDER, REAL_LADDER, REAL_LADDER.replace(line, line.replace("needs: [G3]", "needs: []")))
    assert found[0] == "e: B32 no longer waits for G0, G1, G2, G3" and len(found) > 1, "nor does any build behind it"
    assert levels.founder_parts(LADDER, None, REAL_LADDER), "a file with nothing to compare with is the founder's"


def test_the_blueprints_founder_parts():
    old = (ROOT / BLUEPRINT).read_text()
    at = old.index("\n| B32 |") + 1
    assert levels.founder_parts(BLUEPRINT, old, old[:at] + "| B99 | New | S | Opus | loop | B31 |\n" + old[at:]) == ()
    assert levels.founder_parts(BLUEPRINT, old, old.replace("\n| B32 | Server up", "\n| B32 | The server up")) == ()
    for new in (old.replace("## Part 2 — The build system", "## Part 2 — A build system"), old.replace("| **G3** | **Engine", "| **G3** | **An engine"),
                old.replace("## Part 5 — The ladder", "## Part 5 — Ladder"), old.replace("\n## Part 1", "\n| B98 | x |\n## Part 1", 1), "", None):
        assert new != old and levels.founder_parts(BLUEPRINT, old, new), "anything else in it is a rule"


def test_other_files_have_no_founder_part():
    assert levels.founder_parts("docs/v2/CHANGELOG.md", "a", "b") == () and set(levels.PARTLY) == {LADDER, BLUEPRINT}

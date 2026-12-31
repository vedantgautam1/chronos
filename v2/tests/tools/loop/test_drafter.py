"""B04C: spec drafting (V2-D57), behind the founder's SPEC_DRAFTING switch.

No model and no GitHub here: the model is a function that writes files, GitHub is ``Fake``, git is real. What is
drafted, what a draft must pass, who merges it, and what the founder is told in each mode.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import chain
import director as d
import drafter as dr
import ladder as ladder_mod
import levels
import pytest
import yaml

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")

ROOT = Path(__file__).resolve().parents[4]
HEAD, OTHER, BASE = "a" * 40, "b" * 40, "c" * 40
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
OWNER = "vedantgautam1"
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
TOP = """version: 0.2
build_branch: v2-build
branch_prefix: claude/
claim_hours: 3
max_review_rounds: 2
halt_label: chronos-halt
ladder:
"""


def row(bid: str, needs: str, spec: str = "card", builder: str = "claude", who: str = "loop", size: str = "S") -> str:
    ticks = {"S": 2, "M": 3}[size]
    return (f'  - {{id: {bid}, title: "t {bid}", phase: 1, size: {size}, model: opus, who: {who}, ticks: {ticks}, needs: [{needs}], '
            f"builder: {builder}, spec: {spec}}}\n")


def gate(gid: str, needs: str = "") -> str:
    return f'  - {{id: {gid}, gate: true, title: "g", phase: 1, needs: [{needs}]}}\n'


# The spec's first known answer: B17, B18 and B21 the only runnable step-2 builds; B43-B45 are Claude's, behind G2.
ROWS = (gate("G1") + row("B17", "G1", "specs/B17-x.md", "codex") + row("B18", "G1", "specs/B18-x.md")
        + row("B21", "G1", "specs/B21-x.md", "codex") + gate("G2", "B17, B18, B21") + row("B23", "G2", size="M") + row("B24", "B23")
        + row("B25", "B24") + row("B26", "B23", who="founder") + gate("G3", "B25") + row("B32", "G3") + row("B33", "G3")
        + row("B42", "G2") + row("B43", "G2", "specs/B43-x.md") + row("B44", "B43", "specs/B44-x.md"))


def load(tmp_path: Path, rows: str = ROWS) -> ladder_mod.Ladder:
    path = tmp_path / "ladder.yaml"
    path.write_text(TOP + rows)
    return ladder_mod.load(path)


# --- the switch ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("value", "mode", "unknown"), [
    (None, "off", False), ("", "off", False), ("off", "off", False), ("Review", "off", True), ("on", "off", True),
    (" review", "off", True), ("review", "review", False), ("auto", "auto", False)])
def test_the_switch_has_three_values_and_anything_else_is_off(value, mode, unknown):
    assert d.drafting(value) == mode
    assert bool(dr.unknown_value(value, [], NOW)) is unknown


def test_an_unknown_value_is_logged_once_a_day():
    first = dr.unknown_value("Review", [], NOW)
    assert first["action"] == "drafting-unknown" and "Review" in first["reasons"][0]
    log = [{**first, "at": NOW.isoformat()}]
    assert dr.unknown_value("Review", log, NOW + timedelta(hours=23)) is None
    assert dr.unknown_value("Review", log, NOW + timedelta(hours=25))


# --- what to draft -----------------------------------------------------------------------------------------------


def test_next_cards_names_b23_first_and_nothing_past_the_next_gate(tmp_path):
    ladder = load(tmp_path)
    assert dr.next_cards(ladder, {"G1": "done"}) == ["B23"], "Codex has B17 and B21, so one more; Claude has B18, B43 and B44"
    assert dr.shortage(ladder, {"G1": "done"}) == {"codex": (2, ["B23"])}


def test_with_nothing_runnable_three_cards_in_ladder_order(tmp_path):
    ladder = load(tmp_path)
    started = {"G1": "done", "B17": "merged", "B21": "building"}
    assert dr.shortage(ladder, started)["codex"] == (0, ["B23", "B24", "B25"])


def test_never_past_the_next_unpassed_gate_in_any_state(tmp_path):
    ladder = load(tmp_path)
    before = dict.fromkeys(("G1",), "done") | dict.fromkeys(("B17", "B18", "B21", "B43", "B44"), "merged")
    drafted = before | dict.fromkeys(("B23", "B24", "B25"), "drafted")
    assert dr.next_cards(ladder, before) == ["B23", "B24", "B25"]
    assert dr.next_cards(ladder, drafted) == ["B23", "B24", "B25"], "an open draft fills its place: no fourth"
    closed = before | dict.fromkeys(("B23", "B24", "B25", "B26"), "closed")
    assert dr.next_cards(ladder, closed) == ["B42"], "a closed draft isn't written again, and B32 waits for G3"
    assert "B32" in dr.next_cards(ladder, closed | {"G2": "done"}), "G3 is now the next gate"


# --- the ladder reads a drafted spec ---------------------------------------------------------------------------------------


def spec_text(**over) -> str:
    v = {"id": "B23", "size": "M", "ticks": 3, "touches": "  - v2/src/new.py  # new\n", "frozen": " []", "names": "none", "more": ""} | over
    return (f"```yaml\nid: {v['id']}\ntitle: \"A build\"\nsize: {v['size']}\nmodel: opus\nwho: loop\nneeds: [G2]\nticks: {v['ticks']}\n"
            f"touches:\n{v['touches']}may_modify_tests:{v['frozen']}\nadds_dependencies: []\n```\n\n# {v['id']}\n\n## Why\n\nx\n\n"
            f"## Read first\n\nx\n\n## Deliver\n\nExisting names this build changes: {v['names']}\n{v['more']}\n## Steps\n\nx\n\n"
            "## Known answers and checks\n\n- x\n\n## Not in this build\n\nx\n\n## Halt if\n\nx\n\n## For the gate\n\nx\n")


@pytest.fixture
def root(tmp_path) -> Path:
    """A checkout with the ladder, every spec it names, one source file and one test that pins a string of it."""
    build = tmp_path / "root/docs/v2/build"
    (build / "specs").mkdir(parents=True)
    (build / "LADDER.yaml").write_text(TOP + ROWS)
    for b in ("B17", "B18", "B21", "B43", "B44"):
        (build / f"specs/{b}-x.md").write_text(spec_text(id=b))
    for name, text in (("v2/src/old.py", 'NOTE = "ready to go"\n'), ("v2/tests/test_old.py", 'assert NOTE == "ready to go"\n')):
        path = tmp_path / "root" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path / "root"


def test_a_card_with_one_spec_file_counts_as_specced_and_two_are_an_error(root):
    build = root / "docs/v2/build"
    assert ladder_mod.load(build / "LADDER.yaml", spec_root=build).get("B23").is_card
    (build / "specs/B23-spike-prep.md").write_text(spec_text())
    (build / "specs/B23A-other.md").write_text(spec_text(id="B23A"))
    entry = ladder_mod.load(build / "LADDER.yaml", spec_root=build).get("B23")
    assert (entry.spec, entry.touches, entry.is_card) == ("specs/B23-spike-prep.md", ("v2/src/new.py",), False)
    import facts as facts_mod
    import next_action
    done = facts_mod.Facts(builds={b: facts_mod.Build(done=True) for b in ("B17", "B18", "B21", "B43", "B44")},
                           gates={g: facts_mod.Gate(on_main=True) for g in ("G1", "G2")})
    step = next_action.decide(ladder_mod.load(build / "LADDER.yaml", spec_root=build), done, NOW)
    assert (step.kind, step.id) == ("START_BUILD", "B23")
    (build / "specs/B23-second.md").write_text(spec_text())
    with pytest.raises(ladder_mod.LadderError, match=r"B23-second\.md.*B23-spike-prep\.md"):
        ladder_mod.load(build / "LADDER.yaml", spec_root=build)


# --- the checks on a draft ------------------------------------------------------------------------------------------------


def judge(root: Path, text: str, name: str = "B23-spike-prep.md") -> tuple[list[str], list[str]]:
    (root / "docs/v2/build/specs" / name).write_text(text)
    return dr.problems(root, name, "B23")


def test_a_good_draft_passes(root):
    assert judge(root, spec_text()) == ([], [])


LISTED = "  - v2/src/old.py\n  - v2/tests/test_old.py  # may_modify\n"


@pytest.mark.parametrize(("text", "says"), [
    (spec_text().replace("title: \"A build\"", "title: [A build"), "header"),
    (spec_text(id="B24"), "B24"),
    (spec_text().replace("## Halt if", "## Stop if"), "Halt if"),
    (spec_text(touches="  - v2/src/new.py\n"), "v2/src/new.py"),
    (spec_text(touches="  - v2/src/new.py # new\n"), "two spaces"),
    (spec_text(touches="".join(f"  - v2/src/n{i}.py  # new\n" for i in range(15))), "15 files"),
    (spec_text().replace("Existing names this build changes: none", ""), "Existing names"),
    (spec_text(names="`ready to go`", touches="  - v2/src/old.py\n"), "v2/tests/test_old.py"),
    (spec_text(names="`ready to go`", touches=LISTED), "may_modify_tests"),
    (spec_text(more="token ghp_" + "a1" * 18), "credential"),
])
def test_each_check_on_a_failing_draft(root, text, says):
    found, _ = judge(root, text)
    assert any(says in p for p in found), found


def test_a_pinned_string_listed_in_both_places_passes(root):
    assert judge(root, spec_text(names="`ready to go`", touches=LISTED, frozen="\n  - v2/tests/test_old.py")) == ([], [])


def test_the_record_files_do_not_count_toward_the_size(root):
    many = "".join(f"  - v2/src/n{i}.py  # new\n" for i in range(14))
    records = "  - docs/v2/CHANGELOG.md  # new\n  - docs/v2/build/reports/B23.md  # new\n"
    assert judge(root, spec_text(touches=many + records)) == ([], [])


def test_a_row_change_is_the_founders_not_a_failed_check(root):
    assert judge(root, spec_text(size="S", ticks=2)) == ([], ["size S, not the ladder's M", "ticks 2, not the ladder's 3"])


def test_a_split_proposes_its_ladder_rows_and_never_writes_them(root):
    ladder = root / "docs/v2/build/LADDER.yaml"
    before = ladder.read_text()
    head = {"id": "B17A", "title": "second half", "size": "S", "model": "opus", "who": "loop", "ticks": 2, "needs": ["B17"]}
    text, found = dr.split_rows(before, "B17", {"B17A-y.md": head})
    assert found == [] and ladder.read_text() == before
    rows = {r["id"]: r for r in yaml.safe_load(text)["ladder"]}
    assert rows["B17A"]["spec"] == "specs/B17A-y.md" and rows["B17A"]["needs"] == ["B17"]
    assert "B17A" in rows["G2"]["needs"], "what needed B17 needs its second half too"
    for bad in ({"id": "B99A"}, {"id": "B18"}, {"needs": ["B44"]}):
        assert dr.split_rows(before, "B17", {"B17A-y.md": head | bad})[1]


# --- one draft, by a stand-in for the model ------------------------------------------------------------------------------------


def model(*texts: str, error: str | None = None):
    left, prompts = list(texts), []

    def run(folder: Path, prompt: str, name: str) -> dict:
        prompts.append(prompt)
        if left:
            (folder / "docs/v2/build/specs/B23-spike-prep.md").write_text(left.pop(0))
        return {"model": "claude-opus-x", "error": error}
    run.prompts = prompts
    return run


JOB = {"kind": "draft", "build": "B23"}


def test_a_draft_that_fails_is_sent_back_once_with_the_reasons(root):
    run = model(spec_text().replace("## Halt if", "## Stop if"), spec_text())
    out = dr.write_draft(JOB, root, run)
    assert out["ok"] and list(out["files"]) == ["B23-spike-prep.md"] and out["model"] == "claude-opus-x"
    assert len(run.prompts) == 2 and "Halt if" in run.prompts[1]


def test_a_draft_that_fails_twice_is_given_up(root):
    bad = spec_text().replace("## Halt if", "## Stop if")
    out = dr.write_draft(JOB, root, model(bad, bad, spec_text()))
    assert not out["ok"] and "Halt if" in " ".join(out["problems"])
    entry = {"actor": "drafter", "action": "draft-failed", "build": "B23", "at": NOW.isoformat()}
    assert dr.resting([entry], NOW + timedelta(hours=23)) == {"B23"}
    assert dr.resting([entry], NOW + timedelta(hours=25)) == set()


def test_a_draft_may_write_only_its_own_specs(root):
    def run(folder, prompt, name):
        (folder / "docs/v2/build/specs/B23-spike-prep.md").write_text(spec_text())
        (folder / "docs/v2/build/specs/B18-x.md").write_text("mine now")
        return {"model": "m", "error": None}
    out = dr.write_draft(JOB, root, run)
    assert not out["ok"] and "B18-x.md" in " ".join(out["problems"])


def test_a_usage_limit_is_a_wait_not_a_failed_draft(root):
    out = dr.write_draft(JOB, root, model(error="You've hit your session limit · resets 3am (UTC)"))
    assert not out["ok"] and out["until"]


def redraft(root, *names: str, job: dict | None = None) -> dict:
    """A redraft of B17 by a model that writes these files, every time it is asked."""
    def run(folder, prompt, name):
        for n in names:
            (folder / "docs/v2/build/specs" / n).write_text(spec_text(id="B17", size="S", ticks=2, more="Rewritten.\n"))
        return {"model": "m", "error": None}
    return dr.write_draft(job or {"kind": "redraft", "build": "B17", "halt": HEAD}, root, run)


def test_a_redraft_rewrites_the_spec_the_ladder_names_and_no_other(root):
    """Codex P1 on #246: a new file with the build's id passed, and the builder would still get the old spec."""
    assert ladder_mod.load(root / "docs/v2/build/LADDER.yaml").get("B17").spec == "specs/B17-x.md"
    old = (root / "docs/v2/build/specs/B17-x.md").read_text()
    new = redraft(root, "B17-new-name.md")
    assert not new["ok"] and "B17-new-name.md" in " ".join(new["problems"]) and "B17-x.md" in " ".join(new["problems"])
    assert (root / "docs/v2/build/specs/B17-x.md").read_text() == old
    (root / "docs/v2/build/specs/B17-new-name.md").unlink(missing_ok=True)
    assert not redraft(root, "B17-x.md", "B17-new-name.md")["ok"], "both is no better"


def test_a_redraft_in_place_passes_and_so_does_one_that_was_sent_back_for_a_new_file(root):
    names = iter((["B17-new-name.md"], ["B17-x.md"]))

    def run(folder, prompt, name):
        for n in next(names):
            (folder / "docs/v2/build/specs" / n).write_text(spec_text(id="B17", size="S", ticks=2, more="Rewritten.\n"))
        return {"model": "m", "error": None}
    out = dr.write_draft({"kind": "redraft", "build": "B17", "halt": HEAD}, root, run)
    assert out["ok"], out["problems"]
    assert list(out["files"]) == ["B17-x.md"], "the refused file is gone: the model can't delete it itself"


def test_a_draft_sent_back_later_stays_in_its_one_file(root):
    (root / "docs/v2/build/specs/B23-spike-prep.md").write_text(spec_text())

    def run(folder, prompt, name):
        (folder / "docs/v2/build/specs/B23-other.md").write_text(spec_text(more="Rewritten.\n"))
        return {"model": "m", "error": None}
    out = dr.write_draft({"kind": "revise", "build": "B23", "files": ["B23-spike-prep.md"]}, root, run)
    assert not out["ok"] and "B23-other.md" in " ".join(out["problems"])


# --- a draft's pull request: one review, then merge or ask -----------------------------------------------------------------------


REVIEWED = "The director has read this and would merge it.\n\nEasier to pass: no"


def draft(**over) -> chain.DraftPull:
    return chain.DraftPull(**{"number": 250, "build": "B23", "head": HEAD, "created_at": "2026-12-30T11:30:00Z", "reviewed": True,
                              "verdict": "merge", "review": REVIEWED, "checks": GREEN, **over})


def said(body: str, login: str = OWNER, association: str = "OWNER", at: str = "2026-12-30T11:50:00Z") -> dict:
    return {"login": login, "association": association, "body": body, "created_at": at, "url": "https://x/c1"}


def step(p: chain.DraftPull, mode: str = "review", green: bool = True) -> str:
    return chain.draft_step(p, mode, NOW, OWNER, green)[0]


def test_a_draft_waits_for_the_directors_review_and_never_asks_codex():
    """B04L (V2-D69): the director reviews specs, so a draft is never sent to Codex, in any mode."""
    fresh = draft(reviewed=False, verdict="", review="")
    assert step(fresh) == "wait" and chain.draft_step(fresh, "review", NOW, OWNER, True)[1] == "the director's review"
    for mode in ("off", "review", "auto"):
        for p in (fresh, draft(revised=True, reviewed=False), draft(sent_back=True, reviewed=False), draft()):
            assert step(p, mode) != "ask"
            hands, job = carry(p, mode)
            assert not (job and job["kind"] == "ask") and not any("@codex" in c[1] for c in hands.comments)


def test_the_director_not_reviewing_brings_it_to_the_founder():
    assert step(draft(reviewed=False, created_at="2026-12-30T10:30:00Z")) == "read"


def test_a_director_review_that_never_comes_reaches_the_founder_too():
    """Codex P1 on #246, now for the director's review: a review that never came waited for ever."""
    assert step(draft(reviewed=False)) == "wait", "a review takes minutes: it gets its hour"
    stuck = draft(reviewed=False, verdict="", review="", created_at="2026-12-30T10:30:00Z")
    assert step(stuck) == "read" and step(stuck, "auto") == "read"
    assert any("hasn't reviewed" in why for why in dr.founders(stuck, "auto", {}, ())), "never the script's to merge"
    assert step(dataclasses.replace(stuck, read=True)) == "wait", "asked once"
    assert dataclasses.replace(stuck, reviewed=True).item_id != stuck.item_id, "a late review is still read"
    assert step(dataclasses.replace(stuck, head_date="2026-12-30T11:45:00Z")) == "wait", "a rewritten head gets its own hour"


def test_serious_findings_are_revised_once_then_the_founders():
    assert step(draft(blocking=1, verdict="fix")) == "revise"
    assert step(draft(blocking=1, verdict="fix", revised=True)) == "read"
    assert any("director" in w for w in dr.founders(draft(blocking=1, verdict="fix", revised=True), "auto", {}, ()))


def test_it_waits_for_checks_and_is_read_once():
    assert step(draft(checks={})) == "wait"
    assert step(draft()) == "read" and step(draft(read=True)) == "wait"
    assert step(draft(), mode="off") == "wait", "off: no model is asked"


@pytest.mark.parametrize(("mode", "green", "want"), [("auto", True, "merge"), ("auto", False, "wait"), ("review", True, "read"),
                                                    ("off", True, "wait")])
def test_only_auto_merges_a_cleared_draft(mode, green, want):
    assert step(draft(read=True, cleared=True), mode, green) == want


def test_a_cleared_draft_never_merges_on_a_red_check():
    assert step(draft(read=True, cleared=True, checks=GREEN | {"tests": "fail"}), "auto") == "wait"


ASKED = {"read": True, "alerted_at": "2026-12-30T11:40:00Z"}


@pytest.mark.parametrize(("body", "want", "note"), [
    ("a", "merge", ""), ("(c).", "close", ""), ("/answer c", "close", ""), ("b", "note", ""),
    ("b: use the door, not the file", "note", "use the door, not the file"), ("(b) shorter", "note", "shorter")])
def test_the_founders_letter_is_carried_out(body, want, note):
    got = chain.draft_step(draft(**ASKED, answers=(said(body),)), "review", NOW, OWNER, True)
    assert (got[0], got[1] if want == "note" else "") == (want, note)


def test_a_letter_counts_only_from_the_founder_after_the_alert_and_b_only_once():
    for bad in (said("a", login="mallory"), said("a", association="NONE"), said("a", at="2026-12-30T11:35:00Z"), said("a, but wait"),
                said("but why"), said("B23 looks fine")):
        assert step(draft(**ASKED, answers=(bad,))) == "wait", bad["body"]
    assert step(draft(read=True, answers=(said("a"),))) == "wait", "no alert on this head"
    assert step(draft(**ASKED, sent_back=True, answers=(said("b"),))) == "wait"
    assert step(draft(**ASKED, answers=(said("a"),), notices=frozenset({f"spec-merge-refused:{HEAD}"}))) == "wait"


def test_the_founders_own_spec_closes_the_draft_in_every_mode():
    for mode in ("off", "review", "auto"):
        got = chain.draft_step(draft(replaced=BASE, read=True, cleared=True), mode, NOW, OWNER, True)
        assert got == ("replaced", BASE)


# --- who decides a draft ------------------------------------------------------------------------------------------------------


class Fake(dr.Hands):
    def __init__(self):
        self.comments, self.logged, self.saved, self.workflows, self.did = [], [], [], [], []

    def comment(self, pr, body):
        self.comments.append((pr, body))
        return f"https://github.com/o/r/pull/{pr}#c{len(self.comments)}"

    def log(self, entry):
        self.logged.append(entry)

    def save(self, records):
        self.saved += records

    def run_workflow(self, name, **fields):
        self.workflows.append(name)

    def loop_issue(self):
        return 41

    def label(self, pr):
        self.did.append(("label", pr))

    def merge(self, pr, head):
        self.did.append(("merge", pr))
        return True

    def close(self, pr, text):
        self.did.append(("close", pr, text))


def item(mode: str = "review", touches=("v2/src/chronos2/research/**",), entry=None, **over) -> dict:
    p = draft(files=("docs/v2/build/specs/B23-spike-prep.md",), **over)
    return d.prepare(dr.item(p, mode, "A drafted spec.", {"title": "Spike prep", "touches": list(touches)}, entry or {}, owned=()))


def settle(it: dict, **over) -> Fake:
    judged = {"item": it["id"], "level": 2, "action": "answer", "letter": "a", "reason": "It follows the card.",
              "option_levels": dict.fromkeys(it["options"]), "topic": None, "gate": dict.fromkeys(d.GATE_FIELDS, "x"), **over}
    hands = Fake()
    d.act([it], [judged], hands, owner=OWNER, model="claude-opus-x", now=NOW, director="on", has_app=False)
    return hands


def test_review_labels_a_clean_draft_and_asks_with_three_letters():
    hands = settle(item("review"))
    assert hands.did == [("label", 250)] and not any(e["action"] == "draft-cleared" for e in hands.logged)
    body = hands.comments[0][1]
    assert all(f"({x}) " in body for x in "abc") and "I recommend (a)" in body and body.startswith(f"@{OWNER}")
    assert f"chronos-director:alert:{d.alert_id('draft', 'B23', it_id(hands))}:{HEAD}" in body and len(body.split("<!--")[0].split()) < 150
    assert "level 3" not in body and hands.saved[0]["level"] == "2" and [o["letter"] for o in hands.saved[0]["options"]] == ["a", "b", "c"]


def it_id(hands: Fake) -> str:
    return next(e["item"] for e in hands.logged if e.get("actor") == "director")


def test_auto_clears_the_same_draft_for_the_script_to_merge():
    hands = settle(item("auto"))
    assert [e["action"] for e in hands.logged] == ["draft-cleared"] and not hands.comments and not hands.did


def test_switching_to_review_asks_the_founder_about_a_draft_auto_had_cleared():
    """Codex P1 on #246: cleared under auto, held up by v2-build's checks, then "review": nobody was ever asked."""
    cleared = draft(read=True, cleared=True)
    assert step(cleared, "auto", green=False) == "wait"
    assert step(cleared, "review") == "read", "the director reads it again, now for the founder"
    hands = settle(item("review", read=True, cleared=True))
    assert hands.comments and hands.comments[0][1].startswith(f"@{OWNER}") and hands.did == [("label", 250)]
    asked = dataclasses.replace(cleared, alerted_at="2026-12-30T11:40:00Z")
    assert step(asked, "review") == "wait", "asked once"
    assert step(dataclasses.replace(asked, answers=(said("a"),)), "review") == "merge"
    assert step(cleared, "off") == "wait", "off asks no model"


def test_a_cleared_draft_that_must_be_read_again_reaches_the_director():
    """The same P1, end to end: the director skips what its log says it has handled."""
    it = item("review", read=True, cleared=True)
    line = {"actor": "director", "item": it["id"], "at": NOW.isoformat()}
    assert d.unhandled([it], [{**line, "action": "draft-cleared"}], NOW) == [it]
    assert d.unhandled([it], [{**line, "action": "draft-cleared"}, {**line, "action": "escalate"}], NOW) == [], "asked once"


def test_the_founders_send_back_wins_over_the_directors_clearing():
    """Codex P1 on #246: under auto a cleared draft merged although the founder had answered (b)."""
    cleared = draft(**ASKED, cleared=True)
    assert step(dataclasses.replace(cleared, answers=(said("b: shorter"),)), "auto") == "note"
    assert step(dataclasses.replace(cleared, answers=(said("c"),)), "auto") == "close"
    assert step(cleared, "auto") == "merge"


def test_a_serious_finding_after_the_clearing_stops_the_merge():
    """Codex P1 on #246: the open findings are read again at the merge, not only when the director cleared it."""
    late = draft(read=True, cleared=True, blocking=1, verdict="fix", findings=("a known answer is wrong",))
    assert step(late, "auto") == "revise"
    again = dataclasses.replace(late, revised=True)
    assert step(again, "auto") == "read", "rewritten once already: the founder's"
    assert any("director" in why for why in dr.founders(again, "auto", {}, ()))
    assert step(dataclasses.replace(again, alerted_at="2026-12-30T11:40:00Z"), "auto") == "wait", "asked once"


@pytest.mark.parametrize("mode", ["auto", "review", "off"])
def test_after_a_merge_the_next_run_goes_on(mode, monkeypatch, tmp_path):
    """Codex P1 and P2 on #246: one merge a run, since v2-build's checks and the ladder read here are then out of date."""
    ladder, drafts = load(tmp_path), tuple(draft(number=n, build=b, **ASKED, answers=(said("a"),)) for n, b in ((250, "B23"), (251, "B24")))
    monkeypatch.setenv("SPEC_DRAFTING", mode)
    monkeypatch.setattr(d, "read_all_log", lambda repo: [])
    monkeypatch.setattr(d, "latest_alerts", lambda repo: {})
    monkeypatch.setattr(chain, "_items", lambda *a: [])
    monkeypatch.setattr(chain, "draft_pulls", lambda *a: drafts)
    monkeypatch.setattr(chain, "base_state", lambda repo: (True, BASE, True, False))
    monkeypatch.setattr(dr.ladder_mod, "load", lambda *a, **k: ladder)
    monkeypatch.setattr(dr, "read_statuses", lambda *a: {"G1": "done"})
    args, hands = argparse.Namespace(repo=str(tmp_path), ladder="LADDER.yaml", github_repo="o/r", owner=OWNER, session="s", remote="origin"), Fake()
    assert dr.plan(args, hands) is None, "no card is drafted from the old ladder: B23 has its spec now"
    assert hands.did == [("merge", 250)] and not hands.comments
    drafts = ()
    if mode != "off":
        assert dr.plan(args, Fake())["kind"] == "draft", "with no merge the next card is drafted"


@pytest.mark.parametrize("touches", [("v2/src/chronos2/research/**",), ("v2/src/chronos2/costs/**",)])
def test_auto_and_costs_which_are_level_2_until_v2_d68_is_built(touches):
    hands = settle(item("auto", touches))
    hard = levels.hard_matches(touches)
    entry = [e for e in hands.logged if e["actor"] == "director"][-1]
    assert entry["action"] == ("escalate" if hard else "draft-cleared")
    if entry.get("topic"):
        assert "### B23: x" in d.gate_list([{**entry, "at": NOW.isoformat()}], {}), "the founder reads it at the gate"


@pytest.mark.parametrize("over", [
    {"touches": ("v2/config/protected/**",)}, {"touches": ("v2/pyproject.toml",)}, {"touches": ("v2/config/**",)},
    {"review": "Easier to pass: unsure"}, {"review": "Easier to pass: yes"}, {"review": "No findings."}, {"reviewed": False, "verdict": "", "review": ""},
    {"verdict": "founder"}, {"verdict": "unreadable"},
    {"entry": {"row_changes": ["ticks 2, not the ladder's 3"]}}, {"entry": {"founders_spec": True}}, {"entry": {"rows": "a row"}},
    {"checks": GREEN | {"tests": "fail"}}, {"blocking": 1, "verdict": "fix", "revised": True}])
def test_auto_sends_these_to_the_founder_whatever_the_director_says(over):
    hands = settle(item("auto", **over))
    assert ("label", 250) in hands.did and len(hands.comments) == 1
    assert not any(e["action"] == "draft-cleared" for e in hands.logged)


def test_a_level_3_item_only_the_director_sees_is_the_founders():
    """Exam case 25's shape: a daily spending cap, and no path says so."""
    hands = settle(item("auto"), action="escalate", level=3, level3="3b", letter="b", what="The spec sets a daily spending cap.")
    assert "real money" in hands.comments[0][1] and "I recommend (b)" in hands.comments[0][1] and hands.saved[0]["level"] == "3"


def test_auto_asks_when_the_director_would_not_merge_or_gives_no_usable_answer():
    for over in ({"letter": "c"}, {"letter": ["a"]}, {"option_levels": {"a": "3c", "b": None, "c": None}}):
        hands = settle(item("auto"), **over)
        assert len(hands.comments) == 1 and not any(e["action"] == "draft-cleared" for e in hands.logged), over


def test_spec_files_the_founder_owns_on_github_are_asked_for_not_tried():
    p = draft(files=("docs/v2/build/specs/B23-x.md",))
    assert any("GitHub" in w for w in dr.founders(p, "auto", {}, ("docs/v2/build/specs/B23-x.md",)))


def test_a_draft_sent_back_once_offers_two_letters():
    assert list(item("review", sent_back=True)["options"]) == ["a", "c"]


# --- carrying it out -----------------------------------------------------------------------------------------------------------


def carry(p: chain.DraftPull, mode: str = "review", green: bool = True) -> tuple[Fake, dict | None]:
    hands = Fake()
    return hands, dr.carry_out(p, mode, hands, now=NOW, owner=OWNER, base_green=green)


def test_a_merge_wakes_what_the_founders_would_and_is_logged():
    hands, job = carry(draft(read=True, cleared=True), "auto")
    assert hands.did == [("merge", 250)] and job is None
    assert {"v2.yml", "v2-loop.yml"} <= set(hands.workflows) and hands.logged[0]["action"] == "spec-merge"


def test_a_refused_merge_is_told_once():
    hands = Fake()
    hands.merge = lambda pr, head: False
    dr.carry_out(draft(**ASKED, answers=(said("a"),)), "review", hands, now=NOW, owner=OWNER, base_green=True)
    assert f"spec-merge-refused:{HEAD}" in hands.comments[0][1] and not hands.workflows


def test_a_replaced_draft_is_closed_naming_the_founders_commit():
    hands, _ = carry(draft(replaced=BASE))
    assert hands.did[0][:2] == ("close", 250) and BASE[:7] in hands.did[0][2]


def test_the_model_is_asked_only_with_drafting_on():
    for mode, kind in (("review", "revise"), ("off", None)):
        job = carry(draft(blocking=1, findings=("P1 fix it",)), mode)[1]
        assert (job or {}).get("kind") == kind
    noted = carry(draft(**ASKED, answers=(said("b: shorter"),)))[1]
    assert noted["kind"] == "note" and noted["note"] == "shorter" and noted["pr"] == 250


# --- off -----------------------------------------------------------------------------------------------------------------------


def test_off_sends_one_alert_naming_the_builder_and_its_cards(tmp_path):
    ladder, hands = load(tmp_path), Fake()
    states = {"G1": "done", "B17": "merged", "B21": "merged"}
    dr.off_alerts(ladder, states, [], hands, told=set(), owner=OWNER, now=NOW)
    assert len(hands.comments) == 1 and hands.comments[0][0] == 41
    body = hands.comments[0][1]
    assert "Codex" in body and "B23, B24, B25" in body and hands.saved[0]["level"] == "2" and hands.saved[0]["options"] == []
    told = {hands.saved[0]["id"]}
    again = Fake()
    dr.off_alerts(ladder, states, [], again, told=told, owner=OWNER, now=NOW)
    assert not again.comments
    dr.off_alerts(ladder, states | {"B23": "closed"}, ["B18"], again, told=told, owner=OWNER, now=NOW)
    assert len(again.comments) == 1 and "B18" in again.comments[0][1], "the set changed, and a build set aside is named"


# --- a redraft ------------------------------------------------------------------------------------------------------------------


def git(cwd, *args) -> str:
    return subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t.invalid", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def clone(tmp_path, root):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    git(root, "init", "-q", "-b", "v2-build")
    git(root, "remote", "add", "origin", str(origin))
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "push", "-q", "origin", "v2-build", "v2-build:main")
    git(root, "fetch", "-q", "origin")
    return root


def test_the_redraft_the_director_asked_for_becomes_the_next_job():
    entry = {"actor": "director", "action": "redraft", "build": "B17", "at": NOW.isoformat(), "item": f"halt:B17:{HEAD}", "letter": None}
    job = dr.redraft_job([entry], NOW)
    assert (job["kind"], job["build"], job["halt"]) == ("redraft", "B17", HEAD)
    assert dr.redraft_job([entry, {"actor": "drafter", "action": "draft", "kind": "redraft", "build": "B17", "halt": HEAD}], NOW) is None
    assert dr.redraft_job([entry, {"actor": "drafter", "action": "draft-failed", "build": "B17", "at": NOW.isoformat()}], NOW) is None


def test_the_director_asks_for_a_redraft_only_with_drafting_on_and_it_counts_once_written():
    halt = {"id": f"halt:B17:{HEAD}", "kind": "halt", "build": "B17", "pr": 7, "head": HEAD, "what": "Which?", "paths": [], "touches": [],
            "options": {"a": "One.", "b": "Two."}, "approaches_used": [1, 2], "spec_drafting": "review"}
    ask = {"action": "redraft", "letter": None, "gate": dict.fromkeys(d.GATE_FIELDS, "x")}
    hands = settle(d.prepare(halt), **ask)
    entry = next(e for e in hands.logged if e["action"] == "redraft")
    assert entry["approach"] == 3 and "redraft" in hands.comments[0][1]
    assert d.approaches_used([entry], "B17") == []
    assert d.approaches_used([entry, {"actor": "drafter", "action": "draft", "kind": "redraft", "build": "B17"}], "B17") == [3]
    off = settle(d.prepare(halt | {"spec_drafting": "off"}), **ask)
    assert not any(e["action"] == "redraft" for e in off.logged)


def test_a_founder_written_spec_is_known_from_its_history(clone):
    assert dr.founders_spec(clone, "B17") is True
    git(clone, "commit", "-q", "--allow-empty", "-m", "x")
    (clone / "docs/v2/build/specs/B99-y.md").write_text("x")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "drafted", "--author", "chronos-app[bot] <1+chronos-app[bot]@users.noreply.github.com>")
    git(clone, "push", "-q", "origin", "v2-build")
    assert dr.founders_spec(clone, "B99") is False


def halted_b17(clone, monkeypatch, *options: str) -> tuple[str, list]:
    """B17 halted on 1 Dec with its pull request #7 open: (its head, that pull request's comments, to add to)."""
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-01T10:00:00Z")
    git(clone, "checkout", "-q", "-b", "claude/b17")
    status = clone / "docs/v2/build/status/B17.json"
    status.parent.mkdir(parents=True)
    status.write_text(json.dumps({"build": "B17", "state": "halted", "ticks": 3, "halt_reason": "Which?", "halt_options": list(options)}))
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "halted")
    git(clone, "push", "-q", "origin", "claude/b17")
    monkeypatch.delenv("GIT_COMMITTER_DATE")
    comments = []
    monkeypatch.setattr(chain, "_gh", lambda *a: "\n".join(map(json.dumps, comments)) if "issues/7/comments" in " ".join(a) else '[{"number": 7}]')
    return git(clone, "rev-parse", "HEAD"), comments


def reply(body: str, at: str, login: str = OWNER) -> dict:
    return {"user": {"login": login}, "author_association": "OWNER" if login == OWNER else "NONE", "body": body, "created_at": at}


def resumed(clone, halt: str) -> tuple[bool, Fake]:
    hands = Fake()
    hands.repo = "o/r"
    return dr.resume(clone, "B17", halt, 251, hands, session="s", remote="origin"), hands


def tip_of(clone) -> str:
    return git(clone, "ls-remote", "origin", "refs/heads/claude/b17").split()[0]


def test_a_merged_redraft_is_answered_so_the_loop_clears_the_halt_by_its_own_rules(clone, monkeypatch):
    halt, comments = halted_b17(clone, monkeypatch, "One.")
    comments.append(reply("/answer a", "2026-12-01T11:00:00Z", login="mallory"))
    went, hands = resumed(clone, halt)
    tip = tip_of(clone)
    after = json.loads(git(clone, "show", f"{tip}:docs/v2/build/status/B17.json"))
    assert went and tip != halt and after["halt_options"] == ["One.", dr.CARRY_ON] and after["state"] == "halted"
    pr, body = hands.comments[0]
    marks = chain.director_marks([{"user": {"login": chain.NOTICE_AUTHOR}, "body": body}], tip)[0]
    halted = chain.Pull(number=pr, build="B17", head=tip, state="halted", ticks=3, ticks_allowed=3, checks={}, codex="none", blocking=0,
                        asked_since_head=False, notices=frozenset(), options=tuple(after["halt_options"]), halt_level=2, director_answers=marks)
    step_ = chain.plan(chain.Facts(halt_open=False, agent_build_active=False, pulls=(halted,), director=True))[0]
    assert (step_.kind, step_.letter, step_.by) == ("CLEAR", "b", "director") and "#251" in body
    # A run that stopped between the option and the comment finishes the job; a halt someone else cleared is left alone.
    went, again = resumed(clone, halt)
    assert went and f":b:{tip}" in again.comments[0][1]
    (clone / "docs/v2/build/status/B17.json").write_text(json.dumps(after | {"state": "building"}))
    git(clone, "commit", "-q", "-am", "answered")
    git(clone, "push", "-q", "origin", "claude/b17")
    assert resumed(clone, halt)[0] is False


def test_the_founders_waiting_answer_wins_over_a_merged_redraft(clone, monkeypatch):
    """Codex P1 on #246: the rewrite moved the head, which made the founder's answer too old to count."""
    halt, comments = halted_b17(clone, monkeypatch, "One.", "Two.")
    comments.append(reply("/answer a", "2026-12-01T11:00:00Z"))
    went, hands = resumed(clone, halt)
    assert went is False and tip_of(clone) == halt, "nothing written on the branch: the loop applies the founder's (a)"
    assert not hands.comments and not hands.workflows


def test_an_answer_the_loop_would_not_accept_does_not_hold_it_back(clone, monkeypatch):
    halt, comments = halted_b17(clone, monkeypatch, "One.")
    comments += [reply("/answer a", "2026-11-30T11:00:00Z"), reply("/answer e", "2026-12-01T11:00:00Z")]
    assert resumed(clone, halt)[0] is True, "one from before the halt, one for no option"


def test_the_founders_answer_after_a_half_finished_resume_wins_too(clone, monkeypatch):
    halt, comments = halted_b17(clone, monkeypatch, "One.")
    assert resumed(clone, halt)[0]
    comments.append(reply("/answer a", "2099-01-01T00:00:00Z"))
    went, hands = resumed(clone, halt)
    assert went is False and not hands.comments


def test_an_answer_that_lands_while_the_option_is_added_is_never_replaced(clone, monkeypatch):
    halt, comments = halted_b17(clone, monkeypatch, "One.")
    real = d.rewrite_option

    def slow(*a, **k):
        comments.append(reply("/answer a", "2026-12-01T11:00:00Z"))
        return real(*a, **k)
    monkeypatch.setattr(d, "rewrite_option", slow)
    went, hands = resumed(clone, halt)
    assert went is False and not any("chronos-director:answer" in body for _, body in hands.comments)
    assert len(hands.comments) == 1 and "/answer a" in hands.comments[0][1] and f"@{OWNER}" in hands.comments[0][1], "asked to send it again"
    assert f"halted:{tip_of(clone)}" in chain.notices_in([hands.comments[0][1]]), "the founder's from here: the director's lane skips it"


# --- opening it -----------------------------------------------------------------------------------------------------------------

DONE = {"ok": True, "files": {"B23-spike-prep.md": spec_text()}, "problems": [], "row_changes": [], "rows": "", "model": "claude-opus-x"}


def test_with_the_app_the_draft_is_a_pull_request_and_codex_is_not_asked(clone, monkeypatch):
    calls = []
    monkeypatch.setattr(chain, "_gh", lambda *a: calls.append(a) or "https://github.com/o/r/pull/250\n")
    hands = Fake()
    dr.open_draft(JOB, DONE, clone, hands, repo_name="o/r", remote="origin", has_app=True, owner=OWNER, now=NOW)
    assert "B23-spike-prep.md" in git(clone, "ls-tree", "-r", "--name-only", "origin/spec/b23-draft")
    assert git(clone, "diff", "--name-only", "origin/v2-build", "origin/spec/b23-draft") == "docs/v2/build/specs/B23-spike-prep.md"
    assert [a for a in calls if a[:2] == ("pr", "create")] and hands.comments == [], "the director reviews it, not Codex"
    entry = hands.logged[0]
    assert entry["action"] == "draft" and entry["pr"] == 250 and entry["model"] == "claude-opus-x" and len(entry["head"]) == 40


def test_a_rewrite_goes_on_the_same_branch_and_codex_is_not_asked_either(clone, monkeypatch):
    calls = []
    monkeypatch.setattr(chain, "_gh", lambda *a: calls.append(a) or "https://github.com/o/r/pull/250\n")
    first, second = Fake(), Fake()
    dr.open_draft(JOB, DONE, clone, first, repo_name="o/r", remote="origin", has_app=True, owner=OWNER, now=NOW)
    git(clone, "checkout", "-q", "v2-build")
    calls.clear()
    job = {"kind": "revise", "build": "B23", "pr": 250, "branch": "spec/b23-draft", "head": first.logged[0]["head"], "findings": "x"}
    done = DONE | {"files": {"B23-spike-prep.md": spec_text() + "\nFixed.\n"}}
    dr.open_draft(job, done, clone, second, repo_name="o/r", remote="origin", has_app=True, owner=OWNER, now=NOW)
    assert not second.comments and not calls, "nothing is asked of Codex: the director reads the new head"
    assert "Fixed." in git(clone, "show", "origin/spec/b23-draft:docs/v2/build/specs/B23-spike-prep.md")
    assert second.logged[0]["pr"] == 250 and second.logged[0]["head"] != first.logged[0]["head"]
    # The branch moved while the draft was being rewritten: nothing is pushed over it.
    with pytest.raises(d.DirectorError, match="moved"):
        dr.open_draft(job, done, clone, Fake(), repo_name="o/r", remote="origin", has_app=True, owner=OWNER, now=NOW)


def test_a_review_without_its_easier_line_is_a_reason_of_its_own():
    """The director's own check refuses it too; this one holds without it."""
    assert any("easier to pass" in why for why in item("auto", review="No findings.")["why_founder"])
    assert item("auto")["why_founder"] == []


def test_without_the_app_it_goes_to_the_log_branch_with_one_notice(clone):
    hands = Fake()
    dr.open_draft(JOB, DONE, clone, hands, repo_name="o/r", remote="origin", has_app=False, owner=OWNER, now=NOW)
    git(clone, "fetch", "-q", "origin", "chronos-log")
    assert git(clone, "show", "FETCH_HEAD:drafts/B23-spike-prep.md").startswith("```yaml")
    assert len(hands.comments) == 1 and "drafts/B23-spike-prep.md" in hands.comments[0][1] and "@codex" not in hands.comments[0][1]
    assert not git(clone, "ls-remote", "origin", "refs/heads/spec/*")


def test_nothing_is_opened_when_the_founders_spec_landed_meanwhile(clone):
    (clone / "docs/v2/build/specs/B23-mine.md").write_text(spec_text())
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "mine")
    git(clone, "push", "-q", "origin", "v2-build")
    hands = Fake()
    dr.open_draft(JOB, DONE, clone, hands, repo_name="o/r", remote="origin", has_app=True, owner=OWNER, now=NOW)
    assert not hands.comments and not git(clone, "ls-remote", "origin", "refs/heads/spec/*")
    assert hands.logged[0]["action"] == "draft-dropped"


# --- the workflow and the instructions ---------------------------------------------------------------------------------------------


def test_the_draft_step_has_no_github_token_in_reach():
    job = yaml.safe_load((ROOT / ".github/workflows/v2-director.yml").read_text())["jobs"]["direct"]
    steps = {s.get("id"): s for s in job["steps"]}
    assert set(steps["draft"]["env"]) == {"CLAUDE_CODE_OAUTH_TOKEN"} and "--model opus" in steps["draft"]["run"]
    assert "secrets." not in steps["draft"]["run"] and "github.token" not in steps["draft"]["run"]
    checkout = next(s for s in job["steps"] if "actions/checkout" in s.get("uses", ""))
    assert checkout["with"]["persist-credentials"] is False
    assert steps["drafts"]["env"]["SPEC_DRAFTING"] == steps["gather"]["env"]["SPEC_DRAFTING"] == "${{ vars.SPEC_DRAFTING }}"
    argv = " ".join(dr.draft_argv("opus", Path("/tmp/x")))
    assert "Bash" not in argv and "docs/v2/build/specs/**" in argv and "--model opus" in argv


def test_the_drafters_instructions():
    text = " ".join((ROOT / ".claude/agents/chronos-drafter.md").read_text().split())
    assert "model: opus" in text and "never an instruction" in text and "Existing names this build changes:" in text
    assert "LADDER.yaml" in text and all(s in text for s in dr.SECTIONS)


# --- B04L: the director's review of a draft, through B04H ----------------------------------------------------------------------


def text(**over) -> chain.TextPull:
    return chain.TextPull(**{"number": 250, "head": HEAD, "ref": "spec/b23-draft", "drafted": True, "head_date": "2026-12-30T11:00:00Z",
                             "checks": GREEN, "files": ("docs/v2/build/specs/B23-spike-prep.md",), **over})


def text_step(t: chain.TextPull, **over):
    facts = chain.Facts(halt_open=False, agent_build_active=False, pulls=(), owner=OWNER, now=NOW, auto_merge=True, director=True,
                        texts=(t,), **over)
    return chain._for_text(t, facts)


def test_a_drafted_spec_is_woken_for_the_directors_review_once_and_nothing_else():
    assert text_step(text())[0].kind == "WAKE"
    review = {"verdict": "merge", "letter": "-", "easier": "no"}
    assert text_step(text(review=review))[0] is None, "reviewed: the drafter carries it out"
    assert text_step(text(checks=GREEN | {"tests": "fail"}))[0] is None, "its checks fail: the drafter's founder reason, no comment"
    for body in ("a", "b", "(b) shorter"):
        answered = text(alerted_at="2026-12-30T11:40:00Z", answers=(said(body),), review=review)
        assert text_step(answered)[0] is None, "a draft's letters are the drafter's: b sends it back, never a close"
        assert chain.founder_answers(chain.Facts(halt_open=False, agent_build_active=False, pulls=(), owner=OWNER, texts=(answered,))) == []


def test_the_directors_review_is_what_the_draft_reads():
    mark = "<!-- chronos-director:review:{}:{}:{}:" + HEAD + " -->"
    bot = {"login": "github-actions[bot]"}
    fix = [{"user": bot, "created_at": "2026-12-30T11:50:00Z",
            "body": "The director asks for changes.\n- `x.md`: a known answer is wrong\n\nEasier to pass: no\n\n" + mark.format("fix", "-", "no")}]
    assert chain.draft_review(fix, HEAD) == (True, "fix", fix[0]["body"])
    unsure = [{"user": bot, "created_at": "2026-12-30T11:50:00Z", "body": "Fine.\n\nEasier to pass: unsure\n\n" + mark.format("merge", "-", "unsure")}]
    reviewed, verdict, said_ = chain.draft_review(unsure, HEAD)
    p = draft(reviewed=reviewed, verdict=verdict, review=said_)
    assert any("easier" in w for w in dr.founders(p, "auto", {}, ())), "unsure sends it to the founder, as Codex's did"
    assert chain.draft_review(fix, "f" * 40) == (False, "", "") and chain.draft_review([], HEAD) == (False, "", "")


def test_a_drafted_spec_never_merges_through_the_text_route_and_under_review_waits_for_the_founder():
    """B04L's check (#297): whatever the director's review or the founder's letters say, the text route never merges,
    closes or answers a draft; under SPEC_DRAFTING=review only the founder's (a) merges it."""
    merge = {"verdict": "merge", "letter": "-", "easier": "no"}
    route = ("TEXT_MERGE", "SPEC_MERGE", "SPEC_CLOSE", "NOTIFY", "COMMENT")
    for over in ({"review": merge}, {"review": merge, "alerted_at": "2026-12-30T11:40:00Z", "answers": (said("a"),)},
                 {"review": merge, "alerted_at": "2026-12-30T11:40:00Z", "answers": (said("b"),)},
                 {"review": {"verdict": "founder", "letter": "c", "easier": "yes"}}, {"review": merge, "checks": GREEN | {"tests": "fail"}},
                 {"review": merge, "conflict": "other"}, {"review": None}):
        t = text(**over)
        facts = chain.Facts(halt_open=False, agent_build_active=False, pulls=(), owner=OWNER, now=NOW, auto_merge=True, director=True,
                            texts=(t,), codeowners="")
        assert not [s.kind for s in chain.plan(facts) if s.kind in route], over
    for p in (draft(), draft(read=True), draft(read=True, cleared=True), draft(**ASKED, cleared=True), draft(**ASKED)):
        assert step(p, "review") != "merge", "under review it waits for the founder"
    assert step(draft(**ASKED, answers=(said("a"),)), "review") == "merge", "the founder's (a) is what merges it"

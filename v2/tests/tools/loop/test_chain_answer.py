"""B05M: the plain halt notice and the answer by reply, in chain.py.

``decide`` stays a pure function of the facts: these tests hand it canned
pull requests, as B05G's and B05H's tests do.
"""

from __future__ import annotations

import re

import chain
import pytest
from chain import Facts, Pull, answer_of, decide, halt_notice

HEAD = "a" * 40
OWNER = "vedantgautam1"
URL = "https://github.com/o/r/pull/7"
HEAD_DATE = "2026-12-16T20:00:00Z"
LATER = "2026-12-16T21:00:00Z"
EARLIER = "2026-12-16T19:00:00Z"
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
OPTIONS = (
    "RECORD of an earlier halt and its answer.",
    "Spec change: check 2 compares the factor instead.",
    "Carry on without the third library.",
)

B08_REASON = (
    "ml4t-diagnostic does not behave the way the spec's three DSR checks say. Check 2"
    " cannot be reproduced. The spec says its DSR at N = 1,000 equals its DSR at N = "
    "100 to 1e-12. In ml4t-diagnostic 0.2.1, only the variance-shrink factor is "
    "capped at the N = 100 row of its table: 0.42942 at both N, which BUILD_NOTES "
    "section 2 already describes. The expected-maximum Sharpe it subtracts, sqrt(V) *"
    " E[max of N normals], is computed from N itself with no cap. So the two DSRs "
    "differ for every V > 0 (series A, V = 1e-4: 3.96e-4 at N = 100, 1.98e-5 at N = "
    "1,000), and with V = 0 the library refuses N > 1. Checks 1 and 3 hold only when "
    "the autocorrelation is forced to 0. Its default DSR from raw returns multiplies "
    "the Sharpe variance by (1 + rho)/(1 - rho), where rho is the sample lag-1 "
    "autocorrelation, and BUILD_NOTES section 2 does not mention that term. Called "
    "that way, its value on series A is 0.382813: that is neither Phi(SR*sqrt(T)) = "
    "0.378506 nor our 0.378527. The two check-1 series then get different values "
    "(0.382813 against 0.381017), not the same one. With autocorrelation=0.0, all of "
    "checks 1 and 3 hold exactly (0.3785060954502793 for both series; a difference of"
    " 4e-16). This is spec halt 1 (a library disagrees for a reason not in "
    "BUILD_NOTES section 2) and builder rule 9 (a known answer cannot be reproduced)."
    " The arch and quantstats checks are built and green (commit 9489b53); the test-"
    "only guard (step 3) and the docs (step 4) are not started."
)
B08_OPTIONS = (
    (
        "(a) Amend the spec. Check 2 becomes: ml4t's variance-rescaling factor at N = "
        "1,000 equals its factor at N = 100 to 1e-12, and its DSR at N = 1,000 equals the"
        " value rebuilt with N = 1,000's expected maximum and N = 100's factor. Checks 1 "
        "and 3 call ml4t with autocorrelation=0.0, its i.i.d. form, the one that matches "
        "ours. Add one check recording the (1 + rho)/(1 - rho) factor as a trap: its "
        "default value equals Phi(SR * sqrt(T) * sqrt((1 - rho)/(1 + rho))) to 1e-9. The "
        "next tick finishes with the remaining tick."
    ),
    (
        "(b) Amend the spec as in (a), but drop check 2 instead of restating it. Keep a "
        "factor-only assertion that the table stops at N = 100."
    ),
    (
        "(c) Ship B08 without ml4t-diagnostic: keep arch and quantstats, take ml4t out of"
        " the oracles group and the spec, and move its DSR checks to a later build once "
        "they are restated."
    ),
)


def comment(body: str, login: str = OWNER, association: str = "OWNER", at: str = LATER) -> dict:
    return {"login": login, "association": association, "body": body, "created_at": at}


def pull(**over) -> Pull:
    base = {
        "number": 7, "build": "B10", "head": HEAD, "state": "halted", "ticks": 1,
        "ticks_allowed": 3, "checks": GREEN, "codex": "none", "blocking": 0,
        "asked_since_head": False, "notices": frozenset(), "size": "M",
        "reason": "The library disagrees with check 2. Which way should it go?",
        "options": OPTIONS, "answers": (), "head_date": HEAD_DATE, "url": URL,
    }
    base.update(over)
    return Pull(**base)


def facts(*pulls: Pull, **over) -> Facts:
    base = {"halt_open": False, "agent_build_active": False, "pulls": pulls or (pull(),)}
    base.update(over)
    return Facts(**base)


def words(text: str) -> int:
    return len(text.split())


PATH = re.compile(r"\S/\S*\.\w+|\b\S+\.(py|md|json|yaml|yml|toml)\b")


# ------------------------------------------------------------------ the notice


def test_b08s_real_halt_is_short_plain_and_lettered():
    text = halt_notice("B08", B08_REASON, B08_OPTIONS, URL)
    assert words(text) < 150, words(text)
    assert "`" not in text
    assert not PATH.search(text.replace(URL, "")), PATH.search(text.replace(URL, ""))
    assert text.startswith(f"@{OWNER} B08 halted. ")
    lines = text.splitlines()
    assert [ln[:4] for ln in lines if re.match(r"\([a-z]\) ", ln)] == ["(a) ", "(b) ", "(c) "]
    assert "Reply /answer a (or b, c)." in lines
    assert lines[-1] == URL
    assert re.findall(r"https?://\S+", text) == [URL]


def test_record_entries_are_not_lettered():
    text = halt_notice("B10", "It stopped. Which way?", OPTIONS, URL)
    assert "(a) Spec change: check 2 compares the factor instead." in text
    assert "(b) Carry on without the third library." in text
    assert "RECORD" not in text and "(c)" not in text
    assert "Reply /answer a (or b)." in text


def test_one_option_offers_one_letter():
    assert "Reply /answer a." in halt_notice("B10", "Stopped?", ("Go on.",), URL)


def test_no_options_offers_no_answer():
    text = halt_notice("B10", "It stopped. Why?", ("RECORD only.",), URL)
    assert "No options were given: reply on this pull request." in text
    assert "/answer" not in text


def test_code_paths_and_links_are_cleaned_and_text_capped():
    reason = ("See `v2/tools/loop/chain.py` and BUILD_NOTES.md at https://example.com/x, "
              "then docs/v2/build/LADDER.yaml. Ok?")
    text = halt_notice("B10", reason, ("Edit `facts.py` " + "word " * 40,), URL)
    first = text.splitlines()[0]
    assert first == f"@{OWNER} B10 halted. See a file and a file at a link, then a file. Ok?"
    option = next(ln for ln in text.splitlines() if ln.startswith("(a) "))
    assert words(option) == 1 + 25 and option.endswith("…")
    assert "facts.py" not in option
    long = halt_notice("B10", "word " * 80, (), URL).splitlines()[0]
    assert words(long) == 3 + 50 and long.endswith("…")


def test_a_halted_build_without_an_answer_gets_the_notice_once():
    step = decide(facts())
    assert (step.kind, step.notice, step.pr, step.head) == ("NOTIFY", "halted", 7, HEAD)
    assert step.text == halt_notice("B10", pull().reason, OPTIONS, URL)
    seen = pull(notices=frozenset({f"halted:{HEAD}"}))
    assert decide(facts(seen)).kind == "NONE"


# ------------------------------------------------------------------ answering


def test_an_owner_answer_with_no_spec_change_clears():
    step = decide(facts(pull(answers=(comment("/answer b"),))))
    assert (step.kind, step.build, step.pr, step.head, step.letter) == ("CLEAR", "B10", 7, HEAD, "b")
    assert step.spec_pr is None


def test_a_spec_change_answer_dispatches_amend_spec_once():
    p = pull(answers=(comment("/answer a"),))
    step = decide(facts(p))
    assert (step.kind, step.mode, step.letter, step.notice) == ("DISPATCH", "amend-spec", "a", "spec-amend-a")
    assert (step.build, step.pr, step.head) == ("B10", 7, HEAD)
    asked = pull(answers=p.answers, notices=frozenset({f"spec-amend-a:{HEAD}"}))
    again = decide(facts(asked))
    assert (again.kind, again.notice) == ("NOTIFY", "spec-amend-missing")
    assert "option (a)" in again.text and "wasn't opened" in again.text
    both = pull(answers=p.answers, notices=frozenset({f"spec-amend-a:{HEAD}", f"spec-amend-missing:{HEAD}"}))
    assert decide(facts(both)).kind == "NONE"


def test_no_dispatch_while_an_agent_run_is_active():
    assert decide(facts(pull(answers=(comment("/answer a"),)), agent_build_active=True)).kind == "NONE"


def test_an_open_spec_pull_request_waits_for_the_founder():
    p = pull(answers=(comment("/answer a"),), spec_pr=12, spec_pr_state="open",
             notices=frozenset({f"spec-amend-a:{HEAD}"}))
    assert decide(facts(p)).kind == "NONE"


def test_a_merged_spec_pull_request_clears_with_its_number():
    p = pull(answers=(comment("/answer a"),), spec_pr=12, spec_pr_state="merged")
    step = decide(facts(p))
    assert (step.kind, step.letter, step.spec_pr) == ("CLEAR", "a", 12)


def test_a_closed_spec_pull_request_is_noticed_once():
    p = pull(answers=(comment("/answer a"),), spec_pr=12, spec_pr_state="closed")
    step = decide(facts(p))
    assert (step.kind, step.notice) == ("NOTIFY", "spec-amend-closed")
    assert "#12" in step.text and "option (a)" in step.text and "B10 stays halted" in step.text
    seen = pull(answers=p.answers, spec_pr=12, spec_pr_state="closed",
                notices=frozenset({f"spec-amend-closed:{HEAD}"}))
    assert decide(facts(seen)).kind == "NONE"


def test_the_latest_valid_answer_wins_and_the_command_is_case_insensitive():
    p = pull(answers=(comment("/answer a", at=LATER), comment("/ANSWER B", at="2026-12-16T22:00:00Z")))
    assert answer_of(p, OWNER)[0] == "b"
    assert decide(facts(p)).kind == "CLEAR"


@pytest.mark.parametrize(
    ("answer", "why"),
    [
        (comment("/answer b", login="someone", association="COLLABORATOR"), "not the owner"),
        (comment("/answer b", association="MEMBER"), "not the owner"),
        (comment("/answer d"), "no option (d)"),
        (comment("/answer b", at=EARLIER), "before the halt"),
        (comment("/answer b please"), "not '/answer <letter>' alone"),
    ],
)
def test_other_answers_are_ignored_and_logged(answer, why):
    p = pull(answers=(answer,))
    letter, ignored = answer_of(p, OWNER)
    assert letter is None
    assert len(ignored) == 1
    assert ignored[0].startswith(f"ignored /answer from {answer['login']} ({answer['association']}) on #7: ")
    assert why in ignored[0]
    step = decide(facts(p))
    assert (step.kind, step.notice) == ("NOTIFY", "halted"), "nothing is acted on"


def test_an_answer_on_a_build_that_is_not_halted_is_ignored():
    p = pull(state="needs_review", answers=(comment("/answer a"),), codex="completed",
             asked_since_head=True)
    letter, ignored = answer_of(p, OWNER)
    assert letter is None and "not halted" in ignored[0]
    assert decide(facts(p)).kind == "LABEL"


def test_running_out_of_ticks_still_answers_notify_ticks_exhausted():
    """B05G's frozen tests pin this (spec amended, #129): v2-loop writes the halt."""
    p = pull(state="needs_review", checks={**GREEN, "lint": "fail"}, ticks=3)
    step = decide(facts(p))
    assert (step.kind, step.notice) == ("NOTIFY", "ticks-exhausted")


def test_the_ticks_exhausted_step_carries_what_the_halt_write_needs():
    p = pull(state="needs_review", checks={**GREEN, "lint": "fail"}, ticks=3)
    step = decide(facts(p))
    assert (step.why, step.ticks_allowed) == ("required checks failed: lint", 3)
    building = pull(state="building", ticks=3)
    step = decide(facts(building, next_kind="HALT", next_id="B10", next_reason="overrun"))
    assert (step.notice, step.ticks_allowed) == ("ticks-exhausted", 3)
    assert step.why == "its last round left it unfinished"

"""In-process cases for veri/revise.py: what a re-verify REJECT launches, compares and charges."""
import json
import os

import pytest
from revise_support import REASON, RED_REPORT, Fake, _red, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


class Compares(Fake):
    """A Fake whose same-reject.sh compares its two reason files' text as they stand at the call: 0 same, 1 not."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) == "same-reject.sh":
            self.calls.append(("same-reject.sh", args, cwd, env, kw))
            self.compared = []
            for path in args:
                with open(os.path.join(cwd, path)) as f:
                    self.compared.append(f.read())
            return (0 if self.compared[0] == self.compared[1] else 1), "", ""
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)


def test_4735_after_a_pin_reject_attempt_2_compares_the_prior_red_reason_with_the_pins_and_launches(revise):
    """A red revise re-checked as a pin and REJECTed: same-reject.sh sees the pin verifier's reason, not the stale red
    one, so a pin reason unlike the prior red reason is no same reject and revise-red-2 is launched."""
    _red(revise)
    pin_reason = "VERDICT: REJECT\nthe case pins behaviour the tree already has\n"
    (revise.wt / ".tdd" / "verify-pin.reason").write_text(pin_reason)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Compares({("wait-leaf.sh", "verdict-pin"): (1, ""),
                                                 ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin", "revise-red-2"], (code, out, err)
    assert fake.compared == [REASON, pin_reason]


def test_4770_a_red_revises_verify_pin_reject_launches_the_next_red_revise_comparing_the_pin_reason_with_no_route(
        revise):
    """PRD 044.2: a red revise's verify-pin REJECT goes straight to attempt k+1 on REVISE_BUDGET, the pin's reason
    copied to `.tdd/verify-red.reason` as the prior reason, and no route script is called."""
    _red(revise)
    pin_reason = "VERDICT: REJECT\nthe pinned case misses the criterion\n"
    (revise.wt / ".tdd" / "verify-pin.reason").write_text(pin_reason)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "verdict-pin"): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin", "revise-red-2"], (code, out, err)
    assert code == 3, out
    assert (revise.wt / ".tdd" / "verify-red.reason").read_text() == pin_reason
    route = "pin-reject" + "-route.sh"
    assert route not in fake.names()


class _Reverified(Fake):
    """A Fake whose verdict-green wait, like the re-verify it stands for, writes <reason> to `.tdd/verify-green.reason`."""

    def __init__(self, wt, reason, **kw):
        super().__init__(**kw)
        self.wt, self.reason = wt, reason

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "wait-leaf.sh" and args[:1] == ("verdict-green",):
            (self.wt / ".tdd" / "verify-green.reason").write_text(self.reason)
        return super().__call__(name, *args, **kw)


@pytest.mark.parametrize("reason, last, launched", [
    ("TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\nthe comment states the rationale\n",
     (1, "stopped at 5 TEST_TEXT: .tdd/verify-green.reason"), ["revise-green-1", "verdict-green"]),
    ("VERDICT: REJECT\nthe green still hardcodes the answer\n",
     (3, "waiting on revise-green-2"), ["revise-green-1", "verdict-green", "revise-green-2"])])
def test_4885_a_reverify_reject_carrying_test_text_stops_for_the_route_and_one_carrying_none_launches_k_plus_1(
        revise, reason, last, launched):
    """#4885: a revise-green attempt's re-verify REJECT whose reason names frozen test-file text is not Green's to
    fix, so no further attempt of REVISE_BUDGET is spent on it; run-step.sh routes it."""
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                                   ("wait-leaf.sh", "revise-green-2"): (3, "")})
    code, out, err, fake = revise(fake=fake)

    assert (code, out.splitlines()[-1]) == last, out + err
    assert fake.launched() == launched


def test_5593_a_reverify_reject_mixing_test_text_with_a_production_finding_launches_k_plus_1(revise):
    reason = ("TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\n"
              "src/app.py:12 hardcodes the answer\ntests/test_a.py:3 the comment states the rationale\n")
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                                   ("wait-leaf.sh", "revise-green-2"): (3, "")})
    code, out, err, fake = revise(fake=fake)

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2"), out + err
    assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2"]


def test_5346_a_reverify_reject_holding_only_a_missing_test_line_spends_the_attempt_and_launches_k_plus_1(revise):
    reason = "MISSING_TEST: tests/test_a.py::test_empty: empty input\nVERDICT: REJECT\nno case pins empty input\n"
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                                   ("wait-leaf.sh", "revise-green-2"): (3, "")})
    code, out, err, fake = revise(fake=fake)

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2"), out + err
    assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2"]
    assert [c[3]["VERI_ATTEMPT"] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)] == ["1", "2"]


def test_4970_after_a_test_text_stop_the_steps_next_reject_is_charged_attempt_2_not_a_budget_stop(
        revise, monkeypatch):
    """#4970: the TEST_TEXT: re-verify REJECT that stopped the loop spends no REVISE_BUDGET attempt, so the step's
    next green REJECT is attempt 2 of 2, launched, not a `revise-exhausted` stop."""
    monkeypatch.setenv("REVISE_BUDGET", "2")
    test_text = "TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\nthe comment states the rationale\n"
    first = _Reverified(revise.wt, test_text, answers={("wait-leaf.sh", "verdict-green"): (1, "")})
    code, out, err, first = revise(fake=first)
    assert code == 1, out + err
    (revise.wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps({"event": "revise", "actor": c[3]["VERI_ACTOR"], "step": c[3]["VERI_STEP"],
                    "phase": c[3]["VERI_PHASE"], "attempt": c[3]["VERI_ATTEMPT"], "budget": "2"}) + "\n"
        for c in first.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)))
    (revise.wt / ".tdd" / "issue-12-revise-wait").unlink(missing_ok=True)
    (revise.wt / ".tdd" / "verify-green.reason").write_text(REASON)
    code, out, err, fake = revise(answers={("wait-leaf.sh", "revise-green-2"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2"), out + err
    assert [c[3]["VERI_ATTEMPT"] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)] == ["2"]


def test_4970_a_reverify_reject_carrying_no_missing_test_launches_k_plus_1_marks_revise_and_spends_revise_budget(
        revise, monkeypatch):
    """#4970: a revise-green attempt's re-verify REJECT with no `MISSING_TEST:` line is still Green's to revise:
    revise-green-2 is launched under its own `revise` mark, and past REVISE_BUDGET the loop stops at the budget."""
    monkeypatch.setenv("REVISE_BUDGET", "2")
    reason = "VERDICT: REJECT\nthe green still hardcodes the answer\n"
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, "")})
    code, out, err, fake = revise(fake=fake)

    assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2", "verdict-green"], out + err
    assert [(c[1], c[3]["VERI_ATTEMPT"]) for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)] == [
        (("revise", "budget=2"), "1"), (("revise", "budget=2"), "2")]
    assert (code, out.splitlines()[-1]) == (1, "stopped at budget REVISE_BUDGET=2 attempts spent"), out + err


def test_4885_a_red_revise_reverify_reject_beside_a_stale_test_text_green_reason_launches_k_plus_1(revise):
    """#4885: after a test-text reroute `.tdd/verify-green.reason` still holds its `TEST_TEXT:` line while the red
    revise runs; only green's loop stops on it, so verify-red's REJECT spends attempt k+1."""
    _red(revise)
    (revise.wt / ".tdd" / "verify-green.reason").write_text("TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\nstale\n")
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""),
                                             ("wait-leaf.sh", "verdict-red"): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-red-2"), out + err
    assert fake.launched() == ["revise-red-1", "verdict-red", "revise-red-2"]

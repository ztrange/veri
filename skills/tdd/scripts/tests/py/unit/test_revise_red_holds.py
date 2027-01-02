"""In-process cases for veri/revise.py: a revised red that reports HOLDS, its holds-step gate and verify-pin."""
import importlib
import json

import pytest
from revise_support import (
    HOLDS_REPORT,
    HOLDS_TRACKED,
    LEDGER,
    REASON,
    RED_REPORT,
    STEP,
    STEP_START,
    Fake,
    _covered,
    _red,
    _short,
    make_revise,
)


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


def test_6323_a_replacement_steps_revised_holds_naming_an_unadded_case_spends_the_attempt_and_launches_the_next(
        revise):
    step = "one thing works ⟦replacement⟧ ⟦criterion 1⟧"
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-step-start").write_text("step=%s\nsha=%s\n" % (step, STEP_START))
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"]), (out, err)
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    assert reason.startswith("REASON:") and "tests/test_b.py::test_two" in reason, reason


def test_6323_a_replacement_steps_revised_holds_naming_only_earlier_replacement_steps_cases_re_verifies_as_pin_over_them(
        revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    earlier = "the component reads a line ⟦replacement⟧"
    step = "one thing works ⟦replacement⟧ ⟦criterion 1⟧"
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s\n- [ ] %s\n" % (earlier, step))
    (revise.wt / ".tdd" / "issue-12-step-start").write_text("step=%s\nsha=%s\n" % (step, STEP_START))
    added = {"tests/test_b.py": "test_two", "tests/test_c.py": "test_three"}
    monkeypatch.setattr(case_history, "step_commits", lambda text, issue: {"a1"} if text == earlier else set())
    monkeypatch.setattr(case_history, "cases_at", lambda rev, path: {added[path]: ""} if rev == "a1" else {})
    covering = ["tests/test_b.py::test_two", "tests/test_c.py::test_three"]
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\nOUTCOME: REWRITTEN\n" % " | ".join(covering)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, "tests/test_b.py\ntests/test_c.py\n")},
                                            report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin"], (code, out, err)
    words = list(next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", *covering]
    assert (revise.wt / ".tdd" / "verify-red.reason").read_text() == REASON


def _missing_reroute(revise, own_against, added="TARGET_TEST: tests/test_c.py::test_added\nAGAINST_UNMODIFIED: PASSES\n",
                     events=({"kind": "missing", "case": "the widget rounds down"},)):
    """A step whose own Red reported <own_against> and whose `missing` reroute added a case reporting <added>, its
    `reroute` <events> naming the step."""
    (revise.wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_one\nAGAINST_UNMODIFIED: %s\n" % own_against)
    (revise.wt / ".tdd" / "develop-red-missing.out").write_text("TEST_PATH: tests/test_c.py\n" + added)
    (revise.wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps({"event": "reroute", "actor": "conductor", "step": STEP, **e}) + "\n" for e in events))


def _revised_pin(revise):
    """revise red whose revised report PASSES: (code, err, verdict-pin's words or None)."""
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))
    verdict = next((c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin"), None)
    return code, err, (None if verdict is None else list(verdict[1]))


def test_5042_a_revised_pin_on_a_pin_step_with_a_missing_reroute_keeps_its_own_case_and_passes_no_missing_test(revise):
    """#3324: on a pin step (its own Red PASSES) the pin judges the step's own case against the step's criterion, so a
    `missing` reroute adds no --missing-test, whose behaviour that case does not assert."""
    _red(revise)
    _missing_reroute(revise, "PASSES")
    code, err, words = _revised_pin(revise)

    assert "--missing-test" not in words, words
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/test_b.py::test_two"], (code, err)


def test_4770_a_revised_red_reporting_holds_re_verifies_as_pin_over_its_covering_tests_with_no_restore(revise):
    """PRD 044.2, #4907: a revised red whose report says `AGAINST_UNMODIFIED: HOLDS` is re-verified as a pin over the
    tracked ids its `COVERING_TESTS:` line names, each its own argument with its spaces; no restore-production.sh
    after the revise leaf, and no TEST_PATH: of that report (a revise red report never carries one)."""
    _red(revise)
    _covered(revise)
    first = revise(fake=Fake({("wait-leaf.sh", "revise-red-1"): (3, "")}, report=RED_REPORT),
                   argv=("12", "red"), missing=("red-half",))[0]
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: HOLDS") \
        + "COVERING_TESTS: tests/b.test.ts::GET /b > answers two | tests/test_c.py::test_three\n"
    tracked = "tests/b.test.ts\ntests/test_c.py\nveri/thing.py\n"
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, tracked),
                                             ("wait-leaf.sh", "verdict-pin"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert (first, fake.launched()) == (3, ["verdict-pin"]), (code, out, err)
    assert "restore-production.sh" not in fake.names()
    words = list(fake.call("detach-leaf.sh")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/b.test.ts::GET /b > answers two",
                                              "tests/test_c.py::test_three"]


def test_4770_a_holds_steps_red_revise_after_its_verify_pin_reject_restores_nothing_and_launches_the_next_attempt(
        revise):
    """PRD 044.2: a step whose own develop-red.out says `AGAINST_UNMODIFIED: HOLDS` names no TEST_PATH:, so its red
    revise restores no production file at any attempt, and a verify-pin REJECT launches attempt 2 on REVISE_BUDGET."""
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "verify-pin.reason").write_text("VERDICT: REJECT\nthe covering ids miss the criterion\n")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("wait-leaf.sh", "verdict-pin"): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "verdict-pin", "revise-red-2"]), (out, err)
    assert "restore-production.sh" not in fake.names()


def test_4770_a_holds_steps_red_revise_whose_verify_pin_passes_records_the_pass_with_no_test_path(revise):
    """PRD 044.2: a HOLDS step's red revise wrote no test, so its verify-pin PASS is recorded with no TEST_PATH: the
    verify-revised comment posted and red-half's wait re-saved at verdict-pin, exit 0."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, (out, err)
    assert ("comment.sh", ("12", "verify-revised", "red")) in [(c[0], c[1]) for c in fake.calls]
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["at"], record["values"]["revised"]) == ("verdict-pin", True)


def test_4779_a_revised_holds_runs_the_holds_step_gate_on_the_steps_start_before_verify_pin(revise):
    """CY425, PRD 044 D9: a revised red answering HOLDS goes through holds-step.sh, the same empty-diff gate a first-try
    HOLDS does, over the step's start and its COVERING_TESTS: ids, before verdict-pin."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    gate = fake.call("holds-step.sh")
    assert gate[1] == ("12", STEP_START, "tests/test_b.py::test_two")
    assert fake.names().index("holds-step.sh") < [c[1][1] if c[0] == "detach-leaf.sh" else None
                                                  for c in fake.calls].index("verdict-pin")


def test_4779_a_revised_holds_whose_worktree_differs_from_its_launch_head_stops_with_exit_2_and_no_verify_pin(revise):
    """CY425: holds-step.sh exit 2 (the revise leaf edited a file, or a case never ran) bails: no verdict-pin, so a
    production edit is never retired uncommitted on verify-pin's word."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("holds-step.sh", None): (2, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (2, ["revise-red-1"]), (out, err)
    assert "holds-step.sh" in out.splitlines()[-1]


def test_4779_a_revised_holds_whose_covering_case_fails_spends_the_attempt_and_launches_the_next(revise):
    """CY425: holds-step.sh exit 1 (a named case fails) is a REJECT spending the attempt, its reason the failing gate:
    no verdict-pin, attempt 2 launched on REVISE_BUDGET."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("holds-step.sh", None): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"]), (out, err)
    assert "holds-step.sh" in (revise.wt / ".tdd" / "verify-red-2.reason").read_text()


@pytest.mark.parametrize("record", [None, "step=an earlier step\nsha=%s\n" % STEP_START, "step=%s\nsha=\n" % STEP])
def test_4779_a_revised_holds_with_no_step_start_recorded_for_its_step_stops_with_exit_2_running_no_gate(revise, record):
    """CY425: with no start recorded for this step (no file, another step's, or no sha) there is nothing to gate
    against: exit 2, holds-step.sh never run with an empty or stale start and no verdict-pin."""
    _red(revise)
    if record is not None:
        (revise.wt / ".tdd" / "issue-12-step-start").write_text(record)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half", "step-start"))

    assert (code, fake.launched()) == (2, ["revise-red-1"]), (out, err)
    assert "holds-step.sh" not in fake.names()


HOLDS_THEN_WRITTEN = "TEST_PATH: tests/test_n.py\nTARGET_TEST: tests/test_n.py::test_new\n" \
                     "AGAINST_UNMODIFIED: PASSES\nOUTCOME: REWRITTEN\n"


def test_4779_a_holds_steps_red_revise_that_writes_a_passing_test_re_verifies_as_pin_over_that_test(
        revise):
    """PIN.md PN15: a HOLDS step's verify-pin REJECT sends a revise leaf that may write a test instead; its develop-red.out
    names no TEST_PATH:, so the test is the revise report's TEST_PATH: and TARGET_TEST:, re-verified as pin over that one
    id and saved as the step's Red case."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT,
                                            revised=HOLDS_THEN_WRITTEN),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    words = list(next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/test_n.py::test_new"]
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["values"]["test_path"], record["values"]["target_test"]) == (
        "tests/test_n.py", "tests/test_n.py::test_new")


def test_4779_a_holds_steps_red_revise_that_writes_a_failing_test_re_verifies_as_red_over_that_test(revise):
    """PIN.md PN15: a revise leaf answering a HOLDS step's verify-pin REJECT with a test that FAILS is re-verified as red
    over the revise report's TEST_PATH: and TARGET_TEST:, the prediction gated first."""
    _red(revise)
    written = HOLDS_THEN_WRITTEN.replace("AGAINST_UNMODIFIED: PASSES", "AGAINST_UNMODIFIED: FAILS")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED), ("red-divergence.sh", None): (3, "")},
                                            report=HOLDS_REPORT, revised=written),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-red"]), (out, err)
    verdict = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-red")
    assert _short(verdict[1])[-4:] == ("red", ".tdd/issue-12-spec.md", "tests/test_n.py", "tests/test_n.py::test_new")


def test_4779_a_holds_steps_red_revise_that_writes_a_test_but_names_no_test_path_stops_with_exit_2(revise):
    """A HOLDS step's revise report answering PASSES or FAILS with no TEST_PATH: names no test to verify: revise stops
    with exit 2 naming the missing line, launching no verifier."""
    _red(revise)
    written = HOLDS_THEN_WRITTEN.replace("TEST_PATH: tests/test_n.py\n", "")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT,
                                            revised=written),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (2, ["revise-red-1"]), (out, err)
    assert "TEST_PATH" in out.splitlines()[-1]


def test_6441_a_red_revise_that_deletes_the_added_test_and_holds_an_existing_case_passes_pin_and_records_no_frozen_test(
        revise):
    """A verify-pin REJECT naming an existing case: the revise leaf deletes the step's added test and reports HOLDS with
    that case, so the verify-pin PASS finds no added test to freeze."""
    _red(revise)
    _covered(revise)
    (revise.wt / "tests" / "test_b.py").unlink()
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    held = HOLDS_REPORT.replace("tests/test_b.py::test_two", "tests/test_c.py::test_three")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, "tests/test_c.py\n")}, report=added,
                                            revised=held),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == []


def test_4770_a_revised_red_whose_covering_tests_name_an_untracked_path_stops_with_exit_2(revise):
    """PRD 044.2: a revised red's `COVERING_TESTS:` id whose path `git ls-files` does not list is refused by
    covering_tests, and revise stops with exit 2 naming it, launching no verdict-pin."""
    _red(revise)
    report = HOLDS_REPORT.replace("tests/test_b.py::test_two", "tests/test_z.py::test_nine")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, out.splitlines()[-1]) == (2, "stopped at 4 COVERING_TESTS: tests/test_z.py is not tracked"), err
    assert "verdict-pin" not in fake.launched()


def test_6441_a_revised_red_reporting_holds_with_a_why_gates_through_holds_step_then_verify_pin_with_no_divergence_gate(
        revise):
    """`AGAINST_UNMODIFIED: HOLDS — <why>`, as develop-revise.md writes it, takes the bare HOLDS's route."""
    _red(revise)
    _covered(revise)
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    held = HOLDS_REPORT.replace("AGAINST_UNMODIFIED: HOLDS",
                                "AGAINST_UNMODIFIED: HOLDS — an existing case already makes the check")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("red-divergence.sh", None): (3, "")}, report=added, revised=held),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin"], (code, out, err)
    assert "red-divergence.sh" not in fake.names()
    assert fake.call("holds-step.sh")[1] == ("12", STEP_START, "tests/test_b.py::test_two")
    words = list(next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/test_b.py::test_two"]
    assert code == 0, err


def test_6441_a_revised_holds_with_a_why_on_a_step_that_wrote_no_test_needs_no_test_path_or_target_test(revise):
    _red(revise)
    _covered(revise)
    held = HOLDS_REPORT.replace("AGAINST_UNMODIFIED: HOLDS",
                                "AGAINST_UNMODIFIED: HOLDS — an existing case already makes the check")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT,
                                            revised=held),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)

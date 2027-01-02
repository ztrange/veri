"""In-process cases for veri/red_half.py on a red that passes: base check, verdict-pin, discard (#6441, #6739)."""
import importlib
import json
import os

import pytest
from red_half_support import DEVELOP_ONLY, REPORT, STEP, Fake, _pid, make_red


@pytest.fixture
def red(monkeypatch, run_cli, tmp_path):
    """The shared red runner (red_half_support.make_red) for this file's cases."""
    return make_red(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("base", [0, 1, 2])
def test_6441_a_plain_steps_passes_checks_the_base_and_whatever_it_answers_launches_verdict_pin(red, base):
    target = "tests/test_a.py::test_one"
    answers = {("fails-at-base.sh", None): (base, ""), ("wait-leaf.sh", "verdict-pin"): (3, "")}
    code, out, err, fake = red(step="one thing works ⟦criterion 1⟧",
                               fake=Fake(answers, report=REPORT.replace("FAILS", "PASSES")))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", target)], out
    assert fake.launched() == ["develop-red", "verdict-pin"], out
    words = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")
    assert words[words.index("pin"):] == ("pin", ".tdd/issue-12-spec.md", target)


def test_6441_the_verdict_pin_launch_writes_its_reason_and_errors_to_verify_pins_own_files(red):
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    launch = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/verify-pin.reason", ".tdd/verify-pin.err")


def test_6441_a_plain_steps_passes_runs_fails_at_base_in_the_run_worktree(red):
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    assert [c[2] for c in fake.calls if c[0] == "fails-at-base.sh"] == [str(red.wt)], (out, err)


def test_6441_a_verdict_pin_pass_stops_it_naming_the_test_with_no_verdict_red_record_or_comment(red):
    target = "tests/test_a.py::test_one"
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 verify-pin PASS: " + target), out
    assert fake.launched() == ["develop-red", "verdict-pin"]
    assert not [c for c in fake.calls if c[0] in ("tests-frozen.sh", "comment.sh")]


def test_6441_a_cost_over_the_step_budget_after_a_passing_verdict_pin_stops_it_at_the_cost_check(red):
    class SpentOnPin(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "wait-leaf.sh" and args[:1] == ("verdict-pin",):
                self.cost = "12.50\n"
            return super().__call__(name, *args, **kw)

    code, out, err, fake = red(fake=SpentOnPin(report=REPORT.replace("FAILS", "PASSES")))

    assert (code, out.splitlines()[-1]) == (1, "stopped at cost-check spent 12.50 over the step budget 12"), err


def test_6441_a_verdict_pin_reject_leaves_the_pins_reason_as_verify_reds_beside_a_rejected_record(red):
    fused_step = importlib.import_module("veri.fused_step")
    pin_reason = "VERDICT: REJECT\nan existing case already makes the check\n"
    (red.wt / ".tdd" / "verify-pin.reason").write_text(pin_reason)
    answers = {("wait-leaf.sh", "verdict-pin"): (1, "")}
    code, out, err, fake = red(fake=Fake(answers, report=REPORT.replace("FAILS", "PASSES")))

    path = red.wt / ".tdd" / "verify-red.reason"
    reason = path.read_text() if path.exists() else ""
    record = fused_step.rejected(str(red.wt), "12", "red-half", STEP)
    assert (code, reason, record is not None) == (1, pin_reason, True), out


def test_6441_a_verdict_pin_with_no_answer_leaves_verify_reds_reason_as_it_was(red):
    (red.wt / ".tdd" / "verify-red.reason").write_text("an earlier reason\n")
    (red.wt / ".tdd" / "verify-pin.reason").write_text("an unparseable pin verdict\n")
    answers = {("wait-leaf.sh", "verdict-pin"): (2, "")}
    code, out, err, fake = red(fake=Fake(answers, report=REPORT.replace("FAILS", "PASSES")))

    assert (code, (red.wt / ".tdd" / "verify-red.reason").read_text()) == (2, "an earlier reason\n"), out


@pytest.mark.parametrize("verdict, last", [(1, "stopped at 2 wait-leaf.sh verdict-pin exit 1"),
                                           (2, "stopped at 2 wait-leaf.sh verdict-pin exit 2"),
                                           (3, "waiting on verdict-pin")])
def test_6441_a_verdict_pin_wait_of_1_or_2_stops_it_under_stage_label_2_and_of_3_is_waited_on_again(red, verdict, last):
    (red.wt / ".tdd" / "verify-pin.reason").write_text("VERDICT: REJECT\n")
    answers = {("wait-leaf.sh", "verdict-pin"): (verdict, "")}
    code, out, err, fake = red(fake=Fake(answers, report=REPORT.replace("FAILS", "PASSES")))

    assert (code, out.splitlines()[-1]) == (verdict, last), err


@pytest.mark.parametrize("verdict", [1, 2], ids=["REJECT", "no answer"])
def test_6441_resumed_on_its_saved_verdict_pin_wait_it_does_not_pass_a_reject_or_no_answer(red, verdict):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    (red.wt / ".tdd" / "verify-pin.reason").write_text("VERDICT: REJECT\n")
    report = REPORT.replace("FAILS", "PASSES")
    first = red(fake=Fake({("wait-leaf.sh", "verdict-pin"): (3, "")}, report=report))[0]
    code, out, err, fake = red(fake=Fake({("wait-leaf.sh", "verdict-pin"): (verdict, "")}, report=report))

    assert (code, out.splitlines()[-1]) == (verdict, "stopped at 2 wait-leaf.sh verdict-pin exit %d" % verdict), err
    assert (first, fake.calls[0][:2], fake.launched()) == (3, ("wait-leaf.sh", ("verdict-pin",)), []), (out, err)


def test_6441_with_pin_switched_off_a_passes_records_the_skip_and_stops_on_the_pin_pass_line_with_no_verdict_pin(red):
    target = "tests/test_a.py::test_one"
    (red.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    assert fake.launched() == ["develop-red"], out
    assert [c[1] for c in fake.calls if c[0] == "event.sh"] == [("verify-pin-skipped", "reason=switched-off")]
    assert (red.wt / ".tdd" / "verdict-pin.exit").read_text().strip() == "skipped"
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 verify-pin PASS: " + target)


@pytest.mark.parametrize("at, switched_off", [(None, False), (None, True), ("verdict-pin", False), ("skipped-pin", True)],
                         ids=["first PASS", "first skip", "revised PASS", "revised skip"])
def test_6739_a_plain_steps_pin_pass_or_skip_runs_discard_passing_in_the_worktree_then_stops(red, at, switched_off):
    target = "tests/test_a.py::test_one"
    if switched_off:
        (red.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    if at:
        values = {"refresh": 0, "test_path": "tests/test_a.py", "target_test": target, "revised": True}
        (red.wt / ".tdd" / "issue-12-red-half-wait").write_text(json.dumps({"conductor": None, "at": at,
                                                                             "values": values}))
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    assert [c[1:3] for c in fake.calls if c[0] == "discard-passing.sh"] == [(("12",), str(red.wt))], (out, err)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 verify-pin PASS: " + target), out


@pytest.mark.parametrize("exit_code", [1, 2])
def test_6739_a_discard_passing_exit_1_or_2_stops_it_at_that_call_with_no_pin_pass_line(red, exit_code):
    answers = {("discard-passing.sh", None): (exit_code, "")}
    code, out, err, fake = red(fake=Fake(answers, report=REPORT.replace("FAILS", "PASSES")))

    assert (code, out.splitlines()[-1]) == (exit_code, "stopped at 2 discard-passing.sh 12 exit %d" % exit_code), err
    assert "verify-pin PASS:" not in out


@pytest.mark.parametrize("step, test_path, target", [
    (STEP, None, "tests/test_b.py::test_held"),
    ("port it: replaces 'case one' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 1⟧", "tests/test_a.py",
     "tests/test_a.py::test_one"),
], ids=["revised HOLDS", "replaces-case"])
def test_6739_a_revised_holds_or_replaces_case_pin_pass_stops_with_no_discard(red, step, test_path, target):
    values = {"refresh": 0, "test_path": test_path, "target_test": target, "revised": True}
    (red.wt / ".tdd" / "issue-12-red-half-wait").write_text(json.dumps({"conductor": None, "at": "verdict-pin",
                                                                         "values": values}))
    code, out, err, fake = red(step=step)

    assert "discard-passing.sh" not in fake.names(), (out, err)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 verify-pin PASS: " + target), out


def test_6739_a_discard_cut_off_before_the_tick_is_finished_with_no_develop_red_leaf(red):
    (red.wt / ".tdd" / "issue-12-discarded").write_text(STEP + "\ntests/test_a.py::test_one\n1\n")
    code, out, err, fake = red()

    assert [c[1:3] for c in fake.calls if c[0] == "discard-passing.sh"] == [(("12",), str(red.wt))], (out, err)
    assert fake.launched() == [], out
    assert code == 1 and out.splitlines()[-1].startswith("stopped at 2 verify-pin PASS: "), out


@pytest.mark.parametrize("cut_off, target", [(False, "tests/test_a.py::test_one"), (True, "tests/test_b.py::test_cut")])
def test_6741_a_discard_passing_that_inserted_an_early_code_step_stops_on_the_early_code_line(red, cut_off, target):
    if cut_off:
        (red.wt / ".tdd" / "issue-12-discarded").write_text("%s\n%s\n1\n" % (STEP, target))
    answers = {("discard-passing.sh", None): (0, "retired\nearly-code step inserted\n")}
    code, out, err, fake = red(fake=Fake(answers, report=REPORT.replace("FAILS", "PASSES")))

    assert (code, out.splitlines()[-1]) == (
        1, "stopped at 2 verify-pin PASS, early-code step inserted: " + target), (out, err)


def test_6741_after_the_early_code_stop_no_wait_record_is_left_and_the_next_call_launches_develop_red(red):
    record = red.wt / ".tdd" / "issue-12-red-half-wait"
    values = {"refresh": 0, "test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one",
              "revised": True, "posted": True}
    record.write_text(json.dumps({"conductor": None, "at": "skipped-pin", "values": values, "step": STEP}))
    (red.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    code, out, err, first = red(answers={("discard-passing.sh", None): (0, "early-code step inserted\n")})
    left = record.exists()
    again = red(fake=Fake(DEVELOP_ONLY))[3]

    assert out.splitlines()[-1].startswith("stopped at 2 verify-pin PASS, early-code step inserted: "), (out, err)
    assert (left, again.launched()[:1], "discard-passing.sh" in again.names()) == (False, ["develop-red"], False)


def test_6739_a_discarded_record_naming_another_step_launches_develop_red_with_no_discard(red):
    (red.wt / ".tdd" / "issue-12-discarded").write_text("zero ⟦criterion 1⟧\ntests/test_a.py::test_one\n1\n")
    code, out, err, fake = red(fake=Fake(DEVELOP_ONLY))

    assert ("discard-passing.sh" in fake.names(), fake.launched()[:1]) == (False, ["develop-red"]), (out, err)


def test_6441_with_pin_switched_off_a_plain_steps_passes_still_runs_fails_at_base_on_the_target_test(red):
    (red.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", "tests/test_a.py::test_one")], (out, err)


def test_6441_a_plain_steps_passes_with_a_bare_target_test_hands_fails_at_base_the_full_case_id(red):
    report = REPORT.replace("FAILS", "PASSES").replace("tests/test_a.py::test_one", "test_one")
    code, out, err, fake = red(fake=Fake(report=report))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", "tests/test_a.py::test_one")], (out, err)


def test_6441_a_plain_steps_passes_with_a_bare_target_test_launches_verdict_pin_over_the_full_case_id(red):
    report = REPORT.replace("FAILS", "PASSES").replace("tests/test_a.py::test_one", "test_one")
    code, out, err, fake = red(fake=Fake({("wait-leaf.sh", "verdict-pin"): (3, "")}, report=report))

    words = next((c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin"), ())
    assert words[-3:] == ("pin", ".tdd/issue-12-spec.md", "tests/test_a.py::test_one"), (out, err)


def test_6323_a_replacement_steps_passes_is_a_rejected_red_with_a_reason_and_a_rejected_record(red):
    fused_step = importlib.import_module("veri.fused_step")
    step = "the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧"
    code, out, err, fake = red(step=step, fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    path = red.wt / ".tdd" / "verify-red.reason"
    reason = path.read_text() if path.exists() else ""
    record = fused_step.rejected(str(red.wt), "12", "red-half", step)
    assert (code, len(reason.splitlines()), record is not None, "verdict-red" in fake.launched()) == (1, 1, True, False)


def test_6660_a_red_green_branch_repair_steps_passes_is_a_rejected_red_with_no_verdict_pin(red):
    fused_step = importlib.import_module("veri.fused_step")
    step = "fix what verify-branch rejected: a blank line is skipped ⟦branch-repair⟧"
    code, out, err, fake = red(step=step, fake=Fake(report=REPORT.replace("FAILS", "PASSES")))

    path = red.wt / ".tdd" / "verify-red.reason"
    reason = path.read_text() if path.exists() else ""
    record = fused_step.rejected(str(red.wt), "12", "red-half", step)
    assert (code, len(reason.splitlines()), record is not None, "verdict-pin" in fake.launched()) == (1, 1, True, False)

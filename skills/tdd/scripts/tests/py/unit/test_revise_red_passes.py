"""In-process cases for veri/revise.py: a revised red that reports PASSES or FAILS, its gates and its records."""
import json

import pytest
from revise_support import LEDGER, RED_REPORT, RED_VALUES, STEP, Fake, _red, _short, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


def test_red_restores_production_gates_the_prediction_and_on_pass_records_and_resaves_red_halfs_wait(revise):
    """PRD 038.9 criteria 1, 4, 5: REVISE.md sub-steps 3-5 for red, red-half's record not needed. The test checked,
    recorded and saved is RED_REPORT's tests/test_b.py, which develop-red.out and the revise report both name."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    names = fake.names()
    assert code == 0, out
    assert fake.call("restore-production.sh")[1] == ("tests/test_b.py",)
    assert names.index("restore-production.sh") < names.index("detach-leaf.sh")
    gate = fake.call("red-divergence.sh")
    assert (gate[1], gate[4]["stdin"], gate[4]["out"]) == (
        (".tdd/red-prediction.md", ".tdd/red-run-output.txt"), "the revise-red-1.out report\n",
        ".tdd/verify-red.reason")
    assert fake.launched() == ["revise-red-1", "verdict-red"]
    verdict = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert _short(verdict[1])[-4:] == ("red", ".tdd/issue-12-spec.md", "tests/test_b.py", "tests/test_b.py::test_two")
    tail = [(c[0], c[1]) for c in fake.calls[names.index("wait-leaf.sh", names.index("red-divergence.sh")) + 1:]]
    assert tail == [("tests-frozen.sh", ("record", "--step", STEP, "--red-case", "tests/test_b.py::test_two",
                                         "tests/test_b.py")),
                    ("red-setup.sh", ("record", "12")), ("comment.sh", ("12", "verify-revised", "red"))]
    assert fake.call("red-setup.sh")[4]["stdin"] == "the revise-red-1.out report\n"
    assert [c[4]["stdin"] for c in fake.calls if c[0] == "extract-result.sh"][0] == "the develop-red.out report\n"
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["at"], record["values"]) == ("verdict-red", {
        **RED_VALUES, "test_path": "tests/test_b.py", "target_test": "tests/test_b.py::test_two", "revised": True})
    assert not (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").exists()


def test_4692_a_revised_red_reporting_against_unmodified_passes_with_a_why_re_verifies_as_pin_with_no_divergence_gate(revise):
    """REVISE.md sub-steps 4-5: `AGAINST_UNMODIFIED: PASSES — <why>` is a pin, so verdict-pin, never verdict-red."""
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS",
                                "AGAINST_UNMODIFIED: PASSES — the case passes on the unmodified tree")
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin"], err
    assert "red-divergence.sh" not in fake.names()
    assert code == 0, err
    verdict = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")
    words = list(verdict[1])
    assert words[words.index("pin") + 1:words.index("pin") + 2] == [".tdd/issue-12-spec.md"], words


@pytest.mark.parametrize("at_base", [0, 1, 2])
def test_6441_a_plain_steps_revised_red_reporting_passes_runs_fails_at_base_on_the_revised_case_then_verify_pin(
        revise, at_base):
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("fails-at-base.sh", None): (at_base, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    seen = [(c[0], c[1], c[2]) if c[0] == "fails-at-base.sh" else c[1][1]
            for c in fake.calls if c[0] in ("fails-at-base.sh", "detach-leaf.sh")]
    assert seen == ["revise-red-1", ("fails-at-base.sh", ("12", "tests/test_b.py::test_two"), str(revise.wt)),
                    "verdict-pin"], (code, out, err)
    assert code == 0, err


def test_6739_a_plain_steps_revised_red_reporting_passes_records_no_frozen_test_past_its_verify_pin_pass(revise):
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [(c[0], c[1]) for c in fake.calls
            if c[0] == "red-setup.sh" or c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == [
        ("red-setup.sh", ("record", "12"))]


def test_6739_a_replaces_case_steps_revised_red_reporting_passes_records_its_replacement_case_past_the_pin(revise):
    step = "port it: replaces 'case one' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧"
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == [
        ("record", "--step", step, "--red-case", "tests/test_b.py::test_two", "tests/test_b.py")]


def test_6441_with_pin_switched_off_a_plain_steps_revised_passes_still_runs_fails_at_base_on_the_revised_case(revise):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", "tests/test_b.py::test_two")], (out, err)


def test_6441_a_plain_steps_revised_passes_with_a_bare_target_test_hands_fails_at_base_the_full_case_id(revise):
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES").replace(
        "tests/test_b.py::test_two", "test_two")
    code, out, err, fake = revise(fake=Fake(report=report, revised=report), argv=("12", "red"), missing=("red-half",))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", "tests/test_b.py::test_two")], (out, err)


@pytest.mark.parametrize("step", [
    "port it: replaces 'case one' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧",
    "repair the red check ⟦ci-repair⟧ ⟦criterion 2⟧"])
def test_6441_a_replaces_case_or_ci_repair_steps_revised_red_reporting_passes_launches_verify_pin_without_fails_at_base(
        revise, step):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert ("fails-at-base.sh" in fake.names(), fake.launched(), code) == (
        False, ["revise-red-1", "verdict-pin"], 0), (out, err)


def test_6323_a_replacement_steps_revised_red_reporting_passes_spends_the_attempt_and_launches_the_next_never_verify_pin(
        revise):
    step = "one thing works ⟦replacement⟧ ⟦criterion 1⟧"
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "revise-red-2"], (code, out, err)
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    assert reason.startswith("REASON:") and "⟦replacement⟧" in reason, reason


def test_6660_a_red_green_branch_repair_steps_revised_red_reporting_passes_spends_the_attempt_and_launches_no_verdict_pin(
        revise):
    step = "fix what verify-branch rejected: a blank line is skipped ⟦branch-repair⟧"
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "revise-red-2"], (code, out, err)
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    assert reason.startswith("REASON:") and "⟦branch-repair⟧" in reason, reason


def test_4692_a_revised_red_reporting_against_unmodified_fails_with_a_why_still_gates_and_re_verifies_as_red(revise):
    """`AGAINST_UNMODIFIED: FAILS — <why>` stays a red: red-divergence.sh, then verdict-red, never verdict-pin."""
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS",
                                "AGAINST_UNMODIFIED: FAILS — the case fails on the unmodified tree")
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert "red-divergence.sh" in fake.names(), err
    assert fake.launched() == ["revise-red-1", "verdict-red"], err


@pytest.mark.parametrize("gate", [0, 1, 2])
def test_a_red_prediction_gate_exit_0_1_or_2_spends_the_attempt_without_a_verifier(revise, gate):
    """PRD 038.9 criterion 4: REVISE.md sub-step 4; only exit 3 (matched) re-verifies."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (gate, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"])
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    if gate == 1:
        assert reason == "REASON: prediction not written before the run\n"
    if gate == 2:
        assert reason == "REASON: the revised red carries no readable PREDICTION: line\n"


@pytest.mark.parametrize("phase, line", [("green", "OUTCOME: IMPOSSIBLE"), ("red", "OUTCOME: IMPOSSIBLE"),
                                         ("green", "WRONG_TEST: the test asserts x"),
                                         ("green", "SUPERSEDED: tests/test_c.py::test_c")])
def test_it_stops_with_exit_1_naming_the_report_line_that_routes_the_revise_elsewhere(revise, phase, line):
    """PRD 038.9 criterion 7 (RVS7): those answers are the conductor's routes, never another attempt or verifier."""
    _red(revise)
    report = (RED_REPORT if phase == "red" else "OUTCOME: REWRITTEN\nAGAINST_UNMODIFIED: N/A\n") + line + "\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", phase))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 " + line)
    assert fake.launched() == ["revise-%s-1" % phase]


@pytest.mark.parametrize("gate, marked", [(0, True), (1, False), (2, True)])
def test_a_diverged_or_unreadable_red_prediction_writes_the_mark_and_preserves_the_attempt_best_effort(
        revise, gate, marked):
    """PRD 038.9 RVS4: REVISE.md sub-step 4's exit 0 or 2 (a PREDICTION: DIVERGED report gates 0) is marked
    `prediction-diverged` and its tree preserved; preserve-attempt.sh's failure goes on."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (gate, ""),
                                             ("preserve-attempt.sh", None): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    marks = [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("prediction-diverged",)]
    preserved = [c[1] for c in fake.calls if c[0] == "preserve-attempt.sh"]
    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"])
    assert (len(marks), preserved) == ((1, [("12", STEP, "revise-red", "1", "prediction-diverged")]) if marked
                                       else (0, []))
    if marked:
        assert (marks[0][1], marks[0][3]["VERI_ACTOR"], marks[0][3]["VERI_STEP"]) == (
            ("prediction-diverged",), "conductor", STEP)


def test_a_tests_frozen_record_exit_2_on_a_revised_red_pass_is_exit_2_4433(revise):
    """Review of #4437 (RVS8): the record could not answer, so the PASS is not recorded and no comment posts."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""), ("tests-frozen.sh", "record"): (2, "")},
                                            report=RED_REPORT), argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (2, ["revise-red-1", "verdict-red"])
    record_at = next(i for i, c in enumerate(fake.calls) if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",))
    assert "comment.sh" not in fake.names()[record_at:]
    assert not (revise.wt / ".tdd" / "issue-12-red-half-wait").exists()


def test_a_tests_frozen_record_exit_1_on_a_revised_red_pass_spends_the_attempt_with_its_stdout_the_reason_4433(revise):
    """Review of #4437 (REVISE.md sub-step 5): the step's own Red case is gone, a verify-red REJECT that spends
    REVISE_BUDGET, so attempt 2 launches on that reason."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""),
                                             ("tests-frozen.sh", "record"): (1, "tests/test_b.py::test_two gone\n"),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "verdict-red", "revise-red-2"])
    assert (revise.wt / ".tdd" / "verify-red-2.reason").read_text() == "tests/test_b.py::test_two gone\n"


@pytest.mark.parametrize("setup_code", [2, 3])
def test_5140_a_red_setup_record_exit_2_or_3_still_records_the_revised_red_pass(revise, setup_code):
    """red-setup.sh record answers 2 or 3 when there is no setup to record; the PASS is recorded all the same."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""),
                                             ("red-setup.sh", "record"): (setup_code, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("red-setup.sh")[1] == ("record", "12")
    assert fake.names()[-1] == "comment.sh"
    assert (revise.wt / ".tdd" / "issue-12-red-half-wait").exists()

"""In-process cases for veri/revise.py: the diff phase (#4435, #6574, #6660, #6661)."""
import importlib
import json
import os

import pytest
from revise_support import BRANCH_BASE, DSTEP, REASON, STEP_BASE, Fake, _diff_files, _short, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


RENAMED = ("step renamed and changed test cases, so the step must be split: "
           "tests/test_a.py::test_old -> test_new\n")


def test_4435_diff_attempt_1_launches_revise_diff_1_from_the_diff_reason_with_no_red_half_record(revise):
    """DST7: the diff phase joins revise.sh (S10); a diff step has no Red, so no red-half record is read."""
    _diff_files(revise)
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-diff-1"), err
    assert fake.call("build-develop-prompt.sh")[1] == ("revise", "diff", ".tdd/issue-12-spec.md", DSTEP, "make unit",
                                                       ".tdd/verify-diff.reason", "make unit")
    assert fake.launched() == ["revise-diff-1"]
    assert (revise.wt / ".tdd" / "verify-diff-1.reason").read_text() == REASON


def test_4435_diff_after_its_leaf_it_runs_no_cost_check_and_re_verifies_against_the_original_step_base(revise):
    """DST7: suite-reported.sh and diff-leaf-deviation.sh for revise-diff-<k>, then verdict-diff on the step base the
    rejection was about; no step-cost line, no prediction check."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  answers={("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-diff"), err
    names = fake.names()
    assert not {"step-cost.sh", "red-divergence.sh", "tests-frozen.sh"} & set(names)
    assert [(c[0], c[1]) for c in fake.calls if c[0] in ("suite-reported.sh", "diff-leaf-deviation.sh")] == [
        ("suite-reported.sh", ("revise-diff-1",)),
        ("diff-leaf-deviation.sh", ("revise-diff-1", STEP_BASE, ".tdd/issue-12.md"))]
    launch = fake.call("detach-leaf.sh")
    assert _short(launch[1]) == ("supervise.sh", "verdict-diff", "run-verdict.sh", "--step", DSTEP, "--fast-cmd",
                                 "make unit", "--branch-base", BRANCH_BASE, "diff", ".tdd/issue-12-spec.md",
                                 STEP_BASE)


def test_4435_diff_a_revised_pass_re_saves_diff_steps_wait_naming_the_revise_leaf(revise):
    """DST7, S15: diff-step.sh called again goes on from its verdict to the flip check and the tick,
    reading the FLIP: line of the revise leaf that made the last commit."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))

    assert code == 0, err
    record = json.loads((revise.wt / ".tdd" / "issue-12-diff-step-wait").read_text())
    assert (record["at"], record["values"]["step_base"], record["values"]["leaf"]) == (
        "verdict-diff", STEP_BASE, "revise-diff-1")
    assert not (revise.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert fake.call("comment.sh", "12")[1] == ("12", "verify-revised", "diff")


def test_4435_diff_a_reject_naming_a_case_renamed_and_changed_stops_exit_1_with_no_leaf(revise):
    """DST7, #2594: the plan split is the conductor's, so no revise leaf runs and no attempt is spent."""
    _diff_files(revise, reason=RENAMED)
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))

    assert code == 1, err
    assert (fake.launched(), [c for c in fake.calls if c[0] == "event.sh"]) == ([], [])
    assert "renamed and changed" in out.splitlines()[-1]


def test_4435_diff_with_no_rejected_record_is_exit_2(revise):
    _diff_files(revise, rejected=False)
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))

    assert (code, fake.launched()) == (2, [])
    assert out.splitlines()[-1] == "stopped at 1 no .tdd/issue-12-diff-step-rejected-wait"


def test_4435_diff_a_revise_report_of_outcome_impossible_stops_exit_1_before_any_check_or_re_verify(revise):
    """DST7: the diff phase's route, as refactor's: the leaf says the step cannot be met as stated."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  fake=Fake(report="OUTCOME: IMPOSSIBLE\n"))

    assert code == 1, err
    assert out.splitlines()[-1] == "stopped at 3 OUTCOME: IMPOSSIBLE"
    assert (fake.launched(), "suite-reported.sh" in fake.names()) == ([], False)


def test_4435_diff_a_one_commit_revise_leaf_deviation_exit_3_goes_on_to_the_re_verify(revise):
    """diff-leaf-deviation.sh exit 3 (the one-commit flow) is the normal case, never a stop."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), answers={
        ("diff-leaf-deviation.sh", None): (3, ""), ("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, out.splitlines()[-1], fake.launched()) == (3, "waiting on verdict-diff", ["verdict-diff"]), err


def test_6574_diff_the_revised_caller_breaks_run_in_slices_and_the_next_call_only_waits_on_them(revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    _diff_files(revise)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (tdd / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": step,
         "values": {"step_base": STEP_BASE, "leaf": "develop-diff"}}))
    (revise.wt / "app.py").write_text("one = strip(a)\n")
    (tdd / "revise-diff-1.out").write_text(
        "OUTCOME: REWRITTEN\nCALLER_BREAK: app.py | strip(a) | strip(z)\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    answers = {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n"),
               ("detach-command.sh", "wait"): (3, "")}
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})

    second = revise(argv=("12", "diff"), missing=("red-half",), answers=answers)
    third = revise(argv=("12", "diff"), missing=("red-half",), answers=answers)

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (second, third)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1])[:3] for c in second[3].calls if c[0] == "detach-command.sh"]
    assert started == [("start", "caller-breaks", "break-check.sh"), ("wait", "caller-breaks")]
    assert [(c[0], c[1][:2]) for c in third[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]
    assert second[3].launched() == third[3].launched() == []
    record = json.loads((tdd / "issue-12-revise-wait").read_text())
    assert (record["at"], record["values"]["k"]) == ("caller-breaks", 1)


def test_6574_diff_a_revised_caller_break_row_with_no_answer_stops_with_exit_2_and_launches_no_leaf(
        revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    _diff_files(revise)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (tdd / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": step,
         "values": {"step_base": STEP_BASE, "leaf": "develop-diff"}}))
    (revise.wt / "app.py").write_text("one = strip(a)\n")
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\n%s\nSUITE: make unit 1 passed\n" % row)
    (tdd / "caller-breaks.out").write_text("%s: no-answer\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})

    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), answers={
        ("git", "rev-list"): (0, STEP_BASE + "\n"), ("detach-command.sh", "wait"): (1, "2\n"),
        ("wait-leaf.sh", "verdict-diff"): (3, ""), ("wait-leaf.sh", "revise-diff-2"): (3, "")})

    assert (code, fake.launched()) == (2, []), (out, err)


def test_6660_a_revised_extra_code_step_whose_revise_report_lacks_a_line_for_a_behaviour_spends_the_attempt(revise):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    _diff_files(revise, step=step)
    report = "OUTCOME: REWRITTEN\nSUITE: ok\nNEEDED: a cam lifts | the goal asks for it\n"
    revise(argv=("12", "diff"), missing=("red-half",),
           fake=Fake({("wait-leaf.sh", "revise-diff-1"): (3, "")}, report=report))
    (revise.wt / ".tdd" / "revise-diff-2.out").write_text(report)

    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), fake=Fake(
        {("wait-leaf.sh", "verdict-diff"): (3, ""), ("wait-leaf.sh", "revise-diff-2"): (3, "")}, report=report))

    assert (code, fake.launched()) == (3, ["revise-diff-2"]), out + err
    said = (revise.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in said, "a cam lifts" in said) == (True, False)


class EchoesReport(Fake):
    """extract-result.sh answers the report it is handed, so each leaf's own lines are told apart."""

    def __call__(self, name, *args, **kw):
        answered = super().__call__(name, *args, **kw)
        return (0, kw["stdin"], "") if os.path.basename(name) == "extract-result.sh" else answered


def test_6660_a_revised_extra_code_steps_verifier_is_handed_the_revise_reports_lines_not_the_first_attempts(revise):
    extra_code = importlib.import_module("veri.extra_code")
    step = extra_code.step(["a cam lifts"])
    _diff_files(revise, step=step)
    (revise.wt / ".tdd" / "develop-diff.out").write_text("SUITE: ok\nNOT_NEEDED: a cam lifts | nothing asks for it\n")
    (revise.wt / ".tdd" / "revise-diff-1.out").write_text(
        "OUTCOME: REWRITTEN\nSUITE: ok\nNEEDED: a cam lifts | the goal asks for it\n")
    revise(argv=("12", "diff"), missing=("red-half",),
           fake=EchoesReport({("wait-leaf.sh", "revise-diff-1"): (3, "")}))

    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  fake=EchoesReport({("wait-leaf.sh", "verdict-diff"): (3, "")}))

    assert (code, fake.launched()) == (3, ["verdict-diff"]), out + err
    launch = fake.call("detach-leaf.sh")[1]
    assert launch[launch.index("--step") + 1] == (
        "delete the extra code of what verify-branch rejected: a cam lifts\n"
        "NEEDED: a cam lifts | the goal asks for it\n"
        " ⟦diff-checked⟧ ⟦branch-repair⟧")


def test_6661_diff_a_revised_break_neither_run_notices_spends_no_attempt_and_gets_the_only_pair_of_steps(
        revise, monkeypatch, run_cli, tmp_path):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    _diff_files(revise, step=step)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (revise.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    rejected_row, row = "CALLER_BREAK: app.py | strip(b) | strip(y)", "CALLER_BREAK: app.py | strip(a) | strip(z)"
    (tdd / "develop-diff.out").write_text(rejected_row + "\nSUITE: make unit 1 passed\n")
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\n%s\nSUITE: make unit 1 passed\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = [row + ": unpinned\n"] * 2

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (tdd / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), fake=Runs(
        {("git", "rev-list"): (0, STEP_BASE + "\n"), ("wait-leaf.sh", "verdict-diff"): (3, "")}))

    assert (code, out.splitlines()[-1], runs, fake.launched()) == (
        3, "waiting on verdict-diff", [], ["verdict-diff"]), (out, err)

    passed, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))
    assert (passed, fake.launched()) == (0, []), (out, err)
    monkeypatch.setattr(fused, "run_script", Fake())
    finished, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert finished == 0, (out, err)
    ledger = (tdd / "issue-12.md").read_text()
    added = [line for line in ledger.split(step + "\n", 1)[1].splitlines() if line.startswith("- [ ] ")]
    assert [("strip(a)" in line, "strip(b)" in line) for line in added] == [(True, False)] * 2, ledger
    assert ["⟦diff-checked⟧" in line for line in added] == [True, False], ledger
    assert ["⟦replacement⟧" in line for line in added] == [False, True], ledger


def test_6661_diff_the_revised_second_caller_break_run_is_sliced_and_the_next_call_only_waits_on_it(
        revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    _diff_files(revise, step=step)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (revise.wt / "app.py").write_text("one = strip(a)\n")
    (tdd / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\n%s\nSUITE: make unit 1 passed\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    answered = tdd / "caller-breaks.out"

    class Runs(Fake):
        """A started check has no output, and is still running until <answered> holds some."""

        def __call__(self, name, *args, **kw):
            result = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                answered.write_text("")
            if os.path.basename(name) == "detach-command.sh" and args[0] == "wait":
                return (1, "2\n", "") if answered.read_text() else (3, "", "")
            return result

    def call():
        return revise(argv=("12", "diff"), missing=("red-half",), fake=Runs(
            {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n")}))

    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    call()
    answered.write_text(row + ": unpinned\n")

    third = call()
    fourth = call()

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (third, fourth)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1]) for c in third[3].calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert started == [("start", "caller-breaks", "break-check.sh",
                        ".tdd/caller-breaks.jsonl", "tests/test_slow_app.py", "--", "make", "unit")]
    assert [(c[0], c[1][:2]) for c in fourth[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]
    assert third[3].launched() == fourth[3].launched() == []

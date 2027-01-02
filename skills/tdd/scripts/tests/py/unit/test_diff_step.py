"""In-process cases for veri/diff_step.py, the module diff-step.sh is a shim over (PRD 038.3, #4435)."""
import importlib
import json
import os

import pytest

from diff_step_support import (
    BRANCH_BASE,
    FLIP,
    LEDGER,  # noqa: F401
    POSSIBLE_BUG,
    QUALITY,
    STEP,
    STEP_BASE,
    Fake,  # noqa: F401
    _short,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


LINT = "lint passes ⟦lint-repair⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"


def _clean(diff, step=STEP, **kw):
    """The three calls of a clean step: the leaf's launch, its wait and the verifier's launch, the verifier's wait and
    the close; each returns (code, stdout, stderr, fake)."""
    first = diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")}, **kw)
    second = diff(step=step, answers={("wait-leaf.sh", "verdict-diff"): (3, "")}, **kw)
    third = diff(step=step, **kw)
    return first, second, third


@pytest.mark.parametrize("step", [STEP, LINT])
def test_4435_a_diff_checked_step_runs_its_clean_path_in_order_over_three_sliced_calls_ending_on_step_ticks_next(
        diff, step):
    """DST1, DST2, DST5: the step base from the ledger's last commit, the develop-diff leaf, suite-reported.sh,
    diff-leaf-deviation.sh, the verdict-diff verifier, then step-tick.sh; each wait sliced."""
    first, second, third = _clean(diff, step)

    assert (first[0], first[1].splitlines()[-1]) == (3, "waiting on develop-diff")
    calls = [(c[0], _short(c[1])) for c in first[3].calls]
    assert calls[0] == ("git", ("log", "-1", "--format=%H", "--", ".tdd/issue-12.md"))
    assert calls[1] == ("git", ("diff", "--name-only", STEP_BASE + "..HEAD"))
    assert calls[2] == ("build-develop-prompt.sh", ("diff", ".tdd/issue-12-spec.md", step, "make unit", "make unit"))
    assert first[3].call("build-develop-prompt.sh")[4]["out"] == ".tdd/develop-diff.prompt"
    launch = first[3].call("detach-leaf.sh")
    assert _short(launch[1]) == ("supervise.sh", "develop-diff", "run-leaf.sh", ".tdd/develop-diff.prompt",
                                 "--permission-mode", "bypassPermissions")
    assert (launch[3]["VERI_ISSUE"], launch[3]["VERI_STEP"]) == ("12", step)
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/develop-diff.out", ".tdd/develop-diff.err")

    assert (second[0], second[1].splitlines()[-1]) == (3, "waiting on verdict-diff")
    calls = [(c[0], _short(c[1])) for c in second[3].calls]
    assert calls[:3] == [("wait-leaf.sh", ("develop-diff",)), ("suite-reported.sh", ("develop-diff",)),
                         ("diff-leaf-deviation.sh", ("develop-diff", STEP_BASE, ".tdd/issue-12.md"))]
    verdict = second[3].call("detach-leaf.sh")
    assert _short(verdict[1]) == ("supervise.sh", "verdict-diff", "run-verdict.sh", "--step", step, "--fast-cmd",
                                  "make unit", "--branch-base", BRANCH_BASE, "diff", ".tdd/issue-12-spec.md",
                                  STEP_BASE)
    assert (verdict[4]["out"], verdict[4]["err"]) == (".tdd/verify-diff.reason", ".tdd/verify-diff.err")

    assert third[0] == 0, third[2]
    calls = [(c[0], _short(c[1])) for c in third[3].calls]
    assert calls == [("wait-leaf.sh", ("verdict-diff",)), ("step-tick.sh", ("12",))]
    scripts = os.path.dirname(os.path.dirname(os.path.realpath(importlib.import_module("veri.fused").__file__)))
    assert third[3].paths[-1] == os.path.join(scripts, "step-tick.sh")
    assert third[1].splitlines()[-1] == "next=cycle"
    for _, out, _, fake in (first, second, third):
        assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("reset",), ("commit",), ("rebase",))]
        assert "MARKER-4435" not in out


def test_4435_with_diff_switched_off_it_launches_no_verifier_marks_the_skip_writes_skipped_and_goes_on(diff):
    """DST4: ADR-0033's skip, then the tick in the same call."""
    diff(skip="diff", answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(skip="diff")

    assert code == 0, err
    assert fake.launched() == []
    mark = fake.call("event.sh")
    assert (mark[1], mark[3]["VERI_ACTOR"], mark[3]["VERI_STEP"]) == (
        ("verify-diff-skipped", "reason=switched-off"), "conductor", STEP)
    assert (diff.wt / ".tdd" / "verdict-diff.exit").read_text() == "skipped\n"
    names = fake.names()
    assert names.index("diff-leaf-deviation.sh") < names.index("event.sh") < names.index("step-tick.sh")


def test_4435_a_cycle_step_with_no_diff_checked_mark_is_exit_2_before_any_call(diff):
    """A cycle step must never get a develop-diff leaf."""
    code, out, err, fake = diff(step="one thing works ⟦criterion 1⟧")

    assert (code, fake.calls) == (2, [])
    assert "no open ⟦diff-checked⟧ step" in err


@pytest.mark.parametrize("answers, last", [
    ({("wait-leaf.sh", "develop-diff"): (2, "")}, "stopped at develop wait-leaf.sh develop-diff exit 2"),
    ({("diff-leaf-deviation.sh", None): (2, "")}, None),
])
def test_4435_a_killed_develop_diff_leaf_or_a_deviation_check_exit_2_is_exit_2_with_no_verifier(diff, answers, last):
    """DIFF-CHECKED.md: a supervisor exit 2 on the leaf is killed-stuck, and diff-leaf-deviation.sh exit 2 bails;
    neither reaches the verifier."""
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(answers=answers)

    assert (code, fake.launched()) == (2, [])
    assert "step-tick.sh" not in fake.names()
    if last:
        assert out.splitlines()[-1] == last
        assert "suite-reported.sh" not in fake.names()


def test_4435_a_develop_diff_leaf_with_no_suite_line_stops_exit_2_with_no_verifier(diff):
    """DST1, CY92: suite-reported.sh exit 2 launches no verifier; the adjudication is the conductor's."""
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(answers={("suite-reported.sh", None): (2, "")})

    assert (code, out.splitlines()[-1]) == (2, "stopped at develop suite-reported.sh develop-diff 2> "
                                                ".tdd/suite-reported.err exit 2")
    assert (fake.launched(), "diff-leaf-deviation.sh" in fake.names()) == ([], False)


def test_4709_a_step_only_quoting_diff_checked_in_its_prose_is_exit_2_before_any_call(diff):
    code, out, err, fake = diff(step="document the `⟦diff-checked⟧` mark in `a.md` ⟦criterion 1⟧")

    assert (code, fake.calls) == (2, [])
    assert "no open ⟦diff-checked⟧ step" in err


def test_4760_a_test_quality_step_whose_leaf_reports_a_possible_bug_launches_no_verdict_diff(diff):
    """SG2, SG3: the strengthened case red, reverted and uncommitted, is a possible bug, not a step a verify-diff REJECT
    can stop."""
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG + FLIP)

    assert fake.launched() == []
    assert "run-verdict.sh" not in [os.path.basename(a) for c in fake.calls for a in c[1]]
    assert code == 0, err


def test_4760_a_test_quality_step_whose_leaf_reports_a_possible_bug_over_a_commit_stops_exit_2_and_ticks_nothing(diff):
    """SG2: a POSSIBLE-BUG: line is a claim that the leaf committed nothing; with commits since the step base the claim
    is false, so the step is neither ticked unjudged nor routed: no answer, exit 2."""
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, answers={("git", "diff"): (0, "tests/test_a.py\n")},
                                report="SUITE: ok\n" + POSSIBLE_BUG)

    assert code == 2, err
    diffs = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("diff",)]
    assert diffs == [("diff", "--name-only", STEP_BASE + "..HEAD")]
    assert ("step-tick.sh" in fake.names(), "add-ledger-step.sh" in fake.names(), fake.launched()) == (
        False, False, [])
    assert "⟦quality-repair⟧" not in (diff.wt / ".tdd" / "issue-12.md").read_text()


def test_4760_an_ordinary_diff_checked_step_whose_leaf_reports_a_possible_bug_still_launches_verdict_diff(diff):
    """SG2's counter-case: the skip is keyed on the step's own ⟦test-quality⟧ mark, so an ordinary step's POSSIBLE-BUG
    line is judged by verify-diff like any other report, and adds no repair step."""
    report = "SUITE: ok\n" + POSSIBLE_BUG
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    second = diff(answers={("wait-leaf.sh", "verdict-diff"): (3, "")}, report=report)
    third = diff(report=report)

    assert (second[0], second[1].splitlines()[-1]) == (3, "waiting on verdict-diff")
    assert second[3].launched() == ["verdict-diff"]
    assert third[0] == 0, third[2]
    for _, _, _, fake in (second, third):
        assert "add-ledger-step.sh" not in fake.names()
        assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]


def test_4760_a_test_quality_step_whose_leaf_reports_neither_a_possible_bug_nor_a_flip_still_launches_verdict_diff(
        diff):
    """SG2's counter-case: without a POSSIBLE-BUG line the test-quality step is judged by verify-diff as before, adds no
    repair step and leaves the run's test-quality record as it was."""
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text("fixes=1\n")
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, answers={("wait-leaf.sh", "verdict-diff"): (3, "")}, report="SUITE: ok\n")

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-diff")
    assert fake.launched() == ["verdict-diff"]
    assert "add-ledger-step.sh" not in fake.names()
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert record.read_text() == "fixes=1\n"


def test_4760_a_quality_repair_step_whose_leaf_reports_a_possible_bug_still_launches_verdict_diff(diff):
    """SG2's counter-case: a ⟦quality-repair⟧ step carries no ⟦test-quality⟧ mark, so its POSSIBLE-BUG line is judged
    by verify-diff like any ordinary diff-checked step's, and the repair adds no further repair step."""
    repair = "fix the split ⟦diff-checked⟧ ⟦quality-repair⟧ ⟦criterion 1⟧"
    report = "SUITE: ok\n" + POSSIBLE_BUG
    diff(step=repair, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    second = diff(step=repair, answers={("wait-leaf.sh", "verdict-diff"): (3, "")}, report=report)
    third = diff(step=repair, report=report)

    assert (second[0], second[1].splitlines()[-1]) == (3, "waiting on verdict-diff")
    assert second[3].launched() == ["verdict-diff"]
    assert third[0] == 0, third[2]
    for _, _, _, fake in (second, third):
        assert "add-ledger-step.sh" not in fake.names()
        assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]


def test_4760_a_test_quality_step_whose_leaf_reports_a_possible_bug_and_no_flip_runs_no_probe_and_ticks(diff):
    """SG2: the strengthened case was reverted, so there is no flip to probe; the step ticks, exit 0."""
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    assert code == 0, err
    assert "mutation-probe.sh" not in fake.names()
    assert "step-tick.sh" in fake.names()


def test_5071_after_a_killed_develop_diff_leaf_that_committed_the_next_call_launches_verdict_diff_not_a_new_leaf(diff):
    """A develop-diff leaf killed after committing a non-ledger edit: the call that sees the kill stops exit 2, and the
    next one judges the commit against the step base instead of building a new prompt and relaunching the leaf."""
    committed = {("git", "diff"): (0, "src/a.py\n")}
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    killed = diff(answers={("wait-leaf.sh", "develop-diff"): (2, ""), **committed})
    assert killed[0] == 2, killed[2]

    moved = {("git", "log"): (0, "d" * 40 + "\n")}
    code, out, err, fake = diff(answers={("wait-leaf.sh", "verdict-diff"): (3, ""), **committed, **moved})

    assert ("build-develop-prompt.sh" in fake.names(), fake.launched()) == (False, ["verdict-diff"])
    verdict = fake.call("detach-leaf.sh")
    assert _short(verdict[1]) == ("supervise.sh", "verdict-diff", "run-verdict.sh", "--step", STEP, "--fast-cmd",
                                  "make unit", "--branch-base", BRANCH_BASE, "diff", ".tdd/issue-12-spec.md",
                                  "cccccccccccccccccccccccccccccccccccccccc")
    assert code == 3, err


@pytest.mark.parametrize("changed", ["", ".tdd/issue-12.md\n"])
def test_5071_after_a_killed_develop_diff_leaf_with_no_non_ledger_commit_the_next_call_relaunches_develop_diff(
        diff, changed):
    """A develop-diff leaf killed with nothing committed since the step base, or only the ledger: the next call builds a
    new prompt and relaunches develop-diff, launching no verdict-diff."""
    since = {("git", "diff"): (0, changed)}
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    killed = diff(answers={("wait-leaf.sh", "develop-diff"): (2, ""), **since})
    assert killed[0] == 2, killed[2]

    code, out, err, fake = diff(answers={("wait-leaf.sh", "develop-diff"): (3, ""), **since})

    assert ("build-develop-prompt.sh" in fake.names(), fake.launched()) == (True, ["develop-diff"])
    assert _short(fake.call("detach-leaf.sh")[1])[:3] == ("supervise.sh", "develop-diff", "run-leaf.sh")
    assert (code, out.splitlines()[-1]) == (3, "waiting on develop-diff"), err


def test_5071_a_killed_develop_diff_leaf_that_committed_with_no_suite_line_still_gets_verdict_diff_on_the_next_call(
        diff):
    """A develop-diff leaf killed after committing a non-ledger edit, its report holding no SUITE: line: the next call
    judges the commit, never stopping at suite-reported.sh exit 2."""
    committed = {("git", "diff"): (0, "src/a.py\n")}
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")}, report="MARKER-5071 killed\n")
    killed = diff(answers={("wait-leaf.sh", "develop-diff"): (2, ""), **committed}, report="MARKER-5071 killed\n")
    assert killed[0] == 2, killed[2]

    code, out, err, fake = diff(answers={("wait-leaf.sh", "verdict-diff"): (3, ""), ("suite-reported.sh", None): (2, ""),
                                         **committed}, report="MARKER-5071 killed\n")

    assert ("build-develop-prompt.sh" in fake.names(), fake.launched()) == (False, ["verdict-diff"])
    assert code == 3, err


def test_5071_on_a_resumed_run_with_no_wait_record_a_committed_diff_checked_step_goes_to_verdict_diff_not_develop_diff(
        diff):
    """A develop-diff leaf launched under one conductor, killed after committing a non-ledger edit, then resumed under
    another conductor with no wait record left: the call judges the commit instead of relaunching the leaf."""
    committed = {("git", "diff"): (0, "src/a.py\n")}
    pid = diff.wt / ".tdd" / "conductor.pid"
    pid.write_text("111\n1000\n")
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    killed = diff(answers={("wait-leaf.sh", "develop-diff"): (2, ""), **committed})
    assert killed[0] == 2, killed[2]
    for record in (diff.wt / ".tdd").glob("issue-12-diff-step*-wait"):
        record.unlink()
    pid.write_text("222\n2000\n")

    code, out, err, fake = diff(answers={("wait-leaf.sh", "develop-diff"): (3, ""),
                                         ("wait-leaf.sh", "verdict-diff"): (3, ""), **committed})

    assert ("build-develop-prompt.sh" in fake.names(), fake.launched()) == (False, ["verdict-diff"])
    assert _short(fake.call("detach-leaf.sh")[1])[-1] == STEP_BASE
    assert code == 3, err


def test_6416_a_resume_over_commits_of_only_the_runs_own_records_launches_develop_diff(diff):
    """A step with no wait record, the only paths committed since the step base the run's added-steps and owed-refactor
    records: no develop-diff has run, so the call launches one and no verdict-diff."""
    records = {("git", "diff"): (0, ".tdd/issue-12-added.md\n.tdd/issue-12-refactor-owed.md\n")}

    code, out, err, fake = diff(answers={("wait-leaf.sh", "develop-diff"): (3, ""), **records})

    assert fake.launched() == ["develop-diff"]
    assert (code, out.splitlines()[-1]) == (3, "waiting on develop-diff"), err


def test_6416_a_resume_over_commits_of_the_runs_records_and_another_path_launches_verdict_diff(diff):
    """A step with no wait record, a path of its own committed since the step base beside the run's added-steps and
    owed-refactor records: that is a killed develop-diff's work, so the call launches verdict-diff and no develop-diff."""
    changed = {("git", "diff"): (0, ".tdd/issue-12-added.md\n.tdd/issue-12-refactor-owed.md\nsrc/a.py\n")}

    code, out, err, fake = diff(answers={("wait-leaf.sh", "verdict-diff"): (3, ""), **changed})

    assert fake.launched() == ["verdict-diff"]
    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-diff"), err


def test_6204_the_owed_refactor_steps_judged_text_goes_to_verdict_diff_and_not_into_its_saved_wait_record(diff):
    candidate = "extract the sum — src/calc.py"
    named = "extract the sum, as Extract Function — src/calc.py"
    step = "apply %s ⟦owed-refactor⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % candidate)
    answers = {("git", "diff"): (0, "src/calc.py\n"), ("refactor-owed.sh", "step"): (0, named + "\n")}
    diff(step=step % candidate, answers={**answers, ("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step % candidate,
                                answers={**answers, ("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-diff"), err
    launch = fake.call("detach-leaf.sh")[1]
    assert launch[launch.index("--step") + 1] == step % named
    record = json.loads((diff.wt / ".tdd" / "issue-12-diff-step-wait").read_text())
    assert record["values"] == {"step_base": STEP_BASE, "leaf": "develop-diff"}


def test_6305_naming_only_keeps_the_delete_only_clause_and_marks_after_the_kept_clauses():
    removal_proof = importlib.import_module("veri.removal_proof")
    tail = "; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    step = ("delete the redundant cases t.py::test_a, covered by kept t.py::test_b: same sum; "
            "t.py::test_c, covered by kept t.py::test_d: same product" + tail)

    assert removal_proof.naming_only(step, ["t.py::test_a"]) == (
        "delete the redundant cases t.py::test_a, covered by kept t.py::test_b: same sum" + tail)


def test_6305_naming_only_separates_two_kept_clauses_with_a_semicolon():
    removal_proof = importlib.import_module("veri.removal_proof")
    tail = "; delete only those cases, no production code ⟦redundant-case⟧"
    step = ("delete the redundant cases t.py::test_a, covered by kept t.py::test_b: same sum; "
            "t.py::test_c, covered by kept t.py::test_d: same product; "
            "t.py::test_e, covered by kept t.py::test_f: same quotient" + tail)

    assert removal_proof.naming_only(step, ["t.py::test_a", "t.py::test_e"]) == (
        "delete the redundant cases t.py::test_a, covered by kept t.py::test_b: same sum; "
        "t.py::test_e, covered by kept t.py::test_f: same quotient" + tail)


def test_a_needs_value_report_stops_it_with_exit_1_naming_the_value_and_launches_no_verifier(diff):
    line = "NEEDS_VALUE: the release date of v2 | the repository does not hold it"
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(report=line + "\n", answers={("suite-reported.sh", None): (2, "")})

    assert (code, out.splitlines()[-1], fake.launched()) == (1, "stopped at develop " + line, [])
    assert "step-tick.sh" not in fake.names()


def test_6735_a_needs_value_report_that_passes_suite_reported_stops_it_with_exit_1_and_launches_no_verifier(diff):
    line = "NEEDS_VALUE: the release date of v2 | the repository does not hold it"
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(report=line + "\n")

    assert (code, out.splitlines()[-1], fake.launched()) == (1, "stopped at develop " + line, []), err
    assert "step-tick.sh" not in fake.names()

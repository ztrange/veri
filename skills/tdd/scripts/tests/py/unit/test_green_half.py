"""In-process cases for veri/green_half.py, the module green-half.sh is a shim over (PRD 027.5, #4027)."""
import importlib
import os

import pytest
from green_half_support import (
    BASE_SHA,
    BRANCH_BASE,
    GREEN_SHA,
    PRE_RUN,
    REPORT,
    STEP,
    Fake,
    _after,
    _short,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


def test_4027_no_argument_prints_the_usage_and_exits_2_with_no_inner_call(green):
    code, out, err, fake = green(argv=())

    assert (code, "green-half.sh <n>" in err, fake.calls) == (2, True, [])
    here = os.path.dirname(importlib.import_module("veri.green_half").__file__)
    assert os.path.exists(os.path.join(here, "..", "green-half.sh"))


@pytest.mark.parametrize("missing, named", [("preflight", ".tdd/issue-12-preflight"), ("ledger", ".tdd/issue-12.md"),
                                            ("spec", ".tdd/issue-12-spec.md")])
def test_4027_a_missing_input_is_exit_2_before_any_inner_call_named_on_stderr(green, missing, named):
    code, out, err, fake = green(missing=(missing,))

    assert (code, fake.calls) == (2, [])
    assert named in err


@pytest.mark.parametrize("given", [{"missing": ("red-half",)}, {"red_step": "zero ⟦criterion 1⟧"}])
def test_a_missing_red_half_record_or_one_naming_another_step_is_exit_1_on_the_seam_line_before_any_call_4342(
        green, given):
    """SC4, replacing #4027's exit 2: a stale or missing record is a designed hand-off, never an exit 2 (S1)."""
    code, out, err, fake = green(**given)

    assert (code, fake.calls) == (1, [])
    assert out.splitlines()[-1] == ("seam=green-half code=1 reason=record next=seam-settle.sh 12 red-half test_path=… "
                                    "target_test=…")


@pytest.mark.parametrize("step", ["port: replaces 'a' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 1⟧",
                                  "fix the CI job ⟦ci-repair⟧ ⟦criterion 1⟧"])
def test_4027_a_replaces_case_or_ci_repair_step_is_exit_2_before_any_inner_call(green, step):
    code, out, err, fake = green(step=step)

    assert (code, fake.calls) == (2, [])


def test_4027_it_builds_the_green_prompt_from_the_red_values_and_launches_develop_green(green):
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert [c[0] for c in fake.calls[:4]] == ["build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh",
                                              "wait-leaf.sh"]
    assert fake.calls[0][1] == ("green", ".tdd/issue-12-spec.md", STEP, "make unit", "tests/test_a.py",
                                "tests/test_a.py::test_one", "make unit")
    assert fake.calls[0][4]["out"] == ".tdd/develop-green.prompt"
    launch = fake.calls[2]
    assert _short(launch[1]) == ("supervise.sh", "develop-green", "run-leaf.sh", ".tdd/develop-green.prompt",
                                 "--permission-mode", "bypassPermissions")
    assert (launch[3]["VERI_TEST_CMD"], launch[3]["VERI_ISSUE"], launch[3]["VERI_STEP"]) == ("make unit", "12", STEP)
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/develop-green.out", ".tdd/develop-green.err")
    assert [c[0] for c in fake.calls[4:8]] == ["step-cost.sh", "step-budget.sh", "extract-result.sh",
                                               "suite-reported.sh"]


@pytest.mark.parametrize("leaf", [1, 2])
def test_4027_a_develop_green_wait_exit_1_or_2_stops_it(green, leaf):
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (leaf, "")})

    assert (code, out.splitlines()[-1]) == (leaf, "stopped at 1 wait-leaf.sh develop-green exit %d" % leaf)


def test_4027_a_cost_over_the_step_budget_stops_it_at_the_cost_check(green):
    code, out, err, fake = green(fake=Fake(cost="13\n"))

    assert (code, out.splitlines()[-1]) == (1, "stopped at cost-check spent 13 over the step budget 12")


def test_4027_suite_reported_exit_2_stops_it_with_no_verifier(green):
    code, out, err, fake = green(answers={("suite-reported.sh", None): (2, "")})

    assert (code, fake.names()[-1], fake.launched()) == (2, "suite-reported.sh", ["develop-green"])
    assert fake.call("suite-reported.sh")[1:] [0] == ("develop-green",)
    assert fake.call("suite-reported.sh")[4]["err"] == ".tdd/suite-reported.err"


@pytest.mark.parametrize("line", ["WRONG_TEST: the test asserts x", "SUPERSEDED: tests/test_b.py::test_b",
                                  "SPLIT: smaller one", "TIDY_FIRST: extract f"])
def test_4027_a_route_line_in_the_report_stops_it_with_exit_1_naming_it_before_any_route_or_suite_check(green, line):
    code, out, err, fake = green(fake=Fake(report=REPORT + line + "\n"))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 1 " + line)
    assert fake.names()[-1] == "extract-result.sh"
    assert "wrong-test-route.sh" not in fake.names()


def test_a_needs_value_report_stops_it_with_exit_1_naming_the_value_and_launches_no_verifier(green):
    line = "NEEDS_VALUE: the release date of v2 | the repository does not hold it"
    code, out, err, fake = green(fake=Fake(report=line + "\n"))

    assert (code, out.splitlines()[-1], fake.names()[-1], fake.launched()) == (
        1, "stopped at 1 " + line, "extract-result.sh", ["develop-green"])


@pytest.mark.parametrize("other", ["WRONG_TEST: the test asserts x", "SUPERSEDED: tests/test_b.py::test_b",
                                   "SPLIT: smaller one", "TIDY_FIRST: extract f"])
def test_6735_a_needs_value_line_wins_over_another_route_line_in_the_same_report(green, other):
    line = "NEEDS_VALUE: the release date of v2 | the repository does not hold it"
    code, out, err, fake = green(fake=Fake(report=REPORT + other + "\n" + line + "\n"))

    assert (code, out.splitlines()[-1], fake.names()[-1], fake.launched()) == (
        1, "stopped at 1 " + line, "extract-result.sh", ["develop-green"])


@pytest.mark.parametrize("verb", ["check", "check-earlier"])
@pytest.mark.parametrize("frozen", [1, 2])
def test_4027_a_frozen_test_check_exit_1_or_2_stops_it_with_no_verifier(green, verb, frozen):
    code, out, err, fake = green(answers={("tests-frozen.sh", verb): (frozen, "")})

    assert (code, fake.names()[-1], fake.launched()) == (frozen, "tests-frozen.sh", ["develop-green"])


def test_4027_it_checks_the_frozen_tests_then_the_earlier_steps_then_launches_verdict_green(green):
    code, out, err, fake = green()

    tail = [c for c in _after(fake, "suite-reported.sh") if c[0] not in PRE_RUN]
    assert [(c[0], c[1]) for c in tail[:2]] == [("tests-frozen.sh", ("check", "--step", STEP)),
                                                ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step",
                                                                     STEP))]
    assert [c[0] for c in tail[2:7]] == ["stop-requested.sh", "detach-leaf.sh", "wait-leaf.sh", "step-cost.sh",
                                         "step-budget.sh"]
    launch = tail[3]
    assert _short(launch[1]) == ("supervise.sh", "verdict-green", "run-verdict.sh", "--step", STEP, "--fast-cmd",
                                 "make unit", "--branch-base", BRANCH_BASE, "green", ".tdd/issue-12-spec.md",
                                 "tests/test_a.py",
                                 "tests/test_a.py::test_one")
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/verify-green.reason", ".tdd/verify-green.err")


@pytest.mark.parametrize("verdict", [1, 2])
def test_4027_a_verdict_of_1_or_2_stops_it_before_any_comment_or_tick(green, verdict):
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (verdict, "")})

    assert (code, out.splitlines()[-1]) == (verdict, "stopped at 2 wait-leaf.sh verdict-green exit %d" % verdict)
    assert not {"comment.sh", "tick-ledger.sh"} & set(fake.names())


def test_4027_with_green_switched_off_it_marks_the_skip_and_takes_the_pass_branch(green):
    (green.wt / ".tdd" / "issue-12-skip-verify").write_text("green\n")
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, ["develop-green"])
    assert fake.call("event.sh")[1] == ("verify-green-skipped", "reason=switched-off")
    assert (green.wt / ".tdd" / "verdict-green.exit").read_text().strip() == "skipped"
    assert [c[0] for c in _after(fake, "event.sh")][:2] == ["comment.sh", "comment.sh"]


def test_4027_on_a_pass_it_comments_checks_graded_units_and_frozen_tests_ticks_commits_pushes_and_asks_for_a_stop(
        green):
    code, out, err, fake = green()

    tail = [(c[0], c[1]) for c in _after(fake, "wait-leaf.sh", "verdict-green") if c[0] not in (
        "step-cost.sh", "step-budget.sh")]
    assert tail == [
        ("comment.sh", ("12", "green")), ("comment.sh", ("12", "verify-green")),
        ("git", ("log", "-1", "--format=%H", "--", ".tdd/issue-12.md")), ("graded-changed.sh", (BASE_SHA,)),
        ("tests-frozen.sh", ("check", "--step", STEP)),
        ("tick-ledger.sh", ("--refactor-pending", ".tdd/issue-12.md", STEP)), ("git", ("add", "-A")),
        ("git", ("commit", "-m", "feat: one thing works (#12)")), ("git", ("rev-parse", "HEAD")),
        ("git", ("rev-parse", "HEAD^{tree}")), ("baseline-full-tier.sh", ("--record-green", "12", "", "make unit", "")),
        ("push-branch.sh", ()), ("git", ("branch", "--show-current")),
        ("gh", ("api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing", "-q", ".[0].html_url // empty")),
        ("pr-body.sh", ("77", ".tdd/green-half-pr-body.md")), ("stop-requested.sh", ())]
    assert (green.wt / ".tdd" / "green-half-pr-body.md").read_text() == (
        "Closes #12 — work in progress: 2 of 3 steps done. The ledger .tdd/issue-12.md is the source of truth.\n")
    expected = ["step=" + STEP, "green_sha=" + GREEN_SHA, "test_path=tests/test_a.py"]
    assert code == 0
    assert (green.wt / ".tdd" / "issue-12-green-half").read_text().splitlines() == expected
    assert out.splitlines()[-len(expected):] == expected
    assert "- [x] %s ⟂ refactor pending" % STEP in (green.wt / ".tdd" / "issue-12.md").read_text()


def test_4027_a_bug_runs_subject_is_fix(green):
    code, out, err, fake = green(spec="# spec\n\n## Bug\n\nit breaks\n")

    assert fake.call("git", "commit")[1] == ("commit", "-m", "fix: one thing works (#12)")


@pytest.mark.parametrize("graded", [1, 2])
def test_4027_a_graded_change_stops_it_with_nothing_ticked(green, graded):
    code, out, err, fake = green(answers={("graded-changed.sh", None): (graded, "")})

    assert (code, fake.names()[-1], "tick-ledger.sh" in fake.names()) == (graded, "graded-changed.sh", False)
    assert out.splitlines()[-1].startswith("stopped at 3 graded-changed.sh")


class _Changed(Fake):
    """tests-frozen.sh check answers 0 the first time and <code> the second."""
    second = 1

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("check",):
            seen = [c for c in self.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("check",)]
            if seen:
                self.calls.append(("tests-frozen.sh", args, kw.get("cwd"), kw.get("env"), kw))
                return self.second, "tests/test_a.py\n", ""
        return super().__call__(name, *args, **kw)


@pytest.mark.parametrize("second", [1, 2, 3])
def test_4027_a_frozen_test_changed_before_the_tick_stops_it_with_nothing_ticked(green, second):
    fake = _Changed()
    fake.second = second
    code, out, err, fake = green(fake=fake)

    assert (code, fake.names()[-1], "tick-ledger.sh" in fake.names()) == (
        1 if second == 3 else second, "tests-frozen.sh", False)


@pytest.mark.parametrize("pushed", [1, 2])
def test_4027_a_push_exit_1_or_2_stops_it_after_the_commit(green, pushed):
    code, out, err, fake = green(answers={("push-branch.sh", None): (pushed, "")})

    assert (code, fake.names()[-1]) == (pushed, "push-branch.sh")
    assert out.splitlines()[-1] == "stopped at 3 push-branch.sh exit %d" % pushed


def test_4027_no_pr_for_the_branch_stops_it_with_exit_2_before_the_pr_body(green):
    code, out, err, fake = green(answers={("gh", None): (0, "")})

    assert (code, fake.names()[-1], out.splitlines()[-1]) == (2, "gh", "stopped at 3 no PR for tdd/12-a-thing")


@pytest.mark.parametrize("code, mode, exit", [(0, "at-ledger\n", 1), (0, "now\n", 1), (2, "", 2)])
def test_4027_a_stop_asked_after_the_push_stops_it_unsettled(green, code, mode, exit):
    class Asked(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "stop-requested.sh" and "push-branch.sh" in self.names():
                self.calls.append(("stop-requested.sh", args, kw.get("cwd"), kw.get("env"), kw))
                return code, mode, ""
            return super().__call__(name, *args, **kw)

    got, out, err, fake = green(fake=Asked())

    assert (got, fake.names()[-1]) == (exit, "stop-requested.sh")
    assert out.splitlines()[-1].startswith("stopped at 3 stop-requested.sh exit %d" % code)
    assert not (green.wt / ".tdd" / "issue-12-green-half").exists()


def test_4027_it_launches_no_leaf_but_through_supervise(green):
    code, out, err, fake = green()

    assert not {"run-leaf.sh", "run-verdict.sh", "claude", "supervise.sh"} & set(fake.names())
    assert fake.launched() == ["develop-green", "verdict-green"]


def test_4027_it_writes_no_bail_and_resets_nothing_on_a_stop(green):
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (1, "")})

    assert not {"classify-bail.sh", "preflight-refused.sh", "event.sh", "wrong-test-route.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "git"]


READ = ("extract-result.sh", "step-cost.sh", "step-budget.sh", "gh", "git")  # stdout read as a figure, report or sha


def test_4027_every_inner_call_prints_its_name_and_exit_then_its_stdout_and_its_stderr(green):
    class Marked(Fake):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) in READ:
                return code, out, err
            return code, "OUT<%d>\n" % len(self.calls) + out, "ERR<%d>\n" % len(self.calls)

    code, out, err, fake = green(fake=Marked())

    lines = out.splitlines()
    assert code == 0
    for i, c in enumerate(fake.calls, 1):
        if c[0] in READ:
            continue
        assert "OUT<%d>" % i in lines and "ERR<%d>" % i in err
        named = lines[lines.index("OUT<%d>" % i) - 1]
        assert named.startswith(c[0]) and named.endswith(" exit %d" % (3 if c[0] == "stop-requested.sh" else 0))


# Inner calls the Green section does not name, each by name with its reason.
NAMED_ELSEWHERE = {
    "step-budget.sh": "RH4: the budget *The step's cost check* weighs step-cost.sh's figure against",
    "extract-result.sh": "FC2: *Launching a leaf* reads a leaf's report only through it",
    "timed-test-run.sh": "#4860: verify-green's fast and changed runs made first, so the verifier reuses their record",
    "affected-suites.sh": "#4860: the test files the changed run made before verify-green covers",
    "copied-code.sh": "PRD 063.1: LEGACY.md names it, a replacement step being its only caller",
}


def test_4027_every_inner_call_in_the_ordered_list_is_a_script_the_green_section_names():
    from pathlib import Path
    green_half = importlib.import_module("veri.green_half")
    skill = (Path(green_half.__file__).resolve().parents[2] / "GREEN.md").read_text()
    section = skill[skill.index("## Green — minimum implementation"):]

    assert [name for name in green_half.CALLS if "$S/" + name not in section and name not in NAMED_ELSEWHERE] == []


def test_4027_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order(green):
    ordered = ["build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh", "wait-leaf.sh", "step-cost.sh",
               "step-budget.sh", "extract-result.sh", "suite-reported.sh", "tests-frozen.sh", "event.sh",
               "timed-test-run.sh", "affected-suites.sh", "comment.sh", "graded-changed.sh", "tick-ledger.sh",
               "baseline-full-tier.sh", "push-branch.sh", "pr-body.sh"]
    code, out, err, fake = green()

    made = [c[0] for c in fake.calls if c[0] not in ("git", "gh")]
    made += [os.path.basename(a) for c in fake.calls if c[0] == "detach-leaf.sh" for a in c[1] if a.endswith(".sh")]
    assert code == 0
    assert set(made) | {"event.sh"} == set(ordered) | {"supervise.sh", "run-leaf.sh", "run-verdict.sh"}
    assert [name for name in sorted(set(made) & set(ordered), key=made.index)] == [
        name for name in ordered if name in made]


def test_4709_a_step_only_quoting_ci_repair_in_its_prose_is_not_refused_as_a_step_its_prose_runs(green):
    code, out, err, fake = green(step="document the `⟦ci-repair⟧` mark in `a.md` ⟦criterion 1⟧",
                                 answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert (code, err, fake.launched()) == (3, "", ["develop-green", "verdict-green"])

"""In-process cases for veri/green_half.py, the module green-half.sh is a shim over (PRD 027.5, #4027)."""
import hashlib
import importlib
import json
import os
import shlex

import pytest

STEP = "one thing works ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n"
RED_HALF = ("step=%s\ntest_path=tests/test_a.py\ntarget_test=tests/test_a.py::test_one\n"
            "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n")
REPORT = "IMPL_PATH: src/a.py\nSUITE: GREEN 3 passed\n"
GREEN_SHA = "d" * 40
BASE_SHA = "b" * 40
PR_URL = "https://github.com/o/r/pull/77"


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout). tick-ledger.sh ticks the ledger file as the real one does."""

    def __init__(self, answers=None, report=REPORT, cost="1.00\n", wt=None):
        self.answers, self.calls, self.report, self.cost, self.wt = dict(answers or {}), [], report, cost, wt

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "extract-result.sh":
            return 0, self.report, ""
        if base == "tick-ledger.sh":
            path = os.path.join(cwd, args[1])
            with open(path) as f:
                text = f.read()
            with open(path, "w") as f:
                f.write(text.replace("- [ ] " + args[2], "- [x] " + args[2] + " ⟂ refactor pending", 1))
            return 0, "", ""
        if base == "git" and args[:1] == ("log",):
            return 0, BASE_SHA + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, GREEN_SHA + "\n", ""
        if base == "git" and args == ("branch", "--show-current"):
            return 0, "tdd/12-a-thing\n", ""
        if base == "gh":
            return 0, PR_URL + "\n", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "step-cost.sh":
            return 0, self.cost, ""
        if base == "step-budget.sh":
            return 0, "12\n120\n", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))

    def launched(self):
        return [c[1][1] for c in self.calls if c[0] == "detach-leaf.sh"]


BRANCH_BASE = "abc1234"  # the run's recorded branch base (#4375)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    """green(answers=None, fake=None, missing=(), step=STEP, red_step=None, spec="# spec\n", argv=None) runs
    green-half for issue 12 from the main tree, the run's worktree at .tdd/wt/12; returns (code, stdout, stderr,
    fake)."""
    fused = importlib.import_module("veri.fused")
    green_half = importlib.import_module("veri.green_half")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(answers=None, fake=None, missing=(), step=STEP, red_step=None, spec="# spec\n", argv=None):
        files = {"branch_base": (wt / ".tdd" / "issue-12-branch-base", BRANCH_BASE + "\n"),
                 "preflight": (wt / ".tdd" / "issue-12-preflight", "worktree=%s\nfast_cmd=make unit\n" % wt),
                 "ledger": (wt / ".tdd" / "issue-12.md", LEDGER % step),
                 "spec": (wt / ".tdd" / "issue-12-spec.md", spec),
                 "red-half": (wt / ".tdd" / "issue-12-red-half", RED_HALF % (red_step or step)),
                 "out": (wt / ".tdd" / "develop-green.out", "{}\n")}
        for key, (path, text) in files.items():
            if key not in missing and not path.exists():
                path.write_text(text)
        fake = fake or Fake(answers)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(green_half, list(argv if argv is not None else ("12",)), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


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


# The verifier's runs green-half.sh makes before launching it (#4860); call-sequence cases skip them.
PRE_RUN = ("timed-test-run.sh", "affected-suites.sh")


def _after(fake, name, first=None):
    at = fake.calls.index(fake.call(name, first))
    return fake.calls[at + 1:]


def _short(args):
    return tuple(os.path.basename(a) if a.endswith(".sh") else a for a in args)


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


def test_5308_a_graded_twin_step_whose_only_changed_unit_is_its_named_one_is_graded_then_ticked(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 1⟧"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, "skills/tdd/JOURNAL.md\n")})

    names = fake.names()
    graded = fake.call("grade-prose.sh") if "grade-prose.sh" in names else None
    assert code == 0
    assert graded is not None
    assert (graded[1][0].endswith("REQUIREMENTS.md"), graded[1][1:]) == (True, ("skills/tdd/JOURNAL.md",))
    assert names.index("graded-changed.sh") < names.index("grade-prose.sh") < names.index("tick-ledger.sh")
    assert "- [x] %s ⟂ refactor pending" % twin in (green.wt / ".tdd" / "issue-12.md").read_text()


def test_5308_a_graded_twin_step_naming_a_heading_unit_with_spaces_whose_only_changed_unit_it_is_is_graded_then_ticked(green):
    unit = "skills/tdd/SKILL.md#Green 3: the tick"
    twin = "pin the tick ⟦graded-twin: %s⟧ ⟦criterion 1⟧" % unit
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, unit + "\n")})

    names = fake.names()
    graded = fake.call("grade-prose.sh") if "grade-prose.sh" in names else None
    assert (code, graded[1][1:] if graded else None) == (0, (unit,))
    assert names.index("graded-changed.sh") < names.index("grade-prose.sh") < names.index("tick-ledger.sh")


def test_5308_a_graded_twin_step_whose_changed_units_include_another_still_stops_at_graded_changed_with_nothing_ticked(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 1⟧"
    printed = "skills/tdd/JOURNAL.md\nskills/tdd/SKILL.md\n"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, printed)})

    names = fake.names()
    assert (code, names[-1], "grade-prose.sh" in names, "tick-ledger.sh" in names) == (1, "graded-changed.sh", False, False)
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


def _pid(green, text):
    (green.wt / ".tdd" / "conductor.pid").write_text(text)


@pytest.mark.parametrize("leaf", ["develop-green", "verdict-green"])
def test_4027_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line(green, leaf):
    code, out, err, fake = green(answers={("wait-leaf.sh", leaf): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on " + leaf)
    assert "tick-ledger.sh" not in fake.names()


@pytest.mark.parametrize("leaf, launched", [("develop-green", ["verdict-green"]), ("verdict-green", [])])
def test_4027_called_again_after_an_exit_3_it_only_waits_again_then_goes_on_once(green, leaf, launched):
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    first = green(answers={("wait-leaf.sh", leaf): (3, "")})[0]
    code, out, err, fake = green()

    assert (first, code) == (3, 0)
    assert fake.calls[0][:2] == ("wait-leaf.sh", (leaf,))
    assert (fake.launched(), "build-develop-prompt.sh" in fake.names()) == (launched, False)
    assert [c[1][1] for c in fake.calls if c[0] == "comment.sh"] == ["green", "verify-green"]
    assert [c[1][0] for c in fake.calls if c[0] == "git" and c[1][0] == "commit"] == ["commit"]
    assert fake.names().count("push-branch.sh") == 1
    assert not (green.wt / ".tdd" / "issue-12-green-half-wait").exists()


def test_4027_the_wait_record_names_the_conductor_by_the_pid_and_start_time_its_pid_file_held(green):
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    green(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    record = json.loads((green.wt / ".tdd" / "issue-12-green-half-wait").read_text())
    assert (record["conductor"], record["at"]) == ({"pid": "111", "started": "Tue Nov 17 07:00:00 2026"},
                                                   "verdict-green")


@pytest.mark.parametrize("second", ["222\nTue Nov 17 07:00:00 2026\n", "111\nTue Nov 17 08:00:00 2026\n", None],
                         ids=["another pid", "another start time", "no pid file"])
def test_4027_called_under_another_conductor_it_discards_the_record_and_starts_from_its_first_call(green, second):
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    green(answers={("wait-leaf.sh", "verdict-green"): (3, "")})
    if second is None:
        (green.wt / ".tdd" / "conductor.pid").unlink()
    else:
        _pid(green, second)
    code, out, err, fake = green()

    assert (code, fake.calls[0][0]) == (0, "build-develop-prompt.sh")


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


def test_after_seam_settle_red_half_green_half_launches_develop_green_with_the_settled_values_4342(green, run_cli):
    """SC7: a Red done by hand hands back through seam-settle.sh, and green-half runs as after a clean red-half.sh."""
    wt = green.wt
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(LEDGER % STEP)
    settled = run_cli(importlib.import_module("veri.seam_settle"),
                      ["12", "red-half", "test_path=checks/hand_check.py", "target_test=hand_case"],
                      cwd=str(wt.parent.parent.parent))
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (3, "")}, missing=("red-half",))

    assert settled[0] == 0
    assert (wt / ".tdd" / "issue-12-red-half").read_text() == (
        "step=%s\ntest_path=checks/hand_check.py\ntarget_test=hand_case\nred_test_id=checks/hand_check.py::hand_case\n"
        "against_unmodified=FAILS\n" % STEP)
    assert code == 3
    assert fake.call("build-develop-prompt.sh")[1] == ("green", ".tdd/issue-12-spec.md", STEP, "make unit",
                                                       "checks/hand_check.py", "hand_case", "make unit")
    assert fake.launched() == ["develop-green", "verdict-green"]


def test_it_compares_its_records_step_with_the_open_one_through_ledger_same_step_4342(green, monkeypatch):
    """SC3: the stage reads a step through ledger.same_step and no rule of its own."""
    asked = []
    monkeypatch.setattr(importlib.import_module("veri.ledger"), "same_step",
                        lambda one, other: asked.append((one, other)) or True)
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (3, "")}, red_step="another step")

    assert (code, fake.launched()) == (3, ["develop-green"])
    assert sorted(asked[0]) == sorted(("another step", STEP))


def test_a_record_step_differing_only_by_marks_is_rewritten_with_the_ledgers_and_the_stage_uses_the_ledgers_4342(green):
    """SC1: the open step comes from the ledger; a stale step in the record is rewritten with it."""
    stale = "one thing works ⟦added⟧ ⟦criterion 3⟧"
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (3, "")}, red_step=stale)

    assert (code, fake.call("build-develop-prompt.sh")[1][2]) == (3, STEP)
    assert (green.wt / ".tdd" / "issue-12-red-half").read_text() == RED_HALF % STEP


def test_each_record_rewrite_writes_one_record_refreshed_event_naming_stage_key_old_and_new_4342(green):
    """SC2, under the VERI_EVENT_STRICT=1 the hermetic fixture sets."""
    stale = "one thing works ⟦added⟧ ⟦criterion 3⟧"
    green(answers={("wait-leaf.sh", "develop-green"): (3, "")}, red_step=stale)

    events = [json.loads(line) for line in (green.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    refreshed = [e for e in events if e["event"] == "record-refreshed"]
    assert [(e["stage"], e["key"], e["old"], e["new"], e["issue"]) for e in refreshed] == [
        ("green-half", "step", stale, STEP, "12")]


@pytest.mark.parametrize("verdict, kept", [(1, True), (2, False)])
def test_a_verdict_reject_keeps_the_stage_wait_record_as_its_rejected_record_and_any_other_code_drops_it_4433(
        green, verdict, kept):
    """PRD 038.9 criterion 5: a REJECT hands the stage's wait values to revise.sh through `<stage>-rejected`."""
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (verdict, "")})

    rejected = green.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    assert (code, (green.wt / ".tdd" / "issue-12-green-half-wait").exists(), rejected.exists()) == (verdict, False, kept)
    if kept:
        record = json.loads(rejected.read_text())
        assert (record["conductor"], record["at"], record["values"], record["step"]) == (
            {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"}, "verdict-green",
            {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}, STEP)


@pytest.mark.parametrize("skipped", [None, "green\n"], ids=["green verified", "green switched off"])
def test_a_replacement_steps_copied_code_exit_1_is_a_reject_with_no_verifier_launched_6325(green, skipped):
    """PRD 063.1: the copied lines are the reason, and the rejected record sends the step to revise.sh."""
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    copied = "src/new.py:3-7\na = 1\nb = 2\nc = 3\nd = 4\ne = 5\n"
    if skipped:
        (green.wt / ".tdd" / "issue-12-skip-verify").write_text(skipped)
    code, out, err, fake = green(step=step, answers={("copied-code.sh", None): (1, copied)})

    assert (code, fake.launched()) == (1, ["develop-green"])
    assert fake.call("copied-code.sh")[1:3] == (("12",), str(green.wt))
    assert fake.names().index("tests-frozen.sh") < fake.names().index("copied-code.sh")
    assert not {*PRE_RUN, "comment.sh", "tick-ledger.sh"} & set(fake.names())
    assert (green.wt / ".tdd" / "verdict-green.exit").read_text().strip() == "1"
    assert copied.strip() in (green.wt / ".tdd" / "verify-green.reason").read_text()
    record = json.loads((green.wt / ".tdd" / "issue-12-green-half-rejected-wait").read_text())
    assert (record["step"], record["at"], record["values"]) == (
        step, "copied-code.sh", {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"})
    assert "copied-code.sh" in importlib.import_module("veri.green_half").CALLS


def test_a_replacement_steps_copied_code_exit_3_goes_on_to_launch_verify_green_6325(green):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=step, answers={("copied-code.sh", None): (3, ""),
                                                     ("wait-leaf.sh", "verdict-green"): (3, "")})

    assert (code, fake.launched()) == (3, ["develop-green", "verdict-green"])
    assert "copied-code.sh" in fake.names()


def test_a_replacement_steps_copied_code_exit_2_stops_at_2_with_no_verifier_and_no_rejected_record_6325(green):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=step, answers={("copied-code.sh", None): (2, "")})

    assert (code, fake.launched()) == (2, ["develop-green"])
    last = out.splitlines()[-1]
    assert last.startswith("stopped at ") and last.endswith(" copied-code.sh 12 exit 2"), last
    assert not (green.wt / ".tdd" / "issue-12-green-half-rejected-wait").exists()


@pytest.mark.parametrize("at", ["verdict-green", "skipped"])
def test_re_entered_after_a_revised_pass_it_finishes_once_without_a_second_verify_comment_4433(green, at):
    """PRD 038.9 RVS5: revise.sh posted verify-revised before re-saving the wait (`revised`)."""
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one", "revised": True}
    if at == "skipped":
        values["posted"] = True
    (green.wt / ".tdd" / "issue-12-green-half-wait").write_text(json.dumps({"conductor": None, "at": at,
                                                                             "values": values}))
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, [])
    assert [c[1][1] for c in fake.calls if c[0] == "comment.sh"] == ["green"]
    assert [c[1][0] for c in fake.calls if c[0] == "git" and c[1][0] == "commit"] == ["commit"]


def test_4499_check_earlier_excepts_each_case_this_steps_reroutes_named_once_past_an_unreadable_line_and_not_another_steps(green):
    mine, other = "tests/test_b.py::test_mine", "tests/test_c.py::test_other"
    lines = [{"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": mine},
             {"event": "reroute", "actor": "conductor", "step": "another step ⟦criterion 2⟧", "kind": "red",
              "case": other},
             {"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": mine}]
    journal = "\n".join([json.dumps(lines[0]), "{not json", json.dumps(lines[1]), json.dumps(lines[2])]) + "\n"
    (green.wt / ".tdd" / "events.jsonl").write_text(journal)

    code, out, err, fake = green()

    tail = _after(fake, "suite-reported.sh")
    assert tail[1][:2] == ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step", STEP, "--except", mine))
    assert "verdict-green" in fake.launched()


def test_4499_a_reroute_naming_two_cases_excepts_each_on_its_own_once_in_order(green):
    first, second = "tests/test_b.py::test_one", "tests/test_b.py::test_two"
    lines = [{"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": first + " " + second},
             {"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": second}]
    (green.wt / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))

    code, out, err, fake = green()

    tail = _after(fake, "suite-reported.sh")
    assert tail[1][:2] == ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step", STEP,
                                               "--except", first, "--except", second))
    assert "verdict-green" in fake.launched()


def test_5630_a_reroute_naming_two_ids_with_spaces_excepts_each_whole_id_once(green):
    first, second = "tests/a.test.js::an answer here", "tests/a.test.js::another title"
    case = shlex.quote(first) + " " + shlex.quote(second)
    event = {"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": case}
    (green.wt / ".tdd" / "events.jsonl").write_text(json.dumps(event) + "\n")

    code, out, err, fake = green()

    tail = _after(fake, "suite-reported.sh")
    assert tail[1][:2] == ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step", STEP,
                                               "--except", first, "--except", second))


def test_4479_a_green_half_wait_record_naming_another_step_is_ignored_and_the_open_step_launches_develop_green(green):
    values = {"test_path": "tests/test_old.py", "target_test": "tests/test_old.py::test_a"}
    (green.wt / ".tdd" / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-green", "values": values, "step": "step A ⟦criterion 1⟧"}))
    (green.wt / ".tdd" / "verdict-green.exit").write_text("0\n")
    code, out, err, fake = green()

    assert fake.launched() == ["develop-green", "verdict-green"]


def test_4479_a_green_half_wait_record_naming_the_open_step_still_resumes_at_its_verdict_and_launches_nothing(green):
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}
    (green.wt / ".tdd" / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-green", "values": values, "step": STEP}))
    (green.wt / ".tdd" / "verdict-green.exit").write_text("0\n")
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, [])
    assert [c[1][0] for c in fake.calls if c[0] == "git" and c[1][0] == "commit"] == ["commit"]


def test_4479_the_wait_record_a_revised_green_pass_re_saves_is_not_loaded_once_a_later_step_is_open_and_it_launches_develop_green(
        green, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    revise = importlib.import_module("veri.revise")
    tdd = green.wt / ".tdd"
    step_a, step_b = STEP, "two things work ⟦criterion 2⟧"
    for name, text in {"issue-12-branch-base": BRANCH_BASE + "\n", "issue-12-spec.md": "# spec\n",
                       "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % green.wt,
                       "issue-12.md": LEDGER % step_a, "issue-12-red-half": RED_HALF % step_a,
                       "verify-green.reason": "VERDICT: REJECT\nhardcoded\n", "revise-green-1.out": "report\n",
                       "verdict-green.exit": "0\n"}.items():
        (tdd / name).write_text(text)
    (tdd / "issue-12-green-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-green", "step": step_a,
         "values": {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}}))
    monkeypatch.setattr(fused, "run_script", Fake(wt=green.wt))
    assert run_cli(revise, ["12", "green"], cwd=str(tmp_path))[0] == 0
    (tdd / "issue-12.md").write_text(LEDGER.replace("- [ ] %s\n- [ ] two ⟦criterion 2⟧", "- [x] %s\n- [ ] " + step_b)
                                     % (step_a, ))
    (tdd / "issue-12-red-half").write_text(RED_HALF % step_b)
    code, out, err, fake = green(step=step_b)

    assert fake.launched()[:1] == ["develop-green"]


def _wait_record_then_red_setup(tdd, step):
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}
    record = tdd / "issue-12-green-half-wait"
    record.write_text(json.dumps({"conductor": None, "at": "verdict-green", "values": values, "step": STEP}))
    (tdd / "verdict-green.exit").write_text("0\n")
    (tdd / "develop-green.exit").write_text("0\n")
    os.utime(record, (1796000000, 1796000000))
    (tdd / "events.jsonl").write_text(json.dumps(
        {"ts": 1796000100, "issue": "12", "step": step, "event": "red-setup", "count": "1", "what": ""}) + "\n")


def test_4966_a_red_redone_after_a_green_half_wait_record_launches_develop_green_and_ticks_nothing(green):
    tdd = green.wt / ".tdd"
    _wait_record_then_red_setup(tdd, STEP)
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (3, "")})

    assert (fake.launched(), code) == (["develop-green"], 3)
    assert "tick-ledger.sh" not in fake.names()
    assert "- [ ] " + STEP in (tdd / "issue-12.md").read_text()


def test_4966_a_red_setup_of_another_step_after_the_wait_record_keeps_it_and_resumes_at_verdict_green(green):
    tdd = green.wt / ".tdd"
    _wait_record_then_red_setup(tdd, "zero ⟦criterion 1⟧")
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, [])
    assert "- [x] " + STEP + " ⟂ refactor pending" in (tdd / "issue-12.md").read_text()


def test_4709_a_step_only_quoting_ci_repair_in_its_prose_is_not_refused_as_a_step_its_prose_runs(green):
    code, out, err, fake = green(step="document the `⟦ci-repair⟧` mark in `a.md` ⟦criterion 1⟧",
                                 answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert (code, err, fake.launched()) == (3, "", ["develop-green", "verdict-green"])


def _main_tree(tmp_path):
    """Make <tmp_path> the main working tree, holding the run's branch-base record as the conductor's does."""
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BRANCH_BASE + "\n")


def _deferred(fake):
    """The calls green-half made after the push: what it read and wrote of the PR body while GitHub was down."""
    return [(c[0], c[1], (c[3] or {}).get("VERI_STEP")) for c in _after(fake, "push-branch.sh")]


def test_4803_with_the_outage_file_it_skips_the_pr_read_and_the_body_marks_it_deferred_and_exits_0(
        green, tmp_path):
    _main_tree(tmp_path)
    (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err, fake = green()

    assert code == 0, err
    assert _deferred(fake) == [("event.sh", ("pr-body-deferred",), STEP), ("stop-requested.sh", (), None)]


def test_4803_a_failed_pr_read_during_an_incident_begun_after_the_up_front_check_marks_the_body_deferred_and_exits_0(
        green, tmp_path, monkeypatch):
    _main_tree(tmp_path)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", iter([False, True]).__next__)

    code, out, err, fake = green(answers={("gh", None): (2, "")})

    assert code == 0, err
    assert [c[:2] for c in _deferred(fake)][-3:] == [
        ("gh", ("api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing", "-q", ".[0].html_url // empty")),
        ("event.sh", ("pr-body-deferred",)), ("stop-requested.sh", ())]


def test_4803_a_failed_pr_read_with_no_incident_still_stops_it_with_exit_2(green, tmp_path, monkeypatch):
    _main_tree(tmp_path)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)

    code, out, err, fake = green(answers={("gh", None): (2, "")})

    assert (code, fake.names()[-1]) == (2, "gh")
    assert "pr-body-deferred" not in [a for c in fake.calls for a in c[1]]


def test_4803_a_pr_read_refused_with_exit_1_during_an_incident_begun_after_the_up_front_check_still_stops_it(
        green, tmp_path, monkeypatch):
    _main_tree(tmp_path)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", iter([False, True]).__next__)

    code, out, err, fake = green(answers={("gh", None): (1, "")})

    assert (code, fake.names()[-1]) == (1, "gh")
    assert "pr-body-deferred" not in [a for c in fake.calls for a in c[1]]


def test_4803_during_an_incident_with_no_outage_file_it_attempts_no_pr_read_and_marks_the_body_deferred(
        green, tmp_path, monkeypatch):
    _main_tree(tmp_path)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: True)

    code, out, err, fake = green()

    assert code == 0, err
    assert _deferred(fake) == [("event.sh", ("pr-body-deferred",), STEP), ("stop-requested.sh", (), None)]


class Writes(Fake):
    """A Fake that writes a call's answer to its `out` file under its cwd, as a real redirection would."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        code, out, err = super().__call__(name, *args, cwd=cwd, env=env, **kw)
        if kw.get("out") and os.path.basename(name) in PRE_RUN:
            with open(os.path.join(cwd, kw["out"]), "w") as f:
                f.write(out)
            return code, "", err
        return code, out, err


def _pre_runs(fake):
    """The (args, cwd, out) of each timed-test-run.sh call made before verdict-green's launch."""
    at = fake.launched().index("verdict-green")
    launch = [c for c in fake.calls if c[0] == "detach-leaf.sh"][at]
    return [(c[1], c[2], c[4]["out"]) for c in fake.calls[:fake.calls.index(launch)] if c[0] == "timed-test-run.sh"]


def _lines(monkeypatch, lines):
    run_line = importlib.import_module("veri.run_line")

    def answer(root=".", branch_base=""):
        if isinstance(lines, Exception):
            raise lines
        return lines
    monkeypatch.setattr(run_line, "run_lines", answer)


VERDICT_LAUNCH = ("supervise.sh", "verdict-green", "run-verdict.sh", "--step", STEP, "--fast-cmd", "make unit",
                  "--branch-base", BRANCH_BASE, "green", ".tdd/issue-12-spec.md", "tests/test_a.py",
                  "tests/test_a.py::test_one")


def _verdict_launch(fake):
    return _short([c for c in fake.calls if c[0] == "detach-leaf.sh"][fake.launched().index("verdict-green")][1])


def test_4860_before_verify_green_it_runs_the_fast_tier_on_the_worktree_through_timed_test_run(green, monkeypatch):
    _lines(monkeypatch, run_line_own())
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (3, "")}))

    assert code == 0, out
    assert _pre_runs(fake)[0] == (("fast", "", "make", "unit"), str(green.wt), ".tdd/green-pre-run-fast.out")
    assert fake.call("timed-test-run.sh")[3]["VERI_ISSUE"] == "12"


def run_line_own():
    return importlib.import_module("veri.run_line").OWN


@pytest.mark.parametrize("lines, command", [
    (None, ["make", "test", "TESTS=tests/a.py tests/b c.py"]),
    ((b"pytest -q --x <those paths>", b"single"), ["pytest", "-q", "--x", "tests/a.py", "tests/b c.py"]),
    ((b"sh -c 'for f; do t \"$f\"; done' sh <those paths>", b"single"),
     ["sh", "-c", 'for f; do t "$f"; done', "sh", "tests/a.py", "tests/b c.py"])])
def test_4860_after_the_fast_run_it_runs_the_changed_tier_over_what_affected_suites_head_prints_with_the_leafs_command(
        green, monkeypatch, lines, command):
    _lines(monkeypatch, lines or run_line_own())
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\ntests/b c.py\n")}))

    assert code == 0, out
    assert fake.call("affected-suites.sh")[1:3] == (("HEAD",), str(green.wt))
    assert _pre_runs(fake)[1] == (("changed", "tests/a.py tests/b c.py", *command), str(green.wt),
                                  ".tdd/green-pre-run-changed.out")
    names = [c[0] for c in fake.calls]
    assert names.index("timed-test-run.sh") < names.index("affected-suites.sh")
    assert _verdict_launch(fake) == VERDICT_LAUNCH


@pytest.mark.parametrize("affected", [(3, ""), (2, "tests/a.py\n"), (1, "tests/a.py\n"), (127, ""),
                                      (-9, "tests/a.py\n"), OSError("cannot start")])
def test_4860_an_affected_suites_exit_other_than_0_makes_no_changed_run_and_verify_green_launches_unchanged(
        green, monkeypatch, affected):
    _lines(monkeypatch, run_line_own())
    fake = (Unstartable() if isinstance(affected, Exception)
            else Writes({("affected-suites.sh", None): affected}))
    code, out, err, fake = green(fake=fake)

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast"]
    assert _verdict_launch(fake) == VERDICT_LAUNCH


class Unstartable(Writes):
    """affected-suites.sh cannot start: its run raises OSError, as subprocess.run does for a missing file."""

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            self.calls.append(("affected-suites.sh", args, kw.get("cwd"), kw.get("env"), kw))
            raise OSError("cannot start")
        return super().__call__(name, *args, **kw)


@pytest.mark.parametrize("lines", ["undeclared", "unresolved"])
def test_4860_a_project_with_no_test_command_or_an_unresolved_base_makes_no_changed_run(green, monkeypatch, lines):
    run_line = importlib.import_module("veri.run_line")
    _lines(monkeypatch, (run_line.UNDECLARED, run_line.UNDECLARED) if lines == "undeclared"
           else run_line.BaseUnresolved(BRANCH_BASE))
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast"]
    assert _verdict_launch(fake) == VERDICT_LAUNCH


@pytest.mark.parametrize("status", [1, 2, 127, -9])
def test_4860_a_non_zero_pre_run_does_not_stop_the_half_and_verify_green_launches_unchanged(green, monkeypatch,
                                                                                           status):
    _lines(monkeypatch, run_line_own())
    code, out, err, fake = green(fake=Writes({("timed-test-run.sh", None): (status, "red\n"),
                                              ("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast", "changed"]
    assert _verdict_launch(fake) == VERDICT_LAUNCH


def test_5083_pre_run_hands_a_chained_fast_line_to_timed_test_run_as_sh_c(green, monkeypatch):
    chained = "npm run lint && npm run typecheck && npm test"
    (green.wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (green.wt, chained))
    _lines(monkeypatch, run_line_own())
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (3, "")}))

    assert code == 0, out
    assert _pre_runs(fake)[0] == (("fast", "", "sh", "-c", chained), str(green.wt), ".tdd/green-pre-run-fast.out")


def test_5083_changed_command_hands_a_chained_fast_fallback_line_to_timed_test_run_as_sh_c(green, monkeypatch):
    chained = b"npm run lint && npm run typecheck && npm test"
    _lines(monkeypatch, (chained, chained))
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert _pre_runs(fake)[1] == (("changed", "tests/a.py", "sh", "-c", chained.decode()), str(green.wt),
                                  ".tdd/green-pre-run-changed.out")


def test_5083_run_line_argv_hands_a_line_chained_with_or_or_semicolon_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert [run_line.argv(line) for line in ("npm run lint || true", "make lint ; make unit")] == [
        ["sh", "-c", "npm run lint || true"], ["sh", "-c", "make lint ; make unit"]]


def test_5083_run_line_argv_hands_a_line_piped_backgrounded_or_ending_a_case_branch_to_sh_c():
    run_line = importlib.import_module("veri.run_line")
    lines = ("npm test | tee out", "make lint & make unit", 'case "$CI" in "") make unit ;; esac')

    assert [run_line.argv(line) for line in lines] == [["sh", "-c", line] for line in lines]


class Trees:
    """git at the process boundary: a tree is the worktree's files outside .git and .tdd, named by their content."""

    def __init__(self, top):
        self.top, self.held, self.fake = top, {}, None

    def __call__(self, line, **kwargs):
        args = self.fake.argvs[-1][1:]
        if args[0] == "rev-parse":
            return 0, ".git/index\n", ""
        if args[0] == "add":
            return 0, "", ""
        if args[0] == "write-tree":
            files = {str(p.relative_to(self.top)): p.read_text() for p in self.top.rglob("*")
                     if p.is_file() and p.relative_to(self.top).parts[0] not in (".git", ".tdd")}
            sha = hashlib.sha1(json.dumps(files, sort_keys=True).encode()).hexdigest()
            self.held[sha] = files
            return 0, sha + "\n", ""
        before, after = (self.held[sha] for sha in args[-2:])
        changes = ["%s\t%s" % ("A" if p not in before else "D" if p not in after else "M", p)
                   for p in sorted({*before, *after}) if before.get(p) != after.get(p)]
        return 0, "\n".join(changes), ""


def test_5135_after_pre_run_whose_runs_each_create_a_file_the_verifiers_fast_and_changed_calls_reuse_and_start_nothing(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    monkeypatch.chdir(tmp_path)
    paths, started = ["tests/a.py"], []

    def command(line, **kwargs):
        started.append(line)
        (tmp_path / ("report-of-%s" % line.split()[0])).write_text("report\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": command, "sh -c": command})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert len(started) == 2, started
    changed = run_line.run_lines(str(tmp_path), "")[0].decode().replace("<those paths>", " ".join(paths))
    capfd.readouterr()
    answers = {}

    for tier, suites, line in (("fast", "", "make unit"), ("changed", " ".join(paths), changed)):
        before = len(started)
        timed_test_run.main([tier, suites, *run_line.argv(line)])
        answers[tier] = ("reused the green run recorded for tree" in capfd.readouterr().out, started[before:])

    assert answers == {"fast": (True, []), "changed": (True, [])}


def test_5135_after_pre_run_whose_changed_run_edits_a_tracked_file_the_later_fast_call_reruns(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    (tmp_path / "tracked").write_text("t\n")
    monkeypatch.chdir(tmp_path)
    record = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    paths, started, recorded = ["tests/a.py"], [], []

    def fast(line, **kwargs):
        started.append("fast")
        return 0, "", ""

    def changed(line, **kwargs):
        started.append("changed")
        recorded.append(record.exists())
        (tmp_path / "tracked").write_text("edited\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": fast, "sh -c": changed})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert (started, recorded) == (["fast", "changed"], [True])
    capfd.readouterr()

    timed_test_run.main(["fast", "", *run_line.argv("make unit")])

    reused = "reused the green run recorded for tree" in capfd.readouterr().out
    assert (reused, started[2:]) == (False, ["fast"])


def test_5135_after_pre_run_with_a_tracked_edit_before_a_changed_run_that_creates_a_file_the_later_fast_call_reruns(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    (tmp_path / "tracked").write_text("t\n")
    monkeypatch.chdir(tmp_path)
    record = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    paths, started, recorded = ["tests/a.py"], [], []

    def fast(line, **kwargs):
        started.append("fast")
        return 0, "", ""

    def changed(line, **kwargs):
        started.append("changed")
        (tmp_path / "report-of-changed").write_text("report\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": fast, "sh -c": changed})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            recorded.append(record.exists())
            (tmp_path / "tracked").write_text("edited\n")
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert (started, recorded) == (["fast", "changed"], [True])
    capfd.readouterr()

    timed_test_run.main(["fast", "", *run_line.argv("make unit")])

    reused = "reused the green run recorded for tree" in capfd.readouterr().out
    assert (reused, started[2:]) == (False, ["fast"])


def test_5135_after_pre_run_with_a_stray_file_before_a_changed_run_that_creates_a_file_the_later_fast_call_reruns(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    monkeypatch.chdir(tmp_path)
    record = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    paths, started, recorded = ["tests/a.py"], [], []

    def fast(line, **kwargs):
        started.append("fast")
        return 0, "", ""

    def changed(line, **kwargs):
        started.append("changed")
        (tmp_path / "report-of-changed").write_text("report\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": fast, "sh -c": changed})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            recorded.append(record.exists())
            (tmp_path / "stray").write_text("neither run made this\n")
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert (started, recorded) == (["fast", "changed"], [True])
    capfd.readouterr()

    timed_test_run.main(["fast", "", *run_line.argv("make unit")])

    reused = "reused the green run recorded for tree" in capfd.readouterr().out
    assert (reused, started[2:]) == (False, ["fast"])


def test_5308_a_graded_twin_step_whose_graded_changed_exits_0_is_not_graded_and_ticks_and_commits_as_any_step(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=twin)

    names = fake.names()
    assert code == 0
    assert "grade-prose.sh" not in names
    assert names.index("graded-changed.sh") < names.index("tick-ledger.sh")
    assert fake.call("git", "commit")[1] == ("commit", "-m", "feat: pin the bail cause (#12)")
    assert "- [x] %s ⟂ refactor pending" % twin in (green.wt / ".tdd" / "issue-12.md").read_text()


def test_5308_a_graded_twin_step_whose_grade_prose_exits_2_stops_with_nothing_ticked_or_committed(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, "skills/tdd/JOURNAL.md\n"),
                                                     ("grade-prose.sh", None): (2, "")})

    names = fake.names()
    assert (code, names[-1], "tick-ledger.sh" in names, "commit" in [c[1][0] for c in fake.calls if c[0] == "git"]) == (
        2, "grade-prose.sh", False, False)
    assert out.splitlines()[-1].startswith("stopped at 3 grade-prose.sh")
    assert out.splitlines()[-1].endswith("exit 2")


def test_5308_a_graded_twin_step_whose_grade_prose_rejects_ticks_nothing_and_leaves_a_verify_green_reject(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, "skills/tdd/JOURNAL.md\n"),
                                                     ("grade-prose.sh", None): (1, "VERDICT: REJECT\nrow VL1 unmet\n")})

    names = fake.names()
    tdd = green.wt / ".tdd"
    exit_file = tdd / "verdict-green.exit"
    reason_file = tdd / "verify-green.reason"
    assert (code, "tick-ledger.sh" in names, "commit" in [c[1][0] for c in fake.calls if c[0] == "git"]) == (
        1, False, False)
    assert (exit_file.read_text().strip() if exit_file.exists() else None) == "1"
    assert "row VL1 unmet" in (reason_file.read_text() if reason_file.exists() else "")


def test_5586_a_verify_green_pass_records_the_judged_tree_green_so_baseline_full_tier_prints_skip(
        green, run_cli, tmp_path):
    """A PASS records its tree under the key a green baseline uses; --green then prints skip for that tree."""
    baseline = importlib.import_module("veri.baseline_full_tier")
    tree = "e" * 40

    class Recording(Fake):
        def __call__(self, name, *args, cwd=None, **kw):
            if os.path.basename(name) == "baseline-full-tier.sh":
                self.calls.append(("baseline-full-tier.sh", args, cwd, None, kw))
                code, out, err = run_cli(baseline, list(args), cwd=str(tmp_path))
                return code, out, err
            if os.path.basename(name) == "git" and args and args[-1].endswith("^{tree}"):
                return 0, tree + "\n", ""
            return super().__call__(name, *args, cwd=cwd, **kw)

    (green.wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make test\n" % green.wt)
    code, _, _, _ = green(fake=Recording())
    assert code == 0

    asked, printed, _ = run_cli(baseline, ["--green", "12", tree, "make unit", "make test"], cwd=str(tmp_path))
    assert (asked, printed.strip()) == (0, "skip")


def test_5586_a_verify_green_reject_records_no_green_tree_so_baseline_full_tier_still_prints_run(
        green, run_cli, tmp_path):
    """A REJECT writes no record for the tree it judged; --green still prints run for it."""
    baseline = importlib.import_module("veri.baseline_full_tier")
    tree = "e" * 40

    class Recording(Fake):
        def __call__(self, name, *args, cwd=None, **kw):
            if os.path.basename(name) == "baseline-full-tier.sh":
                self.calls.append(("baseline-full-tier.sh", args, cwd, None, kw))
                code, out, err = run_cli(baseline, list(args), cwd=str(tmp_path))
                return code, out, err
            if os.path.basename(name) == "git" and args and args[-1].endswith("^{tree}"):
                return 0, tree + "\n", ""
            return super().__call__(name, *args, cwd=cwd, **kw)

    (green.wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make test\n" % green.wt)
    code, _, _, _ = green(fake=Recording(answers={("wait-leaf.sh", "verdict-green"): (1, "")}))
    assert code == 1

    asked, printed, _ = run_cli(baseline, ["--green", "12", tree, "make unit", "make test"], cwd=str(tmp_path))
    assert (asked, printed.strip()) == (0, "run")


@pytest.mark.parametrize("fast, changed, affected", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 3)],
                         ids=["both-green", "fast-red", "changed-red", "no-changed-run"])
def test_what_the_pre_runs_created_or_rewrote_is_uid_and_gid_1000_when_verify_green_launches_issue_6158(
        green, monkeypatch, fast, changed, affected):
    _lines(monkeypatch, run_line_own())
    rewritten = green.wt / "dist" / "rewritten"
    rewritten.parent.mkdir()
    rewritten.write_text("before\n")
    owners, at_launch, made = {}, {}, []

    class Builds(Writes):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            answer = super().__call__(name, *args, cwd=cwd, env=env, **kw)
            base = os.path.basename(name)
            if base == "timed-test-run.sh":
                top = green.wt / ("build-" + args[0])
                (top / "nested").mkdir(parents=True)
                (top / "nested" / "file").write_text("built\n")
                rewritten.write_text("by the %s run\n" % args[0])
                made.extend([top, top / "nested", top / "nested" / "file"])
                return {"fast": fast, "changed": changed}[args[0]], answer[1], answer[2]
            if base == "detach-leaf.sh" and args[1] == "verdict-green":
                at_launch.update(owners)
            return answer

    def record_owner(path, uid, gid, **kwargs):
        owners[os.path.abspath(path)] = (uid, gid)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, out, err, fake = green(fake=Builds({("affected-suites.sh", None): (affected, "tests/a.py\n")}))

    assert (code, len(made)) == (0, 3 if affected else 6), out
    expected = {str(p.relative_to(green.wt)): (1000, 1000) for p in [*made, rewritten]}
    assert {name: at_launch.get(str(green.wt / name)) for name in expected} == expected


@pytest.mark.parametrize("euid, remote", [(1000, "true"), (0, None)], ids=["not-root-remote", "root-not-remote"])
def test_outside_a_cloud_root_run_green_half_changes_no_ownership_issue_6158(green, monkeypatch, euid, remote):
    _lines(monkeypatch, run_line_own())
    chowned = []
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda path, uid, gid, **kwargs: chowned.append((path, uid, gid)))
    if remote is None:
        monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)

    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast", "changed"]
    assert chowned == []


def _run_ahead(monkeypatch, tmp_path, fake, branch_base=BRANCH_BASE):
    """run_ahead called directly, the worktree <tmp_path> and `make unit` the settled fast tier."""
    fused, fused_step, green_half = (importlib.import_module("veri." + name)
                                     for name in ("fused", "fused_step", "green_half"))
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(fused, "run_script", fake)
    ctx = fused_step.StepRun("12", str(tmp_path), STEP, {})
    green_half.run_ahead(ctx, {"fast_cmd": "make unit"}, branch_base)


def test_6204_run_ahead_makes_the_fast_then_the_changed_run_for_the_ctx_step_with_the_settled_fast_cmd(
        monkeypatch, tmp_path):
    run_line = importlib.import_module("veri.run_line")
    for name in ("VERI_ISSUE", "VERI_STEP", "VERI_TEST_CMD"):
        monkeypatch.delenv(name, raising=False)
    bases = []

    def lines(root=".", branch_base=""):
        bases.append((root, branch_base))
        return run_line.OWN
    monkeypatch.setattr(run_line, "run_lines", lines)
    fake = Writes({("affected-suites.sh", None): (0, "tests/a.py\ntests/b.py\n")})

    _run_ahead(monkeypatch, tmp_path, fake)

    assert [(c[0], c[1], c[2], c[4]["out"]) for c in fake.calls] == [
        ("timed-test-run.sh", ("fast", "", "make", "unit"), str(tmp_path), ".tdd/green-pre-run-fast.out"),
        ("affected-suites.sh", ("HEAD",), str(tmp_path), ".tdd/green-pre-run-affected.out"),
        ("timed-test-run.sh", ("changed", "tests/a.py tests/b.py", "make", "test", "TESTS=tests/a.py tests/b.py"),
         str(tmp_path), ".tdd/green-pre-run-changed.out")]
    assert [(c[3].get("VERI_ISSUE"), c[3].get("VERI_STEP"), c[3].get("VERI_TEST_CMD")) for c in fake.calls] == [
        ("12", STEP, "make unit")] * 3
    assert bases == [(str(tmp_path), BRANCH_BASE)]


def test_6204_run_ahead_returns_after_red_runs_and_then_hands_the_ctx_worktree_to_the_leaf_user(
        monkeypatch, tmp_path):
    _lines(monkeypatch, run_line_own())
    fake = Writes({("timed-test-run.sh", None): (1, "red\n"), ("affected-suites.sh", None): (0, "tests/a.py\n")})
    handed = []
    monkeypatch.setattr(importlib.import_module("veri.pinned_scripts"), "hand_to_leaf_user",
                        lambda wt: handed.append((wt, [c[0] for c in fake.calls])))

    _run_ahead(monkeypatch, tmp_path, fake)

    assert handed == [(str(tmp_path), ["timed-test-run.sh", "affected-suites.sh", "timed-test-run.sh"])]


def test_6204_launch_verdict_makes_the_changed_run_with_the_command_declared_at_the_resolved_branch_base(
        green, monkeypatch):
    def lines(root=".", branch_base=""):
        return (b"at-base <those paths>" if branch_base == BRANCH_BASE else b"not-at-base <those paths>"), b"single"
    monkeypatch.setattr(importlib.import_module("veri.run_line"), "run_lines", lines)

    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert _pre_runs(fake)[1][0] == ("changed", "tests/a.py", "at-base", "tests/a.py")

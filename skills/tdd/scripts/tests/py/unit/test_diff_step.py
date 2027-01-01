"""In-process cases for veri/diff_step.py, the module diff-step.sh is a shim over (PRD 038.3, #4435)."""
import importlib
import json
import os

import pytest

STEP = "the prompt says so ⟦diff-checked⟧ ⟦criterion 1⟧"
QUALITY = "a weak test is strengthened ⟦test-quality⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
LINT = "lint passes ⟦lint-repair⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n"
STEP_BASE = "c" * 40
BRANCH_BASE = "abc1234"
FLIP = "FLIP: tests/test_a.py 'assert x == 1→assert x == 2'\n"


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout); extract-result.sh answers <report>."""

    def __init__(self, answers=None, report="SUITE: make unit 1 passed\n"):
        self.answers, self.calls, self.report, self.paths = dict(answers or {}), [], report, []

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        self.paths.append(name)
        for (script, first), (code, out, *err) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, "".join(err)
        if base == "git" and args[:2] == ("log", "-1"):
            return 0, STEP_BASE + "\n", ""
        if base == "extract-result.sh":
            return 0, self.report, ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "diff-leaf-deviation.sh":
            return 3, "", ""
        if base == "detect-test-command.sh":
            return 0, "make test TESTS=\"$1\"\n", ""
        if base == "step-tick.sh":
            return 0, "tick-ledger.sh .tdd/issue-12.md exit 0\nnext=cycle\n", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))

    def launched(self):
        return [c[1][1] for c in self.calls if c[0] == "detach-leaf.sh"]


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    """diff(answers=None, fake=None, step=STEP, skip=None, argv=("12",)) runs diff-step for issue 12 from the main tree,
    the run's worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    module = importlib.import_module("veri.diff_step")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / "tests").mkdir()
    (wt / "tests" / "test_a.py").write_text("assert x == 1\n")
    (wt / "app.py").write_text("a\n")

    def go(answers=None, fake=None, step=STEP, skip=None, argv=("12",), report=None):
        files = {(wt / ".tdd" / "issue-12-branch-base"): BRANCH_BASE + "\n",
                 (wt / ".tdd" / "issue-12-preflight"): "worktree=%s\nfast_cmd=make unit\n" % wt,
                 (wt / ".tdd" / "issue-12.md"): LEDGER % step,
                 (wt / ".tdd" / "issue-12-spec.md"): "# spec\n",
                 (wt / ".tdd" / "develop-diff.out"): "MARKER-4435 leaf output\n" + FLIP}
        for path, text in files.items():
            if not path.exists():
                path.write_text(text)
        if skip is not None:
            (wt / ".tdd" / "issue-12-skip-verify").write_text(skip + "\n")
        fake = fake or Fake(answers, **({"report": report} if report is not None else {}))
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(module, list(argv), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


def _short(args):
    return tuple(os.path.basename(a) if a.endswith(".sh") else a for a in args)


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


ONE = "make test TESTS=\"$1\"\n"
PROBE = ("mutation-probe.sh", ("tests/test_a.py", "assert x == 1", "assert x == 2", "--", "sh", "-c", ONE.strip(), "sh",
                               "tests/test_a.py"))


def _verified(diff, step=QUALITY, **kw):
    """A ⟦test-quality⟧ step's call after its verify-diff PASS; (code, stdout, stderr, fake)."""
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    return diff(step=step, **kw)


def test_4435_a_test_quality_step_probes_its_flip_line_after_the_pass_and_before_the_tick(diff):
    """DST3: the last FLIP: line of the leaf's report, probed with the `veri: one test file:` command."""
    code, out, err, fake = _verified(diff, report="SUITE: ok\n" + FLIP)

    assert code == 0, err
    names = fake.names()
    assert fake.call("detect-test-command.sh")[1] == ("--tier", "one test file")
    assert (fake.call("mutation-probe.sh")[0], _short(fake.call("mutation-probe.sh")[1])) == PROBE
    assert fake.call("mutation-probe.sh")[4]["out"] == ".tdd/flip-probe.out"
    assert "VERI_MUTATION_RECORD" not in (fake.call("mutation-probe.sh")[3] or {})
    assert names.index("wait-leaf.sh") < names.index("mutation-probe.sh") < names.index("step-tick.sh")


def test_4435_with_no_one_test_file_command_the_probe_runs_the_all_tier_command(diff):
    """DST3: detect-test-command.sh exit 3 for the one-file tier falls back to the all tier."""
    class NoOneFile(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detect-test-command.sh" and args == ("--tier", "one test file"):
                self.calls.append(("detect-test-command.sh", args, None, None, kw))
                return 3, "", ""
            if os.path.basename(name) == "detect-test-command.sh":
                self.calls.append(("detect-test-command.sh", args, None, None, kw))
                return 0, "make test\n", ""
            return super().__call__(name, *args, **kw)

    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=QUALITY, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, fake=NoOneFile(report=FLIP))

    assert code == 0, err
    assert _short(fake.call("mutation-probe.sh")[1])[3:] == ("--", "sh", "-c", "make test")
    tiers = [c[1] for c in fake.calls if c[0] == "detect-test-command.sh"]
    assert tiers == [("--tier", "one test file"), ("--tier", "all")]


@pytest.mark.parametrize("report, answers, reason", [
    (FLIP, {("mutation-probe.sh", None): (1, "")},
     "REJECT: flipping assert x == 1→assert x == 2 in tests/test_a.py left tests/test_a.py green\n"),
    ("SUITE: ok\n", {}, "REJECT: the report of develop-diff carries no FLIP: line\n"),
])
def test_4435_a_flip_that_stays_green_or_no_flip_line_is_a_verify_diff_reject_exit_1_before_the_tick(
        diff, report, answers, reason):
    """DST3: the reason written to .tdd/verify-diff.reason; no tick."""
    code, out, err, fake = _verified(diff, report=report, answers=answers)

    assert code == 1, err
    assert (diff.wt / ".tdd" / "verify-diff.reason").read_text() == reason
    assert "step-tick.sh" not in fake.names()


@pytest.mark.parametrize("answers", [{("mutation-probe.sh", None): (2, "")},
                                     {("detect-test-command.sh", None): (2, "")}])
def test_4435_a_probe_or_detect_test_command_exit_2_is_exit_2(diff, answers):
    """DST3: no answer, never a REJECT."""
    code, out, err, fake = _verified(diff, report=FLIP, answers=answers)

    assert code == 2
    assert "step-tick.sh" not in fake.names()
    assert not (diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()


def test_5872_a_flip_whose_mutant_fails_to_load_is_a_verify_diff_reject_with_a_rejected_record_and_no_tick(diff):
    """The probe's exit 2 with `the mutated file failed to load` is the leaf's malformed FLIP, not a no-answer."""
    load = "mutation-probe.sh: the mutated file failed to load: SyntaxError\n"
    code, out, err, fake = _verified(diff, report=FLIP, answers={("mutation-probe.sh", None): (2, "", load)})

    assert code == 1, err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert all(part in reason for part in ("assert x == 1", "assert x == 2", "tests/test_a.py"))
    assert _rejected(diff)["step"] == QUALITY
    assert "step-tick.sh" not in fake.names()


def test_5872_a_flip_probe_exit_2_for_another_reason_stays_exit_2_with_no_tick_and_no_rejected_record(diff):
    """A probe exit 2 whose stderr is not the load failure is no answer, never a REJECT."""
    control = "mutation-probe.sh: the control run failed on the unmutated file\n"
    code, out, err, fake = _verified(diff, report=FLIP, answers={("mutation-probe.sh", None): (2, "", control)})

    assert code == 2
    assert "step-tick.sh" not in fake.names()
    assert _rejected(diff) is None


def _rejected(diff):
    path = diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    return json.loads(path.read_text()) if path.exists() else None


@pytest.mark.parametrize("step, answers, report", [
    (STEP, {("wait-leaf.sh", "verdict-diff"): (1, "")}, None),
    (QUALITY, {("mutation-probe.sh", None): (1, "")}, FLIP),
])
def test_4435_a_verify_or_flip_reject_leaves_the_steps_rejected_record_for_revise_and_exits_1(
        diff, step, answers, report):
    """DST7: each REJECT hands the step to revise.sh <n> diff through the rejected record, which names the step and
    carries the original step base, so the re-verify judges the diff the rejection was about."""
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, answers=answers, **({"report": report} if report else {}))

    assert code == 1, err
    record = _rejected(diff)
    assert (record["step"], record["at"], record["values"]["step_base"]) == (step, "verdict-diff", STEP_BASE)
    assert "step-tick.sh" not in fake.names()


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


@pytest.mark.parametrize("line", ["FLIP: tests/test_a.py assert x == 1→assert x == 2\n",
                                  "FLIP: tests/test_a.py 'assert x == 1→assert x == 2\n",
                                  "FLIP: tests/test_a.py 'assert x == 1'\n"])
def test_4435_a_malformed_flip_line_is_a_reject_and_nothing_is_probed(diff, line):
    code, out, err, fake = _verified(diff, report=line)

    assert code == 1, err
    assert not {"mutation-probe.sh", "step-tick.sh"} & set(fake.names())
    assert (diff.wt / ".tdd" / "verify-diff.reason").read_text().startswith("REJECT: the report of develop-diff")


def test_5206_a_flip_old_occurring_twice_in_its_test_file_is_a_reject_with_a_rejected_record_and_no_probe(diff):
    (diff.wt / "tests" / "test_a.py").write_text("assert x == 1\nassert y == 1\nassert x == 1\n")
    code, out, err, fake = _verified(diff, report=FLIP)

    assert code == 1, err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert reason.splitlines()[0] == ("REJECT: the FLIP: line's <old> `assert x == 1` occurs 2 times in "
                                      "tests/test_a.py, not once")
    assert _rejected(diff)["at"] == "verdict-diff"
    assert not {"mutation-probe.sh", "step-tick.sh"} & set(fake.names())


def test_5206_a_flip_old_absent_from_its_test_file_is_a_reject_with_count_0_a_rejected_record_and_no_probe(diff):
    (diff.wt / "tests" / "test_a.py").write_text("assert y == 1\n")
    code, out, err, fake = _verified(diff, report=FLIP)

    assert code == 1, err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert reason.splitlines()[0] == ("REJECT: the FLIP: line's <old> `assert x == 1` occurs 0 times in "
                                      "tests/test_a.py, not once")
    assert _rejected(diff)["at"] == "verdict-diff"
    assert not {"mutation-probe.sh", "step-tick.sh"} & set(fake.names())


def test_4435_a_develop_diff_leaf_with_no_suite_line_stops_exit_2_with_no_verifier(diff):
    """DST1, CY92: suite-reported.sh exit 2 launches no verifier; the adjudication is the conductor's."""
    diff(answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(answers={("suite-reported.sh", None): (2, "")})

    assert (code, out.splitlines()[-1]) == (2, "stopped at develop suite-reported.sh develop-diff 2> "
                                                ".tdd/suite-reported.err exit 2")
    assert (fake.launched(), "diff-leaf-deviation.sh" in fake.names()) == ([], False)


def test_4709_a_step_only_quoting_test_quality_in_its_prose_runs_no_flip(diff):
    step = "document the `⟦test-quality⟧` mark in `a.md` ⟦diff-checked⟧ ⟦criterion 1⟧"
    code, out, err, fake = _verified(diff, step=step, report="SUITE: ok\n")

    assert code == 0, err
    assert "mutation-probe.sh" not in fake.names()


def test_4709_a_step_only_quoting_diff_checked_in_its_prose_is_exit_2_before_any_call(diff):
    code, out, err, fake = diff(step="document the `⟦diff-checked⟧` mark in `a.md` ⟦criterion 1⟧")

    assert (code, fake.calls) == (2, [])
    assert "no open ⟦diff-checked⟧ step" in err


POSSIBLE_BUG = "POSSIBLE-BUG: tests/test_a.py::test_split expects [300, 300, 300], code yields [300, 300, 299]\n"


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


def test_4760_a_test_quality_steps_possible_bug_appends_one_quality_repair_step_last_and_commits_it_as_plan(
        diff, monkeypatch):
    """SG4: the finding becomes one ⟦diff-checked⟧ ⟦quality-repair⟧ step after the ledger's last step, outside the growth
    budget (no ⟦added⟧), carrying the POSSIBLE-BUG line, committed as a plan: commit."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
    repairs = [line for line in steps if "⟦quality-repair⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert repairs == [steps[-1]]
    assert ("⟦diff-checked⟧" in repairs[0], "⟦added⟧" in repairs[0], POSSIBLE_BUG.strip() in repairs[0]) == (
        True, False, True)
    assert [a[a.index("-m") + 1].startswith("plan:") for a in commits] == [True]


def test_5597_a_possible_bug_report_with_no_suite_line_appends_the_quality_repair_step_and_ticks_with_no_report_missing(
        diff, monkeypatch):
    """criterion 2: a leaf that reverted its case and ran no suite owes no SUITE: line; the route still runs."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    ledger = diff.wt / ".tdd" / "issue-12.md"
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report=POSSIBLE_BUG)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    repairs = [line for line in steps if "⟦quality-repair⟧" in line]
    assert code == 0, err
    assert (repairs == [steps[-1]], POSSIBLE_BUG.strip() in repairs[0]) == (True, True)
    assert "step-tick.sh" in fake.names()
    assert "report-missing" not in out + err


def test_4760_a_test_quality_step_whose_leaf_reports_a_killed_flip_and_no_possible_bug_appends_no_step(diff):
    """SG4's counter-case: a FLIP: line the probe kills and no POSSIBLE-BUG: line is the ordinary test-quality route, so
    the ledger gains no step and no plan: commit is made."""
    ledger = diff.wt / ".tdd" / "issue-12.md"
    code, out, err, fake = _verified(diff, report="SUITE: ok\n" + FLIP)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert "mutation-probe.sh" in fake.names()
    assert (len(steps), [line for line in steps if "⟦quality-repair⟧" in line]) == (3, [])
    assert [a for a in commits if any(str(x).startswith("plan:") for x in a)] == []


def test_4760_a_refused_quality_repair_append_makes_no_plan_commit_does_not_tick_and_stops_exit_2(diff, monkeypatch):
    """SG4's failure path: add-ledger-step.sh refusing the append (a ledger step carries two ⟦criterion k⟧ tags) is no
    answer, so nothing is committed, the step stays open and the run stops exit 2."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    ledger = diff.wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n" % QUALITY)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 2
    assert (commits, "step-tick.sh" in fake.names()) == ([], False)
    assert "⟦quality-repair⟧" not in ledger.read_text()


def test_4760_a_spent_quality_repair_budget_appends_no_step_makes_no_plan_commit_and_ticks_exit_0(diff, monkeypatch):
    """SG5: with VERI_QUALITY_REPAIRS=0 the finding causes no repair step, and a spent budget is not a bail: the step
    ticks, exit 0."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "0")
    ledger = diff.wt / ".tdd" / "issue-12.md"
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    before = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert (len(steps), [line for line in steps if "⟦quality-repair⟧" in line]) == (len(before), [])
    assert commits == []
    assert "step-tick.sh" in fake.names()


def test_4760_a_ledger_already_holding_one_quality_repair_step_gets_no_second_at_the_default_budget_and_ticks(
        diff, monkeypatch):
    """SG5: VERI_QUALITY_REPAIRS counts the run's ⟦quality-repair⟧ steps; at the default 1, with one already in the
    ledger, a further finding appends no step and makes no plan: commit, and the step ticks, exit 0."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    ledger = diff.wt / ".tdd" / "issue-12.md"
    ledger.write_text((LEDGER % QUALITY) + "- [ ] fix the bug ⟦diff-checked⟧ ⟦quality-repair⟧ ⟦criterion 2⟧\n")
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    repairs = [line for line in ledger.read_text().split("\n") if line.startswith("- [") and "⟦quality-repair⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert len(repairs) == 1
    assert commits == []
    assert "step-tick.sh" in fake.names()


def test_4760_a_quality_repairs_cap_of_2_with_one_quality_repair_step_already_in_the_ledger_appends_a_second(
        diff, monkeypatch):
    """SG5: the cap is read from VERI_QUALITY_REPAIRS, not fixed at 1: at 2, with one ⟦quality-repair⟧ step already in
    the ledger, a further finding appends a second one, last, as a plan: commit."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "2")
    ledger = diff.wt / ".tdd" / "issue-12.md"
    ledger.write_text((LEDGER % QUALITY) + "- [ ] fix the bug ⟦diff-checked⟧ ⟦quality-repair⟧ ⟦criterion 2⟧\n")
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    repairs = [line for line in steps if "⟦quality-repair⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert (len(repairs), repairs[-1] == steps[-1], POSSIBLE_BUG.strip() in repairs[-1]) == (2, True, True)
    assert [a[a.index("-m") + 1].startswith("plan:") for a in commits] == [True]


def test_4760_a_spent_quality_repair_budget_appends_the_possible_bug_to_the_test_quality_record_as_not_fixed(
        diff, monkeypatch):
    """SG5: past VERI_QUALITY_REPAIRS the finding is not repaired, so it lands in .tdd/issue-<n>-test-quality, the record
    the PR body's ### Test quality section renders as `<kind> | <file>::<case> | <why>`, after the lines already there."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "0")
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    earlier = "redundant | tests/test_a.py::test_other | the same as test_split\n"
    record.write_text(earlier)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    assert code == 0, err
    assert record.read_text() == earlier + (
        "possible-bug | tests/test_a.py::test_split | expects [300, 300, 300], code yields [300, 300, 299];"
        " not fixed: past VERI_QUALITY_REPAIRS\n")


def test_5597_a_possible_bug_report_with_no_suite_line_past_the_repair_budget_writes_the_record_line_and_ticks(
        diff, monkeypatch):
    """criterion 2: with VERI_QUALITY_REPAIRS spent, a report with no SUITE: line still reaches the record route."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "0")
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report=POSSIBLE_BUG)

    assert code == 0, err
    assert record.read_text() == (
        "possible-bug | tests/test_a.py::test_split | expects [300, 300, 300], code yields [300, 300, 299];"
        " not fixed: past VERI_QUALITY_REPAIRS\n")
    assert "step-tick.sh" in fake.names()
    assert "report-missing" not in out + err


def test_4760_a_possible_bug_within_the_default_budget_leaves_the_test_quality_record_byte_for_byte_unchanged(
        diff, monkeypatch):
    """SG5's counter-case: at the default VERI_QUALITY_REPAIRS with no ⟦quality-repair⟧ step in the ledger, the finding
    is repaired by its own step, so .tdd/issue-<n>-test-quality keeps exactly the bytes it held."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    earlier = b"redundant | tests/test_a.py::test_other | the same as test_split\n"
    record.write_bytes(earlier)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    assert code == 0, err
    assert "⟦quality-repair⟧" in (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert record.read_bytes() == earlier


REPAIR = "fix what verify-branch rejected: the file is too big ⟦diff-checked⟧ ⟦branch-repair⟧"
OWING_UNIT = "skills/tdd/PLAN.md"


def test_4918_a_branch_repair_owing_only_its_own_prose_appends_a_skill_edit_regrade_step(diff):
    """The unit the repair's diff left owing a grade is regraded by one ⟦skill-edit⟧ ⟦added⟧ step after the repair step,
    committed as a plan: commit, in place of a verdict-diff; the repair step is then ticked."""
    diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, OWING_UNIT + "\n"),
                                                      ("git", "diff"): (0, "skills/tdd/PLAN.md\n")})

    steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
    regrades = [line for line in steps if "⟦skill-edit⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert "run-verdict.sh" not in fake.names()
    assert regrades == [steps[steps.index("- [ ] " + REPAIR) + 1]]
    assert ("⟦added⟧" in regrades[0], "`%s`" % OWING_UNIT in regrades[0]) == (True, True)
    assert [a[a.index("-m") + 1].startswith("plan:") for a in commits] == [True]
    assert fake.names()[-1] == "step-tick.sh"


def test_4918_prose_owed_regrades_only_a_branch_repair_for_units_its_diff_changed_and_a_clean_exit_1(diff):
    """Contrast: the one scenario meeting every condition appends a ⟦skill-edit⟧ step and launches no verdict-diff;
    each of the three that misses one (an unchanged unit's file, a step that is no ⟦branch-repair⟧, a prose-owed.sh
    exit 2 listing the unit) appends none and launches verdict-diff."""
    owed, changed, unchanged = (1, OWING_UNIT + "\n"), (0, "skills/tdd/PLAN.md\n"), (0, "skills/tdd/OTHER.md\n")
    scenarios = {"met": (REPAIR, owed, changed), "unchanged": (REPAIR, owed, unchanged),
                 "no repair": (STEP, owed, changed), "exit 2": (REPAIR, (2, OWING_UNIT + "\n"), changed)}
    seen = {}
    for name, (step, prose, files) in scenarios.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=step, answers={("prose-owed.sh", None): prose, ("git", "diff"): files})
        text = (diff.wt / ".tdd" / "issue-12.md").read_text()
        seen[name] = (code, "⟦skill-edit⟧" in text, "verdict-diff" in fake.launched())

    assert seen == {"met": (0, True, False), "unchanged": (0, False, True), "no repair": (0, False, True),
                    "exit 2": (0, False, True)}


def test_4918_prose_owed_exit_1_listing_no_unit_appends_no_regrade_step_and_a_listed_one_is_staged_before_its_commit(diff):
    """Contrast: exit 1 listing a unit stages the ledger (git add) before the plan: commit; exit 1 listing nothing
    appends no ⟦skill-edit⟧ step, makes no plan: commit and still launches verdict-diff."""
    seen = {}
    for name, listing in {"listed": OWING_UNIT + "\n", "empty": ""}.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, listing),
                                                          ("git", "diff"): (0, "skills/tdd/PLAN.md\n")})
        git = [c[1][0] for c in fake.calls if c[0] == "git" and c[1][:1] in (("add",), ("commit",))]
        text = (diff.wt / ".tdd" / "issue-12.md").read_text()
        seen[name] = (code, "⟦skill-edit⟧" in text, git, "verdict-diff" in fake.launched())

    assert seen == {"listed": (0, True, ["add", "commit"], False), "empty": (0, False, [], True)}


def test_4918_each_listed_unit_gets_a_recorded_regrade_step_in_the_repair_commit_and_a_failed_clock_commits_nothing(
        diff, monkeypatch):
    """Two listed units append two ⟦skill-edit⟧ steps in order after the repair step and before the next step, each
    in the added-steps record and as a step-added event, the record staged with the ledger in the one plan: commit;
    with the uptime clock failing, exit 2, no plan: commit and no regrade step."""
    event = importlib.import_module("veri.event")
    units = ["skills/tdd/PLAN.md", "skills/tdd/REFACTOR-KIND.md"]
    prose = {("prose-owed.sh", None): (1, "\n".join(units) + "\n"), ("git", "diff"): (0, "skills/tdd/PLAN.md\n"
                                                                                      "skills/tdd/REFACTOR-KIND.md\n")}
    seen = {}
    for name, clock in {"alive": b"540", "failed": 1}.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        monkeypatch.setattr(event, "awake_reading", lambda clock=clock: clock)
        diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=REPAIR, answers=prose)
        steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
        added = diff.wt / ".tdd" / "issue-12-added.md"
        events = diff.wt / ".tdd" / "events.jsonl"
        staged = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("add",)]
        commits = [sorted(str(a).rsplit("/", 1)[-1] for a in c[1][c[1].index("--") + 1:])
                   for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
        seen[name] = (code, steps[steps.index("- [ ] " + REPAIR) + 1:], added.read_text() if added.exists() else "",
                      events.read_text().count("step-added") if events.exists() else 0, staged, commits)

    code, after, record, recorded, staged, commits = seen["alive"]
    assert (code, len(after), commits) == (0, 3, [["issue-12-added.md", "issue-12.md"]])
    assert [("⟦skill-edit⟧" in s, "⟦added⟧" in s, "`%s`" % u in s) for s, u in zip(after[:2], units, strict=True)] == [(True,) * 3] * 2
    assert after[2].startswith("- [ ] two")
    assert record.splitlines() == after[:2]
    assert recorded == 2
    assert any(a[-1].endswith("issue-12-added.md") for a in staged)
    code, after, record, recorded, staged, commits = seen["failed"]
    assert (code, len(after), record, commits) == (2, 1, "", [])


def test_4918_a_fast_tier_failing_besides_prose_owed_appends_no_regrade_step_and_launches_verdict_diff(diff):
    """Contrast on the fast tier, run through timed-test-run.sh with the preflight's fast command: a bounded report of
    no failed and no errored case regrades, at exit 1 or at the exit 2 make gives any failed recipe; one failed case,
    an errored case, no case run, an exit other than 0, 1 or 2, no counts or an exit 2 with no counts appends no
    ⟦skill-edit⟧ step and launches verdict-diff."""
    line = "timed-test-run.sh: tier fast, exit %d, 3s, %s\nfull output: .tdd/test-runs/x.log\n"
    reports = {"clean": (1, line % (1, "9 passed, 0 failed, 0 error")),
               "clean via make": (2, line % (2, "9 passed, 0 failed, 0 error")),
               "failed": (1, line % (1, "8 passed, 1 failed, 0 error")),
               "error": (1, line % (1, "9 passed, 0 failed, 1 error")),
               "none ran": (1, line % (1, "0 passed, 0 failed, 0 error")),
               "other exit": (3, line % (3, "9 passed, 0 failed, 0 error")),
               "no counts": (1, "timed-test-run.sh: tier fast, exit 1, 3s, counts not found\n"),
               "broken": (2, "")}
    seen = {}
    for name, report in reports.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, OWING_UNIT + "\n"),
                                                          ("git", "diff"): (0, "skills/tdd/PLAN.md\n"),
                                                          ("timed-test-run.sh", "fast"): report})
        runs = [c[1] for c in fake.calls if c[0] == "timed-test-run.sh"]
        text = (diff.wt / ".tdd" / "issue-12.md").read_text()
        seen[name] = (code, "⟦skill-edit⟧" in text, "verdict-diff" in fake.launched(), runs)

    fast = [("fast", "", "make", "unit")]
    assert seen == {"clean": (0, True, False, fast), "clean via make": (0, True, False, fast),
                    "failed": (0, False, True, fast), "error": (0, False, True, fast),
                    "none ran": (0, False, True, fast), "other exit": (0, False, True, fast),
                    "no counts": (0, False, True, fast), "broken": (0, False, True, fast)}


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


def test_5083_fast_tier_clean_hands_a_chained_fast_line_to_timed_test_run_as_sh_c(diff):
    chained = "npm run lint && npm run typecheck && npm test"
    (diff.wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (diff.wt, chained))
    diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, OWING_UNIT + "\n"),
                                                      ("git", "diff"): (0, "skills/tdd/PLAN.md\n"),
                                                      ("timed-test-run.sh", "fast"): (0, "")})

    assert code == 0, err
    assert [c[1] for c in fake.calls if c[0] == "timed-test-run.sh"] == [("fast", "", "sh", "-c", chained)]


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


def test_6574_the_caller_breaks_run_in_slices_and_the_next_call_only_waits_on_them(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | a | b\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    answers = {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n"),
               ("detach-command.sh", "wait"): (3, "")}
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    second = diff(step=step, answers=answers)
    third = diff(step=step, answers=answers)

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (second, third)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1]) for c in second[3].calls if c[0] == "detach-command.sh"]
    assert started == [("start", "caller-breaks", "break-check.sh",
                        ".tdd/caller-breaks.jsonl", "tests/test_a.py", "--", "make", "unit"),
                       ("wait", "caller-breaks")]
    assert [(c[0], c[1][:2]) for c in third[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]
    assert (diff.wt / ".tdd" / "issue-12-diff-step-wait").exists()


def test_6661_the_second_caller_break_run_is_sliced_and_the_next_call_only_waits_on_it(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text(row + "\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    answered = diff.wt / ".tdd" / "caller-breaks.out"

    class Runs(Fake):
        """A started check has no output, and is still running until <answered> holds some."""

        def __call__(self, name, *args, **kw):
            result = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                answered.write_text("")
            if os.path.basename(name) == "detach-command.sh" and args[0] == "wait":
                return (1, "2\n", "") if answered.read_text() else (3, "", "")
            return result

    answers = {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n")}
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, fake=Runs(answers))
    answered.write_text(row + ": unpinned\n")

    third = diff(step=step, fake=Runs(answers))
    fourth = diff(step=step, fake=Runs(answers))

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (third, fourth)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1]) for c in third[3].calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert started == [("start", "caller-breaks", "break-check.sh",
                        ".tdd/caller-breaks.jsonl", "tests/test_slow_app.py", "--", "make", "unit")]
    assert [(c[0], c[1][:2]) for c in fourth[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]


@pytest.mark.parametrize("second_line", ["{row}: no-answer\n", ""], ids=["answered-no-answer", "not-answered"])
def test_6661_a_caller_break_row_the_second_run_leaves_without_an_answer_stops_the_step_with_exit_2_and_adds_no_step(
        diff, monkeypatch, second_line):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    ledger = "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step
    (diff.wt / ".tdd" / "issue-12.md").write_text(ledger)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    unnoticed, unanswered = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % (unnoticed, unanswered))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = ["%s: unpinned\n%s: unpinned\n" % (unnoticed, unanswered),
            "%s: unpinned\n" % unnoticed + second_line.format(row=unanswered)]

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (diff.wt / ".tdd" / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, fake=Runs({("git", "rev-list"): (0, STEP_BASE + "\n")}))

    assert (code, runs, fake.launched(), "step-tick.sh" in fake.names()) == (2, [], [], False), (out, err)
    assert (diff.wt / ".tdd" / "issue-12.md").read_text() == ledger


def test_6661_a_caller_break_row_the_second_run_leaves_unchecked_still_gets_its_pair_of_steps(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text(row + "\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = [row + ": unpinned\n", row + ": unchecked\n"]

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (diff.wt / ".tdd" / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, fake=Runs({("git", "rev-list"): (0, STEP_BASE + "\n")}))

    assert (code, runs, fake.launched()) == (0, [], ["verdict-diff"]), (out, err)
    ledger = (diff.wt / ".tdd" / "issue-12.md").read_text()
    added = [line for line in ledger.split(step + "\n", 1)[1].splitlines() if line.startswith("- [ ] ")]
    assert ["⟦diff-checked⟧" in line for line in added] == [True, False], ledger
    assert ["⟦replacement⟧" in line for line in added] == [False, True], ledger


@pytest.mark.parametrize("unpinned_too", [False, True], ids=["no-second-run", "another-row-starts-one"])
def test_6661_a_caller_break_row_the_first_run_leaves_unchecked_is_printed_and_gets_no_pair_of_steps(
        diff, monkeypatch, unpinned_too):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    unchecked, unpinned = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    rows = [unchecked, unpinned] if unpinned_too else [unchecked]
    (diff.wt / ".tdd" / "develop-diff.out").write_text("\n".join(rows) + "\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = ["%s: unchecked\n" % unchecked]
    if unpinned_too:
        runs = [runs[0] + "%s: unpinned\n" % unpinned, "%s: unpinned\n" % unpinned]

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (diff.wt / ".tdd" / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, fake=Runs({("git", "rev-list"): (0, STEP_BASE + "\n")}))

    assert (code, runs, fake.launched()) == (0, [], ["verdict-diff"]), (out, err)
    assert unchecked + ": unchecked" in out.splitlines()
    ledger = (diff.wt / ".tdd" / "issue-12.md").read_text()
    added = [line for line in ledger.split(step + "\n", 1)[1].splitlines() if line.startswith("- [ ] ")]
    about = [("strip(a)" in line, "strip(b)" in line) for line in added]
    assert about == ([(False, True)] * 2 if unpinned_too else []), ledger


def test_6574_a_caller_break_rows_escaped_pipe_reaches_break_check_as_a_pipe_unless_the_file_holds_it_escaped(
        diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("label = kind | flag\n")
    (diff.wt / "grep.py").write_text('PATTERN = r"a\\|b"\n')
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | kind \\| flag | kind \\| other\n"
        "CALLER_BREAK: grep.py | a\\|b | a\\|c\n"
        "SUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                    ("detach-command.sh", "wait"): (3, "")})[3]

    breaks = diff.wt / fake.call("detach-command.sh", "start")[1][3]
    rows = [json.loads(line) for line in breaks.read_text().splitlines()]
    assert [(row["file"], row["old"], row["new"]) for row in rows] == [
        ("app.py", "kind | flag", "kind | other"), ("grep.py", "a\\|b", "a\\|c")]


@pytest.mark.parametrize("row", [
    "CALLER_BREAK: app.py | strip(q) | strip(z)",
    "CALLER_BREAK: app.py | strip(b) | strip(z)",
    "CALLER_BREAK: app.py | strip(a) | strip(a)",
    "CALLER_BREAK: gone.py | strip(a) | strip(z)",
    "CALLER_BREAK: app.py | strip(a)",
], ids=["old-absent", "old-twice", "old-equals-new", "no-such-file", "not-three-fields"])
def test_6574_a_caller_break_row_that_cannot_be_applied_rejects_the_step_before_any_break_is_run(
        diff, monkeypatch, row):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\nthree = strip(b)\n")
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | strip(a) | strip(z)\n%s\nSUITE: make unit 1 passed\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (3, "")})

    reason = diff.wt / ".tdd" / "verify-diff.reason"
    named = reason.exists() and row in reason.read_text()
    rejected = (diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, "detach-command.sh" in fake.names(), fake.launched(), named, rejected) == (
        1, False, [], True, True), (out, err)


def test_6574_the_rejection_lists_every_caller_break_row_that_cannot_be_applied(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    rows = ["CALLER_BREAK: app.py | strip(q) | strip(z)", "CALLER_BREAK: gone.py | strip(a) | strip(z)"]
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % tuple(rows))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, _ = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                 ("detach-command.sh", "wait"): (3, "")})

    reason = diff.wt / ".tdd" / "verify-diff.reason"
    listed = [row for row in rows if reason.exists() and row in reason.read_text()]
    assert (code, listed) == (1, rows), (out, err)


def test_6574_the_rejection_lists_every_file_that_owes_a_caller_break_row(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    files = ["app.py", "cli.py"]
    monkeypatch.setattr(caller_breaks, "owing", lambda *a: set(files))
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, _ = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                 ("detach-command.sh", "wait"): (3, "")})

    reason = diff.wt / ".tdd" / "verify-diff.reason"
    listed = [file for file in files if reason.exists() and file in reason.read_text()]
    assert (code, listed) == (1, files), (out, err)


def test_6574_an_unchecked_caller_break_row_is_printed_and_the_step_goes_on_to_the_verdict_diff(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    caught, unchecked = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % (caught, unchecked))
    (diff.wt / ".tdd" / "caller-breaks.out").write_text("%s: caught\n%s: unchecked\n" % (caught, unchecked))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (1, "2\n"),
                                                    ("wait-leaf.sh", "verdict-diff"): (3, "")})

    named = [line for line in out.splitlines() if unchecked in line and line.endswith("unchecked")]
    launched = [args[1] for name, args, *_ in fake.calls if name == "detach-leaf.sh"]
    assert (len(named), launched, code) == (1, ["verdict-diff"], 3), (out, err)


def test_6661_a_retire_pins_step_with_no_caller_break_to_run_is_ticked_and_adds_no_step(diff, monkeypatch):
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | none\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})

    code, out, err, fake = diff(step=step)

    assert code == 0, out + err
    assert not (diff.wt / ".tdd" / "caller-breaks.out").exists()
    assert "step-tick.sh" in fake.names()
    assert (diff.wt / ".tdd" / "issue-12.md").read_text() == LEDGER % step
    assert [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)] == []


@pytest.mark.parametrize("answered", [
    "CALLER_BREAK: app.py | strip(a) | strip(z): no-answer\n",
    "break-check.sh: the command is red with no break applied\n",
], ids=["a-row-answered-no-answer", "no-row-answered-command-red-unbroken"])
def test_6574_a_caller_break_row_with_no_answer_stops_the_step_with_exit_2_and_no_verdict_diff(
        diff, monkeypatch, answered):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | strip(a) | strip(z)\nSUITE: make unit 1 passed\n")
    (diff.wt / ".tdd" / "caller-breaks.out").write_text(answered)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (1, "2\n")})

    launched = [args[1] for name, args, *_ in fake.calls if name == "detach-leaf.sh"]
    rejected = (diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, "step-tick.sh" in fake.names(), rejected) == (2, [], False, False), (out, err)


def test_6661_one_unpinned_and_one_no_answer_caller_break_row_stop_the_step_with_exit_2_and_add_no_step(
        diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    ledger = "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step
    (diff.wt / ".tdd" / "issue-12.md").write_text(ledger)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    unpinned, unanswered = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % (unpinned, unanswered))
    (diff.wt / ".tdd" / "caller-breaks.out").write_text("%s: unpinned\n%s: no-answer\n" % (unpinned, unanswered))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (1, "2\n")})

    after = (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert (code, fake.launched(), after) == (2, [], ledger), (out, err)


def test_6574_a_kept_pin_or_caller_break_marker_counts_only_at_the_start_of_a_report_line(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | strip(a) | strip(z)\n"
        "I dropped CALLER_BREAK: app.py | one | two\n"
        "SUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (3, "")})

    breaks = diff.wt / fake.call("detach-command.sh", "start")[1][3]
    rows = [json.loads(line) for line in breaks.read_text().splitlines()]
    assert (code, [(row["file"], row["old"], row["new"]) for row in rows]) == (
        3, [("app.py", "strip(a)", "strip(z)")]), (out, err)


@pytest.mark.parametrize("lines", [
    "",
    "NEEDED: a spring recoils | the goal asks for it\nNEEDED: a spring recoils | a criterion asks for it\n",
    "NEEDED: a spring recoils | the goal asks for it\nNOT_NEEDED: a spring recoils | nothing asks for it\n",
    "NOT_NEEDED: a spring recoils |\n",
], ids=["no-line", "two-lines", "one-of-each", "no-reason"])
def test_6660_an_extra_code_step_whose_report_lacks_exactly_one_reasoned_line_for_a_behaviour_is_a_verify_diff_reject(
        diff, lines):
    step = importlib.import_module("veri.extra_code").step(
        ["a cam ⟦lifts⟧ on `up | down`; then rests", "a spring recoils"])
    held = ("SUITE: ok\nNOT_NEEDED: `UNPINNED:  a cam  ⟦lifts⟧ on `up | down`;  then rests` | nothing asks for it\n"
            + lines)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 1, out + err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in reason, "then rests" in reason) == (True, False)
    assert (fake.launched(), "step-tick.sh" in fake.names()) == ([], False)
    assert _rejected(diff)["step"] == step


def test_6660_an_extra_code_step_with_an_unjudged_behaviour_is_a_verify_diff_reject_with_diff_switched_off(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = "SUITE: ok\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
    diff(step=step, skip="diff", answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, skip="diff", report=held)

    assert code == 1, out + err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in reason, "a cam lifts" in reason) == (True, False)
    assert (fake.launched(), "step-tick.sh" in fake.names()) == ([], False)
    assert _rejected(diff)["step"] == step


def test_6660_the_verifier_of_a_judged_extra_code_step_is_given_the_steps_text_with_the_needed_and_not_needed_lines(
        diff):
    extra_code = importlib.import_module("veri.extra_code")
    step = extra_code.step(["a cam lifts", "a spring recoils"])
    needed = "NEEDED: a cam lifts | the goal asks for it"
    not_needed = "NOT_NEEDED: a spring recoils | nothing asks for it"
    held = "MARKER-6660 why I did it\nSUITE: make unit 1 passed\n%s\n%s\n" % (needed, not_needed)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, fake.launched()) == (3, ["verdict-diff"]), out + err
    args = fake.call("detach-leaf.sh")[1]
    judged = args[args.index("--step") + 1]
    assert [line in judged for line in (needed, not_needed)] == [True, True], judged
    assert (extra_code.recognises(judged), "MARKER-6660" in judged, "SUITE:" in judged) == (True, False, False)
    record = (diff.wt / ".tdd" / "issue-12-diff-step-wait").read_text()
    ledger = (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert ("the goal asks for it" in record, ledger) == (False, LEDGER % step)


def _passed(diff, step, held):
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 0, out + err
    steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
    added = [line.removeprefix("- [ ] ") for line in steps if line not in (LEDGER % step).split("\n")]
    behaviours = [line.partition("what verify-branch rejected: ")[2].partition(" ⟦branch-repair⟧")[0] for line in added]
    return added, behaviours, steps, fake


def test_6660_a_passed_extra_code_step_appends_one_red_green_repair_step_per_needed_behaviour_before_the_tick(diff):
    extra_code = importlib.import_module("veri.extra_code")
    behaviours = ["a cam lifts", "a spring recoils", "a pawl catches"]
    step = extra_code.step(behaviours)
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\nNEEDED: a pawl catches | a criterion asks for it\n")
    added, _, steps, fake = _passed(diff, step, held)
    assert [[b for b in behaviours if "what verify-branch rejected: " + b in line] for line in added] == [
        ["a cam lifts"], ["a pawl catches"]], steps
    ledger = importlib.import_module("veri.ledger")
    kinds = ["⟦branch-repair⟧", "⟦diff-checked⟧", "⟦replacement⟧", "⟦passes-at-base⟧"]
    assert [[kind for kind in kinds if ledger.has_kind(line, kind)] for line in added] == [["⟦branch-repair⟧"]] * 2
    commits = [(at, c[1]) for at, c in enumerate(fake.calls) if c[0] == "git" and c[1][:1] == ("commit",)]
    assert len(commits) == 1, commits
    at, args = commits[0]
    subject = args[args.index("-m") + 1]
    assert (subject.startswith("plan:"), subject == "plan: verify-branch repair step") == (True, False)
    assert at < fake.names().index("step-tick.sh")


def test_6660_a_passed_extra_code_step_with_every_behaviour_not_needed_appends_no_step_and_is_ticked(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 0, out + err
    before, heading, section = (diff.wt / ".tdd" / "issue-12.md").read_text().partition(
        "\n## Extra code this run removed\n")
    assert (before.rstrip("\n"), bool(heading)) == ((LEDGER % step).rstrip("\n"), True), section
    bullets = [line for line in section.split("\n") if line]
    assert len(bullets) == 2, section
    assert [(line[:2], behaviour in line, "nothing asks for it" in line) for line, behaviour in
            zip(bullets, ["a cam lifts", "a spring recoils"], strict=True)] == [("- ", True, True)] * 2, section
    assert [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)] == []
    assert _short(fake.call("step-tick.sh")[1]) == ("12",)


def test_6715_a_needed_line_for_a_behaviour_the_extra_code_step_does_not_name_appends_its_own_repair_step_too(diff):
    named = "a cam lifts on `up | down`"
    step = importlib.import_module("veri.extra_code").step([named, "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNEEDED: %s | the goal asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\n"
            "NEEDED: a pawl ⟦catches⟧⟂ twice | it takes the place of the cam\n" % named)
    added, behaviours, steps, fake = _passed(diff, step, held)
    assert sorted(behaviours) == [named, "a pawl [catches] twice"], steps
    ledger = importlib.import_module("veri.ledger")
    kinds = ["⟦branch-repair⟧", "⟦diff-checked⟧", "⟦replacement⟧", "⟦passes-at-base⟧"]
    assert [[kind for kind in kinds if ledger.has_kind(line, kind)] for line in added] == [["⟦branch-repair⟧"]] * 2
    commits = [(at, c[1]) for at, c in enumerate(fake.calls) if c[0] == "git" and c[1][:1] == ("commit",)]
    assert len(commits) == 1, commits
    at, args = commits[0]
    subject = args[args.index("-m") + 1]
    assert (subject.startswith("plan:"), subject == "plan: verify-branch repair step") == (True, False)
    assert at < fake.names().index("step-tick.sh")


def test_6715_two_needed_lines_for_behaviours_the_extra_code_step_does_not_name_each_append_their_own_repair_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NEEDED: a pawl catches | it takes the place of the cam\n"
            "NEEDED: a dial turns | it takes the place of the cam\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a pawl catches", "a dial turns"], steps


def test_6715_a_needed_line_with_no_reason_for_a_behaviour_the_extra_code_step_does_not_name_appends_no_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NEEDED: a pawl catches |\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a cam lifts"], steps


def test_6715_an_unnamed_needed_behaviour_with_a_bar_in_backticks_is_held_whole_in_its_repair_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NEEDED: a dial reads `left | right` | it takes the place of the cam\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a dial reads `left | right`"], steps


def test_6715_an_unnamed_needed_line_with_a_bar_in_backticks_and_no_reason_appends_no_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NEEDED: a dial reads `left | right` |\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a cam lifts"], steps


def test_6715_a_needed_line_for_an_unnamed_behaviour_stands_in_for_no_named_one_left_unanswered(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: ok\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NEEDED: a pawl catches | it takes the place of the cam\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 1, out + err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in reason, "a cam lifts" in reason) == (True, False)
    assert (fake.launched(), "step-tick.sh" in fake.names()) == ([], False)
    assert _rejected(diff)["step"] == step


def test_6660_a_refused_append_of_the_needed_steps_stops_exit_2_and_does_not_tick_the_extra_code_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    ledger = diff.wt / ".tdd" / "issue-12.md"
    before = LEDGER % step + "- [ ] three, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n"
    ledger.write_text(before)
    held = "SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 2, out + err
    assert (commits, "step-tick.sh" in fake.names(), ledger.read_text()) == ([], False, before)


def test_6660_a_refused_append_of_the_needed_steps_writes_no_not_needed_bullet_to_the_ledger(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    ledger = diff.wt / ".tdd" / "issue-12.md"
    before = LEDGER % step + "- [ ] three, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n"
    ledger.write_text(before)
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, report=held)

    assert code == 2, out + err
    assert ledger.read_text() == before


def test_6660_a_passed_extra_code_step_writes_each_not_needed_behaviour_as_a_bullet_ending_the_ledger_for_its_commit(
        diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | no ⟦criterion 9⟧ asks ⟂ for it\n"
            "NOT_NEEDED: a spring recoils | the goal is silent on it\n")
    path = diff.wt / ".tdd" / "issue-12.md"
    at_tick = []

    class AtTick(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "step-tick.sh":
                at_tick.append(path.read_text())
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, fake=AtTick(report=held))

    assert (code, len(at_tick)) == (0, 1), out + err
    before, heading, section = at_tick[0].partition("\n## Extra code this run removed\n")
    assert heading, at_tick[0]
    bullets = [line for line in section.split("\n") if line]
    assert [line[:2] for line in bullets] == ["- ", "- "], section
    assert all(part in bullets[0] for part in ("a cam lifts", "[criterion 9]", "for it")), section
    assert all(part in bullets[1] for part in ("a spring recoils", "the goal is silent on it")), section
    assert ("⟦" in section, "⟂" in section) == (False, False), section
    ledger = importlib.import_module("veri.ledger")
    assert ledger.ledger_steps(at_tick[0]) == ledger.ledger_steps(LEDGER % step)


def test_6660_a_passed_extra_code_step_with_every_behaviour_needed_gives_the_ledger_no_removed_code_heading(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NEEDED: a spring recoils | a criterion asks for it\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, report=held)

    assert code == 0, out + err
    text = (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert "## Extra code this run removed" not in text, text


def test_6660_a_second_passed_extra_code_steps_not_needed_bullet_joins_the_first_ones_under_the_one_heading(diff):
    step = importlib.import_module("veri.extra_code").step(["a spring recoils"])
    ledger = diff.wt / ".tdd" / "issue-12.md"
    first = "- a cam lifts | nothing asks for it"
    ledger.write_text(LEDGER % step + "\n## Extra code this run removed\n\n%s\n" % first)
    held = "SUITE: make unit 1 passed\nNOT_NEEDED: a spring recoils | the goal is silent on it\n"
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, report=held)

    assert code == 0, out + err
    text = ledger.read_text()
    assert text.count("## Extra code this run removed") == 1, text
    section = text.partition("\n## Extra code this run removed\n")[2]
    assert [line for line in section.split("\n") if line] == [
        first, "- a spring recoils | the goal is silent on it"], text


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

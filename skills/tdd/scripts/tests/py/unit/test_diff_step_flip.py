"""In-process cases for veri/diff_step.py: a test-quality step's FLIP line and its probe (#4435, #5206, #5872)."""
import os

import pytest

from diff_step_support import (
    FLIP,
    QUALITY,
    STEP,
    STEP_BASE,
    Fake,
    _rejected,
    _short,
    _verified,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


ONE = "make test TESTS=\"$1\"\n"


PROBE = ("mutation-probe.sh", ("tests/test_a.py", "assert x == 1", "assert x == 2", "--", "sh", "-c", ONE.strip(), "sh",
                               "tests/test_a.py"))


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


def test_4709_a_step_only_quoting_test_quality_in_its_prose_runs_no_flip(diff):
    step = "document the `⟦test-quality⟧` mark in `a.md` ⟦diff-checked⟧ ⟦criterion 1⟧"
    code, out, err, fake = _verified(diff, step=step, report="SUITE: ok\n")

    assert code == 0, err
    assert "mutation-probe.sh" not in fake.names()

"""resume-start.sh: a rebased-from file left by an earlier call is re-recorded and judged with no carried conflict."""
import importlib

import pytest
from resume_start_unit_support import LEDGER, PRE, Rebase, make_resume


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
    return make_resume(monkeypatch, run_cli, tmp_path)


def test_6484_with_no_carried_conflict_a_left_rebased_from_is_re_recorded_and_judged_before_the_step_is_picked(resume):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12-rebased-from").write_text("d" * 40 + "\n" + PRE + "\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    acted = []
    for name, args in [c[:2] for c in fake.calls]:
        if (name, args[:1]) == ("tests-frozen.sh", ("rerecord-rebased",)):
            acted.append((name, args[-1]))
        elif name == "detach-leaf.sh" and args[1] == "verdict-test-change":
            acted.append((args[1], args[args.index("test-change") + 2:]))
        elif name == "next-unchecked.sh":
            acted.append((name,))
    assert acted == [("tests-frozen.sh", PRE), ("verdict-test-change", ("tests/t.py::test_a",)),
                     ("next-unchecked.sh",)]


def test_6484_called_again_while_the_test_change_verdict_of_a_left_rebased_from_runs_it_only_waits_for_it(resume):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12-rebased-from").write_text(PRE + "\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    code, out, err, fake = resume(fake=Rebase(answers, waits={"verdict-test-change": [0]}))

    calls = [(c[0], c[1][0]) for c in fake.calls if c[0] in ("wait-leaf.sh", "tests-frozen.sh")]
    assert (calls, fake.launched(), code) == (
        [("wait-leaf.sh", "verdict-test-change"), ("tests-frozen.sh", "rerecord-approved")], [], 0)


def test_6565_a_stop_at_the_test_change_verdict_launch_of_resume_start_names_sub_step_4(resume):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12-rebased-from").write_text(PRE + "\n")

    code, out, _, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step),
                                             ("stop-requested.sh", None): (0, "now\n")}))

    assert (code, out.splitlines()[-1], fake.launched()) == (1, "stopped at 4 stop-requested.sh exit 0 now", [])


@pytest.mark.parametrize("rerecorded", [0, 3])
def test_6484_a_left_rebased_from_with_no_case_left_to_judge_is_removed_and_the_step_picked(resume, rerecorded):
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.parent.mkdir(exist_ok=True)
    record.write_text("d" * 40 + "\n" + PRE + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (rerecorded, "")}))

    assert (code, fake.launched(), record.exists(), "next-unchecked.sh" in fake.names()) == (0, [], False, True)


@pytest.mark.parametrize("exit_code, refused", [(2, ""), (5, ""), (1, "test_b (a step with no record)\n")],
                         ids=["no answer", "other code", "no recorded case"])
def test_6484_a_left_rebased_from_whose_rerecord_gives_no_case_to_judge_stops_at_4_and_is_kept(resume, exit_code,
                                                                                              refused):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text("d" * 40 + "\n" + PRE + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (exit_code, refused)}))

    assert (code, out.splitlines()[-1].startswith("stopped at 4 "), fake.launched(), record.read_text()) == (
        exit_code, True, [], "d" * 40 + "\n" + PRE + "\n")


def test_6484_a_re_record_refusal_with_no_case_to_judge_stops_naming_the_rerecord_rebased_call_and_its_exit_code(
        resume):
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.parent.mkdir(exist_ok=True)
    record.write_text(PRE + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "")}))

    assert out.splitlines()[-1] == "stopped at 4 tests-frozen.sh rerecord-rebased .tdd/issue-12.md %s exit 1" % PRE


def test_6484_a_resume_reject_that_names_every_judged_case_keeps_the_rebased_from_file(resume, monkeypatch):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text(PRE + "\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, _, _, _ = resume(fake=fake)

    added = [c for c in fake.calls if c[0] == "add-ledger-step.sh"]
    assert (code, len(added), record.exists() and set(record.read_text().split())) == (0, 1, {PRE})

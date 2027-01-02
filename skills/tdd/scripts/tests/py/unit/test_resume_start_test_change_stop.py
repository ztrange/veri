"""resume-start.sh: a test-change verdict after a carried rebase that gives no answer, stops or is waited for."""
import importlib
import os

import pytest
from resume_start_unit_support import LEDGER, PRE, Rebase, _carry, make_resume


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
    return make_resume(monkeypatch, run_cli, tmp_path)


def test_6484_after_a_carried_rebase_a_rerecord_approved_that_exits_2_stops_at_4_with_no_comment_and_nothing_settled(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step),
                                               ("tests-frozen.sh", "rerecord-approved"): (2, "")}))

    comments = [c[1] for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] == ("test-change",)]
    assert (code, out.splitlines()[-1].split()[:3], comments) == (2, ["stopped", "at", "4"], [])
    assert not (resume.wt / ".tdd" / "issue-12-resume-start").exists()


def test_6484_after_a_carried_rebase_a_test_change_verdict_exit_outside_0_to_3_stops_at_4_rerecording_nothing(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [4]}))

    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert (code, out.splitlines()[-1].split()[:3], approvals) == (4, ["stopped", "at", "4"], [])


def test_6484_after_a_carried_rebase_a_verdict_test_change_that_exits_2_bails_no_verdict_and_stops_at_4(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [2]}))

    assert (code, out.splitlines()[-1], fake.bails()) == (
        2, "stopped at 4 bailed no-verdict", [("12", "no-verdict", "test-change")])
    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert (approvals, "add-ledger-step.sh" in fake.names()) == ([], False)
    assert (resume.wt / ".tdd" / "issue-12.md").read_text() == LEDGER


def test_6484_the_no_verdict_bail_for_test_change_carries_the_verdicts_reason_file_as_its_note(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [2]}))

    bails = [c[1] for c in fake.calls if c[0] == "bail.sh"]
    assert bails == [("12", "no-verdict", "test-change", "--note-file", ".tdd/verify-test-change.reason")]


def test_6484_after_a_carried_rebase_a_failing_no_verdict_bail_for_test_change_stops_at_that_bail_call(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    code, out, err, fake = resume(fake=Rebase(
        {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), ("bail.sh", None): (1, "")},
        waits={"verdict-test-change": [2]}))

    assert (code, out.splitlines()[-1], fake.names()[-1]) == (
        1, "stopped at 4 bail.sh 12 no-verdict test-change --note-file .tdd/verify-test-change.reason exit 1",
        "bail.sh")


def test_6484_after_a_carried_rebase_a_verdict_test_change_that_exits_2_under_a_stop_now_stops_without_bailing(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    class StoppedDuringVerdict(Rebase):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "wait-leaf.sh" and args[0] == "verdict-test-change":
                self.answers[("stop-requested.sh", None)] = (0, "now\n")
            return answer

    code, out, err, fake = resume(fake=StoppedDuringVerdict(
        {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}, waits={"verdict-test-change": [2]}))

    assert (code, fake.bails()) == (2, [])


@pytest.mark.parametrize("answers, waits", [
    ({}, {"verdict-test-change": [2]}),
    ({("tests-frozen.sh", "rerecord-approved"): (2, "")}, {}),
], ids=["verdict-test-change", "rerecord-approved"])
def test_6484_after_a_carried_rebase_a_case_left_unsettled_by_an_exit_2_keeps_rebased_from(resume, answers, waits):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase(
        {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), **answers}, waits=waits))

    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    assert (code, record.exists() and record.read_text().split()) == (2, [PRE])


def test_6484_called_again_while_the_test_change_verdict_of_a_carried_rebase_runs_it_only_waits_for_it(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    code, out, err, fake = resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    waits = [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"]
    assert (waits, fake.launched(), "push-branch.sh" in fake.names(), code) == (
        [("verdict-test-change",)], [], False, 3)


def test_6484_the_call_that_settles_a_waiting_test_change_verdict_records_the_rebased_tip_and_drops_the_kept_base(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    rebased, kept = (resume.wt / ".tdd" / ("issue-12-resume-%s" % name) for name in ("rebased", "rebase-base"))
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))
    assert (rebased.exists(), kept.exists()) == (False, True)

    code, out, err, fake = resume(fake=Rebase(answers))

    assert (code, rebased.exists() and rebased.read_text().split(), kept.exists()) == (0, [PRE], False)


def test_6484_the_call_that_settles_a_waiting_test_change_verdict_re_records_without_pushing_or_launching_again(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    code, out, err, fake = resume(fake=Rebase(answers))

    approved = [c for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][0] == "rerecord-approved"]
    assert (fake.launched(), "push-branch.sh" in fake.names(), len(approved), code) == ([], False, 1, 0)

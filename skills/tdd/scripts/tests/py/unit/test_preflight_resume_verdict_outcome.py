"""In-process cases for how veri/preflight.py settles a test-change verdict's exit (#6484, #6565)."""
import os

import pytest
from preflight_resume_support import (
    PRE,
    Fake,
    _finished_step,
    _pid_file,
    _refusing,
    _routed,
    _verdict_ends,
    default_branch_is_main,  # noqa: F401
    make_drive,
)
from veri import frozen_record

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


def test_6484_a_passed_test_change_verdict_rerecords_the_judged_case_with_its_reason_then_sets_up_and_baselines(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    reason = "the lost check is still made by tests/test_two.py::test_two\nVERDICT: PASS"
    (wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\n")
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    code, out, _ = drive(handed_back=True, fake=fake)

    calls = [(c[0], c[1]) for c in fake.calls]
    refused = next(i for i, c in enumerate(calls) if c[1][:1] == ("rerecord-rebased",))
    then = [(script, tuple(a.strip() for a in args) if script == "tests-frozen.sh" else args[:2])
            for script, args in calls[refused + 1:]
            if script in ("tests-frozen.sh", "worktree-setup.sh", "detach-command.sh") and args[:1] != ("wait",)]
    assert (code, then[:3]) == (0, [
        ("tests-frozen.sh", ("rerecord-approved", ".tdd/issue-12.md", "--approval", reason,
                             "tests/test_one.py::test_same")),
        ("worktree-setup.sh", ("12",)),
        ("detach-command.sh", ("start", "preflight-fast-12"))])


def test_6484_a_passed_test_change_verdict_posts_the_test_change_comment_naming_the_judged_case_after_the_rerecord(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    drive(handed_back=True, fake=fake)

    posted = [(script, args[:1] if script == "tests-frozen.sh" else args)
              for script, args, _, _ in fake.calls
              if args[:1] == ("rerecord-approved",) or (script == "comment.sh" and args[1:2] == ("test-change",))]
    assert posted == [("tests-frozen.sh", ("rerecord-approved",)),
                      ("comment.sh", ("12", "test-change", "tests/test_one.py::test_same"))]


@pytest.mark.parametrize("verdict, reason", [
    (1, "tests/test_one.py::test_same lost a check\nVERDICT: REJECT\n"),
    (2, "the verifier gave no verdict\n")], ids=["reject", "no answer"])
def test_6484_a_test_change_verdict_other_than_0_rerecords_nothing_and_leaves_every_frozen_record_as_it_was(
        drive, monkeypatch, verdict, reason):
    wt = drive.wt
    step = _finished_step(wt)
    record = wt / frozen_record.record_path(step)
    before = record.read_bytes()
    (wt / ".tdd" / "verify-test-change.reason").write_text(reason)
    fake = _verdict_ends(wt, monkeypatch, step, verdict)

    drive(handed_back=True, fake=fake)

    waited = [args for script, args, _, _ in fake.calls if script == "wait-leaf.sh"]
    approved = [args for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)]
    assert (waited[:1], approved, record.read_bytes()) == ([("verdict-test-change",)], [], before)


def test_6484_a_test_change_verdict_that_exits_2_bails_no_verdict_and_stops_at_3_rerecording_and_adding_nothing(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    ledger = wt / ".tdd" / "issue-12.md"
    before = ledger.read_bytes()
    fake = _verdict_ends(wt, monkeypatch, step, 2)

    code, out, _ = drive(handed_back=True, fake=fake)

    bailed = [args[:4] for script, args, _, _ in fake.calls if script == "bail.sh"]
    changed = [script for script, args, _, _ in fake.calls
               if args[:1] == ("rerecord-approved",) or script == "add-ledger-step.sh"]
    assert (code, out.splitlines()[-1], bailed, changed, ledger.read_bytes()) == (
        2, "stopped at 3 bailed no-verdict", [("12", "no-verdict", "test-change", "--note-file")], [], before)


def test_6565_a_failing_no_verdict_bail_for_test_change_still_stops_at_3_bailed_no_verdict_with_exit_2(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    fake = _routed(monkeypatch, Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (2, ""),
                                          ("bail.sh", None): (1, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    bailed = [args[:3] for script, args, _, _ in fake.calls if script == "bail.sh"]
    assert (code, out.splitlines()[-1], bailed) == (
        2, "stopped at 3 bailed no-verdict", [("12", "no-verdict", "test-change")])


def test_6484_a_test_change_verdict_that_exits_2_under_a_now_stop_request_stops_with_2_and_runs_no_bail(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)

    class StoppedWhileJudging(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "wait-leaf.sh":
                self.answers[("stop-requested.sh", None)] = (0, "now\n")
            return answer

    fake = _routed(monkeypatch, StoppedWhileJudging(
        wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (2, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    assert (code, [args[:3] for script, args, _, _ in fake.calls if script == "bail.sh"]) == (2, [])


def test_6484_a_test_change_verdict_that_exits_2_under_a_now_stop_request_ends_on_the_stopped_line_naming_it(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)

    class StoppedWhileJudging(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "wait-leaf.sh":
                self.answers[("stop-requested.sh", None)] = (0, "now\n")
            return answer

    fake = _routed(monkeypatch, StoppedWhileJudging(
        wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (2, "")}))

    _, out, _ = drive(handed_back=True, fake=fake)

    assert out.splitlines()[-1] == "stopped at 3 stop-requested.sh exit 0 now"


def test_6484_a_test_change_verdict_exit_outside_0_to_3_stops_at_3_rerecording_nothing(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake = _verdict_ends(wt, monkeypatch, step, 4)

    code, out, _ = drive(handed_back=True, fake=fake)

    approved = [args for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)]
    assert (code, out.splitlines()[-1].startswith("stopped at 3 tests-frozen.sh rerecord-rebased "), approved) == (
        1, True, [])


def test_6484_a_rerecord_rebased_exit_2_that_names_a_case_stops_at_3_and_launches_no_test_change_verdict(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    fake = _routed(monkeypatch, Fake(wt, {("tests-frozen.sh", "rerecord-rebased"): (2, "test_same (%s)\n" % step),
                                          ("stop-requested.sh", None): (3, ""),
                                          ("wait-leaf.sh", "verdict-test-change"): (3, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    launched = [args for script, args, _, _ in fake.calls
                if script == "detach-leaf.sh" and args[1:2] == ("verdict-test-change",)]
    assert (code, out.splitlines()[-1].startswith("stopped at 3 tests-frozen.sh rerecord-rebased "), launched) == (
        2, True, [])


def test_6484_a_rerecord_approved_that_exits_2_stops_at_3_with_no_test_change_comment_and_no_baseline(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake = _verdict_ends(wt, monkeypatch, step, 0)
    fake.answers[("tests-frozen.sh", "rerecord-approved")] = (2, "")

    code, out, _ = drive(handed_back=True, fake=fake)

    commented = [args for script, args, _, _ in fake.calls if script == "comment.sh" and args[1:2] == ("test-change",)]
    started = [args for script, args, _, _ in fake.calls if script == "detach-command.sh" and args[:1] == ("start",)]
    assert (code, "stopped at 3 tests-frozen.sh rerecord-approved " in out, commented, started) == (2, True, [], [])


def test_6484_a_call_resuming_a_waiting_test_change_verdict_that_passed_rerecords_comments_sets_up_and_baselines(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = _verdict_ends(wt, monkeypatch, step, 3)
    drive(handed_back=True, fake=fake)
    first = len(fake.calls)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake.answers[("wait-leaf.sh", "verdict-test-change")] = (0, "")
    fake.answers[("rebase-onto-default.sh", None)] = (3, "")

    code, out, _ = drive(fake=fake)

    then = [(script, tuple(a.strip() for a in args) if script == "tests-frozen.sh" else args[:3])
            for script, args, _, _ in fake.calls[first:]
            if args[:1] == ("rerecord-approved",) or (script == "comment.sh" and args[1:2] == ("test-change",))
            or script == "worktree-setup.sh" or (script == "detach-command.sh" and args[:1] == ("start",))]
    approved = next((i for i, c in enumerate(then) if c[0] == "tests-frozen.sh"), len(then))
    relaunched = [args for script, args, _, _ in fake.calls[first:] if script == "detach-leaf.sh"]
    assert (code, relaunched, then[approved:approved + 4]) == (0, [], [
        ("tests-frozen.sh", ("rerecord-approved", ".tdd/issue-12.md", "--approval", "VERDICT: PASS",
                             "tests/test_one.py::test_same")),
        ("comment.sh", ("12", "test-change", "tests/test_one.py::test_same")),
        ("worktree-setup.sh", ("12",)),
        ("detach-command.sh", ("start", "preflight-fast-12", "sh"))])


def test_6484_a_preflight_that_has_settled_every_named_case_leaves_no_rebased_from_file(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    code, _, _ = drive(handed_back=True, fake=fake)

    approved = [args[-1] for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)]
    assert (code, approved, (wt / ".tdd" / "issue-12-rebased-from").exists()) == (
        0, ["tests/test_one.py::test_same"], False)


@pytest.mark.parametrize("verdict, approved", [(2, 0), (0, 2)], ids=["no verdict", "rerecord-approved fails"])
def test_6484_a_preflight_that_stops_with_a_named_case_unsettled_keeps_the_rebased_from_file(
        drive, monkeypatch, verdict, approved):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake = _verdict_ends(wt, monkeypatch, step, verdict)
    fake.answers[("tests-frozen.sh", "rerecord-approved")] = (approved, "")

    code, _, _ = drive(handed_back=True, fake=fake)

    record = wt / ".tdd" / "issue-12-rebased-from"
    assert (code, record.exists() and record.read_text()) == (2, PRE + "\n")


def test_6484_a_reject_that_names_every_judged_case_keeps_the_rebased_from_file(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "tests/test_one.py::test_same lost an assert\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    record = wt / ".tdd" / "issue-12-rebased-from"
    assert (code, len(added), record.exists() and record.read_text()) == (0, 1, PRE + "\n")

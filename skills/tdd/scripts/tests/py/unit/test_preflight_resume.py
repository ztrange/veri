"""In-process cases for the resume path of veri/preflight.py (PRD 027.2, #4023)."""
import importlib
import os

import pytest
from preflight_resume_support import (
    POST,
    PRE,
    STRAY,
    Fake,
    _further_setup,
    _settled,
    default_branch_is_main,  # noqa: F401
    make_drive,
)

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


def test_4023_a_worktree_holding_a_ledger_after_issue_worktree_is_resumed_without_the_claim(drive):
    code, out, fake = drive(ledger=True)

    assert code == 0
    assert "unlabel-issue.sh" not in fake.names()
    assert fake.call("requirements-preflight.sh")[1][1:] == (".tdd/issue-12.md",)


def test_4023_a_branch_only_origin_held_whose_ledger_appears_with_issue_worktree_is_resumed(drive, monkeypatch):
    wt = drive.wt
    # The branch base travels with origin's run records, as the branch does (#4374).
    carried = {("12", "issue-12-branch-base"): "c" * 40 + "\n"}
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "read",
                        lambda issue, name, cwd: carried.get((str(issue), name)))

    class Recreating(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "issue-worktree.sh":
                (wt / ".tdd" / "issue-12.md").write_text("- [ ] a step\n")
            return super().__call__(name, *args, cwd=cwd, env=env)

    code, out, fake = drive(fake=Recreating(wt))

    assert code == 0
    assert "unlabel-issue.sh" not in fake.names()
    assert len(fake.call("requirements-preflight.sh")[1]) == 2


def test_4023_a_fresh_run_still_claims_and_passes_no_ledger(drive):
    code, out, fake = drive()

    assert code == 0
    assert "unlabel-issue.sh" in fake.names()
    assert len(fake.call("requirements-preflight.sh")[1]) == 1


def _handed_back_calls(fake):
    names = fake.names()
    start = names.index("worktree-setup.sh") + 1
    end = names.index("gh", start)
    return [(c[0], c[1]) for c in fake.calls[start:end]]


@pytest.mark.parametrize("ledger", [True, False], ids=["resume", "fresh"])
def test_4023_a_handed_back_worktree_cleans_rebases_marks_and_rerecords_before_reading_the_body(drive, ledger):
    code, out, fake = drive(ledger=ledger, handed_back=True)

    assert code == 0
    further = _further_setup(fake)
    assert further is not None
    del fake.calls[further - 1]
    calls = _handed_back_calls(fake)
    assert [c[0] for c in calls] == ["resume-clean.sh", "rebase-onto-default.sh", "git", "event.sh", "tests-frozen.sh"]
    assert calls[:1] + calls[2:] == [
        ("resume-clean.sh", ()), ("git", ("rev-parse", "HEAD")),
        ("event.sh", ("resume-rebase", "from=" + PRE, "rebased=" + POST)),
        ("tests-frozen.sh", ("rerecord-rebased", ".tdd/issue-12.md", PRE))]
    env = fake.call("event.sh", "resume-rebase")[3]
    assert (env["VERI_ISSUE"], env["VERI_ACTOR"]) == ("12", "conductor")


def test_4023_a_rebase_that_did_not_move_the_branch_goes_on_with_no_event_and_no_rerecord(drive):
    code, out, fake = drive(ledger=True, handed_back=True, answers={("rebase-onto-default.sh", None): (3, "")})

    assert code == 0
    assert [c[0] for c in _handed_back_calls(fake)] == ["resume-clean.sh", "rebase-onto-default.sh"]


def test_5336_a_resume_rebase_that_conflicted_carries_its_files_and_the_pre_rebase_sha_as_the_last_lines(drive):
    code, out, fake = drive(ledger=True, handed_back=True,
                            answers={("rebase-onto-default.sh", None): (1, "a/one.py\nb/two.md\n")})

    settled = _settled(drive)
    assert code == 0
    assert settled[-3:] == ["conflict=a/one.py", "conflict=b/two.md", "pre_rebase_sha=" + POST]
    assert out.splitlines()[-3:] == settled[-3:]


def test_5336_a_conflicted_resume_rebase_carries_only_the_trimmed_non_empty_file_names(drive):
    code, out, fake = drive(ledger=True, handed_back=True,
                            answers={("rebase-onto-default.sh", None): (1, "\n  a/one.py  \n\n   \n\tb/two.md\n\n")})

    settled = _settled(drive)
    assert code == 0
    assert settled[-3:] == ["conflict=a/one.py", "conflict=b/two.md", "pre_rebase_sha=" + POST]
    assert not [line for line in settled if line.startswith("conflict=") and line != line.strip()]
    assert len([line for line in settled if line.startswith("conflict=")]) == 2


def test_5578_a_resume_rebase_conflicting_only_in_graded_is_settled_with_no_leaf_and_goes_on_as_after_exit_0(drive):
    wt = drive.wt

    class GradedOnly(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "rebase-onto-default.sh" and "--graded-only" not in args:
                self.calls.append(("rebase-onto-default.sh", args, cwd, env))
                return 1, "skills/tdd/GRADED\n", ""
            return super().__call__(name, *args, cwd=cwd, env=env)

    code, out, fake = drive(ledger=True, handed_back=True, fake=GradedOnly(wt))

    settled = _settled(drive)
    assert code == 0
    assert not [line for line in settled + out.splitlines()
                if line.startswith(("conflict=", "pre_rebase_sha="))]
    assert ("event.sh", ("resume-rebase", "from=" + PRE, "rebased=" + POST)) in [(c[0], c[1]) for c in fake.calls]
    assert fake.call("tests-frozen.sh", "rerecord-rebased")[1] == ("rerecord-rebased", ".tdd/issue-12.md", PRE)
    assert fake.call("push-branch.sh")[1][:1] == (LEASE,)


def test_5578_a_resume_rebase_conflict_naming_a_non_graded_file_besides_graded_is_still_carried_to_develop_rebase(drive):
    code, out, fake = drive(ledger=True, handed_back=True,
                            answers={("rebase-onto-default.sh", None): (1, "skills/tdd/GRADED\na/one.py\n")})

    settled = _settled(drive)
    assert code == 0
    assert settled[-3:] == ["conflict=skills/tdd/GRADED", "conflict=a/one.py", "pre_rebase_sha=" + POST]
    assert "event.sh" not in [c[0] for c in _handed_back_calls(fake)]
    assert "tests-frozen.sh" not in [c[0] for c in _handed_back_calls(fake)]


def test_4023_a_rebase_exit_2_stops_preflight_at_3_with_no_later_call(drive):
    code, out, fake = drive(ledger=True, handed_back=True, answers={("rebase-onto-default.sh", None): (2, "")})

    assert (code, out.splitlines()[-1], fake.names()[-1]) == (2, "stopped at 3 rebase-onto-default.sh",
                                                             "rebase-onto-default.sh")


@pytest.mark.parametrize("rerecord, stops", [(3, False), (1, True)])
def test_4023_rerecord_rebased_exit_3_goes_on_and_any_other_failure_stops(drive, rerecord, stops):
    code, out, fake = drive(ledger=True, handed_back=True, answers={("tests-frozen.sh", None): (rerecord, "")})

    assert (code, fake.names()[-1] == "tests-frozen.sh") == ((1, True) if stops else (0, False))


def test_a_setup_command_that_fails_after_the_resume_rebase_stops_at_3_and_starts_no_baseline_suite_6279(drive):
    class SetupFailsOnceRebased(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            rebased = "rebase-onto-default.sh" in self.names()
            code, out, err = super().__call__(name, *args, cwd=cwd, env=env)
            return (1 if rebased and os.path.basename(name) == "worktree-setup.sh" else code), out, err

    code, out, fake = drive(ledger=True, handed_back=True, fake=SetupFailsOnceRebased(drive.wt))

    assert (code, out.splitlines()[-1], "detach-command.sh" in fake.names()) == (
        1, "stopped at 3 worktree-setup.sh 12", False)


def test_a_resume_rebase_that_printed_no_pre_rebase_sha_writes_no_rebase_lease_6423(drive):
    code, out, fake = drive(ledger=True, handed_back=True, answers={("rebase-onto-default.sh", None): (0, "")})

    assert (code, "rebase-onto-default.sh" in fake.names()) == (0, True)
    assert not (drive.wt / ".tdd" / "rebase-lease").exists()


LEASE = "--rebased-from=" + PRE


def test_4023_a_moved_branch_is_pushed_with_the_pinned_lease_after_the_green_fast_tier_and_before_the_full_tier(drive):
    code, out, fake = drive(ledger=True, handed_back=True)

    seq = [(c[0], c[1][:2]) for c in fake.calls]
    fast_wait = seq.index(("detach-command.sh", ("wait", "preflight-fast-12")))
    full_detect = len(seq) - 1 - seq[::-1].index(("detect-test-command.sh", ("--tier", "all")))
    assert code == 0
    assert seq[fast_wait + 1:full_detect] == [("git", ("status", "--porcelain")), ("push-branch.sh", (LEASE,))]


def test_4023_a_branch_the_rebase_did_not_move_is_not_pushed(drive):
    code, out, fake = drive(ledger=True, handed_back=True, answers={("rebase-onto-default.sh", None): (3, "")})

    assert (code, "push-branch.sh" in fake.names()) == (0, False)


def test_4023_a_dirty_tree_before_the_leased_push_stops_at_3_tree_check_with_exit_1_and_no_push(drive):
    code, out, fake = drive(ledger=True, handed_back=True, dirty="?? stray.txt\n")

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 tree-check")
    assert "push-branch.sh" not in fake.names()
    assert fake.calls[-1][:2] == ("git", ("status", "--porcelain"))


@pytest.mark.parametrize("push", [1, 2])
def test_4023_a_failed_leased_push_stops_with_its_code_before_the_full_tier(drive, push):
    code, out, fake = drive(ledger=True, handed_back=True, answers={("push-branch.sh", None): (push, "")})

    assert (code, out.splitlines()[-1], fake.names()[-1]) == (push, "stopped at 3 push-branch.sh " + LEASE,
                                                             "push-branch.sh")


def test_4023_a_resumed_handed_back_run_settles_run_resume_its_stray_paths_and_the_pre_rebase_sha(drive):
    code, out, fake = drive(ledger=True, handed_back=True, answers=STRAY)

    settled = _settled(drive)
    assert code == 0
    assert settled[-4:] == ["run=resume", "stray=src/a.py", "stray=notes.txt", "rebased_from=" + PRE]
    assert out.splitlines()[-len(settled):] == settled


def test_4023_a_fresh_run_settles_run_fresh_with_no_stray_or_rebased_from_line(drive):
    code, out, fake = drive()

    settled = _settled(drive)
    assert (code, settled[-1]) == (0, "run=fresh")
    assert not [line for line in settled if line.startswith(("stray=", "rebased_from="))]


def test_4023_a_rebase_that_did_not_move_the_branch_settles_its_stray_paths_and_no_rebased_from(drive):
    code, out, fake = drive(ledger=True, handed_back=True,
                            answers={**STRAY, ("rebase-onto-default.sh", None): (3, "")})

    assert _settled(drive)[-3:] == ["run=resume", "stray=src/a.py", "stray=notes.txt"]


def test_4023_a_stop_after_resume_clean_prints_its_stray_and_rebased_from_lines_before_the_stopped_at_line(drive):
    code, out, fake = drive(ledger=True, handed_back=True, answers={**STRAY, ("push-branch.sh", None): (1, "")})

    assert out.splitlines()[-4:] == ["stray=src/a.py", "stray=notes.txt", "rebased_from=" + PRE,
                                     "stopped at 3 push-branch.sh " + LEASE]
    assert not (drive.wt / ".tdd" / "issue-12-preflight").exists()


def test_4023_a_worktree_not_handed_back_runs_none_of_the_handed_back_calls(drive):
    code, out, fake = drive(ledger=True)

    ran = [(c[0], c[1][:1]) for c in fake.calls
           if c[0] in ("resume-clean.sh", "rebase-onto-default.sh", "worktree-setup.sh")
           or c[1][:1] in (("resume-rebase",), ("rerecord-rebased",))]
    assert (code, ran) == (0, [("worktree-setup.sh", ("12",))])


def test_5586_a_relaunch_with_restart_pending_makes_no_rebase_call_and_writes_no_resume_rebase_event(drive):
    (drive.wt / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid())

    code, out, fake = drive(ledger=True, handed_back=True)

    assert code == 0
    assert "rebase-onto-default.sh" not in fake.names()
    assert not [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("resume-rebase",)]


def test_6929_a_preflight_that_ends_with_exit_0_has_removed_restart_pending_only_after_its_baseline(drive):
    marker = drive.wt / ".tdd" / "restart-pending"
    marker.write_text("%d\n" % os.getpid())
    held_at_start = []

    class Watching(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:1] == ("start",):
                held_at_start.append(marker.exists())
            return super().__call__(name, *args, cwd=cwd, env=env)

    code, _, fake = drive(ledger=True, handed_back=True, fake=Watching(drive.wt))

    assert (code, "rebase-onto-default.sh" in fake.names(), held_at_start, marker.exists()) == (
        0, False, [True, True], False)


def test_6929_a_preflight_that_exits_3_on_a_wait_slice_running_out_leaves_restart_pending_in_place(drive):
    marker = drive.wt / ".tdd" / "restart-pending"
    marker.write_text("%d\n" % os.getpid())

    code, out, _ = drive(ledger=True, handed_back=True, answers={("detach-command.sh", "wait"): (3, "")})

    assert (code, "waiting on preflight-fast-12" in out.splitlines(), marker.exists()) == (3, True, True)

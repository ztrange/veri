"""In-process cases for the resume path of veri/preflight.py (PRD 027.2, #4023)."""
import importlib
import json
import os
import re

import pytest
from veri import frozen_record, run_dir

PRE = "a" * 40
POST = "b" * 40
LOCKED_FILE = "tests/test_one.py"


@pytest.fixture(autouse=True)
def default_branch_is_main(monkeypatch):
    git = importlib.import_module("veri.preflight").git
    monkeypatch.setattr(git, "default_branch", lambda cwd=None, remote=True: "main")


class Fake:
    """A run_script stand-in: records every call as (script basename, args, cwd, env) and answers from <answers>,
    keyed by (basename, first argument or None) -> (code, stdout)."""

    def __init__(self, wt, answers=None, dirty=""):
        self.wt, self.answers, self.calls, self.dirty = wt, dict(answers or {}), [], dirty

    def __call__(self, name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env))
        if base == "git" and args == ("status", "--porcelain") and cwd == str(self.wt):
            return 0, self.dirty, ""
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "issue-worktree.sh":
            return 0, str(self.wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        if base == "rebase-onto-default.sh":
            return 0, PRE + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, POST + "\n", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    """drive(ledger=False, handed_back=False, answers=None) runs preflight for issue 12 in a worktree a conductor's
    launch made; returns (code, stdout, fake)."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(ledger=False, handed_back=False, answers=None, fake=None, dirty=""):
        if ledger:
            (wt / ".tdd" / "issue-12.md").write_text("- [ ] a step\n")
            # The branch base a fresh launch recorded, where preflight reads it back (#4374).
            with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
                record.write("c" * 40 + "\n")
        if handed_back:
            (wt / ".tdd" / "handed-back").write_text("")
        fake = fake or Fake(wt, answers, dirty)
        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", fake)
        code, out, go.err = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
        return code, out, fake

    go.wt = wt
    return go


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


def _further_setup(fake):
    """The 1-based position of one repeat of the setup call between the rebase and the body read, else None."""
    setup = fake.call("worktree-setup.sh")[:3]
    rebase = fake.names().index("rebase-onto-default.sh")
    body = next(i for i, c in enumerate(fake.calls) if c[0] == "gh" and c[1][-1] == ".body")
    return next((i + 1 for i in range(rebase + 1, body) if fake.calls[i][:3] == setup), None)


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


def test_6484_a_refused_rerecord_launches_one_test_change_verdict_over_every_named_case(drive, monkeypatch):
    wt, base = drive.wt, "c" * 40
    owned = {"add one (RP4) ⟦criterion 1⟧": "tests/test_one.py", "add two ⟦criterion 1⟧": "tests/test_two.py"}
    for step, name in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(name, "test_same", step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("".join("- [x] %s\n" % step for step in owned))
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write(base + "\n")

    class AnyRunner(Fake):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            return super().__call__(name, *args, cwd=cwd, env=env)

    fake = AnyRunner(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, "".join("test_same (%s)\n" % s for s in owned)),
                          ("stop-requested.sh", None): (3, "")})
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script", fake)

    drive(handed_back=True, fake=fake)

    launches = [[os.path.basename(a) for a in args[:3]] + list(args[3:])
                for script, args, _, _ in fake.calls if script == "detach-leaf.sh"]
    assert launches == [["supervise.sh", "verdict-test-change", "run-verdict.sh", "--branch-base", base,
                         "test-change", ".tdd/issue-12-spec.md",
                         "tests/test_one.py::test_same", "tests/test_two.py::test_same"]]


def _finished_step(wt):
    step = "add one ⟦criterion 1⟧"
    (wt / frozen_record.record_path(step)).write_text(
        frozen_record.body_line(LOCKED_FILE, "test_same", step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n" % step)
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    return step


def _refusing(step):
    return {("tests-frozen.sh", "rerecord-rebased"): (1, "test_same (%s)\n" % step),
            ("stop-requested.sh", None): (3, "")}


def _routed(monkeypatch, fake):
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args, cwd=kw.get("cwd"), env=kw.get("env")))
    return fake


def _verdict_ends(wt, monkeypatch, step, code):
    return _routed(monkeypatch, Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (code, "")}))


def test_6484_the_test_change_verdict_leaf_preflight_launches_is_handed_the_runs_issue_number(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    fake = _verdict_ends(wt, monkeypatch, step, 3)

    drive(handed_back=True, fake=fake)

    handed = [(env or {}).get("VERI_ISSUE") for script, args, _, env in fake.calls
              if script == "detach-leaf.sh" and args[1:2] == ("verdict-test-change",)]
    assert handed == ["12"]


def test_6484_the_pre_rebase_sha_is_on_record_when_the_test_change_verdict_is_launched(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    at_launch = []

    class ReadsAtLaunch(Fake):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            if os.path.basename(name) == "detach-leaf.sh":
                record = wt / ".tdd" / "issue-12-rebased-from"
                at_launch.append(record.read_text().split() if record.exists() else None)
            return super().__call__(name, *args, cwd=cwd, env=env)

    fake = ReadsAtLaunch(wt, _refusing(step))
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script", fake)

    drive(handed_back=True, fake=fake)

    assert at_launch == [[PRE]]


def test_6484_a_second_rebase_adds_its_pre_rebase_sha_after_the_earlier_one_on_record(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    earlier = "b" * 40
    (wt / ".tdd" / "issue-12-rebased-from").write_text(earlier + "\n")
    fake = Fake(wt, _refusing(step))
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args))

    drive(handed_back=True, fake=fake)

    assert (wt / ".tdd" / "issue-12-rebased-from").read_text().split() == [earlier, PRE]


def test_6484_a_test_change_verdict_still_running_when_its_wait_slice_ends_exits_3_waiting_on_it(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    fake = Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (3, "")})
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args))

    code, out, _ = drive(handed_back=True, fake=fake)

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-test-change")


def test_6484_a_stop_request_met_while_launching_the_test_change_verdict_ends_in_a_stopped_at_3_line(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    fake = _routed(monkeypatch, Fake(wt, {**_refusing(step), ("stop-requested.sh", None): (0, "now\n")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 stop-requested.sh exit 0 now")


def test_6484_a_test_change_verdict_that_ends_within_its_wait_slice_is_read_in_the_same_call(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake = Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (0, "")})
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args))

    code, out, _ = drive(handed_back=True, fake=fake)

    waited = [args for script, args, _, _ in fake.calls if script == "wait-leaf.sh"]
    assert (waited, code, "waiting on verdict-test-change" in out.splitlines()) == (
        [("verdict-test-change",)], 0, False)


def test_6484_a_worktree_with_no_spec_holds_the_captured_one_when_the_test_change_verdict_is_launched(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    spec = wt / ".tdd" / "issue-12-spec.md"
    at_launch = []

    class Captures(Fake):
        def __call__(self, name, *args, cwd=None, env=None, out=None, **kw):
            if os.path.basename(name) == "detach-leaf.sh":
                at_launch.append(spec.read_text() if spec.exists() else None)
            code, printed, err = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "capture-spec.sh" and args == ("12",):
                printed = "SPEC\n"
            if out is not None:
                with open(os.path.join(cwd or ".", out), "w") as f:
                    f.write(printed)
                printed = ""
            return code, printed, err

    fake = Captures(wt, _refusing(step))
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script", fake)

    drive(handed_back=True, fake=fake)

    assert at_launch == ["SPEC\n"]


def test_6484_a_worktree_holding_a_spec_keeps_it_when_the_test_change_verdict_is_launched(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    spec = wt / ".tdd" / "issue-12-spec.md"
    spec.write_text("HELD\n")
    at_launch = []

    class Captures(Fake):
        def __call__(self, name, *args, cwd=None, env=None, out=None, **kw):
            if os.path.basename(name) == "detach-leaf.sh":
                at_launch.append(spec.read_text())
            code, printed, err = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "capture-spec.sh" and args == ("12",):
                printed = "SPEC\n"
            if out is not None:
                with open(os.path.join(cwd or ".", out), "w") as f:
                    f.write(printed)
                printed = ""
            return code, printed, err

    fake = Captures(wt, _refusing(step))
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script", fake)

    drive(handed_back=True, fake=fake)

    assert at_launch == ["HELD\n"]


def test_6484_a_failing_capture_spec_stops_preflight_at_3_before_the_test_change_verdict_is_launched(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    fake = _routed(monkeypatch, Fake(wt, {**_refusing(step), ("capture-spec.sh", None): (2, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    launched = [args for script, args, _, _ in fake.calls
                if script == "detach-leaf.sh" and args[1:2] == ("verdict-test-change",)]
    assert (code, out.splitlines()[-1].startswith("stopped at 3 capture-spec.sh 12"), launched) == (2, True, [])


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

    assert "rebase-onto-default.sh" in fake.names()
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


STRAY = {("resume-clean.sh", None): (0, " M src/a.py\n?? notes.txt\n")}


def _settled(drive):
    return (drive.wt / ".tdd" / "issue-12-preflight").read_text().splitlines()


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


ONCE = ("resume-clean.sh", "rebase-onto-default.sh", "tests-frozen.sh", "push-branch.sh")


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_4023_called_again_after_an_exit_3_repeats_no_handed_back_call_and_still_reports_their_values(drive, tier):
    first_code, _, first = drive(ledger=True, handed_back=True,
                                 answers={**STRAY, ("detach-command.sh", "wait"): (3, "")} if tier == "fast" else STRAY,
                                 fake=None if tier == "fast" else _waiting_on_full(drive.wt))
    code, out, second = drive(answers=STRAY)

    made = [c[0] for c in first.calls + second.calls]
    assert (first_code, code) == (3, 0)
    assert [made.count(name) for name in ONCE] == [1, 1, 1, 1]
    assert [c for c in second.calls if c[0] == "event.sh"] == []
    assert _settled(drive)[-4:] == ["run=resume", "stray=src/a.py", "stray=notes.txt", "rebased_from=" + PRE]


def _waiting_on_full(wt):
    class FullWaits(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-full-12"):
                self.calls.append(("detach-command.sh", args, cwd, env))
                return 3, "", ""
            return super().__call__(name, *args, cwd=cwd, env=env)
    return FullWaits(wt, STRAY)


def _pid_file(drive, text):
    (drive.wt / ".tdd" / "conductor.pid").write_text(text)


def test_4023_the_wait_record_names_the_conductor_by_the_pid_and_start_time_its_pid_file_held(drive):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    code, _, _ = drive(ledger=True, answers={("detach-command.sh", "wait"): (3, "")})

    record = json.loads((drive.wt / ".tdd" / "issue-12-preflight-wait").read_text())
    assert (code, record["conductor"]) == (3, {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"})


@pytest.mark.parametrize("second", ["222\nTue Nov 17 07:00:00 2026\n", "111\nTue Nov 17 08:00:00 2026\n", ""],
                         ids=["another pid", "another start time", "no pid file"])
def test_4023_called_under_another_conductor_it_discards_the_wait_record_and_starts_from_its_first_call(drive, second):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    drive(ledger=True, answers={("detach-command.sh", "wait"): (3, "")})
    if second:
        _pid_file(drive, second)
    else:
        (drive.wt / ".tdd" / "conductor.pid").unlink()
    code, out, fake = drive()

    assert code == 0
    assert fake.calls[0][:2] == ("git", ("rev-parse", "--is-inside-work-tree"))
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "start"] == [
        "preflight-fast-12", "preflight-full-12"]


def _red(tier, code=1):
    class Red(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-%s-12" % tier):
                self.calls.append(("detach-command.sh", args, cwd, env))
                return code, "1 failed\n", ""
            return super().__call__(name, *args, cwd=cwd, env=env)
    return Red


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_4023_a_red_tier_on_a_resume_stops_with_the_waits_code_and_runs_no_red_suite_path(drive, tier):
    code, out, fake = drive(ledger=True, handed_back=True, fake=_red(tier)(drive.wt))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 detach-command.sh wait")
    assert (fake.calls[-1][0], fake.calls[-1][1][:2]) == (
        "detach-command.sh",
        ("wait", "preflight-%s-12" % tier),
    )
    assert "suite-red-resume.sh" not in fake.names()
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("checkout",)]
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "start"] == [
        "preflight-%s-12" % t for t in ("fast", "full")[:("fast", "full").index(tier) + 1]]
    assert not (drive.wt / ".tdd" / "issue-12-preflight").exists()


@pytest.mark.parametrize("ends", ["green", "red"])
@pytest.mark.parametrize("tier", ["fast", "full"])
def test_a_picked_up_wait_whose_suite_ends_leaves_no_wait_record_6346(drive, tier, ends):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    waiting = (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
               else _waiting_on_full(drive.wt))
    first_code, _, _ = drive(fake=waiting)
    assert (first_code, record.exists()) == (3, True)

    code, _, _ = drive(fake=None if ends == "green" else _red(tier)(drive.wt))

    assert (code, record.exists()) == (0 if ends == "green" else 1, False)


def test_a_picked_up_fast_wait_whose_full_tier_time_is_reused_leaves_no_wait_record_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    first_code, _, _ = drive(answers={("detach-command.sh", "wait"): (3, "")})
    assert (first_code, record.exists()) == (3, True)

    code, _, second = drive(answers={("baseline-full-tier.sh", None): (0, "reuse 40\n")})

    started = [c[1][1] for c in second.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, second.calls[0][1][:2], started, record.exists()) == (
        0, ("wait", "preflight-fast-12"), [], False)


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_a_picked_up_wait_that_runs_out_again_keeps_the_record_for_a_third_call_6346(drive, tier):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    def waiting():
        return (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
                else _waiting_on_full(drive.wt))

    first_code, _, _ = drive(fake=waiting())
    second_code, _, _ = drive(fake=waiting())
    assert (first_code, second_code, record.exists()) == (3, 3, True)

    code, _, third = drive()

    started = [c[1][1] for c in third.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, third.calls[0][0], third.calls[0][1][:2]) == (
        0, "detach-command.sh", ("wait", "preflight-%s-12" % tier))
    assert started == (["preflight-full-12"] if tier == "fast" else [])


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_a_picked_up_wait_whose_suite_gave_no_answer_stops_with_2_and_leaves_no_wait_record_6346(drive, tier):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    waiting = (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
               else _waiting_on_full(drive.wt))
    first_code, _, _ = drive(fake=waiting)
    assert (first_code, record.exists()) == (3, True)

    code, out, _ = drive(fake=_red(tier, code=2)(drive.wt))

    assert (code, out.splitlines()[-1], record.exists()) == (2, "stopped at 3 detach-command.sh wait", False)


@pytest.mark.parametrize("tier, failing, stopped_at", [
    ("fast", "baseline-full-tier.sh", "baseline-full-tier.sh 12 make test"),
    ("full", "full-tier-time.sh", "full-tier-time.sh --record 0 make test"),
], ids=["before the full tier starts", "after the full tier ended"])
def test_a_picked_up_wait_that_is_green_and_then_stopped_by_a_failing_call_leaves_no_wait_record_6346(
        drive, tier, failing, stopped_at):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    waiting = (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
               else _waiting_on_full(drive.wt))
    first_code, _, _ = drive(fake=waiting)
    assert (first_code, record.exists()) == (3, True)

    code, out, second = drive(answers={(failing, None): (2, "")})

    assert second.calls[0][1][:2] == ("wait", "preflight-%s-12" % tier)
    assert (code, out.splitlines()[-1], record.exists()) == (2, "stopped at 3 " + stopped_at, False)


@pytest.mark.parametrize("ends", ["green", "red"])
def test_a_first_call_whose_baseline_suites_end_within_it_leaves_no_wait_record_6346(drive, ends):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, _, fake = drive(fake=None if ends == "green" else _red("fast")(drive.wt))

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, waited, record.exists()) == (
        (0, ["preflight-fast-12", "preflight-full-12"], False) if ends == "green"
        else (1, ["preflight-fast-12"], False))


def test_a_first_call_whose_full_suite_ends_red_after_a_green_fast_one_leaves_no_wait_record_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, _, fake = drive(fake=_red("full")(drive.wt))

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, waited, record.exists()) == (1, ["preflight-fast-12", "preflight-full-12"], False)


def test_a_first_call_whose_fast_suite_is_green_and_full_tier_time_is_reused_leaves_no_wait_record_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, _, fake = drive(answers={("baseline-full-tier.sh", None): (0, "reuse 40\n")})

    ran = [c[1][:2] for c in fake.calls if c[0] == "detach-command.sh"]
    assert (code, ran, record.exists()) == (
        0, [("start", "preflight-fast-12"), ("wait", "preflight-fast-12")], False)


@pytest.mark.parametrize("failing, stopped_at, waits", [
    ("baseline-full-tier.sh", "baseline-full-tier.sh 12 make test", ["preflight-fast-12"]),
    ("full-tier-time.sh", "full-tier-time.sh --record 0 make test", ["preflight-fast-12", "preflight-full-12"]),
], ids=["before the full tier starts", "after the full tier ended"])
def test_a_first_call_whose_fast_suite_is_green_and_then_stopped_by_a_failing_call_leaves_no_wait_record_6346(
        drive, failing, stopped_at, waits):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, out, fake = drive(answers={(failing, None): (2, "")})

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, out.splitlines()[-1], waited, record.exists()) == (2, "stopped at 3 " + stopped_at, waits, False)


@pytest.mark.parametrize("tier, waits", [("fast", ["preflight-fast-12"]),
                                         ("full", ["preflight-fast-12", "preflight-full-12"])], ids=["fast", "full"])
def test_a_first_call_whose_baseline_suite_gave_no_answer_stops_with_2_and_leaves_no_wait_record_6346(
        drive, tier, waits):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, out, fake = drive(fake=_red(tier, code=2)(drive.wt))

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, out.splitlines()[-1], waited, record.exists()) == (
        2, "stopped at 3 detach-command.sh wait", waits, False)


def test_a_first_call_killed_while_it_waits_on_the_fast_suite_leaves_a_wait_record_naming_it_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    class Killed(BaseException):
        pass

    class KilledWaiting(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
                raise Killed
            return super().__call__(name, *args, cwd=cwd, env=env)

    with pytest.raises(Killed):
        drive(fake=KilledWaiting(drive.wt))

    assert (json.loads(record.read_text())["fields"][0] if record.exists() else None) == "fast"


def test_a_first_call_killed_while_it_waits_on_the_full_suite_leaves_a_wait_record_naming_it_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    class Killed(BaseException):
        pass

    class KilledWaiting(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-full-12"):
                raise Killed
            return super().__call__(name, *args, cwd=cwd, env=env)

    with pytest.raises(Killed):
        drive(fake=KilledWaiting(drive.wt))

    assert (json.loads(record.read_text())["fields"][0] if record.exists() else None) == "full"


@pytest.mark.parametrize("answer", [3, 0], ids=["still running", "already ended"])
def test_the_call_after_one_killed_in_the_fast_wait_waits_on_that_suite_and_starts_no_second_one_6346(drive, answer):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")

    class Killed(BaseException):
        pass

    class KilledWaiting(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
                raise Killed
            return super().__call__(name, *args, cwd=cwd, env=env)

    with pytest.raises(Killed):
        drive(ledger=True, handed_back=True, fake=KilledWaiting(drive.wt))

    code, _, second = drive(answers={("detach-command.sh", "wait"): (answer, "")})

    set_up = {"ready-check.sh", "issue-worktree.sh", "worktree-setup.sh", "resume-clean.sh",
              "rebase-onto-default.sh", "requirements-preflight.sh"}
    started = [c[1][1] for c in second.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, second.calls[0][1][:2], set_up & set(second.names()), "preflight-fast-12" in started) == (
        answer, ("wait", "preflight-fast-12"), set(), False)


@pytest.mark.parametrize("answer", [3, 0], ids=["still running", "already ended"])
def test_the_call_after_one_killed_in_the_full_wait_waits_on_that_suite_and_starts_no_second_one_6346(drive, answer):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")

    class Killed(BaseException):
        pass

    class KilledWaiting(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-full-12"):
                raise Killed
            return super().__call__(name, *args, cwd=cwd, env=env)

    with pytest.raises(Killed):
        drive(ledger=True, handed_back=True, fake=KilledWaiting(drive.wt))

    code, _, second = drive(answers={("detach-command.sh", "wait"): (answer, "")})

    set_up = {"ready-check.sh", "issue-worktree.sh", "worktree-setup.sh", "resume-clean.sh",
              "rebase-onto-default.sh", "requirements-preflight.sh"}
    started = [c[1][1] for c in second.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, second.calls[0][1][:2], set_up & set(second.names()), started) == (
        answer, ("wait", "preflight-full-12"), set(), [])


BOTH=pytest.mark.parametrize("ledger", [True, False], ids=["resume", "fresh"])


EXPECTED_EXIT_LINES = {
    True: {
        4: 'leaf-launchable.sh exit 0',
        6: 'ready-check.sh --no-suites exit 0',
        8: 'stop-requested.sh --clear exit 0',
        9: 'worktree-setup.sh 12 exit 0',
        10: 'resume-clean.sh exit 0',
        13: 'event.sh resume-rebase from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa rebased=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb exit 0',
        14: 'tests-frozen.sh rerecord-rebased .tdd/issue-12.md aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        16: 'requirements-preflight.sh <body> .tdd/issue-12.md exit 0',
        17: 'git merge-base --is-ancestor cccccccccccccccccccccccccccccccccccccccc HEAD exit 0',
        24: 'detach-command.sh start preflight-fast-12 sh -c make unit exit 0',
        25: 'detach-command.sh wait preflight-fast-12 --alone make test TESTS=$1 exit 0',
        27: 'push-branch.sh --rebased-from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        30: 'detach-command.sh start preflight-full-12 sh -c make test exit 0',
        31: 'detach-command.sh wait preflight-full-12 --alone make test TESTS=$1 exit 0',
        32: 'full-tier-time.sh --record 0 make test exit 0',
        36: 'refactor-budget.sh 0 exit 0',
        37: 'refactor-budget.sh --issue 0 exit 0',
        38: 'step-budget.sh exit 0',
        39: 'adjudicate.sh --check-budget exit 0',
        40: 'leaf-model.sh develop-red exit 0',
        41: 'leaf-model.sh revise-green exit 0',
        42: 'leaf-model.sh verify-green exit 0',
        43: 'leaf-timeout.sh 1 --full 1 exit 0',
    },
    False: {
        4: 'leaf-launchable.sh exit 0',
        6: 'ready-check.sh --no-suites exit 0',
        8: 'stop-requested.sh --clear exit 0',
        9: 'unlabel-issue.sh 12 exit 0',
        10: 'worktree-setup.sh 12 exit 0',
        11: 'resume-clean.sh exit 0',
        14: 'event.sh resume-rebase from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa rebased=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb exit 0',
        15: 'tests-frozen.sh rerecord-rebased .tdd/issue-12.md aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        17: 'requirements-preflight.sh <body> exit 0',
        18: 'git merge-base HEAD origin/HEAD exit 0',
        25: 'detach-command.sh start preflight-fast-12 sh -c make unit exit 0',
        26: 'detach-command.sh wait preflight-fast-12 --alone make test TESTS=$1 exit 0',
        28: 'push-branch.sh --rebased-from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        31: 'detach-command.sh start preflight-full-12 sh -c make test exit 0',
        32: 'detach-command.sh wait preflight-full-12 --alone make test TESTS=$1 exit 0',
        33: 'full-tier-time.sh --record 0 make test exit 0',
        37: 'refactor-budget.sh 0 exit 0',
        38: 'refactor-budget.sh --issue 0 exit 0',
        39: 'step-budget.sh exit 0',
        40: 'adjudicate.sh --check-budget exit 0',
        41: 'leaf-model.sh develop-red exit 0',
        42: 'leaf-model.sh revise-green exit 0',
        43: 'leaf-model.sh verify-green exit 0',
        44: 'leaf-timeout.sh 1 --full 1 exit 0',
    },
}


@BOTH
def test_4023_every_inner_call_prints_its_name_and_exit_then_its_stdout_and_its_stderr_on_both_paths(
        drive, ledger):
    clean = ("status", "--porcelain")
    valued = {"issue-worktree.sh", "rebase-onto-default.sh", "detect-test-command.sh", "baseline-full-tier.sh"}

    class Marked(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            code, out, _ = super().__call__(name, *args, cwd=cwd, env=env)
            if out or args == clean:
                return code, out, ""
            return code, "OUT<%d>\n" % len(self.calls), "ERR<%d>\n" % len(self.calls)

    fake = Marked(drive.wt)
    code, out, _ = drive(ledger=ledger, handed_back=True, fake=fake)

    lines = out.splitlines()
    # The permission record's two reads (git worktree list, git remote get-url; #4093) are made unprinted, as on 027.1.
    further = _further_setup(fake)
    marked = [i for i, c in enumerate(fake.calls, 1)
              if i != further and c[1] != clean and c[1][:1] not in (("worktree",), ("remote",), ("rev-parse",), ("api",))
              and c[0] not in valued]
    heads = [lines.index("OUT<%d>" % i) for i in marked]
    assert (code, further is not None) == (0, True)
    assert heads == sorted(heads)
    for k, i in enumerate(marked):
        between = lines[(heads[k - 1] + 1 if k else 0):heads[k]]
        shown = [line for line in between if line.endswith(" exit 0")][-1]
        assert EXPECTED_EXIT_LINES[ledger][i - (i > further)] == re.sub(r"\S*veri-preflight-body-\w+", "<body>", shown)
    assert all("ERR<%d>" % i in drive.err for i in marked)


@BOTH
def test_4023_no_detached_runs_output_file_is_printed_on_either_path(drive, ledger):
    for name in ("preflight-fast-12", "preflight-full-12"):
        (drive.wt / ".tdd" / (name + ".out")).write_text("SENTINEL-OUTPUT\n")

    code, out, _ = drive(ledger=ledger, handed_back=True)

    assert (code, "SENTINEL-OUTPUT" in out) == (0, False)


@BOTH
def test_4023_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line_on_either_path(drive, ledger):
    code, out, _ = drive(ledger=ledger, answers={("detach-command.sh", "wait"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on preflight-fast-12")


@BOTH
def test_4023_a_reused_full_tier_time_starts_no_full_tier_run_on_either_path(drive, ledger):
    code, out, fake = drive(ledger=ledger, answers={("baseline-full-tier.sh", None): (0, "reuse 40\n")})

    settled = dict(line.split("=", 1) for line in _settled(drive) if not line.startswith("stray="))
    assert (code, settled["full"], settled["full_tier_mode"]) == (0, "40", "reuse")
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "start"] == ["preflight-fast-12"]


@BOTH
def test_4023_the_settled_file_is_run_state_the_ignore_rule_keeps_out_of_every_commit(drive, tmp_path, ledger):
    import fnmatch
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    drive(ledger=ledger)

    settled = "run=resume" if ledger else "run=fresh"
    written = [os.path.relpath(path, drive.wt) for path in tmp_path.rglob("*")
               if path.is_file() and settled in path.read_text().splitlines()]
    assert written == [".tdd/issue-12-preflight"]
    assert fnmatch.fnmatch(written[0], rule[0]) and not fnmatch.fnmatch(written[0], rule[1].lstrip("!"))


@BOTH
def test_4023_a_stop_handles_no_refusal_on_either_path(drive, ledger):
    code, out, fake = drive(ledger=ledger, handed_back=True, answers={("baseline-full-tier.sh", None): (1, "")})

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 baseline-full-tier.sh 12 make test")
    assert not {"preflight-refused.sh", "classify-bail.sh", "comment.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("bail",)]
    assert not [c for c in fake.calls if c[0] == "gh" and "comments" in " ".join(c[1])]
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("reset",), ("checkout",))]


@BOTH
def test_4023_the_stage_events_are_written_in_the_same_order_on_either_path(drive, ledger):
    code, _, fake = drive(ledger=ledger, handed_back=True)

    lines = [json.loads(line) for line in (drive.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert code == 0
    assert [(line["event"], line["stage"]) for line in lines] == [
        ("stage-start", "preflight"), ("stage-start", "baseline"), ("stage-end", "baseline"),
        ("stage-end", "preflight")]
    assert [c[1][0] for c in fake.calls if c[0] == "event.sh"] == ["resume-rebase"]


def test_4023_a_worktree_not_handed_back_runs_none_of_the_handed_back_calls(drive):
    code, out, fake = drive(ledger=True)

    assert _handed_back_calls(fake) == []


TREE_4337 = "e" * 40


class Recorded(Fake):
    """A Fake whose HEAD^{tree} is TREE_4337 and whose green record answers <green> for `--green`."""

    def __init__(self, wt, green):
        super().__init__(wt)
        self.green = green

    def __call__(self, name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "git" and args == ("rev-parse", "HEAD^{tree}"):
            self.calls.append((base, args, cwd, env))
            return 0, TREE_4337 + "\n", ""
        if base == "baseline-full-tier.sh":
            self.calls.append((base, args, cwd, env))
            return 0, self.green if args[:1] == ("--green",) else "reuse 55\n", ""
        return super().__call__(name, *args, cwd=cwd, env=env)


@pytest.mark.parametrize("green, runs", [("skip\n", False), ("run\n", True), ("", True)])
def test_4337_a_resume_whose_tree_commands_pin_and_lock_match_a_recorded_green_skips_the_baseline_run(
        drive, green, runs):
    fake = Recorded(drive.wt, green)

    code, out, _ = drive(ledger=True, fake=fake)

    asked = [c[1] for c in fake.calls if c[0] == "baseline-full-tier.sh" and c[1][:1] == ("--green",)]
    starts = [c[1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert asked == [("--green", "12", TREE_4337, "make unit", "make test")]
    assert bool(starts) is runs
    assert code == 0


def test_5515_a_resumed_fast_wait_passes_the_alone_command_the_first_call_saved_without_detecting_it_again(drive):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    drive(ledger=True, answers={("detach-command.sh", "wait"): (3, "")})
    code, out, fake = drive()

    wait = next(i for i, c in enumerate(fake.calls) if c[0] == "detach-command.sh" and c[1][:1] == ("wait",))
    detected_alone = [c for c in fake.calls[:wait] if c[0] == "detect-test-command.sh" and "one test file" in c[1]]
    assert (code, fake.calls[wait][1], detected_alone) == (
        0, ("wait", "preflight-fast-12", "--alone", "make test TESTS=$1"), [])


def test_5515_a_resumed_full_wait_passes_the_alone_command_its_pending_record_holds(drive):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    first_code, _, _ = drive(ledger=True, fake=_waiting_on_full(drive.wt))
    code, out, fake = drive()

    waits = [c[1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("wait",)]
    assert (first_code, code, waits) == (3, 0, [("wait", "preflight-full-12", "--alone", "make test TESTS=$1")])


def test_5586_a_relaunch_with_restart_pending_makes_no_rebase_call_and_writes_no_resume_rebase_event(drive):
    (drive.wt / ".tdd" / "restart-pending").write_text("")

    code, out, fake = drive(ledger=True, handed_back=True)

    assert code == 0
    assert "rebase-onto-default.sh" not in fake.names()
    assert not [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("resume-rebase",)]


class TreeFake(Fake):
    def __call__(self, name, *args, cwd=None, env=None):
        if os.path.basename(name) == "git" and args == ("rev-parse", "HEAD^{tree}"):
            self.calls.append(("git", args, cwd, env))
            return 0, "d" * 40 + "\n", ""
        return super().__call__(name, *args, cwd=cwd, env=env)


def test_5912_a_relaunch_at_the_marked_sha_with_a_verify_green_pass_on_it_skips_the_baseline_but_checks_auth_and_push(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("4242\n" + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    started = [c for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    checks = [(c[0], c[1]) for c in fake.calls if c[0] == "ready-check.sh" or c[:2] == ("gh", ("api", "user"))]
    assert (code, "baseline: skip (relaunch at %s)\n" % POST in out, started, checks) == (
        0, True, [], [("gh", ("api", "user")), ("ready-check.sh", ("--no-suites",))])


def test_5912_a_relaunch_whose_head_moved_off_the_marked_sha_runs_the_baseline_despite_a_verify_green_pass_on_it(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("4242\n" + PRE + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    started = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, "baseline: skip" in out, started) == (0, False, ["preflight-fast-12", "preflight-full-12"])


def test_5912_a_relaunch_at_the_marked_sha_whose_journal_holds_only_verify_green_skipped_runs_the_baseline(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verify-green-skipped", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("4242\n" + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    started = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, "baseline: skip" in out, started) == (0, False, ["preflight-fast-12", "preflight-full-12"])


def test_5912_a_relaunch_at_the_marked_sha_whose_verify_green_pass_is_on_another_sha_runs_the_baseline(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "e" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("4242\n" + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    started = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, "baseline: skip" in out, started) == (0, False, ["preflight-fast-12", "preflight-full-12"])


def test_5912_a_relaunch_that_skips_the_baseline_records_the_skip_with_the_sha_in_the_journal(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("4242\n" + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    recorded = [c[1] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("baseline-skipped",)]
    assert (code, recorded) == (0, [("baseline-skipped", "sha=" + POST)])


def test_6484_a_cloud_root_run_has_handed_the_worktree_to_uid_1000_when_the_test_change_verdict_is_launched(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / "src").mkdir()
    (wt / "src" / "app.py").write_text("x = 1\n")
    handed = set()
    missing_at_launch = []

    class OwnersAtLaunch(Fake):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            if os.path.basename(name) == "detach-leaf.sh":
                entries = [wt, wt / "src", wt / "src" / "app.py"]
                missing_at_launch.append([str(path) for path in entries if str(path) not in handed])
            return super().__call__(name, *args, cwd=cwd, env=env)

    fake = OwnersAtLaunch(wt, _refusing(step))
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args))
    monkeypatch.setattr(importlib.import_module("veri.preflight").pinned_scripts, "leaf_user_blocked_at",
                        lambda path, bits: None)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda path, uid, gid, **_: handed.add(str(path)) if uid == 1000 else None)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    drive(handed_back=True, fake=fake)

    assert missing_at_launch == [[]]


def test_6484_a_call_made_while_the_test_change_verdict_runs_only_waits_for_it(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (3, "")})
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args))
    drive(handed_back=True, fake=fake)
    first = len(fake.calls)

    code, out, _ = drive(fake=fake)

    assert (code, out.splitlines()[-1], [c[:2] for c in fake.calls[first:]]) == (
        3, "waiting on verdict-test-change", [("wait-leaf.sh", ("verdict-test-change",))])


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


def test_6484_a_rejected_test_change_adds_one_puts_back_step_carrying_the_reason_before_the_next_unchecked_step(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n- [ ] add four ⟦criterion 1⟧\n" % step)
    reason = "the merge dropped the assert on the total"
    (wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    added = [args[-4:] for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert len(added) == 1, added
    path, where, anchor, text = added[0]
    anchored = [line for line in ledger.read_text().splitlines() if anchor in line]
    case = "tests/test_one.py::test_same"
    marks = " ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case
    said = text.removesuffix(marks)
    assert (path, where, anchored, text.endswith(marks), case in said, reason in said) == (
        ".tdd/issue-12.md", "before", ["- [ ] add three ⟦criterion 1⟧"], True, True, True)


def test_6484_a_reject_naming_two_judged_cases_adds_one_step_for_each_before_the_next_unchecked_step(
        drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("".join("- [x] %s\n" % step for step in owned)
                      + "- [ ] add three ⟦criterion 1⟧\n- [ ] add four ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "%s and %s each lost an assert\nVERDICT: REJECT\n" % tuple(owned.values()))
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    fake = _routed(monkeypatch, Fake(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal),
                                          ("stop-requested.sh", None): (3, ""),
                                          ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    drive(handed_back=True, fake=fake)

    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert len(added) == 1, added
    path, where, anchor, *texts = added[0]
    anchored = [line for line in ledger.read_text().splitlines() if anchor in line]
    marked = [[case for case in owned.values() if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
              for text in texts]
    assert (path, where, anchored, marked) == (
        ".tdd/issue-12.md", "before", ["- [ ] add three ⟦criterion 1⟧"], [[case] for case in owned.values()])


def test_6484_the_step_a_rejected_test_change_adds_is_committed_with_its_added_record_alone_as_a_plan_commit(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    def paths(args):
        return sorted(os.path.relpath(os.path.join(str(wt), path), str(wt)) for path in args[args.index("--") + 1:])

    after = fake.calls[fake.names().index("add-ledger-step.sh") + 1:]
    staged = [paths(args) for script, args, _, _ in after if script == "git" and args[:1] == ("add",)]
    committed = [(args[args.index("-m") + 1].startswith("plan: "), paths(args))
                 for script, args, _, _ in after if script == "git" and args[:1] == ("commit",)]
    both = [".tdd/issue-12-added.md", ".tdd/issue-12.md"]
    assert (staged, committed) == ([both], [(True, both)])


def test_6484_a_failing_add_ledger_step_after_a_reject_stops_at_3_and_commits_nothing(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)
    fake.answers[("add-ledger-step.sh", None)] = (2, "")

    code, out, _ = drive(handed_back=True, fake=fake)

    commits = [args for script, args, _, _ in fake.calls if script == "git" and args[:1] == ("commit",)]
    assert (code, out.splitlines()[-1].startswith("stopped at 3 "), commits) == (2, True, [])


@pytest.mark.parametrize("verb", ["add", "commit"])
def test_6484_a_failing_git_add_or_commit_of_the_put_back_step_stops_at_3(drive, monkeypatch, verb):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)
    fake.answers[("git", verb)] = (1, "")

    code, out, _ = drive(handed_back=True, fake=fake)

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 3 "), "git %s " % verb in last) == (1, True, True)


def test_6484_once_the_step_a_rejected_test_change_adds_is_committed_preflight_sets_up_again_and_baselines(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    code, _, _ = drive(handed_back=True, fake=fake)

    committed = next(i for i, c in enumerate(fake.calls) if c[0] == "git" and c[1][:1] == ("commit",))
    then = [(script, args[:3]) for script, args, _, _ in fake.calls[committed + 1:]
            if script == "worktree-setup.sh" or (script == "detach-command.sh" and args[:1] == ("start",))]
    assert (code, then[:2]) == (0, [
        ("worktree-setup.sh", ("12",)),
        ("detach-command.sh", ("start", "preflight-fast-12", "sh"))])


def test_6484_a_call_resuming_a_waiting_test_change_verdict_that_rejected_commits_the_added_step_then_baselines(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = _verdict_ends(wt, monkeypatch, step, 3)
    drive(handed_back=True, fake=fake)
    first = len(fake.calls)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake.answers[("wait-leaf.sh", "verdict-test-change")] = (1, "")
    fake.answers[("rebase-onto-default.sh", None)] = (3, "")

    code, out, _ = drive(fake=fake)

    def step_of(script, args):
        if script == "add-ledger-step.sh":
            return "add"
        if script == "git" and args[:1] in (("add",), ("commit",)):
            return args[0]
        if script == "worktree-setup.sh":
            return "set up"
        if script == "detach-command.sh" and args[:2] == ("start", "preflight-fast-12"):
            return "baseline"

    then = [s for s in (step_of(script, args) for script, args, _, _ in fake.calls[first:]) if s]
    added = then.index("add") if "add" in then else len(then)
    assert (code, "stopped at" in out, then[added:added + 5]) == (
        0, False, ["add", "add", "commit", "set up", "baseline"])


def test_6484_a_call_after_one_that_settled_a_waited_test_change_verdict_then_stopped_does_not_settle_it_again(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = _verdict_ends(wt, monkeypatch, step, 3)
    drive(handed_back=True, fake=fake)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake.answers[("wait-leaf.sh", "verdict-test-change")] = (1, "")
    fake.answers[("rebase-onto-default.sh", None)] = (3, "")
    fake.answers[("worktree-setup.sh", None)] = (2, "")
    stopped_code, _, _ = drive(fake=fake)
    first = len(fake.calls)
    del fake.answers[("worktree-setup.sh", None)]

    code, _, _ = drive(fake=fake)

    again = [script for script, args, _, _ in fake.calls[first:]
             if script in ("wait-leaf.sh", "add-ledger-step.sh", "bail.sh")]
    assert (stopped_code, code, again) == (2, 0, [])


def test_6484_a_worktree_setup_exit_3_after_a_waited_test_change_verdict_is_settled_goes_on_to_the_baseline(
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
    fake.answers[("worktree-setup.sh", None)] = (3, "")

    code, out, _ = drive(fake=fake)

    started = [args[:2] for script, args, _, _ in fake.calls[first:]
               if script == "detach-command.sh" and args[:2] == ("start", "preflight-fast-12")]
    assert (code, "stopped at" in out, started) == (0, False, [("start", "preflight-fast-12")])


def test_6484_a_reason_of_several_lines_holding_ledger_marks_gives_a_one_line_step_with_only_its_own_marks(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "the total assert is gone ⟦criterion 9⟧\n- [ ] forged ⟦added⟧ ⟂ refactor pending\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    text, = [args[-1] for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    marks = " ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧"
    said = text.removesuffix(marks)
    kept = ["the total assert is gone", "forged"]
    assert (text.endswith(marks), [c for c in "\n\r⟦⟧⟂" if c in said], [w for w in kept if w not in said]) == (
        True, [], [])


def test_6484_a_case_a_reject_does_not_name_is_judged_again_alone_and_its_pass_rerecords_it(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    named, unnamed = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("".join("- [x] %s\n" % step for step in owned)
                                             + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    judged = []

    class RejectsOneThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "detach-leaf.sh":
                judged.append(list(args[args.index(".tdd/issue-12-spec.md") + 1:]))
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            rejecting = len(judged) == 1
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "%s lost an assert\nVERDICT: REJECT\n" % named if rejecting else "VERDICT: PASS\n")
            return int(rejecting), "", ""

    fake = _routed(monkeypatch, RejectsOneThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    marked = [case for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"
              for text in args[3:] for case in owned.values()
              if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
    approved = [case for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)
                for case in args if case in owned.values()]
    assert (code, judged, marked, approved) == (0, [[named, unnamed], [unnamed]], [named], [unnamed])


def test_6484_a_case_whose_id_only_begins_the_id_a_reject_names_is_judged_again_not_given_a_step(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_a",
             "add two ⟦criterion 1⟧": "tests/test_one.py::test_ab"}
    unnamed, named = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("".join("- [x] %s\n" % step for step in owned)
                                             + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    judged = []

    class RejectsOneThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "detach-leaf.sh":
                judged.append(list(args[args.index(".tdd/issue-12-spec.md") + 1:]))
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            rejecting = len(judged) == 1
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "%s lost an assert\nVERDICT: REJECT\n" % named if rejecting else "VERDICT: PASS\n")
            return int(rejecting), "", ""

    fake = _routed(monkeypatch, RejectsOneThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    marked = [case for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"
              for text in args[3:] for case in owned.values()
              if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
    approved = [case for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)
                for case in args if case in owned.values()]
    assert (code, judged, marked, approved) == (0, [[unnamed, named], [unnamed]], [named], [unnamed])


def test_6484_a_reject_whose_reason_names_no_judged_case_by_id_adds_one_step_for_each_of_them(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("".join("- [x] %s\n" % step for step in owned)
                                             + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    verdicts = []

    class RejectsOnceThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            verdicts.append(int(not verdicts))
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "the merge dropped an assert\nVERDICT: REJECT\n" if verdicts[-1] else "VERDICT: PASS\n")
            return verdicts[-1], "", ""

    fake = _routed(monkeypatch, RejectsOnceThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    marked = [[case for case in owned.values() if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
              for script, args, _, _ in fake.calls if script == "add-ledger-step.sh" for text in args[3:]]
    assert (code, marked) == (0, [[case] for case in owned.values()])


def test_6484_a_reject_on_a_ledger_with_no_unchecked_step_adds_the_step_after_its_last_step(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] %s\n- [x] add two ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert len(added) == 1, added
    path, where, anchor, *texts = added[0]
    anchored = [line for line in ledger.read_text().splitlines() if anchor in line]
    marked = [text.endswith(" ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧") for text in texts]
    assert (path, where, anchored, marked) == (
        ".tdd/issue-12.md", "after", ["- [x] add two ⟦criterion 1⟧"], [True])


def test_6484_a_reject_before_an_untagged_next_step_adds_a_step_with_the_locking_steps_criterion(drive, monkeypatch):
    wt = drive.wt
    step = "add two ⟦criterion 2⟧"
    (wt / frozen_record.record_path(step)).write_text(
        frozen_record.body_line(LOCKED_FILE, "test_same", step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] add one ⟦criterion 1⟧\n- [x] %s\n- [ ] add three\n" % step)
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [line for line in ledger.read_text().splitlines() if "⟦puts-back: " in line]
    assert (code, [line.endswith(" ⟦added⟧ ⟦criterion 2⟧") for line in added]) == (0, [True])


def test_6484_a_reject_of_cases_from_two_criteria_before_an_untagged_step_tags_each_added_step_with_its_own(
        drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 2⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 3⟧": "tests/test_two.py::test_other"}
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("".join("- [x] %s\n" % step for step in owned) + "- [ ] add three\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "%s and %s each lost an assert\nVERDICT: REJECT\n" % tuple(owned.values()))
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal),
                                                 ("stop-requested.sh", None): (3, ""),
                                                 ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [line for line in ledger.read_text().splitlines() if "⟦puts-back: " in line]
    tagged = [(case, line.rsplit(" ⟦added⟧ ", 1)[-1]) for line in added
              for case in owned.values() if "⟦puts-back: %s⟧" % case in line]
    assert (code, tagged) == (0, [("tests/test_one.py::test_same", "⟦criterion 2⟧"),
                                  ("tests/test_two.py::test_other", "⟦criterion 3⟧")])


@pytest.mark.parametrize("others, criterion", [
    ("- [x] add one ⟦criterion 3⟧\n- [x] add zero ⟦criterion 2⟧\n", 3), ("", 1)], ids=["first named", "none named"])
def test_6484_a_reject_with_neither_next_nor_locking_step_tagged_adds_a_step_with_the_ledgers_first_criterion_else_1(
        drive, monkeypatch, others, criterion):
    wt = drive.wt
    step = "add two"
    (wt / frozen_record.record_path(step)).write_text(
        frozen_record.body_line(LOCKED_FILE, "test_same", step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] %s\n%s- [ ] add three\n" % (step, others))
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [line for line in ledger.read_text().splitlines() if "⟦puts-back: " in line]
    assert (code, [line.endswith(" ⟦added⟧ ⟦criterion %d⟧" % criterion) for line in added]) == (0, [True])


def test_6484_a_case_an_unticked_puts_back_step_already_names_is_left_out_of_the_judgement(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    repaired, other = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "".join("- [x] %s\n" % step for step in owned)
        + "- [ ] put the check back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n" % repaired)
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    fake = _routed(monkeypatch, Fake(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal),
                                          ("stop-requested.sh", None): (3, ""),
                                          ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    judged = [list(args[args.index(".tdd/issue-12-spec.md") + 1:])
              for script, args, _, _ in fake.calls if script == "detach-leaf.sh"]
    marked = [case for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"
              for text in args[3:] for case in owned.values() if "⟦puts-back: %s⟧" % case in text]
    assert (code, judged, marked) == (0, [[other]], [other])


def test_6484_cases_all_named_by_unticked_puts_back_steps_launch_no_test_change_verdict(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [ ] put the check back ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧ ⟦added⟧ "
        "⟦criterion 1⟧\n" % step)
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    code, _, _ = drive(handed_back=True, fake=fake)

    rerecorded = [args[0] for script, args, _, _ in fake.calls if script == "tests-frozen.sh"]
    launched = [args for script, args, _, _ in fake.calls if script == "detach-leaf.sh"]
    assert (code, "rerecord-rebased" in rerecorded, launched) == (0, True, [])


def test_6484_cases_all_named_by_unticked_puts_back_steps_still_record_the_pre_rebase_sha(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [ ] put the check back ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧ ⟦added⟧ "
        "⟦criterion 1⟧\n" % step)
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    drive(handed_back=True, fake=fake)

    record = wt / ".tdd" / "issue-12-rebased-from"
    assert record.exists() and record.read_text() == PRE + "\n"


def test_6484_a_reject_of_a_case_a_ticked_puts_back_step_names_bails_revise_exhausted_and_adds_no_step(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    case = "tests/test_one.py::test_same"
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [x] put it back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n"
        "- [ ] add three ⟦criterion 1⟧\n" % (step, case))
    reason = "the merge dropped the assert on the total"
    (wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\nVERDICT: REJECT\n")
    notes = []

    class ReadsTheBailNote(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "bail.sh" and "--note-file" in args:
                with open(os.path.join(cwd, args[args.index("--note-file") + 1])) as note:
                    notes.append(note.read())
            return super().__call__(name, *args, cwd=cwd, env=env)

    fake = _routed(monkeypatch, ReadsTheBailNote(
        wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    bails = [args[:4] for script, args, _, _ in fake.calls if script == "bail.sh"]
    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert (code, out.splitlines()[-1], bails, added,
            [(case in note, reason in note) for note in notes]) == (
        1, "stopped at 3 bailed revise-exhausted",
        [("12", "revise-exhausted", "test-change", "--note-file")], [], [(True, True)])


def test_6565_a_failing_bail_sh_after_a_second_reject_still_stops_bailed_revise_exhausted(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [x] put it back ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧ ⟦added⟧ "
        "⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _routed(monkeypatch, Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, ""),
                                          ("bail.sh", None): (7, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    bails = [args[:3] for script, args, _, _ in fake.calls if script == "bail.sh"]
    assert (code, out.splitlines()[-1], bails) == (
        1, "stopped at 3 bailed revise-exhausted", [("12", "revise-exhausted", "test-change")])


def test_6484_a_reject_leaving_unnamed_a_case_with_a_ticked_puts_back_step_does_not_bail_and_judges_it_again(
        drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    named, unnamed = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "".join("- [x] %s\n" % step for step in owned)
        + "- [x] put it back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n" % unnamed
        + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    verdicts = []

    class RejectsOneThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            verdicts.append(int(not verdicts))
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "%s lost an assert\nVERDICT: REJECT\n" % named if verdicts[-1] else "VERDICT: PASS\n")
            return verdicts[-1], "", ""

    fake = _routed(monkeypatch, RejectsOneThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    bails = [args for script, args, _, _ in fake.calls if script == "bail.sh"]
    approved = [case for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)
                for case in args if case in owned.values()]
    assert (code, bails, approved) == (0, [], [unnamed])


def test_6484_the_put_back_step_goes_before_the_next_handed_out_step_past_open_full_suite_and_human_owed_ones(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    owed = ["- [ ] run the whole suite ⟦full-suite⟧ ⟦criterion 1⟧",
            "- [ ] rotate the key ⟦human-owed⟧ ⟦criterion 1⟧"]
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("".join(line + "\n" for line in ["- [x] " + step, *owed, "- [ ] add three ⟦criterion 1⟧"]))
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    opened = [line for line in ledger.read_text().splitlines() if line.startswith("- [ ] ")]
    assert (code, ["⟦puts-back: " in line for line in opened], opened[:2]) == (0, [False, False, True, False], owed)


def test_6484_a_reject_naming_a_case_id_that_holds_regex_metacharacters_names_that_case_alone():
    named_cases = importlib.import_module("veri.preflight_test_change").named_cases
    literal, fits_as_pattern = "tests/test_one.py::test_x[a.b]", "tests/test_one.py::test_xa"
    reason = "%s lost an assert\nVERDICT: REJECT\n" % literal

    assert named_cases(reason, [literal, fits_as_pattern]) == [literal]


@pytest.mark.parametrize("below", [(), ("skills", "deep")], ids=["worktree", "below"])
def test_6664_a_second_call_from_the_runs_worktree_resumes_the_recorded_baseline_wait(
        monkeypatch, run_cli, tmp_path, below):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "conductor.pid").write_text("4321\nstarted\n")
    gitdir = tmp_path / ".git" / "worktrees" / "12"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    (wt / ".git").write_text("gitdir: %s\n" % gitdir)
    inside = wt.joinpath(*below)
    inside.mkdir(parents=True, exist_ok=True)

    def call_from(directory):
        fake = Fake(wt, {("detach-command.sh", "wait"): (3, "")})
        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", fake)
        code, out, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(directory))
        return (code, out.splitlines()[-1]), fake

    first, _ = call_from(tmp_path)
    assert first == (3, "waiting on preflight-fast-12")

    second, fake = call_from(inside)

    assert [(name, args[:2], cwd) for name, args, cwd, _ in fake.calls] == [
        ("detach-command.sh", ("wait", "preflight-fast-12"), str(wt))]
    assert second == call_from(tmp_path)[0]


@pytest.mark.parametrize("below", [(".tdd", "wt", "12"), (".tdd", "wt", "12", "skills"), ("skills", "deep")],
                         ids=["worktree", "below-worktree", "below-main"])
def test_6664_with_no_wait_recorded_a_call_from_below_the_main_tree_runs_as_from_the_main_tree(
        monkeypatch, run_cli, tmp_path, below):
    preflight = importlib.import_module("veri.preflight")

    def call_from(main, parts):
        wt = main / ".tdd" / "wt" / "12"
        (wt / ".tdd").mkdir(parents=True)
        (wt / ".tdd" / "conductor.pid").write_text("4321\nstarted\n")
        gitdir = main / ".git" / "worktrees" / "12"
        gitdir.mkdir(parents=True)
        (gitdir / "commondir").write_text("../..\n")
        (wt / ".git").write_text("gitdir: %s\n" % gitdir)
        directory = main.joinpath(*parts)
        directory.mkdir(parents=True, exist_ok=True)
        fake, made = Fake(wt), []

        def normal(text):
            text = re.sub(r"\S*veri-preflight-body-\w+", "<body>", str(text))
            return text.replace(os.path.realpath(main), "<main>")

        def run_script(name, *args, cwd=None, env=None):
            made.append((os.path.basename(name), tuple(normal(a) for a in args),
                         normal(os.path.realpath(cwd or os.getcwd()))))
            return fake(name, *args, cwd=cwd, env=env)

        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
        code, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(directory))
        return code, made, (directory / ".tdd" / "wt").exists() and directory != main

    expected = call_from(tmp_path / "from-main", ())
    observed = call_from(tmp_path / "from-below", below)

    assert observed == expected

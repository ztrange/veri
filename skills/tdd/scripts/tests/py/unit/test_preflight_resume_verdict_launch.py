"""In-process cases for veri/preflight.py launching the test-change verdict after a refused rerecord (#6484)."""
import importlib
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
from veri import frozen_record, run_dir

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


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

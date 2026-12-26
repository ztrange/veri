"""In-process cases for veri/dispatch.py, the module dispatch.sh is a shim over."""
import contextlib
import importlib
import json
import os
import subprocess
import sys
import types
from datetime import datetime

import pytest

from dispatch_world import FakeWorld

_USAGE_LINE = "usage: dispatch.sh [--target <N>]  (N a whole number >= 0; --target 0 holds dispatch: keeps watching and reporting exits, launches nothing; with no --target, N and the launch order come from .tdd/role-dev.state in the main working tree (.tdd/role-dev-<lane>.state under a VERI_LABEL of ready-for-agent:<lane>): its last n= line (a whole number, or auto: floor((T - W_other)/d), at least 1, at most live + the launchable queue), overridden by an unexpired timed-n line, and each override line pulls the issue it names to the front; exit 2 if that file is unreadable, has no n= line, or has a malformed n=, timed-n or override line; at its first poll, then at most once per VERI_RELEASE_PARKS_INTERVAL seconds (default 300), it releases, as release-issue.sh does, each parked issue whose Blocked by: issues have all closed; a transient queue-read failure is retried until VERI_DISPATCH_TRANSIENT_BOUND seconds (default 300) of consecutive failed reads, any other failed queue read, save a rate limit, exits 2)\n"

_OVERLAP = ("skills/tdd/scripts/veri/dispatch.py", "https://github.com/o/r/pull/90")


def _tick(live, gone=True, alive=()):
    """One poll of a world whose run 7 closes with a Done comment; <gone>: it has no worktree (yet or any more)."""
    return {"live": live, "queue": ["12"], "closing": {"7": "done 7 https://github.com/o/r/pull/9"},
            "alive": list(alive), **({"no_worktree": ["7"]} if gone else {})}

# The author fields of a comment github.trusted_comment trusts: veri's own exit comments carry them (#3969).
_OWNER = {"author_association": "OWNER", "user": {"login": "veri-operator"}}


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


@pytest.fixture(autouse=True)
def no_unfaked_process_listing(monkeypatch, dispatch):
    real_run = dispatch.subprocess.run

    def run(argv, *args, **kw):
        if list(argv) == ["ps", "-axo", "args="]:
            raise AssertionError("unfaked queued_merges call: the case reads the real process table")
        return real_run(argv, *args, **kw)

    monkeypatch.setattr(dispatch.subprocess, "run", run)


@pytest.fixture(autouse=True)
def target_repo_o_r(monkeypatch, dispatch):
    """The dispatch's target repo is o/r, the owner/repo every case's PR urls name unless it says otherwise (#3877).
    Returns the real target_repo, for the case that pins where it reads the repo."""
    real = dispatch.target_repo
    monkeypatch.setattr(dispatch, "target_repo", lambda: "o/r")
    return real


@pytest.fixture(autouse=True)
def no_release_of_ready_parks(monkeypatch, dispatch):
    monkeypatch.setattr(dispatch, "release_ready_parks", lambda *args, **kw: [], raising=False)


@pytest.fixture(autouse=True)
def every_issue_open(monkeypatch, dispatch):
    monkeypatch.setattr(dispatch, "issue_states", lambda issues: {issue: "OPEN" for issue in issues}, raising=False)


def test_main_with_no_target_prints_the_usage_line_on_stderr_and_exits_2(run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_no_target_and_an_unreadable_role_dev_state_exits_2_naming_the_file_and_launches_nothing(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd" / "role-dev.state").mkdir(parents=True)
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_max_and_no_target_and_an_unreadable_role_dev_state_exits_2_naming_the_file_and_launches_nothing(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd" / "role-dev.state").mkdir(parents=True)
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, ["--max", "100"])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_no_target_exits_2_on_no_n_line_when_the_role_dev_state_file_vanishes_after_the_readability_check_issue_3708(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text("n=1\n")
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.role_state, "read_lines", lambda role, lane=None: None)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert "no n= line" in err


class _StopWaiting(Exception):
    pass


def test_main_with_fewer_live_conductors_than_target_launches_the_first_queued_issue_silently_and_keeps_waiting(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"]})

    code = dispatch.main(["--target", "2"], world=world)

    assert (world.launched, world.waits, code, "".join(world.said)) == (["12"], 1, None, "")


def test_main_with_max_exits_3_printing_nothing_once_that_many_seconds_pass_with_no_closing_line_and_launches_and_signals_nothing(
        dispatch):
    steady = {"live": ["5"], "queue": ["12"]}
    world = FakeWorld(steady, steady, steady, steady, steady)

    code = dispatch.main(["--target", "1", "--max", "100"], world=world)

    assert (code, "".join(world.said), "".join(world.complained), world.launched) == (3, "", "", [])


def test_main_with_max_ends_with_a_closing_line_reached_before_the_deadline_and_its_exit_code_not_the_bounded_exit_3(
        dispatch):
    world = FakeWorld(_tick(["7"], gone=False), _tick([], gone=False), _tick([], gone=False))

    code = dispatch.main(["--target", "1", "--max", "1000"], world=world)

    assert (code, "".join(world.said)) == (0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_with_max_reports_in_a_later_call_the_closing_line_of_a_run_the_earlier_call_launched_that_ended_in_between(
        dispatch):
    earlier = FakeWorld({"queue": ["7"]}, *({"live": ["7"], "queue": []} for _ in range(3)))
    assert dispatch.main(["--target", "1", "--max", "100"], world=earlier) == 3

    later = FakeWorld(_tick([], gone=False), notified=earlier.notified_lines, logged=earlier.logged)
    code = dispatch.main(["--target", "1", "--max", "100"], world=later)

    assert (earlier.launched, code, "".join(later.said)) == (["7"], 0, "done 7 https://github.com/o/r/pull/9\n")


@pytest.mark.parametrize("bad", [["0"], ["-5"], ["1.5"], ["abc"], []], ids=["zero", "negative", "fraction", "word", "missing"])
def test_main_with_max_not_a_whole_number_above_zero_exits_2_before_any_launch_with_the_usage_line(dispatch, bad):
    world = FakeWorld({"live": [], "queue": ["12"]})

    code = dispatch.main(["--target", "1", "--max", *bad], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


def test_main_with_max_and_no_target_takes_n_from_the_role_dev_state_last_n_line_re_read_each_poll(dispatch):
    one = {"live": ["5"], "queue": ["12", "15"], "role_state": ["n=1"]}
    two = {"live": ["5"], "queue": ["12", "15"], "role_state": ["n=1", "n=2"]}
    full = {"live": ["5", "12"], "queue": ["15"], "role_state": ["n=1", "n=2"]}
    world = FakeWorld(one, two, full, full, full)

    code = dispatch.main(["--max", "100"], world=world)

    assert (code, world.launched) == (3, ["12"])


def test_main_with_max_and_no_target_launches_the_issue_a_role_dev_state_override_names_before_the_first_solvable_issue(dispatch):
    state = ["n=2", "override dev-1 2026-11-07T10:00:00 take #15 first"]
    full = {"live": ["5", "15"], "queue": ["12"], "role_state": state}
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"], "role_state": state}, full, full)

    code = dispatch.main(["--max", "100"], world=world)

    assert (code, world.launched) == (3, ["15"])


@pytest.mark.parametrize("argv", [["--target", "1", "--max", "100"], ["--max", "100", "--target", "1"]], ids=["target-first", "max-first"])
def test_main_with_target_and_max_takes_n_from_target_not_from_the_role_dev_state_n_line(dispatch, argv):
    before = {"live": [], "queue": ["12", "15"], "role_state": ["n=3"]}
    after = {"live": ["12"], "queue": ["15"], "role_state": ["n=3"]}
    world = FakeWorld(before, after, after, after)

    code = dispatch.main(argv, world=world)

    assert (code, world.launched) == (3, ["12"])


def test_main_with_no_target_applies_the_n_a_wait_changed_in_role_dev_state_at_the_second_slot_decision(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": ["n=1"]},
                      {"live": ["5"], "queue": ["12"], "role_state": ["n=1", "n=2"]})

    dispatch.main([], world=world)

    assert (world.launched, world.waits) == (["12"], 2)


def test_main_with_no_target_applies_the_n_of_a_role_dev_state_timed_n_change_whose_expiry_has_not_passed(dispatch):
    lines = ["n=1", "timed-n dev-1 2026-11-07T10:00:00 2 until 2026-11-07T11:00:00"]
    world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": lines,
                       "clock": datetime(2026, 11, 7, 10, 30).timestamp()})

    dispatch.main([], world=world)

    assert world.launched == ["12"]


def test_main_with_no_target_keeps_the_n_line_in_force_once_a_role_dev_state_timed_n_change_has_expired(dispatch):
    lines = ["n=1", "timed-n dev-1 2026-11-07T10:00:00 2 until 2026-11-07T11:00:00"]

    def decide(at):
        world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": lines, "clock": at.timestamp()})
        dispatch.main([], world=world)
        return world.launched

    assert (decide(datetime(2026, 11, 7, 10, 30)), decide(datetime(2026, 11, 7, 11, 30))) == (["12"], [])


def test_main_with_no_target_does_not_apply_an_expired_role_dev_state_timed_n_change_lowering_the_n_line(dispatch):
    lines = ["n=2", "timed-n dev-1 2026-11-07T10:00:00 1 until 2026-11-07T11:00:00"]
    world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": lines,
                       "clock": datetime(2026, 11, 7, 11, 30).timestamp()})

    dispatch.main([], world=world)

    assert world.launched == ["12"]


def test_main_with_no_target_launches_the_issue_a_role_dev_state_override_names_before_the_first_solvable_issue(dispatch):
    world = FakeWorld({"queue": ["12", "15"], "role_state": ["n=1", "override dev-1 2026-11-07T10:00:00 take #15 first"]})

    dispatch.main([], world=world)

    assert world.launched == ["15"]


def test_main_with_no_target_ignores_a_role_dev_state_override_naming_an_issue_not_among_the_solvable_ones_and_launches_the_next_override_issue(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"],
                       "role_state": ["n=1",
                                      "override dev-1 2026-11-07T10:00:00 take #99 first",
                                      "override dev-2 2026-11-07T10:01:00 take #15 first"]})

    dispatch.main([], world=world)

    assert world.launched == ["15"]


def test_main_without_a_queued_merges_fake_fails_naming_the_unfaked_call_issue_3435(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", lambda: (_ for _ in ()).throw(_StopWaiting), raising=False)

    with pytest.raises(AssertionError, match="unfaked queued_merges call"):
        dispatch.main(["--target", "1"])


def test_main_with_a_queued_merges_fake_runs_under_the_guard_and_reaches_the_faked_wait_issue_3435(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    waits = []

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert waits == [1]


def test_launch_runs_run_conductor_through_detach_leaf_appending_its_output_to_the_conductor_log_with_stdin_from_dev_null(
        monkeypatch, tmp_path, dispatch):
    import os
    import subprocess
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(dispatch.__file__)))
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-12.log"
    log.write_bytes(b"earlier\n")
    calls = []

    def popen(argv, stdin=None, stdout=None, stderr=None, **kw):
        calls.append((list(argv), stdin, stdout is stderr))
        stdout.write(b"conductor output\n")
        stdout.flush()

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.subprocess, "Popen", popen)

    dispatch.launch("12")

    assert (calls[:1], log.read_bytes()) == (
        [([os.path.join(scripts, "detach-leaf.sh"), os.path.join(scripts, "run-conductor.sh"), "12"],
          subprocess.DEVNULL, True)],
        b"earlier\nconductor output\n")


def test_launch_also_starts_restart_conductor_through_detach_leaf_appending_to_restart_log_with_stdin_from_dev_null_issue_3344(
        monkeypatch, tmp_path, dispatch):
    import os
    import subprocess
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(dispatch.__file__)))
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "restart-12.log"
    log.write_bytes(b"earlier\n")
    calls = []

    def popen(argv, stdin=None, stdout=None, stderr=None, **kw):
        calls.append((list(argv), stdin, stdout, stderr))
        if stdout is not None and getattr(stdout, "name", None) == str(log):
            stdout.write(b"watcher output\n")
            stdout.flush()

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.subprocess, "Popen", popen)

    dispatch.launch("12")

    want = [os.path.join(scripts, "detach-leaf.sh"), os.path.join(scripts, "restart-conductor.sh"), "12"]
    restarts = [c for c in calls if c[0] == want]
    assert ([(c[1], c[2] is c[3]) for c in restarts], log.read_bytes()) == (
        [(subprocess.DEVNULL, True)], b"earlier\nwatcher output\n")


def test_launch_raises_and_starts_no_restart_conductor_when_the_run_conductor_launch_fails_issue_3344(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    scripts_called = []

    def popen(argv, **kw):
        scripts_called.append(argv[1].rsplit("/", 1)[-1])
        raise OSError("exec failed")

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.subprocess, "Popen", popen)

    with pytest.raises(OSError):
        dispatch.launch("12")

    assert scripts_called == ["run-conductor.sh"]


def test_main_with_target_or_more_live_conductors_launches_nothing_and_signals_no_process_while_it_keeps_waiting(
        monkeypatch, capsys, dispatch, tmp_path):
    import os
    launches = []
    waits = []
    signals = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))  # the queueing rule's state file (#4455)

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5", "7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12", "15"], raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(os, "kill", lambda pid, sig: signals.append((pid, sig)))

    try:
        code = dispatch.main(["--target", "2"])
    except _StopWaiting:
        code = None

    assert (launches, signals, waits, code, capsys.readouterr().out) == ([], [], [1], None, "")


def test_main_launches_the_next_issue_only_once_the_previous_launch_has_its_ledger_under_the_main_working_tree(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12", "15", "18", "19"], "no_ledger": ["12"]},
                      {"live": ["5"], "queue": ["15", "18", "19"], "no_ledger": ["12"]},
                      {"live": ["5"], "queue": ["15", "18", "19"]})

    dispatch.main(["--target", "3"], world=world)

    assert world.launched_at_wait == [["12"], ["12"], ["12", "15"]]


def test_main_appends_one_launched_line_with_the_local_iso_time_to_dispatch_log_under_the_main_working_tree_per_launch(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    waits = []
    launched = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-07T10:30:00", raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [i for i in ["12", "15"] if i not in launched], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: launched.append(issue) or (tmp_path / ".tdd" / "wt" / issue / ".tdd").mkdir(parents=True)
                        or (tmp_path / ".tdd" / "wt" / issue / ".tdd" / f"issue-{issue}.md").write_text("x"),
                        raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "2"])

    assert (tmp_path / ".tdd" / "dispatch.log").read_text() == (
        "launched 12 2026-11-07T10:30:00\nlaunched 15 2026-11-07T10:30:00\n")


def test_main_prints_done_with_the_pr_url_from_the_last_comment_heading_and_exits_0_when_a_live_conductor_exits(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment",
                        lambda issue: "### ✅ Done — https://github.com/o/r/pull/9\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_prints_bail_and_exits_0_when_a_live_conductor_exits_and_its_last_comment_is_a_bail(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### ⛔ Bailed\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "bail 7\n")


def test_main_prints_silent_exit_and_exits_0_when_a_live_conductor_exits_and_its_last_comment_is_neither_done_nor_bailed(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) > 6:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "silent-exit 7\n")


def test_main_prints_no_exit_line_and_keeps_looping_when_a_seen_run_with_a_worktree_is_absent_for_one_pass_then_live_again_issue_3516(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], [], ["7"]]
    waits = []
    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == ("looping", "")


def test_main_prints_no_exit_line_when_a_seen_run_is_absent_for_several_passes_spanning_under_30_seconds_then_live_again_issue_3516(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], [], [], [], [], ["7"]]
    waits = []
    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 5
        if len(waits) == 7:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == ("looping", "")


def test_main_prints_no_exit_line_on_the_first_pass_of_a_new_absence_when_the_run_came_back_live_after_an_earlier_absence_over_30_seconds_old_issue_3516(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], [], ["7"], []]
    waits = []
    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) == 4:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == ("looping", "")


def test_main_prints_no_exit_line_and_keeps_looping_when_an_absent_run_has_a_restart_pending_marker_in_its_worktree_issue_3370(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending").write_text("")
    lives = [["7"], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == ("looping", "")


def test_main_launches_nothing_on_any_tick_across_a_restart_of_one_of_two_slot_holding_runs_at_target_2_issue_3495(
        dispatch):
    restarting = {"restarting": ["7"], "worktrees": ["7"], "queue": ["12"]}
    world = FakeWorld({"live": ["5", "7"], **restarting}, {"live": ["5"], **restarting}, {"live": ["5", "7"], **restarting})

    dispatch.main(["--target", "2"], world=world)

    assert (world.launched, world.waits) == ([], 3)


def test_main_launches_nothing_on_the_tick_where_a_run_seen_live_is_restarting_beside_one_live_run_at_target_2_issue_3495(
        dispatch):
    restarting = {"restarting": ["7"], "worktrees": ["7"], "queue": ["12"]}
    world = FakeWorld({"live": ["5", "7"], **restarting}, {"live": ["5"], **restarting})

    dispatch.main(["--target", "2"], world=world)

    assert (world.launched, world.waits) == ([], 2)


def test_main_launches_exactly_one_at_target_3_beside_a_live_run_with_a_leftover_marker_and_a_never_seen_restarting_run_issue_3495(
        dispatch):
    restarting = {"restarting": ["7", "9"], "worktrees": ["7", "9"]}
    world = FakeWorld({"live": ["7"], "queue": ["12", "15"], **restarting},
                      {"live": ["7", "12"], "queue": ["15"], **restarting},
                      {"live": ["7", "12"], "queue": ["15"], **restarting})

    code = dispatch.main(["--target", "3"], world=world)

    assert (code, world.said, world.launched) == (None, [], ["12"])

    contrast = FakeWorld({"live": ["5", "7", "8"], "queue": ["12", "15"]},
                         {"live": ["5"], "queue": ["12", "15"], "no_worktree": ["8"], "restarting": ["7"], "worktrees": ["7"]})

    code = dispatch.main(["--target", "3"], world=contrast)

    assert (code, contrast.said, contrast.launched) == (None, [], ["12"])


def test_main_prints_silent_exit_when_an_absent_run_has_a_restart_pending_marker_naming_a_dead_restarter_issue_3370(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending").write_text("4242\n")
    lives = [["7"], []]

    def dead(pid, sig):
        raise ProcessLookupError(pid)

    monkeypatch.setattr(dispatch.os, "kill", dead)
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    waits = []
    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) > 8:
            raise _StopWaiting

    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "silent-exit 7\n")


def test_main_reports_a_deferred_run_once_its_restart_marker_goes_stale_after_several_deferral_passes_issue_3370(
        monkeypatch, capsys, tmp_path, dispatch):
    marker = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    marker.parent.mkdir(parents=True)
    marker.write_text("")
    lives = [["7"], []]
    waits = []
    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) == 3:
            marker.write_text("4242\n")
        if len(waits) > 12:
            raise _StopWaiting

    def kill(pid, sig):
        raise ProcessLookupError(pid)

    monkeypatch.setattr(dispatch.os, "kill", kill)
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "silent-exit 7\n")


@pytest.mark.parametrize("content", ["", "4242\n"])
def test_main_prints_stalled_for_a_deferred_run_whose_restart_marker_never_clears_once_the_stall_window_passes_issue_3370(
        monkeypatch, capsys, tmp_path, dispatch, content):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text(content)
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_prints_no_stalled_line_for_a_stall_window_old_run_dir_with_a_dead_conductor_whose_issue_is_closed_issue_3551(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "issue_states", lambda issues: {issue: "CLOSED" for issue in issues}, raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == ("looping", "")


def test_main_still_prints_stalled_for_a_stall_window_old_dead_conductor_run_dir_of_an_open_issue_beside_a_closed_issues_one_issue_3551(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    for issue in ("9", "7"):
        tdd = tmp_path / ".tdd" / "wt" / issue / ".tdd"
        tdd.mkdir(parents=True)
        (tdd / "restart-pending").write_text("")
        events = tdd / "events.jsonl"
        events.write_text('{"event": "leaf-start"}\n')
        os.utime(events, (1000, 1000))
    lives = [["7", "9"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "issue_states",
                        lambda issues: {issue: "CLOSED" if issue == "9" else "OPEN" for issue in issues}, raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_exits_2_naming_the_failure_on_stderr_when_the_stall_check_issue_read_has_no_answer_issue_3551(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def unreadable(issues):
        raise dispatch.github.NoAnswer(None, "gh exploded")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "issue_states", unreadable, raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    captured = capsys.readouterr()
    assert (code, "gh exploded" in captured.err, captured.out) == (2, True, "")


def test_main_exits_2_naming_the_issue_states_read_when_it_is_rate_limited_without_waiting_for_the_reset_issue_3582(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def unreadable(issues):
        raise dispatch.github.NoAnswer(None, "gh: API rate limit exceeded for user ID 1. (HTTP 403)")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "issue_states", unreadable, raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.watch_runs.github, "rate_limit_reset", lambda run: 10 ** 9)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    captured = capsys.readouterr()
    assert (code, "reading issue states failed: gh: API rate limit exceeded" in captured.err, captured.out) == (2, True, "")


def test_main_prints_silent_exit_and_exits_0_when_a_live_conductor_exits_and_its_issue_has_no_comments_issue_3418(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) > 6:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *a, **kw: "[]", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None
    except IndexError:
        code = "IndexError"

    assert (code, capsys.readouterr().out) == (0, "silent-exit 7\n")


def test_main_exits_2_naming_the_vanished_run_and_prints_no_closing_line_when_a_live_conductor_exits_leaving_no_worktree(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick([]), _tick([]))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (2, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_does_not_exit_2_vanished_and_keeps_watching_when_the_worktree_and_conductor_are_back_after_the_grace_wait_issue_3635(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick([]), _tick(["7"], gone=False), _tick(["7"], gone=False),
                      _tick(["7"], gone=False))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])


@pytest.mark.parametrize("ticks, expected", [
    ([_tick(["7"]), _tick([]), _tick([]), _tick([], gone=False), _tick([], gone=False)],
     (0, ["done 7 https://github.com/o/r/pull/9\n"], [])),
    ([_tick(["7"]), _tick([]), _tick([]), _tick(["7"])],
     (2, [], ["run 7 vanished: no worktree left behind\n"])),
    ([_tick(["7"]), _tick([]), _tick([]), _tick([], gone=False), _tick([]), _tick([]), _tick([], gone=False)],
     (None, [], [])),
], ids=["worktree-back-conductor-gone", "conductor-live-worktree-absent", "recovered-then-gone-again"])
def test_main_exits_2_vanished_after_the_grace_wait_only_while_the_worktree_stays_absent_and_regrants_grace_after_recovery_issue_3635(
        dispatch, ticks, expected):
    world = FakeWorld(*ticks)

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == expected


def test_main_still_exits_2_vanished_when_the_worktree_is_still_absent_at_the_recheck_after_the_grace_wait_issue_3635(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick([]), _tick(["7"]))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (2, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_does_not_exit_2_vanished_and_keeps_watching_across_polls_while_the_run_conductor_process_is_alive_in_preflight_with_no_worktree_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([], alive=["7"]) for _ in range(7)))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])


def test_main_launches_nothing_at_target_1_while_a_seen_run_is_in_preflight_with_its_conductor_process_alive_and_no_worktree_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([], alive=["7"]) for _ in range(3)))

    dispatch.main(["--target", "1"], world=world)

    assert world.launched == []


def test_main_counts_a_preflight_run_as_one_held_slot_across_five_polls_so_every_poll_still_launches_at_target_3_issue_3693(
        dispatch):
    queue = ["12", "15", "18", "21", "24", "27"]
    world = FakeWorld({**_tick(["7"]), "queue": queue},
                      *({**_tick([], alive=["7"]), "queue": queue[polls:]} for polls in range(1, 5)))

    dispatch.main(["--target", "3"], world=world)

    assert world.launched == ["12", "15", "18", "21", "24"]


def test_main_still_exits_2_vanished_across_consecutive_polls_when_no_worktree_exists_and_no_run_conductor_process_is_alive_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([]) for _ in range(7)))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (2, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_still_exits_2_vanished_across_consecutive_polls_when_no_worktree_exists_and_only_another_issues_conductor_process_is_alive_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([], alive=["9"]) for _ in range(7)))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (2, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_exits_2_vanished_only_after_two_fresh_absent_polls_when_the_run_conductor_process_was_alive_in_preflight_between_absences_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick([], alive=["7"]), _tick([]), _tick([]), _tick([]))

    code = dispatch.main(["--target", "1"], world=world)

    polls = [read for read in world.reads if read[0] == "live"]
    assert (code, len(polls), world.said, world.complained) == (
        2, 5, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_does_not_exit_or_report_vanished_and_keeps_looping_when_a_run_with_no_worktree_is_absent_for_one_pass_then_live_again_issue_3345(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick(["7"]))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])


def test_main_does_not_exit_or_report_vanished_when_a_run_with_no_worktree_is_absent_once_live_again_then_absent_once_more_issue_3345(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick(["7"]), _tick([]))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])


def test_main_prints_merge_failed_with_the_pr_url_and_exits_0_when_a_running_queued_merge_ends_with_the_pr_not_merged(
        dispatch):
    url = "https://github.com/o/r/pull/9"
    world = FakeWorld({"live": ["5"], "queue": ["12"], "merges": [url], "merge_states": {url: "CLOSED"}},
                      {"live": ["5"], "queue": ["12"], "merges": [], "merge_states": {url: "CLOSED"}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (0, f"merge-failed {url}\n")


def test_main_prints_nothing_while_a_queued_merge_is_still_listed_on_the_next_pass_even_though_the_pr_is_not_merged(
        dispatch):
    url = "https://github.com/o/r/pull/9"
    tick = {"live": ["5"], "queue": ["12"], "merges": [url], "merge_states": {url: "CLOSED"}}
    world = FakeWorld(tick, tick)

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.waits) == (None, [], 2)


def test_main_prints_nothing_and_takes_the_slot_decision_again_when_a_running_queued_merge_ends_with_the_pr_merged(
        dispatch):
    url = "https://github.com/o/r/pull/9"
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"], "merges": [url], "no_ledger": ["12"]},
                      {"live": ["5"], "queue": ["15"], "merges": []})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), world.launched, world.waits) == (None, "", ["12", "15"], 2)


def test_main_prints_stalled_and_exits_0_when_a_live_conductors_event_log_records_no_new_event_for_the_stall_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    silent = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    world = FakeWorld({**silent, "clock": 1000}, {**silent, "clock": 1000}, {**silent, "clock": 1003})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (0, "stalled 7\n")


def test_main_prints_no_stalled_line_for_a_conductor_started_within_the_stall_window_over_older_activity_files_issue_3605(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    for name in ("events.jsonl", "conductor-7.log", "leaf.out"):
        (tdd / name).write_text("x\n")
        os.utime(tdd / name, (1000, 1000))
    (tdd / "conductor.pid").write_text("123\n")
    os.utime(tdd / "conductor.pid", (1999, 1999))
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: 2000, raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (None, "")


def test_main_prints_stalled_for_a_conductor_whose_pid_file_and_every_activity_file_are_older_than_the_stall_window_issue_3605(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    for name in ("events.jsonl", "conductor-7.log", "leaf.out"):
        (tdd / name).write_text("x\n")
        os.utime(tdd / name, (1000, 1000))
    (tdd / "conductor.pid").write_text("123\n")
    os.utime(tdd / "conductor.pid", (1000, 1000))
    waits = []
    now = [1000]

    def wait():
        waits.append(1)
        now[0] = 2000
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_with_the_stall_window_unset_reports_a_conductor_silent_for_3600_seconds_but_not_one_silent_for_3599(
        monkeypatch, dispatch):
    monkeypatch.delenv("VERI_DISPATCH_STALL", raising=False)
    silent = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    world = FakeWorld({**silent, "clock": 1000}, {**silent, "clock": 1000 + 3599}, {**silent, "clock": 1000 + 3600},
                      {**silent, "clock": 1000 + 3600})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said), world.waits) == (0, "stalled 7\n", 2)


def test_main_prints_no_stalled_line_on_the_first_poll_of_a_watch_started_after_a_run_had_been_silent_past_the_stall_window_issue_5385(
        monkeypatch, dispatch):
    monkeypatch.delenv("VERI_DISPATCH_STALL", raising=False)
    started = 100000
    world = FakeWorld({"live": ["7"], "queue": ["12"], "activity": {"7": started - 3600 - 1}, "clock": started},
                      logged=("7",), notified=("logged 0",))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (None, "")


def test_main_prints_stalled_for_a_run_silent_before_the_watch_started_only_once_the_stall_window_has_passed_since_the_start_issue_5385(
        monkeypatch, dispatch):
    monkeypatch.delenv("VERI_DISPATCH_STALL", raising=False)
    started = 100000
    silent = {"live": ["7"], "queue": ["12"], "activity": {"7": started - 3600 - 1}}
    world = FakeWorld({**silent, "clock": started}, {**silent, "clock": started + 3599},
                      {**silent, "clock": started + 3600}, {**silent, "clock": started + 3600},
                      logged=("7",), notified=("logged 0",))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said), world.waits) == (0, "stalled 7\n", 2)


def test_main_measures_a_run_active_after_the_watch_started_from_that_activity_not_from_the_start_issue_5385(
        monkeypatch, dispatch):
    monkeypatch.delenv("VERI_DISPATCH_STALL", raising=False)
    started = 100000
    active = started + 100
    run = {"live": ["7"], "queue": ["12"]}
    silent = {**run, "activity": {"7": active}}
    world = FakeWorld({**run, "activity": {"7": started}, "clock": started}, {**silent, "clock": active},
                      {**silent, "clock": active + 3599}, {**silent, "clock": active + 3600},
                      {**silent, "clock": active + 3600}, logged=("7",), notified=("logged 0",))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said), world.waits) == (0, "stalled 7\n", 3)


def test_main_with_a_non_integer_stall_window_prints_the_usage_on_stderr_and_exits_2_before_any_launch(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "abc")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


def test_main_prints_queue_empty_and_exits_3_when_solvable_issues_exits_3_and_no_conductor_is_live(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out, launches) == (3, "queue-empty\n", [])


def test_main_prints_nothing_and_keeps_waiting_when_solvable_issues_exits_3_while_a_conductor_is_live(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    waits = []

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "2"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out, launches, waits) == (None, "", [], [1])


def test_main_writes_the_stderr_of_an_unreadable_queue_and_exits_2_when_solvable_issues_fails_without_a_rate_limit(
        monkeypatch, tmp_path, run_cli, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("gh: boom\n")

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", lambda: (_ for _ in ()).throw(_StopWaiting), raising=False)

    code, out, err = run_cli(dispatch, ["--target", "1"])

    assert (code, out, err, launches) == (2, "", "gh: boom\n", [])


def test_main_with_a_rate_limited_queue_read_waits_for_the_reported_reset_making_no_queue_read_meanwhile_then_reads_again(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    now = [1000]
    reset = 1025
    reads = []
    launches = []

    def solvable():
        reads.append(now[0])
        if now[0] < reset:
            raise dispatch.watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")
        return ["12"]

    def wait():
        if launches:
            raise _StopWaiting
        now[0] += 10

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-07T10:30:00", raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: now[0])
    monkeypatch.setattr(dispatch.watch_runs.time, "time", lambda: now[0])
    monkeypatch.setattr(dispatch.watch_runs.github, "rate_limit_reset", lambda run: reset)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "2"])
    except _StopWaiting:
        code = None

    assert (reads, launches, code) == ([1000, 1030], ["12"], None)


def test_main_with_a_zero_or_non_integer_target_prints_the_usage_on_stderr_and_exits_2_launching_nothing(dispatch):
    worlds = [FakeWorld({"queue": ["12"]}) for _ in range(2)]

    results = [(dispatch.main(argv, world=world), world.said, world.complained)
               for argv, world in zip((["--target", "abc"], ["--target"]), worlds, strict=True)]

    usage = (2, [], [_USAGE_LINE])
    assert (results, [world.launched for world in worlds]) == ([usage, usage], [[], []])


def test_main_with_a_negative_or_non_integer_target_prints_the_usage_on_stderr_and_exits_2_launching_nothing_issue_3520(
        dispatch):
    worlds = [FakeWorld({"queue": ["12"]}) for _ in range(3)]

    results = [(dispatch.main(["--target", value], world=world), world.said, world.complained)
               for value, world in zip(("-1", "abc", "1.5"), worlds, strict=True)]

    usage = (2, [], [_USAGE_LINE])
    assert (results, [world.launched for world in worlds]) == ([usage, usage, usage], [[], [], []])


def test_main_with_target_0_is_accepted_and_launches_nothing_appending_no_launched_line_with_issues_queued_issue_3520(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"]})

    code = dispatch.main(["--target", "0"], world=world)

    assert (code, world.complained, world.launched) == (None, [], [])


def test_main_with_target_0_an_empty_queue_and_no_live_run_prints_no_queue_empty_and_keeps_waiting_issue_3520(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []
    waits = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "0"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out, launches, waits) == (None, "", [], [1])


def test_main_with_target_0_and_a_live_run_that_exits_prints_its_done_line_and_exits_0_launching_nothing_issue_3520(
        dispatch):
    def run(target):
        world = FakeWorld(*(_tick(live, gone=False) for live in ([], ["7"], [])))
        return dispatch.main(["--target", target], world=world), "".join(world.said), world.launched

    done = "done 7 https://github.com/o/r/pull/9\n"
    assert (run("0"), run("1")) == ((0, done, []), (0, done, ["12"]))


def test_main_with_an_unknown_flag_prints_the_usage_on_stderr_and_exits_2_launching_nothing(dispatch):
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1", "--frobnicate"], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


def test_main_with_an_unknown_flag_in_the_first_position_prints_the_usage_on_stderr_and_exits_2_launching_nothing(
        dispatch):
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--frobnicate", "5"], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


def test_main_with_help_prints_the_usage_on_stdout_and_exits_0_launching_nothing_and_reading_no_queue(
        monkeypatch, tmp_path, run_cli, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []
    reads = []

    def solvable():
        reads.append(1)
        return ["12"]

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", lambda: (_ for _ in ()).throw(_StopWaiting), raising=False)

    code, out, err = run_cli(dispatch, ["--help"])

    assert (code, out, err, launches, reads) == (0, "usage: dispatch.sh [--target <N>]  (N a whole number >= 0; --target 0 holds dispatch: keeps watching and reporting exits, launches nothing; with no --target, N and the launch order come from .tdd/role-dev.state in the main working tree (.tdd/role-dev-<lane>.state under a VERI_LABEL of ready-for-agent:<lane>): its last n= line (a whole number, or auto: floor((T - W_other)/d), at least 1, at most live + the launchable queue), overridden by an unexpired timed-n line, and each override line pulls the issue it names to the front; exit 2 if that file is unreadable, has no n= line, or has a malformed n=, timed-n or override line; at its first poll, then at most once per VERI_RELEASE_PARKS_INTERVAL seconds (default 300), it releases, as release-issue.sh does, each parked issue whose Blocked by: issues have all closed; a transient queue-read failure is retried until VERI_DISPATCH_TRANSIENT_BOUND seconds (default 300) of consecutive failed reads, any other failed queue read, save a rate limit, exits 2)\n", "", [], [])


def test_main_with_help_writes_exactly_one_usage_line_to_the_stdout_descriptor_and_nothing_to_stderr(
        run_cli, dispatch):
    code, out, err = run_cli(dispatch, ["--help"])

    assert (code, out, err) == (0, "usage: dispatch.sh [--target <N>]  (N a whole number >= 0; --target 0 holds dispatch: keeps watching and reporting exits, launches nothing; with no --target, N and the launch order come from .tdd/role-dev.state in the main working tree (.tdd/role-dev-<lane>.state under a VERI_LABEL of ready-for-agent:<lane>): its last n= line (a whole number, or auto: floor((T - W_other)/d), at least 1, at most live + the launchable queue), overridden by an unexpired timed-n line, and each override line pulls the issue it names to the front; exit 2 if that file is unreadable, has no n= line, or has a malformed n=, timed-n or override line; at its first poll, then at most once per VERI_RELEASE_PARKS_INTERVAL seconds (default 300), it releases, as release-issue.sh does, each parked issue whose Blocked by: issues have all closed; a transient queue-read failure is retried until VERI_DISPATCH_TRANSIENT_BOUND seconds (default 300) of consecutive failed reads, any other failed queue read, save a rate limit, exits 2)\n", "")


def test_last_comment_returns_the_body_of_the_issues_last_comment_read_through_the_github_port_without_starting_a_gh_process(
        monkeypatch, dispatch):
    import json

    paths = []

    def gh_rest_list(path, *args):
        paths.append(path)
        return json.dumps([{**_OWNER, "body": "### 🔧 first"}, {**_OWNER, "body": "### ✅ Done https://x/pull/9"}])

    def no_process(*args, **kw):
        raise AssertionError("dispatch started a process of its own: %r" % (args,))

    monkeypatch.setattr(dispatch.github, "gh_rest_list", gh_rest_list, raising=False)
    monkeypatch.setattr(dispatch.subprocess, "run", no_process)

    assert dispatch.last_comment("12").strip() == "### ✅ Done https://x/pull/9"
    assert paths == ["repos/{owner}/{repo}/issues/12/comments?per_page=100"]


def test_pr_state_reads_a_merged_pull_request_as_merged_and_last_comment_ignores_a_trailing_empty_page(
        monkeypatch, dispatch):
    import json
    import types

    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"merged": True, "state": "closed"})),
        raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_rest_list",
        lambda path, *a, **kw: json.dumps([{**_OWNER, "body": "first"}, {**_OWNER, "body": "last"}]) + json.dumps([]),
        raising=False)

    assert (dispatch.pr_state("https://github.com/o/r/pull/7"), dispatch.last_comment("12")) == ("MERGED", "last")


def test_main_does_not_raise_or_exit_2_and_keeps_looping_when_a_vanished_queued_merge_url_answers_a_404_body_with_no_merged_key_issue_3356(
        monkeypatch, capsys, tmp_path, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"message": "Not Found"})),
        raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    captured = capsys.readouterr()
    lines = (captured.out + captured.err).splitlines()
    assert (len(waits), len(lines) <= 1, all(url in line for line in lines)) == (3, True, True)


def test_main_prints_nothing_and_keeps_looping_when_a_vanished_queued_merge_url_answers_a_200_body_merged_true_through_gh_api_issue_3356(
        monkeypatch, capsys, tmp_path, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"merged": True, "state": "closed"})),
        raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    captured = capsys.readouterr()
    assert (captured.out, captured.err, len(waits)) == ("", "", 3)


def test_main_prints_merge_failed_and_exits_0_when_a_vanished_queued_merge_url_answers_a_200_body_closed_not_merged_through_gh_api_issue_3356(
        monkeypatch, capsys, tmp_path, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"merged": False, "state": "closed"})),
        raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, f"merge-failed {url}\n")


def test_queued_merges_still_returns_the_pr_url_of_a_queued_merge_sh_launched_from_this_clones_scripts_issue_3364(
        monkeypatch, dispatch):
    import subprocess

    url = "https://github.com/o/r/pull/7"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = f"sh {mine}/queued-merge.sh {url}\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [url]


def test_queued_merges_omits_a_queued_merge_sh_whose_script_path_is_outside_this_clone_issue_3364(
        monkeypatch, dispatch):
    import subprocess

    listing = "sh /private/tmp/x/queued-merge.sh https://github.com/o/r/pull/7\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == []


def test_queued_merges_returns_the_pr_url_of_a_queued_merge_sh_reached_through_a_symlink_to_this_clones_scripts_issue_3364(
        monkeypatch, dispatch, tmp_path):
    import os
    import subprocess

    url = "https://github.com/o/r/pull/7"
    link = tmp_path / "skills-link"
    os.symlink(dispatch.paths.scripts_of(dispatch.__file__), link)
    listing = f"sh {link}/queued-merge.sh {url}\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [url]


def test_queued_merges_returns_the_pr_url_of_a_python_process_running_this_clones_queued_merge_py_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    url = "https://github.com/o/r/pull/7"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = f"/usr/bin/python3 {mine}/veri/queued_merge.py {url} /wt branch -\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [url]


def test_queued_merges_still_returns_a_pre_exec_queued_merge_sh_beside_a_post_exec_queued_merge_py_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    pre = "https://github.com/o/r/pull/7"
    post = "https://github.com/o/r/pull/8"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {pre} /wt branch -\n"
               f"/usr/bin/python3 {mine}/veri/queued_merge.py {post} /wt2 branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [pre, post]


def test_queued_merges_ignores_an_editor_or_grep_naming_queued_merge_py_as_a_later_argument_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"vim {mine}/veri/queued_merge.py https://github.com/o/r/pull/7\n"
               f"grep -n {mine}/veri/queued_merge.py https://github.com/o/r/pull/8\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == []


def test_queued_merges_ignores_a_python_process_running_queued_merge_py_from_another_clones_path_beside_this_clones_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    mine_url = "https://github.com/o/r/pull/7"
    foreign_url = "https://github.com/o/r/pull/8"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"/usr/bin/python3 {mine}/veri/queued_merge.py {mine_url} /wt branch -\n"
               f"/usr/bin/python3 /private/tmp/x/veri/queued_merge.py {foreign_url} /wt2 branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [mine_url]


def test_queued_merges_omits_this_clones_queued_merge_sh_running_for_a_pr_of_another_repo_issue_3877(
        monkeypatch, dispatch):
    import subprocess

    target_url = "https://github.com/o/r/pull/7"
    other_url = "https://github.com/other/s/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {target_url} /wt branch -\n"
               f"sh {mine}/queued-merge.sh {other_url} /wt2 branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [target_url]


def test_queued_merges_omits_this_clones_post_exec_queued_merge_py_running_for_a_pr_of_another_repo_issue_3877(
        monkeypatch, dispatch):
    import subprocess

    target_url = "https://github.com/o/r/pull/7"
    other_url = "https://github.com/other/s/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"/usr/bin/python3 {mine}/veri/queued_merge.py {other_url} /wt2 branch -\n"
               f"/usr/bin/python3 {mine}/veri/queued_merge.py {target_url} /wt branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [target_url]


def test_queued_merges_still_returns_a_target_repo_pr_whose_url_spells_owner_and_repo_in_another_case_issue_3877(
        monkeypatch, dispatch):
    import subprocess

    url = "https://github.com/O/R/pull/7"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = f"sh {mine}/queued-merge.sh {url} /wt branch -\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [url]


def test_queued_merges_takes_the_target_repo_from_the_origin_remote_issue_3877(monkeypatch, dispatch, target_repo_o_r, tmp_path):
    import subprocess

    monkeypatch.setattr(dispatch, "target_repo", target_repo_o_r)
    monkeypatch.chdir(tmp_path)  # git, though faked, may not be aimed at the repository the tests live in
    target_url = "https://github.com/acme/widgets/pull/7"
    other_url = "https://github.com/o/r/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {target_url} /wt branch -\n"
               f"sh {mine}/queued-merge.sh {other_url} /wt2 branch -\n")

    def run(argv, **kw):
        if list(argv) == ["git", "remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(argv, 0, stdout="git@github.com:acme/widgets.git\n", stderr="")
        if list(argv) == ["ps", "-axo", "args="]:
            return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")
        raise AssertionError(f"unexpected process {argv}")

    monkeypatch.setattr(dispatch.subprocess, "run", run)

    assert dispatch.queued_merges() == [target_url]


def test_queued_merges_counts_every_queued_merge_when_the_origin_remote_cannot_be_read_issue_3877(
        monkeypatch, dispatch, target_repo_o_r, tmp_path):
    import subprocess

    monkeypatch.setattr(dispatch, "target_repo", target_repo_o_r)
    monkeypatch.chdir(tmp_path)
    first = "https://github.com/acme/widgets/pull/7"
    second = "https://github.com/o/r/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {first} /wt branch -\n"
               f"sh {mine}/queued-merge.sh {second} /wt2 branch -\n")

    def run(argv, **kw):
        if list(argv) == ["git", "remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(argv, 2, stdout="", stderr="fatal: No such remote 'origin'")
        if list(argv) == ["ps", "-axo", "args="]:
            return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")
        raise AssertionError(f"unexpected process {argv}")

    monkeypatch.setattr(dispatch.subprocess, "run", run)

    assert dispatch.queued_merges() == [first, second]


def test_main_does_not_report_stalled_when_events_are_older_than_the_stall_window_but_the_conductor_log_is_newer_issue_3360(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    log = tdd / "conductor-7.log"
    log.write_text("working\n")
    os.utime(log, (1002, 1002))
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: 1003, raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (None, "")


def test_main_does_not_report_stalled_when_events_are_older_than_the_stall_window_but_a_detached_command_output_is_newer_issue_3360(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    out = tdd / "tip-full.out"
    out.write_text("running suite\n")
    os.utime(out, (1002, 1002))
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: 1003, raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (None, "")


def test_main_prints_stalled_and_exits_0_when_the_events_conductor_log_and_detached_command_output_are_all_older_than_the_stall_window_issue_3360(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    for name in ("events.jsonl", "conductor-7.log", "tip-full.out"):
        (tdd / name).write_text("x\n")
        os.utime(tdd / name, (1000, 1000))
    waits = []
    now = [1000]

    def wait():
        waits.append(1)
        now[0] = 1003
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_prints_stalled_and_exits_0_when_a_leaf_log_and_every_other_liveness_source_are_older_than_the_stall_window_issue_3672(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    for name in ("events.jsonl", "conductor-7.log", "develop-diff.log", "develop-diff.out"):
        (tdd / name).write_text("x\n")
        os.utime(tdd / name, (1000, 1000))
    waits = []
    now = [1000]

    def wait():
        waits.append(1)
        now[0] = 1003
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch, "issue_states", lambda seen: {"7": "OPEN"}, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_prints_stalled_and_exits_0_when_the_newest_liveness_source_is_exactly_the_stall_window_old_issue_3672(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    for name in ("events.jsonl", "conductor-7.log", "develop-diff.log", "develop-diff.out"):
        (tdd / name).write_text("x\n")
        os.utime(tdd / name, (1000, 1000))
    waits = []
    now = [1000]

    def wait():
        waits.append(1)
        now[0] = 1002
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch, "issue_states", lambda seen: {"7": "OPEN"}, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_launches_exactly_one_at_target_4_once_a_restarted_run_is_live_again_beside_a_live_run_and_a_never_seen_restarting_run_issue_3495(
        dispatch):
    restarting = {"restarting": ["9"], "worktrees": ["9"]}
    world = FakeWorld({"live": ["7", "8"], "queue": ["12", "15"], **restarting},
                      {"live": ["7", "8", "12"], "queue": ["15"], **restarting},
                      {"live": ["7", "8", "12"], "queue": ["15"], **restarting})

    code = dispatch.main(["--target", "4"], world=world)

    assert (code, world.said, world.launched) == (None, [], ["12"])


def test_main_launches_the_next_issue_at_target_2_beside_one_live_run_and_a_worktree_whose_restart_marker_names_a_dead_restarter_issue_3495(
        monkeypatch, tmp_path, dispatch):
    marker = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    marker.parent.mkdir(parents=True)
    marker.write_text("4242\n")
    launches = []

    def dead(pid, sig):
        raise ProcessLookupError(pid)

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.os, "kill", dead)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "2"])

    assert launches == ["12"]


_REAL = {}


@pytest.fixture(autouse=True)
def no_open_run_prs(monkeypatch, dispatch):
    _REAL.update({name: getattr(dispatch, name, None) for name in ("run_pr_paths", "issue_paths", "parked_issues")})
    monkeypatch.setattr(dispatch, "run_pr_paths", lambda: {}, raising=False)
    monkeypatch.setattr(dispatch, "parked_issues", lambda: set(), raising=False)
    monkeypatch.setattr(dispatch, "issue_paths", lambda issue: [], raising=False)


def _overlap_case(monkeypatch, tmp_path, dispatch, solvable, named, prs, waits_before_stop=1, notified=()):
    (tmp_path / ".tdd").mkdir(exist_ok=True)
    if notified:
        (tmp_path / ".tdd" / "dispatch-notified").write_text("".join(line + "\n" for line in notified))
    launches = []
    waits = []

    def wait():
        waits.append(list(launches))
        if len(waits) == waits_before_stop:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-09T10:00:00", raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "issue_paths", lambda issue: named.get(issue, []), raising=False)
    monkeypatch.setattr(dispatch, "run_pr_paths", prs, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    return launches, waits


def test_main_skips_a_solvable_issue_naming_a_path_an_open_run_draft_pr_changes_and_launches_the_next_without_overlap_issue_3478(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": _OVERLAP}})

    dispatch.main(["--target", "1"], world=world)

    assert world.launched == ["15"]


def test_main_launches_an_issue_skipped_for_overlap_at_a_later_pass_once_no_open_run_draft_pr_changes_its_paths_issue_3478(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": _OVERLAP}}, {"queue": ["12"]})

    dispatch.main(["--target", "2"], world=world)

    assert world.launched_at_wait == [["15"], ["15", "12"]]


def test_main_prints_one_line_per_skip_naming_the_skipped_issue_the_overlapping_path_and_the_pr_issue_3478(dispatch):
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": _OVERLAP}})

    dispatch.main(["--target", "1"], world=world)

    assert "".join(world.said) == "skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n"


def test_5027_main_skips_a_solvable_issue_a_foreign_process_occupies_naming_it_and_the_pid_and_launches_the_next(dispatch):
    world = FakeWorld({"queue": ["12", "15"], "occupants": {"12": ["4242"]}})

    dispatch.main(["--target", "1"], world=world)

    assert (world.launched, "".join(world.said)) == (["15"], "skip 12 occupied by pid 4242\n")


def test_5027_main_skips_a_solvable_issue_whose_occupancy_check_failed_saying_so_and_launches_the_next(dispatch):
    world = FakeWorld({"queue": ["12", "15"], "occupants": {"12": None}})

    dispatch.main(["--target", "1"], world=world)

    assert (world.launched, "".join(world.said)) == (["15"], "skip 12 occupancy check failed\n")


def test_5027_main_prints_the_occupied_skip_line_once_however_many_polls_skip_the_issue(dispatch):
    occupied = {"queue": ["12"], "occupants": {"12": ["4242"]}}
    world = FakeWorld(occupied, occupied, occupied)

    dispatch.main(["--target", "1"], world=world)

    assert ([tick for key, tick in world.reads if key == "occupants"], "".join(world.said)) == (
        [0, 1, 2], "skip 12 occupied by pid 4242\n")


def test_5027_main_prints_no_queue_blocked_line_and_keeps_watching_when_every_solvable_issue_is_occupied(dispatch):
    world = FakeWorld({"queue": ["12"], "occupants": {"12": ["4242"]}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.waits, world.launched, "".join(world.said),
            [line for line in world.notified_lines if line.startswith("queue-blocked")]) == (
        None, 1, [], "skip 12 occupied by pid 4242\n", [])


def test_5027_main_names_only_the_overlap_prs_in_queue_blocked_when_the_rest_of_the_queue_is_occupied(dispatch):
    url = "https://github.com/o/r/pull/90"
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": ("a.py", url)}, "occupants": {"15": None}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.launched, "".join(world.said)) == (
        0, [], f"skip 12 a.py {url}\nskip 15 occupancy check failed\nqueue-blocked {url}\n")


def _lsof_answering(directory, stdout):
    """A fake of lsof's runner: the process boundary only. It answers <stdout>'s pids for `lsof -t +D <directory>` and as `p<pid>` field lines for `lsof -F pc +D <directory>`."""
    def run(argv, **kwargs):
        assert argv in (["lsof", "-t", "+D", directory], ["lsof", "-F", "pc", "+D", directory])
        if argv[1] == "-F":
            stdout_for_call = "".join(f"p{pid}\n" for pid in stdout.split())
        else:
            stdout_for_call = stdout
        return types.SimpleNamespace(returncode=0, stdout=stdout_for_call, stderr="")
    return run


def _real_world_occupied_by(monkeypatch, tmp_path, dispatch, stdout):
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, lambda: {})
    worktree = tmp_path / ".tdd" / "wt" / "12"
    worktree.mkdir(parents=True)
    real = importlib.import_module("veri.dispatch_live").occupants
    monkeypatch.setattr(dispatch, "occupants",
                        lambda directory: real(directory, run=_lsof_answering(str(worktree), stdout)))
    return launches


def test_5027_the_real_world_reads_lsof_over_the_issues_run_worktree_and_skips_an_issue_another_pid_occupies(
        monkeypatch, capsys, tmp_path, dispatch):
    launches = _real_world_occupied_by(monkeypatch, tmp_path, dispatch, "4242\n")

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], "skip 12 occupied by pid 4242\n")


def test_5407_the_real_world_names_each_occupant_as_pid_and_command_in_the_skip_line(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, lambda: {})
    worktree = tmp_path / ".tdd" / "wt" / "12"
    worktree.mkdir(parents=True)
    real = importlib.import_module("veri.dispatch_live").occupants

    def lsof(argv, **kwargs):
        return types.SimpleNamespace(returncode=0, stdout="p4242\nccat\n", stderr="")
    monkeypatch.setattr(dispatch, "occupants", lambda directory: real(directory, run=lsof))

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], "skip 12 occupied by pid 4242 cat\n")


def test_5407_the_real_world_skips_an_issue_whose_lsof_field_read_exits_2_saying_the_check_failed_and_launches_the_next(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, lambda: {})
    worktree = tmp_path / ".tdd" / "wt" / "12"
    worktree.mkdir(parents=True)
    real = importlib.import_module("veri.dispatch_live").occupants

    def lsof(argv, **kwargs):
        return types.SimpleNamespace(returncode=2, stdout="", stderr="lsof: status error\n")
    monkeypatch.setattr(dispatch, "occupants", lambda directory: real(directory, run=lsof))

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], "skip 12 occupancy check failed\n")


def test_5027_the_real_world_launches_an_issue_whose_run_worktree_only_dispatchs_own_pid_occupies(
        monkeypatch, capsys, tmp_path, dispatch):
    launches = _real_world_occupied_by(monkeypatch, tmp_path, dispatch, f"{os.getpid()}\n")

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_has_the_skip_line_in_a_block_buffered_redirected_stdout_file_when_its_next_wait_begins_issue_3613(
        monkeypatch, tmp_path, dispatch):
    _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"],
        {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        lambda: {"https://github.com/o/r/pull/90": ["skills/tdd/scripts/veri/dispatch.py"]},
        notified=["queue-blocked https://github.com/o/r/pull/90"])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: "Other work.\n")
    out = tmp_path / "dispatch.out"
    seen_at_wait = []

    def wait():
        seen_at_wait.append(out.read_text())
        raise _StopWaiting

    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        with pytest.raises(_StopWaiting):
            dispatch.main(["--target", "1"])

    assert seen_at_wait == ["skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n"]


def test_main_has_the_merge_failed_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    out = tmp_path / "dispatch.out"

    def wait():
        pass

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(dispatch, "pr_state", lambda pr_url: "CLOSED", raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (0, f"merge-failed {url}\n")


def test_main_has_the_exit_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    out = tmp_path / "dispatch.out"

    def wait():
        pass

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment",
                        lambda issue: "### ✅ Done — https://github.com/o/r/pull/9\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_has_the_stalled_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    import os
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    events.parent.mkdir(parents=True)
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    ticks = [1000, 1003]
    out = tmp_path / "dispatch.out"

    def wait():
        pass

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (0, "stalled 7\n")


def test_main_has_the_queue_empty_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    out = tmp_path / "dispatch.out"

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    def wait():
        pass

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (3, "queue-empty\n")


def test_main_launches_nothing_and_keeps_waiting_never_reporting_queue_empty_when_every_solvable_issue_overlaps_issue_3478(
        dispatch):
    tick = {"queue": ["12", "15"], "overlaps": {"12": _OVERLAP, "15": ("skills/tdd/SCRIPTS.md", _OVERLAP[1])}}
    world = FakeWorld(tick, tick, notified=["queue-blocked https://github.com/o/r/pull/90"])

    dispatch.main(["--target", "1"], world=world)

    assert (world.launched, world.waits, "queue-empty" in "".join(world.said)) == ([], 2, False)


def test_main_exits_2_naming_the_failure_and_launches_nothing_when_gh_pr_diff_of_an_open_run_draft_pr_fails_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    monkeypatch.setattr(dispatch.github.subprocess, "run",
                        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, stdout="", stderr="HTTP 502: Bad Gateway\n"))

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, "90" in err and "HTTP 502" in err) == (2, [], True)


def test_main_exits_2_naming_the_diff_read_when_gh_pr_diff_answers_http_500_on_every_read_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    monkeypatch.setattr(dispatch.github.subprocess, "run",
                        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, stdout="", stderr="HTTP 500\n"))

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, "reading https://github.com/o/r/pull/90's diff failed" in err) == (2, [], True)


def test_main_exits_2_naming_the_diff_read_after_one_read_when_gh_pr_diff_answers_http_404_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        raise dispatch.github.NoAnswer("", "HTTP 404: Not Found\n")

    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, len(reads), "reading https://github.com/o/r/pull/90's diff failed" in err) == (2, [], 1, True)


@pytest.mark.parametrize("status", ["500", "502", "503"])
def test_main_goes_on_to_launch_when_gh_pr_diff_answers_http_5xx_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch, status):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", f"HTTP {status}\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


@pytest.mark.parametrize("failures, expected", [(3, (None, ["12"], False)), (None, (2, [], True))])
def test_main_retries_a_pr_diff_read_three_times_then_exits_2_naming_it_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch, failures, expected):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if failures is None or len(reads) <= failures:
            raise dispatch.github.NoAnswer("", "HTTP 503\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    named = "reading https://github.com/o/r/pull/90's diff failed" in err
    assert (code, list(launches), named) == expected


def test_main_goes_on_to_launch_when_the_open_pr_list_read_answers_http_500_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    list_reads = []

    def open_prs(fields, **extra):
        list_reads.append(fields)
        if len(list_reads) <= 2:
            raise dispatch.github.NoAnswer("", "HTTP 500\n")
        return [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}]

    _serve_pulls(monkeypatch, dispatch, open_prs)
    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", lambda number: ["skills/tdd/SCRIPTS.md"])

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_goes_on_to_launch_when_the_issue_body_read_answers_http_500_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, lambda: {"https://github.com/o/r/pull/90": ["a.py"]})
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    reads = []

    def gh_issue_view(issue, field):
        reads.append(issue)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", "HTTP 500\n")
        return "Edits `skills/tdd/SCRIPTS.md`."

    monkeypatch.setattr(dispatch.github, "gh_issue_view", gh_issue_view)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_goes_on_to_launch_when_gh_pr_diff_fails_connecting_to_api_github_com_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", "error connecting to api.github.com\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_sleeps_the_vari_dispatch_retry_sleep_seconds_once_per_failed_http_500_diff_read_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "7")
    sleeps = []
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: sleeps.append(seconds))
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", "HTTP 500\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (sleeps, launches) == ([7, 7], ["12"])


def test_main_prints_a_skip_line_once_per_issue_pr_and_path_for_the_life_of_the_process_not_on_every_pass_issue_3478(
        dispatch):
    tick = {"queue": ["12"], "overlaps": {"12": _OVERLAP}}
    world = FakeWorld(tick, tick, tick, notified=["queue-blocked https://github.com/o/r/pull/90"])

    dispatch.main(["--target", "1"], world=world)

    assert "".join(world.said) == "skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n"


def test_main_while_every_solvable_issue_overlaps_reads_each_issue_body_once_each_pr_diff_once_per_head_sha_and_the_pr_list_once_per_poll_window_issue_3478(
        monkeypatch, tmp_path, dispatch):
    times = [0, 10, 70, 80, 140]
    listed, diffed, viewed = [], [], []
    _, waits = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, _REAL["run_pr_paths"], waits_before_stop=len(times),
        notified=["queue-blocked https://github.com/o/r/pull/90"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])

    def open_prs(fields, **extra):
        listed.append(1)
        return [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                 "headRefName": "tdd/80-other", "headRefOid": "bbb" if times[len(waits)] >= 140 else "aaa"}]

    def diff(number):
        diffed.append(number)
        return ["skills/tdd/scripts/veri/dispatch.py", "skills/tdd/scripts/veri/dispatch_reads.py"]

    def view(issue, field):
        viewed.append(issue)
        return {"12": "Touches `skills/tdd/scripts/veri/dispatch.py`.", "15": "Edits `skills/tdd/scripts/veri/dispatch_reads.py`.",
                "80": "Runs other work.\n"}[issue]

    _serve_pulls(monkeypatch, dispatch, open_prs)
    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", diff)
    monkeypatch.setattr(dispatch.github, "gh_issue_view", view)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (len(listed), diffed, viewed.count("12"), viewed.count("15")) == (3, [90, 90], 1, 1)


@pytest.mark.parametrize("poll", ["soon", "-5"])
def test_main_with_a_bad_overlap_poll_window_prints_the_usage_on_stderr_and_exits_2_before_any_launch_issue_3478(
        monkeypatch, dispatch, poll):
    monkeypatch.setenv("VERI_DISPATCH_OVERLAP_POLL", poll)
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


@pytest.mark.parametrize("sleep", ["soon", "-5", "1.5"])
def test_main_with_a_bad_retry_sleep_names_the_variable_on_stderr_and_exits_2_before_any_read_issue_3560(
        monkeypatch, dispatch, sleep):
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", sleep)
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    err = "".join(world.complained)
    assert (code, world.said, "VERI_DISPATCH_RETRY_SLEEP" in err, "Traceback" in err, world.reads, world.launched) == (
        2, [], True, False, [], [])


def test_5448_main_with_a_malformed_transient_bound_names_the_variable_on_one_stderr_line_and_exits_2_before_any_poll(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "1.5")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    err = "".join(world.complained)
    assert (code, world.said, err.count("\n"), "VERI_DISPATCH_TRANSIENT_BOUND" in err, world.reads, world.launched) == (
        2, [], 1, True, [], [])


def _serve_pulls(monkeypatch, dispatch, read):
    """github.open_pulls answering the raw pull requests <read>(fields, reader=...) returns, as the records the code reads."""
    def serve(query, reader=None):
        return dispatch.github.pulls_in(json.dumps(read(query.fields, reader=reader)))

    monkeypatch.setattr(dispatch.github, "open_pulls", serve)


def _real_overlap_reads(monkeypatch, dispatch, prs, bodies, diffs):
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: prs)
    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", lambda number: diffs[number])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: bodies[issue])


def test_main_counts_only_a_path_an_issue_body_names_in_backticks_not_one_it_names_in_prose_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15", "18"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Change `{path}` and the `conductor` wording.\n",
                         "15": f"Touches {path} too, named in prose; run `make test`.\n",
                         "18": "Nothing named.\n", "80": "Other work.\n"},
                        {90: [path, "conductor"]})

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], f"skip 12 {path} https://github.com/o/r/pull/90\n")


def test_main_counts_only_an_open_draft_pr_on_a_tdd_branch_as_a_run_pr_issue_3478(
        monkeypatch, tmp_path, dispatch):
    path, other = "skills/tdd/scripts/veri/dispatch.py", "skills/tdd/scripts/veri/dispatch_reads.py"

    def pr(number, draft, head):
        return {"number": number, "url": f"https://github.com/o/r/pull/{number}", "isCrossRepository": False, "isDraft": draft,
                "headRefName": head, "headRefOid": "aaa"}

    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["15", "12"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [pr(90, True, "tdd/80-run"), pr(91, False, "tdd/81-ready"), pr(92, True, "fix-by-hand")],
                        {"12": f"Change `{path}`.\n", "15": f"Change `{other}`.\n", "80": "Other work.\n"},
                        {90: [other], 91: [path], 92: [path]})

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert launches == ["12"]


def test_main_launches_an_issue_naming_only_the_veri_readme_and_scripts_md_both_changed_by_an_open_run_draft_pr_with_no_skip_line_issue_5277(
        monkeypatch, capsys, tmp_path, dispatch):
    readme, scripts = "skills/tdd/scripts/veri/README.md", "skills/tdd/SCRIPTS.md"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Update `{readme}` and `{scripts}`.\n"},
                        {90: [readme, scripts]})

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_launches_an_issue_naming_only_requirements_md_and_graded_paths_changed_by_an_open_run_draft_pr_with_no_skip_line_issue_5277(
        monkeypatch, capsys, tmp_path, dispatch):
    paths = ["skills/tdd/REQUIREMENTS.md", "skills/tdd/GRADED", "docs/adr/GRADED"]
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": "Update " + ", ".join(f"`{p}`" for p in paths) + ".\n"},
                        {90: paths})

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_still_skips_an_issue_naming_a_module_an_open_run_draft_pr_changes_beside_index_files_it_also_changes_naming_the_module_issue_5277(
        monkeypatch, capsys, tmp_path, dispatch):
    readme, scripts, module = "skills/tdd/scripts/veri/README.md", "skills/tdd/SCRIPTS.md", "skills/tdd/scripts/veri/dispatch.py"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Update `{readme}`, `{scripts}` and `{module}`.\n", "15": "Nothing named.\n", "80": "Other work.\n"},
                        {90: [readme, scripts, module]})

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], f"skip 12 {module} https://github.com/o/r/pull/90\n")


def test_5288_main_launches_an_issue_naming_a_path_changed_by_the_draft_pr_of_a_run_blocked_by_that_issue(
        monkeypatch, capsys, tmp_path, dispatch):
    path = "f.go"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["15"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-refactor", "headRefOid": "aaa"}],
                        {"15": f"Cover `{path}`.\n", "80": f"Refactor `{path}`.\n\n## Blocked by\n\n- #15\n"},
                        {90: [path]})

    with contextlib.suppress(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], "")


def test_5288_main_skips_an_issue_naming_a_path_changed_by_the_draft_pr_of_a_run_not_blocked_by_that_issue(
        monkeypatch, capsys, tmp_path, dispatch):
    path = "f.go"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["16"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-refactor", "headRefOid": "aaa"}],
                        {"16": f"Cover `{path}`.\n", "80": f"Refactor `{path}`.\n\n## Blocked by\n\n- #15\n"},
                        {90: [path]})

    with contextlib.suppress(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == ([], f"skip 16 {path} https://github.com/o/r/pull/90\nqueue-blocked https://github.com/o/r/pull/90\n")


@pytest.mark.parametrize("run_body", [
    "## Blocked by\n\n- #150\n",
    "Follows up #15.\n\n## Blocked by\n\n- #7\n",
    "## Blocked by\n\n- #7\n\n## Notes\n\n- #15\n",
    "## Blocked by\n\n- 15\n",
], ids=["longer-number", "outside-section", "later-section", "bare-number"])
def test_5288_main_still_skips_an_issue_the_blocked_by_section_of_a_run_does_not_name_as_hash_number(
        monkeypatch, capsys, tmp_path, dispatch, run_body):
    path = "f.go"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["15"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-refactor", "headRefOid": "aaa"}],
                        {"15": f"Cover `{path}`.\n", "80": f"Refactor `{path}`.\n\n" + run_body},
                        {90: [path]})

    with contextlib.suppress(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == ([], f"skip 15 {path} https://github.com/o/r/pull/90\nqueue-blocked https://github.com/o/r/pull/90\n")


def test_main_reads_the_queue_at_most_once_per_overlap_poll_window_while_everything_overlaps_yet_reports_a_conductor_exit_on_the_next_pass_issue_3478(
        monkeypatch, tmp_path, dispatch):
    times = [0, 10, 70, 80, 90]
    queue_reads = []
    path = "skills/tdd/scripts/veri/dispatch.py"
    _, waits = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: queue_reads.append(times[len(waits)]) or ["12"], {}, None,
        waits_before_stop=len(times))
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Change `{path}`.\n", "80": "Other work.\n"}, {90: [path]})
    (tmp_path / ".tdd" / "wt" / "5").mkdir(parents=True)
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"] if len(waits) < 4 else [])
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### ✅ Done — https://github.com/o/r/pull/9\n")

    code = dispatch.main(["--target", "2"])

    assert (code, queue_reads, len(waits)) == (0, [0, 70], 4)


_RATE_LIMITED = "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n"


def _path_of(argv):
    return next(arg for arg in argv if arg.startswith("repos/"))


def _answered(argv, body, status="200 OK"):
    return "HTTP/2.0 %s\r\nContent-Type: application/json\r\n\r\n%s" % (status, body) if "-i" in argv else body


def _gh_rest(monkeypatch, dispatch, times, waits, limited_until, limited_read, reads, refusal=_RATE_LIMITED):
    """Fake gh at the process boundary over REST, handing back a refusal's stderr only to a caller that pipes it,
    as subprocess does: the open-PR list (one run draft PR changing other.py),
    issue 12's body naming dispatch.py and the PR's diff; <limited_read> is refused as rate-limited until
    <limited_until>, and every read of it is recorded in <reads>."""
    import subprocess

    def run(argv, **kw):
        if argv[:3] == ["gh", "api", "rate_limit"]:
            return subprocess.CompletedProcess(argv, 0, stdout=f"{limited_until}\n", stderr="")
        path = _path_of(argv)
        what = "diff" if "/files" in path else "list" if "/pulls" in path else "body"
        if what == limited_read and not path.endswith("page=2"):
            reads.append(times[len(waits)])
            if times[len(waits)] < limited_until:
                if kw.get("stderr") != subprocess.PIPE:
                    sys.stderr.write(refusal)
                return subprocess.CompletedProcess(argv, 1, stdout=_answered(argv, '{"message": "API rate limit exceeded"}', "403 Forbidden"),
                                                   stderr=refusal if kw.get("stderr") == subprocess.PIPE else None)
        if what == "list":
            page = '[{"number": 90, "html_url": "https://github.com/o/r/pull/90", "draft": true,' \
                   ' "head": {"ref": "tdd/80-other", "sha": "aaa", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]'
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, page if path.endswith("page=1") else "[]"), stderr="")
        if what == "diff":
            page = '[{"filename": "skills/tdd/SCRIPTS.md"}]'
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, page if path.endswith("page=1") else "[]"), stderr="")
        body = '{"body": "Change `skills/tdd/scripts/veri/dispatch.py`.", "labels": []}'
        return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, body), stderr="")

    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])


def test_main_with_a_rate_limited_pr_list_or_issue_body_read_waits_for_the_reset_then_reads_again_and_launches_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    secondary = "gh: You have exceeded a secondary rate limit. Please wait a few minutes (HTTP 403)\n"
    times = [0]
    body_reads = []
    sleeps = []
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None, waits_before_stop=1)
    _gh_rest(monkeypatch, dispatch, times, waits, 0, "none", [])
    served = dispatch.github.subprocess.run

    def run(argv, **kw):
        if argv[:3] != ["gh", "api", "rate_limit"] and "/pulls" not in _path_of(argv):
            body_reads.append(argv)
            if len(body_reads) <= 2:
                return subprocess.CompletedProcess(argv, 1, stdout=_answered(argv, "", "403 Forbidden"), stderr=secondary)
        return served(argv, **kw)

    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", sleeps.append)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, len(body_reads), launches) == (None, 3, ["12"])


@pytest.mark.parametrize("failed_read, named", [("list", "the open PR list"), ("body", "issue 12's body")])
def test_main_exits_2_naming_a_failed_pr_list_or_issue_body_read_and_launches_nothing_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch, failed_read, named):
    times = [0, 50]
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None,
                                    waits_before_stop=len(times))
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _gh_rest(monkeypatch, dispatch, times, waits, 100, failed_read, [], refusal="gh: HTTP 502: Bad Gateway\n")

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, f"reading {named} failed: gh: HTTP 502: Bad Gateway" in err) == (2, [], True)


@pytest.mark.parametrize("limited_read, named, gh_reads", [
    ("list", "the open PR list", 2), ("diff", "https://github.com/o/r/pull/90's diff", 2),
    ("body", "issue 12's body", 4)])
def test_main_exits_2_naming_a_pr_list_diff_or_issue_body_read_still_rate_limited_past_the_refusal_budget_issue_3582(
        monkeypatch, capsys, tmp_path, dispatch, limited_read, named, gh_reads):
    times = list(range(0, 100000, 61))
    reads = []
    sleeps = []
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None,
                                    waits_before_stop=len(times) - 1)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "1")
    monkeypatch.setenv("VERI_GH_REFUSAL_SLEEP", "0")
    _gh_rest(monkeypatch, dispatch, times, waits, 10 ** 9, limited_read, reads)
    monkeypatch.setattr(dispatch.github.time, "sleep", sleeps.append)
    monkeypatch.setattr(dispatch.watch_runs.github, "rate_limit_reset", lambda run: times[len(waits)] + 30)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, len(reads), f"reading {named} failed" in err) == (2, [], gh_reads, True)


@pytest.mark.parametrize("where, launched, said", [
    ({"isCrossRepository": True}, ["7"], ""),
    ({"head": {"ref": "tdd/9-x", "sha": "aaa", "repo": None}, "base": {"repo": {"full_name": "o/r"}}}, ["7"], ""),
    ({"isCrossRepository": False}, [],
     "skip 7 skills/tdd/scripts/veri/dispatch_reads.py https://github.com/o/r/pull/90\nqueue-blocked https://github.com/o/r/pull/90\n"),
])
def test_main_counts_a_draft_on_a_tdd_branch_as_a_run_pr_only_when_its_head_is_in_this_repository_issue_3975(
        monkeypatch, capsys, tmp_path, dispatch, where, launched, said):
    # A fork's draft on tdd/9-x, which anyone can open, must not make dispatch skip #7 (PRD 022.16, OV1).
    path = "skills/tdd/scripts/veri/dispatch_reads.py"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["7"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [dict({"number": 90, "url": "https://github.com/o/r/pull/90", "isDraft": True,
                               "headRefName": "tdd/9-x", "headRefOid": "aaa"}, **where)],
                        {"7": f"Change `{path}`.\n", "9": "Other work.\n"}, {90: [path]})

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (launches, capsys.readouterr().out) == (launched, said)


def test_main_skips_an_overlap_read_through_the_rest_pr_shape_naming_its_html_url_and_rereads_the_diff_when_its_head_sha_changes_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    path = "skills/tdd/scripts/veri/dispatch.py"
    times = [0, 70]
    diff_reads = []
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None,
                                    waits_before_stop=len(times), notified=["queue-blocked https://github.com/o/r/pull/90"])

    def run(argv, **kw):
        path_read = _path_of(argv)
        if "/files" in path_read:
            if path_read.endswith("page=1"):
                diff_reads.append(times[len(waits)])
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, '[{"filename": "%s"}]' % path if path_read.endswith("page=1") else "[]"), stderr="")
        if "/pulls" in path_read:
            sha = "aaa" if times[len(waits)] < 70 else "bbb"
            page = '[{"number": 90, "html_url": "https://github.com/o/r/pull/90", "draft": true,' \
                   ' "head": {"ref": "tdd/80-other", "sha": "%s", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]' % sha
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, page if path_read.endswith("page=1") else "[]"), stderr="")
        return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, '{"body": "Change `%s`.", "labels": []}' % path), stderr="")

    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, diff_reads, capsys.readouterr().out) == (
        [], [0, 70], f"skip 12 {path} https://github.com/o/r/pull/90\n")


def test_main_prints_no_second_skip_line_for_the_same_overlap_seen_again_after_the_poll_hold_expires_issue_3478(
        dispatch):
    held = {"queue": ["12"], "overlaps": {"12": _OVERLAP}}
    world = FakeWorld({**held, "clock": 0}, {**held, "clock": 70}, {**held, "clock": 140}, notified=["queue-blocked https://github.com/o/r/pull/90"])

    dispatch.main(["--target", "1"], world=world)

    assert ([index for key, index in world.reads if key == "queue"], "".join(world.said)) == (
        [0, 1, 2], "skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n")


def _no_branch(real_run):
    def run(cmd, *args, **kwargs):
        if "symbolic-ref" in cmd:
            return subprocess.CompletedProcess(cmd, 128, "", "")
        return real_run(cmd, *args, **kwargs)
    return run


def test_main_at_target_3_launches_nothing_with_three_live_pid_files_one_hand_launched_issue_3525(
        monkeypatch, tmp_path, dispatch):
    import pid_file
    (tmp_path / ".tdd").mkdir()
    parents = {101: "500", 102: "500", 103: "501"}
    commands = {"500": "python3 veri/run_conductor.py 1", "501": "bash run-conductor.sh 3"}
    for pid, issue in ((101, "1"), (102, "2"), (103, "3")):
        run = tmp_path / ".tdd" / "wt" / issue / ".tdd"
        run.mkdir(parents=True)
        (run / "conductor.pid").write_text(f"{pid}\nstarted-at\n")
    launches = []

    def ps(field, pid):
        return {"lstart": "started-at", "ppid": parents[int(pid)], "command": "claude"}[field] \
            if int(pid) in parents else commands[str(pid)]

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(importlib.import_module("veri.watch_runs"), "_runs", lambda: [])
    monkeypatch.setattr(pid_file.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(pid_file, "conductors", lambda: [])
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [])
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["99"])
    monkeypatch.setattr(dispatch, "run_pr_paths", lambda: {})
    monkeypatch.setattr(dispatch, "launch", launches.append)
    monkeypatch.setattr(dispatch, "wait", wait)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "3"])

    assert (launches, (tmp_path / ".tdd" / "dispatch.log").exists()) == ([], False)


def test_main_at_target_1_launches_nothing_with_a_live_pid_file_whose_ledger_and_journal_exist_but_whose_process_tree_does_not_match_issue_3525(
        monkeypatch, tmp_path, dispatch):
    import pid_file
    run = tmp_path / ".tdd" / "wt" / "1" / ".tdd"
    run.mkdir(parents=True)
    (run / "conductor.pid").write_text("101\nstarted-at\n")
    (run / "issue-1.md").write_text("# Plan for #1 — title\n- [ ] step\n")
    (run / "events.jsonl").write_text('{"event": "leaf-start", "ts": 1000}\n')
    launches = []

    def ps(field, pid):
        return {"lstart": "started-at", "ppid": "500", "command": "vim notes"}[field] if int(pid) == 101 \
            else "bash unrelated.sh"

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(importlib.import_module("veri.status").subprocess, "run", _no_branch(subprocess.run))
    monkeypatch.setattr(pid_file.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(pid_file, "conductors", lambda: [])
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [])
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["99"])
    monkeypatch.setattr(dispatch, "run_pr_paths", lambda: {})
    monkeypatch.setattr(dispatch, "launch", launches.append)
    monkeypatch.setattr(dispatch, "wait", wait)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert launches == []


def _fake_one_pass(monkeypatch, dispatch, tmp_path, state, solvable, launches):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text(state)

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-07T10:30:00", raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)


def test_main_with_no_target_and_an_override_line_of_fewer_than_4_fields_exits_2_naming_the_line_and_launches_nothing(
        dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["n=1", "override dev-1 2026-11-07T10:00:00"])

    code = dispatch.main([], world=world)

    assert (code, world.said, world.launched) == (2, [], [])
    assert "override dev-1 2026-11-07T10:00:00" in "".join(world.complained)


def test_prioritize_moves_an_issue_two_override_lines_name_to_the_front_once(dispatch):
    lines = ["n=2", "override dev-1 2026-11-07T10:00:00 take #15 first", "override dev-2 2026-11-07T10:01:00 take #12 next",
             "override dev-3 2026-11-07T10:02:00 take #15 again"]
    assert dispatch.prioritize(["20", "12", "15"], lines) == ["12", "15", "20"]


def test_main_with_no_target_and_a_role_dev_state_file_that_exists_but_is_unreadable_exits_2_naming_the_file_and_launches_nothing(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text("n=1\n")
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.os, "access", lambda path, mode: False)
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_no_target_and_a_role_dev_state_file_with_no_n_line_exits_2_naming_the_file_and_launches_nothing(
        dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["override dev-1 2026-11-07T10:00:00 take #12 first"],
                      role_state_file="/main/.tdd/role-dev.state")

    code = dispatch.main([], world=world)

    err = "".join(world.complained)
    assert (code, world.said, world.launched) == (2, [], [])
    assert "no n= line" in err
    assert "/main/.tdd/role-dev.state" in err


def test_main_with_no_target_and_a_malformed_timed_n_line_exits_2_naming_the_line_and_launches_nothing(dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["n=1", "timed-n dev-1 2026-11-07T10:00:00"])

    code = dispatch.main([], world=world)

    err = "".join(world.complained)
    assert (code, world.said, world.launched) == (2, [], [])
    assert "malformed timed-n line" in err
    assert "timed-n dev-1 2026-11-07T10:00:00" in err


def test_main_with_no_target_under_a_lane_label_reads_that_lanes_role_dev_state_not_the_unlaned_file(
        run_cli, monkeypatch, tmp_path, dispatch):
    launches = []
    _fake_one_pass(monkeypatch, dispatch, tmp_path, "n=0\n", ["12", "15"], launches)
    (tmp_path / ".tdd" / "role-dev-mu.state").write_text("n=1\noverride dev-1 2026-11-07T10:00:00 take #15 first\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    code, out, err = run_cli(dispatch, [])
    assert launches == ["15"]


def test_main_with_no_target_under_a_lane_label_and_no_state_file_for_that_lane_exits_2_naming_the_lane_file(
        run_cli, monkeypatch, tmp_path, dispatch):
    launches = []
    _fake_one_pass(monkeypatch, dispatch, tmp_path, "n=1\n", ["12"], launches)
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev-mu.state") in err


def test_main_with_no_target_and_a_non_numeric_n_line_exits_2_naming_the_line_and_launches_nothing(dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["n=two"])

    code = dispatch.main([], world=world)

    assert (code, world.said, world.launched) == (2, [], [])
    assert "malformed n line: n=two" in "".join(world.complained)


def test_main_launches_an_issue_naming_a_path_only_a_parked_run_draft_pr_changes_while_a_non_parked_draft_pr_still_skips_issue_3545(
        monkeypatch, capsys, tmp_path, dispatch):
    parked, other = "https://github.com/o/r/pull/90", "https://github.com/o/r/pull/91"
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["15", "12"],
        {"12": ["skills/tdd/SCRIPTS.md"], "15": ["skills/tdd/scripts/veri/status.py"]},
        _REAL["run_pr_paths"])
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": parked, "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-parked", "headRefOid": "a1",
         "labels": [{"name": "parked"}]},
        {"number": 91, "url": other, "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/81-live", "headRefOid": "b2",
         "labels": []}])
    diffs = {90: ["skills/tdd/SCRIPTS.md"], 91: ["skills/tdd/scripts/veri/status.py"]}
    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", lambda number: diffs[number])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: "Live work.\n")

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["12"], f"skip 15 skills/tdd/scripts/veri/status.py {other}\n")


def test_main_launches_an_issue_naming_a_path_only_an_unlabelled_run_draft_pr_changes_when_that_prs_issue_is_labelled_parked_issue_4641(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/SCRIPTS.md"]}, _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"], raising=False)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
         "headRefName": "tdd/80-parked", "headRefOid": "a1", "labels": []}])
    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", lambda number: ["skills/tdd/SCRIPTS.md"])
    monkeypatch.setattr(dispatch.github, "gh_issue_list",
                        lambda *args, **kwargs: json.dumps([{"number": 80}] if "parked" in args else []))

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_still_skips_an_issue_naming_a_path_an_unlabelled_run_draft_pr_changes_when_another_issue_is_parked_issue_4641(
        monkeypatch, capsys, tmp_path, dispatch):
    url = "https://github.com/o/r/pull/90"
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch_reads.py"]}, _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"], raising=False)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": url, "isCrossRepository": False, "isDraft": True,
         "headRefName": "tdd/80-live", "headRefOid": "a1", "labels": []}])
    monkeypatch.setattr(dispatch.github, "gh_pr_diff_names", lambda number: ["skills/tdd/scripts/veri/dispatch_reads.py"])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: "Live work.\n")
    monkeypatch.setattr(dispatch.github, "gh_issue_list",
                        lambda *args, **kwargs: json.dumps([{"number": 81}] if "parked" in args else []))

    code = dispatch.main(["--target", "1"])

    assert (code, launches, capsys.readouterr().out) == (
        0, [], f"skip 12 skills/tdd/scripts/veri/dispatch_reads.py {url}\nqueue-blocked {url}\n")


def test_main_prints_one_queue_blocked_line_naming_each_blocking_pr_when_every_solvable_issue_overlaps_and_no_run_is_live_issue_4641(
        dispatch):
    first, second = "https://github.com/o/r/pull/91", "https://github.com/o/r/pull/90"
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": ("a.py", first), "15": ("b.py", second)}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.launched, "".join(world.said)) == (
        0, [], f"skip 12 a.py {first}\nskip 15 b.py {second}\nqueue-blocked {second} {first}\n")


def test_a_new_queue_blocked_line_ends_the_watch_with_exit_0_and_a_recorded_set_keeps_it_watching_issue_4641(dispatch):
    # vdev reads dispatch's lines only when a closing line ends the watch; with no run live nothing else would end it.
    url = "https://github.com/o/r/pull/90"
    blocked = {"queue": ["12"], "overlaps": {"12": ("a.py", url)}}
    first = FakeWorld(blocked, blocked)
    first_code = dispatch.main(["--target", "1"], world=first)
    restarted = FakeWorld(blocked, blocked, notified=first.notified_lines)

    restarted_code = dispatch.main(["--target", "1"], world=restarted)

    assert (first_code, first.waits, "".join(first.said), restarted_code, restarted.waits, "".join(restarted.said)) == (
        0, 0, f"skip 12 a.py {url}\nqueue-blocked {url}\n", None, 2, f"skip 12 a.py {url}\n")


def test_a_restarted_dispatch_prints_no_queue_blocked_line_for_the_set_dispatch_notified_records_and_keeps_its_other_lines_issue_4641(
        dispatch):
    url = "https://github.com/o/r/pull/90"
    blocked = {"queue": ["12"], "overlaps": {"12": ("a.py", url)}}
    first = FakeWorld(blocked, notified=["t-lowered 1700000000"])
    dispatch.main(["--target", "1"], world=first)
    restarted = FakeWorld(blocked, notified=first.notified_lines)

    dispatch.main(["--target", "1"], world=restarted)

    assert ("".join(first.said), "".join(restarted.said), "t-lowered 1700000000" in restarted.notified_lines) == (
        f"skip 12 a.py {url}\nqueue-blocked {url}\n", f"skip 12 a.py {url}\n", True)


def test_main_prints_no_queue_blocked_line_while_a_conductor_is_live_and_every_solvable_issue_overlaps_its_draft_pr_issue_4641(
        dispatch):
    url = "https://github.com/o/r/pull/90"
    world = FakeWorld({"live": ["80"], "queue": ["12"], "overlaps": {"12": ("a.py", url)}})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, "".join(world.said),
            [line for line in world.notified_lines if line.startswith("queue-blocked ")]) == (
        None, [], f"skip 12 a.py {url}\n", [])


def test_a_queue_blocked_set_seen_again_after_another_set_prints_again_and_the_file_keeps_one_queue_blocked_line_issue_4641(
        dispatch):
    first, second = "https://github.com/o/r/pull/90", "https://github.com/o/r/pull/91"
    notified, said = [], []
    for url in (first, second, first):
        world = FakeWorld({"queue": ["12"], "overlaps": {"12": ("a.py", url)}}, notified=notified)
        dispatch.main(["--target", "1"], world=world)
        notified = world.notified_lines
        said += [text for text in world.said if text.startswith("queue-blocked ")]

    assert (said, [line for line in notified if line.startswith("queue-blocked ")]) == (
        [f"queue-blocked {first}\n", f"queue-blocked {second}\n", f"queue-blocked {first}\n"],
        [f"queue-blocked {first}"])


def test_the_overlap_guard_asks_its_one_open_pr_list_read_for_the_labels_field_the_parked_check_reads_issue_3545(
        monkeypatch, dispatch):
    asked = []

    def open_prs(fields, **extra):
        asked.append(fields.split(","))
        return []

    _serve_pulls(monkeypatch, dispatch, open_prs)
    monkeypatch.setattr(dispatch, "_reads", {})

    _REAL["run_pr_paths"]()

    assert len(asked) == 1 and "labels" in asked[0]


def test_main_reads_issue_states_at_most_once_per_poll_with_several_stall_window_old_closed_issue_run_dirs_issue_3551(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    for issue in ("5", "6", "8"):
        tdd = tmp_path / ".tdd" / "wt" / issue / ".tdd"
        tdd.mkdir(parents=True)
        (tdd / "restart-pending").write_text("")
        events = tdd / "events.jsonl"
        events.write_text('{"event": "leaf-start"}\n')
        os.utime(events, (1000, 1000))
    lives = [["5", "6", "8"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads_per_poll = {}

    def wait():
        waits.append(1)
        if len(waits) > 4:
            raise _StopWaiting

    def spy(issues):
        reads_per_poll[len(waits)] = reads_per_poll.get(len(waits), 0) + 1
        return {issue: "CLOSED" for issue in issues}

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "issue_states", spy, raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out, max(reads_per_poll.values())) == ("looping", "", 1)


def test_exit_line_returns_bail_when_the_skill_drift_note_follows_the_bailed_comment_issue_3593(monkeypatch, dispatch):
    import json

    comments = [
        {**_OWNER, "body": "### ⛔ Bailed — green (process failure)\n\nbody"},
        {**_OWNER, "body": "Skill drift for the bail above:\n\n#### Skill drift since the pinned commit\n"},
    ]
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *args: json.dumps(comments), raising=False)

    assert dispatch.exit_line("3589") == "bail 3589"


def test_exit_line_returns_done_when_a_plain_follow_up_note_follows_the_done_comment_issue_3593(monkeypatch, dispatch):
    bodies = [
        "### ✅ Done — https://github.com/o/r/pull/77\n\nbody",
        "Thanks, follow-up note.",
    ]
    monkeypatch.setattr(dispatch, "comment_bodies", lambda issue: bodies, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: bodies[-1], raising=False)

    assert dispatch.exit_line("3589") == "done 3589 https://github.com/o/r/pull/77"


def test_exit_line_returns_done_when_the_newest_done_comment_follows_an_older_bailed_comment_issue_3612(
    monkeypatch, dispatch
):
    bodies = [
        "### ⛔ Bailed — green (process failure)\n\nbody",
        "### ✅ Done — https://github.com/o/r/pull/77\n\nbody",
    ]
    monkeypatch.setattr(dispatch, "comment_bodies", lambda issue: bodies, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: bodies[-1], raising=False)

    assert dispatch.exit_line("3589") == "done 3589 https://github.com/o/r/pull/77"


def test_main_reads_the_queue_and_proceeds_when_the_graphql_adapters_first_gh_call_fails_with_an_http_503_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch):
    import subprocess
    (tmp_path / ".tdd").mkdir()
    gh_calls = []
    waits = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) == 1:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout="[]", stderr="")

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, waits, capsys.readouterr().err) == (None, [1], "")


def test_main_goes_on_to_launch_when_the_rest_adapters_issue_read_fails_once_with_an_http_503_then_answers_issue_3651(
        monkeypatch, tmp_path, dispatch):
    import subprocess
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, lambda: {})
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    gh_calls = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) == 1:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout='{"body": "Edits `a.py`.", "labels": []}', stderr="")

    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_reads_the_queue_and_proceeds_when_the_graphql_adapters_gh_calls_fail_with_an_http_503_four_times_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch):
    import subprocess
    (tmp_path / ".tdd").mkdir()
    gh_calls = []
    waits = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) <= 4:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout="[]", stderr="")

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, waits, capsys.readouterr().err) == (None, [1], "")


def test_main_exits_2_naming_the_http_status_when_every_gh_call_fails_with_an_http_503_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch):
    import subprocess
    (tmp_path / ".tdd").mkdir()

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        return subprocess.CompletedProcess(
            argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")

    def wait():
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, "503" in capsys.readouterr().err) == (2, True)


@pytest.mark.parametrize("failures, expected_code", [(12, None), (13, 2)])
def test_main_retries_a_gh_read_failing_with_an_http_503_twelve_times_and_gives_up_at_thirteen_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch, failures, expected_code):
    import subprocess
    (tmp_path / ".tdd").mkdir()
    gh_calls = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) <= failures:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout="[]", stderr="")

    def wait():
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, "503" in capsys.readouterr().err) == (expected_code, expected_code == 2)


def test_main_does_not_report_stalled_when_events_conductor_log_and_outputs_are_older_than_the_stall_window_but_a_leaf_log_is_newer_issue_3661(
        monkeypatch, capsys, tmp_path, dispatch):
    import os
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    for name in ("events.jsonl", "conductor-7.log", "develop-diff.out"):
        (tdd / name).write_text("x\n")
        os.utime(tdd / name, (1000, 1000))
    leaf_log = tdd / "develop-diff.log"
    leaf_log.write_text("streaming\n")
    os.utime(leaf_log, (1002, 1002))
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: 1003, raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch, "issue_states", lambda seen: {"7": "OPEN"}, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (None, "")


def test_launchable_ignores_the_candidates_own_run_draft_pr_naming_a_path_it_changes_and_prints_no_skip_issue_3690(
        monkeypatch, capsys, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    dispatch._reads.clear()
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 88, "url": "https://github.com/o/r/pull/88", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/86-x", "headRefOid": "aaa"}],
                        {"86": f"Change `{path}`.\n"},
                        {88: [path]})

    result = dispatch.launchable("86", dispatch.run_pr_paths(), set())

    assert (result, capsys.readouterr().out) == (True, "")


def test_launchable_still_skips_for_another_issues_run_draft_pr_changing_a_path_the_candidate_names_issue_3690(
        monkeypatch, capsys, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    url = "https://github.com/o/r/pull/89"
    dispatch._reads.clear()
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 89, "url": url, "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/87-x", "headRefOid": "bbb"}],
                        {"86": f"Change `{path}`.\n", "87": "Other work.\n"},
                        {89: [path]})

    result = dispatch.launchable("86", dispatch.run_pr_paths(), set())

    assert (result, capsys.readouterr().out) == (False, f"skip 86 {path} {url}\n")


def test_launchable_skips_for_a_run_draft_pr_whose_issue_number_merely_starts_with_the_candidates_issue_3690(
        monkeypatch, capsys, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    url = "https://github.com/o/r/pull/90"
    dispatch._reads.clear()
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": url, "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/36860-x", "headRefOid": "ccc"}],
                        {"3686": f"Change `{path}`.\n", "36860": "Other work.\n"},
                        {90: [path]})

    result = dispatch.launchable("3686", dispatch.run_pr_paths(), set())

    assert (result, capsys.readouterr().out) == (False, f"skip 3686 {path} {url}\n")


def test_main_reads_an_empty_queue_once_per_overlap_poll_interval_with_a_free_slot_and_one_live_conductor_issue_3748(
        monkeypatch, dispatch):
    monkeypatch.delenv("VERI_DISPATCH_OVERLAP_POLL", raising=False)
    world = FakeWorld(*({"live": ["5"], "queue": [], "clock": 1000 + 10 * poll} for poll in range(7)))

    dispatch.main(["--target", "2"], world=world)

    assert [1000 + 10 * index for key, index in world.reads if key == "queue"] == [1000, 1060]

def test_main_waits_for_the_reset_and_reads_the_exit_comments_again_when_the_read_in_exit_line_is_rate_limited_with_a_403_issue_3747(
        monkeypatch, tmp_path, run_cli, dispatch):
    import json

    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    now = [1000]
    reset = 1025
    reads = []
    lives = [["7"], []]
    waits = []

    def gh_rest_list(path, *args):
        reads.append(now[0])
        if len(reads) == 1:
            raise dispatch.github.NoAnswer("", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        return json.dumps([{**_OWNER, "body": "### ✅ Done — https://github.com/o/r/pull/9\n\nbody"}])

    def wait():
        waits.append(1)
        now[0] += 10
        if len(waits) > 20:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "time", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: reset)
    monkeypatch.setattr(dispatch.github, "gh_rest_list", gh_rest_list)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    code, out, err = run_cli(dispatch, ["--target", "1"])

    assert (code, out, len(reads), reads[-1] >= reset, "NoAnswer" in err) == (
        0, "done 7 https://github.com/o/r/pull/9\n", 2, True, False)


def test_exit_line_raises_no_answer_after_one_read_and_waits_for_no_reset_when_the_comments_read_is_refused_without_a_rate_limit_issue_3747(
        monkeypatch, dispatch):
    reads = []
    sleeps = []

    def gh_rest_list(path, *args):
        reads.append(path)
        raise dispatch.github.NoAnswer("", "gh: Resource not accessible by integration (HTTP 403)\n")

    monkeypatch.setattr(dispatch.github, "gh_rest_list", gh_rest_list)
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: 10 ** 12)
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: sleeps.append(seconds))

    with pytest.raises(dispatch.github.NoAnswer):
        dispatch.exit_line("7")

    assert (len(reads), sleeps) == (1, [])


def test_main_waits_for_the_reset_and_reads_the_pull_again_when_the_pr_state_read_of_a_finished_queued_merge_is_rate_limited_with_a_403_issue_3747(
        monkeypatch, tmp_path, run_cli, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    now = [1000]
    reset = 1025
    reads = []
    listings = [[url], []]
    waits = []

    def gh_api(path, *args, **kwargs):
        reads.append(now[0])
        if len(reads) == 1:
            raise dispatch.github.NoAnswer("", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        return types.SimpleNamespace(stdout=json.dumps({"merged": False, "state": "closed"}))

    def wait():
        waits.append(1)
        now[0] += 10
        if len(waits) > 20:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "time", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: reset)
    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    code, out, err = run_cli(dispatch, ["--target", "1"])

    assert (code, out, len(reads), reads[-1] >= reset, "NoAnswer" in err) == (
        0, f"merge-failed {url}\n", 2, True, False)


def test_pr_state_raises_no_answer_after_one_read_and_waits_for_no_reset_when_the_pull_read_is_refused_without_a_rate_limit_issue_3747(
        monkeypatch, dispatch):
    reads = []
    sleeps = []

    def gh_api(path, *args, **kwargs):
        reads.append(path)
        raise dispatch.github.NoAnswer("", "gh: Resource not accessible by integration (HTTP 403)\n")

    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: 10 ** 12)
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: sleeps.append(seconds))

    with pytest.raises(dispatch.github.NoAnswer):
        dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (len(reads), sleeps) == (1, [])


_LIMITED_403 = "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n"


def _limited_pull_then_answer(monkeypatch, dispatch, *, now, reset, limited_reads):
    """pr_state's pull read refused as rate-limited <limited_reads> times, then answering; time.sleep refuses a negative."""
    import json
    import types

    reads = []
    sleeps = []

    def gh_api(path, *args, **kwargs):
        reads.append(path)
        if len(reads) <= limited_reads:
            raise dispatch.github.NoAnswer("", _LIMITED_403)
        return types.SimpleNamespace(stdout=json.dumps({"merged": True, "state": "closed"}))

    def sleep(seconds):
        if seconds < 0:
            raise ValueError("sleep length must be non-negative")
        sleeps.append(seconds)

    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: reset)
    monkeypatch.setattr(dispatch.time, "time", lambda: now)
    monkeypatch.setattr(dispatch.time, "sleep", sleep)
    return reads, sleeps


def test_pr_state_rereads_at_once_without_a_negative_sleep_when_the_reported_reset_is_already_past_issue_3747(
        monkeypatch, dispatch):
    reads, sleeps = _limited_pull_then_answer(monkeypatch, dispatch, now=1000, reset=990, limited_reads=1)

    state = dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (state, len(reads), sleeps) == ("MERGED", 2, [0])


def test_pr_state_raises_no_answer_not_a_type_error_when_a_rate_limited_pull_read_cannot_get_the_reset_issue_3747(
        monkeypatch, dispatch):
    reads, sleeps = _limited_pull_then_answer(monkeypatch, dispatch, now=1000, reset=None, limited_reads=1)

    with pytest.raises(dispatch.github.NoAnswer):
        dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (len(reads), sleeps) == (1, [])


def test_pr_state_raises_rate_limit_persists_after_the_refusal_budget_of_waits_instead_of_sleeping_on_issue_3747(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "2")
    reads, sleeps = _limited_pull_then_answer(monkeypatch, dispatch, now=1000, reset=1025, limited_reads=10 ** 6)

    with pytest.raises(dispatch.RateLimitPersists) as raised:
        dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (len(reads), sleeps, "rate limit" in str(raised.value)) == (3, [25, 25], True)


def _authored(association, body, login="someone"):
    return {"author_association": association, "user": {"login": login}, "body": body}


def test_exit_line_skips_an_untrusted_done_comment_after_a_trusted_bailed_one_and_prints_bail_issue_3969(
        monkeypatch, dispatch):
    comments = [
        _authored("OWNER", "### ⛔ Bailed — green (process failure)\n\nbody", login="veri-operator"),
        _authored("NONE", "### ✅ Done — https://github.com/o/r/pull/666"),
    ]
    monkeypatch.setattr(dispatch.github, "authenticated_login", lambda: "veri-operator")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-operator")
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *args: json.dumps(comments), raising=False)

    assert dispatch.exit_line("3969") == "bail 3969"


@pytest.mark.parametrize("outcome", ["### ✅ Done — https://github.com/o/r/pull/666", "### ⛔ Bailed — green"])
def test_exit_line_prints_silent_exit_when_the_only_outcome_comment_is_untrusted_issue_3969(monkeypatch, dispatch, outcome):
    comments = [
        _authored("OWNER", "### 🔧 Working on it\n\nbody", login="veri-operator"),
        _authored("MEMBER", outcome),
        _authored("NONE", "a stranger's note"),
    ]
    monkeypatch.setattr(dispatch.github, "authenticated_login", lambda: "veri-operator")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-operator")
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *args: json.dumps(comments), raising=False)

    assert dispatch.exit_line("3969") == "silent-exit 3969"


def test_exit_line_reads_every_page_so_the_newest_trusted_outcome_on_page_2_decides_the_line_issue_3969(
        monkeypatch, dispatch):
    import subprocess
    pages = {
        1: [_authored("OWNER", "### ⛔ Bailed — green", login="veri-operator")]
           + [_authored("NONE", "a stranger's note %d" % n) for n in range(99)],
        2: [_authored("COLLABORATOR", "### ✅ Done — https://github.com/o/r/pull/77\n\nbody"),
            _authored("NONE", "### ⛔ Bailed — forged")],
        3: [],
    }
    read = []

    def gh_api(path, stderr=None):
        page = int(path.rsplit("page=", 1)[1])
        assert page in pages, "read past the last page: %s" % path
        read.append(page)
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(pages[page]), "")

    monkeypatch.setattr(dispatch.github, "authenticated_login", lambda: "veri-operator")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-operator")
    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)

    assert dispatch.exit_line("3969") == "done 3969 https://github.com/o/r/pull/77"
    assert sorted(set(read) - {3}) == [1, 2]


@pytest.mark.parametrize("repo", ["o/r", ""])
def test_queued_merges_reports_a_skip_suite_line_by_its_pr_url_and_counts_no_local_green_line_issue_4409(
        monkeypatch, dispatch, repo):
    import subprocess

    scripts = dispatch.paths.scripts_of(dispatch.__file__)
    url = "https://github.com/o/r/pull/7"
    listing = (f"sh {scripts}/queued-merge.sh --skip-suite claude-opus-5-5 https://github.com/o/r/issues/1 {url} /w"
               f" tdd/7-x -\n"
               f"sh {scripts}/queued-merge.sh --local-green\n"
               f"sh {scripts}/queued-merge.sh --local-green extra words\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)
    monkeypatch.setattr(dispatch, "target_repo", lambda: repo)

    assert dispatch.queued_merges() == [url]


def test_4527_a_queue_growing_over_the_last_3_polls_prints_the_queueing_line_after_that_polls_launch_and_keeps_watching(dispatch):
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3, "queue": ["15"], "budget": (8, 6)})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.waits, "".join(world.said)) == (
        None, ["15"], 3, "queueing 3 waiting for T=8, 6 workers in use: a lower N would shorten the wait\n")


def test_4527_a_queueing_line_then_a_runs_done_exit_at_a_later_poll_ends_on_the_done_line_after_it_and_exits_0(dispatch):
    world = FakeWorld({"live": ["7"], "waiters": 1}, {"live": ["7"], "waiters": 2}, {"live": ["7"], "waiters": 3},
                      {"live": [], "closing": {"7": "done 7 https://github.com/o/r/pull/9"}}, {})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (
        0, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n"
           "done 7 https://github.com/o/r/pull/9\n")


def test_4527_a_queueing_line_then_an_empty_queue_at_a_later_poll_ends_on_queue_empty_after_it_and_exits_3(dispatch):
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3},
                      {"queue": dispatch.watch_runs.QueueUnreadable("")}, {})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said)) == (
        3, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\nqueue-empty\n")


@pytest.mark.parametrize("counts", [(2, 2, 2), (3, 2, 1), (0, 1, 2), (2, 0, 3)], ids=["flat", "shrinking", "a-zero-first", "a-zero-between"])
def test_4455_a_queue_that_is_not_above_0_at_each_of_the_last_3_polls_or_not_grown_from_the_oldest_prints_nothing(dispatch, counts):
    world = FakeWorld(*[{"waiters": k} for k in counts])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.waits, "".join(world.said)) == (None, 3, "")


def test_4455_veri_queue_polls_2_prints_the_queueing_line_once_the_last_2_polls_counts_grow(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_QUEUE_POLLS", "2")
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.waits, "".join(world.said)) == (
        None, 3, "queueing 2 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n")


@pytest.mark.parametrize("value", ["1", "0", "two", "-3"])
def test_4455_a_veri_queue_polls_not_a_whole_number_of_at_least_2_exits_2_naming_it_before_any_poll(dispatch, monkeypatch, value):
    monkeypatch.setenv("VERI_QUEUE_POLLS", value)
    world = FakeWorld({"waiters": 1, "queue": ["12"]})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.reads, "VERI_QUEUE_POLLS" in "".join(world.complained)) == (2, [], [], True)


def test_5463_an_empty_veri_queue_polls_falls_back_to_its_default_of_3_polls(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_QUEUE_POLLS", "")
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3}, {})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.complained, world.waits, "".join(world.said)) == (
        None, [], 4, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n")


@pytest.mark.parametrize("name", ["VERI_DISPATCH_RETRY_SLEEP", "VERI_DISPATCH_TRANSIENT_BOUND"])
def test_5463_a_set_but_empty_retry_sleep_or_transient_bound_exits_2_naming_it_before_any_poll(dispatch, monkeypatch, name):
    monkeypatch.setenv(name, "")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.reads, world.launched) == (
        2, [], [f"dispatch.sh: {name} must be a whole number of seconds\n"], [], [])


@pytest.mark.parametrize("name, value, must_be", [
    ("VERI_QUEUE_POLLS", "1", "a whole number of at least 2"),
    ("VERI_CONDUCTOR_TEST_WORKERS", "0", "a whole number of at least 1")])
def test_5463_a_refused_queue_polls_or_test_workers_names_what_it_must_be(dispatch, monkeypatch, name, value, must_be):
    monkeypatch.setenv(name, value)
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.complained, world.launched) == (2, [f"dispatch.sh: {name} must be {must_be}\n"], [])


def test_5463_a_retry_sleep_of_non_ascii_digits_is_accepted_and_the_target_is_used(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "\u0663")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.complained, world.launched) == (None, [], ["12"])


def test_5463_an_unreadable_role_state_stops_dispatch_at_once_on_its_one_stderr_line(dispatch):
    world = FakeWorld({"queue": ["12"]}, unreadable=True)

    code = dispatch.main([], world=world)

    assert (code, world.said, world.complained, world.reads, world.waits, world.launched) == (
        2, [], ["dispatch.sh: cannot read /main/.tdd/role-dev.state\n"], [], 0, [])


def test_5463_an_empty_release_parks_interval_falls_back_to_its_default_of_300_seconds(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_RELEASE_PARKS_INTERVAL", "")
    world = FakeWorld({"clock": 1000}, {"clock": 1299}, {"clock": 1300})

    code = dispatch.main(["--target", "0"], world=world)

    assert (code, world.complained, len(world.parks_released)) == (None, [], 2)


def test_5463_a_release_parks_interval_of_non_ascii_digits_exits_2_naming_it_before_any_poll(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_RELEASE_PARKS_INTERVAL", "\u0663\u0660\u0660")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.reads, world.launched) == (
        2, [], ["dispatch.sh: VERI_RELEASE_PARKS_INTERVAL must be a whole number of seconds\n"], [], [])


def test_4455_a_restarted_dispatch_continues_the_waiter_counts_dispatch_notified_holds_and_keeps_its_other_lines(dispatch):
    quiet = FakeWorld({"waiters": 1}, {"waiters": 1}, notified=["t-lowered 1700000000", "logged 0"])
    dispatch.main(["--target", "2"], world=quiet)
    restarted = FakeWorld({"waiters": 3}, notified=quiet.notified_lines)

    code = dispatch.main(["--target", "2"], world=restarted)

    assert (quiet.notified_lines, code, "".join(restarted.said)) == (
        ["t-lowered 1700000000", "logged 0", "queue 1 1"], None,
        "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n")


def test_4455_the_real_world_keeps_dispatch_notified_in_the_main_working_trees_tdd_and_reads_back_what_it_recorded(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    world = dispatch.World()

    before = world.notified()
    world.record_notified(["t-lowered 1700000000", "queue 2 3"])

    assert (before, (tmp_path / ".tdd" / "dispatch-notified").read_text(), world.notified()) == (
        [], "t-lowered 1700000000\nqueue 2 3\n", ["t-lowered 1700000000", "queue 2 3"])


def test_4455_the_real_world_with_no_main_working_tree_neither_reads_nor_writes_a_tdd_dispatch_notified_under_the_current_directory(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    relative = tmp_path / ".tdd" / "dispatch-notified"
    relative.write_text("queue 5 6\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: "")
    world = dispatch.World()

    world.record_notified(["queue 2 3"])

    assert (world.notified(), relative.read_text()) == ([], "queue 5 6\n")


def test_4455_once_printed_the_queueing_line_is_not_printed_again_by_a_restarted_dispatch_until_a_poll_counts_no_waiter(dispatch):
    first = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3})
    dispatch.main(["--target", "2"], world=first)
    growing = FakeWorld({"waiters": 4}, {"waiters": 5}, notified=first.notified_lines)
    dispatch.main(["--target", "2"], world=growing)
    drained = FakeWorld({"waiters": 0}, {"waiters": 1}, {"waiters": 2}, {"waiters": 3}, {}, notified=growing.notified_lines)

    code = dispatch.main(["--target", "2"], world=drained)

    assert (len(first.said), growing.said, code, drained.waits, len(drained.said)) == (1, [], None, 5, 1)


def test_4455_the_real_world_counts_only_waiter_entries_alive_under_their_start_time_never_core_wait_events_or_wait_markers(dispatch, monkeypatch, tmp_path, fake_processes):
    started = {os.getpid(): "Wed Nov 18 08:00:00 2026", os.getppid(): "Wed Nov 18 07:00:00 2026"}
    fake_processes.answers({"ps -o lstart= -p %d" % pid: (0, text + "\n", "") for pid, text in started.items()}, default=(1, "", ""), exact=True)
    waiters = tmp_path / "waiters"
    waiters.mkdir()
    (waiters / str(os.getppid())).write_text("2\nWed Nov 18 07:00:00 2026\n")
    (waiters / str(os.getpid())).write_text("2\nMon Jan  5 00:00:00 2015\n")
    (waiters / "99999999").write_text("2\nWed Nov 18 07:00:00 2026\n")
    legs = tmp_path / "legs"
    legs.mkdir()
    (tmp_path / "legs-full.lock.wait-1").write_text("%d\nWed Nov 18 08:00:00 2026\n" % os.getpid())
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "core-wait", "seconds": "0"}\n' * 5)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PYTEST_WAITERS", str(waiters))
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))

    assert (dispatch.World().waiting(), sorted(os.listdir(waiters))) == (1, [str(os.getppid())])


def test_4455_the_real_worlds_test_budget_is_the_legs_t_and_the_workers_live_registered_legs_hold_never_a_waiters(dispatch, monkeypatch, tmp_path, fake_processes):
    fake_processes.answers({"ps -o lstart= -p %d" % os.getppid(): (0, "Wed Nov 18 07:00:00 2026\n", "")}, default=(1, "", ""), exact=True)
    legs, waiters = tmp_path / "legs", tmp_path / "waiters"
    legs.mkdir()
    waiters.mkdir()
    (legs / str(os.getppid())).write_text("6\nWed Nov 18 07:00:00 2026\n")
    (waiters / str(os.getppid())).write_text("2\nWed Nov 18 07:00:00 2026\n")
    (tmp_path / "ceiling").write_text("8\n2026-11-19\n")
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    monkeypatch.setenv("VERI_PYTEST_WAITERS", str(waiters))
    monkeypatch.setenv("VERI_TEST_CEILING_FILE", str(tmp_path / "ceiling"))

    assert dispatch.World().test_budget() == (8, 6)


def test_4527_a_live_runs_test_stretch_event_prints_the_stretched_line_after_that_polls_launch_and_keeps_watching(dispatch):
    world = FakeWorld({"live": ["7"], "queue": ["15"], "stretches": {"7": [("fast", "9", "3")]}},
                      notified=["logged 0", "queue 0"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.waits, "".join(world.said), world.notified_lines) == (
        None, ["15"], 1, "stretched 7 fast 9s, idle 3s\n", ["logged 0", "queue 0 0", "stretched 7 fast"])


def test_4456_a_run_and_tier_already_reported_prints_nothing_while_its_other_tier_and_another_run_each_print_once(dispatch):
    stretches = {"7": [("fast", "9", "3"), ("fast", "12", "3"), ("all", "30", "10")], "8": [("fast", "8", "3")]}
    notified, results = ["stretched 7 fast"], []
    for _ in range(3):
        world = FakeWorld({"live": ["7", "8"], "stretches": stretches}, notified=notified)
        results.append((dispatch.main(["--target", "2"], world=world), "".join(world.said)))
        notified = world.notified_lines

    assert results == [(None, "stretched 7 all 30s, idle 10s\n"), (None, "stretched 8 fast 8s, idle 3s\n"), (None, "")]


def test_4456_a_run_that_is_not_live_is_never_asked_for_its_stretches(dispatch):
    world = FakeWorld({"live": ["7"], "stretches": {"8": [("fast", "9", "3")]}})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), [key for key in world.reads if key[0] == "stretches"]) == (
        None, "", [("stretches", 0)])


def test_4456_the_real_world_reads_a_runs_test_stretch_events_from_its_worktrees_journal_skipping_unreadable_lines(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    journal = dispatch.event_log.path(dispatch.run_dir("7"))
    os.makedirs(os.path.dirname(journal))
    with open(journal, "w") as f:
        f.write('{"event": "test-run", "tier": "fast"}\nnot json\n'
                '{"event": "test-stretch", "tier": "all", "seconds": "30", "idle": "10"}\n')

    assert (dispatch.World().stretches("7"), dispatch.World().stretches("8")) == ([("all", "30", "10")], [])


LOWERING = (1700000600, 6, 4, "tests/a.py::test_x,tests/b.py::test_y")


def test_4527_a_poll_finding_a_lowering_on_record_prints_the_t_lowered_line_keeps_watching_and_records_its_time(dispatch):
    world = FakeWorld({"lowering": LOWERING, "queue": ["15"]}, notified=["logged 0", "queue 1"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.waits, "".join(world.said), world.notified_lines) == (
        None, ["15"], 1, "t-lowered 6 4 tests/a.py::test_x,tests/b.py::test_y\n", ["logged 0", "queue 1 0", "t-lowered 1700000600"])


def test_4454_a_restarted_dispatch_never_prints_a_lowering_it_already_reported(dispatch):
    first = FakeWorld({"lowering": LOWERING})
    dispatch.main(["--target", "2"], world=first)
    restarted = FakeWorld({"lowering": LOWERING}, {"lowering": LOWERING}, notified=first.notified_lines)

    code = dispatch.main(["--target", "2"], world=restarted)

    assert (code, restarted.waits, "".join(restarted.said)) == (None, 2, "")


def test_4454_a_lowering_newer_than_the_last_reported_is_printed(dispatch):
    world = FakeWorld({"lowering": (1700001300, 4, 2, "tests/c.py::test_z,tests/a.py::test_x")},
                      notified=["logged 0", "t-lowered 1700000600"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), world.notified_lines) == (
        None, "t-lowered 4 2 tests/c.py::test_z,tests/a.py::test_x\n", ["logged 0", "queue 0", "t-lowered 1700001300"])


def test_4527_over_further_polls_of_an_unchanged_world_the_queueing_stretched_and_t_lowered_lines_each_appear_once(dispatch):
    world = FakeWorld(*[{"live": ["7"], "waiters": waiters, "stretches": {"7": [("fast", "9", "3")]}, "lowering": LOWERING}
                        for waiters in (1, 2, 3, 3, 3, 3)])

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.waits, world.said) == (None, 6, [
        "stretched 7 fast 9s, idle 3s\n", "t-lowered 6 4 tests/a.py::test_x,tests/b.py::test_y\n",
        "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n"])


@pytest.mark.parametrize("held, expected", [
    ("4\n1700000600\n6\ntests/a.py::test_x,tests/b.py::test_y\n", (1700000600, 6, 4, "tests/a.py::test_x,tests/b.py::test_y")),
    ("4\n1700000600\n", None), ("", None), (None, None)], ids=["whole", "no-old-or-cases", "empty", "absent"])
def test_4454_the_real_worlds_lowering_is_the_load_files_time_old_t_new_t_and_cases_or_none(dispatch, held, expected):
    if held is not None:
        with open(os.environ["VERI_TEST_LOAD_FILE"], "w") as f:
            f.write(held)

    assert dispatch.World().lowering() == expected


@pytest.mark.parametrize("value", ["0", "two", "-3", "2.5", ""])
def test_4453_a_veri_conductor_test_workers_not_a_whole_number_of_at_least_1_exits_2_naming_it_before_any_poll(dispatch, monkeypatch, value):
    monkeypatch.setenv("VERI_CONDUCTOR_TEST_WORKERS", value)
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.reads, "VERI_CONDUCTOR_TEST_WORKERS" in "".join(world.complained)) == (2, [], [], True)


@pytest.mark.parametrize("d, target, live, need", [(None, 3, ["5"], 6), ("3", 2, ["5", "6", "7", "8"], 12), (None, 0, [], 0)])
def test_4453_dispatch_writes_its_lanes_need_max_of_n_and_its_live_conductors_times_d_at_every_poll(dispatch, monkeypatch, d, target, live, need):
    if d:
        monkeypatch.setenv("VERI_CONDUCTOR_TEST_WORKERS", d)
    world = FakeWorld({"live": live, "alive": live}, {"live": live, "alive": live})

    dispatch.main(["--target", str(target)], world=world)

    assert world.budget_written == [need, need]


def test_4453_the_real_worlds_test_budget_write_is_its_lanes_entry_named_for_the_main_working_tree(dispatch, monkeypatch, tmp_path):
    import hashlib
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda missing=None: str(tmp_path))
    monkeypatch.setattr(dispatch.budget_entries.time, "time", lambda: 1000.0)

    dispatch.World().write_test_budget(6)

    name = "mu@" + hashlib.sha256(os.path.realpath(str(tmp_path)).encode()).hexdigest()[:16]
    root = os.environ["VERI_TEST_BUDGET_DIR"]
    assert {entry: open(os.path.join(root, entry)).read() for entry in os.listdir(root)} == {name: "6\n4600\n"}


def test_issue_4465_main_with_no_target_reads_a_role_dev_state_file_holding_a_resetter_line_ignoring_it(
        dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text("n=1\nresetter=sess-old\n")
    monkeypatch.setattr(dispatch.role_state.run_dir, "main_tree", lambda **_: str(tmp_path))

    class FileWorld(FakeWorld):
        def role_state(self):
            return dispatch.World.role_state(self)

    world = FileWorld({"queue": ["12"]})

    dispatch.main([], world=world)

    assert (world.launched, world.complained) == (["12"], [])


def test_4605_launched_runs_reads_the_issues_of_dispatch_log_skipping_a_blank_and_a_malformed_line(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "dispatch.log").write_text(
        "launched 7 2026-11-21T21:29:06\n\nlaunched\ngarbage 8 x\nlaunched x9 2026-11-21T21:30:00\nlaunched 12 2026-11-21T21:58:07\n")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch.World().launched_runs() == ["7", "12"]


def test_4605_launched_runs_is_empty_when_dispatch_log_is_absent(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch.World().launched_runs() == []


def test_4605_launched_runs_is_empty_when_no_main_working_tree_can_be_named_even_beside_a_relative_dispatch_log(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "dispatch.log").write_text("launched 7 2026-11-21T21:29:06\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: "")

    assert dispatch.World().launched_runs() == []


def test_4605_launched_runs_is_empty_when_dispatch_log_is_not_utf_8(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "dispatch.log").write_bytes(b"launched 7 \xff\xfe\n")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch.World().launched_runs() == []


def test_4605_main_prints_stalled_for_a_run_held_for_a_silent_exit_that_restarted_live_and_then_went_silent_past_the_stall_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    world = FakeWorld({"live": ["7"], "clock": 1000},
                      {"live": [], "clock": 1001},
                      {"live": ["7"], "clock": 1010, "activity": {"7": 1000}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (0, "stalled 7\n")


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_issue_states_reads_the_seen_issues_states_through_the_rest_listing_issue_4663(
        fake_processes, monkeypatch, dispatch, driver):
    import importlib.util
    spec = importlib.util.spec_from_file_location("exp_dispatch_real_4663", dispatch.__file__)
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    path = "repos/{owner}/{repo}/issues?state=all&per_page=100&page="
    fake_processes.answers({
        "gh api " + path + "1": (0, '[{"number":5,"state":"open"},{"number":6,"state":"closed"},'
                                    '{"number":7,"state":"open","pull_request":{}}]', ""),
        "gh api " + path + "2": (0, "[]", ""),
    }, default=(1, "", "HTTP 403: GraphQL refused"), exact=True)

    assert real.issue_states(["5", "6", "7", "9"]) == {"5": "OPEN", "6": "CLOSED"}


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_parked_issues_reads_the_open_parked_issues_through_the_rest_listing_issue_4663(
        fake_processes, monkeypatch, dispatch, driver):
    import importlib.util
    spec = importlib.util.spec_from_file_location("exp_dispatch_parked_4663", dispatch.__file__)
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    path = "repos/{owner}/{repo}/issues?state=open&labels=parked&per_page=100&page="
    fake_processes.answers({
        "gh api " + path + "1": (0, '[{"number":5,"state":"open"},{"number":8,"state":"open"},'
                                    '{"number":9,"state":"open","pull_request":{}}]', ""),
        "gh api " + path + "2": (0, "[]", ""),
    }, default=(1, "", "HTTP 403: GraphQL refused"), exact=True)

    assert real.parked_issues() == {"5", "8"}


def test_run_worktrees_leaves_out_a_regular_file_issue_4658(monkeypatch, tmp_path):
    dispatch_live = importlib.import_module("veri.dispatch_live")
    (tmp_path / ".tdd" / "wt" / "4001").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "note.txt").write_text("stray\n")
    monkeypatch.setattr(dispatch_live.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch_live.World().run_worktrees() == ["4001"]


def test_run_worktrees_leaves_out_a_directory_whose_name_is_not_an_issue_number_issue_5246(monkeypatch, tmp_path):
    dispatch_live = importlib.import_module("veri.dispatch_live")
    (tmp_path / ".tdd" / "wt" / "4001").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "rv5239").mkdir(parents=True)
    monkeypatch.setattr(dispatch_live.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch_live.World().run_worktrees() == ["4001"]


def test_a_stray_file_in_the_worktrees_directory_holds_no_slot_issue_4658(dispatch, monkeypatch, tmp_path):
    dispatch_live = importlib.import_module("veri.dispatch_live")
    (tmp_path / ".tdd" / "wt").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "note.txt").write_text("stray\n")
    monkeypatch.setattr(dispatch_live.layout, "main_tree", lambda **_: str(tmp_path))
    real = dispatch_live.World()
    world = FakeWorld({"live": [], "queue": ["12"]})
    world.run_worktrees = real.run_worktrees
    world.restarting = real.restarting

    dispatch.step(dispatch.State(1), world)

    assert world.launched == ["12"]


def _auto_poll(dispatch, tick, role_state=("n=auto",)):
    """One poll of dispatch following a role state; (exit code, the target it left, the world)."""
    world = FakeWorld(tick, role_state=role_state)
    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)
    return code, state.target, world


@pytest.mark.parametrize("budget, w_other, live, queue, target", [
    ((4, 3), 3, [], ["12", "13"], 1),
    ((8, 2), 2, [], ["12", "13", "14", "15"], 3),
    ((8, 2), 2, ["5"], ["12"], 2),
], ids=["t-minus-w-other-below-d-gives-1", "room-for-3-gives-3", "a-queue-of-1-caps-at-live-plus-1"])
def test_4805_under_n_auto_dispatch_sets_the_target_floor_t_minus_w_other_over_d_at_least_1_at_most_live_plus_the_queue(
        dispatch, budget, w_other, live, queue, target):
    code, found, world = _auto_poll(dispatch, {"live": live, "alive": live, "queue": queue, "budget": budget,
                                               "w_other": w_other})

    assert (code, found, world.complained) == (None, target, [])


def test_4805_under_n_auto_dispatch_launches_up_to_the_target_t_leaves_and_no_further(dispatch):
    queue = ["12", "13", "14", "15"]
    ticks = [{"live": queue[:k], "alive": queue[:k], "queue": queue[k:], "budget": (8, 2), "w_other": 2} for k in range(5)]
    world = FakeWorld(*ticks, role_state=["n=auto"])

    code = dispatch.main([], world=world)

    assert (code, world.launched) == (None, ["12", "13", "14"])


def test_4805_under_n_auto_a_restart_in_flight_holds_the_slot_the_queue_cap_leaves_so_nothing_launches(dispatch):
    tick = {"queue": ["12"], "restarting": ["7"], "worktrees": ["7"], "budget": (8, 2), "w_other": 2}

    code, target, world = _auto_poll(dispatch, tick)

    assert (code, target, world.launched) == (None, 1, [])


def test_4805_a_numeric_n_line_after_n_auto_sets_dispatchs_target_to_the_number(dispatch):
    tick = {"queue": ["12", "13", "14", "15"], "budget": (8, 2), "w_other": 2}

    code, target, world = _auto_poll(dispatch, tick, role_state=["n=auto", "n=2"])

    assert (code, target) == (None, 2)


def test_4805_an_unexpired_timed_n_wins_over_n_auto(dispatch):
    lines = ["n=auto", "timed-n 1 2026-11-07T10:00:00 5 until 2026-11-07T11:00:00"]
    tick = {"queue": ["12"], "budget": (4, 3), "w_other": 3, "clock": datetime(2026, 11, 7, 10, 30).timestamp()}

    code, target, world = _auto_poll(dispatch, tick, role_state=lines)

    assert (code, target, world.budget_written) == (None, 5, [10])


@pytest.mark.parametrize("n, need", [("auto", 10), ("3", 6)], ids=["auto-writes-c", "numeric-writes-max-n-live-times-d"])
def test_4805_with_n_auto_dispatch_writes_the_lanes_need_as_c_and_with_a_numeric_n_as_max_n_live_times_d(dispatch, n, need):
    _, _, world = _auto_poll(dispatch, {"live": ["5"], "alive": ["5"], "capacity": 10, "budget": (6, 0)},
                             role_state=["n=" + n])

    assert world.budget_written == [need]


def test_4805_the_real_worlds_w_other_is_leg_registry_other_workers_over_the_legs_directory_and_its_c_the_capacity(dispatch, monkeypatch, tmp_path):
    import leg_registry
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(tmp_path / "legs"))
    monkeypatch.setattr(leg_registry, "other_workers", lambda legs: {str(tmp_path / "legs"): 7}[legs])
    with open(os.environ["VERI_TEST_CEILING_FILE"], "w") as f:
        f.write("10\n2026-11-19\n")

    assert (dispatch.World().other_workers(), dispatch.World().capacity()) == (7, 10)


FLOOR_LOWERING = (1700000600, 2, 2, "tests/a.py::test_x,tests/b.py::test_y")


def test_4806_a_lowering_from_t_2_lowers_a_numeric_n_of_3_to_2_records_a_veri_load_message_and_prints_n_lowered(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])

    code = dispatch.main([], world=world)

    written = world.role_state_written[-1] if world.role_state_written else []
    message = [line for line in written if line.startswith("message ")]
    assert (code, "".join(world.said), written[:2], len(message)) == (
        None, "t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n"
              "n-lowered 3 2 tests/a.py::test_x,tests/b.py::test_y\n", ["n=3", "n=2"], 1)
    assert all(word in message[0] for word in ("veri (load)", " 3 ", " 2 ", "tests/a.py::test_x,tests/b.py::test_y"))


def test_4806_with_n_1_a_lowering_from_t_2_writes_no_n_line_and_prints_no_n_lowered(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=1"])

    code = dispatch.main([], world=world)

    assert (code, "".join(world.said), world.role_state_written) == (
        None, "t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n", [])


def test_4806_a_lowering_from_t_above_2_prints_t_lowered_and_leaves_n_unchanged(dispatch):
    world = FakeWorld({"lowering": LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])

    code = dispatch.main([], world=world)

    assert (code, "".join(world.said), world.role_state_written) == (
        None, "t-lowered 6 4 tests/a.py::test_x,tests/b.py::test_y\n", [])


def test_4806_the_same_lowering_record_seen_on_a_second_poll_lowers_nothing_more(dispatch):
    tick = {"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}
    world = FakeWorld(tick, tick, tick, role_state=["n=3"])

    code = dispatch.main([], world=world)

    assert (code, world.waits, [lines[-2] for lines in world.role_state_written], "".join(world.said).count("n-lowered")) == (
        None, 3, ["n=2"], 1)


def test_4806_a_lowering_over_an_unexpired_timed_n_of_4_records_n_3_and_expires_it_so_the_next_target_is_3(dispatch):
    timed = "timed-n 1 2026-11-27T10:00:00 4 until 2099-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=2", timed])

    state, _ = dispatch.step(dispatch.State(0, follows_role_state=True), world)
    world.wait()
    state, code = dispatch.step(state, world)

    written = world.role_state_written[-1]
    assert (code, state.target, timed in written, written[:2]) == (None, 3, False, ["n=2", "n=3"])


def test_4806_a_lowering_deletes_every_unexpired_timed_n_so_an_earlier_one_below_the_new_n_never_takes_over(dispatch):
    low = "timed-n 1 2026-11-27T10:00:00 1 until 2099-01-01T00:00:00"
    high = "timed-n 2 2026-11-27T10:05:00 4 until 2099-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=5", low, high])

    state, _ = dispatch.step(dispatch.State(0, follows_role_state=True), world)
    world.wait()
    state, code = dispatch.step(state, world)

    written = world.role_state_written[-1]
    assert (code, state.target, low in written, high in written, written[:2]) == (None, 3, False, False, ["n=5", "n=3"])


def test_4806_a_lowering_keeps_an_already_expired_timed_n_line(dispatch):
    gone = "timed-n 1 2026-11-27T10:00:00 6 until 2000-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"],
                       "clock": datetime(2026, 11, 27, 12).timestamp()}, role_state=["n=3", gone])

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    assert (code, world.role_state_written[-1][:3]) == (None, ["n=3", gone, "n=2"])


def test_4806_a_lowering_keeps_a_timed_n_line_whose_expiry_is_exactly_now(dispatch):
    edge = "timed-n 1 2026-11-27T10:00:00 6 until 2026-11-27T12:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"],
                       "clock": datetime(2026, 11, 27, 12).timestamp()}, role_state=["n=3", edge])

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    assert (code, world.role_state_written[-1][:3]) == (None, ["n=3", edge, "n=2"])


def test_4806_under_n_auto_with_an_unexpired_timed_n_of_3_a_lowering_from_t_2_keeps_the_lanes_auto(dispatch):
    timed = "timed-n 1 2026-11-27T10:00:00 3 until 2099-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=auto", timed])

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    assert (code, world.role_state_written, [line for line in world.said if line.startswith("n-lowered")]) == (
        None, [], [])


def test_4806_a_role_state_gone_malformed_at_lowering_time_records_and_prints_nothing(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])
    reads = []

    def role_state():
        reads.append(1)
        return ["n=3"] if len(reads) == 1 else ["n=3", "timed-n 1 2026-11-27T10:00:00 oops"]
    world.role_state = role_state

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    recorded = [line for line in world.notified_lines if line.startswith(dispatch.LOWERED_LINE)]
    assert (len(reads) > 1, world.said, recorded, world.role_state_written) == (True, [], [], [])


def test_4806_after_the_lowering_with_live_3_and_n_2_dispatch_launches_nothing_until_live_is_below_2(dispatch):
    three = {"live": ["7", "8", "9"], "alive": ["7", "8", "9"], "queue": ["12"], "lowering": FLOOR_LOWERING}
    two = {**three, "live": ["7", "8"], "alive": ["7", "8"], "no_worktree": ["9"], "closing": {"9": "done 9 https://github.com/o/r/pull/9"}}
    first = FakeWorld(three, three, role_state=["n=3"])
    dispatch.main([], world=first)
    second = FakeWorld(two, two, role_state=first.role_state_lines, notified=first.notified_lines)
    dispatch.main([], world=second)
    third = FakeWorld({**three, "live": ["7"], "alive": ["7"]}, role_state=first.role_state_lines,
                      notified=second.notified_lines)
    dispatch.main([], world=third)

    assert (first.launched, first.waits, second.launched, third.launched) == ([], 2, [], ["12"])


def test_4806_under_n_auto_a_lowering_from_t_2_changes_no_role_state(dispatch):
    tick = {"lowering": FLOOR_LOWERING, "live": ["5"], "alive": ["5"], "queue": ["12"], "budget": (8, 2), "w_other": 2}

    code, target, world = _auto_poll(dispatch, tick)

    assert (code, target, world.role_state_written, [line for line in world.said if line.startswith("n-lowered")]) == (
        None, 2, [], [])


def test_4806_under_target_a_lowering_from_t_2_changes_no_role_state(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])

    code = dispatch.main(["--target", "3"], world=world)

    assert (code, "".join(world.said), world.role_state_written) == (
        None, "t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n", [])


def test_4806_the_real_world_writes_the_lanes_role_state_file_whole(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")

    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev-mu.state").write_text("n=9\n")

    dispatch.World().write_role_state(["n=3", "n=2"])

    assert ((tmp_path / ".tdd" / "role-dev-mu.state").read_text(), dispatch.World().role_state()) == (
        "n=3\nn=2\n", ["n=3", "n=2"])


def test_5090_a_run_seen_live_whose_exit_is_already_recorded_and_not_relaunched_reports_nothing_when_it_leaves_live(
        dispatch):
    world = FakeWorld({"live": ["7"], "conductors": {"7": "4242@Fri_Dec_4_10:00:00_2026"}},
                      {"closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      notified=["logged 0", "exited 7 0 4242@Fri_Dec_4_10:00:00_2026"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (watching, code, world.said, [line for line in world.notified_lines if line.startswith("exited ")]) == (
        None, None, [], ["exited 7 0 4242@Fri_Dec_4_10:00:00_2026"])


def test_5090_a_run_seen_live_whose_recorded_exit_is_followed_by_a_launch_reports_its_next_exit_once(dispatch):
    world = FakeWorld({"live": ["7"]}, {"closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      notified=["logged 0", "exited 7 0"], logged=["7"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)
    _, rearmed = dispatch.step(dispatch.State(target=0), world)

    assert (watching, code, rearmed, world.said,
            [line for line in world.notified_lines if line.startswith("exited ")]) == (
        None, 0, None, ["done 7 https://github.com/o/r/pull/9\n"], ["exited 7 1"])


def test_5090_a_run_seen_live_under_a_new_conductor_after_its_recorded_exit_reports_its_next_exit_with_no_launch_logged(
        dispatch):
    world = FakeWorld({"live": ["7"], "conductors": {"7": "5151@Fri_Dec_4_11:00:00_2026"}},
                      {"closing": {"7": "bail 7"}},
                      notified=["logged 0", "exited 7 0 4242@Fri_Dec_4_10:00:00_2026"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (watching, code, world.said, [line for line in world.notified_lines if line.startswith("exited ")]) == (
        None, 0, ["bail 7\n"], ["exited 7 0 5151@Fri_Dec_4_11:00:00_2026"])


def test_5090_the_real_world_names_a_conductor_by_its_pid_files_pid_and_start_time(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    run = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    run.mkdir(parents=True)

    (run / "conductor.pid").write_text("4242\nFri Dec  4 10:00:00 2026\n")
    both = dispatch.World().conductor_identity("7")
    (run / "conductor.pid").write_text("4242\n")
    one_line = dispatch.World().conductor_identity("7")
    (run / "conductor.pid").unlink()

    assert (both, one_line, dispatch.World().conductor_identity("7")) == (
        "4242@Fri_Dec_4_10:00:00_2026", "4242@", None)


def test_main_with_max_reports_stalled_in_the_call_where_the_silence_summed_across_consecutive_max_calls_reaches_the_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "100")
    run = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    first = FakeWorld({**run, "clock": 1000}, {**run, "clock": 1030}, {**run, "clock": 1060}, {**run, "clock": 1060},
                      logged=("7",), notified=("logged 0",))
    assert dispatch.main(["--target", "1", "--max", "60"], world=first) == 3

    second = FakeWorld({**run, "clock": 1060}, {**run, "clock": 1100}, {**run, "clock": 1120},
                       {**run, "clock": 1120}, notified=first.notified_lines, logged=first.logged)
    code = dispatch.main(["--target", "1", "--max", "60"], world=second)

    assert (code, "".join(first.said), "".join(second.said)) == (0, "", "stalled 7\n")


def test_main_with_max_prints_no_stalled_line_while_the_silence_summed_across_consecutive_max_calls_is_under_the_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "100")
    run = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    first = FakeWorld({**run, "clock": 1000}, {**run, "clock": 1030}, {**run, "clock": 1060}, {**run, "clock": 1060},
                      logged=("7",), notified=("logged 0",))
    assert dispatch.main(["--target", "1", "--max", "60"], world=first) == 3

    second = FakeWorld({**run, "clock": 1060}, {**run, "clock": 1070}, {**run, "clock": 1080},
                       {**run, "clock": 1080}, notified=first.notified_lines, logged=first.logged)
    code = dispatch.main(["--target", "1", "--max", "20"], world=second)

    assert (code, "".join(first.said), "".join(second.said)) == (3, "", "")


def test_main_with_max_after_a_call_that_ended_on_stalled_counts_the_silence_from_its_own_start_and_prints_no_second_stalled_line(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "100")
    run = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    first = FakeWorld({**run, "clock": 1000}, {**run, "clock": 1030}, {**run, "clock": 1060}, {**run, "clock": 1060},
                      logged=("7",), notified=("logged 0",))
    assert dispatch.main(["--target", "1", "--max", "60"], world=first) == 3
    second = FakeWorld({**run, "clock": 1060}, {**run, "clock": 1100}, {**run, "clock": 1120},
                       {**run, "clock": 1120}, notified=first.notified_lines, logged=first.logged)
    assert dispatch.main(["--target", "1", "--max", "60"], world=second) == 0

    third = FakeWorld({**run, "clock": 1120}, {**run, "clock": 1130}, {**run, "clock": 1140},
                      {**run, "clock": 1140}, notified=second.notified_lines, logged=second.logged)
    code = dispatch.main(["--target", "1", "--max", "20"], world=third)

    assert (code, "".join(third.said)) == (3, "")


def test_run_prs_second_listing_of_an_unchanged_list_sends_its_tag_and_answers_the_same_over_a_304_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_DISPATCH_OVERLAP_POLL", "0")
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    pulls = [{"number": 90, "state": "open", "draft": True, "html_url": "https://github.com/o/r/pull/90", "labels": [],
              "head": {"ref": "tdd/80-other", "sha": "aaa", "repo": {"full_name": "o/r"}},
              "base": {"repo": {"full_name": "o/r"}}}]
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/pulls?"):
            head = "HTTP/2.0 %s\nContent-Type: application/json\nEtag: W/\"pulls\"\n\n"
            if 'If-None-Match: W/"pulls"' in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(pulls), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.run_prs()
    second = dispatch.run_prs()

    listed = [("https://github.com/o/r/pull/90", 90, "aaa")]
    assert (first, second, reads) == (listed, listed, [200, 304])


def test_run_prs_second_listing_has_a_run_pr_opened_since_the_first_from_a_read_answered_200_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_DISPATCH_OVERLAP_POLL", "0")
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    older, opened = [{"number": number, "state": "open", "draft": True, "labels": [],
                      "html_url": "https://github.com/o/r/pull/%d" % number,
                      "head": {"ref": ref, "sha": sha, "repo": {"full_name": "o/r"}},
                      "base": {"repo": {"full_name": "o/r"}}}
                     for number, ref, sha in ((90, "tdd/80-other", "aaa"), (91, "tdd/81-new", "bbb"))]
    served = {"tag": 'W/"one"', "pulls": [older]}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/pulls?"):
            head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % served["tag"]
            if "If-None-Match: " + served["tag"] in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(served["pulls"]), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.run_prs()
    served.update(tag='W/"two"', pulls=[older, opened])
    second = dispatch.run_prs()

    listed = [("https://github.com/o/r/pull/90", 90, "aaa"), ("https://github.com/o/r/pull/91", 91, "bbb")]
    assert (first, second, reads) == (listed[:1], listed, [200, 200])


def test_parked_issues_second_listing_of_an_unchanged_list_sends_its_tag_and_answers_the_same_over_a_304_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"])
    parked = [{"number": 5, "state": "open"}, {"number": 8, "state": "open"}]
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/issues?state=open&labels=parked&"):
            head = "HTTP/2.0 %s\nContent-Type: application/json\nEtag: W/\"parked\"\n\n"
            if 'If-None-Match: W/"parked"' in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(parked), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.parked_issues()
    second = dispatch.parked_issues()

    assert (first, second, reads) == ({"5", "8"}, {"5", "8"}, [200, 304])


def test_parked_issues_second_listing_has_an_issue_labelled_parked_since_the_first_from_a_read_answered_200_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"])
    served = {"tag": 'W/"one"', "parked": [{"number": 5, "state": "open"}]}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/issues?state=open&labels=parked&"):
            head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % served["tag"]
            if "If-None-Match: " + served["tag"] in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(served["parked"]), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.parked_issues()
    served.update(tag='W/"two"', parked=[{"number": 5, "state": "open"}, {"number": 8, "state": "open"}])
    second = dispatch.parked_issues()

    assert (first, second, reads) == ({"5"}, {"5", "8"}, [200, 200])

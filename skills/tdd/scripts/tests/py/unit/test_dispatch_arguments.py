"""In-process cases for veri/dispatch.py: the usage line and the arguments and settings main refuses or accepts."""
import importlib

import pytest
from dispatch_support import (
    _StopWaiting,
    _tick,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)

from dispatch_world import FakeWorld

_USAGE_LINE = "usage: dispatch.sh [--target <N>]  (N a whole number >= 0; --target 0 holds dispatch: keeps watching and reporting exits, launches nothing; with no --target, N and the launch order come from .tdd/role-dev.state in the main working tree (.tdd/role-dev-<lane>.state under a VERI_LABEL of ready-for-agent:<lane>): its last n= line (a whole number, or auto: floor((T - W_other)/d), at least 1, at most live + the launchable queue), overridden by an unexpired timed-n line, and each override line pulls the issue it names to the front; exit 2 if that file is unreadable, has no n= line, or has a malformed n=, timed-n or override line; at its first poll, then at most once per VERI_RELEASE_PARKS_INTERVAL seconds (default 300), it releases, as release-issue.sh does, each parked issue whose Blocked by: issues have all closed; a transient queue-read failure is retried until VERI_DISPATCH_TRANSIENT_BOUND seconds (default 300) of consecutive failed reads, any other failed queue read, save a rate limit, exits 2)\n"


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_with_no_target_prints_the_usage_line_on_stderr_and_exits_2(run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


@pytest.mark.parametrize("bad", [["0"], ["-5"], ["1.5"], ["abc"], []], ids=["zero", "negative", "fraction", "word", "missing"])
def test_main_with_max_not_a_whole_number_above_zero_exits_2_before_any_launch_with_the_usage_line(dispatch, bad):
    world = FakeWorld({"live": [], "queue": ["12"]})

    code = dispatch.main(["--target", "1", "--max", *bad], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


def test_main_with_a_non_integer_stall_window_prints_the_usage_on_stderr_and_exits_2_before_any_launch(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "abc")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.launched) == (2, [], [_USAGE_LINE], [])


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


@pytest.mark.parametrize("value", ["0", "two", "-3", "2.5", ""])
def test_4453_a_veri_conductor_test_workers_not_a_whole_number_of_at_least_1_exits_2_naming_it_before_any_poll(dispatch, monkeypatch, value):
    monkeypatch.setenv("VERI_CONDUCTOR_TEST_WORKERS", value)
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.reads, "VERI_CONDUCTOR_TEST_WORKERS" in "".join(world.complained)) == (2, [], [], True)

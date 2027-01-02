"""In-process cases for veri/supervise.py: attempt_once and the trap, given a launch."""
import importlib
import os
import pathlib
import signal

import pytest
from supervise_unit_support import (
    a_launch,
    leaf_launched,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import leaf_watch

import process_fakes


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_attempt_once_given_a_launch_starts_its_command_in_its_environment_over_its_cleared_files_and_answers_from_its_exit_code_file(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    for stale in (launch.log, launch.rcfile, launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]):
        pathlib.Path(stale).write_text("9\n")
    found = []

    def starting():
        found.extend((os.path.exists(launch.rcfile), pathlib.Path(launch.log).read_text(),
                      os.path.exists(launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"])))
        pathlib.Path(launch.rcfile).write_text("3\n")

    launched = leaf_launched(monkeypatch, fake_processes, {}, on_launch=starting)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})

    def preexec():
        pass

    status, reason, rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, preexec)

    (argv, kwargs), = [(argv, kwargs) for argv, kwargs in launched.seen if argv[0] == "/bin/sh"]
    assert argv[3:] == ["sh", launch.log, launch.rcfile, "leaf", "--flag", "a b"]
    env = {k: v for k, v in kwargs["env"].items() if k != "VERI_LEAF_DEADLINE"}
    assert (env, kwargs["preexec_fn"]) == (launch.leaf_env, preexec)
    assert found == [False, "", False]
    assert (status, reason, rc) == ("failure", "", "3")


def test_attempt_once_given_a_launch_kills_at_its_watchs_timeout_and_grace_and_names_the_leaf_by_its_name(
        monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "40")
    monkeypatch.setenv("VERI_ISSUE", "42")
    launch = a_launch(supervise, tmp_path, watch=leaf_watch.Watch(False, "100", "180", "7", 2.5))
    clock, polls, graces = {"t": 1000}, [], []

    def pause(poll):
        polls.append(poll)
        clock["t"] += 30

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "kill_tree", lambda _leaf, kill_poll: graces.append(kill_poll))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda _leaf, kill_poll: graces.append(kill_poll))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)

    status, reason, _rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, None)

    events = (tmp_path / ".tdd" / "events.jsonl").read_text()
    assert (status, reason) == ("killed-stuck", "hard timeout 100s exceeded")
    assert (polls, graces) == (["7"] * 4, [2.5])
    assert '"exp-leaf"' in events


@pytest.mark.parametrize("given_on_exit", [True, False], ids=["on_exit", "default"])
def test_trap_given_a_launch_kills_the_leaf_with_its_watchs_grace_and_writes_2_to_its_exit_file_on_a_signal_not_ignored(
        monkeypatch, tmp_path, supervise, given_on_exit):
    launch = a_launch(supervise, tmp_path, watch=leaf_watch.Watch(False, "100", "180", "1", 2.5))
    holder = supervise.LeafHolder()
    holder.launching, holder.leaf, holder.seen = False, object(), {31: "started"}
    calls, handlers = [], {}
    monkeypatch.setattr(supervise.signal, "signal", lambda sig, handler: handlers.setdefault(sig, handler))
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, grace: calls.append(("kill_tree", leaf, grace)))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, grace: calls.append(("kill_tree", leaf, grace)))
    monkeypatch.setattr(supervise, "end_seen", lambda seen, grace: calls.append(("end_seen", seen, grace)))
    monkeypatch.setattr(supervise.os, "_exit", lambda code: calls.append(("_exit", code)))
    on_exit = (lambda: calls.append(("on_exit",)),) if given_on_exit else ()

    supervise.trap(holder, launch, {signal.SIGHUP}, *on_exit)
    handlers[signal.SIGTERM](signal.SIGTERM, None)

    assert set(handlers) == {signal.SIGTERM, signal.SIGINT}
    assert calls == [("kill_tree", holder.leaf, 2.5), ("end_seen", holder.seen, 2.5),
                     *([("on_exit",)] if given_on_exit else []), ("_exit", 2)]
    assert pathlib.Path(launch.exitfile).read_text().strip() == "2"


def test_attempt_once_given_a_leaf_whose_exit_code_file_appears_as_poll_finds_it_ended_answers_from_the_file_not_killed_external(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "pause", lambda _poll: None)

    def poll(_leaf):
        pathlib.Path(launch.rcfile).write_text("0\n")
        return 0

    monkeypatch.setattr(process_fakes.FakePopen, "poll", poll)

    status, reason, rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert (status, reason, rc) == ("success", "", "0")


def test_clocks_stuck_reason_reports_the_idle_tool_over_the_silent_log_when_both_windows_expire_in_the_same_turn_6536(
        monkeypatch, tmp_path, supervise):
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: "1000")
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 7.0)
    watch = leaf_watch.Watch(True, "100000", "100", "1", 0.0, "100")
    clocks = leaf_watch.Clocks(str(tmp_path / "log"), str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    reasons = [clocks.stuck_reason(t, t, 4242) for t in (1000, 1101)]

    assert reasons == ["", "no descendant CPU for 101s (VERI_TOOL_IDLE window 100s)"]


def test_attempt_once_reaps_a_leaf_that_has_written_its_exit_code_file_but_not_yet_exited_before_returning_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    reaped = []
    leaf_launched(monkeypatch, fake_processes, {}, on_launch=lambda: pathlib.Path(launch.rcfile).write_text("0\n"))
    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: reaped.append(self.pid) or 0)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert process_fakes.FakePopen.pid in reaped


def test_attempt_once_removes_the_lock_wait_marker_the_leaf_left_behind_before_returning_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    marker = pathlib.Path(launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"])

    def launched():
        marker.write_text("")
        pathlib.Path(launch.rcfile).write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {}, on_launch=launched)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert not marker.exists()


def test_attempt_once_scans_for_the_leafs_descendants_once_per_awake_second_however_many_turns_fall_in_it_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    launch = a_launch(supervise, tmp_path)
    clock, scans = {"a": 1000}, []
    later_turns = iter([1000, 1000, 1001, 1001])

    def pause(_poll):
        a = next(later_turns, None)
        if a is None:
            pathlib.Path(launch.rcfile).write_text("0\n")
        else:
            clock["a"] = a

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: scans.append(clock["a"]) or {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["a"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["a"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["a"])
    monkeypatch.setattr(leaf_watch, "pause", pause)

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert scans == [1000, 1001]


def test_attempt_once_ends_what_an_ended_leaf_started_with_its_watchs_kill_poll_grace_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path, watch=leaf_watch.Watch(False, "100", "180", "1", 2.5))
    graces = []
    leaf_launched(monkeypatch, fake_processes, {}, on_launch=lambda: pathlib.Path(launch.rcfile).write_text("0\n"))
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "end_seen", lambda _seen, grace: graces.append(grace))

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert graces == [2.5]

"""In-process cases for veri/dispatch.py: the stalled line and the liveness sources the stall window is measured from."""
import importlib

import pytest
from dispatch_support import (
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)

from dispatch_world import FakeWorld


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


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

    assert (now, code, capsys.readouterr().out) == ([1003], None, "")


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

    assert (capsys.readouterr().out, code, now) == ("", None, [1003])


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

    assert (code, capsys.readouterr().out, now) == (None, "", [1003])


def test_4605_main_prints_stalled_for_a_run_held_for_a_silent_exit_that_restarted_live_and_then_went_silent_past_the_stall_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    world = FakeWorld({"live": ["7"], "clock": 1000},
                      {"live": [], "clock": 1001},
                      {"live": ["7"], "clock": 1010, "activity": {"7": 1000}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (0, "stalled 7\n")

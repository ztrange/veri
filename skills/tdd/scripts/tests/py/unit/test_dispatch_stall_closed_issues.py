"""In-process cases for veri/dispatch.py: the stall check over run directories of closed issues."""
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


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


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

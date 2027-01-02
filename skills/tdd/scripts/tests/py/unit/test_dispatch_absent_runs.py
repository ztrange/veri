"""In-process cases for veri/dispatch.py: a seen run absent for a while or restarting is not reported as exited."""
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

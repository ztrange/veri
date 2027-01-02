"""In-process cases for veri/dispatch.py: which runs hold a slot across restarts, pid files and stray files."""
import importlib
import subprocess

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


def test_main_launches_nothing_on_any_tick_across_a_restart_of_one_of_two_slot_holding_runs_at_target_2_issue_3495(
        dispatch):
    restarting = {"restarting": ["7"], "worktrees": ["7"], "queue": ["12"]}
    world = FakeWorld({"live": ["5", "7"], **restarting}, {"live": ["5"], **restarting}, {"live": ["5", "7"], **restarting})

    dispatch.main(["--target", "2"], world=world)

    assert (world.launched, world.waits) == ([], 3)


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

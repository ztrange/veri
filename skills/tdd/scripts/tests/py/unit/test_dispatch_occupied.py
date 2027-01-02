"""In-process cases for veri/dispatch.py: an issue whose run worktree another process occupies is skipped."""
import importlib
import os
import types

import pytest
from dispatch_support import (
    _overlap_case,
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
    """A fake of lsof's runner: the process boundary only. It answers <stdout>'s pids for `lsof -t +D <directory>` and as `p<pid>` field lines for `lsof -F pc +D <directory>`, with or without `-w`."""
    def run(argv, **kwargs):
        assert argv in (["lsof", "-t", "+D", directory], ["lsof", "-F", "pc", "+D", directory],
                        ["lsof", "-w", "-F", "pc", "+D", directory])
        if "-F" in argv:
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

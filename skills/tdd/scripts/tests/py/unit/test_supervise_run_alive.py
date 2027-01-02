"""In-process cases for veri/supervise.py: the run-alive events written while a leaf lives."""
import importlib
import pathlib

import pytest
from supervise_unit_support import (
    a_launch,
    leaf_launched,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import leaf_watch


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_a_leaf_living_2_5_run_alive_intervals_leaves_exactly_two_run_alive_events_5985(monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "10")
    monkeypatch.setenv("VERI_ISSUE", "42")
    clock = {"t": 1000}
    rcfile = tmp_path / ".tdd" / "develop-red.rc"

    def pause(_poll):
        clock["t"] += 1
        if clock["t"] >= 1025:
            rcfile.write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
    watch = leaf_watch.Watch(False, "100000", "180", "1", 0.0)

    status, _reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(),
        a_launch(supervise, tmp_path, name="develop-red", cmd=["leaf"], log=".tdd/develop-red.log", rcfile=str(rcfile),
                 leaf_env=env, watch=watch),
        None)

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    alive = [line for line in lines if '"event":"run-alive"' in line.replace(" ", "")]
    assert (status, len(alive), all('"develop-red"' in line and '"42"' in line for line in alive)) == ("success", 2, True)


def test_a_run_alive_interval_of_0_writes_no_run_alive_event_however_long_the_leaf_lives_5985(monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "0")
    monkeypatch.setenv("VERI_ISSUE", "42")
    clock = {"t": 1000}
    rcfile = tmp_path / ".tdd" / "develop-red.rc"

    def pause(_poll):
        clock["t"] += 1
        if clock["t"] >= 1025:
            rcfile.write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
    watch = leaf_watch.Watch(False, "100000", "180", "1", 0.0)

    status, _reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(),
        a_launch(supervise, tmp_path, name="develop-red", cmd=["leaf"], log=".tdd/develop-red.log", rcfile=str(rcfile),
                 leaf_env=env, watch=watch),
        None)

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    alive = [line for line in lines if '"event":"run-alive"' in line.replace(" ", "")]
    assert (status, len(alive)) == ("success", 0)


def test_a_turn_arriving_2_5_run_alive_intervals_late_is_made_up_with_a_run_alive_on_that_turn_and_the_next(monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "10")
    monkeypatch.setenv("VERI_ISSUE", "42")
    launch = a_launch(supervise, tmp_path, watch=leaf_watch.Watch(False, "100000", "180", "1", 0.0))
    clock = {"t": 1000}
    turns = iter([1025, 1026, 1027])

    def pause(_poll):
        later = next(turns, None)
        if later is None:
            pathlib.Path(launch.rcfile).write_text("0\n")
        else:
            clock["t"] = later

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)

    status, _reason, _rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, None)

    events = (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()
    alive = [line for line in events if '"event":"run-alive"' in line.replace(" ", "")]
    assert (status, len(alive)) == ("success", 2)

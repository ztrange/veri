"""In-process cases for veri/supervise.py: the lock-wait marker a leaf leaves while it waits for the full-run lock."""
import importlib

import pytest
from supervise_unit_support import (
    HARD_TIMEOUT,
    marker_outcome,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import launch_gates


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_the_exit_events_secs_leaves_out_the_time_the_leaf_waited_for_the_full_run_lock_6536(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    marked = []
    monkeypatch.setattr(launch_gates, "mark", lambda role, env, *fields: marked.append(fields))

    marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                   started="Mon Nov 16 10:00:00 2026")

    assert [field for fields in marked if fields[0] == "exit" for field in fields if field.startswith("secs=")] == [
        "secs=30"]


def test_a_lock_wait_marker_its_waiter_removes_after_the_read_reads_as_not_waiting_never_raising_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    marker = tmp_path / "wait"

    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                          on_kill=lambda: marker.unlink(missing_ok=True)) == HARD_TIMEOUT


def test_a_lock_wait_marker_rewritten_after_the_read_is_judged_by_the_pid_that_was_read_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                          started="Mon Nov 16 10:00:00 2026", rewrite=True) == (0, "supervise[develop-red]: success")

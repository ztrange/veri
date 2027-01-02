"""In-process cases for veri/workqueue.py: the lock directory, its wait and its holder file."""
import importlib
import os
import time

import pytest
from workqueue_support import (
    STARTED,
    fake_git,
    no_ambient_tunables,  # noqa: F401
    queue_tree,
)


@pytest.fixture
def workqueue():
    return importlib.import_module("veri.workqueue")


def test_start_done_park_and_assign_take_the_lock_directory_polling_it_for_the_wait_times_20_reading_leading_zeros_as_decimal_and_release_it_on_every_path_issue_776(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    lock = tmp_path / ".tdd" / "workqueue.lock"
    queue.parent.mkdir()
    before = b"alpha\t12\tqueued\t\nalpha\t13\trunning\t\n"
    queue.write_bytes(before)
    sleeps = []
    monkeypatch.setattr(time, "sleep", sleeps.append)

    def run(argv, wait=None):
        if wait is None:
            monkeypatch.delenv("VERI_WORKQUEUE_LOCK_WAIT", raising=False)
        else:
            monkeypatch.setenv("VERI_WORKQUEUE_LOCK_WAIT", wait)
        sleeps.clear()
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    lock.mkdir()
    held = (2, "", "workqueue.sh: could not take the lock %s; holder unrecorded\n" % lock)
    assert run(["start", "alpha", "12"], "1") == held
    assert sleeps == [0.05] * 20
    assert run(["done", "alpha", "13", "abc123"], "010") == held
    assert sleeps == [0.05] * 200
    assert run(["start", "alpha", "12"], "08") == held
    assert sleeps == [0.05] * 160
    assert run(["park", "alpha", "13", "flaky"]) == held
    assert sleeps == [0.05] * 600
    assert run(["assign", "beta", "14"], "2") == held
    assert sleeps == [0.05] * 40
    assert queue.read_bytes() == before
    assert lock.is_dir()

    for wait in ("abc", "0.5"):
        for argv in (["start", "alpha", "12"], ["done", "alpha", "13", "abc123"], ["park", "alpha", "13", "flaky"], ["assign", "beta", "14"]):
            code, out, err = run(argv, wait)
            assert (code, out) == (2, ""), (wait, argv, code, out, err)
            assert "VERI_WORKQUEUE_LOCK_WAIT" in err, (wait, argv, err)
            assert "unknown subcommand" not in err, (wait, argv, err)
            assert queue.read_bytes() == before
    assert lock.is_dir()

    lock.rmdir()
    queue.write_bytes(before)
    assert run(["start", "beta", "12"]) == (1, "", "workqueue.sh: beta holds no queued item for issue 12\n")
    assert not lock.exists()
    assert run(["assign", "beta", "14"]) == (0, "", "")
    assert queue.read_bytes() == before + b"beta\t14\tqueued\t\n"
    assert not lock.exists()
    assert sleeps == []


def test_a_write_through_the_cli_that_cannot_take_the_lock_exits_2_without_touching_the_queue(tmp_path, fake_processes, run_cli, workqueue):
    queue = queue_tree(tmp_path, fake_processes)
    lock = tmp_path / ".tdd" / "workqueue.lock"
    before = b"alpha\t12\tqueued\t\n"
    queue.write_bytes(before)
    lock.mkdir()
    assert run_cli(workqueue, ["assign", "beta", "7"], env={"VERI_WORKQUEUE_LOCK_WAIT": "0"}) == (
        2, "", "workqueue.sh: could not take the lock %s; holder unrecorded\n" % lock)
    assert queue.read_bytes() == before
    assert lock.is_dir()


def test_a_failure_through_the_cli_after_the_lock_is_taken_exits_2_and_releases_the_lock(tmp_path, fake_processes, run_cli, workqueue):
    queue = queue_tree(tmp_path, fake_processes, mv_status=5)
    before = b"alpha\t12\tqueued\t\n"
    queue.write_bytes(before)
    assert run_cli(workqueue, ["start", "alpha", "12"])[0] == 2
    assert queue.read_bytes() == before
    assert not (tmp_path / ".tdd" / "workqueue.lock").exists()


def test_an_empty_veri_workqueue_lock_wait_waits_the_default_30_times_20_polls_like_an_unset_one(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    lock = tmp_path / ".tdd" / "workqueue.lock"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t12\tqueued\t\n")
    lock.mkdir()
    sleeps = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    monkeypatch.setenv("VERI_WORKQUEUE_LOCK_WAIT", "")

    code = workqueue.main(["start", "alpha", "12"])

    out, err = capsys.readouterr()
    assert (code, out, err, sleeps) == (2, "", "workqueue.sh: could not take the lock %s; holder unrecorded\n" % lock, [0.05] * 600)


def test_taking_the_lock_writes_the_takers_pid_and_start_time_to_the_holder_file_and_release_removes_it_with_the_directory_3993(
        tmp_path, fake_processes, run_cli, workqueue):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t12\tqueued\t\n")
    holder = tmp_path / ".tdd" / "workqueue.lock" / "holder"
    seen = []

    def mv(line, **_):
        seen.append(holder.read_text() if holder.exists() else None)
        _, source, target = line.split(" ")
        os.replace(source, target)
        return 0, "", ""

    fake_processes.answers({
        "git worktree list": (0, "worktree %s\n" % tmp_path, ""),
        "mv ": mv,
        "ps -o lstart= -p %d" % os.getpid(): (0, STARTED + "\n", ""),
    })

    code = run_cli(workqueue, ["start", "alpha", "12"])

    assert (code, seen, (tmp_path / ".tdd" / "workqueue.lock").exists()) == (
        (0, "", ""), ["%d\n%s\n" % (os.getpid(), STARTED)], False)


def given_up(tmp_path, fake_processes, run_cli, workqueue, holder):
    """A write through the CLI against a lock already held, whose holder file holds <holder> (None: no holder file)."""
    queue = queue_tree(tmp_path, fake_processes)
    queue.write_bytes(b"alpha\t12\tqueued\t\n")
    lock = tmp_path / ".tdd" / "workqueue.lock"
    lock.mkdir()
    if holder is not None:
        (lock / "holder").write_text(holder)
    return lock, run_cli(workqueue, ["start", "alpha", "12"], env={"VERI_WORKQUEUE_LOCK_WAIT": "0"})


def test_a_take_that_gives_up_on_a_lock_whose_holder_is_alive_exits_2_naming_the_lock_and_the_holders_pid_alive_3993(
        tmp_path, fake_processes, run_cli, workqueue):
    lock, ran = given_up(tmp_path, fake_processes, run_cli, workqueue, "%d\n%s\n" % (os.getpid(), STARTED))

    assert ran == (2, "", "workqueue.sh: could not take the lock %s; holder %d alive\n" % (lock, os.getpid()))


def test_a_take_that_gives_up_on_a_lock_whose_holder_is_dead_exits_2_naming_the_lock_and_the_holders_pid_dead_3993(
        tmp_path, fake_processes, run_cli, workqueue, monkeypatch):
    dead = 4242424

    def kill(pid, sig):
        if pid == dead:
            raise ProcessLookupError(3, "No such process")
        raise AssertionError("signal to an unexpected pid %d" % pid)

    monkeypatch.setattr(os, "kill", kill)
    lock, ran = given_up(tmp_path, fake_processes, run_cli, workqueue, "%d\n%s\n" % (dead, STARTED))

    assert ran == (2, "", "workqueue.sh: could not take the lock %s; holder %d dead\n" % (lock, dead))


def test_a_take_that_gives_up_on_a_lock_with_no_holder_file_exits_2_naming_the_lock_and_the_holder_unrecorded_3993(
        tmp_path, fake_processes, run_cli, workqueue):
    lock, ran = given_up(tmp_path, fake_processes, run_cli, workqueue, None)

    assert ran == (2, "", "workqueue.sh: could not take the lock %s; holder unrecorded\n" % lock)


def test_a_take_that_gives_up_on_a_lock_whose_holder_pid_is_live_but_started_at_another_time_names_it_dead_3993(
        tmp_path, fake_processes, run_cli, workqueue):
    lock, ran = given_up(tmp_path, fake_processes, run_cli, workqueue, "%d\nMon Jan  5 09:00:00 2026\n" % os.getpid())

    assert ran == (2, "", "workqueue.sh: could not take the lock %s; holder %d dead\n" % (lock, os.getpid()))


def test_a_take_that_gives_up_while_the_holder_file_vanishes_after_its_pid_is_read_names_that_pid_dead_with_exit_2_3993(
        tmp_path, fake_processes, run_cli, workqueue, monkeypatch):
    real = workqueue.pid_file.number_in

    def read_then_released(path):
        pid = real(path)
        if pid is not None and os.path.exists(path):
            os.remove(path)
        return pid

    monkeypatch.setattr(workqueue.pid_file, "number_in", read_then_released)
    lock, ran = given_up(tmp_path, fake_processes, run_cli, workqueue, "%d\n%s\n" % (os.getpid(), STARTED))

    assert ran == (2, "", "workqueue.sh: could not take the lock %s; holder %d dead\n" % (lock, os.getpid()))


def test_a_take_whose_holder_write_fails_leaves_no_lock_directory_behind_and_the_error_propagates_3993(
        tmp_path, fake_processes, monkeypatch, workqueue):
    queue = queue_tree(tmp_path, fake_processes)
    queue.write_bytes(b"alpha\t12\tqueued\t\n")
    lock = tmp_path / ".tdd" / "workqueue.lock"

    def full_disk(path, pid, atomic=False):
        raise OSError(28, "No space left on device", path)

    monkeypatch.setattr(workqueue.pid_file, "record", full_disk)

    with pytest.raises(OSError):
        workqueue.main(["start", "alpha", "12"])

    assert not lock.exists()

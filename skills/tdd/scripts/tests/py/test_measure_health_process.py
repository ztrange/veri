"""Cases for measure-health.sh that start real processes: the measurement it detaches, and the death of its caller."""
import calendar
import contextlib
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

from repo_builder import commit_all, git, new_repo

SCRIPT = Path(__file__).resolve().parents[2] / "measure-health.sh"
DRIVEN_CLOCK = """import time

_time, _monotonic, _sleep = time.time, time.monotonic, time.sleep


def _offset():
    with open(%r) as handle:
        return float(handle.read())


def _sleep_on_the_driven_clock(seconds):
    until = _monotonic() + _offset() + seconds
    while (left := until - _monotonic() - _offset()) > 0:
        _sleep(min(left, 0.05))


time.time = lambda: _time() + _offset()
time.monotonic = lambda: _monotonic() + _offset()
time.sleep = _sleep_on_the_driven_clock
"""


def running(pid):
    ps = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    return ps.returncode == 0 and not ps.stdout.strip().startswith("Z")


def number_written(path):
    with contextlib.suppress(FileNotFoundError, ValueError):
        return int(path.read_text())
    return None


@pytest.mark.process("measure-health.sh, its detached measurement and that measurement's fast command, the caller killed")
def test_a_measurement_whose_waiting_caller_is_dead_is_stopped_600_seconds_after_its_start(tmp_path):
    offset, fast_pid = tmp_path / "offset", tmp_path / "fast.pid"
    offset.write_text("0")
    (tmp_path / "clock").mkdir()
    (tmp_path / "clock" / "sitecustomize.py").write_text(DRIVEN_CLOCK % str(offset))
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / "CLAUDE.md").write_text("veri: fast tests: `echo $$ > '%s'; exec sleep 120`\n" % fast_pid)
    commit_all(wt, "tree")
    (wt / ".tdd").mkdir()
    wait_record = wt / ".tdd" / "issue-12-measure-health-wait"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, PYTHONPATH=str(tmp_path / "clock"), VERI_HOME=str(tmp_path / "veri-home"),
               VERI_POLL="0.05", VERI_STOP_KILL_GRACE="0.2")

    def drive_clock(seconds):
        (tmp_path / "offset.tmp").write_text(str(seconds))
        os.replace(tmp_path / "offset.tmp", offset)

    with open(tmp_path / "caller.log", "w") as log:
        caller = subprocess.Popen([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
    measurement = None
    try:
        deadline = time.monotonic() + 30
        while (number_written(fast_pid) is None or not wait_record.exists()) and time.monotonic() < deadline:
            time.sleep(0.05)
        fast = number_written(fast_pid)
        assert fast is not None, (tmp_path / "caller.log").read_text()
        measurement = os.getpgid(fast)
        assert wait_record.exists(), (tmp_path / "caller.log").read_text()
        time.sleep(1)

        os.killpg(caller.pid, signal.SIGKILL)
        caller.wait()
        drive_clock(500)
        time.sleep(0.5)
        running_before_the_limit = running(fast)

        drive_clock(601)
        deadline = time.monotonic() + 10
        while running(fast) and time.monotonic() < deadline:
            time.sleep(0.1)

        assert (running_before_the_limit, running(fast)) == (True, False)
    finally:
        for group in (caller.pid, measurement):
            if group is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(group, signal.SIGKILL)
        caller.wait()


STOPPED_CLOCK = """import time

_time = time.time


def _stopped_or_real():
    with open(%r) as handle:
        stopped = handle.read()
    return float(stopped) if stopped else _time()


time.time = _stopped_or_real
"""


@pytest.mark.process("measure-health.sh, its detached measurement and that measurement's fast command, the caller killed")
def test_6717_a_measurement_nobody_waits_on_is_still_running_and_unsignalled_599_seconds_after_its_start(tmp_path):
    clock, fast_pid, signals = tmp_path / "now", tmp_path / "fast.pid", tmp_path / "signals"
    clock.write_text("")
    (tmp_path / "clock").mkdir()
    (tmp_path / "clock" / "sitecustomize.py").write_text(STOPPED_CLOCK % str(clock))
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / "CLAUDE.md").write_text(
        "veri: fast tests: `for s in HUP INT QUIT TERM USR1 USR2; do trap \"echo $s >> '%s'\" $s; done; "
        "echo $$ > '%s'; while :; do sleep 0.1; done`\n" % (signals, fast_pid))
    commit_all(wt, "tree")
    (wt / ".tdd").mkdir()
    wait_record = wt / ".tdd" / "issue-12-measure-health-wait"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, PYTHONPATH=str(tmp_path / "clock"), VERI_HOME=str(tmp_path / "veri-home"),
               VERI_POLL="0.05", VERI_STOP_KILL_GRACE="0.2")

    def stop_clock_at(epoch):
        (tmp_path / "now.tmp").write_text(str(epoch))
        os.replace(tmp_path / "now.tmp", clock)

    with open(tmp_path / "caller.log", "w") as log:
        caller = subprocess.Popen([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
    measurement = None
    try:
        deadline = time.monotonic() + 30
        while (number_written(fast_pid) is None or not wait_record.exists()) and time.monotonic() < deadline:
            time.sleep(0.05)
        fast = number_written(fast_pid)
        assert fast is not None, (tmp_path / "caller.log").read_text()
        measurement = os.getpgid(fast)
        assert wait_record.exists(), (tmp_path / "caller.log").read_text()
        time.sleep(1)
        os.killpg(caller.pid, signal.SIGKILL)
        caller.wait()
        recorded = (wt / ".tdd" / "issue-12-codebase-health.pid").read_text().splitlines()[1]
        started = calendar.timegm(time.strptime(recorded.strip(), "%a %b %d %H:%M:%S %Y"))

        stop_clock_at(started + 599)
        time.sleep(2.5)
        at_599 = (running(fast), signals.read_text() if signals.exists() else "")

        stop_clock_at(started + 600)
        deadline = time.monotonic() + 10
        while running(fast) and time.monotonic() < deadline:
            time.sleep(0.1)

        assert (at_599, running(fast)) == ((True, ""), False)
    finally:
        for group in (caller.pid, measurement):
            if group is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(group, signal.SIGKILL)
        caller.wait()


@pytest.mark.process("git, measure-health.sh, its detached measurement and that measurement's fast command")
def test_6717_a_file_the_fast_command_leaves_untracked_does_not_change_the_worktrees_git_status(tmp_path):
    ran = tmp_path / "ran"
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / ".gitignore").write_text(".tdd/\n")
    (wt / "CLAUDE.md").write_text("veri: fast tests: `echo left > left-by-the-measurement.txt; touch '%s'`\n" % ran)
    commit_all(wt, "tree")
    (wt / "notes.txt").write_text("untracked before the measurement\n")
    (wt / ".tdd").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, VERI_HOME=str(tmp_path / "veri-home"), VERI_POLL="0.05")
    before = git(wt, "status", "--porcelain")

    measured = subprocess.run([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60)

    assert (measured.returncode, ran.exists()) == (0, True), measured.stderr
    assert (git(wt, "status", "--porcelain"), (wt / "notes.txt").read_text()) == (
        before, "untracked before the measurement\n"), measured.stderr


@pytest.mark.process("git, measure-health.sh, its detached measurement and that measurement's fast command")
@pytest.mark.parametrize("ending, given_up_at, said", [
    ("kill -KILL $PPID", None, "codebase-health.sh exited 137"),
    ("while :; do sleep 0.1; done", 600, "the measurement was given up"),
], ids=["the measuring command exits non-zero", "given up at 600 seconds"])
def test_6717_a_measurement_with_no_figures_leaves_the_worktrees_git_status_unchanged(
        tmp_path, ending, given_up_at, said):
    clock, ran, log_path = tmp_path / "now", tmp_path / "ran", tmp_path / "caller.log"
    clock.write_text("")
    (tmp_path / "clock").mkdir()
    (tmp_path / "clock" / "sitecustomize.py").write_text(STOPPED_CLOCK % str(clock))
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / ".gitignore").write_text(".tdd/\n")
    (wt / "CLAUDE.md").write_text(
        "veri: fast tests: `echo left > left-by-the-measurement.txt; echo $$ > '%s'; %s`\n" % (ran, ending))
    commit_all(wt, "tree")
    (wt / "notes.txt").write_text("untracked before the measurement\n")
    (wt / ".tdd").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, PYTHONPATH=str(tmp_path / "clock"), VERI_HOME=str(tmp_path / "veri-home"),
               VERI_POLL="0.05", VERI_STOP_KILL_GRACE="0.2")
    before = git(wt, "status", "--porcelain")

    with open(log_path, "w") as log:
        caller = subprocess.Popen([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
    measurement = None
    try:
        deadline = time.monotonic() + 30
        while number_written(ran) is None and caller.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        assert number_written(ran) is not None, log_path.read_text()
        if given_up_at is not None:
            measurement = os.getpgid(number_written(ran))
            recorded = (wt / ".tdd" / "issue-12-codebase-health.pid").read_text().splitlines()[1]
            started = calendar.timegm(time.strptime(recorded.strip(), "%a %b %d %H:%M:%S %Y"))
            (tmp_path / "now.tmp").write_text(str(started + given_up_at))
            os.replace(tmp_path / "now.tmp", clock)
        returncode = caller.wait(timeout=30)
    finally:
        for group in (caller.pid, measurement):
            if group is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(group, signal.SIGKILL)
        caller.wait()

    assert (returncode, said in log_path.read_text()) == (0, True), log_path.read_text()
    assert (git(wt, "status", "--porcelain"), (wt / "notes.txt").read_text()) == (
        before, "untracked before the measurement\n"), log_path.read_text()


@pytest.mark.process("git, two measure-health.sh calls, their detached measurement and that measurement's fast command")
def test_6717_a_file_left_before_the_call_that_ends_a_wait_whose_slice_ran_out_is_removed(tmp_path):
    clock, fast_pid, release = tmp_path / "now", tmp_path / "fast.pid", tmp_path / "release"
    clock.write_text("")
    (tmp_path / "clock").mkdir()
    (tmp_path / "clock" / "sitecustomize.py").write_text(STOPPED_CLOCK % str(clock))
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / ".gitignore").write_text(".tdd/\n")
    (wt / "CLAUDE.md").write_text(
        "veri: fast tests: `echo left > left-by-the-measurement.txt; echo $$ > '%s'; "
        "while [ ! -e '%s' ]; do sleep 0.1; done`\n" % (fast_pid, release))
    commit_all(wt, "tree")
    (wt / "notes.txt").write_text("untracked before the measurement\n")
    (wt / ".tdd").mkdir()
    wait_record = wt / ".tdd" / "issue-12-measure-health-wait"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, PYTHONPATH=str(tmp_path / "clock"), VERI_HOME=str(tmp_path / "veri-home"),
               VERI_POLL="0.05", VERI_STOP_KILL_GRACE="0.2")
    before = git(wt, "status", "--porcelain")

    def set_clock(text):
        (tmp_path / "now.tmp").write_text(text)
        os.replace(tmp_path / "now.tmp", clock)

    with open(tmp_path / "caller.log", "w") as log:
        caller = subprocess.Popen([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
    measurement = None
    try:
        deadline = time.monotonic() + 30
        while (number_written(fast_pid) is None or not wait_record.exists()) and time.monotonic() < deadline:
            time.sleep(0.05)
        fast = number_written(fast_pid)
        assert fast is not None, (tmp_path / "caller.log").read_text()
        measurement = os.getpgid(fast)
        assert wait_record.exists(), (tmp_path / "caller.log").read_text()
        time.sleep(1)
        recorded = (wt / ".tdd" / "issue-12-codebase-health.pid").read_text().splitlines()[1]
        started = calendar.timegm(time.strptime(recorded.strip(), "%a %b %d %H:%M:%S %Y"))
        set_clock(str(started + 595))
        first = caller.wait(timeout=30)
        set_clock("")
        assert first == 3, (tmp_path / "caller.log").read_text()

        release.touch()
        later = subprocess.run([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=60)
    finally:
        for group in (caller.pid, measurement):
            if group is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(group, signal.SIGKILL)
        caller.wait()

    assert later.returncode == 0, later.stderr
    assert (git(wt, "status", "--porcelain"), (wt / "notes.txt").read_text()) == (
        before, "untracked before the measurement\n"), later.stderr


@pytest.mark.process("git, two measure-health.sh calls, their detached measurements and fast commands, the first caller killed")
def test_6717_the_files_a_stopped_measurement_of_another_conductor_left_are_removed(tmp_path):
    first_ran, fast_pid = tmp_path / "first-ran", tmp_path / "fast.pid"
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / ".gitignore").write_text(".tdd/\n")
    (wt / "CLAUDE.md").write_text(
        "veri: fast tests: `echo left > left-by-$$.txt; "
        "if mkdir '%s' 2>/dev/null; then echo $$ > '%s'; while :; do sleep 0.1; done; fi`\n" % (first_ran, fast_pid))
    commit_all(wt, "tree")
    (wt / "notes.txt").write_text("untracked before the measurement\n")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "conductor.pid").write_text("111\nfirst\n")
    wait_record = wt / ".tdd" / "issue-12-measure-health-wait"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, VERI_HOME=str(tmp_path / "veri-home"), VERI_POLL="0.05", VERI_STOP_KILL_GRACE="0.2")
    before = git(wt, "status", "--porcelain")

    with open(tmp_path / "caller.log", "w") as log:
        caller = subprocess.Popen([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
    measurement = None
    try:
        deadline = time.monotonic() + 30
        while (number_written(fast_pid) is None or not wait_record.exists()) and time.monotonic() < deadline:
            time.sleep(0.05)
        fast = number_written(fast_pid)
        assert fast is not None, (tmp_path / "caller.log").read_text()
        measurement = os.getpgid(fast)
        assert wait_record.exists(), (tmp_path / "caller.log").read_text()
        time.sleep(1)
        os.killpg(caller.pid, signal.SIGKILL)
        caller.wait()
        (wt / ".tdd" / "conductor.pid").write_text("222\nresumed\n")

        later = subprocess.run([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=60)
        first_still_running = running(fast)
    finally:
        for group in (caller.pid, measurement):
            if group is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(group, signal.SIGKILL)
        caller.wait()

    assert (later.returncode, first_still_running) == (0, False), later.stderr
    assert (git(wt, "status", "--porcelain"), (wt / "notes.txt").read_text()) == (
        before, "untracked before the measurement\n"), later.stderr


@pytest.mark.process("git, two measure-health.sh calls, their detached measurements and fast commands, the first caller killed")
@pytest.mark.parametrize("stopped_at", [None, 600], ids=["ended by itself", "stopped at 600 seconds"])
def test_6717_the_files_a_measurement_that_ended_unwaited_left_are_removed_by_the_next_call(tmp_path, stopped_at):
    clock, first_ran = tmp_path / "now", tmp_path / "first-ran"
    fast_pid, release = tmp_path / "fast.pid", tmp_path / "release"
    clock.write_text("")
    (tmp_path / "clock").mkdir()
    (tmp_path / "clock" / "sitecustomize.py").write_text(STOPPED_CLOCK % str(clock))
    wt = new_repo(tmp_path / "run-tree")
    (wt / "app.py").write_text("x = 1\n")
    (wt / ".gitignore").write_text(".tdd/\n")
    (wt / "CLAUDE.md").write_text(
        "veri: fast tests: `if mkdir '%s' 2>/dev/null; then echo left > left-by-the-first.txt; echo $$ > '%s'; "
        "while [ ! -e '%s' ]; do sleep 0.1; done; "
        "else touch '%s'; fi`\n"
        % (first_ran, fast_pid, release, tmp_path / "second-ran"))
    commit_all(wt, "tree")
    (wt / "notes.txt").write_text("untracked before the measurement\n")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "conductor.pid").write_text("111\nfirst\n")
    wait_record = wt / ".tdd" / "issue-12-measure-health-wait"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    env = dict(os.environ, PYTHONPATH=str(tmp_path / "clock"), VERI_HOME=str(tmp_path / "veri-home"),
               VERI_POLL="0.05", VERI_STOP_KILL_GRACE="0.2")
    before = git(wt, "status", "--porcelain")

    with open(tmp_path / "caller.log", "w") as log:
        caller = subprocess.Popen([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
    measurement = None
    try:
        deadline = time.monotonic() + 30
        while (number_written(fast_pid) is None or not wait_record.exists()) and time.monotonic() < deadline:
            time.sleep(0.05)
        fast = number_written(fast_pid)
        assert fast is not None, (tmp_path / "caller.log").read_text()
        measurement = os.getpgid(fast)
        assert wait_record.exists(), (tmp_path / "caller.log").read_text()
        time.sleep(1)
        os.killpg(caller.pid, signal.SIGKILL)
        caller.wait()
        if stopped_at is None:
            release.touch()
        else:
            recorded = (wt / ".tdd" / "issue-12-codebase-health.pid").read_text().splitlines()[1]
            started = calendar.timegm(time.strptime(recorded.strip(), "%a %b %d %H:%M:%S %Y"))
            (tmp_path / "now.tmp").write_text(str(started + stopped_at))
            os.replace(tmp_path / "now.tmp", clock)
        deadline = time.monotonic() + 10
        while (running(measurement) or running(fast)) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert (running(measurement), running(fast)) == (False, False)
        assert (wt / "left-by-the-first.txt").exists()
        clock.write_text("")
        (wt / ".tdd" / "conductor.pid").write_text("222\nresumed\n")

        later = subprocess.run([str(SCRIPT), "12"], cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=60)
    finally:
        for group in (caller.pid, measurement):
            if group is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(group, signal.SIGKILL)
        caller.wait()

    assert (later.returncode, (tmp_path / "second-ran").exists()) == (0, True), later.stderr
    assert (git(wt, "status", "--porcelain"), (wt / "notes.txt").read_text()) == (
        before, "untracked before the measurement\n"), later.stderr

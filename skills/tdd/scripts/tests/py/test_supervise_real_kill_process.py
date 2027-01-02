"""Cases for supervise.sh killing a real leaf, and for the helper that checks none is left."""
import importlib
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from supervise_process_support import (
    alive,
    clean_env,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.mark.process("supervise.sh runs a real leaf that outlives the wait the shared helper gives it")
@pytest.mark.timeout(60)
def test_2644_a_supervisor_whose_leaf_outlives_the_cases_wait_is_gone_after_the_helper_exits(tmp_path):
    from conftest import run_supervised

    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    started = []
    with pytest.raises(subprocess.TimeoutExpired):
        run_supervised([str(SCRIPTS / "supervise.sh"), "develop-red", "sleep", "300"], timeout=2, started=started,
                       cwd=work, text=True,
                       env={"VERI_HOME": os.environ["VERI_HOME"],
                            "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                            "VERI_POLL": "0.05", "VERI_TIMEOUT": "600", "VERI_HEARTBEAT": "600",
                            "VERI_ISSUE": "2644", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    alive = True
    try:
        os.kill(started[0].pid, 0)
    except ProcessLookupError:
        alive = False
    finally:
        if alive:
            os.killpg(started[0].pid, 9)

    assert alive is False


def group_alive(pgid):
    """A group that answers signal 0 is gone when ps finds every member a zombie a late PID 1 has yet to reap (#5489)."""
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    listed = subprocess.run(["ps", "-A", "-o", "pgid=,stat="], capture_output=True, text=True).stdout.splitlines()
    return any(group == str(pgid) and not state.startswith("Z") for group, state in (line.split() for line in listed))


@pytest.mark.process("a real sleep killed and left unreaped beside a real running sleep, both asked about by ps")
def test_real_kill_teardown_counts_a_killed_but_unreaped_pid_as_gone_and_a_running_one_as_alive_5489():
    running = subprocess.Popen(["/bin/sleep", "30"])
    killed = subprocess.Popen(["/bin/sleep", "30"])
    try:
        killed.kill()
        os.waitid(os.P_PID, killed.pid, os.WEXITED | os.WNOWAIT)
        assert (alive(running.pid), alive(killed.pid)) == (True, False)
    finally:
        running.kill()
        running.wait()
        killed.wait()


@pytest.mark.process("a real sleep leading its own group, killed and left unreaped, beside a running one leading another")
def test_real_kill_teardown_counts_a_group_whose_only_member_is_unreaped_as_gone_and_one_with_a_running_member_as_alive_5489():
    running = subprocess.Popen(["/bin/sleep", "30"], start_new_session=True)
    killed = subprocess.Popen(["/bin/sleep", "30"], start_new_session=True)
    try:
        killed.kill()
        os.waitid(os.P_PID, killed.pid, os.WEXITED | os.WNOWAIT)
        rows = subprocess.run(["ps", "-A", "-o", "pid=,pgid=,stat=,comm="], capture_output=True, text=True).stdout
        assert (group_alive(running.pid), group_alive(killed.pid)) == (True, False), [
            row for row in rows.splitlines() if row.split()[1:2] in ([str(running.pid)], [str(killed.pid)])]
    finally:
        running.kill()
        running.wait()
        killed.wait()


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def real_kill(tmp_path, supervise, run_cli, name, script, boundary_on_first_poll=False, **env):
    import re
    import signal
    work = tmp_path / name
    work.mkdir()
    if boundary_on_first_poll:
        # The awake clock reads 0 until the stub has recorded child.pid (its last pid file), then jumps past any
        # timeout: a whole-second clock may cross its boundary on the first poll, so the timeout must be unable
        # to precede the stub's first commands, whatever fraction of a second the real clock is at (#3833).
        clock = tmp_path / f"{name}-awake-clock"
        clock.write_text(f"#!/bin/sh\nif [ -s {work}/child.pid ]; then echo 5; else echo 0; fi\n")
        clock.chmod(0o755)
        env = {**env, "VERI_AWAKE_CLOCK": str(clock)}
    try:
        code, _, err = run_cli(supervise, [name, "sh", "-c", "ps -o pgid= -p $$ > stub.pgid; " + script], cwd=work,
                               env={"VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.05", "VERI_KILL_POLL": "0.05", **env})
    finally:
        recorded = {file: (work / file).read_text().strip() if (work / file).is_file() else ""
                    for file in ("stub.pid", "child.pid", "stub.pgid")}
        pids = {file: int(text) for file, text in recorded.items() if text and file != "stub.pgid"}
        group = int(recorded["stub.pgid"]) if recorded["stub.pgid"] else None
        survivors = [pid for pid in pids.values() if alive(pid)]
        for pid in survivors:
            os.kill(pid, signal.SIGKILL)
        group_left = group is not None and group_alive(group)
        if group_left:
            os.killpg(group, signal.SIGKILL)
    if survivors or group_left:
        pytest.fail(f"real-kill {name}: recorded pids still alive after supervise returned, killed: {survivors} of {pids}"
                    + (f"; process group {group} still had a member, killed" if group_left else ""))
    return (code, [re.sub(r"for \d+s \(window", "for Ns (window", line) for line in err.splitlines() if line.startswith(f"supervise[{name}]")],
            {**{file: alive(pid) for file, pid in pids.items()}, "stub.pgid": group is not None and group_alive(group)},
            (work / ".tdd" / f"{name}.exit").read_bytes())


@pytest.mark.process("a real hung and a real runaway leaf, killed by supervise.py's signal to their process group")
def test_cli_kills_a_real_hung_leaf_by_heartbeat_and_a_real_runaway_leaf_by_hard_timeout_leaving_none_of_their_recorded_stub_or_child_pids_nor_any_member_of_their_process_group_alive_1461(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    assert [
        real_kill(tmp_path, supervise, run_cli, "hung", "echo $$ > stub.pid; echo started; sleep 60 & echo $! > child.pid; wait",
                  VERI_HEARTBEAT="1", VERI_TIMEOUT="60"),
        real_kill(tmp_path, supervise, run_cli, "runaway",
                  "echo $$ > stub.pid; sleep 60 & echo $! > child.pid; while true; do echo busy; sleep 0.1; done",
                  VERI_HEARTBEAT="60", VERI_TIMEOUT="1", boundary_on_first_poll=True),
    ] == [
        (2, ["supervise[hung]: killed-stuck — no heartbeat for Ns (window 1s)"],
         {"stub.pid": False, "child.pid": False, "stub.pgid": False}, b"2\n"),
        (2, ["supervise[runaway]: killed-stuck — hard timeout 1s exceeded"],
         {"stub.pid": False, "child.pid": False, "stub.pgid": False}, b"2\n"),
    ]


@pytest.mark.process("a real runaway leaf whose stub records its pids late, under an awake clock crossing a second boundary on the first poll (#3833)")
def test_real_kill_reports_the_stub_and_child_pids_of_a_runaway_leaf_whatever_fraction_of_a_second_the_clock_is_at_3833(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    assert real_kill(tmp_path, supervise, run_cli, "runaway",
                     "sleep 0.3; echo $$ > stub.pid; sleep 60 & echo $! > child.pid; while true; do echo busy; sleep 0.1; done",
                     VERI_HEARTBEAT="60", VERI_TIMEOUT="1", boundary_on_first_poll=True) == (
        2, ["supervise[runaway]: killed-stuck — hard timeout 1s exceeded"],
        {"stub.pid": False, "child.pid": False, "stub.pgid": False}, b"2\n")


@pytest.mark.process("a real hung leaf killed by supervise.py before it wrote its pid file, leaving the file empty")
def test_real_kill_teardown_reads_a_pid_file_the_killed_leaf_left_empty_as_no_pid_recorded_3633(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    code, _, _, exit_file = real_kill(tmp_path, supervise, run_cli, "unwritten", ": > stub.pid; sleep 60",
                                      VERI_HEARTBEAT="1", VERI_TIMEOUT="60")
    assert (code, exit_file) == (2, b"2\n")


@pytest.mark.process("a real runaway leaf whose group supervise.py's kill misses, left for the real-kill case's teardown to kill by its recorded pids")
def test_real_kill_teardown_kills_each_leaked_stub_pid_by_its_recorded_pid_and_fails_naming_every_survivor_1461(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def leader_only(pid, sig):
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            pass

    monkeypatch.setattr(importlib.import_module("process_tree"), "signal_tree", leader_only)
    clean_env(monkeypatch)
    work = tmp_path / "runaway"
    try:
        failure = ""
        try:
            real_kill(tmp_path, supervise, run_cli, "runaway",
                      "echo $$ > stub.pid; sleep 60 & echo $! > child.pid; while true; do echo busy; sleep 0.1; done",
                      VERI_HEARTBEAT="60", VERI_TIMEOUT="1", boundary_on_first_poll=True)
        except (AssertionError, pytest.fail.Exception) as failed:
            failure = str(failed)
        pids = [int((work / file).read_text()) for file in ("stub.pid", "child.pid")]
        deadline = time.monotonic() + 5
        while any(alive(pid) for pid in pids) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert ([str(pid) in failure for pid in pids], [alive(pid) for pid in pids]) == ([True, True], [False, False])
    finally:
        for file in ("stub.pid", "child.pid"):
            if (work / file).is_file() and alive(pid := int((work / file).read_text())):
                os.kill(pid, signal.SIGKILL)

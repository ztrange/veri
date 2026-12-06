"""Process case for the live_conductor fixture of test_stop_run_process.py: its holder when the pytest process is killed."""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent

CHILD = """\
import sys, time
sys.path.insert(0, %r)
from pathlib import Path
import test_stop_run_process as t
run = Path(sys.argv[1])
procs = []
holder = t.live_conductor(run, procs)
print(holder.launcher.pid, holder.pid, flush=True)
time.sleep(600)
""" % str(HERE)


def alive_pids(pids):
    out = subprocess.run(["ps", "-o", "pid=,stat=", "-p", ",".join(str(p) for p in pids)],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout
    return sorted(int(line.split()[0]) for line in out.splitlines() if line.split() and not line.split()[1].startswith("Z"))


def children_of(pid):
    out = subprocess.run(["ps", "-o", "pid=,ppid=", "-ax"], stdout=subprocess.PIPE, text=True).stdout
    return [int(p) for p, pp in (line.split() for line in out.splitlines() if line.split()) if int(pp) == pid]


@pytest.mark.process("a real pytest-like child holding a live_conductor holder, killed with SIGKILL, its launcher, claude and sleep looked up by ps")
def test_5274_no_live_conductor_process_outlives_a_sigkilled_pytest_process(tmp_path):
    run = tmp_path.resolve() / "repo" / ".tdd" / "wt" / "5"
    run.mkdir(parents=True)
    out_file = tmp_path / "child.out"
    with out_file.open("w") as out:
        child = subprocess.Popen([sys.executable, "-c", CHILD, str(run)], stdout=out, stderr=subprocess.STDOUT)
    started = []
    try:
        for _ in range(400):
            words = out_file.read_text().split()
            if len(words) >= 2 or child.poll() is not None:
                break
            time.sleep(0.05)
        assert len(words) >= 2, "the child printed no pids: %r" % out_file.read_text()
        launcher, claude = int(words[0]), int(words[1])
        sleepers = []
        for _ in range(100):
            sleepers = children_of(claude)
            if sleepers:
                break
            time.sleep(0.05)
        assert sleepers, "no sleep ran under the stub claude"
        started = [launcher, claude, *sleepers]

        os.kill(child.pid, signal.SIGKILL)
        child.wait()

        survivors = alive_pids(started)
        for _ in range(200):
            if not survivors:
                break
            time.sleep(0.05)
            survivors = alive_pids(started)
        assert survivors == []
    finally:
        for pid in alive_pids(started) if started else []:
            try:
                os.kill(pid, 9)
            except OSError:
                pass
        if child.poll() is None:
            child.kill()
            child.wait()


def group_members(pgid):
    out = subprocess.run(["ps", "-o", "pid=,pgid=,stat=", "-ax"], stdout=subprocess.PIPE, text=True).stdout
    rows = [line.split() for line in out.splitlines() if len(line.split()) == 3]
    return sorted(int(p) for p, g, s in rows if int(g) == pgid and not s.startswith("Z"))


@pytest.mark.process("a real live_conductor holder whose stub claude ends while pytest lives, its launcher's process group looked up by ps")
def test_5274_no_watcher_outlives_its_launcher_while_pytest_lives(tmp_path):
    from test_stop_run_process import end_all, live_conductor
    run = tmp_path.resolve() / "repo" / ".tdd" / "wt" / "5"
    run.mkdir(parents=True)
    procs = []
    try:
        holder = live_conductor(run, procs)
        launcher, claude = holder.launcher.pid, holder.pid
        watchers = [p for p in group_members(launcher) if p not in (launcher, claude) and p not in children_of(claude)]
        assert watchers, "no watcher ran beside the launcher"

        os.kill(claude, signal.SIGKILL)
        holder.launcher.wait(timeout=10)

        left = group_members(launcher)
        for _ in range(100):
            if not left:
                break
            time.sleep(0.05)
            left = group_members(launcher)
        assert left == []
    finally:
        end_all(procs)

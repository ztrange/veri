"""Cases for supervise.sh and a leaf waiting on the full-suite lock."""
import fcntl
import importlib
import os
import subprocess
import sys
import time

import pytest
from veri import leaf_watch

from conftest import SCRIPTS, supervised
from supervise_process_support import (
    a_develop_red_launch,
    work_tree_hashes_to_tree,  # noqa: F401
)

BROKEN_LOCK_WAIT = """\
import sys, time
sys.path[:0] = [%r, %r]
import pytest
sys.path.insert(0, sys.path[0] + "/tests/leg")
import pytest_leg
import full_run_lock
pytest.main = lambda args: pytest.ExitCode.OK
full_run_lock.acquire = lambda: time.sleep(3600)
sys.exit(pytest_leg.main([]))
"""


@pytest.mark.process("supervise.sh runs a real verify leaf whose full run sits in a lock wait that never returns")
@pytest.mark.timeout(60)
def test_2377_a_verify_leaf_whose_mutation_breaks_the_full_suite_lock_wait_is_killed_stuck_within_its_bound(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    script = work / "full_run.py"
    script.write_text(BROKEN_LOCK_WAIT % (str(SCRIPTS), str(SCRIPTS / "veri")))

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verify-rebase", sys.executable, str(script)],
                         cwd=work, capture_output=True, text=True, timeout=30,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600",
                              "HOME": str(tmp_path), "VERI_PYTEST_LEGS": str(tmp_path / "legs"),
                              "VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1",
                              "VERI_PYTEST_XDIST_IMPORTABLE": "1", "PYTHONDONTWRITEBYTECODE": "1"})

    status = [line for line in ran.stderr.splitlines() if line.startswith("supervise[verify-rebase]: killed-")]
    assert (ran.returncode, status) == (
        2, ["supervise[verify-rebase]: killed-stuck — hard timeout 2s exceeded"]), ran.stderr


SHORT_FULL_RUN = """\
import sys
sys.path[:0] = [%r, %r]
import pytest
sys.path.insert(0, sys.path[0] + "/tests/leg")
import pytest_leg
pytest.main = lambda args: pytest.ExitCode.OK
sys.exit(pytest_leg.main([]))
"""


CLOCK = """\
#!/bin/sh
n=$(cat "$1/ticks" 2>/dev/null || echo 0)
set -- "$1" "$1/../legs-full.lock.wait-"*
if [ -e "$2" ]; then n=$((n + 1)); echo $n > "$1/ticks.tmp" && mv "$1/ticks.tmp" "$1/ticks"; fi
echo $n
"""


DATE = """\
#!/bin/sh
cat "%s/ticks" 2>/dev/null || echo 0
"""


NEW_SESSION = """\
import os, subprocess, sys
child = subprocess.Popen([sys.executable, %r], start_new_session=True)
open(%r, "w").write(str(child.pid))
sys.exit(child.wait())
"""


def run_queued_leaf_past_window(tmp_path, limits, own_session=False):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    script = work / "full_run.py"
    script.write_text(SHORT_FULL_RUN % (str(SCRIPTS), str(SCRIPTS / "veri")))
    pidfile = tmp_path / "full_run.pid"
    if own_session:
        tool = work / "tool_shell.py"
        tool.write_text(NEW_SESSION % (str(script), str(pidfile)))
        script = tool
    state = tmp_path / "state"
    state.mkdir()
    shims = tmp_path / "shims"
    shims.mkdir()
    for name, body in (("clock", CLOCK), ("date", DATE % state)):
        (shims / name).write_text(body)
        (shims / name).chmod(0o755)
    held = open(str(tmp_path / "legs") + "-full.lock", "a+")
    fcntl.flock(held, fcntl.LOCK_EX)
    window = int(limits["VERI_TIMEOUT"]) if limits["VERI_HEARTBEAT"] == "600" else int(limits["VERI_HEARTBEAT"])
    ticks = state / "ticks"
    with supervised([str(SCRIPTS / "supervise.sh"), "verify-rebase", sys.executable, str(script)],
                    cwd=work, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    env={"VERI_HOME": os.environ["VERI_HOME"],
                         "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                         "VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.05", **limits,
                         "VERI_AWAKE_CLOCK": "%s %s" % (shims / "clock", state),
                         "VERI_WALL_CLOCK": str(shims / "date"),
                         "HOME": str(tmp_path), "VERI_PYTEST_LEGS": str(tmp_path / "legs"),
                         "VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1",
                         "VERI_PYTEST_XDIST_IMPORTABLE": "1", "PYTHONDONTWRITEBYTECODE": "1"}) as ran:
        try:
            while ran.poll() is None and not (ticks.exists() and int(ticks.read_text() or 0) > window):
                time.sleep(0.02)
        finally:
            fcntl.flock(held, fcntl.LOCK_UN)
            held.close()
        try:
            out, err = ran.communicate(timeout=30)
        finally:
            if own_session:
                try:
                    os.kill(int(pidfile.read_text()), 9)
                except (OSError, ValueError):
                    pass
        return ran.returncode, err


@pytest.mark.process("supervise.sh runs a real leaf whose full run queues behind a lock the test holds until the injected clock passes VERI_TIMEOUT")
@pytest.mark.timeout(60)
def test_2380_a_leaf_queued_on_the_full_suite_lock_past_the_hard_timeout_is_not_killed_stuck(tmp_path):
    code, err = run_queued_leaf_past_window(tmp_path, {"VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600"})

    ticks = tmp_path / "state" / "ticks"
    queued_past_timeout = ticks.exists() and int(ticks.read_text()) > 2
    assert (code, queued_past_timeout) == (0, True), err


@pytest.mark.process("supervise.sh runs a real leaf whose full run queues silently behind a lock the test holds until the injected clock passes VERI_HEARTBEAT")
@pytest.mark.timeout(60)
def test_2380_a_leaf_queued_on_the_full_suite_lock_past_the_silence_window_is_not_killed_for_silence(tmp_path):
    code, err = run_queued_leaf_past_window(tmp_path, {"VERI_TIMEOUT": "600", "VERI_HEARTBEAT": "2"})

    ticks = tmp_path / "state" / "ticks"
    silent_past_heartbeat = ticks.exists() and int(ticks.read_text()) > 2
    assert (code, silent_past_heartbeat) == (0, True), err


@pytest.mark.process("supervise.sh runs a real leaf whose full run, in a session of its own as a Bash tool command is, queues behind a lock the test holds until the injected clock passes VERI_TIMEOUT")
@pytest.mark.timeout(60)
def test_2380_a_leaf_whose_full_run_queues_on_the_lock_from_its_own_process_group_past_the_hard_timeout_is_not_killed_stuck(tmp_path):
    code, err = run_queued_leaf_past_window(tmp_path, {"VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600"}, own_session=True)

    ticks = tmp_path / "state" / "ticks"
    waited_past_timeout = ticks.exists() and int(ticks.read_text()) > 2
    assert (code, waited_past_timeout) == (0, True), err


HANG_CLOCK = """\
#!/bin/sh
n=$(cat "$1/ticks" 2>/dev/null || echo 0)
set -- "$1" "$1/../legs-full.lock.wait-"*
if [ -e "$1/../acquired" ] || [ -e "$2" ]; then n=$((n + 1)); echo $n > "$1/ticks.tmp" && mv "$1/ticks.tmp" "$1/ticks"; fi
echo $n
"""


HANG_AFTER_LOCK = """\
import sys, time
sys.path[:0] = [%r, %r]
import pytest
sys.path.insert(0, sys.path[0] + "/tests/leg")
import pytest_leg
pytest.main = lambda args: (open(%r, "w").close(), time.sleep(3600))
sys.exit(pytest_leg.main([]))
"""


def run_hang_after_lock(tmp_path, wait_ticks):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    script = work / "full_run.py"
    acquired = tmp_path / "acquired"
    script.write_text(HANG_AFTER_LOCK % (str(SCRIPTS), str(SCRIPTS / "veri"), str(acquired)))
    state = tmp_path / "state"
    state.mkdir()
    clock = tmp_path / "clock"
    clock.write_text(HANG_CLOCK)
    clock.chmod(0o755)
    held = open(str(tmp_path / "legs") + "-full.lock", "a+")
    fcntl.flock(held, fcntl.LOCK_EX)
    with supervised([str(SCRIPTS / "supervise.sh"), "verify-rebase", sys.executable, str(script)],
                           cwd=work, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           env={"VERI_HOME": os.environ["VERI_HOME"],
                                "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                                "VERI_POLL": "0.05", "VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600",
                                "VERI_AWAKE_CLOCK": "%s %s" % (clock, state),
                                "HOME": str(tmp_path), "VERI_PYTEST_LEGS": str(tmp_path / "legs"),
                                "VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1",
                                "VERI_PYTEST_XDIST_IMPORTABLE": "1", "PYTHONDONTWRITEBYTECODE": "1"}) as ran:
        try:
            while ran.poll() is None and not (list(tmp_path.glob("legs-full.lock.wait-*"))
                                              and int((state / "ticks").read_text() if (state / "ticks").exists() else 0) >= wait_ticks):
                time.sleep(0.02)
        finally:
            fcntl.flock(held, fcntl.LOCK_UN)
            held.close()
        out, err = ran.communicate(timeout=30)

    return ran.returncode, acquired.exists(), err


@pytest.mark.process("supervise.sh runs a real leaf that waits on a lock the test releases only once the injected clock passes VERI_TIMEOUT, then hangs holding it")
@pytest.mark.timeout(60)
def test_2717_a_leaf_slow_to_reach_the_full_suite_lock_past_the_hard_timeout_is_still_killed_stuck(tmp_path):
    code, acquired, err = run_hang_after_lock(tmp_path, 3)

    assert (code, acquired) == (2, True), err


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


LOCK_WAIT_TIMEOUT = "600"  # the hard timeout VERI_TIMEOUT=600 hands attempt_once


def outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, marker_text, alive=(), started=None):
    """attempt_once on a leaf that writes `marker_text` to its lock-wait marker at launch and finishes only at t=5000,
    under a 600 s hard timeout and no silence window: (status, reason). `alive` are the pids `kill 0` answers,
    `started` the start time `ps -o lstart=` prints for them."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    wait = tmp_path / "wait"
    clock = {"t": 1000}

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def popen(*_a, **_k):
        wait.write_text(marker_text)
        return Leaf()

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 5000:
            (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    def kill(pid, sig):
        assert sig == 0, "only kill 0 is expected"
        if pid not in alive:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(supervise.subprocess, "Popen", popen)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, _poll: None)
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, _poll: None)
    monkeypatch.setattr(supervise, "recover_finished_leaf", lambda *_: None)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(importlib.import_module("veri.pid_file"), "ps_field",
                        lambda field, pid: started if field == "lstart" and int(pid) in alive else None)

    def ps_in_callers_locale(args, **_kwargs):
        """pid_file.same_start's second read, in the caller's locale: the same start time, or ps failing for a dead pid."""
        known = int(args[-1]) in alive
        return subprocess.CompletedProcess(args, 0 if known else 1, (started + "\n") if known else "", "")

    monkeypatch.setattr(supervise.subprocess, "run", ps_in_callers_locale)
    watch = leaf_watch.Watch(False, LOCK_WAIT_TIMEOUT, "180", "1", 0.0)
    status, reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(), a_develop_red_launch(supervise, {"PYTEST_LEG_LOCK_WAIT_MARKER": str(wait)}, watch), None)
    return status, reason


def test_3989_a_lock_wait_marker_naming_a_dead_pid_is_ignored_so_the_hard_timeout_fires(monkeypatch, tmp_path, supervise):
    assert outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, "999999\nMon Nov 16 10:00:00 2026\n") == (
        "killed-stuck", "hard timeout 600s exceeded")


def test_3989_a_lock_wait_marker_whose_pid_is_alive_under_another_start_time_is_ignored_so_the_hard_timeout_fires(
        monkeypatch, tmp_path, supervise):
    assert outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, "4343\nMon Nov 16 10:00:00 2026\n",
                                         alive={4343}, started="Tue Nov 17 09:00:00 2026") == (
        "killed-stuck", "hard timeout 600s exceeded")


def test_3989_an_empty_lock_wait_marker_an_older_legs_still_freezes_the_timers_so_the_leaf_finishes_past_the_hard_timeout(
        monkeypatch, tmp_path, supervise):
    assert outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, "") == ("success", "")


def test_3989_a_lock_wait_marker_whose_pid_is_alive_under_its_recorded_start_time_freezes_the_timers(
        monkeypatch, tmp_path, supervise):
    assert outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, "4343\nMon Nov 16 10:00:00 2026\n",
                                         alive={4343}, started="Mon Nov 16 10:00:00 2026") == ("success", "")


def test_3989_a_lock_wait_marker_naming_pid_0_is_ignored_so_the_hard_timeout_fires(monkeypatch, tmp_path, supervise):
    assert outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, "0\nMon Nov 16 10:00:00 2026\n",
                                         alive={0}, started="Mon Nov 16 10:00:00 2026") == (
        "killed-stuck", "hard timeout 600s exceeded")


def test_3989_a_lock_wait_marker_whose_waiters_start_time_cannot_be_read_is_ignored_so_the_hard_timeout_fires(
        monkeypatch, tmp_path, supervise):
    assert outcome_with_lock_wait_marker(monkeypatch, tmp_path, supervise, "4343\n", alive={4343}, started=None) == (
        "killed-stuck", "hard timeout 600s exceeded")


LOCK_WAIT_ONLY_CLOCK = """#!/bin/sh
touch %(dir)s/ticks
if [ -f %(dir)s/waiting ] && [ ! -f %(dir)s/done ]; then printf x >>%(dir)s/ticks; fi
printf '%%d\\n' "$(wc -c <%(dir)s/ticks)"
"""


TICKING_WAIT_STUB = """#!/bin/sh
: >"$PYTEST_LEG_LOCK_WAIT_MARKER"
: >%(dir)s/waiting
while [ "$(wc -c <%(dir)s/ticks)" -lt 20 ]; do sleep 0.05; done
: >%(dir)s/done
sleep 1
rm -f "$PYTEST_LEG_LOCK_WAIT_MARKER"
exit 0
"""


@pytest.mark.process("a real verdict-rebase supervise.sh around a real inner supervise.sh whose stub holds the leg's lock-wait marker past VERI_TIMEOUT")
@pytest.mark.timeout(60)
def test_5248_a_verdict_supervision_is_not_killed_while_its_inner_verifier_holds_the_lock_wait_marker_past_the_hard_timeout(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    stub = tmp_path / "waiting-verifier"
    stub.write_text(TICKING_WAIT_STUB % {"dir": tmp_path})
    stub.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(LOCK_WAIT_ONLY_CLOCK % {"dir": tmp_path})
    clock.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"], "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
           "VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.05", "VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600",
           "VERI_TOOL_IDLE": "600", "VERI_ISSUE": "5248", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1",
           "VERI_AWAKE_CLOCK": str(clock)}
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-rebase", str(SCRIPTS / "supervise.sh"),
                          "verify-rebase", str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40, env=env)

    assert (ran.returncode, "killed-stuck — hard timeout" in ran.stderr) == (0, False), ran.stderr


@pytest.mark.process("a real verdict-rebase supervise.sh around a real inner supervise.sh whose stub runs past VERI_TIMEOUT with no lock-wait marker")
@pytest.mark.timeout(60)
def test_5248_a_verdict_supervision_is_still_killed_at_its_hard_timeout_when_its_inner_verifier_holds_no_marker(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    stub = tmp_path / "slow-verifier"
    stub.write_text('#!/bin/sh\nsleep 6\nexit 0\n')
    stub.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"], "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
           "VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.05", "VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600",
           "VERI_TOOL_IDLE": "600", "VERI_ISSUE": "5248", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-rebase", "env", "VERI_TIMEOUT=30",
                          str(SCRIPTS / "supervise.sh"), "verify-rebase", str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40, env=env)

    assert (ran.returncode, "supervise[verdict-rebase]: killed-stuck — hard timeout" in ran.stderr) == (2, True), ran.stderr


@pytest.mark.process("a real verdict-rebase supervise.sh around a real inner supervise.sh whose stub records its pid in the leg's lock-wait marker, as the core wait does, past VERI_TIMEOUT")
@pytest.mark.timeout(60)
def test_5248_a_verdict_supervision_is_not_killed_while_its_inner_verifier_waits_for_free_workers_past_the_hard_timeout(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    stub = tmp_path / "core-waiting-verifier"
    stub.write_text("#!%s\nimport os, sys, time\nsys.path.insert(0, %r)\nimport pid_file\n"
                    "marker = os.environ['PYTEST_LEG_LOCK_WAIT_MARKER']\n"
                    "pid_file.record(marker, os.getpid(), atomic=True)\nopen(%r, 'w').close()\n"
                    "while os.path.getsize(%r) < 20:\n    time.sleep(0.05)\n"
                    "open(%r, 'w').close()\ntime.sleep(1)\nos.remove(marker)\n"
                    % (sys.executable, str(SCRIPTS / "veri"), str(tmp_path / "waiting"),
                       str(tmp_path / "ticks"), str(tmp_path / "done")))
    stub.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(LOCK_WAIT_ONLY_CLOCK % {"dir": tmp_path})
    clock.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"], "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
           "VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.05", "VERI_TIMEOUT": "2", "VERI_HEARTBEAT": "600",
           "VERI_TOOL_IDLE": "600", "VERI_ISSUE": "5248", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1",
           "VERI_AWAKE_CLOCK": str(clock)}
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-rebase", str(SCRIPTS / "supervise.sh"),
                          "verify-rebase", str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40, env=env)

    assert (ran.returncode, "killed-stuck — hard timeout" in ran.stderr) == (0, False), ran.stderr

"""Cases for supervise.sh and a leaf whose tool call goes idle (VERI_TOOL_IDLE)."""
import importlib
import json
import os
import subprocess
import sys

import pytest
from veri import launch_gates, leaf_watch

from conftest import SCRIPTS
from supervise_process_support import (
    a_develop_red_launch,
    fake_git_only,
    work_tree_hashes_to_tree,  # noqa: F401
)

HUNG_AFTER_HEARTBEAT_CLOCK = """#!/bin/sh
touch %(ticks)s
if [ -f %(pid)s ] && ps -o stat= -p "$(cat %(pid)s)" | grep -qv '^Z' \\
    && grep -q '"elapsed_time_seconds":870,.*"uuid":"u"}' %(log)s 2>/dev/null; then
  printf x >>%(ticks)s
fi
printf '%%d\\n' "$(wc -c <%(ticks)s)"
"""


@pytest.mark.process("supervise.sh runs a real leaf that streams a tool call with no result, then outlives VERI_TIMEOUT")
@pytest.mark.timeout(60)
def test_4627_a_leaf_killed_stuck_with_a_tool_call_in_flight_gets_a_kill_reason_naming_its_command_and_seconds(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    stream = tmp_path / "stream.jsonl"
    stream.write_text(
        '{"type":"system","subtype":"init","session_id":"s"}\n'
        '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"toolu_X","name":"Bash",'
        '"input":{"command":"make test"}}]},"session_id":"s"}\n'
        '{"type":"tool_progress","tool_use_id":"toolu_X-heartbeat-3","tool_name":"Bash",'
        '"parent_tool_use_id":"toolu_X","elapsed_time_seconds":870,"heartbeat":true,"session_id":"s","uuid":"u"}\n')
    pid = tmp_path / "leaf.pid"
    clock = tmp_path / "awake-clock"
    clock.write_text(HUNG_AFTER_HEARTBEAT_CLOCK % {"pid": pid, "ticks": tmp_path / "ticks",
                                                   "log": work / ".tdd" / "develop-red.log"})
    clock.chmod(0o755)
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c",
                          'cat "$1"; echo $$ >"$2"; exec sleep 60', "sh", str(stream), str(pid)],
                         cwd=work, capture_output=True, text=True, timeout=30,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "1", "VERI_HEARTBEAT": "600",
                              "VERI_ISSUE": "4627", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1",
                              "VERI_AWAKE_CLOCK": str(clock)})
    events = [json.loads(line) for line in (work / ".tdd" / "events.jsonl").read_text().splitlines()]
    causes = [e.get("cause", "") for e in events if e.get("event") == "exit"]
    status = [line for line in ran.stderr.splitlines() if line.startswith("supervise[develop-red]: killed-stuck")]

    assert (ran.returncode, [("make test" in c, "870" in c) for c in causes + status]) == (
        2, [(True, True), (True, True)]), ran.stderr


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_an_empty_veri_tool_idle_leaves_a_heartbeat_only_leaf_alive_until_the_600s_default_then_killed_stuck_2566(
        monkeypatch, tmp_path, supervise):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_TOOL_IDLE", "")
    monkeypatch.setenv("VERI_TIMEOUT", "100000")
    fake_git_only(monkeypatch, tmp_path)
    plan = launch_gates.launch_plan(["develop-red", "leaf"])
    clock = {"t": 1000}
    kills = []

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def pause(_poll):
        clock["t"] += 30
        assert clock["t"] < 5000, "never killed"

    monkeypatch.setattr(supervise.subprocess, "Popen", lambda *_a, **_k: Leaf())
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 7.0, raising=False)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(supervise, "recover_finished_leaf", lambda *_: None)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}

    status, reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(), a_develop_red_launch(supervise, env, plan.watch), None)

    assert (status, plan.watch.tool_idle, "VERI_TOOL_IDLE window 600s" in reason, [1570 < k <= 1630 for k in kills]) == (
        "killed-stuck", "600", True, [True]), (status, reason, kills)


def test_a_leaf_whose_log_gains_only_heartbeats_while_its_descendants_keep_gaining_cpu_is_not_killed_stuck_past_veri_tool_idle_and_veri_heartbeat_2566(
        monkeypatch, tmp_path, supervise):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_TOOL_IDLE", "600")
    (tmp_path / ".tdd").mkdir()
    clock = {"t": 1000}
    kills = []

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 2500:
            (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    monkeypatch.setattr(supervise.subprocess, "Popen", lambda *_a, **_k: Leaf())
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: float(clock["t"]), raising=False)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(supervise, "recover_finished_leaf", lambda *_: None)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
    watch = leaf_watch.Watch(True, "100000", "180", "1", 0.0)

    status, reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(), a_develop_red_launch(supervise, env, watch), None)

    assert (status, reason, kills) == ("success", "", []), (status, reason, kills)


def test_a_heartbeat_only_cpu_idle_leaf_is_not_killed_stuck_for_time_spent_with_the_lock_wait_marker_present_2566(
        monkeypatch, tmp_path, supervise):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_TOOL_IDLE", "600")
    (tmp_path / ".tdd").mkdir()
    wait = tmp_path / "wait"
    clock = {"t": 1000}
    kills = []

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def popen(*_a, **_k):
        wait.write_text("")
        return Leaf()

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 2000 and wait.exists():
            wait.unlink()
        if clock["t"] >= 2030:
            (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    monkeypatch.setattr(supervise.subprocess, "Popen", popen)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: "1000")
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 7.0, raising=False)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(supervise, "recover_finished_leaf", lambda *_: None)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(wait)}
    watch = leaf_watch.Watch(True, "100000", "180", "1", 0.0)

    status, reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(), a_develop_red_launch(supervise, env, watch), None)

    assert (status, reason, kills) == ("success", "", []), (status, reason, kills)


def test_a_cpu_idle_leaf_whose_log_gains_lines_other_than_tool_progress_heartbeats_is_not_killed_past_veri_tool_idle_while_one_gaining_only_heartbeats_is_2566(
        monkeypatch, tmp_path, supervise):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_TOOL_IDLE", "600")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "develop-red.log"
    heartbeat = ('{"type":"tool_progress","tool_use_id":"toolu_01-heartbeat-0","tool_name":"Bash",'
                 '"parent_tool_use_id":"toolu_01","elapsed_time_seconds":30,"heartbeat":true,"session_id":"s","uuid":"u"}')
    streamed = '{"type":"assistant","message":{"content":[{"type":"text","text":"still working"}]},"session_id":"s"}'

    def watch(line):
        clock = {"t": 1000}
        kills = []

        class Leaf:
            pid = 4242

            def poll(self):
                return None

            def wait(self):
                return 0

        def pause(_poll):
            clock["t"] += 30
            with open(log, "a") as f:
                f.write(heartbeat + "\n" + line + "\n")
            if clock["t"] >= 2500:
                (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

        monkeypatch.setattr(supervise.subprocess, "Popen", lambda *_a, **_k: Leaf())
        monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
        monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
        monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
        monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
        monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: str(clock["t"]))
        monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 7.0)
        monkeypatch.setattr(leaf_watch, "pause", pause)
        monkeypatch.setattr(supervise, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
        monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
        monkeypatch.setattr(supervise, "recover_finished_leaf", lambda *_: None)
        env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
        status, reason, _rc, _a0 = supervise.attempt_once(
            supervise.LeafHolder(), a_develop_red_launch(supervise, env, leaf_watch.Watch(True, "100000", "180", "1", 0.0)),
            None)
        return status, "VERI_TOOL_IDLE" in reason, kills

    assert {"streaming": watch(streamed), "heartbeats only": watch(heartbeat)} == {
        "streaming": ("success", False, []),
        "heartbeats only": ("killed-stuck", True, [1600]),
    }


HEARTBEAT_LINE = ('{"type":"tool_progress","tool_use_id":"toolu_01-heartbeat-0","tool_name":"Bash",'
                  '"parent_tool_use_id":"toolu_01","elapsed_time_seconds":30,"heartbeat":true,"session_id":"s","uuid":"u"}')


def tool_idle_attempt(monkeypatch, tmp_path, supervise, cpu, write, finish_at=2500):
    """Runs one watched attempt under VERI_TOOL_IDLE=600, 30 s per poll from t=1000; `write(log, t)` grows the log."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_TOOL_IDLE", "600")
    (tmp_path / ".tdd").mkdir(exist_ok=True)
    log = tmp_path / ".tdd" / "develop-red.log"
    rcfile = tmp_path / ".tdd" / "develop-red.rc"
    clock = {"t": 1000}
    kills = []

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def pause(_poll):
        clock["t"] += 30
        write(log, clock["t"])
        if clock["t"] >= finish_at:
            rcfile.write_text("0\n")

    monkeypatch.setattr(supervise.subprocess, "Popen", lambda *_a, **_k: Leaf())
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: cpu(clock["t"]))
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, _poll: kills.append(clock["t"]))
    monkeypatch.setattr(supervise, "recover_finished_leaf", lambda *_: None)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
    rcfile.unlink(missing_ok=True)
    status, reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(), a_develop_red_launch(supervise, env, leaf_watch.Watch(True, "100000", "180", "1", 0.0)),
        None)
    return status, "VERI_TOOL_IDLE" in reason, kills


def append(log, text):
    with open(log, "a") as f:
        f.write(text)


def test_a_leaf_busy_past_veri_tool_idle_that_then_goes_idle_is_killed_veri_tool_idle_after_its_descendants_last_gained_cpu_not_before_2566(
        monkeypatch, tmp_path, supervise):
    answer = tool_idle_attempt(monkeypatch, tmp_path, supervise, cpu=lambda t: float(min(t, 2000)),
                               write=lambda log, _t: None, finish_at=100000)

    assert answer == ("killed-stuck", True, [2620]), answer


def test_a_tool_progress_line_with_heartbeat_false_or_no_heartbeat_key_resets_the_veri_tool_idle_timer_2566(
        monkeypatch, tmp_path, supervise):
    lines = {
        "heartbeat false": HEARTBEAT_LINE.replace('"heartbeat":true', '"heartbeat":false'),
        "no heartbeat key": HEARTBEAT_LINE.replace(',"heartbeat":true', ''),
    }

    answers = {}
    for label, line in lines.items():
        work = tmp_path / label.replace(" ", "-")
        work.mkdir()
        answers[label] = tool_idle_attempt(monkeypatch, work, supervise, cpu=lambda _t: 7.0,
                                           write=lambda log, _t, line=line: append(log, line + "\n"))

    assert answers == {label: ("success", False, []) for label in lines}, answers


def test_a_log_truncated_below_what_was_read_is_reread_from_its_start_so_lines_streamed_after_the_truncation_reset_the_veri_tool_idle_timer_2566(
        monkeypatch, tmp_path, supervise):
    truncated = []

    def write(log, t):
        if t <= 1500:
            append(log, HEARTBEAT_LINE + "\n")
        elif not truncated:
            truncated.append(t)
            log.write_text('{"type":"assistant","session_id":"s"}\n')
        else:
            append(log, '{"type":"assistant","session_id":"s"}\n')

    answer = tool_idle_attempt(monkeypatch, tmp_path, supervise, cpu=lambda _t: 7.0, write=write)

    assert (answer, truncated) == (("success", False, []), [1510]), (answer, truncated)


def test_a_heartbeat_line_written_in_two_halves_across_polls_counts_as_one_heartbeat_once_its_newline_arrives_so_the_cpu_idle_leaf_is_killed_2566(
        monkeypatch, tmp_path, supervise):
    half = len(HEARTBEAT_LINE) // 2

    def write(log, t):
        append(log, HEARTBEAT_LINE[:half] if t % 60 else HEARTBEAT_LINE[half:] + "\n")

    answer = tool_idle_attempt(monkeypatch, tmp_path, supervise, cpu=lambda _t: 7.0, write=write)

    assert answer == ("killed-stuck", True, [1600]), answer

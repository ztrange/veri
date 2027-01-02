"""In-process cases for veri/restart_conductor.py: arming before a conductor is recorded, not-live reads and leaving the watch."""
import importlib
import json
import os

import pytest
from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def test_3384_a_watcher_armed_before_the_conductor_is_recorded_waits_for_it_and_goes_on_watching_instead_of_exiting_3(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    alive = iter([False, False, True, True])
    now = [0.0]

    def nap(seconds):
        now[0] += seconds

    class FakeClock:
        sleep = staticmethod(nap)
        time = staticmethod(lambda: now[0])
        monotonic = staticmethod(lambda: now[0])

    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)
    monkeypatch.setattr(restart_conductor, "time", FakeClock, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], err) == (0, ["restarts 7 0"], "")


def test_3384_a_watcher_armed_when_no_conductor_is_ever_recorded_exits_3_only_after_waiting_the_launch_bound_on_the_fake_clock(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    now = [0.0]

    def nap(seconds):
        now[0] += seconds

    class FakeClock:
        sleep = staticmethod(nap)
        time = staticmethod(lambda: now[0])
        monotonic = staticmethod(lambda: now[0])

    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: False, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)
    monkeypatch.setattr(restart_conductor, "time", FakeClock, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out, err, now[0]) == (3, "", "", 60)


def test_3384_a_live_conductor_that_reads_not_live_for_one_poll_and_live_again_is_still_watched_until_three_consecutive_not_live_reads(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    # arm, a watched poll, one not-live blip, two more live polls, then three consecutive not-live reads
    alive = iter([True, True, False, True, True, False, False, False])
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], list(alive)) == (0, ["restarts 7 0"], [])


def test_3384_the_watch_sleeps_after_each_not_live_read_before_the_next_poll(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    events = []
    reads = iter([True, False, False, False])

    def alive(run):
        read = next(reads, False)
        events.append("live" if read else "not-live")
        return read

    monkeypatch.setattr(restart_conductor, "conductor_alive", alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: events.append("sleep"), raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], events[1:6]) == (0, ["restarts 7 0"], ["not-live", "sleep", "not-live", "sleep", "not-live"])


def test_3384_a_conductor_that_never_asked_for_a_stop_and_stays_not_live_for_three_consecutive_reads_ends_the_watch_with_restarts_7_0_and_exit_0(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    # arm live, then three consecutive not-live reads; the trailing live read must never be taken
    alive = iter([True, False, False, False, True])
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], list(alive)) == (0, ["restarts 7 0"], [True])


def test_3384_a_conductor_asked_to_stop_whose_run_reads_stopped_and_stays_not_live_for_three_consecutive_reads_is_relaunched_exactly_once_after_the_third(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    # arm live, live and asked to stop, three not-live reads, then the new conductor
    alive = iter([True, True, False, False, False, True])
    reads = []
    calls = []

    def conductor_alive(run):
        reads.append(run)
        return next(alive, False)

    states = iter(["stopped"])
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: next(states, "✅ Done"), raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run, len(reads))), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], calls) == (0, ["restarts 7 1"], [("stop", "at-ledger", "7"), ("launch", "7", 5)])


def test_3477_leaving_the_watch_after_three_not_live_reads_logs_which_condition_read_not_live_on_each_miss(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    # arm live, one live poll, then three misses: parent command, own command, lstart
    states = iter(["live", "live", "parent", "own", "lstart"])
    state = ["live"]
    real_live_conductor = pid_file.live_conductor

    def live_conductor(path):
        state[0] = next(states, "live")
        return real_live_conductor(path)

    def ps(field, pid):
        if field == "lstart":
            return "start-B" if state[0] == "lstart" else "start-A"
        if field == "ppid":
            return "100"
        if str(pid) == "100":
            return "bash -l" if state[0] == "parent" else "python3 run_conductor.py 7"
        return "node server.js" if state[0] == "own" else "claude --print"

    monkeypatch.setattr(pid_file, "live_conductor", live_conductor)
    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    positions = [out.find(name) for name in ("parent command", "own command", "lstart mismatch")]
    assert (code, positions == sorted(positions) and -1 not in positions) == (0, True), out


def test_3477_leaving_the_watch_logs_pid_file_unreadable_for_a_garbled_pid_file_and_pid_dead_when_the_recorded_pid_cannot_be_signalled(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    states = iter(["live", "live", "unreadable", "dead", "unreadable"])
    state = ["live"]
    real_live_conductor = pid_file.live_conductor

    def live_conductor(path):
        state[0] = next(states, "live")
        pid_path.write_text("42x\n" if state[0] == "unreadable" else "4242\nstart-A\n")
        return real_live_conductor(path)

    def kill(pid, sig):
        if state[0] == "dead":
            raise ProcessLookupError(pid)

    def ps(field, pid):
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return "100"
        return "python3 run_conductor.py 7" if str(pid) == "100" else "claude --print"

    monkeypatch.setattr(pid_file, "live_conductor", live_conductor)
    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    names = ("pid file unreadable", "pid dead")
    named = [[n for n in names if n in line] for line in out.splitlines()]
    assert (code, named) == (0, [["pid file unreadable"], ["pid dead"], ["pid file unreadable"], []]), out


def test_3477_after_a_not_live_read_then_a_live_read_leaving_the_watch_logs_only_the_final_three_consecutive_misses(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    states = iter(["live", "live", "unreadable", "live", "dead", "dead", "dead"])
    state = ["live"]
    real_live_conductor = pid_file.live_conductor

    def live_conductor(path):
        state[0] = next(states, "live")
        pid_path.write_text("42x\n" if state[0] == "unreadable" else "4242\nstart-A\n")
        return real_live_conductor(path)

    def kill(pid, sig):
        if state[0] == "dead":
            raise ProcessLookupError(pid)

    def ps(field, pid):
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return "100"
        return "python3 run_conductor.py 7" if str(pid) == "100" else "claude --print"

    monkeypatch.setattr(pid_file, "live_conductor", live_conductor)
    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    names = ("pid file unreadable", "pid dead")
    named = [[n for n in names if n in line] for line in out.splitlines()]
    assert (code, named) == (0, [["pid dead"], ["pid dead"], ["pid dead"], []]), out


def test_3477_a_conductor_reading_not_live_for_three_polls_while_its_pid_is_a_live_claude_child_is_watched_until_the_pid_is_dead(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    naps = [0]
    dead_read = [False]

    def nap(seconds):
        naps[0] += 1
        assert naps[0] < 200, "the watch never saw the pid die"

    def transient():
        return 1 <= naps[0] < 4

    def kill(pid, sig):
        if naps[0] >= 4:
            dead_read[0] = True
            raise ProcessLookupError(pid)

    def ps(field, pid):
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return "100"
        if str(pid) == "100":
            return "bash -l" if transient() else "python3 run_conductor.py 7"
        return "claude --print"

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], dead_read[0]) == (0, ["restarts 7 0"], True), out


def test_3477_a_conductor_reading_not_live_for_three_polls_because_its_own_command_lacks_claude_is_watched_until_the_pid_is_dead(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    naps = [0]
    dead_read = [False]

    def nap(seconds):
        naps[0] += 1
        assert naps[0] < 200, "the watch never saw the pid die"

    def kill(pid, sig):
        if naps[0] >= 4:
            dead_read[0] = True
            raise ProcessLookupError(pid)

    def ps(field, pid):
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return "100"
        if str(pid) == "100":
            return "python3 run_conductor.py 7"
        return "bash -l" if 1 <= naps[0] < 4 else "claude --print"

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], dead_read[0]) == (0, ["restarts 7 0"], True), out


def test_3477_a_conductor_whose_recorded_pid_is_dead_for_three_polls_ends_the_watch_with_restarts_7_0_and_exit_0(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    naps = [0]

    def nap(seconds):
        naps[0] += 1
        assert naps[0] < 200, "the watch never left"

    def kill(pid, sig):
        if naps[0] >= 1:
            raise ProcessLookupError(pid)

    def ps(field, pid):
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return "100"
        if str(pid) == "100":
            return "python3 run_conductor.py 7"
        return "claude --print"

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:]) == (0, ["restarts 7 0"]), out


@pytest.mark.parametrize("unreadable", ["", None, False], ids=["empty-lstart", "ps-exits-nonzero", "ps-cannot-launch"])
def test_3526_a_conductor_whose_start_time_ps_cannot_report_for_three_polls_while_its_pid_answers_kill_0_is_watched_until_the_pid_is_dead(tmp_path, run_cli, monkeypatch, unreadable):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    naps = [0]
    dead_read = [False]

    def nap(seconds):
        naps[0] += 1
        assert naps[0] < 200, "the watch never saw the pid die"

    def kill(pid, sig):
        if naps[0] >= 6:
            dead_read[0] = True
            raise ProcessLookupError(pid)

    def ps(field, pid):
        if field == "lstart":
            return unreadable if 1 <= naps[0] < 6 else "start-A"
        if field == "ppid":
            return "100"
        if str(pid) == "100":
            return "python3 run_conductor.py 7"
        return "claude --print"

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], dead_read[0]) == (0, ["restarts 7 0"], True), out


@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP", "SIGINT"])
def test_3526_a_restarter_sent_a_signal_while_its_conductor_is_live_logs_the_signal_as_why_it_exits_and_exits_2_without_printing_restarts_7_0(tmp_path, run_cli, monkeypatch, name):
    import signal
    restart_conductor = importlib.import_module("veri.restart_conductor")
    sent = getattr(signal, name)
    handlers = {}
    naps = [0]

    def register(signum, handler):
        handlers[signum] = handler

    def nap(seconds):
        naps[0] += 1
        if naps[0] == 2 and sent in handlers:
            handlers[sent](sent, None)
        if naps[0] >= 30:
            raise SystemExit(99)

    monkeypatch.setattr(signal, "signal", register)
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: True)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, "restarts 7 0" in out, f"restarter exiting on {name}" in out) == (2, False, True), (code, out, err)

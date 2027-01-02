"""In-process cases for veri/restart_conductor.py: an unreadable pid file and a pid file naming a still-starting run-conductor."""
import importlib
import json
import os

from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def _3633_watch_an_unreadable_pid_file(tmp_path, run_cli, monkeypatch, process_issue, process_cwd, removed=False):
    """A watcher for run 7 whose pid file turns unreadable after two reads while a run_conductor.py process for
    `process_issue`, its cwd `process_cwd(main tree)`, stays listed for 30 naps (with `removed`, the pid file is gone
    instead); the stop and launch calls it made."""
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    reads = [0]
    naps = [0]
    calls = []
    real_live_conductor = pid_file.live_conductor

    def live_conductor(path):
        reads[0] += 1
        if reads[0] <= 2:
            pid_path.write_text("4242\nstart-A\n")
        elif removed:
            pid_path.unlink(missing_ok=True)
        else:
            pid_path.write_text("42x\n")
        return real_live_conductor(path)

    def nap(seconds):
        naps[0] += 1

    def process_live():
        return naps[0] < 30

    def ps(field, pid):
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return "100"
        return "python3 run_conductor.py 7" if str(pid) == "100" else "claude --print"

    monkeypatch.setattr(pid_file, "live_conductor", live_conductor)
    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(pid_file, "conductors", lambda: [("999", process_issue)] if process_live() else [])
    monkeypatch.setattr(pid_file, "cwd_of", lambda pid: process_cwd(os.getcwd()) if pid == "999" else None)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "stopped" if process_live() else "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    return calls[:2]


def test_3633_an_unreadable_pid_file_while_a_run_conductor_process_for_the_run_is_live_does_not_relaunch_the_conductor(tmp_path, run_cli, monkeypatch):
    calls = _3633_watch_an_unreadable_pid_file(tmp_path, run_cli, monkeypatch, "7", lambda root: os.path.join(root, ".tdd", "wt", "7"))

    assert calls == [("stop", "at-ledger", "7")]


def test_3633_an_unreadable_pid_file_while_only_a_run_conductor_process_for_another_issue_is_live_relaunches_the_conductor(tmp_path, run_cli, monkeypatch):
    calls = _3633_watch_an_unreadable_pid_file(tmp_path, run_cli, monkeypatch, "8", lambda root: root)

    assert calls == [("stop", "at-ledger", "7"), ("launch", "7")]


def test_3633_an_unreadable_pid_file_while_only_another_repositorys_run_conductor_process_for_the_run_is_live_relaunches_the_conductor(tmp_path, run_cli, monkeypatch):
    calls = _3633_watch_an_unreadable_pid_file(tmp_path, run_cli, monkeypatch, "7", lambda root: root + "-other-repo")

    assert calls == [("stop", "at-ledger", "7"), ("launch", "7")]


def test_3633_a_missing_pid_file_while_a_run_conductor_process_for_the_run_is_live_does_not_relaunch_the_conductor(tmp_path, run_cli, monkeypatch):
    calls = _3633_watch_an_unreadable_pid_file(tmp_path, run_cli, monkeypatch, "7", lambda root: root, removed=True)

    assert calls == [("stop", "at-ledger", "7")]


def test_6183_a_relaunched_conductor_still_starting_under_its_own_pid_for_longer_than_the_launch_wait_is_waited_for_and_watched(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    run_tree = tmp_path / ".tdd" / "wt" / "7"
    pid_path = run_tree / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    old, starting, launched = 4242, 5000, 6000
    now = [0]
    relaunched_at = []
    dead = set()
    launched_seen_dead = [False]

    def nap(seconds):
        now[0] += seconds
        assert now[0] < 2000, "the watch never left"
        if relaunched_at and now[0] - relaunched_at[0] >= 4 * restart_conductor.LAUNCH_WAIT:
            dead.update({starting, launched})
        elif relaunched_at and now[0] - relaunched_at[0] >= 3 * restart_conductor.LAUNCH_WAIT:
            pid_path.write_text(f"{launched}\nstart-A\n")

    def detach_leaf(run):
        relaunched_at.append(now[0])
        pid_path.write_text(f"{starting}\nstart-A\n")

    def kill(pid, sig):
        if pid in dead:
            launched_seen_dead[0] = launched_seen_dead[0] or pid == launched
            raise ProcessLookupError(pid)

    def ps(field, pid):
        pid = int(pid)
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return {old: "100", starting: "200", launched: str(starting)}[pid]
        return {100: "python3 run_conductor.py 7", 200: "sh -c detached", starting: "python3 run_conductor.py 7",
                old: "claude --print", launched: "claude --print"}[pid]

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(pid_file, "conductors", lambda: [(str(starting), "7")] if relaunched_at and starting not in dead else [])
    monkeypatch.setattr(pid_file, "cwd_of", lambda pid: str(run_tree))
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if relaunched_at else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: dead.add(old), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], launched_seen_dead[0]) == (0, ["restarts 7 1"], True), err


def test_6183_a_relaunched_process_that_claims_the_pid_file_and_dies_before_starting_the_conductor_exits_2_naming_the_missing_record(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    run_tree = tmp_path / ".tdd" / "wt" / "7"
    pid_path = run_tree / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    pid_path.write_text("4242\nstart-A\n")
    old, starting = 4242, 5000
    now = [0]
    relaunched_at = []
    dead = set()

    def nap(seconds):
        now[0] += seconds
        assert now[0] < 2000, "the watch never left"
        if relaunched_at and now[0] - relaunched_at[0] >= 2 * restart_conductor.LAUNCH_WAIT:
            dead.add(starting)

    def detach_leaf(run):
        relaunched_at.append(now[0])
        pid_path.write_text(f"{starting}\nstart-A\n")

    def kill(pid, sig):
        if pid in dead:
            raise ProcessLookupError(pid)

    def ps(field, pid):
        pid = int(pid)
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return {old: "100", starting: "200"}[pid]
        return {100: "python3 run_conductor.py 7", 200: "sh -c detached", starting: "python3 run_conductor.py 7",
                old: "claude --print"}[pid]

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(pid_file, "conductors", lambda: [(str(starting), "7")] if relaunched_at and starting not in dead else [])
    monkeypatch.setattr(pid_file, "cwd_of", lambda pid: str(run_tree))
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: dead.add(old), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    message = "no conductor was recorded for run 7 within 60s of its relaunch"
    assert (code, message in err, len(relaunched_at), starting in dead) == (2, True, 1, True), err


def test_6183_a_watcher_armed_while_the_pid_file_names_a_still_starting_run_conductor_for_longer_than_the_launch_wait_watches_it_once_started(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    pid_path = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    starting, launched = 5000, 6000
    pid_path.write_text(f"{starting}\nstart-A\n")
    now = [0]
    dead = set()
    stops = []

    def nap(seconds):
        now[0] += seconds
        assert now[0] < 2000, "the watch never left"
        if now[0] >= 4 * restart_conductor.LAUNCH_WAIT:
            dead.update({starting, launched})
        elif now[0] >= 3 * restart_conductor.LAUNCH_WAIT:
            pid_path.write_text(f"{launched}\nstart-A\n")

    def kill(pid, sig):
        if pid in dead:
            raise ProcessLookupError(pid)

    def ps(field, pid):
        pid = int(pid)
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return {starting: "200", launched: str(starting)}[pid]
        return {200: "sh -c detached", starting: "python3 run_conductor.py 7", launched: "claude --print"}[pid]

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: stops.append((mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], stops) == (0, ["restarts 7 0"], [("at-ledger", "7")]), err


def test_6183_a_watcher_armed_while_the_pid_file_names_a_still_starting_run_conductor_that_dies_before_starting_the_conductor_exits_3(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    run_tree = tmp_path / ".tdd" / "wt" / "7"
    pid_path = run_tree / ".tdd" / "conductor.pid"
    pid_path.parent.mkdir(parents=True)
    starting = 5000
    pid_path.write_text(f"{starting}\nstart-A\n")
    now = [0]
    dead = set()

    def nap(seconds):
        now[0] += seconds
        assert now[0] < 2000, "the watch never left"
        if now[0] >= restart_conductor.LAUNCH_WAIT // 2:
            dead.add(starting)

    def kill(pid, sig):
        if pid in dead:
            raise ProcessLookupError(pid)

    def ps(field, pid):
        pid = int(pid)
        if field == "lstart":
            return "start-A"
        if field == "ppid":
            return {starting: "200"}[pid]
        return {200: "sh -c detached", starting: "python3 run_conductor.py 7"}[pid]

    monkeypatch.setattr(pid_file, "ps_field", ps)
    monkeypatch.setattr(pid_file, "conductors", lambda: [(str(starting), "7")] if starting not in dead else [])
    monkeypatch.setattr(pid_file, "cwd_of", lambda pid: str(run_tree))
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out, starting in dead) == (3, "", True), err

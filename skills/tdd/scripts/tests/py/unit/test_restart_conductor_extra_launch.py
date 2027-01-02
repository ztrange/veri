"""In-process cases for veri/restart_conductor.py: the extra launches after a relaunch ends on an API error with no turn done."""
import importlib
import json
import os

from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def test_6162_a_relaunched_conductor_ending_on_an_api_error_with_no_turn_done_is_launched_again_twice_60s_apart_and_the_third_is_watched(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 4]
    now = [0]
    launched_at = []
    ended_at = {}

    def nap(seconds):
        now[0] += seconds
        assert now[0] < 2000, "the watch never left"

    def conductor_alive(run):
        current = len(launched_at)
        if live_reads[current]:
            live_reads[current] -= 1
            return True
        ended_at.setdefault(current, now[0])
        return False

    def detach_leaf(run):
        launched_at.append(now[0])
        append([init, refused] if len(launched_at) < 3 else [init, usage(1000), usage(2000)])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launched_at else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, len(launched_at), live_reads[3]) == (0, 3, 0), err
    waits = [launched_at[n] - ended_at[n] for n in (1, 2)]
    assert all(60 <= wait <= 65 for wait in waits), waits


def test_6162_a_relaunched_conductor_ending_on_an_api_error_after_a_turn_is_not_launched_again(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    failed_after_a_turn = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
                           "usage": {"input_tokens": 1000, "output_tokens": 1}, "result": "API Error: 500"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 0, 0]
    launches = []

    def conductor_alive(run):
        current = len(launches)
        if live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, usage(1000), failed_after_a_turn])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, launches, out.splitlines()[-1:]) == (0, ["7"], ["restarts 7 1"]), err


def test_6162_a_relaunched_conductor_ending_with_no_turn_done_on_a_reason_other_than_api_error_is_not_launched_again(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    ended_with_no_turn = {"type": "result", "subtype": "error_during_execution", "is_error": True, "num_turns": 1,
                          "terminal_reason": "aborted_streaming", "usage": {"input_tokens": 0, "output_tokens": 0}}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 0, 0]
    launches = []

    def conductor_alive(run):
        current = len(launches)
        if live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, ended_with_no_turn])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, launches, out.splitlines()[-1:]) == (0, ["7"], ["restarts 7 1"]), err


def test_6162_the_conductor_the_watcher_was_armed_on_ending_on_an_api_error_with_no_turn_done_is_not_launched_again(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    records = [{"type": "system", "subtype": "init"},
               {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
                "usage": {"input_tokens": 0, "output_tokens": 0},
                "result": "Authentication error · Claude Code isn't signed in inside this container"}]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True])
    launches = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: launches.append(run), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, launches, out.splitlines()[-1:]) == (0, [], ["restarts 7 0"]), err


def test_6162_while_it_waits_before_an_extra_launch_restart_pending_holds_the_watchers_pid(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    pending = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 2]
    launches = []
    held = [0, 0, 0, 0]

    def nap(seconds):
        if pending.exists() and pending.read_text().splitlines()[:1] == [str(os.getpid())]:
            held[len(launches)] += seconds

    def conductor_alive(run):
        current = len(launches)
        if live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused] if len(launches) < 3 else [init, usage(1000), usage(2000)])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, len(launches)) == (0, 3), err
    assert [held[1] >= 60, held[2] >= 60] == [True, True], held


def test_6162_when_the_relaunch_and_both_extra_launches_end_on_an_api_error_with_no_turn_done_nothing_more_is_launched_and_it_exits_2(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 2]
    launches = []

    def conductor_alive(run):
        current = len(launches)
        if current < len(live_reads) and live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (len(launches), code) == (3, 2), (out, err)


def test_6162_a_later_growth_relaunch_gets_two_extra_launches_of_its_own_after_an_earlier_one_used_one(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    grown = [init, usage(1000), usage(60500)]
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append(grown)
    sessions = [[init, refused], grown, [init, refused], [init, refused], [init, usage(1000), usage(2000)]]
    live_reads = [2] * (1 + len(sessions))
    launches = []

    def conductor_alive(run):
        current = len(launches)
        if live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        append(sessions[len(launches)])
        launches.append(run)

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, len(launches), out.splitlines()[-1:]) == (0, 5, ["restarts 7 5"]), (out, err)


def test_6162_a_relaunched_conductor_ending_on_an_api_error_with_no_turn_done_before_it_is_ever_seen_alive_is_launched_again_twice_60s_apart(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = {0: 2, 3: 4}
    now = [0]
    launched_at = []

    def nap(seconds):
        now[0] += seconds
        assert now[0] < 2000, "the watch never left"

    def conductor_alive(run):
        current = len(launched_at)
        if live_reads.get(current):
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launched_at.append(now[0])
        append([init, refused] if len(launched_at) < 3 else [init, usage(1000), usage(2000)])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launched_at else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (len(launched_at), code, live_reads[3]) == (3, 0, 0), err
    gaps = [later - earlier for earlier, later in zip(launched_at, launched_at[1:], strict=False)]
    assert all(60 <= gap <= 125 for gap in gaps), gaps

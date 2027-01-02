"""In-process cases for veri/restart_conductor.py: the growth threshold, the relaunch and the new session's growth."""
import importlib
import json

from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def test_3223_a_relaunch_records_exactly_one_conductor_restart_event_with_the_growth_and_the_knob_in_the_runs_events_log(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    alive = iter([True, True, False])
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    restarts = [(e.get("growth"), e.get("knob")) for e in lines if e.get("event") == "conductor-restart"]
    assert restarts == [("59500", "30000")]


def test_3223_after_a_relaunch_it_goes_on_watching_and_when_the_new_launch_ends_with_the_run_not_stopped_it_prints_restarts_7_1_and_exits_0(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    log = tmp_path / ".tdd" / "conductor-7.log"
    log.write_text("".join(json.dumps(r) + "\n" for r in [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]))
    alive = iter([True, True, False, False, False, True, False, False, False])
    states = iter(["stopped", "✅ Done"])
    calls = []

    def detach_leaf(run):
        calls.append(("launch", run))
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in [{"type": "system", "subtype": "init"}, usage(2000)]))

    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: next(states, "✅ Done"), raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], calls) == (0, ["restarts 7 1"], [("stop", "at-ledger", "7"), ("launch", "7")])


def test_3223_a_live_conductor_is_stopped_at_85_percent_of_a_knob_the_caller_sets_not_at_the_default_threshold(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(9500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], env={"VERI_RESET_GROWTH_CONDUCTOR": "10000"}, cwd=tmp_path)

    assert calls == [("stop", "at-ledger", "7")]


def test_6330_with_the_knob_unset_a_live_conductor_at_101999_tokens_of_growth_is_not_asked_to_stop(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    monkeypatch.delenv("VERI_RESET_GROWTH_CONDUCTOR", raising=False)
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(102999)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], calls) == (0, ["restarts 7 0"], [])


def test_6330_with_the_knob_unset_a_live_conductor_at_102000_tokens_of_growth_is_asked_for_the_at_ledger_stop(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    monkeypatch.delenv("VERI_RESET_GROWTH_CONDUCTOR", raising=False)
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(103000)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], calls) == (0, ["restarts 7 0"], [("stop", "at-ledger", "7")])


def test_3223_when_the_conductor_exits_after_its_own_stop_and_the_run_is_not_stopped_it_relaunches_nothing_removes_restart_pending_and_prints_restarts_7_0(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    pending = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], pending.exists(), calls) == (0, ["restarts 7 0"], False, [("stop", "at-ledger", "7")])


def _relaunch_setup(tmp_path, monkeypatch, alive_script, states):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter(alive_script)
    states = iter(states)
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: next(states, "✅ Done"), raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)
    return restart_conductor, alive


def test_3223_when_the_new_conductor_is_not_yet_recorded_right_after_the_relaunch_the_watch_waits_for_it_and_goes_on_watching(tmp_path, run_cli, monkeypatch):
    # initial check, watch, exit, then two empty polls after the relaunch, the new conductor, its end
    restart_conductor, alive = _relaunch_setup(
        tmp_path, monkeypatch, [True, True, False, False, False, False, False, True], ["stopped", "✅ Done"])

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], list(alive)) == (0, ["restarts 7 1"], [])


def test_3223_when_no_conductor_is_recorded_within_the_bound_after_the_relaunch_it_exits_2_naming_it_on_stderr_and_removes_restart_pending(tmp_path, run_cli, monkeypatch):
    restart_conductor, alive = _relaunch_setup(tmp_path, monkeypatch, [True, True, False], ["stopped"])
    pending = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, "restarts" in out, "7" in err and "conductor" in err, pending.exists()) == (2, False, True, False)


def test_3369_a_relaunched_conductor_whose_init_record_is_not_yet_written_is_not_stopped_for_the_growth_its_predecessor_accrued(tmp_path, run_cli, monkeypatch):
    restart_conductor, alive = _relaunch_setup(
        tmp_path, monkeypatch, [True, True, False, False, False, True, True, False, False, False], ["stopped", "✅ Done"])
    pending = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    calls = []
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run, pending.exists())), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, calls) == (0, [("stop", "at-ledger", "7", True), ("launch", "7")])


def test_3369_a_relaunched_conductor_whose_own_session_growth_reaches_85_percent_of_the_knob_is_stopped_again(tmp_path, run_cli, monkeypatch):
    # initial check, watch, exit, the new conductor, its watch (growth reached), its exit
    restart_conductor, alive = _relaunch_setup(
        tmp_path, monkeypatch, [True, True, False, False, False, True, True, False, False, False], ["stopped", "✅ Done"])
    def usage(n):
        return {"type": "assistant", "message": {"id": f"n{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    log = tmp_path / ".tdd" / "conductor-7.log"
    calls = []

    def detach_leaf(run):
        calls.append(("launch", run))
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]))

    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, calls) == (0, [("stop", "at-ledger", "7"), ("launch", "7"), ("stop", "at-ledger", "7")])


def test_3389_a_conductor_log_ending_in_an_init_record_after_a_usage_record_keeps_watching_with_no_restart_pending_and_no_stop(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    usage = {"type": "assistant", "message": {"id": "a", "usage": {"input_tokens": 80000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "conductor-7.log").write_text(
        "".join(json.dumps(r) + "\n" for r in [usage, {"type": "system", "subtype": "init"}]))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    pending = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    assert (code, out.splitlines()[-1:], calls, pending.exists()) == (0, ["restarts 7 0"], [], False)


def test_3389_once_the_new_sessions_usage_records_land_after_an_init_record_growth_is_computed_again_and_the_conductor_is_stopped_with_mode_at_ledger(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [usage(80000), {"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert calls == [("stop", "at-ledger", "7")]

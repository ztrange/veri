"""In-process cases for veri/restart_conductor.py, the module restart-conductor.sh is a shim over."""
import contextlib
import importlib
import json
import os
import signal
import tempfile

import pytest


@pytest.fixture(autouse=True)
def recorded_signal_handlers(monkeypatch):
    """main() installs SIGTERM/SIGHUP/SIGINT handlers; record them so none outlives a case in the worker."""
    handlers = {}
    monkeypatch.setattr(signal, "signal", lambda signum, handler: handlers.__setitem__(signum, handler))
    return handlers


@pytest.fixture(autouse=True)
def no_run_conductor_processes(monkeypatch):
    """The `ps` listing of run_conductor.py processes, empty unless a case lists its own: an unreadable or missing pid
    file makes the watch read that listing, and the fast tier runs no `ps`."""
    monkeypatch.setattr(importlib.import_module("pid_file"), "conductors", lambda: [])


def test_3223_called_with_no_run_number_exits_2_with_a_usage_line_naming_the_script_and_writes_nothing(tmp_path, run_cli):
    restart_conductor = importlib.import_module("veri.restart_conductor")

    code, out, err = run_cli(restart_conductor, [], cwd=tmp_path)

    assert (code, out, "restart-conductor.sh" in err, list(tmp_path.iterdir())) == (2, "", True, [])


def test_3223_called_with_a_run_number_that_is_not_a_positive_integer_exits_2_and_writes_nothing(tmp_path, run_cli):
    restart_conductor = importlib.import_module("veri.restart_conductor")

    results = [run_cli(restart_conductor, [n], cwd=tmp_path) for n in ("abc", "0", "-3", "1.5")]

    assert ([code for code, _, _ in results], [out for _, out, _ in results], list(tmp_path.iterdir())) == ([2] * 4, [""] * 4, [])


def test_3223_called_with_a_non_ascii_digit_run_number_exits_2_and_writes_nothing(tmp_path, run_cli):
    restart_conductor = importlib.import_module("veri.restart_conductor")

    code, out, err = run_cli(restart_conductor, ["٣"], cwd=tmp_path)

    assert (code, out, list(tmp_path.iterdir())) == (2, "", [])


def test_3223_a_growth_knob_that_is_not_a_whole_number_of_at_least_1_exits_2_naming_the_variable_and_value_and_writes_nothing(tmp_path, run_cli):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    values = ("abc", "0", "-5", "1.5", "")

    results = [run_cli(restart_conductor, ["7"], env={"VERI_RESET_GROWTH_CONDUCTOR": v}, cwd=tmp_path) for v in values]

    assert (
        [code for code, _, _ in results],
        [out for _, out, _ in results],
        [("VERI_RESET_GROWTH_CONDUCTOR" in err, repr(v) in err) for (_, _, err), v in zip(results, values, strict=True)],
        list(tmp_path.iterdir()),
    ) == ([2] * 5, [""] * 5, [(True, True)] * 5, [])


def test_3223_a_run_with_no_live_conductor_when_it_starts_exits_3_printing_nothing(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    now = [0.0]

    def nap(seconds):
        now[0] += seconds

    class FakeClock:
        sleep = staticmethod(nap)
        time = staticmethod(lambda: now[0])
        monotonic = staticmethod(lambda: now[0])

    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)
    monkeypatch.setattr(restart_conductor, "time", FakeClock, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out, err, list(tmp_path.iterdir())) == (3, "", "", [])


def test_3223_a_live_conductor_below_the_growth_threshold_that_exits_with_the_run_not_stopped_relaunches_nothing_and_prints_restarts_0(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(11000)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda run: calls.append(("stop", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], calls) == (0, ["restarts 7 0"], [])


def test_3223_while_the_conductor_is_alive_the_watch_waits_through_the_sleep_wrapper_with_a_positive_interval(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    alive = iter([True, True, True, False])
    reads = []
    naps = []

    def conductor_alive(run):
        reads.append(next(alive, False))
        return reads[-1]

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: naps.append((reads[-1], seconds)), raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert [seconds > 0 for live, seconds in naps if live] == [True, True]


def test_3223_the_sleep_wrapper_waits_by_handing_the_seconds_to_time_sleep(monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    waits = []
    monkeypatch.setattr(restart_conductor.time, "sleep", lambda seconds: waits.append(seconds))

    restart_conductor.sleep(2.5)

    assert waits == [2.5]


def test_3223_a_live_conductor_whose_growth_reaches_85_percent_of_the_default_knob_at_25500_is_stopped_with_mode_at_ledger(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(26500)]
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


def test_3346_a_conductor_log_with_a_leading_plain_text_line_is_measured_from_its_json_records_alone(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text(
        "update-veri.sh: already current\n" + "".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, calls) == (0, [("stop", "at-ledger", "7")])


def test_3346_a_conductor_log_whose_every_line_is_plain_text_measures_no_growth_and_keeps_watching_stopping_nothing(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "conductor-7.log").write_text(
        "update-veri.sh: already current\nc0b101862952205cdffbd5a839c271fe1e72044b -> 57b4449cfe552641\n")
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], calls) == (0, ["restarts 7 0"], [])


def test_3346_a_conductor_log_that_exists_but_cannot_be_read_exits_2_with_a_stderr_line_naming_conductor_7_log(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd" / "conductor-7.log").mkdir(parents=True)
    alive = iter([True, True, False])
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, "conductor-7.log" in err) == (2, True)


def test_3223_a_live_conductor_whose_growth_is_25499_with_the_default_knob_is_not_stopped(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(26499)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter([True, True, False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert calls == []


def test_5912_before_it_stops_the_conductor_restart_pending_records_the_run_heads_sha_on_the_line_after_its_pid(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    sha = "1234567890abcdef1234567890abcdef12345678"
    wt = tmp_path / ".tdd" / "wt" / "7"
    (wt / ".git" / "objects").mkdir(parents=True)
    (wt / ".git" / "refs" / "heads").mkdir(parents=True)
    (wt / ".git" / "HEAD").write_text(sha + "\n")
    pending = wt / ".tdd" / "restart-pending"
    alive = iter([True, True, False])
    seen = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: seen.append(pending.read_text().splitlines() if pending.exists() else None), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert seen == [[str(os.getpid()), sha]]


def test_3223_started_from_a_linked_worktree_it_reads_the_conductor_log_and_writes_restart_pending_under_the_main_working_tree(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (main / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    pending = main / ".tdd" / "wt" / "7" / ".tdd" / "restart-pending"
    alive = iter([True, True, False])
    seen = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: seen.append(pending.exists()), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=start)

    assert seen == [True]


def test_3223_the_stop_wrapper_requests_mode_at_ledger_leaving_the_run_stop_file_holding_at_ledger(tmp_path, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    monkeypatch.chdir(tmp_path)

    restart_conductor.stop_run("at-ledger", "7")

    stop = tdd / "stop"
    assert (stop.read_text().strip() if stop.exists() else None) == "at-ledger"


def test_3223_the_stop_wrapper_started_from_a_linked_worktree_writes_the_at_ledger_stop_file_under_the_main_working_tree(tmp_path, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    (start / ".tdd").mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    monkeypatch.chdir(start)

    restart_conductor.stop_run("at-ledger", "7")

    stop = main / ".tdd" / "wt" / "7" / ".tdd" / "stop"
    assert (stop.read_text().strip() if stop.exists() else None) == "at-ledger"


def test_3223_the_run_state_of_a_run_whose_last_end_is_a_stop_reads_stopped(tmp_path, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    events = [{"ts": 1, "event": "launch", "issue": 7, "phase": "red"}, {"ts": 2, "event": "stop", "issue": 7, "mode": "at-ledger"}]
    (tdd / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    monkeypatch.chdir(tmp_path)

    assert restart_conductor.run_state("7") == "stopped"


def test_3223_the_detach_wrapper_launches_detach_leaf_on_run_conductor_for_the_run_appending_stdout_to_the_main_trees_conductor_log(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    log = main / ".tdd" / "conductor-7.log"
    log.write_text("earlier launch\n")

    def launching(line, stdout=None, **kwargs):
        stdout.write("new launch\n")
        stdout.flush()
        return 0, "", ""

    fake = fake_processes.answers({"detach-leaf": launching})
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launches = [[os.path.basename(a) for a in argv] for argv in fake.argvs]
    assert (launches, log.read_text()) == ([["detach-leaf.sh", "run-conductor.sh", "7"]], "earlier launch\nnew launch\n")


def test_3729_detach_leaf_launches_one_process_on_the_detach_and_run_conductor_scripts_in_the_scripts_directory_holding_restart_conductor_sh(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    scripts = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    fake = fake_processes.answers({"": (0, "", "")})
    monkeypatch.chdir(start)
    monkeypatch.setattr(importlib.import_module("run_pins"), "launch_env", lambda issue, root: {})

    restart_conductor.detach_leaf("7")

    assert (os.path.exists(os.path.join(scripts, "restart-conductor.sh")), fake.argvs) == (
        True, [[os.path.join(scripts, "detach-leaf.sh"), os.path.join(scripts, "run-conductor.sh"), "7"]])


def test_3223_a_run_is_live_when_pid_files_live_conductor_check_names_a_conductor_for_its_worktree_under_the_main_tree(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    pid_file = importlib.import_module("pid_file")
    worktree = str(tmp_path / ".tdd" / "wt" / "7")
    asked = []
    state = {"gone": False}

    def live_conductor(path):
        asked.append(path)
        return None if state["gone"] else "4242"

    monkeypatch.setattr(pid_file, "live_conductor", live_conductor)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: state.update(gone=True), raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], set(asked)) == (0, ["restarts 7 0"], {worktree})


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


def _write_growth_log(tmp_path):
    """A conductor log for run 7 under tmp_path/.tdd: an init record and usage records over 85% of the default knob."""
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))


def test_3382_with_growth_over_the_threshold_and_a_conductor_alive_for_several_passes_stop_run_is_called_once_not_once_per_pass(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    alive = iter([True] * 5 + [False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    _write_growth_log(tmp_path)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert calls == [("stop", "at-ledger", "7")]


def test_3382_when_the_watcher_asked_and_the_run_is_not_stopped_at_the_conductors_exit_the_at_ledger_stop_it_wrote_is_removed_with_restart_pending(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    alive = iter([True, True, False])

    def write_stop(mode, run):
        run_tdd.mkdir(parents=True, exist_ok=True)
        (run_tdd / "stop").write_text(mode)

    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    _write_growth_log(tmp_path)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "❌ Bailed", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", write_stop, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert ((run_tdd / "stop").exists(), (run_tdd / "restart-pending").exists()) == (False, False)


def test_3382_with_the_conductor_alive_for_several_passes_after_the_ask_and_the_run_stopped_at_its_exit_the_watcher_asks_once_and_relaunches_once(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    _write_growth_log(tmp_path)
    alive = iter([True] * 5 + [False])
    calls = []
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: calls.append(("stop", mode, run)), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: calls.append(("launch", run)), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert calls == [("stop", "at-ledger", "7"), ("launch", "7")]


def test_3382_the_watchers_own_at_ledger_stop_is_removed_at_the_conductors_exit_while_an_operators_at_ledger_stop_written_in_the_same_window_is_left_in_place(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    stop_run_module = importlib.import_module("veri.stop_run")
    stops = {}
    for name, operator_writes in (("watcher", False), ("operator", True)):
        tree = tmp_path / name
        run_dir = tree / ".tdd" / "wt" / "7"
        (run_dir / ".tdd").mkdir(parents=True)
        _write_growth_log(tree)
        alive = iter([True, True, False])

        def operator_stop(seconds, run_dir=run_dir, operator_writes=operator_writes):
            if operator_writes:
                stop_run_module.stop_run(str(run_dir), "at-ledger")

        monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run, alive=alive: next(alive, False), raising=False)
        monkeypatch.setattr(restart_conductor, "run_state", lambda run: "❌ Bailed", raising=False)
        monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
        monkeypatch.setattr(restart_conductor, "sleep", operator_stop, raising=False)

        run_cli(restart_conductor, ["7"], cwd=tree)

        stop = run_dir / ".tdd" / "stop"
        stops[name] = stop.read_text().strip() if stop.exists() else None

    assert stops == {"watcher": None, "operator": "at-ledger"}


def launched_envs(fake):
    """The environment each faked launch ran with: its env kwarg, else the watcher's own."""
    return [os.environ if kwargs.get("env") is None else kwargs["env"] for _, kwargs in fake.seen]


def test_3402_a_veri_value_in_the_watchers_environment_but_not_in_the_launch_record_is_absent_from_the_relaunched_process(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd" / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "99")
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get("VERI_STEP_GROWTH"), seen.get("VERI_REFACTOR_BUDGET")) for seen in launched_envs(fake)]

    assert launched == [("18", None)]


def test_3402_a_launch_record_line_with_no_equals_sign_is_ignored_and_the_lines_around_it_still_reach_the_relaunched_process(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd" / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\nVERI_STRAY_LINE\nVERI_REFACTOR_BUDGET=3\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get("VERI_STEP_GROWTH"), seen.get("VERI_REFACTOR_BUDGET"), "VERI_STRAY_LINE" in seen) for seen in launched_envs(fake)]

    assert launched == [("18", "3", False)]


def test_3402_a_relaunched_conductor_keeps_the_watchers_non_veri_environment(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd" / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.setenv("PATH", "/watcher/bin:/usr/bin")
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get("PATH"), seen.get("VERI_STEP_GROWTH")) for seen in launched_envs(fake)]

    assert launched == [("/watcher/bin:/usr/bin", "18")]


@pytest.mark.parametrize("word", ["TOKEN", "KEY", "SECRET", "PASSWORD"])
def test_6021_a_credential_shaped_veri_name_reaches_the_relaunched_process_from_the_watchers_environment_never_from_the_launch_record(tmp_path, monkeypatch, fake_processes, word):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    own, recorded_only = f"VERI_OAUTH_{word}", f"VERI_STALE_{word}"
    (main / ".tdd" / "issue-7-launch-env").write_text(f"{own}=stale\n{recorded_only}=stale\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.setenv(own, "x")
    monkeypatch.delenv(recorded_only, raising=False)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get(own), seen.get(recorded_only)) for seen in launched_envs(fake)]

    assert launched == [("x", None)]


def test_6021_every_tunable_the_launch_record_holds_reaches_the_relaunched_process_with_its_recorded_value(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    recorded = {"VERI_HEARTBEAT": "11", "VERI_MODEL": "sonnet", "VERI_REFACTOR_BUDGET": "3",
                "VERI_REPLAN_BUDGET": "4", "VERI_TIMEOUT": "1234"}
    (main / ".tdd" / "issue-7-launch-env").write_text("".join(f"{name}={value}\n" for name, value in recorded.items()))
    fake = fake_processes.answers({"": (0, "", "")})

    for name in recorded:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_TIMEOUT", "99")
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [{name: seen.get(name) for name in recorded} for seen in launched_envs(fake)]

    assert launched == [recorded]


def test_6021_a_resume_that_prints_the_launch_env_file_leaves_the_restarters_oauth_token_out_of_the_conductor_log(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("procedure\n")
    record = main / ".tdd" / "issue-7-launch-env"
    marker = "marker-oauth-6021"
    record.write_text(f"VERI_OAUTH_TOKEN={marker}\nVERI_REPLAN_BUDGET=4\n")

    def resuming_conductor_cats_the_record(text, issue, env, claim=None, title=""):
        print(record.read_text(), end="")
        return 0

    def resume(line, stdout=None, env=None, **kwargs):
        with monkeypatch.context() as launched:
            launched.setattr(os, "environ", dict(env))
            launched.chdir(main)
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stdout):
                conductor_launch.launch(str(skill), "7", None)
        return 0, "", ""

    fake_processes.answers({"detach-leaf": resume})
    monkeypatch.setattr(conductor_launch.github, "gh_issue_view", lambda issue, field: "")
    monkeypatch.setattr(conductor_launch.pinned_scripts, "cloud_root", lambda: False)
    monkeypatch.setattr(conductor_launch, "conduct", resuming_conductor_cats_the_record)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("VERI_OAUTH_TOKEN", marker)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    lines = (main / ".tdd" / "conductor-7.log").read_text().splitlines()

    assert ([line for line in lines if marker in line], "VERI_REPLAN_BUDGET=4" in lines) == ([], True)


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


def _3712_watch_an_unstopped_exit(tmp_path, run_cli, monkeypatch, stop_text, on_sleep=lambda n, stop: None):
    """Watches run 7 over the threshold, the conductor then exiting with the run not stopped; the faked stop_run
    writes `stop_text` (none: no stop file) as the stop file."""
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    stop = run_tdd / "stop"
    restart_conductor, launches = _growth_stop_setup(tmp_path, monkeypatch, [True, True], lambda n: on_sleep(n, stop))
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "running", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: stop.write_text(stop_text) if stop_text is not None else None, raising=False)
    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)
    return code, out, launches, run_tdd


def test_3712_cleaning_up_an_unstopped_exit_leaves_a_foreign_stop_file_in_place_with_its_content_unchanged(tmp_path, run_cli, monkeypatch):
    def on_sleep(n, stop):
        if n == 1:
            stop.write_text("now")
            before = stop.stat().st_mtime_ns
            os.utime(stop, ns=(before + 1_000_000_000, before + 1_000_000_000))

    code, out, launches, run_tdd = _3712_watch_an_unstopped_exit(tmp_path, run_cli, monkeypatch, "at-ledger", on_sleep)

    assert ((run_tdd / "restart-pending").exists(), (run_tdd / "stop").read_text() if (run_tdd / "stop").exists() else None) == (False, "now")


def test_3712_cleaning_up_an_unstopped_exit_returns_without_raising_and_leaves_the_stop_file_absent_when_the_run_has_none(tmp_path, run_cli, monkeypatch):
    code, out, launches, run_tdd = _3712_watch_an_unstopped_exit(tmp_path, run_cli, monkeypatch, None)

    assert (code, out.splitlines()[-1:], launches, (run_tdd / "stop").exists()) == (0, ["restarts 7 0"], [], False)


def _growth_stop_setup(tmp_path, monkeypatch, alive_script, on_sleep):
    """A run whose conductor log is over 85% of the default knob, watched from the main tree at tmp_path, with the
    restarter's real at-ledger stop wrapper; `on_sleep(n)` acts on the run's stop file at the watch's n-th wait."""
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    records = [{"type": "system", "subtype": "init"}, usage(1000), usage(60500)]
    (tmp_path / ".tdd" / "conductor-7.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    alive = iter(alive_script)
    launches = []
    naps = []

    def nap(seconds):
        naps.append(seconds)
        on_sleep(len(naps))

    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: launches.append(run), raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)
    return restart_conductor, launches


def _operator_stop(run_tdd):
    """An operator's `stop-run.sh` request, written through stop_run's own writer, dated a second after the stop
    file it replaces, as a request made later than the restarter's would be."""
    stop = run_tdd / "stop"
    before = stop.stat().st_mtime_ns if stop.exists() else 0
    importlib.import_module("veri.stop_run").stop_run(str(run_tdd.parent), "at-ledger")
    os.utime(stop, ns=(before + 1_000_000_000, before + 1_000_000_000))


def _restart_events(run_tdd):
    events = run_tdd / "events.jsonl"
    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    return [e for e in lines if e.get("event") == "conductor-restart"]


def test_4331_an_operators_stop_written_after_the_restarters_own_ask_and_consumed_by_the_conductor_ends_the_watch_with_restarts_7_0_and_no_relaunch(tmp_path, run_cli, monkeypatch):
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"

    def on_sleep(n):
        if n == 1:  # after the restarter's own ask: the operator's stop-run.sh
            _operator_stop(run_tdd)
        if n == 2:  # the conductor honours the stop and clears it before exiting
            (run_tdd / "stop").unlink()

    restart_conductor, launches = _growth_stop_setup(tmp_path, monkeypatch, [True, True, True, False], on_sleep)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], launches, _restart_events(run_tdd)) == (0, ["restarts 7 0"], [], [])


def test_4331_a_conductor_that_consumed_only_the_restarters_own_stop_is_relaunched_once_with_a_conductor_restart_event(tmp_path, run_cli, monkeypatch):
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"

    def on_sleep(n):
        if n == 2:
            (run_tdd / "stop").unlink()

    restart_conductor, launches = _growth_stop_setup(tmp_path, monkeypatch, [True, True, True, True, False, False, False, True], on_sleep)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], launches, len(_restart_events(run_tdd))) == (0, ["restarts 7 1"], ["7"], 1)


def test_4331_an_operators_stop_written_after_the_conductors_last_live_poll_and_still_in_place_at_its_exit_ends_the_watch_with_restarts_7_0_and_no_relaunch(tmp_path, run_cli, monkeypatch):
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"

    def on_sleep(n):
        if n == 1:  # after the restarter's own ask, the operator's stop-run.sh; no live poll follows it
            _operator_stop(run_tdd)

    restart_conductor, launches = _growth_stop_setup(tmp_path, monkeypatch, [True, True, False], on_sleep)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    stop = run_tdd / "stop"
    assert (code, out.splitlines()[-1:], launches, stop.read_text() if stop.exists() else None) == (0, ["restarts 7 0"], [], "at-ledger\n")


def test_4331_an_operators_stop_already_pending_when_growth_crosses_the_threshold_is_not_overwritten_and_the_watch_ends_with_restarts_7_0_and_no_relaunch(tmp_path, run_cli, monkeypatch):
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    seen = []

    def on_sleep(n):
        if n == 2:  # the conductor reads the pending stop, honours it and clears it before exiting
            seen.append((run_tdd / "stop").read_text())
            (run_tdd / "stop").unlink()

    restart_conductor, launches = _growth_stop_setup(tmp_path, monkeypatch, [True, True, True, True, False], on_sleep)
    importlib.import_module("veri.stop_run").stop_run(str(run_tdd.parent), "at-leaf")

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1:], launches, seen) == (0, ["restarts 7 0"], [], ["at-leaf\n"])


def test_4599_with_the_default_knob_a_one_session_log_rising_from_78446_gets_an_at_ledger_stop_before_its_context_passes_110000(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    log = tmp_path / ".tdd" / "conductor-7.log"
    log.write_text("".join(json.dumps(r) + "\n" for r in [{"type": "system", "subtype": "init", "session_id": "s1"}, usage(78446)]))
    rising = [85000, 95000, 104000, 110000]
    written = [78446]

    def nap(seconds):  # between two polls the conductor takes its next turn
        if rising:
            written.append(rising.pop(0))
            with open(log, "a") as f:
                f.write(json.dumps(usage(written[-1])) + "\n")

    stops = []
    alive = iter([True] * 6)
    monkeypatch.setattr(restart_conductor, "conductor_alive", lambda run: next(alive, False), raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: stops.append((mode, written[-1])), raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", lambda run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", nap, raising=False)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert [mode for mode, _ in stops] == ["at-ledger"] and stops[0][1] < 110000, stops


def test_4848_the_conductor_restart_event_records_the_growth_read_when_the_stop_was_requested_not_a_later_negative_reading(tmp_path, run_cli, monkeypatch):
    monkeypatch.delenv("VERI_EVENT_STRICT")
    run_tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"

    def on_sleep(n):
        if n == 1:
            usage = {"input_tokens": 500, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
            with open(tmp_path / ".tdd" / "conductor-7.log", "a") as f:
                f.write(json.dumps({"type": "assistant", "message": {"id": "shrunk", "usage": usage}}) + "\n")
        if n == 2:
            (run_tdd / "stop").unlink()

    restart_conductor, _ = _growth_stop_setup(tmp_path, monkeypatch, [True, True, True, False, False, False, True], on_sleep)

    run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert [e.get("growth") for e in _restart_events(run_tdd)] == ["59500"]


def test_6021_a_relaunch_keeps_the_settings_veri_reads_outside_the_tunables_table(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    run_pins = importlib.import_module("veri.run_pins")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd").mkdir(exist_ok=True)
    launched_with = {"VERI_LEAF_TOOLS": "Read,Grep", "VERI_EVENT_STRICT": "1", "VERI_SKILL_REF": "origin/next"}
    run_pins.write_launch_env(str(main), "7", launched_with)
    fake = fake_processes.answers({"": (0, "", "")})

    for name in launched_with:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    relaunched = [{name: seen.get(name) for name in launched_with} for seen in launched_envs(fake)]

    assert relaunched == [launched_with]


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


def test_6162_when_the_last_extra_launch_also_ends_on_an_api_error_with_no_turn_done_one_system_killed_external_bail_is_written_to_the_runs_events_log(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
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

    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    bails = [(e.get("cause"), e.get("classification")) for e in lines if e.get("event") == "bail"]
    assert bails == [("killed-external", "system")], (out, err)


def test_6162_the_bail_after_the_last_extra_launch_labels_the_issue_bailed_with_no_state_label_issue_in_the_environment(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    github = importlib.import_module("github")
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
    labels = []

    def conductor_alive(run):
        current = len(launches)
        if current < len(live_reads) and live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused])

    monkeypatch.delenv("VERI_STATE_LABEL_ISSUE", raising=False)
    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: labels.append(("add", issue, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: labels.append(("remove", issue, label)))
    monkeypatch.setattr(github, "gh_issue_comment", lambda issue, body: None)
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert labels == [("add", "7", "bailed"), ("remove", "7", "pr-ready")], (out, err)


def test_6162_after_the_bail_one_bailed_comment_quotes_the_error_of_the_last_launch(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    github = importlib.import_module("github")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    def refused(error):
        return {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
                "usage": {"input_tokens": 0, "output_tokens": 0}, "result": error}
    errors = ["Authentication error · first launch refused", "Authentication error · second launch refused",
              "Authentication error · third launch refused"]
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 2]
    launches = []
    comments = []

    def conductor_alive(run):
        current = len(launches)
        if current < len(live_reads) and live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        append([init, refused(errors[len(launches)])])
        launches.append(run)

    def gh_issue_comment(issue, body):
        comments.append((issue, body, events.exists() and '"bail"' in events.read_text()))
        return "https://example.test/comment"

    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: None)
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: None)
    monkeypatch.setattr(github, "gh_issue_comment", gh_issue_comment)
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    seen = [(issue, body.startswith("### ⛔ Bailed"), [e for e in errors if e in body], after_bail)
            for issue, body, after_bail in comments]
    assert seen == [("7", True, [errors[-1]], True)], (out, err)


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


def test_6162_when_the_last_extra_launch_exits_before_it_is_ever_seen_alive_the_watcher_bails_labels_comments_the_error_and_exits_2(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    github = importlib.import_module("github")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    error = "Authentication error · Claude Code isn't signed in inside this container"
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0}, "result": error}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2]
    launches = []
    labels = []
    comments = []

    def conductor_alive(run):
        if not launches and live_reads[0]:
            live_reads[0] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused])

    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: labels.append(("add", issue, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: labels.append(("remove", issue, label)))
    monkeypatch.setattr(github, "gh_issue_comment", lambda issue, body: comments.append((issue, error in body)))
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    bails = [(e.get("cause"), e.get("classification")) for e in lines if e.get("event") == "bail"]
    assert (code, len(launches), bails, labels, comments) == (
        2, 3, [("killed-external", "system")], [("add", "7", "bailed"), ("remove", "7", "pr-ready")],
        [("7", True)]), (out, err)

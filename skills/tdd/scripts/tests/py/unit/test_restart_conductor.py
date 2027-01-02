"""In-process cases for veri/restart_conductor.py, the module restart-conductor.sh is a shim over."""
import importlib
import json
import os

from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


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

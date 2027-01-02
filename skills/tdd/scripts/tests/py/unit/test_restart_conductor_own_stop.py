"""In-process cases for veri/restart_conductor.py: the watcher's own stop, asked once, and an operator's stop."""
import importlib
import json
import os

from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def _write_growth_log(tmp_path):
    """A conductor log for run 7 under tmp_path/.tdd: an init record and usage records over 85% of a knob of 30000."""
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
    """A run whose conductor log is over 85% of a knob of 30000, watched from the main tree at tmp_path, with the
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

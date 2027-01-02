"""In-process cases for veri/watch_runs.py: the exits it reports, at its start and from a run's logs."""
import importlib
import itertools
import json
import os

import pytest
from watch_runs_support import real_conductor_processes  # noqa: F401


@pytest.fixture
def watch_runs():
    return importlib.import_module("veri.watch_runs")


def test_main_reports_at_its_start_a_run_seen_live_by_an_earlier_watch_whose_conductor_exited_between_watches_2995(
        monkeypatch, capsys, tmp_path, watch_runs):
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "done")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    listings = iter([["5", "7"], ["7"]])
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))
    assert (watch_runs.main([]), capsys.readouterr().out) == (0, "exited 5 done\n")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: [])
    code = watch_runs.main([])

    assert (code, capsys.readouterr().out) == (0, "exited 7 done\n")


def test_main_does_not_report_again_at_its_start_a_run_whose_exit_the_watch_running_at_the_time_reported_2995(
        monkeypatch, capsys, tmp_path, watch_runs):
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "done")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    listings = iter([["5", "7"], ["7"], [], []])
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))

    watches = []
    for _ in range(3):
        code = watch_runs.main([])
        watches.append((code, capsys.readouterr().out))

    assert watches == [(0, "exited 5 done\n"), (0, "exited 7 done\n"), (3, "nothing to watch\n")]


def test_main_reports_at_its_start_only_the_run_that_exited_between_watches_and_keeps_watching_the_run_still_live_2995(
        monkeypatch, capsys, tmp_path, watch_runs):
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "done")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    clock = iter([0, 10])
    monkeypatch.setattr(watch_runs, "clock", lambda: next(clock))
    listings = iter([["5", "7"], ["5", "7"]])
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))
    assert (watch_runs.main(["--max-wait", "1"]), capsys.readouterr().out) == (3, "timeout\n")

    listings = iter([["5"], ["5"], ["5"], []])
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))
    watches = []
    for _ in range(2):
        code = watch_runs.main([])
        watches.append((code, capsys.readouterr().out))

    assert watches == [(0, "exited 7 done\n"), (0, "exited 5 done\n")]


def test_main_remembers_at_its_start_the_runs_it_saw_live_when_it_reports_an_exit_so_the_next_watch_reports_their_exit_2995(
        monkeypatch, capsys, tmp_path, watch_runs):
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "done")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    clock = iter([0, 10])
    monkeypatch.setattr(watch_runs, "clock", lambda: next(clock))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    assert (watch_runs.main(["--max-wait", "1"]), capsys.readouterr().out) == (3, "timeout\n")
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["7"])
    assert (watch_runs.main([]), capsys.readouterr().out) == (0, "exited 5 done\n")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: [])
    after_exit = watch_runs.main([])

    assert (after_exit, capsys.readouterr().out) == (0, "exited 7 done\n")


def test_2635_main_reports_a_conductor_exit_when_the_newest_leaf_log_holds_blank_and_prose_lines_after_stream_json(
        monkeypatch, capsys, tmp_path, watch_runs, fake_processes):
    status = watch_runs.status
    tdd = tmp_path / ".tdd" / "wt" / "9" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "issue-9.md").write_text("# Plan for #9 — t\n")
    (tdd / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "9", "event": "launch"}) + "\n")
    (tdd / "conductor-9.log").write_text(
        json.dumps({"type": "system", "subtype": "init"}) + "\n"
        + json.dumps({"type": "result", "result": "done"}) + "\n")
    leaf_log = tdd / "develop-exhausted.log"
    leaf_log.write_text(
        json.dumps({"type": "system", "subtype": "init"}) + "\n"
        + json.dumps({"type": "assistant"}) + "\n"
        + "\n\nThe criterion does not hold yet\n\nSTATEMENT: prose\n")
    os.utime(leaf_log, (2_000_000_000, 2_000_000_000))
    starting = iter([["9"]])

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git": lambda line, **kw: (0, "b\n" if "symbolic-ref" in line else "", "")})
    monkeypatch.setattr(status, "issue_states", lambda: {})
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", lambda main_tree: next(starting, []))
    monkeypatch.setattr(watch_runs, "wait", lambda: None)

    try:
        code = watch_runs.main([])
    except ValueError as raised:
        code = "ValueError: %s" % raised

    assert (code, capsys.readouterr().out) == (0, "exited 9 stale\n")


def test_2635_main_reports_a_conductor_exit_when_the_newest_leaf_log_holds_only_a_partial_first_line(
        monkeypatch, capsys, tmp_path, watch_runs, fake_processes):
    status = watch_runs.status
    tdd = tmp_path / ".tdd" / "wt" / "9" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "issue-9.md").write_text("# Plan for #9 — t\n")
    (tdd / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "9", "event": "launch"}) + "\n")
    (tdd / "conductor-9.log").write_text(
        json.dumps({"type": "system", "subtype": "init"}) + "\n"
        + json.dumps({"type": "result", "result": "done"}) + "\n")
    leaf_log = tdd / "develop-exhausted.log"
    leaf_log.write_text('{"type": "syst')
    os.utime(leaf_log, (2_000_000_000, 2_000_000_000))
    starting = iter([["9"]])

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git": lambda line, **kw: (0, "b\n" if "symbolic-ref" in line else "", "")})
    monkeypatch.setattr(status, "issue_states", lambda: {})
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", lambda main_tree: next(starting, []))
    monkeypatch.setattr(watch_runs, "wait", lambda: None)

    try:
        code = watch_runs.main([])
    except ValueError as raised:
        code = "ValueError: %s" % raised

    assert (code, capsys.readouterr().out) == (0, "exited 9 stale\n")


def test_2635_main_reports_a_conductor_exit_when_the_conductor_log_holds_a_result_record_then_blank_and_prose_lines(
        monkeypatch, capsys, tmp_path, watch_runs, fake_processes):
    status = watch_runs.status
    tdd = tmp_path / ".tdd" / "wt" / "9" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "issue-9.md").write_text("# Plan for #9 — t\n")
    (tdd / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "9", "event": "launch"}) + "\n")
    (tdd / "conductor-9.log").write_text(
        json.dumps({"type": "system", "subtype": "init"}) + "\n"
        + json.dumps({"type": "result", "result": "done"}) + "\n"
        + "\n\nThe criterion does not hold yet\n\nSTATEMENT: prose\n")
    leaf_log = tdd / "develop-exhausted.log"
    leaf_log.write_text(json.dumps({"type": "system", "subtype": "init"}) + "\n")
    os.utime(leaf_log, (2_000_000_000, 2_000_000_000))
    starting = iter([["9"]])

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git": lambda line, **kw: (0, "b\n" if "symbolic-ref" in line else "", "")})
    monkeypatch.setattr(status, "issue_states", lambda: {})
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", lambda main_tree: next(starting, []))
    monkeypatch.setattr(watch_runs, "wait", lambda: None)

    try:
        code = watch_runs.main([])
    except ValueError as raised:
        code = "ValueError: %s" % raised

    assert (code, capsys.readouterr().out) == (0, "exited 9 stale\n")


def test_2635_main_reports_a_conductor_exit_when_the_conductor_log_holds_a_partial_first_line_before_its_result_record(
        monkeypatch, capsys, tmp_path, watch_runs, fake_processes):
    status = watch_runs.status
    tdd = tmp_path / ".tdd" / "wt" / "9" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "issue-9.md").write_text("# Plan for #9 — t\n")
    (tdd / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "9", "event": "launch"}) + "\n")
    (tdd / "conductor-9.log").write_text(
        '{"type": "syst\n' + json.dumps({"type": "result", "result": "done"}) + "\n")
    leaf_log = tdd / "develop-exhausted.log"
    leaf_log.write_text(json.dumps({"type": "system", "subtype": "init"}) + "\n")
    os.utime(leaf_log, (2_000_000_000, 2_000_000_000))
    starting = iter([["9"]])

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git": lambda line, **kw: (0, "b\n" if "symbolic-ref" in line else "", "")})
    monkeypatch.setattr(status, "issue_states", lambda: {})
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", lambda main_tree: next(starting, []))
    monkeypatch.setattr(watch_runs, "wait", lambda: None)

    try:
        code = watch_runs.main([])
    except ValueError as raised:
        code = "ValueError: %s" % raised

    assert (code, capsys.readouterr().out) == (0, "exited 9 stale\n")


def test_3186_main_reports_exited_for_a_conductor_first_seen_live_after_the_watch_started_and_gone_before_it_returns(
        monkeypatch, capsys, tmp_path, watch_runs):
    listings = iter([["5"], ["5", "7"]])
    ticks = iter([0, 1])
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, ["5"]))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: {"5": "running", "7": "bailed red tests-pass"}[issue])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks, 10))

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (0, "exited 7 bailed\n")


def test_3186_main_reports_at_its_start_a_conductor_first_seen_live_during_an_earlier_watch_that_timed_out_and_is_gone_by_the_next_watch(
        monkeypatch, capsys, tmp_path, watch_runs):
    listings = iter([["5"], ["5", "7"]])
    ticks = itertools.count(0, 10)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, ["5"]))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: {"5": "running", "7": "bailed red tests-pass"}[issue])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    first = watch_runs.main(["--max-wait", "5"])
    capsys.readouterr()
    second = watch_runs.main(["--max-wait", "5"])

    assert (first, second, capsys.readouterr().out) == (3, 0, "exited 7 bailed\n")


def test_main_reports_no_exited_line_for_a_run_whose_restart_pending_names_a_pid_that_answers_kill_0(
        monkeypatch, capsys, tmp_path, watch_runs):
    pending = tmp_path / ".tdd" / "wt" / "5" / ".tdd"
    pending.mkdir(parents=True)
    (pending / "restart-pending").write_text("%d\n" % os.getpid())
    listings = iter([["5"]])
    ticks = itertools.count(0, 10)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "stopped")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "25"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_main_reports_the_exited_line_for_a_run_whose_restart_pending_names_a_dead_pid(
        monkeypatch, capsys, tmp_path, watch_runs):
    pending = tmp_path / ".tdd" / "wt" / "5" / ".tdd"
    pending.mkdir(parents=True)
    (pending / "restart-pending").write_text("%d\n" % os.getpid())
    listings = iter([["5"]])
    ticks = itertools.count(0, 10)

    def kill(pid, sig):
        raise ProcessLookupError(pid)

    monkeypatch.setattr(watch_runs.os, "kill", kill)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "stopped")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "25"])

    out = capsys.readouterr().out
    assert (code, out.startswith("exited 5 ")) == (0, True), out

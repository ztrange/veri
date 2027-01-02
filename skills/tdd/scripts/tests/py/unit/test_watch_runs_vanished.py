"""In-process cases for veri/watch_runs.py: a run that leaves the live listing, kept watching or reported vanished."""
import importlib
import itertools

import pytest
from watch_runs_support import make_real_conductor_processes


@pytest.fixture
def watch_runs():
    return importlib.import_module("veri.watch_runs")


@pytest.fixture(autouse=True)
def real_conductor_processes(monkeypatch, watch_runs):
    return make_real_conductor_processes(monkeypatch, watch_runs)


def test_2588_main_keeps_watching_a_run_whose_conductor_pid_answers_kill_0_though_it_is_absent_from_the_live_listing(
        monkeypatch, capsys, tmp_path, watch_runs):
    import os
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("%d\n" % os.getpid())
    listings = iter([["5"]])
    ticks = iter([0, 1])
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks) * 10)

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2588_main_still_reports_vanished_when_the_conductor_pid_file_holds_no_pid_that_answers_kill_0(
        monkeypatch, capsys, tmp_path, watch_runs):
    import os
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("4194999\n")
    listings = iter([["5"]])
    ticks = itertools.count(0, 1000)

    def no_such_process(pid, sig):
        raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", no_such_process)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "1000000000"])

    assert (code, capsys.readouterr().out) == (2, "vanished 5\n")


def test_2740_main_reports_vanished_and_returns_2_for_a_run_with_no_state_whose_conductor_pid_file_answers_nothing(
        monkeypatch, capsys, tmp_path, watch_runs):
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("")
    listings = iter([["5"]])
    ticks = itertools.count(0, 1000)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "1000000000"])

    assert (code, capsys.readouterr().out) == (2, "vanished 5\n")


def _starting_run(monkeypatch, tmp_path, watch_runs, pid_text, lstart, clock=None):
    import os
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text(pid_text % os.getpid())
    listings = iter([["5"]])
    ticks = iter([0, 1])
    monkeypatch.setattr(watch_runs.pid_file, "ps_field", lambda field, pid: lstart)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", clock or (lambda: next(ticks) * 10))


def test_2588_main_reports_vanished_when_the_pid_answers_kill_0_but_its_start_time_differs_from_conductor_pid_line_2(
        monkeypatch, capsys, tmp_path, watch_runs):
    ticks = itertools.count(0, 1000)
    _starting_run(monkeypatch, tmp_path, watch_runs, "%d\nTue Oct 27 13:45:10 2026\n", "Wed Oct 28 09:00:00 2026",
                  clock=lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "1000000000"])

    assert (code, capsys.readouterr().out) == (2, "vanished 5\n")


def test_2588_main_keeps_watching_when_the_pid_start_time_matches_conductor_pid_line_2(
        monkeypatch, capsys, tmp_path, watch_runs):
    _starting_run(monkeypatch, tmp_path, watch_runs, "%d\nTue Oct 27 13:45:10 2026\n", "Tue Oct 27 13:45:10 2026")

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2588_main_keeps_watching_when_conductor_pid_has_no_line_2_yet_whatever_start_time_the_pid_has(
        monkeypatch, capsys, tmp_path, watch_runs):
    _starting_run(monkeypatch, tmp_path, watch_runs, "%d\n", "Wed Oct 28 09:00:00 2026")

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2740_main_keeps_watching_a_run_in_setup_that_leaves_the_live_listing_for_a_poll_and_answers_again_with_no_state_and_no_pid(
        monkeypatch, capsys, tmp_path, watch_runs):
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    listings = iter([["5"], [], ["5"]])
    ticks = itertools.count(0, 1)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, ["5"]))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2740_main_does_not_report_vanished_for_a_run_that_leaves_the_live_listing_answers_again_and_leaves_again_each_absence_one_poll(
        monkeypatch, capsys, tmp_path, watch_runs):
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    listings = iter([["5"], [], ["5"], [], ["5"]])
    ticks = itertools.count(0, 1)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, ["5"]))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "8"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2768_main_reports_vanished_and_returns_2_for_a_started_run_whose_worktree_is_absent_and_whose_conductor_process_is_not_alive(
        monkeypatch, capsys, tmp_path, watch_runs):
    listings = iter([[("5", "running")]])
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "_runs", lambda: [{"issue": i, "state": s} for i, s in next(listings, [])])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", itertools.count(0, 1000).__next__)

    code = watch_runs.main(["--max-wait", "1000000000"])

    assert (code, capsys.readouterr().out) == (2, "vanished 5\n")


def test_2768_main_keeps_watching_a_started_run_whose_worktree_is_absent_for_several_polls_while_its_run_conductor_process_is_alive(
        monkeypatch, capsys, tmp_path, watch_runs, real_conductor_processes, fake_processes):
    listings = iter([[("5", "running")]])
    ticks = itertools.count(0, 1)

    fake_processes.answers({"lsof": (0, f"p4242\nn{tmp_path}/.tdd/wt/5\n", "")}, default=(0, "4242 /usr/bin/python3 /repo/veri/run_conductor.py 5\n", ""))
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", real_conductor_processes)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "_runs", lambda: [{"issue": i, "state": s} for i, s in next(listings, [])])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "6"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2832_main_reports_vanished_for_a_started_run_whose_only_run_conductor_process_works_in_a_sibling_path_that_merely_starts_with_the_main_working_tree_path(
        monkeypatch, capsys, tmp_path, watch_runs, real_conductor_processes, fake_processes):
    listings = iter([[("5", "running")]])
    ticks = itertools.count(0, 1)

    fake_processes.answers({"lsof": (0, f"p4242\nn{tmp_path}-other/.tdd/wt/5\n", "")}, default=(0, "4242 /usr/bin/python3 /repo/veri/run_conductor.py 5\n", ""))
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", real_conductor_processes)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "_runs", lambda: [{"issue": i, "state": s} for i, s in next(listings, [])])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "6"])

    assert (code, capsys.readouterr().out) == (2, "vanished 5\n")


def test_2832_main_reports_vanished_for_a_started_run_whose_only_run_conductor_process_has_a_working_directory_lsof_cannot_read(
        monkeypatch, capsys, tmp_path, watch_runs, real_conductor_processes, fake_processes):
    listings = iter([[("5", "running")]])
    ticks = itertools.count(0, 1)

    fake_processes.answers({"lsof": (1, "", "")}, default=(0, "4242 /usr/bin/python3 /repo/veri/run_conductor.py 5\n", ""))
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", real_conductor_processes)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "_runs", lambda: [{"issue": i, "state": s} for i, s in next(listings, [])])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "6"])

    assert (code, capsys.readouterr().out) == (2, "vanished 5\n")


def test_2832_main_keeps_watching_a_started_run_whose_run_conductor_process_works_in_exactly_the_main_working_tree(
        monkeypatch, capsys, tmp_path, watch_runs, real_conductor_processes, fake_processes):
    listings = iter([[("5", "running")]])
    ticks = itertools.count(0, 1)

    fake_processes.answers({"lsof": (0, f"p4242\nn{tmp_path}\n", "")}, default=(0, "4242 /usr/bin/python3 /repo/veri/run_conductor.py 5\n", ""))
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", real_conductor_processes)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "_runs", lambda: [{"issue": i, "state": s} for i, s in next(listings, [])])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "6"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_3247_main_prints_no_exited_line_for_a_run_with_a_state_whose_two_line_conductor_pid_answers_kill_0(
        monkeypatch, capsys, tmp_path, watch_runs):
    _starting_run(monkeypatch, tmp_path, watch_runs, "%d\nTue Oct 27 13:45:10 2026\n", "Tue Oct 27 13:45:10 2026")
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "running")
    ticks = itertools.count(0, 10)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    code = watch_runs.main(["--max-wait", "25"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_3247_main_never_prints_an_exited_line_whose_state_is_running_for_a_run_that_left_the_live_listing(
        monkeypatch, capsys, tmp_path, watch_runs):
    listings = iter([["5"]])
    ticks = itertools.count(0, 10)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, []))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "running")
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks))

    watch_runs.main(["--max-wait", "25"])

    out = capsys.readouterr().out
    assert [line for line in out.splitlines() if line.startswith("exited ") and line.endswith(" running")] == []


def test_3448_live_conductors_names_no_run_for_a_process_that_only_mentions_run_conductor_py_with_the_issue_number(
        monkeypatch, tmp_path, watch_runs, fake_processes):
    (tmp_path / ".tdd" / "wt" / "103" / ".tdd").mkdir(parents=True)

    fake_processes.answers({"lsof": (0, f"p500\nn{tmp_path}/.tdd/wt/103\n", "")}, default=(0, "  500 claude -p review run_conductor.py 103 now\n", ""))
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs.status, "json_document", lambda **_: (0, '{"runs": []}'))
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", watch_runs.pid_file.starting_runs.real)

    assert watch_runs.live_conductors() == []

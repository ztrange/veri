"""In-process cases for veri/watch_runs.py, the module watch-runs.sh is a shim over."""
import importlib
import itertools
import json
import os

import pytest
from veri import paths


@pytest.fixture
def watch_runs():
    return importlib.import_module("veri.watch_runs")


@pytest.fixture(autouse=True)
def real_conductor_processes(monkeypatch, watch_runs):
    """No case reads this machine's process table: a live run_conductor.py of the same issue
    number, from any repository, would keep a run alive forever (#2832). A case that drives
    the real parser over a stubbed ps takes the function back from this fixture."""
    real = watch_runs.pid_file.conductor_processes
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", lambda: [])
    real_starting = watch_runs.pid_file.starting_runs

    def no_starting_runs(main_tree):
        return []

    no_starting_runs.real = real_starting
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", no_starting_runs)
    return real


@pytest.fixture
def fake_time(monkeypatch, watch_runs):
    """Installs a fake `time` over watch_runs and returns its clock and the function moving it."""
    def install(epoch=1_000_000, sleep_advances=False):
        now = [0]

        def advance(seconds):
            now[0] += seconds

        monkeypatch.setattr(watch_runs, "time", type("T", (), {
            "time": staticmethod(lambda: epoch + now[0]), "monotonic": staticmethod(lambda: float(now[0])),
            "sleep": staticmethod(advance if sleep_advances else lambda s: None)}))
        return now, advance

    return install


def test_main_prints_exited_with_the_first_word_of_the_state_when_a_conductor_live_at_start_exits(
        monkeypatch, capsys, watch_runs):
    listings = iter([["5", "7"], ["5", "7"], ["7"]])
    waits = []
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: {"5": "bailed red tests-pass", "7": "running"}[issue])
    monkeypatch.setattr(watch_runs, "wait", lambda: waits.append(1))

    code = watch_runs.main([])

    assert (code, capsys.readouterr().out) == (0, "exited 5 bailed\n")
    assert len(waits) == 2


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


def test_main_with_target_prints_slot_free_with_the_first_solvable_issue_when_fewer_than_target_are_live(
        monkeypatch, capsys, watch_runs):
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 3:
            raise RuntimeError("never printed slot-free")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", lambda: ["12", "15"], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out) == (0, "slot-free 1/2 next 12\n")


def test_main_with_max_wait_prints_timeout_and_returns_3_when_nothing_actionable_happens_within_the_wait(
        monkeypatch, capsys, watch_runs):
    now = [100.0]
    waits = []

    def wait():
        waits.append(1)
        now[0] += 4
        if len(waits) > 10:
            raise RuntimeError("never printed timeout")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    code = watch_runs.main(["--max-wait", "10"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_main_prints_nothing_across_polls_in_which_no_conductor_exits_and_no_slot_frees(
        monkeypatch, capsys, watch_runs):
    listings = iter([["5", "7"]] * 5 + [["7"]])
    printed_during_waits = []

    def wait():
        printed_during_waits.append(capsys.readouterr().out)

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "done")
    monkeypatch.setattr(watch_runs, "wait", wait)

    code = watch_runs.main([])

    assert (code, printed_during_waits, capsys.readouterr().out) == (0, [""] * 5, "exited 5 done\n")


def test_main_returns_2_with_a_usage_line_before_any_listing_when_target_or_max_wait_is_not_a_whole_number_of_at_least_1(
        monkeypatch, capsys, watch_runs):
    listings = []

    def live_conductors():
        listings.append(1)
        raise RuntimeError("listed before validating the arguments")

    monkeypatch.setattr(watch_runs, "live_conductors", live_conductors)
    monkeypatch.setattr(watch_runs, "wait", lambda: listings.append("wait"))

    outcomes = []
    for argv in (["--target", "0"], ["--target", "-1"], ["--max-wait", "abc"], ["--max-wait", ""], ["--target"]):
        code = watch_runs.main(argv)
        captured = capsys.readouterr()
        outcomes.append((argv, code, captured.out, captured.err.lower().startswith("usage")))

    assert outcomes == [(argv, 2, "", True) for argv, *_ in outcomes]
    assert listings == []


@pytest.mark.parametrize("argv", [
    pytest.param(["--max-wiat", "3"], id="unknown-flag"),
    pytest.param(["--target", "2", "junk"], id="trailing-junk"),
    pytest.param(["--target", "2", "--target", "3"], id="repeated-flag"),
    pytest.param(["--target", "2", "--max-wait"], id="second-flag-missing-its-value"),
])
def test_main_exits_2_with_the_usage_line_before_any_listing_on_an_argument_list_outside_the_accepted_shapes_1930(
        monkeypatch, capsys, watch_runs, argv):
    listings = []

    def wait():
        raise RuntimeError("polled")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: listings.append(1) or [])
    monkeypatch.setattr(watch_runs, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    try:
        code = watch_runs.main(argv)
    except RuntimeError:
        code = "polled"

    assert (code, capsys.readouterr().err.startswith("usage: watch-runs.sh"), listings) == (2, True, [])


@pytest.mark.parametrize("argv", [
    pytest.param(["--target", "5", "--max-wait", "3"], id="target-first"),
    pytest.param(["--max-wait", "3", "--target", "5"], id="max-wait-first"),
])
def test_main_with_target_and_max_wait_in_either_order_prints_timeout_and_returns_3_when_the_wait_elapses_before_a_slot_frees_1930(
        monkeypatch, capsys, watch_runs, argv):
    now = [100.0]
    waits = []

    def wait():
        waits.append(1)
        now[0] += 1
        if len(waits) > 10:
            raise RuntimeError("never printed timeout")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    code = watch_runs.main(argv)

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


@pytest.mark.parametrize("argv", [
    pytest.param(["--target", "2", "--max-wait", "30"], id="target-first"),
    pytest.param(["--max-wait", "30", "--target", "2"], id="max-wait-first"),
])
def test_main_with_target_and_max_wait_in_either_order_prints_slot_free_and_returns_0_when_a_slot_frees_before_the_wait_elapses_1930(
        monkeypatch, capsys, watch_runs, argv):
    now = [100.0]
    waits = []

    def wait():
        waits.append(1)
        now[0] += 1
        if len(waits) > 10:
            raise RuntimeError("never printed slot-free")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", lambda: ["12", "15"], raising=False)
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    code = watch_runs.main(argv)

    assert (code, capsys.readouterr().out) == (0, "slot-free 1/2 next 12\n")


def test_main_with_target_exits_2_and_passes_on_stderr_when_solvable_issues_exits_non_zero_1930(
        monkeypatch, capsys, watch_runs):
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 3:
            raise RuntimeError("waited on after the queue read failed")

    def solvable():
        raise watch_runs.QueueUnreadable("gh: not logged in\n")

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "wait", wait)

    try:
        code = watch_runs.main(["--target", "2"])
    except RuntimeError:
        code = "waited on"

    captured = capsys.readouterr()
    assert (code, captured.out, "gh: not logged in" in captured.err) == (2, "", True)


def test_main_keeps_watching_a_conductor_live_at_start_that_vanished_from_the_run_listing_while_its_conductor_pid_answers_kill_0_1930(
        monkeypatch, capsys, tmp_path, watch_runs):
    import os
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("%d\n" % os.getpid())
    listings = iter([["5", "7"]])
    ticks = iter([0, 1])
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings, ["7"]))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "")
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", lambda: [])
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks, 10))

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_main_with_no_flags_and_no_live_conductor_at_start_prints_nothing_to_watch_and_returns_3_without_blocking_1930(
        monkeypatch, capsys, watch_runs):
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 3:
            raise RuntimeError("blocked with nothing to watch")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: [])
    monkeypatch.setattr(watch_runs, "wait", wait)

    try:
        code = watch_runs.main([])
    except RuntimeError:
        code = "blocked"

    out = capsys.readouterr().out
    assert (code, "nothing to watch" in out) == (3, True)


def test_main_keeps_watching_when_a_conductor_live_at_start_drops_out_of_the_run_listing_while_its_conductor_pid_answers_kill_0_1930(
        monkeypatch, capsys, tmp_path, watch_runs):
    import os
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("%d\n" % os.getpid())
    both = {"runs": [{"issue": 5, "state": "running"}, {"issue": 7, "state": "running"}]}
    only_7 = {"runs": [{"issue": 7, "state": "running"}]}
    documents = iter([both])
    ticks = iter([0])
    waits = []

    def wait():
        waits.append(1)
        if len(waits) > 3:
            raise RuntimeError("never timed out")

    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs.status, "json_document",
                        lambda scope=None, read_states=True: (0, json.dumps(next(documents, only_7))))
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks, 10))

    code = watch_runs.main(["--max-wait", "5"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2545_main_keeps_watching_when_a_run_not_live_at_start_has_its_worktree_removed_mid_read(
        monkeypatch, capsys, tmp_path, watch_runs, fake_processes):
    status = watch_runs.status
    run = tmp_path / ".tdd" / "wt" / "9"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-9.md").write_text("# Plan for #9 — t\n")
    (run / ".tdd" / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "9", "event": "launch"}) + "\n")
    real_read_events = status.read_events
    polls = []

    def read_after_removal(path, *args, **kwargs):
        if polls:
            (run / ".tdd" / "events.jsonl").unlink(missing_ok=True)
        return real_read_events(path, *args, **kwargs)

    ticks = iter([0, 1])
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git": lambda line, **kw: (0, "b\n" if "symbolic-ref" in line else "", "")})
    monkeypatch.setattr(status, "issue_states", lambda: {})
    monkeypatch.setattr(status, "read_events", read_after_removal)
    monkeypatch.setattr(watch_runs, "wait", lambda: polls.append(1))
    monkeypatch.setattr(watch_runs, "clock", lambda: next(ticks) * 10)

    try:
        code = watch_runs.main(["--max-wait", "5"])
    except FileNotFoundError:
        code = "FileNotFoundError"

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


def test_2547_main_reports_a_conductor_exit_without_reading_any_issue_state_from_github(
        monkeypatch, capsys, tmp_path, watch_runs, fake_processes):
    status = watch_runs.status
    run = tmp_path / ".tdd" / "wt" / "9"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-9.md").write_text("# Plan for #9 — t\n")
    (run / ".tdd" / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "9", "event": "launch"}) + "\n")
    github_reads = []
    starting = iter([["9"]])

    def issue_states():
        github_reads.append(1)
        return {}

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git": lambda line, **kw: (0, "b\n" if "symbolic-ref" in line else "", "")})
    monkeypatch.setattr(status, "issue_states", issue_states)
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", lambda main_tree: next(starting, []))
    monkeypatch.setattr(watch_runs, "wait", lambda: None)

    code = watch_runs.main([])

    out = capsys.readouterr().out
    assert (code, out.startswith("exited 9 "), github_reads) == (0, True, [])


def test_2547_main_with_max_wait_shorter_than_one_poll_returns_timeout_within_a_second_of_it(
        monkeypatch, capsys, watch_runs):
    now = [100.0]
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds
        if len(slept) > 10:
            raise RuntimeError("never printed timeout")

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0])
    monkeypatch.setattr(watch_runs.time, "sleep", sleep)

    code = watch_runs.main(["--max-wait", "1"])

    assert (code, capsys.readouterr().out, now[0] - 100.0 < 2) == (3, "timeout\n", True)


def test_4816_main_pauses_between_polls_the_seconds_VERI_WATCH_POLL_sets(monkeypatch, capsys, watch_runs):
    slept = []
    listings = iter([["5"], ["5"], []])
    monkeypatch.setenv("VERI_WATCH_POLL", "0.05")
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: next(listings))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "done")
    monkeypatch.setattr(watch_runs.time, "sleep", slept.append)

    code = watch_runs.main([])

    assert (code, capsys.readouterr().out, slept) == (0, "exited 5 done\n", [0.05, 0.05])


def test_wait_called_before_any_watch_pauses_the_seconds_VERI_WATCH_POLL_sets(monkeypatch, watch_runs):
    slept = []
    monkeypatch.setenv("VERI_WATCH_POLL", "0.05")
    spec = importlib.util.spec_from_file_location("unwatched_watch_runs", watch_runs.__file__)
    unwatched = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(unwatched)
    monkeypatch.setattr(unwatched.time, "sleep", slept.append)

    unwatched.wait()

    assert slept == [0.05]


def test_2597_main_with_no_run_directory_and_no_arguments_prints_nothing_to_watch_and_returns_3_not_2(
        monkeypatch, capsys, tmp_path, watch_runs):
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "wait", lambda: pytest.fail("blocked with nothing to watch"))

    code = watch_runs.main([])

    assert (code, capsys.readouterr().out) == (3, "nothing to watch\n")


def test_2597_main_with_max_wait_and_no_run_directory_prints_timeout_and_returns_3_not_2(
        monkeypatch, capsys, tmp_path, watch_runs):
    now = [100.0]
    waits = []

    def wait():
        waits.append(1)
        now[0] += 4
        if len(waits) > 10:
            raise RuntimeError("never printed timeout")

    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0])
    monkeypatch.setattr(watch_runs, "wait", wait)

    code = watch_runs.main(["--max-wait", "10"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")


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


def test_main_with_target_waits_for_the_rate_limit_reset_without_a_gh_call_then_resumes_reading_the_queue_2958(
        monkeypatch, capsys, watch_runs, fake_processes, fake_time):
    epoch = 1_000_000
    reset = epoch + 32
    now, _ = fake_time(epoch)
    reads = []
    gh_calls = []
    ticks = []

    def gh(line, **kwargs):
        argv = fake.argvs[-1]
        gh_calls.append((now[0], list(argv)))
        body = str(reset) if "--jq" in argv else json.dumps(
            {"resources": {"core": {"remaining": 0, "reset": reset}}})
        return 0, body + "\n", ""

    def solvable():
        reads.append(now[0])
        if epoch + now[0] < reset:
            raise watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")
        return ["12"]

    fake = fake_processes.answers({"gh ": gh})

    def wait():
        now[0] += 2
        if now[0] > 200:
            raise RuntimeError("never printed slot-free")

    def live():
        ticks.append(now[0])
        return ["5"]

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", live)

    code = watch_runs.main(["--target", "2"])

    after_refusal = [t for t in reads[1:]] + [t for t, argv in gh_calls if "rate_limit" not in argv]
    assert (code, capsys.readouterr().out) == (0, "slot-free 1/2 next 12\n")
    assert all(epoch + t >= reset for t in after_refusal) and len(reads) == 2
    assert [b - a for a, b in zip(ticks[1:], ticks[2:], strict=False)] == [2] * (len(ticks) - 2)


def test_main_with_target_waits_for_the_rate_limit_reset_after_an_http_429_refusal_as_after_a_403_2958(
        monkeypatch, capsys, watch_runs, fake_processes, fake_time):
    epoch = 1_000_000
    reset = epoch + 32
    now, _ = fake_time(epoch)
    reads = []

    def solvable():
        reads.append(now[0])
        if epoch + now[0] < reset:
            raise watch_runs.QueueUnreadable("gh: Too many requests: API rate limit exceeded (HTTP 429)\n")
        return ["12"]

    fake_processes.answers({"gh ": (0, str(reset) + "\n", "")})

    def wait():
        now[0] += 2
        if now[0] > 200:
            raise RuntimeError("never printed slot-free")

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out) == (0, "slot-free 1/2 next 12\n")
    assert len(reads) == 2 and epoch + reads[1] >= reset


def test_main_with_target_exits_2_naming_the_rate_limit_and_the_missing_reset_when_no_reset_time_can_be_obtained_2958(
        monkeypatch, capsys, watch_runs, fake_processes):
    def solvable():
        raise watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")

    fake_processes.answers({"gh ": (1, "", "gh: unreachable\n")})
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])

    code = watch_runs.main(["--target", "2"])

    out, err = capsys.readouterr()
    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1 and "rate limit" in err.lower() and "reset" in err.lower()
    assert "HTTP 403" not in err and "user ID" not in err


def test_main_with_target_and_max_wait_exits_2_at_once_naming_the_rate_limit_and_reset_when_the_reset_lies_beyond_the_deadline_2958(
        monkeypatch, capsys, watch_runs, fake_processes, fake_time):
    epoch = 1_000_000
    reset = epoch + 300
    now, _ = fake_time(epoch)

    fake_processes.answers({"gh ": (0, str(reset) + "\n", "")})

    def solvable():
        raise watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")

    def wait():
        now[0] += 2
        if now[0] > 200:
            raise RuntimeError("never exited")

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])

    code = watch_runs.main(["--target", "2", "--max-wait", "10"])

    out, err = capsys.readouterr()
    assert (code, out, now[0]) == (2, "", 2)
    assert len(err.splitlines()) == 1 and "rate limit" in err.lower() and str(reset) in err
    assert "HTTP 403" not in err and "user ID" not in err


def test_main_with_target_below_it_and_nothing_solvable_reads_the_queue_at_most_once_a_minute_while_checking_processes_every_2_seconds_2958(
        monkeypatch, capsys, watch_runs, fake_time):
    now, _ = fake_time()
    reads = []
    checks = []

    def wait():
        now[0] += 2

    def live():
        checks.append(now[0])
        return ["5"]

    def solvable():
        reads.append(now[0])
        return []

    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", live)
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2", "--max-wait", "600"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")
    assert [b - a for a, b in zip(checks[1:], checks[2:], strict=False)] == [2] * (len(checks) - 2) and len(checks) > 290
    assert all(b - a >= 60 for a, b in zip(reads, reads[1:], strict=False)) and len(reads) <= 11


def test_main_with_target_reads_the_queue_at_most_once_per_the_interval_VERI_WATCH_QUEUE_INTERVAL_sets_2958(
        monkeypatch, capsys, watch_runs, fake_time):
    monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", "120")
    now, _ = fake_time()
    reads = []

    def wait():
        now[0] += 2

    def solvable():
        reads.append(now[0])
        return []

    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2", "--max-wait", "600"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")
    assert all(b - a >= 120 for a, b in zip(reads, reads[1:], strict=False)) and len(reads) <= 6


def test_main_exits_2_naming_VERI_WATCH_QUEUE_INTERVAL_before_any_listing_or_queue_read_when_it_is_not_a_whole_number_of_at_least_1_2958(
        monkeypatch, capsys, watch_runs):
    calls = []
    now = [0.0]

    def wait():
        calls.append("wait")
        now[0] += 4

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: calls.append("live") or [])
    monkeypatch.setattr(watch_runs, "solvable_issues", lambda: calls.append("read") or [])
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    outcomes = []
    for value in ("0", "-1", "abc", "", "1.5", "60s"):
        monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", value)
        calls.clear()
        now[0] = 0.0
        try:
            code = watch_runs.main(["--target", "2", "--max-wait", "10"])
        except ValueError:
            code = "raised"
        captured = capsys.readouterr()
        outcomes.append((value, code, captured.out, "VERI_WATCH_QUEUE_INTERVAL" in captured.err, calls[:]))

    assert outcomes == [(value, 2, "", True, []) for value, *_ in outcomes]


def test_main_with_target_waits_the_interval_before_the_next_queue_read_when_the_reported_reset_is_already_past_2958(
        monkeypatch, capsys, watch_runs, fake_time):
    epoch = 1_000_000
    now, _ = fake_time(epoch)
    reads = []

    def wait():
        now[0] += 2
        if now[0] > 300:
            raise StopIteration

    def solvable():
        reads.append(now[0])
        raise watch_runs.QueueUnreadable("gh: API rate limit exceeded (HTTP 403)\n")

    monkeypatch.setattr(watch_runs.github, "rate_limit_reset", lambda run: epoch - 100)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    with pytest.raises(StopIteration):
        watch_runs.main(["--target", "2", "--max-wait", "100000"])

    assert len(reads) >= 2 and all(b - a >= 60 for a, b in zip(reads, reads[1:], strict=False))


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


def test_5448_main_with_target_reads_the_queue_again_after_a_bounded_pause_when_one_read_fails_transiently(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def wait():
        advance(2)
        if now[0] > 600:
            raise RuntimeError("never printed slot-free")

    def solvable():
        reads.append(now[0])
        if len(reads) == 1:
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        return ["12"]

    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 2)
    assert 0 < reads[1] - reads[0] <= 300


def test_5448_main_with_target_exits_2_with_the_failure_line_when_the_queue_read_keeps_failing_transiently(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    line = "read tcp: read: connection reset by peer\n"

    def solvable():
        if now[0] < 3600:
            raise watch_runs.QueueUnreadable(line)
        return ["12"]

    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (2, "", line)


def test_5448_main_with_target_exits_2_once_a_transient_failure_outlasts_VERI_DISPATCH_TRANSIENT_BOUND(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    line = "read tcp: read: connection reset by peer\n"

    def solvable():
        if now[0] < 200:
            raise watch_runs.QueueUnreadable(line)
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (2, "", line)


def test_5448_main_with_target_does_not_count_a_rate_limit_pause_toward_the_transient_bound(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def wait():
        advance(2)
        if now[0] > 600:
            raise RuntimeError("never printed slot-free")

    def solvable():
        reads.append(now[0])
        if len(reads) == 1:
            raise watch_runs.QueueUnreadable("gh: API rate limit exceeded (HTTP 403)\n")
        if len(reads) == 2:
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs.github, "rate_limit_reset", lambda run: 1_000_100)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 3)
    assert reads[1] - reads[0] > 30
    assert 0 < reads[2] - reads[1] <= 300


def test_5448_main_with_target_keeps_watching_on_a_transient_failure_after_a_rate_limit_pause_that_follows_one(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def wait():
        advance(2)
        if now[0] > 600:
            raise RuntimeError("never printed slot-free")

    def solvable():
        reads.append(now[0])
        if len(reads) in (1, 3):
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        if len(reads) == 2:
            raise watch_runs.QueueUnreadable("gh: API rate limit exceeded (HTTP 403)\n")
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs.github, "rate_limit_reset", lambda run: 1_000_100)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 4)
    assert reads[2] - reads[1] > 30


def test_5448_main_with_target_restarts_the_transient_bound_after_a_successful_queue_read(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def solvable():
        reads.append(now[0])
        if len(reads) == 11:
            return []
        if len(reads) == 22:
            return ["12"]
        raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", "1")
    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 22)
    assert reads[9] - reads[0] < 30 and reads[20] - reads[11] < 30 < reads[20] - reads[0]


def test_5448_main_with_target_exits_2_at_once_without_a_second_queue_read_when_the_read_is_refused(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []
    line = "gh: HTTP 404: Not Found (https://api.github.com/repos/o/r/pulls)\n"

    def solvable():
        reads.append(now[0])
        if len(reads) == 1:
            raise watch_runs.QueueUnreadable(line)
        return ["12"]

    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err, len(reads)) == (2, "", line, 1)


def test_5448_main_with_target_reads_the_queue_again_after_a_transient_failure_that_follows_a_no_read_stretch_longer_than_the_bound(
        monkeypatch, capsys, tmp_path, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def live():
        return ["5", "6"] if 3 <= now[0] < 500 else ["5"]

    def solvable():
        reads.append(now[0])
        if len(reads) < 3:
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", "1")
    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", live)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "running")
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err, len(reads)) == (0, "slot-free 1/2 next 12\n", "", 3)
    assert reads[1] - reads[0] > 30


def test_solvable_issues_selects_in_this_process_starting_no_solvable_issues_sh_and_leaves_running_issues_out(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    def issue(number, *labels):
        return {"number": number, "title": "issue %d" % number, "state": "OPEN", "author_association": "OWNER",
                "labels": [{"name": name} for name in ("ready-for-agent",) + labels], "body": ""}

    (tmp_path / "issues.json").write_text(json.dumps([issue(5), issue(7), issue(9, "priority")]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    conductor = "4242 python3 %s/veri/run_conductor.py 7\n" % paths.scripts_of(watch_runs.__file__)
    shell_starts = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, conductor, "")
        if os.path.basename(args[0]) == "solvable-issues.sh":
            shell_starts.append(args[1:])
            return (0, "9\n5\n", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    numbers = watch_runs.solvable_issues()

    assert (numbers, shell_starts) == (["9", "5"], [])


def test_solvable_issues_raises_queue_unreadable_with_empty_text_when_nothing_is_solvable(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert str(raised.value) == ""


def test_solvable_issues_writes_nothing_to_stdout_or_stderr_when_it_answers_issues_and_skips_one_for_its_author(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    def issue(number, association):
        return {"number": number, "title": "issue %d" % number, "state": "OPEN", "author_association": association,
                "labels": [{"name": "ready-for-agent"}], "body": ""}

    (tmp_path / "issues.json").write_text(json.dumps([issue(5, "OWNER"), issue(7, "NONE")]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    numbers = watch_runs.solvable_issues()

    assert (numbers, capsys.readouterr()) == (["5"], ("", ""))


@pytest.mark.parametrize("name", ["VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"])
def test_solvable_issues_raises_queue_unreadable_naming_the_label_variable_that_is_set_but_empty(
        name, fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for other in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(other, raising=False)
    monkeypatch.setenv(name, "")

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert str(raised.value) == "solvable-issues: %s is set but empty: name a label or leave it unset\n" % name


def test_solvable_issues_raises_queue_unreadable_saying_why_the_stack_branch_is_refused(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("[]")
    (tmp_path / "CLAUDE.md").write_text("veri: stack branch: <name>\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert str(raised.value) == ("solvable-issues: %s: the line 'veri: stack branch: <name>' holds a placeholder,"
                                 " not a branch name\n" % (tmp_path / "CLAUDE.md"))


@pytest.mark.parametrize("words, kind", [
    ("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n", "rate-limit"),
    ("gh: Server Error (HTTP 502)\n", "transient"),
    ("gh: Not Found (HTTP 404)\n", "refused"),
])
def test_solvable_issues_raises_queue_unreadable_carrying_ghs_words_when_the_open_issues_read_is_refused(
        words, kind, capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if line.startswith("gh api repos/{owner}/{repo}/issues?state=open"):
            return (1, "", words)
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value), raised.value.kind, capsys.readouterr()) == (words, kind, ("", ""))


def test_solvable_issues_raises_queue_unreadable_carrying_ghs_words_when_the_open_pull_requests_read_is_refused(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    words = "gh: Server Error (HTTP 502)\n"

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/issues?state=open"):
            return (0, "HTTP/2.0 200 OK\n\n[]" if "-i" in args else "[]", "")
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/pulls?state=open"):
            return (1, "", words)
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value), capsys.readouterr()) == (words, ("", ""))


def test_solvable_issues_raises_queue_unreadable_carrying_ghs_words_when_the_merged_pull_requests_read_is_refused(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "CLAUDE.md").write_text("veri: stack branch: stack\n")
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    words = "gh: Server Error (HTTP 502)\n"

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if line.startswith("git check-ref-format --branch"):
            return (0, "stack\n", "")
        if line.startswith(("git symbolic-ref", "git ls-remote --symref")):
            return (0, "origin/trunk\n" if args[1] == "symbolic-ref" else "ref: refs/heads/trunk\tHEAD\n", "")
        if "--base" in args or "state=closed&base=stack" in args[-1]:
            return (1, "", words)
        if args[:2] == ["gh", "api"] and args[-1].startswith(("repos/{owner}/{repo}/issues?state=open",
                                                              "repos/{owner}/{repo}/pulls?state=open")):
            return (0, "HTTP/2.0 200 OK\n\n[]" if "-i" in args else "[]", "")
        if args[:3] == ["gh", "pr", "list"]:
            return (0, "[]", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value), capsys.readouterr()) == (words, ("", ""))


def test_solvable_issues_raises_queue_unreadable_when_the_open_issues_listing_is_not_json(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    page = "<html>Bad Gateway</html>\n"

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"] and args[-1].startswith(("repos/{owner}/{repo}/issues?state=open",
                                                              "repos/{owner}/{repo}/pulls?state=open")):
            return (0, "HTTP/2.0 200 OK\n\n" + page if "-i" in args else page, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value).startswith("solvable-issues.sh: JSONDecodeError: "), capsys.readouterr()) == (
        True, ("", ""))


def test_live_conductors_answers_a_running_runs_issue_and_makes_no_gh_call_with_veri_label_set(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("%d\n" % os.getpid())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_LABEL", "agent-ok")
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    gh_calls = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[0] == "gh":
            gh_calls.append(line)
            return (0, "[]", "")
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "git" and "symbolic-ref" in args:
            return (0, "tdd/5-slug\n", "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    live = watch_runs.live_conductors()

    assert (live, gh_calls) == (["5"], [])


def test_solvable_issues_second_read_of_an_unchanged_queue_sends_each_lists_tag_and_answers_the_same_over_304s_6315(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(watch_runs.github, "_TAGGED", {})
    issues = [{"number": number, "title": "issue %d" % number, "state": "open", "author_association": "OWNER",
               "labels": [{"name": "ready-for-agent"}], "body": ""} for number in (5, 7)]
    pulls = [{"number": 9, "state": "open", "draft": False, "body": "Closes #7",
              "head": {"ref": "other", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]
    lists = {"repos/{owner}/{repo}/issues?": ('W/"issues"', json.dumps(issues)),
             "repos/{owner}/{repo}/pulls?": ('W/"pulls"', json.dumps(pulls))}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"]:
            for prefix, (tag, body) in lists.items():
                if args[-1].startswith(prefix):
                    head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % tag
                    if "If-None-Match: " + tag in args:
                        reads.append((prefix, 304))
                        return (1, head % "304 Not Modified", "gh: HTTP 304\n")
                    reads.append((prefix, 200))
                    return (0, (head % "200 OK" if "-i" in args else "") + body, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = watch_runs.solvable_issues()
    second = watch_runs.solvable_issues()

    issues_list, pulls_list = lists
    assert (first, second, reads) == (
        ["5"], ["5"], [(issues_list, 200), (pulls_list, 200), (issues_list, 304), (pulls_list, 304)])


@pytest.mark.parametrize("change, before, after", [
    ("opened", ["5"], ["5", "6"]),
    ("closed", ["5", "6"], ["5"]),
    ("relabelled", ["5", "6"], ["6", "5"]),
])
def test_solvable_issues_second_read_sees_a_change_to_the_open_issues_over_a_200_beside_a_304_for_the_pulls_6315(
        change, before, after, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(watch_runs.github, "_TAGGED", {})

    def issue(number, *labels):
        return {"number": number, "title": "issue %d" % number, "state": "open", "author_association": "OWNER",
                "labels": [{"name": name} for name in ("ready-for-agent", *labels)], "body": ""}

    pulls = [{"number": 9, "state": "open", "draft": False, "body": "Closes #7",
              "head": {"ref": "other", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]
    all_three = [issue(5), issue(6), issue(7)]
    first_issues, second_issues = {
        "opened": ([issue(5), issue(7)], all_three),
        "closed": (all_three, [issue(5), issue(7)]),
        "relabelled": (all_three, [issue(5), issue(6, "priority"), issue(7)]),
    }[change]
    issues_list, pulls_list = "repos/{owner}/{repo}/issues?", "repos/{owner}/{repo}/pulls?"
    lists = {issues_list: ('W/"first"', json.dumps(first_issues)), pulls_list: ('W/"pulls"', json.dumps(pulls))}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"]:
            for prefix, (tag, body) in lists.items():
                if args[-1].startswith(prefix):
                    head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % tag
                    if "If-None-Match: " + tag in args:
                        reads.append((prefix, 304))
                        return (1, head % "304 Not Modified", "gh: HTTP 304\n")
                    reads.append((prefix, 200))
                    return (0, (head % "200 OK" if "-i" in args else "") + body, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = watch_runs.solvable_issues()
    lists[issues_list] = ('W/"second"', json.dumps(second_issues))
    second = watch_runs.solvable_issues()

    assert (first, second, reads) == (
        before, after, [(issues_list, 200), (pulls_list, 200), (issues_list, 200), (pulls_list, 304)])

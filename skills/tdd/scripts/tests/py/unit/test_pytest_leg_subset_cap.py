"""In-process cases for tests/leg/pytest_leg.py handed a worker cap."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import leg_env, make_started, marker_holds_the_clocks, measured, registered


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


@pytest.fixture
def started(fake_processes):
    return make_started(fake_processes)


def test_4311_a_case_waiting_for_a_core_under_the_fixtures_own_working_directory_appends_no_core_wait_event_to_the_real_trees_journal(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    from conftest import ROOT
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    clock = [1000.0]

    def a_distinct_wait_then_death(seconds):
        clock[0] += 4311
        blocker.unlink(missing_ok=True)

    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(pytest_leg.time, "sleep", a_distinct_wait_then_death)
    journal = ROOT / ".tdd" / "events.jsonl"

    def distinct_waits():
        return [line for line in (journal.read_text().splitlines() if journal.exists() else []) if '"event": "core-wait"' in line and '"seconds": "4311"' in line]

    before = distinct_waits()
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, distinct_waits()) == (0, before)


@pytest.mark.parametrize("held, workers", [(0, "4"), (14, "2")])
def test_4311_a_leg_handed_cap_4_with_no_worker_count_takes_min_4_and_the_free_cores_and_registers_that_count_while_pytest_runs(pytest_leg, run_cli, monkeypatch, tmp_path, started, held, workers):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    if held:
        registered(legs / str(os.getppid()), held)
    seen = []

    def spy(args):
        seen.append((args[args.index("-n") + 1] if "-n" in args else "1", (legs / str(os.getpid())).read_text().split("\n")[0], "--cap=4" in args))
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    code = run_cli(pytest_leg, ["--cap=4", "-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, seen[:1]) == (0, [(workers, workers, False)])


@pytest.mark.parametrize("cap", ["--cap=0", "--cap=", "--cap=four", "--cap=-1"])
def test_4311_a_cap_that_is_not_a_whole_number_of_at_least_1_exits_2_in_one_line_naming_it_before_pytest_runs(pytest_leg, run_cli, monkeypatch, cap):
    ran = []
    monkeypatch.setattr(pytest, "main", lambda args: ran.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, [cap, "-q", "some/dir"], env=leg_env())

    assert (code, ran, err.count("\n"), cap in err) == (2, [], 1, True)


def test_4311_a_cap_4_leg_finding_no_free_core_waits_with_one_stderr_line_the_wait_marker_and_one_core_wait_event_carrying_its_seconds(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    measured(16)
    import json

    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    tree = tmp_path / "tree"
    (tree / ".git").mkdir(parents=True)
    legs = tmp_path / "legs"
    legs.mkdir()
    holder = os.getppid()
    blocker = legs / str(holder)
    registered(blocker, 16)
    marker = tmp_path / "marker"
    clock = [1000.0]
    polls = []

    def five_seconds_a_poll_then_death_on_the_second(seconds):
        polls.append(marker_holds_the_clocks(marker))
        clock[0] += 5
        if len(polls) == 2:
            blocker.unlink()

    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(pytest_leg.time, "sleep", five_seconds_a_poll_then_death_on_the_second)
    argv = ["--cap=4", "--timeout=30", "-m", "not process and not tree_audit", "some/dir"]
    env = leg_env(VERI_PYTEST_LEGS=str(legs), PYTEST_LEG_LOCK_WAIT_MARKER=str(marker))
    code, _, err = run_cli(pytest_leg, argv, env=env, cwd=str(tree))
    journal = tree / ".tdd" / "events.jsonl"
    waits = [line.get("seconds") for line in map(json.loads, journal.read_text().splitlines() if journal.exists() else []) if line["event"] == "core-wait"]

    assert (code, [str(holder) in line for line in err.splitlines()], polls, marker.exists(), waits) == (0, [True], [True, True], False, ["10"])

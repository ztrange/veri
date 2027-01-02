"""In-process cases for tests/leg/pytest_leg.py waiting for a free core: the line, the marker and the event."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import (
    handed_workers,
    leg_env,
    make_started,
    marker_holds_the_clocks,
    measured,
    on_16_cores,
    polls,
    registered,
)


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


@pytest.fixture
def started(fake_processes):
    return make_started(fake_processes)


def test_4310_a_leg_with_no_worker_count_that_finds_the_registered_workers_at_the_cores_starts_pytest_only_after_a_registered_leg_is_gone(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    started_with_blocker = []

    def spy(args):
        started_with_blocker.append(blocker.exists())
        return pytest.ExitCode.OK

    def death_during_the_poll_sleep(seconds):
        blocker.unlink(missing_ok=True)

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(pytest_leg.time, "sleep", death_during_the_poll_sleep)
    env = leg_env(VERI_PYTEST_LEGS=str(legs))
    assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    assert started_with_blocker == [False, False]


def test_4310_a_leg_waiting_for_a_free_core_writes_one_stderr_line_however_many_polls_naming_the_cores_in_use_and_the_holding_pids(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    measured(16)
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    holder = os.getppid()
    blocker = legs / str(holder)
    registered(blocker, 16)
    polls = []

    def death_on_the_third_poll(seconds):
        polls.append(seconds)
        if len(polls) == 3:
            blocker.unlink()

    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", death_on_the_third_poll)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))

    assert (code, len(polls), [(str(holder) in line, "16" in line) for line in err.splitlines()]) == (0, 3, [(True, True)])


def test_4310_a_leg_waiting_for_a_free_core_holds_the_lock_wait_marker_so_lock_waiting_reports_it_and_the_marker_is_gone_once_pytest_starts(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    marker = tmp_path / "marker"
    waiting_while_polling = []
    marker_at_start = []

    def death_during_the_poll_sleep(seconds):
        waiting_while_polling.append(marker_holds_the_clocks(marker))
        blocker.unlink(missing_ok=True)

    def spy(args):
        marker_at_start.append(marker.exists())
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(pytest_leg.time, "sleep", death_during_the_poll_sleep)
    env = leg_env(VERI_PYTEST_LEGS=str(legs), PYTEST_LEG_LOCK_WAIT_MARKER=str(marker))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0]

    assert (code, waiting_while_polling, marker_at_start[:1], marker.exists()) == (0, [True], [False], False)


def test_4310_a_leg_whose_wait_ends_as_4_of_16_cores_free_hands_pytest_4_workers_and_registers_4_while_pytest_runs(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / "1", 12, "Thu Nov 12 05:00:00 2026")
    started({1: "Thu Nov 12 05:00:00 2026"})
    leaving = legs / str(os.getppid())
    registered(leaving, 4)
    started = []

    def spy(args):
        if not started:
            started.append((args[args.index("-n") + 1] if "-n" in args else "1", (legs / str(os.getpid())).read_text().split("\n")[0]))
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: leaving.unlink(missing_ok=True))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, started) == (0, [("4", "4")])


def test_4310_a_leg_that_waited_7_seconds_for_a_free_core_writes_one_core_wait_event_carrying_seconds_7(pytest_leg, run_cli, monkeypatch, tmp_path, started):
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
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    clock = [1000.0]

    def seven_seconds_then_death(seconds):
        clock[0] += 7
        blocker.unlink(missing_ok=True)

    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(pytest_leg.time, "sleep", seven_seconds_then_death)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)), cwd=str(tree))[0]
    journal = tree / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in journal.read_text().splitlines()] if journal.exists() else []

    assert (code, [line.get("seconds") for line in lines if line["event"] == "core-wait"]) == (0, ["7"])


def test_4310_a_leg_that_finds_a_core_free_starts_without_writing_a_core_wait_event(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    tree = tmp_path / "tree"
    (tree / ".git").mkdir(parents=True)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(os.getppid()), 14)
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)), cwd=str(tree))[0]
    journal = tree / ".tdd" / "events.jsonl"

    assert (code, "core-wait" in (journal.read_text() if journal.exists() else "")) == (0, False)


def test_4310_a_full_run_that_must_wait_for_a_free_core_already_holds_the_full_run_lock_when_its_wait_begins(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    monkeypatch.delenv("PYTEST_LEG_FULL_LOCK_HOLDER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    lock = tmp_path / "legs-full.lock"
    held_at_wait = []

    def poll(seconds):
        held_at_wait.append(lock.exists() and lock.read_text().startswith("pid %d\t" % os.getpid()))
        blocker.unlink(missing_ok=True)

    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", poll)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_TEST_LOCK="1"))[0]

    assert (code, held_at_wait) == (0, [True])


def test_4310_a_leg_with_veri_pytest_workers_set_reads_neither_the_core_count_nor_the_registry_beside_a_full_registry(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    reads = []

    def read(name, value):
        def reader(*args):
            reads.append(name)
            return value
        return reader

    monkeypatch.setattr(os, "cpu_count", read("cpu_count", 16))
    monkeypatch.setattr(os, "process_cpu_count", read("process_cpu_count", 16), raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", read("sched_getaffinity", set(range(16))), raising=False)
    # The leg reads the registry both through its own registered_legs and through leg_registry.registered_workers,
    # which looks registered_legs up in leg_registry, so the spy sits on both names.
    for module in (pytest_leg, importlib.import_module("leg_registry")):
        monkeypatch.setattr(module, "registered_legs", read("registered_legs", [(str(os.getppid()), 16)]))
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(os.getppid()), 16)
    handed = []
    monkeypatch.setattr(pytest, "main", lambda args: handed.append(args[args.index("-n") + 1] if "-n" in args else "1") or pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: reads.append("waited"))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_PYTEST_WORKERS="3"))[0]

    assert (code, reads, handed[:1]) == (0, [], ["3"])


def test_4310_a_core_wait_whose_marker_another_leg_removed_meanwhile_still_starts_pytest_and_exits_0(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    marker = tmp_path / "marker"
    waited, handed = [], []

    def the_other_leg_finishes():
        marker.unlink(missing_ok=True)
        blocker.unlink(missing_ok=True)

    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited, also=the_other_leg_finishes))
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), PYTEST_LEG_LOCK_WAIT_MARKER=str(marker)))

    assert (code, len(waited), handed[:1], "Error" in err) == (0, 1, ["16"], False)


def test_4310_a_core_wait_whose_marker_cannot_be_written_waits_unmarked_saying_so_once_and_exits_0(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 16)
    marker = tmp_path / "no-such-directory" / "marker"
    waited, handed = [], []

    def freed_on_the_second_poll():
        if len(waited) == 2:
            blocker.unlink()

    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited, also=freed_on_the_second_poll))
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), PYTEST_LEG_LOCK_WAIT_MARKER=str(marker)))
    unmarked = [line for line in err.splitlines() if line.startswith("cannot mark the core wait")]

    assert (code, len(waited), handed[:1], len(unmarked), str(marker) in "".join(unmarked)) == (0, 2, ["16"], 1, True)


def test_4310_a_leg_ended_by_term_while_it_waits_for_a_core_has_removed_its_wait_marker_by_the_time_it_exits(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    import signal

    import idle_watch
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(os.getppid()), 16)
    marker = tmp_path / "marker"
    marked_at_exit = []

    def exit(code):
        marked_at_exit.append(marker.exists())
        raise SystemExit(code)

    class Watch(idle_watch.Watch):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, exit=exit, **kwargs)

    def term(seconds):
        assert marker.exists()
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)

    monkeypatch.setattr(idle_watch, "Watch", Watch)
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", term)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), PYTEST_LEG_LOCK_WAIT_MARKER=str(marker)))[0]

    assert (code, marked_at_exit) == (128 + signal.SIGTERM, [False])

"""In-process cases for the worker count tests/leg/pytest_leg.py takes with none set: the legs registry and the core count."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import leg_env, make_started, registered, without_selection


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


@pytest.fixture
def started(fake_processes):
    return make_started(fake_processes)


def test_2100_with_no_worker_count_a_leg_starting_beside_registered_legs_takes_only_the_cores_they_leave_free_and_at_least_2_4419(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    import os

    calls = []

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    live = [os.getpid(), os.getppid()]
    for counts in ((14,), (8, 6)):
        legs = tmp_path / ("legs-%d" % len(counts))
        legs.mkdir()
        for pid, count in zip(live, counts, strict=False):
            registered(legs / str(pid), count)
        env = leg_env(VERI_PYTEST_LEGS=str(legs))
        assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    beside_one, _, beside_two, _ = [without_selection(c) for c in calls]
    assert beside_one == beside_two == ["-n", "2", "--dist", "worksteal", "-q", "some/dir"]


def test_2100_with_neither_worker_count_nor_legs_directory_set_legs_under_two_different_tmpdirs_share_one_registry_under_the_user_home_so_the_second_takes_2_beside_the_first_s_16(pytest_leg, run_cli, monkeypatch, tmp_path):
    import os
    import tempfile

    calls = []
    cores = [16]
    nested = []

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        if not nested:
            nested.append(True)
            cores[0] = 18
            monkeypatch.setenv("TMPDIR", str(tmp_path / "tmp-b"))
            monkeypatch.setattr(tempfile, "tempdir", None)
            assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(os, "cpu_count", lambda: cores[0])
    monkeypatch.setattr(os, "process_cpu_count", lambda: cores[0], raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(cores[0])), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    (tmp_path / "tmp-a").mkdir()
    (tmp_path / "tmp-b").mkdir()
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path / "tmp-a"))
    monkeypatch.setattr(tempfile, "tempdir", None)
    monkeypatch.delenv("VERI_PYTEST_LEGS")
    env = leg_env()
    assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    assert without_selection(calls[1])[:2] == ["-n", "2"]


def test_2100_a_registry_entry_whose_pid_is_alive_but_owned_by_another_user_still_holds_its_share_so_a_leg_beside_only_such_a_16_worker_entry_on_18_cores_takes_2(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    import os

    calls = []

    def spy(args):
        calls.append(without_selection(args))
        return pytest.ExitCode.OK

    foreign = 2**22 + 54321
    real_kill = os.kill

    def kill(pid, sig):
        if pid == foreign:
            raise PermissionError(pid)
        return real_kill(pid, sig)

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "cpu_count", lambda: 18)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 18, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(18)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(foreign), 16, "Tue Nov 17 06:00:00 2026")
    started({foreign: "Tue Nov 17 06:00:00 2026"})
    env = leg_env(VERI_PYTEST_LEGS=str(legs))
    assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    assert calls[0][:2] == ["-n", "2"]


def test_2100_two_legs_whose_registrations_interleave_at_the_read_together_register_at_most_16_workers_on_16_cores_the_second_getting_only_what_the_first_left(pytest_leg, monkeypatch, tmp_path, started):
    import os
    import threading

    legs = tmp_path / "legs"
    handed = {}
    reads = []
    cores = [16]

    def workers_of(args):
        return int(args[args.index("-n") + 1]) if "-n" in args else 1

    def spy(args):
        handed.setdefault(threading.current_thread().name, workers_of(args))
        if threading.current_thread() is threading.main_thread() and second.ident is not None:
            second.join(10)
        return pytest.ExitCode.OK

    real_read = pytest_leg.registered_workers
    second = threading.Thread(name="second", target=lambda: pytest_leg.main(["-q", "some/dir"]))
    real_getpid = os.getpid

    def interleaved_read(directory):
        total = real_read(directory)
        reads.append(total)
        if len(reads) == 1:
            cores[0] = 18
            second.start()
            second.join(0.3)
        return total

    import signal

    real_signal = signal.signal

    def main_thread_only(signum, handler):
        return real_signal(signum, handler) if threading.current_thread() is threading.main_thread() else None

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(signal, "signal", main_thread_only)
    monkeypatch.setattr(pytest_leg, "registered_workers", interleaved_read)
    monkeypatch.setattr(os, "getpid", lambda: os.getppid() if threading.current_thread().name == "second" else real_getpid())
    monkeypatch.setattr(os, "cpu_count", lambda: cores[0])
    monkeypatch.setattr(os, "process_cpu_count", lambda: cores[0], raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(cores[0])), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    for name, value in leg_env(VERI_PYTEST_LEGS=str(legs)).items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("VERI_PYTEST_WORKERS", raising=False)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    try:
        assert pytest_leg.main(["-q", "some/dir"]) == 0
    finally:
        if second.ident is not None:
            second.join(10)
    assert (handed.get("MainThread"), handed.get("second")) == (16, 2)


def test_2100_with_no_worker_count_a_leg_registers_its_worker_count_in_the_legs_registry_while_pytest_runs_and_removes_it_after_whatever_the_status(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    import os

    legs = tmp_path / "legs"
    during, handed = [], []
    statuses = iter([pytest.ExitCode.TESTS_FAILED, pytest.ExitCode.TESTS_FAILED, pytest.ExitCode.OK, pytest.ExitCode.OK])

    def spy(args):
        during.append(sorted(p.read_text().split("\n")[0] for p in legs.iterdir()) if legs.is_dir() else None)
        handed.append(without_selection(args))
        return next(statuses)

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(os, "cpu_count", lambda: 6)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 6, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(6)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    env = leg_env(VERI_PYTEST_LEGS=str(legs))
    codes, after = [], []
    for _ in range(2):
        codes.append(run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0])
        after.append(sorted(p.name for p in legs.iterdir()) if legs.is_dir() else [])
    assert (codes, during, after) == ([1, 0], [["6"]] * 4, [[], []])
    assert handed[0][:2] == handed[2][:2] == ["-n", "6"] or "-n6" in handed[0] and "-n6" in handed[2]


def test_2386_on_macos_with_no_worker_count_the_budget_is_the_physical_core_count_less_the_live_legs_workers_and_at_least_1(pytest_leg, monkeypatch, tmp_path, started):
    started(extra={"sysctl -n hw.physicalcpu": (0, "8\n", "")})
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.delenv("VERI_PYTEST_WORKERS", raising=False)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    alone = pytest_leg.worker_count(None)
    registered(legs / str(os.getpid()), 6)
    beside_six = pytest_leg.worker_count(None)
    assert (alone, beside_six) == (8, 2)


def test_2386_off_macos_with_no_worker_count_the_budget_is_the_cpu_affinity_count_less_the_live_legs_workers_never_the_physical_core_count(pytest_leg, monkeypatch, tmp_path, started):
    started(extra={"sysctl -n hw.physicalcpu": (0, "4\n", "")})
    monkeypatch.setattr(os, "cpu_count", lambda: 12)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 12, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(12)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("VERI_PYTEST_WORKERS", raising=False)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    alone = pytest_leg.worker_count(None)
    registered(legs / str(os.getpid()), 5)
    beside_five = pytest_leg.worker_count(None)
    assert (alone, beside_five) == (12, 7)


def test_2386_on_macos_a_set_worker_count_is_used_as_given_even_above_the_physical_core_count(pytest_leg, monkeypatch, tmp_path, fake_processes):
    fake_processes.answers({"sysctl": (0, "8\n", "")})
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    assert pytest_leg.worker_count("12") == 12


def test_2386_on_macos_with_no_sysctl_on_the_path_the_budget_falls_back_to_the_cpu_count_instead_of_crashing(pytest_leg, monkeypatch, tmp_path, fake_processes):
    fake_processes.answers({"sysctl": FileNotFoundError(2, "No such file or directory", "sysctl")})
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.delenv("VERI_PYTEST_WORKERS", raising=False)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    legs = tmp_path / "legs"
    legs.mkdir()
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    assert pytest_leg.worker_count(None) == 16


def test_2397_on_a_mac_whose_sysctl_runs_and_fails_with_empty_stdout_the_worker_count_falls_back_to_the_affinity_count(pytest_leg, monkeypatch, tmp_path, fake_processes):
    legs = tmp_path / "legs"
    legs.mkdir()
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(8)), raising=False)
    monkeypatch.setattr(os, "cpu_count", lambda: 8)
    fake_processes.answers({"sysctl": (1, "", "sysctl: failed")})
    assert pytest_leg.worker_count(None) == 8


def test_2397_on_a_mac_whose_sysctl_exits_0_with_non_numeric_stdout_the_worker_count_falls_back_to_the_affinity_count(pytest_leg, monkeypatch, tmp_path, fake_processes):
    legs = tmp_path / "legs"
    legs.mkdir()
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(8)), raising=False)
    monkeypatch.setattr(os, "cpu_count", lambda: 8)
    fake_processes.answers({"sysctl": (0, "not a number\n", "")})
    assert pytest_leg.worker_count(None) == 8

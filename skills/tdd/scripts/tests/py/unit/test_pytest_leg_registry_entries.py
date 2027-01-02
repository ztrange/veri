"""In-process cases for which legs registry entries tests/leg/pytest_leg.py counts, keeps and removes."""
import importlib
import os

import pytest
from pytest_leg_support import (
    PARENT_STARTED,
    SELF_STARTED,
    handed_workers,
    leg_env,
    make_started,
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


def test_4310_a_registry_entry_whose_pid_now_runs_under_another_start_time_holds_no_share_and_is_removed_while_a_live_legs_entry_keeps_its_share(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / "1", 16, "Mon Jan  5 00:00:00 2015")
    registered(legs / str(os.getppid()), 10)
    started({1: "Thu Nov 12 05:00:00 2026"})
    waited, handed = [], []
    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, waited, handed[:1], sorted(p.name for p in legs.iterdir())) == (0, [], ["6"], [str(os.getppid())])


def test_4310_an_entry_with_no_start_time_an_older_legs_holds_no_share_even_for_a_live_pid_and_stays_while_that_pid_lives(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    older = legs / str(os.getppid())
    older.write_text("16\n")
    waited, handed = [], []
    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, waited, handed[:1], older.read_text()) == (0, [], ["16"], "16\n")


def test_4310_a_malformed_unreadable_or_non_pid_entry_holds_no_share_and_none_crashes_the_leg_or_is_removed(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    (legs / str(os.getppid())).write_text("sixteen\n%s\n" % PARENT_STARTED)
    (legs / "notapid").write_text("16\n")
    (legs / "1").mkdir()
    waited, handed = [], []
    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, waited, handed[:1], sorted(p.name for p in legs.iterdir())) == (0, [], ["16"], sorted(["1", "notapid", str(os.getppid())]))


@pytest.mark.parametrize("reads, share", [
    (["", "Mon Jan  5 00:00:00 2015"], "16"),
    (["Mon Jan  5 00:00:00 2015", ""], "16"),
    (["Mon Jan  5 00:00:00 2015", PARENT_STARTED], "6"),
], ids=["first-read-fails", "second-read-fails", "second-read-matches-the-record"])
def test_4310_a_live_pids_entry_is_removed_only_when_two_pinned_start_time_reads_both_succeed_and_differ_from_its_record_else_it_stays(pytest_leg, run_cli, monkeypatch, tmp_path, started, reads, share):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    legs.mkdir()
    live = legs / str(os.getppid())
    registered(live, 10)
    answers = iter(reads)
    real_field = pytest_leg.pid_file.ps_field
    monkeypatch.setattr(pytest_leg.pid_file, "ps_field", lambda field, pid: (
        next(answers, "") if (field, int(pid)) == ("lstart", os.getppid()) else real_field(field, pid)))
    waited, handed = [], []
    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, waited, handed[:1], live.read_text()) == (0, [], [share], "10\n%s\n" % PARENT_STARTED)


def test_4310_an_entry_whose_pid_is_gone_holds_no_share_and_is_removed(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    gone = 2**22 + 12345
    real_kill = os.kill

    def kill(pid, sig):
        if pid == gone:
            raise ProcessLookupError(pid)
        return real_kill(pid, sig)

    monkeypatch.setattr(os, "kill", kill)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(gone), 16, "Mon Jan  5 00:00:00 2015")
    waited, handed = [], []
    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, waited, handed[:1], sorted(p.name for p in legs.iterdir())) == (0, [], ["16"], [])


def test_4310_an_entry_whose_kill_0_fails_otherwise_or_overflows_holds_no_share_and_is_kept(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    import errno

    on_16_cores(monkeypatch)
    failing, huge = 2**22 + 777, 10**25
    real_kill = os.kill

    def kill(pid, sig):
        if pid == failing:
            raise OSError(errno.EINVAL, "invalid")
        if pid == huge:
            raise OverflowError(pid)
        return real_kill(pid, sig)

    monkeypatch.setattr(os, "kill", kill)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(failing), 16, "Mon Jan  5 00:00:00 2015")
    registered(legs / str(huge), 16, "Mon Jan  5 00:00:00 2015")
    waited, handed = [], []
    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited))
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, waited, handed[:1], sorted(p.name for p in legs.iterdir())) == (0, [], ["16"], sorted([str(failing), str(huge)]))


def test_4310_a_leg_registers_its_worker_count_on_line_1_and_its_own_start_time_on_line_2(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_16_cores(monkeypatch)
    legs = tmp_path / "legs"
    during = []
    monkeypatch.setattr(pytest, "main", lambda args: during.append((legs / str(os.getpid())).read_text()) or pytest.ExitCode.OK)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, during[:1]) == (0, ["16\n%s\n" % SELF_STARTED])

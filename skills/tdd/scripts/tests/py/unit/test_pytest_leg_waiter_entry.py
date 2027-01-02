"""In-process cases for the waiter entry tests/leg/pytest_leg.py writes while it waits for a worker."""
import importlib
import os

import pytest
from pytest_leg_support import (
    SELF_STARTED,
    handed_workers,
    leg_env,
    make_started,
    measured,
    on_cores,
    polls,
    registered,
    workers_handed,
)


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


@pytest.fixture
def started(fake_processes):
    return make_started(fake_processes)


def test_4455_a_leg_waiting_for_t_writes_a_waiter_entry_named_for_its_pid_holding_the_workers_it_waits_for_and_its_start_time_and_starts_with_the_same_workers(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    waiters = tmp_path / "waiters"
    blocker = legs / str(os.getppid())
    registered(blocker, 7)
    entries, seen = [], []

    def the_holder_drops_to_4_on_the_first_poll(seconds):
        entries.append({name: (waiters / name).read_text() for name in os.listdir(waiters)} if waiters.is_dir() else {})
        registered(blocker, 4)

    monkeypatch.setattr(pytest, "main", lambda args: seen.append(args) or pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", the_holder_drops_to_4_on_the_first_poll)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_PYTEST_WAITERS=str(waiters)))[0]

    assert (code, entries, workers_handed(seen)) == (0, [{str(os.getpid()): "2\n%s\n" % SELF_STARTED}], "4")


def test_4455_a_legs_waiter_entry_is_gone_once_it_registers_and_starts_pytest(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    waiters = tmp_path / "waiters"
    blocker = legs / str(os.getppid())
    registered(blocker, 7)
    at_start = []

    monkeypatch.setattr(pytest, "main", lambda args: at_start.append(sorted(os.listdir(waiters))) or pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: blocker.unlink())
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_PYTEST_WAITERS=str(waiters)))[0]

    assert (code, at_start[:1]) == (0, [[]])


def test_4455_a_leg_ended_by_term_while_it_waits_for_t_has_removed_its_waiter_entry_by_the_time_it_exits(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    import signal

    import idle_watch
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(os.getppid()), 8)
    waiters = tmp_path / "waiters"
    entry = waiters / str(os.getpid())
    waiting_at_exit = []

    def exit(code):
        waiting_at_exit.append(entry.exists())
        raise SystemExit(code)

    class Watch(idle_watch.Watch):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, exit=exit, **kwargs)

    def term(seconds):
        assert entry.exists()
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)

    monkeypatch.setattr(idle_watch, "Watch", Watch)
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", term)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_PYTEST_WAITERS=str(waiters)))[0]

    assert (code, waiting_at_exit) == (128 + signal.SIGTERM, [False])


def test_4455_a_waiter_entry_the_leg_cannot_write_is_one_stderr_line_naming_it_and_the_wait_goes_on_to_start_pytest(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 7)
    (tmp_path / "a-file").write_text("")
    waiters = tmp_path / "a-file" / "waiters"
    waited, handed = [], []

    def freed_on_the_second_poll():
        if len(waited) == 2:
            blocker.unlink()

    monkeypatch.setattr(pytest, "main", handed_workers(handed))
    monkeypatch.setattr(pytest_leg.time, "sleep", polls(waited, also=freed_on_the_second_poll))
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_PYTEST_WAITERS=str(waiters)))
    unlisted = [line for line in err.splitlines() if line.startswith("cannot register the wait")]

    assert (code, len(waited), handed[:1], len(unlisted), str(waiters) in "".join(unlisted)) == (0, 2, ["8"], 1, True), err

"""In-process cases for tests/leg/pytest_leg.py beside lane entries that narrow its budget."""
import importlib
import os
import time

import pytest
from pytest_leg_support import leg_env, make_started, measured, on_cores, registered, workers_handed


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


@pytest.fixture
def started(fake_processes):
    return make_started(fake_processes)


def test_4453_a_full_leg_alone_beside_one_unexpired_lane_entry_needing_4_under_a_ceiling_record_of_10_takes_4(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(10)
    entries = tmp_path / "veri-test-budget"
    entries.mkdir()
    (entries / "main@0123456789abcdef").write_text("4\n%d\n" % (time.time() + 3600))
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_TEST_BUDGET_DIR=str(entries)))

    assert (code, workers_handed(calls)) == (0, "4"), err


def test_4453_a_leg_waiting_under_a_t_narrowed_to_2_starts_with_4_once_its_lane_entry_widens_t_to_6_and_says_the_core_fallback_once(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 10)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(os.getppid()), 2)
    entry = tmp_path / "veri-test-budget" / "main@0123456789abcdef"
    entry.parent.mkdir()
    entry.write_text("2\n%d\n" % (time.time() + 3600))
    polls = []

    def widened_while_it_waits(seconds):
        polls.append(seconds)
        if len(polls) > 3:
            raise RuntimeError("still waiting after T was widened")
        entry.write_text("6\n%d\n" % (time.time() + 3600))

    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", widened_while_it_waits)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_TEST_BUDGET_DIR=str(entry.parent)))

    assert (code, workers_handed(calls), len(polls), err.count("`make ceiling`")) == (0, "4", 1, 1), err


def test_4453_a_lane_entry_narrowing_t_to_2_while_a_full_leg_runs_on_10_leaves_its_registry_entry_at_10_and_its_run_unended(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(10)
    legs = tmp_path / "legs"
    entries = tmp_path / "veri-test-budget"
    entries.mkdir()
    seen = []

    def narrowed_mid_run(args):
        if not seen:
            (entries / "main@0123456789abcdef").write_text("2\n%d\n" % (time.time() + 3600))
            seen.append((args[args.index("-n") + 1], (legs / str(os.getpid())).read_text().split("\n")[0]))
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", narrowed_mid_run)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_TEST_BUDGET_DIR=str(entries)))

    assert (code, seen) == (0, [("10", "10")]), err


def test_4453_a_leg_waiting_under_a_t_two_lane_entries_narrow_below_c_names_each_lane_and_need_beside_c_and_its_source(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(10)
    legs = tmp_path / "legs"
    legs.mkdir()
    holder = legs / str(os.getppid())
    registered(holder, 4)
    entries = tmp_path / "veri-test-budget"
    entries.mkdir()
    (entries / "main@0123456789abcdef").write_text("2\n%d\n" % (time.time() + 3600))
    (entries / "mu@0123456789abcdef").write_text("2\n%d\n" % (time.time() + 3600))
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: holder.unlink(missing_ok=True))
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_TEST_BUDGET_DIR=str(entries)))

    assert (code, ["T=4 (the lane entries main=2, mu=2, below C=10 from the ceiling record %s)" % os.environ["VERI_TEST_CEILING_FILE"] in line
                   for line in err.splitlines()]) == (0, [True]), err


def test_4453_with_veri_pytest_workers_3_exported_the_leg_takes_3_beside_a_lane_entry_needing_2_and_leaves_an_expired_one_in_place(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(10)
    entries = tmp_path / "veri-test-budget"
    entries.mkdir()
    (entries / "main@0123456789abcdef").write_text("2\n%d\n" % (time.time() + 3600))
    (entries / "mu@0123456789abcdef").write_text("4\n%d\n" % (time.time() - 1))
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_WORKERS="3", VERI_TEST_BUDGET_DIR=str(entries)))

    assert (code, workers_handed(calls), sorted(os.listdir(entries))) == (0, "3", ["main@0123456789abcdef", "mu@0123456789abcdef"]), err


def test_4453_a_lone_lane_entry_needing_0_under_a_ceiling_record_of_10_narrows_t_to_its_floor_of_2(pytest_leg, monkeypatch, tmp_path):
    on_cores(monkeypatch, 16)
    measured(10)
    entries = tmp_path / "veri-test-budget"
    entries.mkdir()
    (entries / "main@0123456789abcdef").write_text("0\n%d\n" % (time.time() + 3600))
    monkeypatch.setenv("VERI_TEST_BUDGET_DIR", str(entries))

    assert pytest_leg.budget(say=False)[0] == 2

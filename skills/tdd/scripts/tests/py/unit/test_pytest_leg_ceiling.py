"""In-process cases for the budget tests/leg/pytest_leg.py reads from the ceiling record and the cap file."""
import importlib
import os

import pytest
from pytest_leg_support import (
    leg_env,
    make_started,
    marker_holds_the_clocks,
    measured,
    on_cores,
    registered,
    workers_handed,
)


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


@pytest.fixture
def started(fake_processes):
    return make_started(fake_processes)


def test_4419_a_full_leg_alone_beside_a_ceiling_record_of_6_on_16_cores_takes_6_and_says_nothing_about_make_ceiling(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    record = tmp_path / "ceiling"
    record.write_text("6\n2026-11-18\nabc123\n1.5\n2 100 0\n4 60 0\n6 50 0\n8 48 1\n")
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_TEST_CEILING_FILE=str(record)))

    assert (code, workers_handed(calls), "make ceiling" in err) == (0, "6", False)


@pytest.mark.parametrize("idle", ["idle all 50\nidle fast 2\n", "idle all 50\nidle fast 12\n"], ids=["below", "above"])
def test_4456_a_full_leg_beside_a_record_holding_idle_lines_takes_its_line_1_and_says_nothing_about_make_ceiling(pytest_leg, run_cli, monkeypatch, tmp_path, started, idle):
    on_cores(monkeypatch, 16)
    record = tmp_path / "ceiling"
    record.write_text("6\n2026-11-18\nabc123\n1.5\n2 100 0\n4 60 0\n6 50 0\n8 48 1\n" + idle)
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_TEST_CEILING_FILE=str(record)))

    assert (code, workers_handed(calls), "make ceiling" in err) == (0, "6", False)


@pytest.mark.parametrize("cap, record, workers", [
    ("4\n", 8, "4"), ("4\nhand-set on 2026-11-19\n", 8, "4"), ("12\n", 8, "8"), ("8\n", 8, "8"), (None, 8, "8"), ("4\n", None, "4"),
    ("2\n", 8, "2"),
], ids=["below", "line-1-only", "above", "equal", "no-cap", "below-the-core-fallback", "two-the-least-cap"])
def test_4457_a_full_leg_alone_takes_min_of_c0_and_the_cap_on_line_1_of_the_cap_file_and_leaves_the_file_as_it_was(pytest_leg, run_cli, monkeypatch, tmp_path, started, cap, record, workers):
    on_cores(monkeypatch, 16)
    if record:
        measured(record)
    path = os.environ["VERI_TEST_CAP_FILE"]
    if cap is not None:
        with open(path, "w") as f:
            f.write(cap)
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env())
    left = open(path).read() if os.path.exists(path) else None

    assert (code, workers_handed(calls), left, "cap" in err) == (0, workers, cap, False), err


@pytest.mark.parametrize("line_1", ["", "six", "1", "0", "-4", "2.5", "\u0663", b"\xff\xfe", "a directory"])
def test_4457_a_cap_file_unreadable_or_whose_line_1_is_not_a_whole_number_of_at_least_2_sets_no_cap_and_is_one_stderr_line_naming_it(pytest_leg, run_cli, monkeypatch, tmp_path, started, line_1):
    on_cores(monkeypatch, 16)
    measured(8)
    path = os.environ["VERI_TEST_CAP_FILE"]
    if line_1 == "a directory":
        os.mkdir(path)
    elif isinstance(line_1, bytes):
        with open(path, "wb") as f:
            f.write(line_1 + b"\n")
    else:
        with open(path, "w") as f:
            f.write(line_1 + "\n")
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env())

    assert (code, workers_handed(calls), len(err.splitlines()), path in err) == (0, "8", 1, True), err


def test_4419_the_hermetic_fixture_points_the_ceiling_record_into_the_cases_own_tmp_path(tmp_path):
    assert os.environ["VERI_TEST_CEILING_FILE"].startswith(str(tmp_path) + os.sep)


def test_4457_the_hermetic_fixture_points_the_cap_file_into_the_cases_own_tmp_path(tmp_path):
    assert os.environ["VERI_TEST_CAP_FILE"].startswith(str(tmp_path) + os.sep)


@pytest.mark.parametrize("line_1", [None, "", "six", "1", "0", "-4", "2.5", "٣", b"\xff\xfe"])
def test_4419_with_no_record_or_one_whose_line_1_is_not_a_whole_number_of_at_least_2_a_full_leg_takes_the_cores_and_says_so_in_one_line_naming_the_file_and_make_ceiling(pytest_leg, run_cli, monkeypatch, tmp_path, started, line_1):
    on_cores(monkeypatch, 16)
    record = tmp_path / "ceiling"
    if isinstance(line_1, bytes):
        record.write_bytes(line_1 + b"\n2026-11-18\n")
    elif line_1 is not None:
        record.write_text(line_1 + "\n2026-11-18\n")
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_TEST_CEILING_FILE=str(record)))
    told = [line for line in err.splitlines() if "make ceiling" in line]

    assert (code, workers_handed(calls), len(told), str(record) in "".join(told)) == (0, "16", 1, True)


def test_4419_a_ceiling_record_path_that_is_a_directory_falls_back_to_the_cores_saying_so_instead_of_crashing(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    record = tmp_path / "ceiling"
    record.mkdir()
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_TEST_CEILING_FILE=str(record)))

    assert (code, workers_handed(calls), err.count("make ceiling")) == (0, "16", 1)


def test_4419_with_no_record_on_macos_the_budget_is_the_physical_cores_not_the_logical_ones(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16, platform="darwin")
    started(extra={"sysctl -n hw.physicalcpu": (0, "8\n", "")})
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(args) or pytest.ExitCode.OK)
    code = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env())[0]

    assert (code, workers_handed(calls)) == (0, "8")


@pytest.mark.parametrize("cap", [[], ["--cap=4"], ["--subset"]], ids=["full", "unit", "subset"])
def test_4419_a_leg_finding_1_worker_of_t_free_waits_with_the_marker_and_one_line_and_starts_only_once_2_are_free(pytest_leg, run_cli, monkeypatch, tmp_path, started, cap):
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 7)
    marker = tmp_path / "marker"
    polls, seen = [], []

    def the_holder_drops_to_6_on_the_second_poll(seconds):
        polls.append(marker_holds_the_clocks(marker))
        if len(polls) == 2:
            registered(blocker, 6)

    monkeypatch.setattr(pytest, "main", lambda args: seen.append((args, blocker.read_text().split("\n")[0])) or pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", the_holder_drops_to_6_on_the_second_poll)
    code, _, err = run_cli(pytest_leg, cap + ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), PYTEST_LEG_LOCK_WAIT_MARKER=str(marker)))

    assert (code, polls, workers_handed([seen[0][0]]), seen[0][1], len(err.splitlines()), marker.exists()) == (0, [True, True], "2", "6", 1, False)


@pytest.mark.parametrize("argv, held, workers", [
    (["--subset"], 0, "4"), (["--subset"], 4, "4"), (["--subset"], 5, "3"),
    (["--cap=4"], 0, "4"), (["--cap=4"], 5, "3"),
    ([], 0, "8"), ([], 2, "6"),
], ids=["subset-alone", "subset-beside-4", "subset-beside-5", "unit-alone", "unit-beside-5", "full-alone", "full-beside-2"])
def test_4419_a_unit_or_subset_leg_takes_min_4_and_the_free_workers_of_t_and_a_full_run_every_free_worker(pytest_leg, run_cli, monkeypatch, tmp_path, started, argv, held, workers):
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    if held:
        registered(legs / str(os.getppid()), held)
    seen = []
    monkeypatch.setattr(pytest, "main", lambda args: seen.append((args, (legs / str(os.getpid())).read_text().split("\n")[0])) or pytest.ExitCode.OK)
    code = run_cli(pytest_leg, argv + ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))[0]

    assert (code, workers_handed([seen[0][0]]), seen[0][1]) == (0, workers, workers)


@pytest.mark.parametrize("record, source", [(True, "the ceiling record"), (False, "the core fallback")], ids=["record", "fallback"])
def test_4419_the_wait_line_names_t_and_its_source_beside_the_workers_in_use_and_the_holding_pids(pytest_leg, run_cli, monkeypatch, tmp_path, started, record, source):
    on_cores(monkeypatch, 12)
    if record:
        measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    holder = os.getppid()
    blocker = legs / str(holder)
    registered(blocker, 7 if record else 11)
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: blocker.unlink())
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))
    waits = [line for line in err.splitlines() if line.startswith("waiting")]
    t, in_use = ("8", "7") if record else ("12", "11")

    assert (code, len(waits), "T=%s" % t in waits[0], source in waits[0], " %s in use" % in_use in waits[0], str(holder) in waits[0]) == (
        0, 1, True, True, True, True), waits


@pytest.mark.parametrize("record, c0, source", [(True, "8", "the ceiling record"), (False, "12", "the core fallback")], ids=["record", "fallback"])
def test_4457_with_the_cap_below_c0_the_wait_line_names_the_cap_file_as_ts_source_beside_c0_and_c0s_source(pytest_leg, run_cli, monkeypatch, tmp_path, started, record, c0, source):
    on_cores(monkeypatch, 12)
    if record:
        measured(8)
    cap = os.environ["VERI_TEST_CAP_FILE"]
    with open(cap, "w") as f:
        f.write("4\n")
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 3)
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: blocker.unlink())
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))
    waits = [line for line in err.splitlines() if line.startswith("waiting")]

    assert (code, len(waits), "T=4 " in waits[0], cap in waits[0], "C0=%s " % c0 in waits[0], source in waits[0]) == (
        0, 1, True, True, True, True), waits


def test_4419_an_exported_worker_count_is_used_as_given_beside_a_registry_holding_all_of_t_never_waiting_registering_or_reading_the_record(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(8)
    legs = tmp_path / "legs"
    legs.mkdir()
    registered(legs / str(os.getppid()), 8)
    reads, sleeps, seen = [], [], []
    real_open = open

    def watching_open(path, *args, **kwargs):
        if str(path) == os.environ["VERI_TEST_CEILING_FILE"]:
            reads.append(path)
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", watching_open)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: sleeps.append(seconds))
    monkeypatch.setattr(pytest, "main", lambda args: seen.append((args, sorted(os.listdir(legs)))) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["--subset", "-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs), VERI_PYTEST_WORKERS="3"))

    assert (code, workers_handed([seen[0][0]]), seen[0][1], sleeps, reads, err) == (0, "3", [str(os.getppid())], [], [], "")


def test_4457_an_exported_worker_count_never_opens_the_cap_file_so_a_bad_one_says_nothing(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 16)
    measured(8)
    cap = os.environ["VERI_TEST_CAP_FILE"]
    with open(cap, "w") as f:
        f.write("six\n")
    reads, seen = [], []
    real_open = open

    def watching_open(path, *args, **kwargs):
        if str(path) == cap:
            reads.append(path)
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", watching_open)
    monkeypatch.setattr(pytest, "main", lambda args: seen.append(args) or pytest.ExitCode.OK)
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_WORKERS="12"))

    assert (code, workers_handed(seen), reads, err) == (0, "12", [], "")


def test_4457_with_the_cap_equal_to_c0_the_wait_line_names_c0s_source_not_the_cap_file(pytest_leg, run_cli, monkeypatch, tmp_path, started):
    on_cores(monkeypatch, 12)
    measured(8)
    cap = os.environ["VERI_TEST_CAP_FILE"]
    with open(cap, "w") as f:
        f.write("8\n")
    legs = tmp_path / "legs"
    legs.mkdir()
    blocker = legs / str(os.getppid())
    registered(blocker, 7)
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    monkeypatch.setattr(pytest_leg.time, "sleep", lambda seconds: blocker.unlink())
    code, _, err = run_cli(pytest_leg, ["-q", "some/dir"], env=leg_env(VERI_PYTEST_LEGS=str(legs)))
    waits = [line for line in err.splitlines() if line.startswith("waiting")]

    assert (code, len(waits), "T=8 (the ceiling record " in waits[0], cap in waits[0], "C0=" in waits[0]) == (
        0, 1, True, False, False), waits

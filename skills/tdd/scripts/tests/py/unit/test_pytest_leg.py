"""In-process cases for tests/leg/pytest_leg.py, the launcher that makes the pytest leg's refusals and then runs pytest."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import in_process_leg, leg_env, without_selection


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


def test_the_leg_and_its_four_plugins_live_under_tests_leg_while_the_modules_launches_share_stay_in_veri_4051(pytest_leg):
    """PRD 025.16 PL1: veri/ holds no test-runner code; the leg is loaded from skills/tdd/scripts/tests/leg/."""
    scripts = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    leg = ["pytest_leg", "network_guard", "small_case_guard", "serial_seen", "private_tmp_path"]
    shared = ["full_run_lock", "launch_floor", "tunables"]
    where = {name: sorted(d for d in ("veri", os.path.join("tests", "leg"))
                          if os.path.isfile(os.path.join(scripts, d, name + ".py"))) for name in leg + shared}

    assert (where, os.path.dirname(os.path.realpath(pytest_leg.__file__))) == (
        {**{name: [os.path.join("tests", "leg")] for name in leg}, **{name: ["veri"] for name in shared}},
        os.path.join(os.path.realpath(scripts), "tests", "leg"))


def test_an_interpreter_below_the_floor_exits_2_naming_the_floor_the_interpreter_and_its_version(pytest_leg, run_cli):
    code, out, err = run_cli(pytest_leg, [], env={"VERI_PYTHON_VERSION": "3.11.9"})
    assert (code, out, err) == (
        2,
        "",
        "veri needs Python 3.12 or newer for the suites under skills/tdd/scripts/tests/py/; %s is version 3.11.9.\n"
        % sys.executable,
    )


def test_an_interpreter_that_cannot_import_pytest_exits_2_naming_pytest_the_interpreter_and_make_install_dev(pytest_leg, run_cli):
    code, out, err = run_cli(pytest_leg, [], env={"VERI_PYTEST_IMPORTABLE": "0"})
    assert (code, out, err) == (
        2,
        "",
        "veri needs pytest for the suites under skills/tdd/scripts/tests/py/; %s cannot import pytest. "
        "Install it with `make install-dev`.\n" % sys.executable,
    )


def test_an_interpreter_that_can_import_pytest_but_not_pytest_timeout_exits_2_naming_pytest_timeout_the_interpreter_and_make_install_dev(pytest_leg, run_cli):
    code, out, err = run_cli(pytest_leg, [], env={"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "0"})
    assert (code, out, err) == (
        2,
        "",
        "veri needs pytest-timeout for the suites under skills/tdd/scripts/tests/py/; %s cannot import pytest_timeout. "
        "Install it with `make install-dev`.\n" % sys.executable,
    )


def test_an_interpreter_that_can_import_pytest_and_pytest_timeout_but_not_xdist_exits_2_naming_pytest_xdist_the_interpreter_and_make_install_dev(pytest_leg, run_cli, monkeypatch):
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)
    code, out, err = run_cli(pytest_leg, [], env={"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "0"})
    assert (code, out, err) == (
        2,
        "",
        "veri needs pytest-xdist for the suites under skills/tdd/scripts/tests/py/; %s cannot import xdist. "
        "Install it with `make install-dev`.\n" % sys.executable,
    )


def test_a_worker_count_that_is_not_a_whole_number_of_at_least_1_exits_2_naming_the_variable_and_the_value_before_pytest_runs(pytest_leg, run_cli, monkeypatch):
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(list(args)) or pytest.ExitCode.OK)
    for value in ("0", "-2", "two", "1.5"):
        code, out, err = run_cli(pytest_leg, [], env=leg_env(VERI_PYTEST_WORKERS=value))
        assert (code, out) == (2, ""), value
        assert "VERI_PYTEST_WORKERS" in err and value in err, value
    assert calls == []


def test_4254_an_idle_window_that_is_not_a_whole_number_of_at_least_1_set_but_empty_included_exits_2_in_one_line_naming_it_before_pytest_runs(pytest_leg, run_cli, monkeypatch):
    calls = []
    monkeypatch.setattr(pytest, "main", lambda args: calls.append(list(args)) or pytest.ExitCode.OK)
    for value in ("0", "-2", "two", "1.5", "", "05x"):
        code, out, err = run_cli(pytest_leg, [], env=leg_env(VERI_PYTEST_WORKERS="1", VERI_PYTEST_IDLE=value))
        assert (code, out, len(err.splitlines())) == (2, "", 1), (value, err)
        assert "VERI_PYTEST_IDLE" in err and value in err, value
    assert calls == []


def test_4254_the_idle_window_is_a_tunable_whose_default_1200_outlasts_the_longest_timeout_mark_900(pytest_leg):
    tunables = importlib.import_module("veri.tunables")
    assert tunables.TUNABLES["VERI_PYTEST_IDLE"].default == "1200"


def test_past_its_checks_the_launcher_runs_pytest_on_its_arguments_and_exits_1_for_a_status_that_is_not_ok(pytest_leg, run_cli, monkeypatch):
    calls = []

    def spy(args):
        calls.append(list(args))
        return pytest.ExitCode.NO_TESTS_COLLECTED

    monkeypatch.setattr(pytest, "main", spy)
    code, out, err = run_cli(pytest_leg, ["-q", "some/dir"], env={"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"})
    assert (code, out, err) == (1, "", "")
    assert [without_selection([a for a in args if not a.startswith("--basetemp=")]) for args in calls] == [["-q", "some/dir"]] * 2


def test_a_worker_count_of_n_at_least_2_hands_pytest_n_n_while_1_hands_it_no_worker_option(pytest_leg, run_cli, monkeypatch):
    calls = []

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    for workers in ("4", "1"):
        env = leg_env(VERI_PYTEST_WORKERS=workers)
        assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    parallel, serial_pass, single, single_serial_pass = [without_selection(c) for c in calls]
    assert "-n" in parallel and parallel[parallel.index("-n") + 1] == "4" or "-n4" in parallel or "--numprocesses=4" in parallel
    assert serial_pass == single == single_serial_pass == ["-q", "some/dir"]


def test_with_no_worker_count_the_launcher_hands_pytest_one_worker_per_available_core_and_2_on_a_single_core_4419(pytest_leg, run_cli, monkeypatch, tmp_path):
    import os

    calls = []

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    cores = {}
    monkeypatch.setattr(os, "cpu_count", lambda: cores["n"])
    monkeypatch.setattr(os, "process_cpu_count", lambda: cores["n"], raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(cores["n"])), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    for cores["n"], workers in ((6, None), (6, ""), (1, None)):
        env = leg_env(VERI_PYTEST_LEGS=str(tmp_path / "legs"))
        if workers is not None:
            env["VERI_PYTEST_WORKERS"] = workers
        assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    unset, unset_serial, empty, empty_serial, single, single_serial = [without_selection(c) for c in calls]
    for parallel in (unset, empty):
        assert parallel[parallel.index("-n") + 1] == "6" if "-n" in parallel else "-n6" in parallel or "--numprocesses=6" in parallel
    assert single[:2] == ["-n", "2"]
    assert unset_serial == empty_serial == single_serial == ["-q", "some/dir"]


def test_launched_from_inside_an_xdist_worker_with_no_worker_count_the_launcher_runs_serially_while_an_explicit_count_still_wins(pytest_leg, run_cli, monkeypatch):
    import os

    calls = []

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    monkeypatch.setattr(os, "cpu_count", lambda: 6)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 6, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(6)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    for workers in (None, "3"):
        env = leg_env(PYTEST_XDIST_WORKER="gw0")
        if workers is not None:
            env["VERI_PYTEST_WORKERS"] = workers
        assert run_cli(pytest_leg, ["-q", "some/dir"], env=env)[0] == 0
    nested, nested_serial, explicit, explicit_serial = [without_selection(c) for c in calls]
    assert nested == nested_serial == explicit_serial == ["-q", "some/dir"]
    assert explicit[explicit.index("-n") + 1] == "3" if "-n" in explicit else "-n3" in explicit or "--numprocesses=3" in explicit


def test_each_run_hands_pytest_a_base_directory_of_its_own_that_exists_during_the_run_and_is_gone_after_whatever_the_status(pytest_leg, run_cli, monkeypatch):
    import os

    seen = []
    statuses = iter([pytest.ExitCode.OK, pytest.ExitCode.OK, pytest.ExitCode.OK, pytest.ExitCode.TESTS_FAILED])

    def spy(args):
        given = [a.split("=", 1)[1] for a in args if a.startswith("--basetemp=")]
        seen.append((given[0] if given else None, bool(given) and os.path.isdir(given[0])))
        return next(statuses)

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    codes = [run_cli(pytest_leg, ["-q"], env=env)[0] for _ in range(2)]
    bases = [base for base, _ in seen]
    assert None not in bases
    assert [existed for _, existed in seen] == [True] * 4
    assert not set(bases[:2]) & set(bases[2:])
    assert [os.path.exists(base) for base in bases] == [False] * 4
    assert codes == [0, 1]


def test_2184_a_leg_records_its_own_pid_in_its_veri_pytest_folder_where_it_is_readable_while_pytest_runs(pytest_leg, run_cli, monkeypatch):
    import os

    recorded = []

    def spy(args):
        base = [a.split("=", 1)[1] for a in args if a.startswith("--basetemp=")][0]
        run = os.path.dirname(base)
        recorded.append([open(os.path.join(run, name)).read().strip() for name in os.listdir(run) if os.path.isfile(os.path.join(run, name))])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    run_cli(pytest_leg, [], env=env)
    assert recorded and str(os.getpid()) in recorded[0]


def test_2184_when_the_leg_s_main_returns_the_sighup_handler_in_force_before_it_started_is_in_force_again(pytest_leg, monkeypatch):
    import signal

    for name, value in leg_env(VERI_PYTEST_WORKERS="1", PYTEST_PLUGINS="").items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.OK)

    def prior(signum, frame):
        pass

    original = signal.signal(signal.SIGHUP, prior)
    try:
        assert pytest_leg.main(["some/dir"]) == 0
        assert signal.getsignal(signal.SIGHUP) is prior
    finally:
        signal.signal(signal.SIGHUP, original)


def test_a_parallel_pass_lets_an_idle_worker_take_cases_queued_on_a_busy_one_and_a_one_worker_run_hands_pytest_no_distribution(pytest_leg, run_cli, monkeypatch):
    calls = []

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        return pytest.ExitCode.OK

    def dist_of(args):
        return [args[i + 1] for i, a in enumerate(args) if a == "--dist"] + [a for a in args if a.startswith("--dist=")]

    monkeypatch.setattr(pytest, "main", spy)
    assert run_cli(pytest_leg, ["some/dir"], env=leg_env(VERI_PYTEST_WORKERS="2"))[0] == 0
    assert dist_of(calls[0]) == ["worksteal"]

    calls.clear()
    assert run_cli(pytest_leg, ["some/dir"], env=leg_env(VERI_PYTEST_WORKERS="1"))[0] == 0
    assert [dist_of(c) for c in calls] == [[]] * len(calls)


def test_a_serial_marked_case_is_scheduled_in_a_pass_of_its_own_after_the_parallel_pass_keeping_the_m_selection_and_exiting_0_only_when_both_pass_2092(pytest_leg, run_cli, monkeypatch):
    from _pytest.mark.expression import Expression

    calls = []
    statuses = iter([pytest.ExitCode.OK, pytest.ExitCode.TESTS_FAILED])

    def spy(args):
        calls.append([a for a in args if not a.startswith("--basetemp=")])
        return next(statuses)

    def selects(args, marks):
        expressions = [args[i + 1] for i, a in enumerate(args) if a == "-m"]
        return all(Expression.compile(e).evaluate(lambda name: name in marks) for e in expressions)

    monkeypatch.setattr(pytest, "main", spy)
    env = leg_env(VERI_PYTEST_WORKERS="4")
    code = run_cli(pytest_leg, ["-m", "not process", "some/dir"], env=env)[0]
    assert len(calls) == 2, calls
    parallel, serial = calls
    assert "-n" in parallel and "-n" not in serial
    assert [selects(parallel, m) for m in ({"serial"}, set(), {"process"}, {"process", "serial"})] == [False, True, False, False]
    assert [selects(serial, m) for m in ({"serial"}, set(), {"process"}, {"process", "serial"})] == [True, False, False, False]
    assert code == 1

    calls.clear()
    statuses = iter([pytest.ExitCode.OK, pytest.ExitCode.OK])
    assert run_cli(pytest_leg, ["some/dir"], env=env)[0] == 0


@pytest.mark.parametrize("parallel, serial, code", [
    (pytest.ExitCode.OK, pytest.ExitCode.NO_TESTS_COLLECTED, 0),
    (pytest.ExitCode.NO_TESTS_COLLECTED, pytest.ExitCode.OK, 0),
    (pytest.ExitCode.TESTS_FAILED, pytest.ExitCode.OK, 1),
    (pytest.ExitCode.OK, pytest.ExitCode.TESTS_FAILED, 1),
    (pytest.ExitCode.TESTS_FAILED, pytest.ExitCode.NO_TESTS_COLLECTED, 1),
    (pytest.ExitCode.NO_TESTS_COLLECTED, pytest.ExitCode.TESTS_FAILED, 1),
])
def test_a_pass_that_collects_nothing_counts_as_passed_beside_a_passing_one_while_a_failure_in_either_pass_exits_1_2092(pytest_leg, run_cli, monkeypatch, parallel, serial, code):
    statuses = iter([parallel, serial])
    monkeypatch.setattr(pytest, "main", lambda args: next(statuses))
    env = leg_env(VERI_PYTEST_WORKERS="4")

    assert run_cli(pytest_leg, ["some/dir"], env=env)[0] == code
    assert next(statuses, None) is None


@pytest.mark.parametrize("outcome", [pytest.ExitCode.OK, RuntimeError("boom")], ids=["returns", "raises"])
@pytest.mark.parametrize("prior", [None, "/prior/serial-seen"], ids=["unset", "set"])
def test_2148_after_a_leg_returns_or_raises_pytest_leg_serial_seen_is_what_it_was_before_the_leg_started(pytest_leg, monkeypatch, prior, outcome):
    for name, value in leg_env(VERI_PYTEST_WORKERS="1", PYTEST_PLUGINS="").items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(sys, "path", list(sys.path))
    if prior is None:
        monkeypatch.delenv("PYTEST_LEG_SERIAL_SEEN", raising=False)
    else:
        monkeypatch.setenv("PYTEST_LEG_SERIAL_SEEN", prior)

    def fake_main(args):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(pytest, "main", fake_main)
    if isinstance(outcome, Exception):
        with pytest.raises(RuntimeError, match="boom"):
            pytest_leg.main(["some/dir"])
    else:
        assert pytest_leg.main(["some/dir"]) == 0

    assert os.environ.get("PYTEST_LEG_SERIAL_SEEN") == prior


@pytest.mark.timeout(10)
def test_2195_a_subset_run_starts_its_suites_at_once_while_a_full_run_holds_the_lock_and_writes_no_waiting_message(pytest_leg, monkeypatch, capsys):
    import fcntl

    started = []
    in_process_leg(pytest_leg, monkeypatch, lambda args: started.append(args) or pytest.ExitCode.OK)
    os.makedirs(os.path.dirname(importlib.import_module("veri.full_run_lock").path()), exist_ok=True)
    with open(importlib.import_module("veri.full_run_lock").path(), "w") as held:
        held.write("pid 1\ttree /elsewhere\n")
        held.flush()
        fcntl.flock(held, fcntl.LOCK_EX)
        code = pytest_leg.main(["--subset", "some/test_file.py"])

    assert (code, len(started) >= 1, "waiting" in capsys.readouterr().err) == (0, True, False)
    assert all("--subset" not in args and "some/test_file.py" in args for args in started)


def test_2195_after_a_full_run_releases_the_lock_the_lock_file_names_no_pid(pytest_leg, monkeypatch):
    seen = []

    def spy(args):
        seen.append(open(importlib.import_module("veri.full_run_lock").path()).read())
        return pytest.ExitCode.OK

    in_process_leg(pytest_leg, monkeypatch, spy)

    assert pytest_leg.main(["some/dir"]) == 0
    assert seen and all(("pid %d" % os.getpid()) in held for held in seen)
    assert "pid" not in open(importlib.import_module("veri.full_run_lock").path()).read()


def test_4261_main_leaves_sys_path_as_it_found_it_once_it_returns(pytest_leg, monkeypatch):
    in_process_leg(pytest_leg, monkeypatch, lambda args: pytest.ExitCode.OK)
    before = list(sys.path)

    assert pytest_leg.main(["some/dir"]) == 0

    assert sys.path == before


def test_4261_main_leaves_sys_path_as_it_found_it_once_it_raises(pytest_leg, monkeypatch):
    def spy(args):
        raise RuntimeError("the pass broke")

    in_process_leg(pytest_leg, monkeypatch, spy)
    before = list(sys.path)

    with pytest.raises(RuntimeError, match="the pass broke"):
        pytest_leg.main(["some/dir"])

    assert sys.path == before

"""In-process cases for tests/leg/pytest_leg.py when its lock, bytecode cache check or teardown raises."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import leg_env, measured


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


def launched_with_lock_raising(pytest_leg, monkeypatch, capfd, prefix=None):
    """Runs the leg the way `make test` does, through `launch`, with taking the full-run lock raising OSError."""
    raised = []

    def unlockable():
        raised.append(OSError(13, "Permission denied", "/legs-full.lock"))
        raise raised[-1]

    monkeypatch.setattr(pytest_leg.full_run_lock, "acquire", unlockable)
    monkeypatch.setattr(sys, "pycache_prefix", prefix)
    for name, value in leg_env().items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(sys, "path", list(sys.path))  # main puts veri's directories first on sys.path
    code = pytest_leg.launch([])
    out, err = capfd.readouterr()
    return code, out, err, raised


def test_3985_an_oserror_taking_the_full_run_lock_makes_the_leg_exit_2_with_one_refusal_line_naming_it_and_no_traceback(pytest_leg, monkeypatch, capfd):
    import entry

    code, out, err, raised = launched_with_lock_raising(pytest_leg, monkeypatch, capfd)
    assert (code, out) == (2, "")
    assert err == entry.refusal(pytest_leg.main, raised[0])
    assert "Traceback" not in err and err.count("\n") == 1


def test_3985_a_leg_launched_as_make_test_runs_it_whose_passes_ran_and_had_a_failing_case_still_exits_1(pytest_leg, monkeypatch, capfd):
    monkeypatch.setattr(pytest, "main", lambda args: pytest.ExitCode.TESTS_FAILED)
    monkeypatch.setattr(sys, "pycache_prefix", None)
    for name, value in leg_env(VERI_PYTEST_WORKERS="1", VERI_TEST_LOCK="0").items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(sys, "path", list(sys.path))  # main puts veri's directories first on sys.path
    assert pytest_leg.launch(["-q"]) == 1


def test_3985_the_bytecode_cache_record_still_runs_after_a_leg_exits_2_on_an_escaped_oserror(pytest_leg, monkeypatch, capfd, tmp_path):
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    recorded = []
    monkeypatch.setattr(pytest_leg, "record_bytecode_cache", lambda where, run: recorded.append(where))
    code = launched_with_lock_raising(pytest_leg, monkeypatch, capfd, prefix=str(prefix))[0]
    assert (code, recorded) == (2, [str(prefix)])


def launched_over_a_cache(pytest_leg, monkeypatch, capfd, tmp_path, status, check=None, record=None):
    """launch over a bytecode cache under tmp_path, pytest answering <status>, check/record replaced when given:
    (code, stderr, how many times pytest ran)."""
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    ran = []
    monkeypatch.setattr(pytest, "main", lambda args: ran.append(args) or status)
    monkeypatch.setattr(sys, "pycache_prefix", str(prefix))
    if check:
        monkeypatch.setattr(pytest_leg, "check_bytecode_cache", check)
    if record:
        monkeypatch.setattr(pytest_leg, "record_bytecode_cache", record)
    for name, value in leg_env(VERI_PYTEST_WORKERS="1", VERI_TEST_LOCK="0").items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(sys, "path", list(sys.path))  # main puts veri's directories first on sys.path
    code = pytest_leg.launch(["-q"])
    return code, capfd.readouterr().err, len(ran)


def unreadable_cache(*_):
    raise PermissionError(13, "Permission denied", "veri-manifest.json")


def test_3985_a_bytecode_cache_check_that_raises_makes_the_leg_exit_2_with_one_line_before_any_pass(pytest_leg, monkeypatch, capfd, tmp_path):
    code, err, passes = launched_over_a_cache(pytest_leg, monkeypatch, capfd, tmp_path, pytest.ExitCode.OK, check=unreadable_cache)
    assert (code, err.count("\n"), "PermissionError" in err, "Traceback" in err, passes) == (2, 1, True, False, 0)


def test_3985_a_bytecode_cache_record_that_raises_after_green_passes_makes_the_leg_exit_2_with_one_line(pytest_leg, monkeypatch, capfd, tmp_path):
    code, err, passes = launched_over_a_cache(pytest_leg, monkeypatch, capfd, tmp_path, pytest.ExitCode.OK, record=unreadable_cache)
    assert (code, err.count("\n"), "PermissionError" in err, "Traceback" in err) == (2, 1, True, False)


def test_3985_a_bytecode_cache_record_that_raises_after_a_failing_case_keeps_the_legs_exit_1_and_says_so_in_one_line(pytest_leg, monkeypatch, capfd, tmp_path):
    code, err, passes = launched_over_a_cache(pytest_leg, monkeypatch, capfd, tmp_path, pytest.ExitCode.TESTS_FAILED, record=unreadable_cache)
    assert (code, err.count("\n"), "PermissionError" in err, "Traceback" in err) == (1, 1, True, False)


def busy(*_args, **_kwargs):
    raise OSError(16, "Resource busy")


TEARDOWN_SITES = {
    "the run directory's removal": lambda pytest_leg, monkeypatch: monkeypatch.setattr(pytest_leg, "clear_case_directories", busy),
    "the full-run lock's release": lambda pytest_leg, monkeypatch: monkeypatch.setattr(pytest_leg.full_run_lock.Lock, "release", busy),
    "the leg registry's unregister": lambda pytest_leg, monkeypatch: monkeypatch.setattr(pytest_leg, "unregister", busy),
}


@pytest.mark.parametrize("status, code", [(pytest.ExitCode.TESTS_FAILED, 1), (pytest.ExitCode.OK, 2)], ids=["red", "green"])
@pytest.mark.parametrize("site", sorted(TEARDOWN_SITES))
def test_3985_a_teardown_that_raises_after_the_passes_is_one_line_and_keeps_a_red_legs_1_and_turns_a_green_ones_0_into_2(
        pytest_leg, monkeypatch, capfd, tmp_path, site, status, code):
    monkeypatch.setattr(pytest, "main", lambda args: status)
    monkeypatch.setattr(sys, "pycache_prefix", None)
    monkeypatch.setattr(sys, "path", list(sys.path))  # main puts veri's directories first on sys.path
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    monkeypatch.delenv("VERI_PYTEST_WORKERS", raising=False)
    monkeypatch.delenv("VERI_TEST_LOCK", raising=False)
    monkeypatch.delenv("PYTEST_LEG_FULL_LOCK_HOLDER", raising=False)
    for name, value in leg_env().items():
        monkeypatch.setenv(name, value)
    measured(2)
    TEARDOWN_SITES[site](pytest_leg, monkeypatch)

    got = pytest_leg.launch(["-q"])
    err = capfd.readouterr().err

    assert (got, err.count("\n"), "OSError: [Errno 16] Resource busy" in err, "Traceback" in err) == (code, 1, True, False)

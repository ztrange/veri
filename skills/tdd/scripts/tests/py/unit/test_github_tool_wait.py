"""In-process cases for veri/github.py: waiting out a gh missing from PATH and the tool-wait tunables."""
import importlib
import importlib.util
import time

import pytest
from github_support import fake_clock, fake_gh


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def fake_missing_gh(fake_processes, misses=None):
    """subprocess.run raising the FileNotFoundError of a gh missing from PATH for the first
    <misses> calls (every call when None), then answering '{"number":7}'; returns the fake."""
    def answer(line, **kwargs):
        if misses is None or len(fake.argvs) <= misses:
            raise FileNotFoundError(2, "No such file or directory", "gh")
        return (0, '{"number":7}', "")

    fake = fake_processes.answers({}, default=answer)
    return fake


def test_gh_missing_from_path_twice_is_waited_out_with_a_stderr_line_per_wait_then_answers_2097(fake_processes, monkeypatch, capsys, github):
    _, sleeps = fake_clock(monkeypatch)
    monkeypatch.delenv("VERI_TOOL_RETRY_SLEEP", raising=False)
    fake = fake_missing_gh(fake_processes, misses=2)

    run = github.gh_api("repos/{owner}/{repo}/issues/7")

    assert (run.returncode, run.stdout) == (0, '{"number":7}')
    assert sleeps == [15, 15]
    assert len(fake.argvs) == 3
    err_lines = capsys.readouterr().err.splitlines()
    assert len(err_lines) == 2
    assert all("gh" in line for line in err_lines)


def test_gh_missing_from_path_twice_sleeps_the_veri_tool_retry_sleep_value_before_each_retry_2097(fake_processes, monkeypatch, capsys, github):
    _, sleeps = fake_clock(monkeypatch)
    monkeypatch.setenv("VERI_TOOL_RETRY_SLEEP", "2")
    fake_missing_gh(fake_processes, misses=2)

    run = github.gh_api("repos/{owner}/{repo}/issues/7")

    assert (run.returncode, run.stdout) == (0, '{"number":7}')
    assert sleeps == [2, 2]


def test_gh_never_found_on_path_is_polled_every_15s_for_900s_then_every_900s_and_is_a_no_answer_naming_gh_at_3600s_2097(fake_processes, monkeypatch, capsys, github):
    _, sleeps = fake_clock(monkeypatch)
    for name in ("VERI_TOOL_RETRY_SLEEP", "VERI_TOOL_FAST_WAIT", "VERI_TOOL_SLOW_SLEEP", "VERI_TOOL_WAIT"):
        monkeypatch.delenv(name, raising=False)
    fake = fake_missing_gh(fake_processes)

    with pytest.raises(github.NoAnswer):
        github.gh_api("repos/{owner}/{repo}/issues/7")

    assert sleeps == [15] * 60 + [900] * 3
    assert len(fake.argvs) == 64
    err_lines = capsys.readouterr().err.splitlines()
    assert err_lines and all("gh" in line for line in err_lines)


def test_gh_never_found_on_path_follows_the_four_tool_wait_tunables_when_set_to_non_default_values_2097(fake_processes, monkeypatch, capsys, github):
    now, sleeps = fake_clock(monkeypatch)
    monkeypatch.setenv("VERI_TOOL_RETRY_SLEEP", "10")
    monkeypatch.setenv("VERI_TOOL_FAST_WAIT", "30")
    monkeypatch.setenv("VERI_TOOL_SLOW_SLEEP", "50")
    monkeypatch.setenv("VERI_TOOL_WAIT", "100")
    fake = fake_missing_gh(fake_processes)

    with pytest.raises(github.NoAnswer):
        github.gh_api("repos/{owner}/{repo}/issues/7")

    assert sleeps == [10, 10, 10, 50, 50]
    assert len(fake.argvs) == 6
    assert now[0] == 1130.0
    err_lines = capsys.readouterr().err.splitlines()
    assert err_lines and all("gh" in line for line in err_lines)


def test_gh_that_runs_and_fails_is_not_waited_on_and_its_exit_code_reaches_the_caller_unchanged_2097(fake_processes, monkeypatch, capsys, github):
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    fake = fake_gh(fake_processes, {("gh", "api", "repos/{owner}/{repo}/issues/7"): (4, "", "")})

    run = github.gh_api("repos/{owner}/{repo}/issues/7")

    assert run.returncode == 4
    assert sleeps == []
    assert len(fake.argvs) == 1
    assert capsys.readouterr().err == ""


def test_gh_never_found_on_path_gives_up_once_veri_tool_wait_seconds_of_clock_have_passed_though_the_sleeps_asked_for_sum_to_less_2097(fake_processes, monkeypatch, capsys, github):
    now = [1000.0]
    sleeps = []

    def slow_sleep(seconds):
        assert len(sleeps) < 200, "still waiting after %d sleeps" % len(sleeps)
        sleeps.append(seconds)
        now[0] += 2 * seconds

    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", slow_sleep)
    monkeypatch.setenv("VERI_TOOL_RETRY_SLEEP", "10")
    monkeypatch.setenv("VERI_TOOL_FAST_WAIT", "30")
    monkeypatch.setenv("VERI_TOOL_SLOW_SLEEP", "50")
    monkeypatch.setenv("VERI_TOOL_WAIT", "100")
    fake = fake_missing_gh(fake_processes)

    with pytest.raises(github.NoAnswer):
        github.gh_api("repos/{owner}/{repo}/issues/7")

    assert sleeps == [10, 10, 50]
    assert len(fake.argvs) == 4
    assert now[0] == 1140.0
    err_lines = capsys.readouterr().err.splitlines()
    assert err_lines and all("gh" in line for line in err_lines)


_INTERVALS = ("VERI_TOOL_RETRY_SLEEP", "VERI_TOOL_SLOW_SLEEP")


_LIMITS = ("VERI_TOOL_FAST_WAIT", "VERI_TOOL_WAIT")


def clear_tool_wait_tunables(monkeypatch):
    """Unset the four tool-wait tunables, so a case sees only the ones it sets."""
    for tunable in _INTERVALS + _LIMITS:
        monkeypatch.delenv(tunable, raising=False)


@pytest.mark.parametrize("name, value", [
    (name, value)
    for name in _INTERVALS + _LIMITS
    for value in (("0", "-1", "abc", "1.5", "inf", "") if name in _INTERVALS else ("-1", "abc", "1.5", "inf", ""))
])
def test_gh_never_found_on_path_with_an_invalid_tool_wait_tunable_is_a_no_answer_at_once_naming_the_variable_and_value_2097(fake_processes, monkeypatch, capsys, github, name, value):
    _, sleeps = fake_clock(monkeypatch)
    clear_tool_wait_tunables(monkeypatch)
    monkeypatch.setenv(name, value)
    fake = fake_missing_gh(fake_processes)

    with pytest.raises(github.NoAnswer):
        github.gh_api("repos/{owner}/{repo}/issues/7")

    assert sleeps == []
    assert len(fake.argvs) == 1
    err_lines = capsys.readouterr().err.splitlines()
    assert any(name in line and repr(value) in line for line in err_lines)


def test_gh_missing_from_path_with_veri_tool_fast_wait_0_is_accepted_and_waits_at_the_slow_interval_2097(fake_processes, monkeypatch, capsys, github):
    _, sleeps = fake_clock(monkeypatch)
    clear_tool_wait_tunables(monkeypatch)
    monkeypatch.setenv("VERI_TOOL_FAST_WAIT", "0")
    fake = fake_missing_gh(fake_processes, misses=1)

    run = github.gh_api("repos/{owner}/{repo}/issues/7")

    assert (run.returncode, run.stdout) == (0, '{"number":7}')
    assert sleeps == [900]
    assert len(fake.argvs) == 2
    assert "VERI_TOOL_FAST_WAIT" not in capsys.readouterr().err


def test_gh_never_found_on_path_with_veri_tool_wait_0_is_accepted_and_gives_up_at_the_first_miss_naming_gh_2097(fake_processes, monkeypatch, capsys, github):
    _, sleeps = fake_clock(monkeypatch)
    clear_tool_wait_tunables(monkeypatch)
    monkeypatch.setenv("VERI_TOOL_WAIT", "0")
    fake = fake_missing_gh(fake_processes)

    with pytest.raises(github.NoAnswer):
        github.gh_api("repos/{owner}/{repo}/issues/7")

    assert sleeps == []
    assert len(fake.argvs) == 1
    err_lines = capsys.readouterr().err.splitlines()
    assert err_lines and all("gh" in line and "VERI_TOOL_WAIT" not in line for line in err_lines)


def test_gh_never_found_on_path_with_veri_tool_wait_08_reads_8_decimal_seconds_and_gives_up_only_once_8s_of_clock_have_passed_naming_gh_2132(fake_processes, monkeypatch, capsys, github):
    now, sleeps = fake_clock(monkeypatch)
    clear_tool_wait_tunables(monkeypatch)
    monkeypatch.setenv("VERI_TOOL_RETRY_SLEEP", "2")
    monkeypatch.setenv("VERI_TOOL_FAST_WAIT", "100")
    monkeypatch.setenv("VERI_TOOL_SLOW_SLEEP", "2")
    monkeypatch.setenv("VERI_TOOL_WAIT", "08")
    fake = fake_missing_gh(fake_processes)

    with pytest.raises(github.NoAnswer):
        github.gh_api("repos/{owner}/{repo}/issues/7")

    assert (sleeps, len(fake.argvs), now[0]) == ([2, 2, 2, 2], 5, 1008.0)
    err_lines = capsys.readouterr().err.splitlines()
    assert err_lines and all("gh" in line and "VERI_TOOL_WAIT" not in line for line in err_lines)


@pytest.mark.parametrize("name, env", [
    ("VERI_TOOL_RETRY_SLEEP", {}),
    ("VERI_TOOL_SLOW_SLEEP", {"VERI_TOOL_FAST_WAIT": "0"}),
])
def test_gh_missing_from_path_with_an_interval_tunable_of_1_is_accepted_and_waits_1s_2097(fake_processes, monkeypatch, capsys, github, name, env):
    _, sleeps = fake_clock(monkeypatch)
    clear_tool_wait_tunables(monkeypatch)
    for var, value in {**env, name: "1"}.items():
        monkeypatch.setenv(var, value)
    fake = fake_missing_gh(fake_processes, misses=1)

    run = github.gh_api("repos/{owner}/{repo}/issues/7")

    assert (run.returncode, run.stdout) == (0, '{"number":7}')
    assert sleeps == [1]
    assert len(fake.argvs) == 2
    assert name not in capsys.readouterr().err

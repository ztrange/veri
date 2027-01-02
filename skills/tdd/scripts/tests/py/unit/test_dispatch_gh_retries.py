"""In-process cases for veri/dispatch.py: queue and pull reads that fail, are retried or wait for a rate limit reset."""
import importlib

import pytest
from dispatch_support import (
    _REAL,
    _overlap_case,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_writes_the_stderr_of_an_unreadable_queue_and_exits_2_when_solvable_issues_fails_without_a_rate_limit(
        monkeypatch, tmp_path, run_cli, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("gh: boom\n")

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", lambda: (_ for _ in ()).throw(_StopWaiting), raising=False)

    code, out, err = run_cli(dispatch, ["--target", "1"])

    assert (code, out, err, launches) == (2, "", "gh: boom\n", [])


def test_main_with_a_rate_limited_queue_read_waits_for_the_reported_reset_making_no_queue_read_meanwhile_then_reads_again(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    now = [1000]
    reset = 1025
    reads = []
    launches = []

    def solvable():
        reads.append(now[0])
        if now[0] < reset:
            raise dispatch.watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")
        return ["12"]

    def wait():
        if launches:
            raise _StopWaiting
        now[0] += 10

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-07T10:30:00", raising=False)
    monkeypatch.setattr(dispatch, "clock", lambda: now[0])
    monkeypatch.setattr(dispatch.watch_runs.time, "time", lambda: now[0])
    monkeypatch.setattr(dispatch.watch_runs.github, "rate_limit_reset", lambda run: reset)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "2"])
    except _StopWaiting:
        code = None

    assert (reads, launches, code) == ([1000, 1030], ["12"], None)


def test_main_reads_the_queue_and_proceeds_when_the_graphql_adapters_first_gh_call_fails_with_an_http_503_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch):
    import subprocess
    (tmp_path / ".tdd").mkdir()
    gh_calls = []
    waits = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) == 1:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout="[]", stderr="")

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, waits, capsys.readouterr().err) == (None, [1], "")


def test_main_goes_on_to_launch_when_the_rest_adapters_issue_read_fails_once_with_an_http_503_then_answers_issue_3651(
        monkeypatch, tmp_path, dispatch):
    import subprocess
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, lambda: {})
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    gh_calls = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) == 1:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout='{"body": "Edits `a.py`.", "labels": []}', stderr="")

    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_reads_the_queue_and_proceeds_when_the_graphql_adapters_gh_calls_fail_with_an_http_503_four_times_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch):
    import subprocess
    (tmp_path / ".tdd").mkdir()
    gh_calls = []
    waits = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) <= 4:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout="[]", stderr="")

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, waits, capsys.readouterr().err) == (None, [1], "")


def test_main_exits_2_naming_the_http_status_when_every_gh_call_fails_with_an_http_503_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch):
    import subprocess
    (tmp_path / ".tdd").mkdir()

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        return subprocess.CompletedProcess(
            argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")

    def wait():
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, "503" in capsys.readouterr().err) == (2, True)


@pytest.mark.parametrize("failures, expected_code", [(12, None), (13, 2)])
def test_main_retries_a_gh_read_failing_with_an_http_503_twelve_times_and_gives_up_at_thirteen_issue_3651(
        monkeypatch, tmp_path, capsys, dispatch, failures, expected_code):
    import subprocess
    (tmp_path / ".tdd").mkdir()
    gh_calls = []

    def gh(argv, *args, **kw):
        assert argv[0] == "gh"
        gh_calls.append(list(argv))
        if len(gh_calls) <= failures:
            return subprocess.CompletedProcess(
                argv, 1, stdout="", stderr="HTTP 503: No server is currently available to service your request\n")
        return subprocess.CompletedProcess(argv, 0, stdout="[]", stderr="")

    def wait():
        raise _StopWaiting

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(dispatch.github.subprocess, "run", gh)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, "503" in capsys.readouterr().err) == (expected_code, expected_code == 2)


def test_main_waits_for_the_reset_and_reads_the_pull_again_when_the_pr_state_read_of_a_finished_queued_merge_is_rate_limited_with_a_403_issue_3747(
        monkeypatch, tmp_path, run_cli, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    now = [1000]
    reset = 1025
    reads = []
    listings = [[url], []]
    waits = []

    def gh_api(path, *args, **kwargs):
        reads.append(now[0])
        if len(reads) == 1:
            raise dispatch.github.NoAnswer("", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        return types.SimpleNamespace(stdout=json.dumps({"merged": False, "state": "closed"}))

    def wait():
        waits.append(1)
        now[0] += 10
        if len(waits) > 20:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "time", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: reset)
    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    code, out, err = run_cli(dispatch, ["--target", "1"])

    assert (code, out, len(reads), reads[-1] >= reset, "NoAnswer" in err) == (
        0, f"merge-failed {url}\n", 2, True, False)


def test_pr_state_raises_no_answer_after_one_read_and_waits_for_no_reset_when_the_pull_read_is_refused_without_a_rate_limit_issue_3747(
        monkeypatch, dispatch):
    reads = []
    sleeps = []

    def gh_api(path, *args, **kwargs):
        reads.append(path)
        raise dispatch.github.NoAnswer("", "gh: Resource not accessible by integration (HTTP 403)\n")

    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: 10 ** 12)
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: sleeps.append(seconds))

    with pytest.raises(dispatch.github.NoAnswer):
        dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (len(reads), sleeps) == (1, [])


_LIMITED_403 = "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n"


def _limited_pull_then_answer(monkeypatch, dispatch, *, now, reset, limited_reads):
    """pr_state's pull read refused as rate-limited <limited_reads> times, then answering; time.sleep refuses a negative."""
    import json
    import types

    reads = []
    sleeps = []

    def gh_api(path, *args, **kwargs):
        reads.append(path)
        if len(reads) <= limited_reads:
            raise dispatch.github.NoAnswer("", _LIMITED_403)
        return types.SimpleNamespace(stdout=json.dumps({"merged": True, "state": "closed"}))

    def sleep(seconds):
        if seconds < 0:
            raise ValueError("sleep length must be non-negative")
        sleeps.append(seconds)

    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: reset)
    monkeypatch.setattr(dispatch.time, "time", lambda: now)
    monkeypatch.setattr(dispatch.time, "sleep", sleep)
    return reads, sleeps


def test_pr_state_rereads_at_once_without_a_negative_sleep_when_the_reported_reset_is_already_past_issue_3747(
        monkeypatch, dispatch):
    reads, sleeps = _limited_pull_then_answer(monkeypatch, dispatch, now=1000, reset=990, limited_reads=1)

    state = dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (state, len(reads), sleeps) == ("MERGED", 2, [0])


def test_pr_state_raises_no_answer_not_a_type_error_when_a_rate_limited_pull_read_cannot_get_the_reset_issue_3747(
        monkeypatch, dispatch):
    reads, sleeps = _limited_pull_then_answer(monkeypatch, dispatch, now=1000, reset=None, limited_reads=1)

    with pytest.raises(dispatch.github.NoAnswer):
        dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (len(reads), sleeps) == (1, [])


def test_pr_state_raises_rate_limit_persists_after_the_refusal_budget_of_waits_instead_of_sleeping_on_issue_3747(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "2")
    reads, sleeps = _limited_pull_then_answer(monkeypatch, dispatch, now=1000, reset=1025, limited_reads=10 ** 6)

    with pytest.raises(dispatch.RateLimitPersists) as raised:
        dispatch.pr_state("https://github.com/o/r/pull/9")

    assert (len(reads), sleeps, "rate limit" in str(raised.value)) == (3, [25, 25], True)

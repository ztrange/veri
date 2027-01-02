"""In-process cases for veri/dispatch.py: failed, retried and rate-limited reads of the overlap guard."""
import importlib
import sys

import pytest
from dispatch_support import (
    _REAL,
    _overlap_case,
    _serve_pulls,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)
from veri import github_pulls


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_exits_2_naming_the_failure_and_launches_nothing_when_gh_pr_diff_of_an_open_run_draft_pr_fails_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    monkeypatch.setattr(dispatch.github.subprocess, "run",
                        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, stdout="", stderr="HTTP 502: Bad Gateway\n"))

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, "90" in err and "HTTP 502" in err) == (2, [], True)


def test_main_exits_2_naming_the_diff_read_when_gh_pr_diff_answers_http_500_on_every_read_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    monkeypatch.setattr(dispatch.github.subprocess, "run",
                        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, stdout="", stderr="HTTP 500\n"))

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, "reading https://github.com/o/r/pull/90's diff failed" in err) == (2, [], True)


def test_main_exits_2_naming_the_diff_read_after_one_read_when_gh_pr_diff_answers_http_404_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        raise dispatch.github.NoAnswer("", "HTTP 404: Not Found\n")

    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, len(reads), "reading https://github.com/o/r/pull/90's diff failed" in err) == (2, [], 1, True)


@pytest.mark.parametrize("status", ["500", "502", "503"])
def test_main_goes_on_to_launch_when_gh_pr_diff_answers_http_5xx_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch, status):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", f"HTTP {status}\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


@pytest.mark.parametrize("failures, expected", [(3, (None, ["12"], False)), (None, (2, [], True))])
def test_main_retries_a_pr_diff_read_three_times_then_exits_2_naming_it_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch, failures, expected):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if failures is None or len(reads) <= failures:
            raise dispatch.github.NoAnswer("", "HTTP 503\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    named = "reading https://github.com/o/r/pull/90's diff failed" in err
    assert (code, list(launches), named) == expected


def test_main_goes_on_to_launch_when_the_open_pr_list_read_answers_http_500_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    list_reads = []

    def open_prs(fields, **extra):
        list_reads.append(fields)
        if len(list_reads) <= 2:
            raise dispatch.github.NoAnswer("", "HTTP 500\n")
        return [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}]

    _serve_pulls(monkeypatch, dispatch, open_prs)
    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", lambda number: ["skills/tdd/SCRIPTS.md"])

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_goes_on_to_launch_when_the_issue_body_read_answers_http_500_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, lambda: {"https://github.com/o/r/pull/90": ["a.py"]})
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    reads = []

    def gh_issue_view(issue, field):
        reads.append(issue)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", "HTTP 500\n")
        return "Edits `skills/tdd/SCRIPTS.md`."

    monkeypatch.setattr(dispatch.github, "gh_issue_view", gh_issue_view)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_goes_on_to_launch_when_gh_pr_diff_fails_connecting_to_api_github_com_for_the_first_reads_then_succeeds_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", "error connecting to api.github.com\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, launches) == (None, ["12"])


def test_main_sleeps_the_vari_dispatch_retry_sleep_seconds_once_per_failed_http_500_diff_read_issue_3560(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        _REAL["run_pr_paths"])
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "7")
    sleeps = []
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: sleeps.append(seconds))
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-other"}])
    reads = []

    def gh_pr_diff_names(number):
        reads.append(number)
        if len(reads) <= 2:
            raise dispatch.github.NoAnswer("", "HTTP 500\n")
        return ["skills/tdd/SCRIPTS.md"]

    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", gh_pr_diff_names)

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (sleeps, launches) == ([7, 7], ["12"])


_RATE_LIMITED = "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n"


def _path_of(argv):
    return next(arg for arg in argv if arg.startswith("repos/"))


def _answered(argv, body, status="200 OK"):
    return "HTTP/2.0 %s\r\nContent-Type: application/json\r\n\r\n%s" % (status, body) if "-i" in argv else body


def _gh_rest(monkeypatch, dispatch, times, waits, limited_until, limited_read, reads, refusal=_RATE_LIMITED):
    """Fake gh at the process boundary over REST, handing back a refusal's stderr only to a caller that pipes it,
    as subprocess does: the open-PR list (one run draft PR changing other.py),
    issue 12's body naming dispatch.py and the PR's diff; <limited_read> is refused as rate-limited until
    <limited_until>, and every read of it is recorded in <reads>."""
    import subprocess

    def run(argv, **kw):
        if argv[:3] == ["gh", "api", "rate_limit"]:
            return subprocess.CompletedProcess(argv, 0, stdout=f"{limited_until}\n", stderr="")
        path = _path_of(argv)
        what = "diff" if "/files" in path else "list" if "/pulls" in path else "body"
        if what == limited_read and not path.endswith("page=2"):
            reads.append(times[len(waits)])
            if times[len(waits)] < limited_until:
                if kw.get("stderr") != subprocess.PIPE:
                    sys.stderr.write(refusal)
                return subprocess.CompletedProcess(argv, 1, stdout=_answered(argv, '{"message": "API rate limit exceeded"}', "403 Forbidden"),
                                                   stderr=refusal if kw.get("stderr") == subprocess.PIPE else None)
        if what == "list":
            page = '[{"number": 90, "html_url": "https://github.com/o/r/pull/90", "draft": true,' \
                   ' "head": {"ref": "tdd/80-other", "sha": "aaa", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]'
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, page if path.endswith("page=1") else "[]"), stderr="")
        if what == "diff":
            page = '[{"filename": "skills/tdd/SCRIPTS.md"}]'
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, page if path.endswith("page=1") else "[]"), stderr="")
        body = '{"body": "Change `skills/tdd/scripts/veri/dispatch.py`.", "labels": []}'
        return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, body), stderr="")

    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])


def test_main_with_a_rate_limited_pr_list_or_issue_body_read_waits_for_the_reset_then_reads_again_and_launches_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    secondary = "gh: You have exceeded a secondary rate limit. Please wait a few minutes (HTTP 403)\n"
    times = [0]
    body_reads = []
    sleeps = []
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None, waits_before_stop=1)
    _gh_rest(monkeypatch, dispatch, times, waits, 0, "none", [])
    served = dispatch.github.subprocess.run

    def run(argv, **kw):
        if argv[:3] != ["gh", "api", "rate_limit"] and "/pulls" not in _path_of(argv):
            body_reads.append(argv)
            if len(body_reads) <= 2:
                return subprocess.CompletedProcess(argv, 1, stdout=_answered(argv, "", "403 Forbidden"), stderr=secondary)
        return served(argv, **kw)

    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", sleeps.append)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, len(body_reads), launches) == (None, 3, ["12"])


@pytest.mark.parametrize("failed_read, named", [("list", "the open PR list"), ("body", "issue 12's body")])
def test_main_exits_2_naming_a_failed_pr_list_or_issue_body_read_and_launches_nothing_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch, failed_read, named):
    times = [0, 50]
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None,
                                    waits_before_stop=len(times))
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    _gh_rest(monkeypatch, dispatch, times, waits, 100, failed_read, [], refusal="gh: HTTP 502: Bad Gateway\n")

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, f"reading {named} failed: gh: HTTP 502: Bad Gateway" in err) == (2, [], True)


@pytest.mark.parametrize("limited_read, named, gh_reads", [
    ("list", "the open PR list", 2), ("diff", "https://github.com/o/r/pull/90's diff", 2),
    ("body", "issue 12's body", 4)])
def test_main_exits_2_naming_a_pr_list_diff_or_issue_body_read_still_rate_limited_past_the_refusal_budget_issue_3582(
        monkeypatch, capsys, tmp_path, dispatch, limited_read, named, gh_reads):
    times = list(range(0, 100000, 61))
    reads = []
    sleeps = []
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None,
                                    waits_before_stop=len(times) - 1)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "1")
    monkeypatch.setenv("VERI_GH_REFUSAL_SLEEP", "0")
    _gh_rest(monkeypatch, dispatch, times, waits, 10 ** 9, limited_read, reads)
    monkeypatch.setattr(dispatch.github.time, "sleep", sleeps.append)
    monkeypatch.setattr(dispatch.watch_runs.github, "rate_limit_reset", lambda run: times[len(waits)] + 30)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    err = capsys.readouterr().err
    assert (code, launches, len(reads), f"reading {named} failed" in err) == (2, [], gh_reads, True)


def test_main_skips_an_overlap_read_through_the_rest_pr_shape_naming_its_html_url_and_rereads_the_diff_when_its_head_sha_changes_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    import subprocess
    path = "skills/tdd/scripts/veri/dispatch.py"
    times = [0, 70]
    diff_reads = []
    launches, waits = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None,
                                    waits_before_stop=len(times), notified=["queue-blocked https://github.com/o/r/pull/90"])

    def run(argv, **kw):
        path_read = _path_of(argv)
        if "/files" in path_read:
            if path_read.endswith("page=1"):
                diff_reads.append(times[len(waits)])
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, '[{"filename": "%s"}]' % path if path_read.endswith("page=1") else "[]"), stderr="")
        if "/pulls" in path_read:
            sha = "aaa" if times[len(waits)] < 70 else "bbb"
            page = '[{"number": 90, "html_url": "https://github.com/o/r/pull/90", "draft": true,' \
                   ' "head": {"ref": "tdd/80-other", "sha": "%s", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]' % sha
            return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, page if path_read.endswith("page=1") else "[]"), stderr="")
        return subprocess.CompletedProcess(argv, 0, stdout=_answered(argv, '{"body": "Change `%s`.", "labels": []}' % path), stderr="")

    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, diff_reads, capsys.readouterr().out) == (
        [], [0, 70], f"skip 12 {path} https://github.com/o/r/pull/90\n")

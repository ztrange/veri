"""In-process cases for veri/wait_ci.py: failed reads of the checks, their retries and the backoff between them."""
import importlib
import json

import pytest
from wait_ci_support import (
    COMMITS,
    FULL_SHA,
    OPEN_PULL,
    PR,
    PULL,
    UNREACHABLE,
    UNREADABLE,
    check_run,
    make_fake_processes,
    served,
    sha_bodies,
)

from process_fakes import HANGS


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_counts_a_failed_read_of_the_checks_as_one_pending_poll_and_reads_again_issue_1553(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def refused(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 2:
                return (1, "", "gh: HTTP 500: Internal Server Error\n")

    served(fake_processes, bodies, refused)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "1800", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 3)


def test_main_exits_2_naming_the_checks_only_after_three_consecutive_failed_reads_issue_1553(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def refused(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            return (1, "", "")

    served(fake_processes, bodies, refused)
    code, _, err = run_cli(wait_ci, [PR, "1800", "0", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads), err) == (
        2, 3, f"wait-ci.sh: could not read the checks of {FULL_SHA}\n")


def test_main_keeps_reading_through_http_5xx_failures_until_the_deadline_passes_then_exits_2_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("600\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    status_reads = []

    def unavailable(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, bodies, unavailable)
    code, _, err = run_cli(wait_ci, [PR, "1800", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads) > 3, err.endswith(
        f"wait-ci.sh: could not read the checks of {FULL_SHA}\n")) == (2, True, True)


def test_main_returns_the_answer_of_a_read_that_succeeds_after_more_than_three_http_429_failures_before_the_deadline_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def rate_limited_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: HTTP 429: Too Many Requests\n")

    served(fake_processes, bodies, rate_limited_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 6)


def test_main_returns_the_answer_of_a_read_that_succeeds_after_more_than_three_http_403_rate_limit_failures_before_the_deadline_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def limited_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    served(fake_processes, bodies, limited_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 6)


def backoff_run(wait_ci, fake_processes, run_cli, work, env, fails, clock=None):
    """Runs wait-ci over a status endpoint that answers HTTP 503 on its <fails> -numbered reads,
    pending on the others until the last; answers (code, sleeps, status reads)."""
    (work / ".tdd").mkdir(parents=True, exist_ok=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    if not mark.exists():
        mark.write_text("6000\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    green = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    reads, sleeps, ticks, pulled = [], [], [], []

    def answer(line):
        if line == f"{COMMITS}/status":
            reads.append(line)
            if len(reads) in fails:
                return (1, "", "gh: HTTP 503: Service Unavailable\n")
        return (green if len(reads) >= final_read else pending).get(line)

    final_read = max(fails)

    def recording(inner):
        def spy(line, **kwargs):
            if line.startswith("sleep "):
                sleeps.append(float(line.split()[1]))
            if line == PULL:
                pulled.append(1)
            if clock is not None and line == "date +%s" and pulled:
                ticks.append(1)
                return 0, f"{clock[min(len(ticks) - 1, len(clock) - 1)]}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    served(recording, {}, answer)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env=env, cwd=work)
    return code, sleeps, len(reads)


def test_main_doubles_its_wait_from_the_poll_interval_per_consecutive_unread_read_by_default_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "3"}, fails={1, 2, 3, 4})

    assert (code, sleeps, reads) == (0, [3.0, 6.0, 12.0, 24.0], 5)


def test_main_caps_one_backoff_sleep_at_60_seconds_issue_3089(tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "40"}, fails={1, 2, 3, 4})

    assert (code, sleeps, reads) == (0, [40.0, 60.0, 60.0, 60.0], 5)


def test_main_sleeps_the_poll_interval_flat_between_retries_when_the_backoff_is_0_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "3", "VERI_CI_RETRY_BACKOFF": "0"}, fails={1, 2, 3, 4})

    assert (code, sleeps, reads) == (0, [3.0, 3.0, 3.0, 3.0], 5)


def test_main_restarts_its_backoff_at_the_poll_interval_after_a_read_that_succeeds_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "3"}, fails={1, 2, 4})

    assert (code, sleeps, reads) == (0, [3.0, 6.0, 3.0, 3.0], 5)


def test_main_ends_with_2_at_the_very_second_of_its_deadline_and_retries_one_second_before_it_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("1000\n")
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, work,
                                      {"VERI_POLL": "0"}, fails=set(range(1, 99)), clock=[999, 1000])

    assert (code, reads) == (2, 4)


def test_main_refuses_a_ci_retry_backoff_other_than_0_1_or_empty_with_2_naming_the_value_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    observed = []
    for value in ("abc", "2", "-1", "1.5"):
        calls = fake_processes(lambda line, **_: (0, "", ""))
        code, _, err = run_cli(wait_ci, [PR, "60", "60", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_RETRY_BACKOFF": value}, cwd=work)
        observed.append((code, err, calls))

    assert observed == [(2, "wait-ci.sh: VERI_CI_RETRY_BACKOFF '%s' is not 0 or 1\n" % value, [])
                        for value in ("abc", "2", "-1", "1.5")]


def test_main_retries_http_5xx_reads_from_its_first_call_with_no_deadline_mark_written_beforehand_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def unavailable_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, bodies, unavailable_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads), (work / ".tdd" / f"ci-deadline-{FULL_SHA}").exists()) == (0, 6, True)


def test_main_exits_2_naming_the_checks_on_the_first_read_failing_with_an_http_404_without_retrying_or_sleeping_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    status_reads = []
    sleeps = []

    def missing(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            return (1, "", "gh: Not Found (HTTP 404)\n")

    def recording(answer):
        def spy(line, **kwargs):
            if line.startswith("sleep "):
                sleeps.append(line)
            return answer(line, **kwargs)
        fake_processes(spy)

    served(recording, bodies, missing)
    code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads), sleeps, err.endswith(
        f"wait-ci.sh: could not read the checks of {FULL_SHA}\n")) == (2, 1, [], True)


def test_main_resets_the_failed_read_count_on_a_successful_poll_so_alternating_failures_never_end_the_wait_issue_1553(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    green = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    polls = []

    def alternating(line):
        if line == f"{COMMITS}/check-runs?page=1":
            polls.append(line)
        body = (green if len(polls) >= 7 else pending).get(line)
        if line == f"{COMMITS}/status" and len(polls) in (1, 3, 5):
            return (1, "", "gh: HTTP 500: Internal Server Error\n")
        return body

    served(fake_processes, {}, alternating)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "1800", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(polls)) == (0, 7)


def test_main_reads_an_empty_ci_retry_backoff_and_an_empty_no_run_wait_as_their_defaults_not_as_refusals(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[]], [], "pending")
    bodies[PULL] = json.dumps(dict(json.loads(OPEN_PULL), mergeable=True))
    clock, later, slept, unread, readied = {"now": 0}, [599, 600, 601], [], [UNREACHABLE, UNREACHABLE], []

    def answer(line, **kwargs):
        if line == "date +%s":
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            slept.append(line.removeprefix("sleep "))
            if slept[-1] not in ("5", "10"):
                clock["now"] = later.pop(0)
            return 0, "", ""
        if line == "gh api repos/{owner}/{repo}/pulls/1 -q .node_id":
            readied.append(clock["now"])
            return 0, "", ""
        if line == f"{COMMITS}/status" and unread:
            return unread.pop()
        body = bodies.get(line, (1, "", f"unexpected: {line}\n"))
        return (0, body, "") if isinstance(body, str) else body

    fake_processes(answer)
    code, _, _ = run_cli(wait_ci, [PR, "601", "2000", FULL_SHA],
                         env={"VERI_POLL": "5", "VERI_CI_POLL": "300", "VERI_CI_CEILING": "2000", "VERI_CI_ON_PR": "1",
                              "VERI_CI_RETRY_BACKOFF": "", "VERI_CI_NO_RUN_WAIT": ""}, cwd=work)

    assert (code, slept, sorted(set(readied))) == (3, ["5", "10", "300", "2", "1"], [600])


def test_main_with_every_pr_read_timing_out_exits_2_naming_the_pr_once_its_deadline_has_passed_never_3_3983(
        tmp_path, wait_ci, fake_processes, run_cli):
    """Each `gh api` read of the pull never returns; the clock (`date +%s`) moves 1000 s per read, past the 120 s deadline."""
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    clock = []

    def answer(line, **kwargs):
        if line == "date +%s":
            clock.append(1000 * len(clock))
            return 0, f"{clock[-1]}\n", ""
        if line == PULL:
            return HANGS
        return 0, "", ""

    fake_processes(answer)
    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_GH_TIMEOUT": "5"}, cwd=work)

    timed_out = "gh api repos/o/r/pulls/1: no answer after 5s (VERI_GH_TIMEOUT)\n"
    assert (code, out, err) == (2, "", timed_out * 3 + UNREADABLE)


def test_main_starts_its_retry_backoff_at_ver_poll_not_ver_ci_poll_issue_6302(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_CI_POLL": "7", "VERI_POLL": "3"}, fails={1, 2})

    assert (code, sleeps, reads) == (0, [3.0, 6.0], 3)

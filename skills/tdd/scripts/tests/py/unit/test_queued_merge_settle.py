"""veri/queued_merge.py's settle window in-process: the rereads of the PR after the merge call, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    ARGV,
    MERGE_SHA,
    cleaned,
    first,
    make_fake_processes,
    scenario,
)
from veri import queued_merge

from conftest import queued_merge_read


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_3500_queued_merge_whose_merge_call_fails_and_never_lands_holds_the_lock_through_the_settle_reads_and_releases_it_exactly_once_after_the_last(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("pulls/7/merge",))

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    put = first(calls, "pulls/7/merge")
    reads = [i for i, c in enumerate(calls) if i > put and c.endswith("gh api repos/o/r/pulls/7")]
    released = [i for i, c in enumerate(calls) if c.startswith("merge-lock.sh release")]
    assert (code, "--keep" in calls[put], len(reads), len(released), bool(reads) and released[-1:] > reads[-1:]) == (
        1, True, 3, 1, True)


def test_3500_queued_merge_whose_merge_call_fails_while_the_pr_still_reads_open_rereads_it_across_the_settle_window_then_exits_with_the_merge_calls_own_code_with_nothing_cleaned(fake_processes, run_cli):
    def failing_with_4(answer):
        def wrapped(line, **kw):
            if "pulls/7/merge" in line:
                return 4, "", "HTTP 502"
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(failing_with_4)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    put = first(calls, "pulls/7/merge")
    rereads = [c for c in calls[put + 1:] if c.endswith("gh api repos/o/r/pulls/7")]
    assert (code, len(rereads), cleaned(calls)) == (4, 3, [])


def test_3500_queued_merge_under_the_auto_driver_whose_gh_pr_merge_and_rest_put_both_fail_while_the_pr_still_reads_open_exits_1_releasing_the_lock_once_after_the_settle_reads_and_nothing_cleaned(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("pr merge", "pulls/7/merge"))

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "auto", "VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    put = first(calls, "PUT")
    reads = [i for i, c in enumerate(calls) if put is not None and i > put and c.endswith("gh api repos/o/r/pulls/7")]
    released = [i for i, c in enumerate(calls) if c.startswith("merge-lock.sh release")]
    assert (code, "--keep" in calls[put], len(reads), len(released), bool(reads) and released[-1:] > reads[-1:], cleaned(calls)) == (
        1, True, 2, 1, True, [])


def test_3500_queued_merge_whose_first_fetch_fails_exits_1_through_the_releasing_gate_and_makes_no_merge_call(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("fetch origin",))

    code, _, _ = run_cli(queued_merge, ARGV)

    fetches = [c for c in calls if c.endswith("fetch origin")]
    assert (code, ["--keep" in c for c in fetches], [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]) == (1, [False], [])


def test_3500_queued_merge_whose_pr_reads_merged_on_a_reread_after_a_failed_merge_call_keeps_that_answer_when_a_later_read_would_say_open(fake_processes, run_cli):
    landed = []
    reads = []

    def landing(answer):
        def wrapped(line, **kw):
            if "pulls/7/merge" in line:
                landed.append(line)
                return 1, "", "502 Bad Gateway"
            if landed and line.endswith("gh api repos/o/r/pulls/7"):
                reads.append(line)
                if len(reads) == 1:
                    return 0, json.dumps({"merged": True, "merge_commit_sha": MERGE_SHA}), ""
                return 0, json.dumps({"state": "open", "merged": False}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(landing)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_SLEEP": "0"})

    assert (code, len(cleaned(calls)), len(reads)) == (0, 3, 1)


def test_3500_queued_merge_whose_pr_reads_open_on_the_first_reread_after_a_failed_merge_call_but_merged_on_a_later_one_within_the_settle_reads_exits_0_and_cleans_up(fake_processes, run_cli):
    landed = []
    reads = []

    def landing(answer):
        def wrapped(line, **kw):
            if "pulls/7/merge" in line:
                landed.append(line)
                return 1, "", "502 Bad Gateway"
            if landed and line.endswith("gh api repos/o/r/pulls/7"):
                reads.append(line)
                if len(reads) < 3:
                    return 0, json.dumps({"state": "open", "merged": False}), ""
                return 0, json.dumps({"merged": True, "merge_commit_sha": MERGE_SHA}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(landing)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "5", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert (code, len(cleaned(calls)), len(reads)) == (0, 3, 3)


def settling(fake_processes, merge_code, answers):
    """A merge call exiting <merge_code>, then the PR reads after it answering <answers> in order (the last repeats):
    "fail" a read that gets no answer, "open" one that answers unmerged, "merged" one that answers merged."""
    after = []
    bodies = {"open": json.dumps({"state": "open", "merged": False}),
              "merged": json.dumps({"merged": True, "merge_commit_sha": MERGE_SHA})}

    def wrapped(answer):
        def inner(line, **kw):
            if "pulls/7/merge" in line:
                after.append(line)
                return merge_code, "", "" if merge_code == 0 else "gh: HTTP 502"
            if after and line.endswith("gh api repos/o/r/pulls/7"):
                read = answers[min(len(after) - 1, len(answers) - 1)]
                after.append(line)
                return (1, "", "gh: HTTP 502") if read == "fail" else (0, bodies[read], "")
            return answer(line, **kw)
        return fake_processes(inner)

    return scenario(wrapped)


def test_3979_queued_merge_whose_merge_call_exits_0_and_whose_first_read_gets_no_answer_but_the_second_reads_merged_exits_0_tagged_and_cleaned_up(fake_processes, run_cli):
    calls = settling(fake_processes, 0, ["fail", "merged"])

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_SLEEP": "0"})

    assert (code, len(cleaned(calls))) == (0, 3)


def test_3979_queued_merge_whose_merge_call_exits_0_and_whose_window_gets_no_answer_exits_2_saying_so_releases_the_lock_once_and_cleans_nothing(fake_processes, run_cli):
    calls = settling(fake_processes, 0, ["fail"])

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "merge call succeeded" in err and "could not be read" in err, len(released), cleaned(calls)) == (2, True, 1, [])


def test_3979_queued_merge_whose_merge_call_exits_0_and_whose_reads_answer_and_never_say_merged_exits_1_releasing_the_lock_once_after_the_window(fake_processes, run_cli):
    calls = settling(fake_processes, 0, ["fail", "open"])

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    reads = [i for i, c in enumerate(calls) if i > first(calls, "pulls/7/merge") and c.endswith("gh api repos/o/r/pulls/7")]
    released = [i for i, c in enumerate(calls) if c.startswith("merge-lock.sh release")]
    assert (code, len(reads), len(released), released[-1:] > reads[-1:], cleaned(calls)) == (1, 3, 1, True, [])


def test_3979_queued_merge_whose_merge_call_exits_non_zero_and_whose_window_gets_no_answer_exits_2_releasing_the_lock_once(fake_processes, run_cli):
    calls = settling(fake_processes, 1, ["fail"])

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, len(released), cleaned(calls)) == (2, 1, [])


def test_3979_queued_merge_whose_merge_call_exits_non_zero_and_whose_window_answered_unmerged_before_a_failed_read_exits_with_the_calls_code_releasing_the_lock_once(fake_processes, run_cli):
    calls = settling(fake_processes, 4, ["open", "fail"])

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, len(released), cleaned(calls)) == (4, 1, [])


def test_3500_queued_merge_with_no_settle_tunables_set_rereads_an_open_pr_ten_times_each_after_a_three_second_wait(fake_processes, run_cli, monkeypatch):
    calls = scenario(fake_processes, fail=("pulls/7/merge",))
    waits = []
    monkeypatch.setattr(queued_merge_read("time"), "sleep", waits.append)

    code, _, _ = run_cli(queued_merge, ARGV)

    put = first(calls, "pulls/7/merge")
    rereads = [c for c in calls[put + 1:] if c.endswith("gh api repos/o/r/pulls/7")]
    assert (code, len(rereads), waits, cleaned(calls)) == (1, 10, [3.0] * 10, [])


def test_queued_merge_with_empty_settle_tunables_rereads_an_open_pr_ten_times_each_after_a_three_second_wait(fake_processes, run_cli, monkeypatch):
    calls = scenario(fake_processes, fail=("pulls/7/merge",))
    waits = []
    monkeypatch.setattr(queued_merge_read("time"), "sleep", waits.append)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "", "VERI_MERGE_SETTLE_SLEEP": ""})

    put = first(calls, "pulls/7/merge")
    rereads = [c for c in calls[put + 1:] if c.endswith("gh api repos/o/r/pulls/7")]
    assert (code, len(rereads), waits, cleaned(calls)) == (1, 10, [3.0] * 10, [])


def test_queued_merge_with_an_empty_fetch_retry_sleep_waits_one_second_between_fetches(fake_processes, run_cli, monkeypatch):
    seen = {"cat-file": 0}
    waits = []

    def lag(answer):
        def lagging(line, **kwargs):
            if "cat-file -e" in line:
                seen["cat-file"] += 1
                return (1, "", "") if seen["cat-file"] == 1 else (0, "", "")
            return answer(line, **kwargs)
        return fake_processes(lagging)

    scenario(lag)
    monkeypatch.setattr(queued_merge_read("time"), "sleep", waits.append)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_FETCH_RETRY_SLEEP": ""})

    assert (code, waits) == (0, [1.0])


@pytest.mark.parametrize("env, named", [
    ({"VERI_MERGE_SETTLE_READS": "many"}, "VERI_MERGE_SETTLE_READS"),
    ({"VERI_MERGE_SETTLE_SLEEP": "soon"}, "VERI_MERGE_SETTLE_SLEEP"),
    ({"VERI_MERGE_SETTLE_READS": "0"}, "VERI_MERGE_SETTLE_READS"),
    ({"VERI_MERGE_SETTLE_SLEEP": "-1"}, "VERI_MERGE_SETTLE_SLEEP"),
    ({"VERI_MERGE_SETTLE_SLEEP": "inf"}, "VERI_MERGE_SETTLE_SLEEP"),
    ({"VERI_MERGE_SETTLE_SLEEP": "nan"}, "VERI_MERGE_SETTLE_SLEEP"),
])
def test_3979_queued_merge_refuses_a_settle_tunable_it_cannot_use_with_2_naming_it_before_any_lock_or_gh_call(fake_processes, run_cli, env, named):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ARGV, env=env)

    assert (code, named in err, calls) == (2, True, [])

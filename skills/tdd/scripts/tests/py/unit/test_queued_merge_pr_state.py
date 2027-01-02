"""veri/queued_merge.py's read of the PR before the rebase in-process, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    ARGV,
    MERGE_SHA,
    PR,
    make_fake_processes,
    scenario,
)
from veri import queued_merge

from conftest import queued_merge_patch


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_3500_queued_merge_of_a_pr_already_reading_merged_after_the_fetch_exits_2_naming_it_on_stderr_before_any_rebase_or_push(fake_processes, run_cli):
    def already_merged(answer):
        def wrapped(line, **kw):
            if line.endswith("gh api repos/o/r/pulls/7"):
                return 0, json.dumps({"merged": True, "merge_commit_sha": MERGE_SHA}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(already_merged)

    code, _, err = run_cli(queued_merge, ARGV)

    moved = [c for c in calls if "rebase" in c or " push " in c]
    assert (code, "merged" in err, moved) == (2, True, [])


def test_3500_queued_merge_of_a_pr_already_reading_merged_after_the_fetch_releases_the_merge_lock_once(fake_processes, run_cli):
    def already_merged(answer):
        def wrapped(line, **kw):
            if line.endswith("gh api repos/o/r/pulls/7"):
                return 0, json.dumps({"merged": True, "merge_commit_sha": MERGE_SHA}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(already_merged)

    code, _, _ = run_cli(queued_merge, ARGV)

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, len(released)) == (2, 1)


def test_3500_queued_merge_of_a_pr_reading_closed_and_unmerged_after_the_fetch_exits_2_naming_it_on_stderr_before_any_rebase_or_push(fake_processes, run_cli):
    def closed_unmerged(answer):
        def wrapped(line, **kw):
            if line.endswith("gh api repos/o/r/pulls/7"):
                return 0, json.dumps({"state": "closed", "merged": False}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(closed_unmerged)

    code, _, err = run_cli(queued_merge, ARGV)

    moved = [c for c in calls if "rebase" in c or " push " in c]
    assert (code, "closed" in err, moved) == (2, True, [])


def test_3500_queued_merge_of_a_pr_reading_closed_and_unmerged_after_the_fetch_releases_the_merge_lock_once(fake_processes, run_cli):
    def closed_unmerged(answer):
        def wrapped(line, **kw):
            if line.endswith("gh api repos/o/r/pulls/7"):
                return 0, json.dumps({"state": "closed", "merged": False}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(closed_unmerged)

    code, _, _ = run_cli(queued_merge, ARGV)

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, len(released)) == (2, 1)


def test_3500_queued_merge_of_an_open_pr_whose_head_is_already_an_ancestor_of_origin_main_releases_the_merge_lock_once(fake_processes, run_cli):
    def head_on_main(answer):
        def wrapped(line, **kw):
            if line.endswith("merge-base --is-ancestor 9999999 origin/main"):
                return 0, "", ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(head_on_main)

    code, _, _ = run_cli(queued_merge, ARGV)

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, len(released)) == (2, 1)


def test_3500_queued_merge_whose_pr_read_fails_after_the_fetch_exits_2_naming_it_on_stderr_before_any_rebase_or_push_and_frees_the_lock(fake_processes, run_cli, monkeypatch):
    queued_merge_patch(monkeypatch, "_pull", lambda repo, pr: None)

    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ARGV)

    moved = [c for c in calls if "rebase" in c or " push " in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "could not read" in err, moved, len(released)) == (2, True, [], 1)


def test_3500_queued_merge_of_an_open_pr_whose_head_is_already_an_ancestor_of_origin_main_exits_2_naming_it_on_stderr_before_any_rebase_or_push(fake_processes, run_cli):
    def head_on_main(answer):
        def wrapped(line, **kw):
            if line.endswith("merge-base --is-ancestor 9999999 origin/main"):
                return 0, "", ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(head_on_main)

    code, _, err = run_cli(queued_merge, ARGV)

    moved = [c for c in calls if "rebase" in c or " push " in c]
    assert (code, "9999999" in err, moved) == (2, True, [])


def test_3500_queued_merge_of_an_open_pr_whose_pull_record_carries_no_head_sha_exits_2_before_any_rebase_or_push(fake_processes, run_cli):
    def no_head(answer):
        def wrapped(line, **kw):
            if line.startswith("gh api") and "pulls/7" in line and "/merge" not in line:
                return 0, json.dumps({"state": "open", "merged": False}), ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(no_head)

    code, _, err = run_cli(queued_merge, ARGV)

    moved = [c for c in calls if "rebase" in c or " push " in c]
    refusal = "could not read the head of %s from GitHub; nothing rebased or pushed" % PR
    assert (code, refusal in err, moved) == (2, True, [])

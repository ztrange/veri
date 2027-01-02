"""veri/queued_merge.py's tag step failing in-process: a lagging merge commit, a failed push or delete of the tag, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    ARGV,
    GUARDED_DELETE,
    MERGE_SHA,
    TAG_OID,
    first,
    make_fake_processes,
    scenario,
)
from veri import queued_merge

from conftest import queued_merge_read


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


@pytest.mark.parametrize("merged, fail, named", [
    (json.dumps({"merged": True}), (), "GitHub reports no merge commit"),
    (json.dumps({"merged": True, "merge_commit_sha": None}), (), "GitHub reports no merge commit"),
    (json.dumps({"merged": True, "merge_commit_sha": "fedcba9"}), ("cat-file -e",), "not in the clone"),
])
def test_2372_queued_merge_with_no_reported_merge_commit_or_one_the_clone_lacks_cuts_no_tag_names_why_exits_2_and_frees_the_lock(
        fake_processes, run_cli, merged, fail, named):
    calls = scenario(fake_processes, merged=merged, fail=fail)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_FETCH_RETRY_SLEEP": "0"})

    tagged = [c for c in calls if " tag -a " in c or "push origin v0." in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, named in err, tagged, len(released)) == (2, True, [], 1)


def test_2695_queued_merge_whose_merge_commit_never_shows_up_after_any_fetch_names_it_lists_tag_in_the_cleanup_summary_and_exits_2(
        fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("cat-file -e",))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_FETCH_RETRY_SLEEP": "0"})

    tagged = [c for c in calls if " tag -a " in c or "push origin v0." in c]
    assert (code, "is not in the clone after a fetch" in err, "merged, but cleanup failed: tag" in err, tagged) == (
        2, True, True, [])


def test_2695_queued_merge_whose_merge_commit_is_absent_after_the_first_fetch_and_present_after_a_later_one_tags_it_pushes_the_tag_and_exits_0(
        fake_processes, run_cli):
    seen = {"cat-file": 0}

    def lagging(answer):
        def lag(line, **kwargs):
            if "cat-file -e" in line:
                seen["cat-file"] += 1
                return (1, "", "") if seen["cat-file"] == 1 else (0, "", "")
            return answer(line, **kwargs)
        return fake_processes(lag)

    calls = scenario(lagging)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_FETCH_RETRY_SLEEP": "0"})

    tags = [c for c in calls if " tag -a " in c or "push origin v0." in c]
    assert (code, tags) == (0, ["git -C /wt tag -a v0.11 -m the capability %s" % MERGE_SHA, "git -C /wt push origin v0.11"])


def test_2695_queued_merge_waits_for_fetch_retry_sleep_between_fetches_of_a_lagging_merge_commit_and_not_before_the_first(
        fake_processes, run_cli, monkeypatch):
    seen = {"cat-file": 0}
    waits = []

    def lagging(answer):
        def lag(line, **kwargs):
            if "cat-file -e" in line:
                seen["cat-file"] += 1
                return (1, "", "") if seen["cat-file"] == 1 else (0, "", "")
            return answer(line, **kwargs)
        return fake_processes(lag)

    scenario(lagging)
    monkeypatch.setattr(queued_merge_read("time"), "sleep", waits.append)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_FETCH_RETRY_SLEEP": "0.25"})

    assert (code, waits) == (0, [0.25])


def test_2695_queued_merge_whose_fetch_origin_exits_non_zero_after_the_merge_names_the_failed_fetch_and_its_exit_code_not_a_missing_commit_and_lists_tag_failed_with_exit_2(
        fake_processes, run_cli):
    merged = {"put": False}

    def broken(answer):
        def fetch(line, **kwargs):
            if "-X PUT" in line:
                merged["put"] = True
            if merged["put"] and line.endswith("fetch origin"):
                return 128, "", "fatal: unable to access"
            return answer(line, **kwargs)
        return fake_processes(fetch)

    calls = scenario(broken)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_FETCH_RETRY_SLEEP": "0"})

    tagged = [c for c in calls if " tag -a " in c or "push origin v0." in c]
    assert (code, "fetch" in err and "128" in err, "is not in the clone" in err, "merged, but cleanup failed: tag" in err, tagged) == (
        2, True, False, True, [])


def test_3981_queued_merge_whose_tag_step_raises_runs_every_later_cleanup_step_and_exits_2_with_tag_named_as_failed(fake_processes, run_cli):
    def raising(answer):
        def wrapped(line, **kwargs):
            if "tag --sort=-v:refname" in line:
                raise OSError("git vanished mid-tag")
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(raising)

    code, _, err = run_cli(queued_merge, ARGV)

    ran = [first(calls, needle) is not None for needle in (
        "push origin --delete feature", "worktree remove", "branch -D feature", "merge-lock.sh release", "pull --ff-only")]
    assert (code, "merged, but cleanup failed: tag" in err, ran) == (2, True, [True] * 5)


def test_3982_queued_merge_whose_tag_push_fails_deletes_the_local_tag_says_it_was_cut_not_published_and_removed_and_exits_2_naming_tag(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("push origin v0.11",))

    code, _, err = run_cli(queued_merge, ARGV)

    deleted = [c for c in calls if "update-ref -d" in c]
    assert (code, deleted, "v0.11 cut, not published, and removed" in err, "merged, but cleanup failed: tag" in err) == (
        2, [GUARDED_DELETE], True, True)


def test_3982_queued_merge_whose_tag_push_and_tag_delete_both_fail_names_the_failed_delete_and_exits_2_naming_tag(fake_processes, run_cli):
    scenario(fake_processes, fail=("push origin v0.11", "update-ref -d refs/tags/v0.11"))

    code, _, err = run_cli(queued_merge, ARGV)

    assert (code, "tag v0.11 left in the clone" in err, "and removed" in err, "merged, but cleanup failed: tag" in err) == (2, True, False, True)


def test_3984_queued_merge_deletes_an_unpublished_tag_only_while_its_ref_still_points_at_the_object_this_run_cut_and_names_a_moved_one(fake_processes, run_cli):
    def moved(answer):
        def world(line, **kwargs):
            if line == GUARDED_DELETE:
                return 1, "", "error: cannot lock ref 'refs/tags/v0.11': is at 5555555 but expected %s" % TAG_OID
            return answer(line, **kwargs)
        return fake_processes(world)

    calls = scenario(moved, fail=("push origin v0.11",))

    code, _, err = run_cli(queued_merge, ARGV)

    deletes = [c for c in calls if "update-ref -d" in c or " tag -d " in c]
    assert (code, deletes, "tag v0.11 left in the clone" in err, "and removed" in err) == (2, [GUARDED_DELETE], True, False)


def raising_on(fake_processes, needle):
    """A fake_processes for scenario whose call containing <needle> raises instead of answering."""
    def install(answer):
        def world(line, **kwargs):
            if needle in line:
                raise RuntimeError("%s blew up" % needle)
            return answer(line, **kwargs)
        return fake_processes(world)
    return install


def test_3984_queued_merge_whose_tag_push_raises_after_the_cut_deletes_the_tag_it_cut_and_says_so_exiting_2_naming_tag(fake_processes, run_cli):
    calls = scenario(raising_on(fake_processes, "push origin v0.11"))

    code, _, err = run_cli(queued_merge, ARGV)

    assert (code, first(calls, GUARDED_DELETE) is not None, "tag v0.11" in err and "removed" in err,
            "merged, but cleanup failed: tag" in err) == (2, True, True, True)


def test_3984_queued_merge_whose_guarded_tag_delete_raises_names_the_tag_left_in_the_clone_and_exits_2_naming_tag(fake_processes, run_cli):
    scenario(raising_on(fake_processes, "update-ref -d refs/tags/v0.11"), fail=("push origin v0.11",))

    code, _, err = run_cli(queued_merge, ARGV)

    assert (code, "tag v0.11 left in the clone" in err, "merged, but cleanup failed: tag" in err) == (2, True, True)


def test_3984_queued_merge_whose_cut_tag_object_cannot_be_read_still_publishes_the_tag_and_exits_0(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("rev-parse --verify refs/tags/v0.11",))

    code, _, _ = run_cli(queued_merge, ARGV)

    assert (code, first(calls, "git -C /wt push origin v0.11") is not None) == (0, True)


def test_3984_queued_merge_whose_cut_tag_object_cannot_be_read_and_whose_push_fails_leaves_the_tag_named_runs_the_cleanup_and_exits_2_naming_tag(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("rev-parse --verify refs/tags/v0.11", "push origin v0.11"))

    code, _, err = run_cli(queued_merge, ARGV)

    deletes = [c for c in calls if "update-ref -d" in c or " tag -d " in c]
    ran = [first(calls, needle) is not None for needle in (
        "push origin --delete feature", "worktree remove", "branch -D feature", "merge-lock.sh release", "pull --ff-only")]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, deletes, "tag v0.11 left in the clone: its object could not be read" in err, "merged, but cleanup failed: tag" in err,
            ran, len(released)) == (2, [], True, True, [True] * 5, 1)

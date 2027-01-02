"""veri/queued_merge.py's network timeouts in-process, every process boundary faked."""
import pytest
from queued_merge_support import (
    ARGV,
    GUARDED_DELETE,
    ORIGIN_SHA,
    PID,
    PUSHED_HEAD,
    first,
    make_fake_processes,
    scenario,
)
from veri import queued_merge

from process_fakes import HANGS


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def hanging(fake_processes, line):
    """A fake_processes for scenario whose call <line> never returns."""
    def install(answer):
        return fake_processes(lambda called, **kwargs: HANGS if called == line else answer(called, **kwargs))
    return install


@pytest.mark.parametrize("name", ["VERI_GIT_NETWORK_TIMEOUT", "VERI_GH_TIMEOUT"])
@pytest.mark.parametrize("value", ["soon", "0", "-5", "2.5", ""])
def test_3984_queued_merge_refuses_a_network_timeout_that_is_not_a_whole_number_of_at_least_1_empty_included_with_2_naming_it_before_any_lock(fake_processes, run_cli, name, value):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ARGV, env={name: value})

    assert (code, name in err, calls) == (2, True, [])


def test_3984_queued_merge_whose_fetch_origin_never_returns_ends_it_after_the_git_network_timeout_exits_2_naming_it_and_the_limit_and_releases_the_lock(fake_processes, run_cli):
    calls = scenario(hanging(fake_processes, "merge-lock.sh gate --pid %s -- git -C /wt fetch origin" % PID))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "fetch origin: no answer after 7s (VERI_GIT_NETWORK_TIMEOUT)" in err, len(released), first(calls, "rebase")) == (
        2, True, 1, None)


def test_3984_queued_merge_whose_leased_push_never_returns_ends_it_after_the_git_network_timeout_exits_2_naming_it_and_the_limit_and_keeps_the_lock(fake_processes, run_cli):
    push = "merge-lock.sh gate --keep --pid %s -- git -C /wt push --force-with-lease=feature:%s origin HEAD:refs/heads/feature" % (PID, ORIGIN_SHA)
    calls = scenario(hanging(fake_processes, push))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "HEAD:refs/heads/feature: no answer after 7s (VERI_GIT_NETWORK_TIMEOUT)" in err, "lock kept" in err,
            released, first(calls, "wait-ci.sh")) == (2, True, True, [], None)


def test_3984_queued_merge_whose_tag_push_never_returns_ends_it_after_the_git_network_timeout_as_a_failed_tag_push_and_exits_2_naming_tag(fake_processes, run_cli):
    calls = scenario(hanging(fake_processes, "git -C /wt push origin v0.11"))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "push origin v0.11: no answer after 7s (VERI_GIT_NETWORK_TIMEOUT)" in err, first(calls, GUARDED_DELETE) is not None,
            "merged, but cleanup failed: tag" in err, len(released)) == (2, True, True, True, 1)


def test_3984_queued_merge_whose_tag_push_times_out_says_the_tag_may_have_been_published_never_that_it_was_not(fake_processes, run_cli):
    scenario(hanging(fake_processes, "git -C /wt push origin v0.11"))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7"})

    assert (code, "tag v0.11 cut, may have been published" in err, "not published" in err) == (2, True, False)


def test_3984_queued_merge_whose_branch_delete_never_returns_ends_it_after_the_git_network_timeout_as_a_failed_branch_delete_and_runs_the_rest(fake_processes, run_cli):
    calls = scenario(hanging(fake_processes, "git -C /wt push origin --delete feature --force-with-lease=feature:%s" % PUSHED_HEAD))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7"})

    ran = [first(calls, needle) is not None for needle in ("worktree remove", "branch -D feature", "merge-lock.sh release", "pull --ff-only")]
    assert (code, "push origin --delete feature --force-with-lease=feature:%s: no answer after 7s (VERI_GIT_NETWORK_TIMEOUT)" % PUSHED_HEAD in err,
            "merged, but cleanup failed: branch delete" in err, ran) == (2, True, True, [True] * 4)


def test_3984_queued_merge_whose_merge_call_lands_and_never_returns_ends_it_after_the_gh_timeout_and_the_settle_window_holding_the_lock_reads_it_merged(fake_processes, run_cli):
    def landed_then_hangs(answer):
        def world(line, **kwargs):
            got = answer(line, **kwargs)
            return HANGS if "-X PUT repos/o/r/pulls/7/merge" in line else got
        return fake_processes(world)

    calls = scenario(landed_then_hangs)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GH_TIMEOUT": "5", "VERI_MERGE_SETTLE_SLEEP": "0"})

    released = [i for i, c in enumerate(calls) if c.startswith("merge-lock.sh release")]
    tagged = first(calls, " tag -a v0.11 ")
    assert (code, "pulls/7/merge -f merge_method=rebase -f sha=%s: no answer after 5s (VERI_GH_TIMEOUT)" % PUSHED_HEAD in err,
            tagged is not None, len(released), bool(released) and tagged is not None and released[0] > tagged) == (0, True, True, 1, True)


def test_3984_queued_merge_whose_fetch_after_the_merge_never_returns_ends_it_after_the_git_network_timeout_as_a_failed_fetch_and_cuts_no_tag(fake_processes, run_cli):
    calls = scenario(hanging(fake_processes, "git -C /wt fetch origin"))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7", "VERI_FETCH_RETRY_SLEEP": "0"})

    assert (code, "fetch origin: no answer after 7s (VERI_GIT_NETWORK_TIMEOUT)" in err, "merged, but cleanup failed: tag" in err,
            first(calls, " tag -a ")) == (2, True, True, None)


def test_3984_queued_merge_whose_fetch_after_the_merge_times_out_does_not_fetch_again_and_exits_2_naming_tag_the_lock_released(fake_processes, run_cli):
    calls = scenario(hanging(fake_processes, "git -C /wt fetch origin"))

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GIT_NETWORK_TIMEOUT": "7", "VERI_FETCH_RETRY_SLEEP": "0"})

    fetches = [c for c in calls if c == "git -C /wt fetch origin"]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, fetches, "merged, but cleanup failed: tag" in err, len(released)) == (2, ["git -C /wt fetch origin"], True, 1)

"""veri/queued_merge.py in-process, every process boundary (merge-lock.sh, wait-ci.sh, git, gh) faked."""
import json
import os

import pytest
from queued_merge_support import (
    ARGV,
    MERGE_SHA,
    ORIGIN_SHA,
    PID,
    PR,
    PUSHED_HEAD,
    cleaned,
    first,
    make_fake_processes,
    scenario,
)
from veri import pinned_scripts, queued_merge

from conftest import queued_merge_read


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


WAIT_CI = os.path.join(queued_merge_read("SCRIPTS"), "wait-ci.sh")


def test_2372_queued_merge_fetches_origin_before_it_rebases(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV)

    fetch, rebase = first(calls, "fetch origin"), first(calls, "rebase origin/main")
    assert (code, fetch is not None, rebase is not None and fetch is not None and fetch < rebase) == (0, True, True)


def test_2372_queued_merge_pushes_under_a_lease_pinned_to_origin_branch_sha_read_before_the_rebase(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV)

    pushes = [c.rsplit(" ", 1)[0] for c in calls if " push " in c and "--delete" not in c and "v0." not in c]
    assert (code, pushes) == (0, ["merge-lock.sh gate --keep --pid %s -- git -C /wt push --force-with-lease=feature:%s origin"
                                  % (PID, ORIGIN_SHA)])


def test_2372_queued_merge_waits_for_ci_through_wait_ci_on_the_pushed_head_after_the_push_and_merges_that_head(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    push, wait = first(calls, "--force-with-lease"), first(calls, "wait-ci.sh")
    waits = [c.replace(" --keep", "") for c in calls if "wait-ci.sh" in c]
    merges = [c for c in calls if "pr merge" in c]
    assert (code, push is not None and wait is not None and push < wait, waits, merges) == (
        0, True, ["merge-lock.sh gate --pid %s -- %s %s 540  %s" % (PID, WAIT_CI, PR, PUSHED_HEAD)],
        ["merge-lock.sh gate --keep --pid %s -- gh pr merge %s --rebase --match-head-commit %s" % (PID, PR, PUSHED_HEAD)])


@pytest.mark.parametrize("ci, expected", [((3, 3, 0), 0), ((3, 2), 2), ((3, 3, 1), 1)])
def test_2372_queued_merge_treats_pending_or_absent_checks_as_not_green_and_asks_wait_ci_again(fake_processes, run_cli, ci, expected):
    calls = scenario(fake_processes, ci=ci)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    asked = len([c for c in calls if "wait-ci.sh" in c])
    merged_after = first(calls, "pr merge") is not None
    assert (code, asked, merged_after) == (expected, len(ci), expected == 0)


@pytest.mark.parametrize("take", [2, 1])
def test_2372_queued_merge_whose_take_fails_stops_with_takes_code_and_touches_nothing(fake_processes, run_cli, take):
    calls = scenario(fake_processes, take=take)

    code, _, _ = run_cli(queued_merge, ARGV)

    assert (code, [c.split()[1] for c in calls]) == (take, ["take"])


def test_3994_queued_merge_whose_take_exits_2_on_a_stale_holder_exits_2_naming_the_take_and_makes_no_fetch_push_merge_or_release(
        fake_processes, run_cli):
    calls = fake_processes(lambda line, **_: (2, "", "stale lock: 4242 host t; clear it with merge-lock.sh release --force\n")
                           if line.startswith("merge-lock.sh take") else (0, "", ""))

    code, _, err = run_cli(queued_merge, ARGV)

    calls = [" ".join(c.split()[:4]) if c.startswith("merge-lock.sh take") else c for c in calls]
    assert (code, calls, "queued-merge: taking the merge lock failed (exit 2)" in err) == (
        2, ["merge-lock.sh take --pid %s" % PID], True)


@pytest.mark.parametrize("merged, gh_code, expected", [
    (json.dumps({"merged": None}), 0, 1),
    (json.dumps({"state": "closed"}), 0, 1),
    (json.dumps({"merged": "true"}), 0, 1),
    ("not json", 0, 2),
    ("", 1, 1),
])
def test_2372_queued_merge_proceeds_to_tag_and_cleanup_only_on_an_observed_merged_true(fake_processes, run_cli, merged, gh_code, expected):
    calls = scenario(fake_processes, merged=merged, gh_code=gh_code)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, PR in err, cleaned(calls), len(released)) == (expected, True, [], 1)


@pytest.mark.parametrize("failing, named", [
    ("push origin --delete feature", "branch delete"),
    ("worktree remove", "worktree remove"),
    ("merge-lock.sh release", "release"),
    ("tag -a", "tag"),
])
def test_2372_queued_merge_reports_a_failed_cleanup_step_on_stderr_and_exits_2_running_the_rest(fake_processes, run_cli, failing, named):
    calls = scenario(fake_processes, fail=(failing,))

    code, _, err = run_cli(queued_merge, ARGV)

    ran = {step: first(calls, needle) is not None for step, needle in (
        ("branch delete", "--delete feature"), ("worktree remove", "worktree remove"), ("release", "merge-lock.sh release"))}
    summary = [line.split("cleanup failed: ", 1)[1] for line in err.splitlines() if "cleanup failed: " in line]
    assert (code, summary, ran) == (2, [named], {"branch delete": True, "worktree remove": True, "release": True})


def test_2372_queued_merge_tags_the_merge_commit_github_reports_for_the_pr_fetched_after_the_merge(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    tags = [c for c in calls if " tag -a " in c]
    fetches = [i for i, c in enumerate(calls) if c.endswith("fetch origin")]
    merge = first(calls, "pr merge")
    assert (code, tags, any(i > merge for i in fetches)) == (
        0, ["git -C /wt tag -a v0.11 -m the capability %s" % MERGE_SHA], True)


def test_2372_queued_merge_whose_worktree_lacks_a_commit_on_origin_branch_exits_2_naming_it_and_pushes_nothing(fake_processes, run_cli):
    calls = scenario(fake_processes, diverged=True)

    code, _, err = run_cli(queued_merge, ARGV)

    pushes = [c for c in calls if " push " in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "origin/feature" in err, pushes, first(calls, "rebase"), len(released)) == (2, True, [], None, 1)


def test_2372_queued_merge_releases_the_lock_only_after_the_tag_branch_delete_and_worktree_remove(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV)

    release = first(calls, "merge-lock.sh release")
    steps = [first(calls, needle) for needle in (" tag -a ", "push origin v0.11", "--delete feature", "worktree remove")]
    assert (code, None not in steps and release is not None and release > max(steps)) == (0, True)


def test_2372_queued_merge_whose_origin_branch_sha_is_unreadable_exits_2_naming_the_branch_pushes_nothing_and_frees_the_lock(fake_processes, run_cli):
    calls = scenario(fake_processes, lease_readable=False)

    code, _, err = run_cli(queued_merge, ARGV)

    pushes = [c for c in calls if " push " in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "origin/feature" in err, pushes, first(calls, "rebase"), len(released)) == (2, True, [], None, 1)


def test_2425_queued_merge_refuses_a_pr_argument_that_is_not_a_pr_url_before_any_lock_or_git(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ["2415", "/wt", "feature", "the capability"])

    assert (code, "<pr-url|issue#<n>> <worktree>" in err, calls) == (2, True, [])


def test_6069_queued_merge_outside_a_cloud_root_session_adds_no_safe_directory_to_the_environment_its_git_calls_run_in(
        fake_processes, run_cli):
    trusted_at_git_calls = []

    def recording(answer):
        def recorded(line, **kwargs):
            if "git -C /wt" in line:
                trusted_at_git_calls.append("/wt" in pinned_scripts.safe_directories(os.environ))
            return answer(line, **kwargs)

        return fake_processes(recorded)

    scenario(recording)

    code, _, err = run_cli(queued_merge, ARGV)

    assert (code, set(trusted_at_git_calls)) == (0, {False}), err


def test_6069_queued_merge_adds_no_safe_directory_for_its_git_calls_as_a_non_root_cloud_user_nor_as_root_outside_the_cloud(
        fake_processes, run_cli, monkeypatch):
    monkeypatch.delenv(pinned_scripts.GIT_COUNT, raising=False)

    def merged_as(euid, remote):
        trusted = set()

        def recording(answer):
            def recorded(line, **kwargs):
                if line.startswith("git "):
                    trusted.add(tuple(pinned_scripts.safe_directories(kwargs.get("env") or os.environ)))
                return answer(line, **kwargs)

            return fake_processes(recorded)

        scenario(recording)
        monkeypatch.setattr(os, "geteuid", lambda: euid)
        code, _, _ = run_cli(queued_merge, ARGV, env={"CLAUDE_CODE_REMOTE": remote})
        return code, trusted

    not_root = merged_as(1000, "true")
    not_cloud = merged_as(0, "false")

    assert (not_root, not_cloud) == ((0, {()}), (0, {()}))


def linked_worktree(tmp_path, n):
    """A main clone holding `.tdd/` and its linked worktree `<main>/.tdd/wt/<n>`, laid out as git lays them out."""
    main = tmp_path / "main"
    admin = main / ".git" / "worktrees" / n
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    worktree = main / ".tdd" / "wt" / n
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: %s\n" % admin)
    return main, worktree


@pytest.mark.parametrize("take, code", [(0, 0), (2, 2)], ids=["merged", "lock refused"])
def test_4866_queued_merge_runs_as_stage_merge_carrying_the_branchs_issue_in_its_journal_alone_ending_with_its_exit_code(
        fake_processes, run_cli, tmp_path, events, take, code):
    main, worktree = linked_worktree(tmp_path, "12")
    (main / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    def world(answer):  # the scenario's world, its worktree /wt and branch feature here a run's
        return fake_processes(lambda line, **kwargs: answer(
            line.replace(str(worktree), "/wt").replace("tdd/12-a-run", "feature"), **kwargs))

    scenario(world, take=take)

    returned, _, err = run_cli(queued_merge, [PR, str(worktree), "tdd/12-a-run", "-"], cwd=tmp_path)

    journal = tmp_path / "runs" / "acme-widgets" / "12.jsonl"
    stages = [(r["event"], r["stage"], r.get("status"), r["issue"])
              for r in map(json.loads, journal.read_text().splitlines()) if "stage" in r]
    in_worktree = [r for r in events.records(worktree) if "stage" in r]  # the worktree a merge removes holds none
    assert (returned, stages, (main / ".tdd" / "events.jsonl").exists(), in_worktree, "cannot write" in err) == (
        code, [("stage-start", "merge", None, "12"), ("stage-end", "merge", str(code), "12")], False, [], False), err

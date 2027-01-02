"""veri/queued_merge.py's merge call in-process: the REST, GraphQL and auto drivers, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    ARGV,
    MERGE_SHA,
    PID,
    PR,
    PUSHED_HEAD,
    cleaned,
    first,
    make_fake_processes,
    scenario,
)
from veri import queued_merge


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_2585_queued_merge_by_default_merges_through_one_rest_put_of_the_pushed_head_with_rebase_and_no_gh_pr_merge(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV)

    puts = [c for c in calls if "gh api" in c and "pulls/7/merge" in c]
    assert (code, len(puts), all("PUT" in c and "merge_method=rebase" in c and "sha=%s" % PUSHED_HEAD in c and "repos/o/r/pulls/7/merge" in c for c in puts),
            [c for c in calls if "pr merge" in c], len([c for c in calls if " tag -a " in c])) == (0, 1, True, [], 1)


def test_2585_queued_merge_by_default_exits_1_with_no_tag_branch_delete_or_worktree_removal_when_the_rest_merge_is_refused_because_the_head_moved(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("pulls/7/merge",))

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    puts = [c for c in calls if "pulls/7/merge" in c]
    assert (code, len(puts), cleaned(calls)) == (1, 1, [])


def test_2585_queued_merge_under_the_graphql_driver_merges_with_gh_pr_merge_match_head_commit_and_makes_no_rest_put(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    merges = [c for c in calls if "pr merge" in c]
    puts = [c for c in calls if "PUT" in c or "pulls/7/merge" in c]
    assert (code, merges, puts) == (
        0, ["merge-lock.sh gate --keep --pid %s -- gh pr merge %s --rebase --match-head-commit %s" % (PID, PR, PUSHED_HEAD)], [])


def test_2585_queued_merge_under_the_auto_driver_tries_gh_pr_merge_first_and_when_it_fails_falls_back_to_one_rest_put_of_the_pushed_head_then_tags_and_exits_0(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("pr merge",))

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "auto"})

    merges = [i for i, c in enumerate(calls) if "gh pr merge %s --rebase --match-head-commit %s" % (PR, PUSHED_HEAD) in c]
    puts = [i for i, c in enumerate(calls) if "PUT" in c and "merge_method=rebase" in c and "sha=%s" % PUSHED_HEAD in c and "repos/o/r/pulls/7/merge" in c]
    assert (code, len(merges), len(puts), merges[0] < puts[0] if merges and puts else None, len([c for c in calls if " tag -a " in c])) == (0, 1, 1, True, 1)


def test_2585_queued_merge_refuses_a_driver_other_than_auto_rest_or_graphql_with_exit_2_naming_the_value_and_makes_no_merge_call(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "rst"})

    merges = [c for c in calls if "pr merge" in c or "PUT" in c or "pulls/7/merge" in c]
    assert (code, "VERI_GH_DRIVER is 'rst': expected auto, rest or graphql" in err, merges) == (2, True, [])


def test_2585_queued_merge_under_an_explicit_rest_driver_merges_through_one_rest_put_of_the_pushed_head_and_no_gh_pr_merge(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "rest"})

    puts = [c for c in calls if "gh api" in c and "pulls/7/merge" in c]
    assert (code, len(puts), all("PUT" in c and "merge_method=rebase" in c and "sha=%s" % PUSHED_HEAD in c and "repos/o/r/pulls/7/merge" in c for c in puts),
            [c for c in calls if "pr merge" in c], len([c for c in calls if " tag -a " in c])) == (0, 1, True, [], 1)


def test_queued_merge_refuses_an_empty_veri_gh_driver_with_2_naming_it_before_taking_the_lock(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, out, err = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": ""})

    assert (code, out, err, calls) == (2, "", "VERI_GH_DRIVER is '': expected auto, rest or graphql\n", [])


def test_6035_queued_merge_of_101_commits_over_main_asks_for_a_merge_commit_at_the_pushed_head_then_tags_and_cleans_up(fake_processes, run_cli):
    def long_branch(answer):
        counted = "git -C /wt rev-list --count origin/main..%s" % PUSHED_HEAD
        return fake_processes(lambda line, **kw: (0, "101\n", "") if line == counted else answer(line, **kw))

    calls = scenario(long_branch, fail=("pr merge",))  # auto's fallback makes both forms of the merge call

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "auto"})

    gate = "merge-lock.sh gate --keep --pid %s -- " % PID
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    tags = [c for c in calls if " tag -a " in c]
    ran = [first(calls, needle) is not None for needle in ("--delete feature", "worktree remove", "merge-lock.sh release")]
    assert (code, merges, tags, ran) == (
        0, [gate + "gh pr merge %s --merge --match-head-commit %s" % (PR, PUSHED_HEAD),
            gate + "gh api -X PUT repos/o/r/pulls/7/merge -f merge_method=merge -f sha=%s" % PUSHED_HEAD],
        ["git -C /wt tag -a v0.11 -m the capability %s" % MERGE_SHA], [True, True, True])


def test_6035_queued_merge_of_exactly_100_commits_over_main_rebase_merges_the_pushed_head(fake_processes, run_cli):
    def branch_at_the_limit(answer):
        counted = "git -C /wt rev-list --count origin/main..%s" % PUSHED_HEAD
        return fake_processes(lambda line, **kw: (0, "100\n", "") if line == counted else answer(line, **kw))

    calls = scenario(branch_at_the_limit, fail=("pr merge",))

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "auto"})

    gate = "merge-lock.sh gate --keep --pid %s -- " % PID
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    assert (code, merges) == (
        0, [gate + "gh pr merge %s --rebase --match-head-commit %s" % (PR, PUSHED_HEAD),
            gate + "gh api -X PUT repos/o/r/pulls/7/merge -f merge_method=rebase -f sha=%s" % PUSHED_HEAD])


def test_6313_the_merge_call_queued_merge_makes_is_noted_once_under_an_unchanged_gate_output_and_exit_code(
        fake_processes, run_cli, tmp_path):
    merge = ("merge-lock.sh gate --keep --pid %s -- gh api -X PUT repos/o/r/pulls/7/merge -f merge_method=rebase -f sha=%s"
             % (PID, PUSHED_HEAD))

    def merge_exits_4(answer):
        return fake_processes(lambda line, **kw: (4, "", "") if line == merge else answer(line, **kw))

    calls = scenario(merge_exits_4)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "rest", "VERI_MERGE_SETTLE_READS": "1",
                                                    "VERI_MERGE_SETTLE_SLEEP": "0"})

    noted = [json.loads(line) for file in (tmp_path / "gh-calls").glob("*") for line in file.read_text().splitlines()]
    merges = [(call["method"], call["path"], call["exit"]) for call in noted if call["path"].endswith("/merge")]
    refusal = "%s did not read merged after the merge call exited 4; nothing tagged or cleaned up" % PR
    assert (merges, [c for c in calls if "pulls/7/merge" in c], refusal in err, code) == (
        [("PUT", "repos/{owner}/{repo}/pulls/{n}/merge", 4)], [merge], True, 4)

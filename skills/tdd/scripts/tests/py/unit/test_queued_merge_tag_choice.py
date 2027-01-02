"""veri/queued_merge.py's choice of the tag in-process: a given --tag, the clone's and the owed tags, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    ARGV,
    MERGE_SHA,
    PR,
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


def test_queued_merge_given_tag_v0_8_under_a_highest_tag_of_v0_10_cuts_and_pushes_v0_8_on_the_merge_commit_6078(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ["--tag", "v0.8", *ARGV])

    tags = [c for c in calls if " tag -a " in c or "push origin v0." in c]
    assert (code, tags) == (0, ["git -C /wt tag -a v0.8 -m the capability %s" % MERGE_SHA, "git -C /wt push origin v0.8"])


@pytest.mark.parametrize("refused", [False, True], ids=["pushed", "refused"])
def test_queued_merge_given_tag_v0_8_on_a_run_branch_emits_merged_naming_v0_8_and_the_message_6078(
        fake_processes, run_cli, tmp_path, refused):
    BRANCH = "tdd/6078-named-tag"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"
    seen = {}

    def spied(answer):
        def wrapped(line, **kwargs):
            if refused and line.endswith("push origin v0.8"):
                return 1, "", "remote: Write access not permitted through this proxy\n"
            if "worktree remove" in line:
                seen["before_remove"] = events.read_text() if events.exists() else ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(spied)

    code, _, err = run_cli(queued_merge, ["--tag", "v0.8", PR, str(worktree), BRANCH, "the capability"])

    rows = [json.loads(r) for r in seen.get("before_remove", "").splitlines()]
    merged = [(r["issue"], r["pr"], r["tag"], r["message"]) for r in rows if r.get("event") == "merged"]
    assert (code, merged) == (2 if refused else 0, [("6078", PR, "v0.8", "the capability")]), err


@pytest.mark.parametrize("value", ["0.8", "v1.2.3", "release-1", ""], ids=["no-v", "three-parts", "other-name", "empty"])
def test_queued_merge_refuses_a_tag_value_that_is_not_vN_M_with_2_naming_it_before_the_lock_6078(fake_processes, run_cli, value):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ["--tag", value, *ARGV])

    named = value in err if value else "''" in err or '""' in err
    assert (code, named, bool(calls)) == (2, True, False), (err, calls[:3])


def test_queued_merge_refuses_a_tag_given_with_the_message_dash_with_2_saying_it_needs_a_message_before_the_lock_6078(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ["--tag", "v0.8", PR, "/wt", "feature", "-"])

    assert (code, "a named tag needs a message" in err, bool(calls)) == (2, True, False), (err, calls[:3])


def test_queued_merge_refuses_a_tag_already_on_origin_with_2_naming_it_before_the_lock_6078(fake_processes, run_cli):
    def holding_v0_8(answer):
        def wrapped(line, **kwargs):
            if "ls-remote" in line and "refs/tags/v0.8" in line:
                return 0, "%s\trefs/tags/v0.8\n" % TAG_OID, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(holding_v0_8)

    code, _, err = run_cli(queued_merge, ["--tag", "v0.8", *ARGV])

    needles = ("merge-lock.sh take", "rebase origin/main", " push ", "pr merge", "pulls/7/merge")
    acted = [needle for needle in needles if first(calls, needle) is not None]
    assert (code, "v0.8" in err, acted) == (2, True, []), err


def test_queued_merge_refuses_a_tag_whose_origin_lookup_gets_no_answer_with_2_naming_the_lookup_before_the_lock_6078(fake_processes, run_cli):
    def unanswered(answer):
        def wrapped(line, **kwargs):
            if "ls-remote" in line and "refs/tags/v0.8" in line:
                return 128, "", "fatal: unable to access the remote\n"
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(unanswered)

    code, _, err = run_cli(queued_merge, ["--tag", "v0.8", *ARGV])

    acts = {"lock": ("merge-lock.sh take",), "rebase": ("rebase origin/main",), "push": (" push ",),
            "merge": ("pr merge", "pulls/7/merge")}
    acted = [act for act, needles in acts.items() if any(first(calls, needle) is not None for needle in needles)]
    assert (code, "ls-remote" in err and "refs/tags/v0.8" in err, acted) == (2, True, []), err


def test_queued_merge_called_with_no_argument_prints_a_usage_showing_the_tag_option_ahead_of_the_pr_and_exits_2_6078(run_cli):
    code, _, err = run_cli(queued_merge, [])

    option, pr = err.find("[--tag <vN.M>]"), err.find("<pr-url|issue#<n>>")
    assert (code, 0 <= option < pr) == (2, True), err


def test_5636_queued_merge_cuts_the_tag_after_the_highest_of_the_clones_tags_and_the_undrained_owed_ones(fake_processes, run_cli, monkeypatch):
    from veri import author_trust, github

    def owed_world(answer):
        def wrapped(line, **kwargs):
            if "gh api" in line and "issues?labels=veri-owed" in line and "page=1" in line:
                return 0, json.dumps([{"number": 9}]), ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    monkeypatch.setattr(github, "issue_comments", lambda number: [{"body": "veri-owed: tag v0.7 abc1234"}])
    monkeypatch.setattr(author_trust, "trusted_comment", lambda comment: True)
    calls = scenario(owed_world, tags="v0.6\nv0.5\n")

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    tags = [c for c in calls if " tag -a " in c]
    assert (code, tags) == (0, ["git -C /wt tag -a v0.8 -m the capability %s" % MERGE_SHA])


def test_5636_queued_merge_cuts_the_tag_after_one_origin_holds_that_the_clone_lacks_until_a_fetch_tags(fake_processes, run_cli):
    def fetched_world(answer):
        state = {"fetched": False}

        def wrapped(line, **kwargs):
            if "fetch --tags origin" in line:
                state["fetched"] = True
            if "tag --sort=-v:refname" in line:
                return 0, ("v0.7\nv0.6\n" if state["fetched"] else "v0.6\n"), ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(fetched_world, tags="v0.6\n")

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    tags = [c for c in calls if " tag -a " in c]
    assert (code, tags) == (0, ["git -C /wt tag -a v0.8 -m the capability %s" % MERGE_SHA])


def test_queued_merge_cuts_the_tag_after_one_only_the_main_trees_owed_tags_file_holds_6016(
        fake_processes, run_cli, monkeypatch, tmp_path):
    from veri import github

    main_tree, linked = tmp_path / "main", tmp_path / "linked"
    gitdir = main_tree / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    linked.mkdir()
    (linked / ".git").write_text("gitdir: %s\n" % gitdir)
    (main_tree / ".tdd").mkdir()
    (main_tree / ".tdd" / "owed-tags").write_text("77 v0.90 %s\n" % ("a" * 40))
    monkeypatch.chdir(linked)

    def linked_world(answer):
        def wrapped(line, **kwargs):
            if "--git-common-dir" in line:
                return 0, "%s\n" % (main_tree / ".git"), ""
            if line.endswith("worktree list --porcelain"):
                return 0, "worktree %s\n" % main_tree, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    monkeypatch.setattr(queued_merge_read("stack_tag"), "undrained_tags", lambda repo: [])
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    calls = scenario(linked_world, tags="v0.89\nv0.88\n")

    code, _, _ = run_cli(queued_merge, [PR, str(linked), "feature", "the capability"])

    tags = [c for c in calls if " tag -a " in c]
    assert (code, tags) == (0, ["git -C %s tag -a v0.91 -m the capability %s" % (linked, MERGE_SHA)])


def test_queued_merge_no_longer_counts_an_owed_tags_name_its_issue_answers_done_6016(
        fake_processes, run_cli, monkeypatch, tmp_path):
    from veri import github

    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    sha = "a" * 40
    (tmp_path / ".tdd" / "owed-tags").write_text("77 v0.90 %s\n" % sha)
    monkeypatch.chdir(tmp_path)

    def main_tree_world(answer):
        def wrapped(line, **kwargs):
            if "--git-common-dir" in line:
                return 0, "%s\n" % (tmp_path / ".git"), ""
            if line.endswith("worktree list --porcelain"):
                return 0, "worktree %s\n" % tmp_path, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    comments = [
        {"body": "veri-owed: tag v0.90 %s\nthe first" % sha, "user": {"login": "o"}, "author_association": "OWNER"},
        {"body": "veri-owed-done: tag v0.90 %s" % sha, "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}]
    monkeypatch.setattr(queued_merge_read("stack_tag"), "undrained_tags", lambda repo: [])
    monkeypatch.setattr(github, "issue_comments", lambda number: comments if str(number) == "77" else [])
    calls = scenario(main_tree_world, tags="v0.89\nv0.88\n")

    code, _, _ = run_cli(queued_merge, [PR, str(tmp_path), "feature", "the capability"])

    tags = [c for c in calls if " tag -a " in c]
    assert (code, tags) == (0, ["git -C %s tag -a v0.90 -m the capability %s" % (tmp_path, MERGE_SHA)])


def test_queued_merge_still_counts_an_owed_tags_name_whose_done_answer_precedes_its_owed_line_6016(
        fake_processes, run_cli, monkeypatch, tmp_path):
    from veri import github

    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    sha = "a" * 40
    (tmp_path / ".tdd" / "owed-tags").write_text("77 v0.90 %s\n" % sha)
    monkeypatch.chdir(tmp_path)

    def main_tree_world(answer):
        def wrapped(line, **kwargs):
            if "--git-common-dir" in line:
                return 0, "%s\n" % (tmp_path / ".git"), ""
            if line.endswith("worktree list --porcelain"):
                return 0, "worktree %s\n" % tmp_path, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    comments = [
        {"body": "veri-owed-done: tag v0.90 %s" % sha, "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"},
        {"body": "veri-owed: tag v0.90 %s\nthe first" % sha, "user": {"login": "o"}, "author_association": "OWNER"}]
    monkeypatch.setattr(queued_merge_read("stack_tag"), "undrained_tags", lambda repo: [])
    monkeypatch.setattr(github, "issue_comments", lambda number: comments if str(number) == "77" else [])
    calls = scenario(main_tree_world, tags="v0.89\nv0.88\n")

    code, _, _ = run_cli(queued_merge, [PR, str(tmp_path), "feature", "the capability"])

    tags = [c for c in calls if " tag -a " in c]
    assert (code, tags) == (0, ["git -C %s tag -a v0.91 -m the capability %s" % (tmp_path, MERGE_SHA)])


def test_queued_merge_counts_a_name_in_both_git_tag_and_the_owed_tags_file_only_once_6016(
        fake_processes, run_cli, monkeypatch, tmp_path):
    from veri import github

    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "owed-tags").write_text("77 v0.90 %s\n" % ("a" * 40))
    monkeypatch.chdir(tmp_path)

    def main_tree_world(answer):
        def wrapped(line, **kwargs):
            if "--git-common-dir" in line:
                return 0, "%s\n" % (tmp_path / ".git"), ""
            if line.endswith("worktree list --porcelain"):
                return 0, "worktree %s\n" % tmp_path, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    monkeypatch.setattr(queued_merge_read("stack_tag"), "undrained_tags", lambda repo: [])
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    calls = scenario(main_tree_world, tags="v0.90\nv0.89\n")

    code, _, _ = run_cli(queued_merge, [PR, str(tmp_path), "feature", "the capability"])

    tags = [c for c in calls if " tag -a " in c]
    assert (code, tags) == (0, ["git -C %s tag -a v0.91 -m the capability %s" % (tmp_path, MERGE_SHA)])


def test_3981_queued_merge_in_a_clone_holding_v1_2_3_release_1_and_v0_10_bumps_only_from_vN_M_tags_and_cuts_v0_11(fake_processes, run_cli):
    calls = scenario(fake_processes, tags="v1.2.3\nv0.10\nrelease-1\n")

    code, _, _ = run_cli(queued_merge, ARGV)

    tags = [c for c in calls if " tag -a " in c or "push origin v" in c]
    assert (code, tags) == (0, ["git -C /wt tag -a v0.11 -m the capability %s" % MERGE_SHA, "git -C /wt push origin v0.11"])


def test_3981_queued_merge_in_a_clone_holding_only_release_1_cuts_no_tag_names_why_runs_the_cleanup_and_exits_2_naming_tag(fake_processes, run_cli):
    calls = scenario(fake_processes, tags="release-1\n")

    code, _, err = run_cli(queued_merge, ARGV)

    tagged = [c for c in calls if " tag -a " in c or "push origin v" in c]
    ran = [first(calls, needle) is not None for needle in (
        "push origin --delete feature", "worktree remove", "branch -D feature", "merge-lock.sh release", "pull --ff-only")]
    assert (code, tagged, "no vN.M tag to bump from; no tag cut" in err, "merged, but cleanup failed: tag" in err, ran) == (
        2, [], True, True, [True] * 5)

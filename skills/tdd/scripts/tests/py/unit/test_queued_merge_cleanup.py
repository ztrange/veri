"""veri/queued_merge.py's cleanup after the merge in-process: the fast-forward, the branch and run-record deletes, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    ARGV,
    MERGE_SHA,
    PID,
    PR,
    PUSHED_HEAD,
    first,
    make_fake_processes,
    scenario,
)
from veri import queued_merge


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_2425_queued_merge_fast_forwards_the_main_clones_main_to_origin_main_with_ff_only_after_the_tag_and_the_lock_release(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV)

    forwards = [i for i, c in enumerate(calls) if c.startswith("git -C /main ") and "--ff-only" in c and c.endswith("origin/main")]
    tagged = first(calls, " tag -a ")
    released = first(calls, "merge-lock.sh release")
    assert (code, len(forwards), bool(forwards) and forwards[0] > max(tagged, released)) == (0, 1, True)


def test_2425_queued_merge_whose_main_clone_cannot_fast_forward_reports_it_on_stderr_and_exits_non_zero_after_the_tag_and_the_lock_release(fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("--ff-only",))

    code, _, err = run_cli(queued_merge, ARGV)

    tagged = first(calls, " tag -a ")
    released = first(calls, "merge-lock.sh release")
    attempt = first(calls, "--ff-only")
    assert (code, "origin/main" in err, max(tagged, released) < attempt) == (2, True, True)


def test_2455_queued_merge_whose_local_branch_delete_fails_names_it_on_stderr_lists_it_in_the_cleanup_summary_and_exits_2(fake_processes, run_cli):
    scenario(fake_processes, fail=("branch -D",))

    code, _, err = run_cli(queued_merge, ARGV)

    assert (code, "branch -D refused" in err, "merged, but cleanup failed" in err) == (2, True, True)


def test_2455_queued_merge_that_succeeds_exits_0_and_deletes_the_local_branch_with_branch_dash_d_exactly_once_after_the_worktree_remove(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, err = run_cli(queued_merge, ARGV)

    removed = first(calls, "worktree remove")
    deletes = [i for i, c in enumerate(calls) if c == "git -C /main branch -D feature"]
    assert (code, err, len(deletes), bool(deletes) and removed is not None and deletes[0] > removed) == (0, "", 1, True)


def test_2455_queued_merge_whose_main_clone_is_on_another_branch_does_not_fast_forward_it_names_why_and_lists_the_fast_forward_in_the_cleanup_summary(fake_processes, run_cli):
    def on_scratch(answer):
        def wrapped(line, **kw):
            if line.startswith("git -C /main ") and ("symbolic-ref" in line or "--abbrev-ref" in line or "--show-current" in line):
                return 0, "scratch\n", ""
            return answer(line, **kw)
        return fake_processes(wrapped)

    calls = scenario(on_scratch)

    code, _, err = run_cli(queued_merge, ARGV)

    moved = [c for c in calls if c.startswith("git -C /main ") and "--ff-only" in c]
    assert (code, moved, "scratch" in err, "cleanup failed: fast-forward" in err) == (2, [], True, True)


@pytest.mark.parametrize("merged, deleted", [
    (json.dumps({"merged": True, "merge_commit_sha": "fedcba9"}), True),
    (json.dumps({"state": "open", "merged": False}), False),
])
def test_4079_queued_merge_deletes_refs_veri_runs_n_on_origin_once_the_pr_reads_merged_and_leaves_it_otherwise(
        fake_processes, run_cli, tmp_path, merged, deleted):
    branch = "tdd/4079-run-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    calls = []

    def spied(answer):
        def wrapped(line, **kwargs):
            calls.append(line)
            return answer(line.replace(branch, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(spied, merged=merged)

    run_cli(queued_merge, [PR, str(worktree), branch, "the capability"],
            env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert any(line.endswith("push origin --delete refs/veri/runs/4079") for line in calls) is deleted


def test_5494_queued_merge_cleanup_after_a_confirmed_merge_deletes_origins_branch_veri_runs_n_along_with_refs_veri_runs_n(
        fake_processes, run_cli, tmp_path):
    branch = "tdd/5494-cloud-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    calls = []

    def spied(answer):
        def wrapped(line, **kwargs):
            calls.append(line)
            return answer(line.replace(branch, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(spied, merged=json.dumps({"merged": True, "merge_commit_sha": "fedcba9"}))

    run_cli(queued_merge, [PR, str(worktree), branch, "the capability"],
            env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert any(line.endswith("push origin --delete refs/heads/veri-runs/5494") for line in calls)


def test_5494_queued_merge_cleanup_in_a_cloud_session_records_a_refused_delete_of_branch_veri_runs_n_owed_on_issue_n(
        fake_processes, run_cli, tmp_path, monkeypatch):
    import github
    branch = "tdd/5494-cloud-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    writes = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)

    def refusing(answer):
        def wrapped(line, **kwargs):
            if line.endswith("push origin --delete refs/heads/veri-runs/5494"):
                return 1, "", "remote: Write access not permitted through this proxy\n"
            return answer(line.replace(branch, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(refusing, merged=json.dumps({"merged": True, "merge_commit_sha": "fedcba9"}))

    run_cli(queued_merge, [PR, str(worktree), branch, "the capability"],
            env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert (("comment", "5494", "veri-owed: delete refs/heads/veri-runs/5494") in writes,
            ("label", "5494", "veri-owed") in writes) == (True, True)


def test_5494_queued_merge_cleanup_in_a_cloud_session_records_nothing_owed_when_origin_accepts_the_delete_of_branch_veri_runs_n(
        fake_processes, run_cli, tmp_path, monkeypatch):
    import github
    branch = "tdd/5494-cloud-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    writes = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)

    def accepting(answer):
        def wrapped(line, **kwargs):
            if line.endswith("push origin --delete refs/heads/veri-runs/5494"):
                return 0, "", ""
            return answer(line.replace(branch, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(accepting, merged=json.dumps({"merged": True, "merge_commit_sha": "fedcba9"}))

    run_cli(queued_merge, [PR, str(worktree), branch, "the capability"],
            env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert [w for w in writes if "veri-owed" in w[2]] == []


def test_5494_queued_merge_cleanup_outside_a_cloud_session_records_no_owed_comment_or_label_when_origin_refuses_the_delete_of_branch_veri_runs_n(
        fake_processes, run_cli, tmp_path, monkeypatch):
    import github
    branch = "tdd/5494-cloud-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    writes = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)

    def refusing(answer):
        def wrapped(line, **kwargs):
            if line.endswith("push origin --delete refs/heads/veri-runs/5494"):
                return 1, "", "remote: Write access not permitted through this proxy\n"
            return answer(line.replace(branch, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(refusing, merged=json.dumps({"merged": True, "merge_commit_sha": "fedcba9"}))

    run_cli(queued_merge, [PR, str(worktree), branch, "the capability"],
            env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert [w for w in writes if "veri-owed" in w[2] or w[0] == "label"] == []


def test_the_merge_paths_branch_delete_is_leased_to_the_head_it_pushed_so_a_later_commit_is_never_dropped(fake_processes, run_cli):
    calls = scenario(fake_processes)

    code, _, _ = run_cli(queued_merge, ARGV)

    deletes = [c for c in calls if c.startswith("git -C /wt push origin --delete feature")]
    assert (code, deletes) == (0, ["git -C /wt push origin --delete feature --force-with-lease=feature:%s" % PUSHED_HEAD])


@pytest.mark.parametrize("listed, expected", [((0, "", ""), 0), ((0, "9999999\trefs/heads/feature\n", ""), 2)])
def test_the_merge_paths_branch_origin_already_deleted_counts_as_deleted_and_one_still_there_is_exit_2(
        fake_processes, run_cli, listed, expected):
    gone = (1, "", "error: unable to delete 'feature': remote ref does not exist\n")

    def world(answer):
        def answering(line, **kwargs):
            if "push origin --delete feature" in line:
                return gone
            if "ls-remote --heads origin refs/heads/feature" in line:
                return listed
            return answer(line, **kwargs)
        return fake_processes(answering)

    scenario(world)
    code, _, err = run_cli(queued_merge, ARGV)

    assert (code, ("branch delete" in err) == (expected == 2)) == (expected, True), err


@pytest.mark.parametrize("remote, code, owed", [
    ("true", 0, ["veri-owed: delete refs/heads/tdd/4079-run-records"]),
    ("", 2, []),
])
def test_5493_queued_merge_in_a_cloud_session_records_a_refused_branch_delete_owed_and_does_not_fail_the_merge(
        fake_processes, run_cli, tmp_path, monkeypatch, remote, code, owed):
    import importlib
    branch = "tdd/4079-run-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    github, posted = importlib.import_module("veri.github"), []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((number, body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])

    def renamed(answer):
        return fake_processes(lambda line, **kwargs: answer(line.replace(branch, "feature"), **kwargs))

    scenario(renamed, fail=("push origin --delete feature",))

    got, _, err = run_cli(queued_merge, [PR, str(worktree), branch, "the capability"])

    assert (got, [body for _, body in posted], [n for n, _ in posted]) == (code, owed, [4079] * len(owed)), err


@pytest.mark.parametrize("remote, code, owed", [
    ("true", 0, ["veri-owed: delete refs/veri/runs/4079"]),
    ("", 2, []),
])
def test_5493_queued_merge_in_a_cloud_session_records_a_refused_run_records_delete_owed_and_does_not_fail_the_merge(
        fake_processes, run_cli, tmp_path, monkeypatch, remote, code, owed):
    import importlib
    branch = "tdd/4079-run-records"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    github, posted = importlib.import_module("veri.github"), []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((number, body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])

    def renamed(answer):
        return fake_processes(lambda line, **kwargs: answer(line.replace(branch, "feature"), **kwargs))

    scenario(renamed, fail=("push origin --delete refs/veri/runs/4079",))

    got, _, err = run_cli(queued_merge, [PR, str(worktree), branch, "the capability"])

    assert (got, [body for _, body in posted], [n for n, _ in posted]) == (code, owed, [4079] * len(owed)), err


def test_queued_merge_cleanup_in_a_worktree_with_no_main_working_tree_runs_the_other_steps_and_names_the_two_it_cannot_6698(
        fake_processes, capsys, tmp_path):
    from veri import queued_merge_cleanup

    bare, worktree = tmp_path / "lib.git", tmp_path / "wt"
    gitdir = bare / "worktrees" / "wt"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: %s\n" % gitdir)

    def bare_world(answer):
        def wrapped(line, **kwargs):
            if line.endswith("worktree list --porcelain"):
                return 0, "worktree %s\n" % bare, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(bare_world)
    merged = queued_merge_cleanup.MergedPull(
        {"merge_commit_sha": MERGE_SHA}, PR, "the capability", "", str(worktree), "feature")

    code = queued_merge_cleanup.cleanup(PID, merged)

    summary = [line.split("cleanup failed: ", 1)[1] for line in capsys.readouterr().err.splitlines()
               if "cleanup failed: " in line]
    ran = [first(calls, needle) is not None
           for needle in (" tag -a ", "--delete feature", "worktree remove", "merge-lock.sh release")]
    refused = [c for c in calls if "branch -D" in c or "--ff-only" in c]
    assert (code, summary, ran, refused) == (2, ["local branch delete, fast-forward"], [True] * 4, [])

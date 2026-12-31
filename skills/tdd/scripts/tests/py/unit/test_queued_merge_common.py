"""veri/queued_merge_common.py in-process: the merge cleanup's branch delete, git and gh faked."""
import os
import subprocess

import pytest
from veri import queued_merge_common as common


def _refused(fake_processes, monkeypatch, record):
    """origin refuses the delete of the branch and still lists it; a cloud session; owed_ops.record answered by
    <record>. Returns the stderr lines `say` wrote."""
    fake_processes.answers({"git -C /wt rev-parse --verify HEAD": (0, "abc1234\n", "")})
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(common.owed_ops, "record", record)
    said = []
    monkeypatch.setattr(common, "say", said.append)
    return said


def _runner(branch):
    def run(worktree, *args):
        if args[:3] == ("push", "origin", "--delete"):
            return subprocess.CompletedProcess(args, 1, "", "remote: Write access not permitted\n")
        return subprocess.CompletedProcess(args, 0, "9999999\trefs/heads/%s\n" % branch, "")
    return run


def test_a_cloud_cleanups_refused_delete_of_a_branch_naming_no_run_records_nothing_and_fails_with_one_line(
        fake_processes, monkeypatch):
    recorded = []
    said = _refused(fake_processes, monkeypatch, lambda *args: recorded.append(args) or 0)
    failed = []

    common.delete_branch(failed, "/wt", "feature-x", _runner("feature-x"))

    assert (failed, recorded, len(said), "branch delete failed (exit 1)" in said[0]) == (
        ["branch delete"], [], 1, True)


def test_a_cloud_cleanups_refused_branch_delete_github_does_not_answer_recording_fails_with_one_named_line(
        fake_processes, monkeypatch):
    def no_answer(*args):
        raise common.github.NoAnswer("", "HTTP 502")

    said = _refused(fake_processes, monkeypatch, no_answer)
    failed = []

    common.delete_branch(failed, "/wt", "tdd/7-slug", _runner("tdd/7-slug"))

    assert (failed, len(said), "#7" in said[0], "HTTP 502" in said[0], "owed" in said[0]) == (
        ["branch delete"], 1, True, True, True)


def test_a_cloud_cleanups_refused_delete_of_a_run_branch_is_recorded_owed_on_its_issue_and_fails_nothing(
        fake_processes, monkeypatch):
    recorded = []
    said = _refused(fake_processes, monkeypatch, lambda *args: recorded.append(args) or 0)
    failed = []

    common.delete_branch(failed, "/wt", "tdd/7-slug", _runner("tdd/7-slug"))

    assert (failed, recorded, said) == ([], [(7, "delete refs/heads/tdd/7-slug")], [])


def test_issue_5553_a_cloud_cleanups_refused_run_records_delete_github_does_not_answer_recording_fails_with_one_named_line(
        monkeypatch):
    def no_answer(*args):
        raise common.github.NoAnswer("", "HTTP 502")

    def run(worktree, *args):
        refused = args[3] == "refs/veri/runs/7"
        return subprocess.CompletedProcess(args, 1 if refused else 0, "", "remote: Write access not permitted\n")

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(common.owed_ops, "record", no_answer)
    said = []
    monkeypatch.setattr(common, "say", said.append)
    failed = []

    common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (failed, len(said), "#7" in said[0], "HTTP 502" in said[0], "owed" in said[0]) == (
        ["run records delete"], 1, True, True, True)


def test_issue_5553_a_cloud_cleanups_refused_run_records_delete_whose_record_exits_nonzero_fails_with_one_named_line(
        monkeypatch):
    def run(worktree, *args):
        refused = args[3] == "refs/veri/runs/7"
        return subprocess.CompletedProcess(args, 1 if refused else 0, "", "remote: Write access not permitted\n")

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(common.owed_ops, "record", lambda *args: 3)
    said = []
    monkeypatch.setattr(common, "say", said.append)
    failed = []

    common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (failed, len(said), "run records delete failed (exit 1)" in said[0]) == (
        ["run records delete"], 1, True)


def _veri_runs_refused(monkeypatch, record):
    """A cloud session whose origin refuses only the delete of refs/heads/veri-runs/7; owed_ops.record answered by
    <record>. Returns the stderr lines `say` wrote and the run's run."""
    def run(worktree, *args):
        refused = args[3] == "refs/heads/veri-runs/7"
        return subprocess.CompletedProcess(args, 1 if refused else 0, "", "remote: Write access not permitted\n")

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(common.owed_ops, "record", record)
    said = []
    monkeypatch.setattr(common, "say", said.append)
    return said, run


def test_issue_5571_a_cloud_cleanups_refused_veri_runs_branch_delete_is_recorded_owed_on_its_issue_and_fails_nothing(
        monkeypatch):
    recorded = []
    said, run = _veri_runs_refused(monkeypatch, lambda *args: recorded.append(args) or 0)
    failed = []

    common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (failed, recorded, said) == ([], [(7, "delete refs/heads/veri-runs/7")], [])


def test_issue_5571_a_cloud_cleanups_refused_veri_runs_branch_delete_github_does_not_answer_returns_with_one_named_line(
        monkeypatch):
    def no_answer(*args):
        raise common.github.NoAnswer("", "HTTP 502")

    said, run = _veri_runs_refused(monkeypatch, no_answer)
    failed = []

    common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (failed, len(said), "#7" in said[0], "HTTP 502" in said[0], "owed" in said[0]) == (
        ["run records delete"], 1, True, True, True)


def test_issue_5571_a_cloud_cleanups_refused_veri_runs_branch_delete_whose_record_exits_nonzero_fails_with_one_named_line(
        monkeypatch):
    said, run = _veri_runs_refused(monkeypatch, lambda *args: 2)
    failed = []

    common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (failed, len(said), "#7" in said[0], "owed-ops record exited 2" in said[0],
            "could not be recorded" in said[0]) == (["run records delete"], 1, True, True, False)


def test_issue_5553_a_cloud_cleanups_veri_runs_record_posted_but_unlabelled_says_recorded_unlabelled_not_unrecorded(
        monkeypatch, capsys):
    def no_answer(*args):
        raise common.github.NoAnswer("", "HTTP 502")

    posted = []
    monkeypatch.setattr(common.owed_ops.github, "gh_comment_post", lambda *args: posted.append(args))
    monkeypatch.setattr(common.owed_ops.github, "issue_comments", lambda number: [])
    monkeypatch.setattr(common.owed_ops.github, "gh_label_ensure", no_answer)
    monkeypatch.setattr(common.owed_ops.github, "gh_issue_add_label", no_answer)
    said, run = _veri_runs_refused(monkeypatch, common.owed_ops.record)
    failed = []

    common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (failed, len(posted), "recorded, unlabelled" in capsys.readouterr().err,
            any("could not be recorded" in line for line in said)) == (["run records delete"], 1, True, False)


def test_issue_5600_a_cloud_cleanups_veri_runs_branch_delete_origin_says_is_gone_records_nothing_owed_through_delete_branch(
        monkeypatch):
    def run(worktree, *args):
        gone = args[3] == "refs/heads/veri-runs/7"
        stderr = "error: unable to delete 'refs/heads/veri-runs/7': remote ref does not exist\n" if gone else ""
        return subprocess.CompletedProcess(args, 1 if gone else 0, "", stderr)

    recorded, through = [], []
    real = common.run_records.delete_branch
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(common.owed_ops, "record", lambda *args: recorded.append(args) or 0)
    monkeypatch.setattr(common.run_records, "delete_branch",
                        lambda issue, cwd, runner=None: through.append((str(issue), runner)) or real(issue, cwd, runner))
    monkeypatch.setattr(common, "say", lambda line: None)
    failed = []

    owed = common.delete_run_records(failed, "/wt", "tdd/7-slug", run)

    assert (recorded, failed, owed, through) == ([], [], [], [("7", run)])


def test_issue_6672_main_clone_answers_none_for_a_directory_with_no_git_at_or_above_it(tmp_path):
    assert common.main_clone(str(tmp_path)) is None


def test_issue_6672_main_clone_answers_a_plain_clones_own_path_as_given(tmp_path):
    (tmp_path / ".git").mkdir()

    assert common.main_clone(str(tmp_path)) == str(tmp_path)


def test_issue_6672_main_clone_answers_the_symlinks_path_of_a_plain_clone_reached_through_it(tmp_path):
    (tmp_path / "clone" / ".git").mkdir(parents=True)
    (tmp_path / "link").symlink_to(tmp_path / "clone")

    assert common.main_clone(str(tmp_path / "link")) == str(tmp_path / "link")


def test_issue_6672_main_clone_answers_gits_path_from_a_worktree_reached_through_a_symlink(tmp_path):
    clone = tmp_path / "clone"
    admin = clone / ".git" / "worktrees" / "12"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    linked = clone / ".tdd" / "wt" / "12"
    linked.mkdir(parents=True)
    (linked / ".git").write_text(f"gitdir: {admin}\n")
    (tmp_path / "link").symlink_to(clone)

    assert common.main_clone(str(tmp_path / "link" / ".tdd" / "wt" / "12")) == str(clone)


@pytest.mark.parametrize("gitdir, checkout, start", [
    ("super/.git/modules/lib/sub", "super/lib/sub", "super/lib/sub"),
    ("super/.git/modules/lib/sub", "super/lib/sub", "linked"),
    ("sepgit", "sep", "sep"),
    ("sepgit", "sep", "sep/.tdd/wt/12"),
], ids=["submodule", "submodule-linked-worktree", "separate-git-dir", "separate-git-dir-linked-worktree"])
def test_issue_6672_main_clone_answers_the_checkout_where_it_is_not_beside_gits_directory(
        tmp_path, gitdir, checkout, start):
    gitdir, checkout, start = tmp_path / gitdir, tmp_path / checkout, tmp_path / start
    (gitdir / "objects").mkdir(parents=True)
    submodule = "modules" in gitdir.parts
    if submodule:
        (gitdir / "config").write_text(f"[core]\n\tworktree = {os.path.relpath(checkout, gitdir)}\n")
    checkout.mkdir(parents=True)
    (checkout / ".git").write_text(f"gitdir: {os.path.relpath(gitdir, checkout) if submodule else gitdir}\n")
    if start != checkout:
        admin = gitdir / "worktrees" / "12"
        admin.mkdir(parents=True)
        (admin / "commondir").write_text("../..\n")
        start.mkdir(parents=True)
        (start / ".git").write_text(f"gitdir: {admin}\n")

    assert common.main_clone(str(start)) == str(checkout)


@pytest.mark.parametrize("gitdir", ["repo.git", "sepgit"], ids=["bare-repository", "separate-git-dir"])
def test_issue_6672_main_clone_answers_none_where_gits_files_name_no_main_working_tree(tmp_path, gitdir):
    admin = tmp_path / gitdir / "worktrees" / "12"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / ".git").write_text(f"gitdir: {admin}\n")

    assert common.main_clone(str(linked)) is None

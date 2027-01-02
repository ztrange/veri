"""Process cases of issue_worktree.py resuming under another slug: the issue's one branch reused, two refused."""
import importlib
import os
import subprocess

import pytest

from issue_worktree_process_support import (
    case_works_in_its_scratch_tree,  # noqa: F401
    scratch_repo,
    scratch_wt_path,
)


@pytest.fixture
def issue_worktree():
    return importlib.import_module("veri.issue_worktree")


def scratch_git(repo, *args):
    """Real git in <repo> under a fixed identity; its stdout, stripped."""
    done = subprocess.run(["git", "-C", str(repo), "-c", "user.name=veri", "-c", "user.email=veri@example.test", *args],
                          capture_output=True, text=True)
    return done.stdout.strip()


@pytest.mark.process("git clone of a local bare origin and git worktree add on a scratch repository, the lane lookup faked")
def test_a_resume_under_another_slug_reuses_the_issues_one_local_branch_and_cuts_no_new_one_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "reuse-upstream")
    bare = tmp_path / "reuse-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "reuse-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    scratch_git(clone, "branch", "tdd/3765-alpha-beta")
    scratch_git(clone, "push", "-q", "origin", "tdd/3765-alpha-beta")
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, _ = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"),
            scratch_git(clone, "branch", "--list", "tdd/3765-gamma-delta")) == (0, want, "tdd/3765-alpha-beta", "")


@pytest.mark.process("git clone of a local bare origin and git worktree add on a scratch repository, the lane lookup faked")
def test_a_resume_under_another_slug_reuses_the_issues_one_packed_branch_and_ignores_a_longer_issue_number_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "packed-upstream")
    bare = tmp_path / "packed-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "packed-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    for branch in ("tdd/3765-alpha-beta", "tdd/37650-other"):
        scratch_git(clone, "branch", branch)
        scratch_git(clone, "push", "-q", "origin", branch)
    scratch_git(clone, "pack-refs", "--all")
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, _ = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"),
            scratch_git(clone, "branch", "--list", "tdd/3765-gamma-delta")) == (0, want, "tdd/3765-alpha-beta", "")


@pytest.mark.process("git clone of a local bare origin and git worktree add on a scratch repository, the lane lookup faked")
def test_a_resume_under_another_slug_reuses_the_issues_one_origin_only_branch_taken_by_this_lane_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "origin-only-upstream")
    bare = tmp_path / "origin-only-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "origin-only-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    scratch_git(clone, "branch", "tdd/3765-alpha-beta")
    scratch_git(clone, "push", "-q", "origin", "tdd/3765-alpha-beta")
    scratch_git(clone, "branch", "-q", "-D", "tdd/3765-alpha-beta")
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, _ = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current") if os.path.isdir(want) else None,
            scratch_git(clone, "branch", "--list", "tdd/3765-gamma-delta")) == (0, want, "tdd/3765-alpha-beta", "")


@pytest.mark.process("git clone of a local bare origin and git worktree add on a scratch repository, the lane lookup faked")
def test_a_resume_under_another_slug_still_refuses_an_origin_only_branch_another_lane_took_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "other-lane-upstream")
    bare = tmp_path / "other-lane-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "other-lane-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    scratch_git(clone, "branch", "tdd/3765-alpha-beta")
    scratch_git(clone, "push", "-q", "origin", "tdd/3765-alpha-beta")
    scratch_git(clone, "branch", "-q", "-D", "tdd/3765-alpha-beta")
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:other")
    want = scratch_wt_path(clone, 3765)

    code, out, _ = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out, os.path.exists(want),
            scratch_git(clone, "branch", "--list", "tdd/3765-gamma-delta")) == (2, "", False, "")


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_a_resume_under_another_slug_with_two_of_the_issues_branches_exits_2_naming_both_and_the_requested_one_creating_no_worktree_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "two-upstream")
    bare = tmp_path / "two-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "two-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    for branch in ("tdd/3765-alpha-beta", "tdd/3765-epsilon"):
        scratch_git(clone, "branch", branch)
        scratch_git(clone, "push", "-q", "origin", branch)
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, err = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out, os.path.exists(want),
            [name in err for name in ("tdd/3765-alpha-beta", "tdd/3765-epsilon", "tdd/3765-gamma-delta")]) == (
        2, "", False, [True, True, True])


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_a_resume_under_another_slug_with_two_origin_only_branches_exits_2_naming_both_and_the_requested_one_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "two-remote-upstream")
    bare = tmp_path / "two-remote-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "two-remote-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    for branch in ("tdd/3765-alpha-beta", "tdd/3765-epsilon"):
        scratch_git(clone, "branch", branch)
        scratch_git(clone, "push", "-q", "origin", branch)
        scratch_git(clone, "branch", "-q", "-D", branch)
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, err = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out, os.path.exists(want),
            [name in err for name in ("tdd/3765-alpha-beta", "tdd/3765-epsilon", "tdd/3765-gamma-delta")]) == (
        2, "", False, [True, True, True])


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_a_resume_under_another_slug_with_one_local_and_a_different_origin_only_branch_exits_2_naming_both_issue_3765(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "mixed-upstream")
    bare = tmp_path / "mixed-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], capture_output=True)
    clone = tmp_path / "mixed-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], capture_output=True)
    scratch_git(clone, "branch", "tdd/3765-alpha-beta")
    scratch_git(clone, "branch", "tdd/3765-epsilon")
    scratch_git(clone, "push", "-q", "origin", "tdd/3765-epsilon")
    scratch_git(clone, "branch", "-q", "-D", "tdd/3765-epsilon")
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, err = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out, os.path.exists(want),
            [name in err for name in ("tdd/3765-alpha-beta", "tdd/3765-epsilon", "tdd/3765-gamma-delta")]) == (
        2, "", False, [True, True, True])


@pytest.mark.process("git clone of a local bare origin whose branches were pushed from another repository, so untracked")
def test_two_origin_branches_this_clone_never_fetched_exit_2_naming_both_and_the_requested_one_creating_no_worktree_or_branch_issue_6937(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "unfetched-upstream")
    bare = tmp_path / "unfetched-origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(upstream), str(bare)], check=True, capture_output=True)
    clone = tmp_path / "unfetched-clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], check=True, capture_output=True)
    for branch in ("tdd/3765-alpha-beta", "tdd/3765-epsilon"):
        scratch_git(upstream, "push", "-q", str(bare), "main:refs/heads/" + branch)
    monkeypatch.setattr(issue_worktree.github, "gh_issue_view", lambda issue, field: "taken:main")
    want = scratch_wt_path(clone, 3765)

    code, out, err = run_cli(issue_worktree, ["3765", "gamma-delta"], cwd=clone)

    assert (code, out, os.path.exists(want), scratch_git(clone, "branch", "--list", "tdd/*"),
            [name in err for name in ("tdd/3765-alpha-beta", "tdd/3765-epsilon", "tdd/3765-gamma-delta")]) == (
        2, "", False, "", [True, True, True])

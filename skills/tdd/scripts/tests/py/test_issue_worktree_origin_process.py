"""Process cases of issue_worktree.py cutting from origin: its default branch, its tip, a failed fetch and no remote."""
import importlib
import os
import shutil
import subprocess
import sys

import pytest

from issue_worktree_process_support import (
    case_works_in_its_scratch_tree,  # noqa: F401
    scratch_clone,
    scratch_registry,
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


@pytest.mark.process("git clone and git worktree add on scratch repositories, origin ahead of the clone")
def test_origins_default_branch_is_ahead_of_the_local_one_cuts_tdd_35_from_remote_tip_from_origins_tip(
        tmp_path, issue_worktree, run_cli):
    upstream, clone = scratch_clone(tmp_path, "ahead")
    scratch_git(upstream, "commit", "-q", "--allow-empty", "-m", "landed while the clone was busy")
    remote_tip = scratch_git(upstream, "rev-parse", "main")
    want = scratch_wt_path(clone, 35)

    code, out, _ = run_cli(issue_worktree, ["35", "from-remote-tip"], cwd=clone)

    assert (code, out.strip(), scratch_git(want, "rev-parse", "HEAD")) == (0, want, remote_tip)


@pytest.mark.process("git clone and git worktree add on scratch repositories, the clone's refs and tree read back")
def test_creating_the_issue_branch_leaves_the_local_default_branch_ref_and_the_callers_working_tree_untouched(
        tmp_path, issue_worktree, run_cli):
    upstream, clone = scratch_clone(tmp_path, "untouched")
    (upstream / "landed.txt").write_text("landed while the clone was busy\n")
    scratch_git(upstream, "add", "landed.txt")
    scratch_git(upstream, "commit", "-q", "-m", "landed while the clone was busy")
    def seen():
        return (scratch_git(clone, "rev-parse", "refs/heads/main"), scratch_git(clone, "rev-parse", "HEAD"),
                scratch_git(clone, "branch", "--show-current"),
                scratch_git(clone, "status", "--porcelain", "--untracked-files=no"),
                (clone / "landed.txt").exists())
    before = seen()

    code = run_cli(issue_worktree, ["37", "leave-the-clone-alone"], cwd=clone)[0]

    assert (code, seen()) == (0, before)


@pytest.mark.process("git clone and git worktree add on scratch repositories, the new branch's upstream read back")
def test_the_new_issue_branch_has_no_upstream(tmp_path, issue_worktree, run_cli):
    _, clone = scratch_clone(tmp_path, "no-tracking")
    want = scratch_wt_path(clone, 39)

    code, out, _ = run_cli(issue_worktree, ["39", "no-upstream"], cwd=clone)

    assert (code, out.strip(), scratch_git(clone, "for-each-ref", "--format=%(upstream:short)",
                                           "refs/heads/tdd/39-no-upstream")) == (0, want, "")


@pytest.mark.process("git worktree list on a scratch clone whose git fetch fails")
def test_the_fetch_fails_exits_2_with_a_diagnostic_on_stderr_nothing_on_stdout_and_no_worktree_or_branch_created(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    _, clone = scratch_clone(tmp_path, "unreachable")
    want = scratch_wt_path(clone, 41)
    before = scratch_registry(clone)
    real_run = subprocess.run

    def run(args, **kwargs):
        if list(args)[:2] == ["git", "fetch"]:
            sys.stderr.write("fatal: unable to access remote\n")
            return subprocess.CompletedProcess(args, 128)
        return real_run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)

    code, out, err = run_cli(issue_worktree, ["41", "fetch-fails"], cwd=clone)

    assert (code, out, "fetch" in err, os.path.exists(want), scratch_registry(clone)) == (2, "", True, False, before)


@pytest.mark.process("git worktree add on a scratch repository with no remote, the new worktree read back")
def test_no_remote_at_all_cuts_tdd_43_no_remote_from_the_local_main_without_going_to_a_remote(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "no-remote")
    main_tip = scratch_git(repo, "rev-parse", "main")
    scratch_git(repo, "switch", "-q", "-c", "side")
    scratch_git(repo, "commit", "-q", "--allow-empty", "-m", "work on side")
    want = scratch_wt_path(repo, 43)

    code, out, err = run_cli(issue_worktree, ["43", "no-remote"], cwd=repo)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD"),
            err) == (0, want, "tdd/43-no-remote", main_tip, "")


@pytest.mark.process("git worktree add on a scratch clone whose origin is gone, the existing branch checked out")
def test_resume_onto_an_existing_issue_branch_with_the_remote_unreachable_checks_it_out_as_it_is(
        tmp_path, issue_worktree, run_cli):
    upstream, clone = scratch_clone(tmp_path, "resume-no-fetch")
    scratch_git(clone, "switch", "-q", "-c", "tdd/45-resume-no-fetch")
    scratch_git(clone, "commit", "-q", "--allow-empty", "-m", "work from the previous run")
    branch_tip = scratch_git(clone, "rev-parse", "tdd/45-resume-no-fetch")
    scratch_git(clone, "switch", "-q", "main")
    shutil.rmtree(upstream)
    want = scratch_wt_path(clone, 45)

    code, out, err = run_cli(issue_worktree, ["45", "resume-no-fetch"], cwd=clone)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD"),
            err) == (0, want, "tdd/45-resume-no-fetch", branch_tip, "")


@pytest.mark.process("git clone and git worktree add on scratch repositories, origin/HEAD removed from the clone")
def test_origin_remote_without_origin_head_cuts_tdd_47_no_origin_head_from_the_freshly_fetched_tip(
        tmp_path, issue_worktree, run_cli):
    upstream, clone = scratch_clone(tmp_path, "no-origin-head")
    scratch_git(upstream, "commit", "-q", "--allow-empty", "-m", "landed while the clone was busy")
    remote_tip = scratch_git(upstream, "rev-parse", "main")
    scratch_git(clone, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    want = scratch_wt_path(clone, 47)

    code, out, _ = run_cli(issue_worktree, ["47", "no-origin-head"], cwd=clone)

    assert (scratch_git(clone, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"), code, out.strip(),
            scratch_git(want, "rev-parse", "HEAD")) == ("", 0, want, remote_tip)


@pytest.mark.process("git clone and git worktree add on scratch repositories, the remote's default a develop branch")
def test_origin_whose_default_is_develop_with_a_local_main_and_no_origin_head_cuts_tdd_865_from_develop_not_main(
        tmp_path, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "develop-upstream")
    main_only_tip = scratch_git(upstream, "rev-parse", "main")
    scratch_git(upstream, "switch", "-q", "-c", "develop")
    scratch_git(upstream, "commit", "-q", "--allow-empty", "-m", "work on the default branch")
    develop_tip = scratch_git(upstream, "rev-parse", "develop")
    clone = tmp_path / "develop-clone"
    subprocess.run(["git", "clone", "-q", str(upstream), str(clone)], capture_output=True)
    scratch_git(clone, "branch", "main", "refs/remotes/origin/main")
    scratch_git(clone, "config", "remote.origin.followRemoteHEAD", "never")
    scratch_git(clone, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    want = scratch_wt_path(clone, 865)

    code, out, err = run_cli(issue_worktree, ["865", "develop-default"], cwd=clone)

    assert (scratch_git(clone, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"),
            scratch_git(clone, "rev-parse", "--verify", "--quiet", "refs/heads/main"), code, out.strip(),
            scratch_git(want, "rev-parse", "HEAD")) == ("", main_only_tip, 0, want, develop_tip)
    assert err == ""


@pytest.mark.process("git worktree list on a scratch clone whose origin is gone and records no origin/HEAD")
def test_origin_whose_default_cannot_be_resolved_and_no_origin_head_exits_2_naming_origin_head_and_creates_no_worktree(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    real_run = subprocess.run

    def silent_remote(args, **kwargs):
        if list(args[:2]) == ["git", "ls-remote"]:
            return subprocess.CompletedProcess(args, 0, "", "")
        if list(args[:2]) == ["git", "fetch"]:
            return subprocess.CompletedProcess(args, 128, "", "fatal: unable to access remote\n")
        return real_run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", silent_remote)
    _, clone = scratch_clone(tmp_path, "unresolvable")
    scratch_git(clone, "config", "remote.origin.followRemoteHEAD", "never")
    scratch_git(clone, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    scratch_git(clone, "remote", "set-url", "origin", str(tmp_path / "unresolvable-gone"))
    want = scratch_wt_path(clone, 866)
    before = scratch_registry(clone)

    code, out, err = run_cli(issue_worktree, ["866", "unresolvable-default"], cwd=clone)

    assert (scratch_git(clone, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"), code, out,
            "refs/remotes/origin/HEAD" in err, os.path.exists(want), scratch_registry(clone) == before) == (
        "", 2, "", True, False, True)


@pytest.mark.process("git clone and git worktree add on scratch repositories, a local branch one commit ahead of its remote")
def test_a_local_branch_ahead_of_its_remote_is_checked_out_at_its_own_tip_not_rewound_to_the_remotes(
        tmp_path, issue_worktree, run_cli):
    upstream, clone = scratch_clone(tmp_path, "local-ahead")
    scratch_git(upstream, "switch", "-q", "-c", "tdd/53-local-ahead")
    scratch_git(upstream, "commit", "-q", "--allow-empty", "-m", "the tip the previous run pushed")
    remote_branch_tip = scratch_git(upstream, "rev-parse", "tdd/53-local-ahead")
    scratch_git(upstream, "switch", "-q", "main")
    scratch_git(clone, "fetch", "-q", "origin")
    scratch_git(clone, "switch", "-q", "-c", "tdd/53-local-ahead", "origin/tdd/53-local-ahead")
    scratch_git(clone, "commit", "-q", "--allow-empty", "-m", "committed by the last run and never pushed")
    local_branch_tip = scratch_git(clone, "rev-parse", "tdd/53-local-ahead")
    scratch_git(clone, "switch", "-q", "main")
    want = scratch_wt_path(clone, 53)

    code, out, _ = run_cli(issue_worktree, ["53", "local-ahead"], cwd=clone)

    assert local_branch_tip != remote_branch_tip
    assert (scratch_git(clone, "rev-parse", "--verify", "--quiet", "refs/heads/tdd/53-local-ahead"),
            scratch_git(clone, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/tdd/53-local-ahead"),
            code, out.strip(), scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD")) == (
        local_branch_tip, remote_branch_tip, 0, want, "tdd/53-local-ahead", local_branch_tip)


@pytest.mark.process("git clone and git worktree add on scratch repositories, a name in neither ref namespace")
def test_a_name_in_neither_namespace_in_a_repo_with_a_remote_is_still_cut_from_the_default_branch(
        tmp_path, issue_worktree, run_cli):
    upstream, clone = scratch_clone(tmp_path, "neither")
    scratch_git(upstream, "switch", "-q", "-c", "tdd/99-some-other-run")
    scratch_git(upstream, "commit", "-q", "--allow-empty", "-m", "another issue's run, pushed")
    scratch_git(upstream, "switch", "-q", "main")
    scratch_git(clone, "fetch", "-q", "origin")
    main_tip = scratch_git(clone, "rev-parse", "main")
    want = scratch_wt_path(clone, 55)
    assert scratch_git(clone, "rev-parse", "--verify", "--quiet", "refs/heads/tdd/55-neither") == ""

    code, out, _ = run_cli(issue_worktree, ["55", "neither"], cwd=clone)

    assert (scratch_git(clone, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/tdd/55-neither"),
            code, out.strip(), scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD")) == (
        "", 0, want, "tdd/55-neither", main_tip)

"""Process cases split from test_issue_worktree.py: they start a real process or put a local fake in front of one."""
import importlib
import os
import pathlib
import subprocess
import sys

import pytest

from issue_worktree_process_support import (
    case_works_in_its_scratch_tree,  # noqa: F401
    scratch_registry,
    scratch_repo,
    scratch_wt_path,
)
from test_run_dir_process import bare_repository, separate_git_dir, submodule


@pytest.fixture
def issue_worktree():
    return importlib.import_module("veri.issue_worktree")


def scratch_git(repo, *args):
    """Real git in <repo> under a fixed identity; its stdout, stripped."""
    done = subprocess.run(["git", "-C", str(repo), "-c", "user.name=veri", "-c", "user.email=veri@example.test", *args],
                          capture_output=True, text=True)
    return done.stdout.strip()


def scratch_linked(repo, name, branch):
    path = repo.parent.resolve() / name
    scratch_git(repo, "worktree", "add", "-q", "-b", branch, str(path), "main")
    return path


@pytest.mark.process("git worktree add on a scratch repository, read back with git rev-parse")
def test_fresh_call_creates_a_worktree_at_dot_tdd_wt_7_on_a_new_branch_off_the_default_branch_and_prints_its_path(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "fresh")
    main_tip = scratch_git(repo, "rev-parse", "main")
    scratch_git(repo, "switch", "-q", "-c", "side")
    scratch_git(repo, "commit", "-q", "--allow-empty", "-m", "work on side")
    want = scratch_wt_path(repo, 7)

    code, out, _ = run_cli(issue_worktree, ["7", "add-worktree"], cwd=repo)

    assert (code, out.strip(), scratch_git(want, "rev-parse", "--show-toplevel"),
            scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD")) == (
        0, want, want, "tdd/7-add-worktree", main_tip)


@pytest.mark.process("git worktree add on a scratch repository whose path holds the run state a conductor seeds")
def test_fresh_cut_leaves_no_handed_back_marker_with_the_path_alone_on_stdout_issue_2460(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "unmarked")
    want = scratch_wt_path(repo, 12)
    state = pathlib.Path(want, ".tdd")
    state.mkdir(parents=True)
    (state / "events.jsonl").write_bytes(b'{"event":"seeded"}\n')
    (state / "conductor.pid").write_bytes(b"4242\n")

    code, out, err = run_cli(issue_worktree, ["12", "unmarked"], cwd=repo)

    assert (code, out, err, sorted(p.name for p in state.iterdir())) == (
        0, want + "\n", "", ["conductor.pid", "events.jsonl"])


@pytest.mark.process("git worktree add on a scratch repository whose path holds the run state a conductor seeds")
def test_fresh_call_cuts_the_worktree_and_keeps_the_seeded_events_and_conductor_pid_issue_2249(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "seeded")
    want = scratch_wt_path(repo, 11)
    state = pathlib.Path(want, ".tdd")
    state.mkdir(parents=True)
    (state / "events.jsonl").write_bytes(b'{"event":"seeded"}\n')
    (state / "conductor.pid").write_bytes(b"4242\n")

    code, out, _ = run_cli(issue_worktree, ["11", "seeded-state"], cwd=repo)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"),
            (state / "events.jsonl").read_bytes(), (state / "conductor.pid").read_bytes()) == (
        0, want, "tdd/11-seeded-state", b'{"event":"seeded"}\n', b"4242\n")


@pytest.mark.process("git worktree add twice on a scratch repository, its registry read back")
def test_second_call_prints_the_same_path_exits_0_and_creates_nothing_new(tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "again")
    want = scratch_wt_path(repo, 9)

    first = run_cli(issue_worktree, ["9", "resume-me"], cwd=repo)
    before = scratch_registry(repo)
    second = run_cli(issue_worktree, ["9", "resume-me"], cwd=repo)

    assert (first[0], second[0], second[1].strip(), first[1], scratch_registry(repo)) == (
        0, 0, want, second[1], before)


@pytest.mark.process("git worktree add on a scratch repository whose branch another worktree holds")
def test_branch_checked_out_elsewhere_exits_2_naming_that_worktree_and_touches_nothing(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "taken")
    other = scratch_linked(repo, "taken-elsewhere", "tdd/11-collide")
    mine = scratch_wt_path(repo, 11)
    before = scratch_registry(repo)

    code, out, err = run_cli(issue_worktree, ["11", "collide"], cwd=repo)

    assert (code, out, str(other) in err, os.path.exists(mine), scratch_registry(repo)) == (2, "", True, False, before)


@pytest.mark.process("git worktree remove on scratch repositories, a clean worktree and one with a staged file")
def test_remove_removes_a_clean_worktree_and_refuses_one_with_uncommitted_changes_with_exit_2(
        tmp_path, issue_worktree, run_cli):
    clean = scratch_repo(tmp_path / "remove-clean")
    want = scratch_wt_path(clean, 13)
    run_cli(issue_worktree, ["13", "done-with-this"], cwd=clean)

    clean_code = run_cli(issue_worktree, ["--remove", "13"], cwd=clean)[0]

    assert (clean_code, "worktree %s" % want in scratch_registry(clean)[0], os.path.exists(want)) == (0, False, False)

    dirty = scratch_repo(tmp_path / "remove-dirty")
    held = scratch_wt_path(dirty, 14)
    run_cli(issue_worktree, ["14", "still-working"], cwd=dirty)
    pathlib.Path(held, "notes.txt").write_text("work in progress\n")
    scratch_git(held, "add", "notes.txt")
    before = scratch_registry(dirty)

    dirty_code = run_cli(issue_worktree, ["--remove", "14"], cwd=dirty)[0]

    assert (dirty_code, os.path.exists(os.path.join(held, "notes.txt")), scratch_registry(dirty)) == (2, True, before)


@pytest.mark.process("git worktree remove on a scratch repository whose worktree holds a pinned scripts copy")
def test_remove_of_a_clean_worktree_holding_the_pinned_scripts_copy_succeeds_and_the_copy_goes_with_it_issue_2627(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "remove-pinned")
    held = scratch_wt_path(repo, 2627)
    run_cli(issue_worktree, ["2627", "pinned-copy"], cwd=repo)
    kept = pathlib.Path(held, ".tdd", "pinned-scripts")
    kept.mkdir(parents=True)
    (kept / "status.sh").write_text("#!/bin/sh\n")
    (kept / ".gitignore").write_text("*\n")

    code = run_cli(issue_worktree, ["--remove", "2627"], cwd=repo)[0]

    assert (code, os.path.exists(kept), os.path.exists(held)) == (0, False, False)


@pytest.mark.process("git worktree add on a scratch repository holding the branch already")
def test_existing_branch_no_worktree_checks_the_branch_out_into_dot_tdd_wt_17_instead_of_failing_on_dash_b(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "existing-branch")
    scratch_git(repo, "switch", "-q", "-c", "tdd/17-resume")
    scratch_git(repo, "commit", "-q", "--allow-empty", "-m", "work from the previous run")
    branch_tip = scratch_git(repo, "rev-parse", "tdd/17-resume")
    scratch_git(repo, "switch", "-q", "main")
    want = scratch_wt_path(repo, 17)

    code, out, _ = run_cli(issue_worktree, ["17", "resume"], cwd=repo)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD")) == (
        0, want, "tdd/17-resume", branch_tip)


@pytest.mark.process("git clone and git worktree add on scratch repositories, origin/HEAD naming trunk")
def test_origin_head_names_a_default_branch_that_is_neither_main_nor_master_cuts_the_new_worktree_from_it(
        tmp_path, issue_worktree, run_cli):
    upstream = scratch_repo(tmp_path / "upstream-trunk")
    scratch_git(upstream, "branch", "-m", "main", "trunk")
    clone = tmp_path / "clone-trunk"
    subprocess.run(["git", "clone", "-q", str(upstream), str(clone)], capture_output=True)
    scratch_git(clone, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    trunk_tip = scratch_git(clone, "rev-parse", "refs/remotes/origin/trunk")
    want = scratch_wt_path(clone, 21)

    code = run_cli(issue_worktree, ["21", "remote-default"], cwd=clone)[0]

    assert (code, scratch_git(want, "rev-parse", "HEAD")) == (0, trunk_tip)


@pytest.mark.process("git worktree add on a scratch repository with only a local master")
def test_no_remote_and_only_a_local_master_cuts_tdd_23_local_master_from_master(tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "local-master")
    scratch_git(repo, "branch", "-m", "main", "master")
    master_tip = scratch_git(repo, "rev-parse", "master")
    scratch_git(repo, "switch", "-q", "-c", "side")
    scratch_git(repo, "commit", "-q", "--allow-empty", "-m", "work on side")
    want = scratch_wt_path(repo, 23)

    code, out, _ = run_cli(issue_worktree, ["23", "local-master"], cwd=repo)

    assert (code, out.strip(), scratch_git(want, "branch", "--show-current"), scratch_git(want, "rev-parse", "HEAD")) == (
        0, want, "tdd/23-local-master", master_tip)


@pytest.mark.process("git worktree list on a scratch repository with neither main nor master")
def test_no_remote_and_no_main_or_master_exits_2_with_a_diagnostic_on_stderr_nothing_on_stdout_and_nothing_created(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "no-default")
    scratch_git(repo, "branch", "-m", "main", "trunk")
    before = scratch_registry(repo)

    code, out, err = run_cli(issue_worktree, ["25", "no-default"], cwd=repo)

    assert (code, out, "default branch" in err, scratch_registry(repo)) == (2, "", True, before)


@pytest.mark.process("git worktree add from a linked worktree of a scratch repository")
def test_called_from_a_linked_worktree_creates_and_prints_the_main_working_trees_dot_tdd_wt_27_not_one_nested_inside_the_caller(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "from-linked")
    linked = scratch_linked(repo, "from-linked-session", "session")
    want = scratch_wt_path(repo, 27)

    code, out, _ = run_cli(issue_worktree, ["27", "from-linked"], cwd=linked)

    assert (code, out.strip(), scratch_git(want, "rev-parse", "--show-toplevel"),
            os.path.exists(scratch_wt_path(linked, 27))) == (0, want, want, False)


@pytest.mark.process("git worktree add in a submodule checkout and in a --separate-git-dir checkout")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_called_in_a_checkout_whose_git_directory_lives_elsewhere_cuts_and_prints_its_dot_tdd_wt_7_6671(
        tmp_path, issue_worktree, run_cli, make_checkout):
    checkout = make_checkout(tmp_path)
    want = scratch_wt_path(checkout, 7)

    code, out, _ = run_cli(issue_worktree, ["7", "elsewhere"], cwd=checkout)

    assert (code, out, scratch_git(want, "branch", "--show-current")) == (0, want + "\n", "tdd/7-elsewhere")


@pytest.mark.process("git worktree add in a linked worktree of a bare repository")
def test_called_in_a_linked_worktree_of_a_bare_repository_refuses_in_one_line_and_adds_no_worktree_6671(
        tmp_path, issue_worktree, run_cli):
    bare = bare_repository(tmp_path)
    linked = scratch_linked(bare, "outside", "r")
    before = scratch_registry(bare)

    code, out, err = run_cli(issue_worktree, ["7", "nowhere"], cwd=linked)

    lines = err.splitlines()
    assert (code, out, len(lines), lines[0].startswith("issue-worktree: "),
            "main working tree cannot be found" in lines[0], scratch_registry(bare)) == (2, "", 1, True, True, before)


@pytest.mark.process("git worktree add from a linked worktree, then again from the main working tree")
def test_created_from_a_linked_worktree_called_again_from_the_main_working_tree_prints_the_same_path_and_creates_nothing(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "cross-caller")
    linked = scratch_linked(repo, "cross-caller-session", "cross-session")
    want = scratch_wt_path(repo, 29)

    first = run_cli(issue_worktree, ["29", "cross-caller"], cwd=linked)
    before = scratch_registry(repo)
    second = run_cli(issue_worktree, ["29", "cross-caller"], cwd=repo)

    assert (first[0], second[0], second[1].strip(), second[1], scratch_registry(repo)) == (
        0, 0, want, first[1], before)


@pytest.mark.process("git worktree remove from a linked worktree of a scratch repository")
def test_remove_from_a_linked_worktree_removes_the_main_working_trees_dot_tdd_wt_31(tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "remove-from-linked")
    want = scratch_wt_path(repo, 31)
    run_cli(issue_worktree, ["31", "remove-from-linked"], cwd=repo)
    linked = scratch_linked(repo, "remove-from-linked-session", "remove-session")

    code = run_cli(issue_worktree, ["--remove", "31"], cwd=linked)[0]

    assert (code, "worktree %s" % want in scratch_registry(repo)[0], os.path.exists(want)) == (0, False, False)


@pytest.mark.process("git worktree add through a symlinked path to a scratch repository, its registry read back")
def test_reached_through_a_symlinked_path_prints_the_resolved_path_git_itself_lists_for_the_worktree(
        tmp_path, issue_worktree, run_cli):
    repo = scratch_repo(tmp_path / "symlinked")
    via = tmp_path / "reached-by-symlink"
    via.symlink_to(repo)
    want = scratch_wt_path(repo, 33)

    code, out, _ = run_cli(issue_worktree, ["33", "through-symlink"], env={"PWD": str(via)}, cwd=via)

    assert (code, out.strip(), "worktree %s" % out.strip() in scratch_registry(repo)[0].split("\n")) == (0, want, True)


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_fresh_launch_onto_an_issue_whose_origin_branch_another_lane_claimed_exits_2_already_on_origin_and_creates_no_worktree_issue_3096(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], capture_output=True)
    seed = scratch_repo(tmp_path / "seed")
    scratch_git(seed, "switch", "-q", "-c", "tdd/9-slug")
    scratch_git(seed, "commit", "-q", "--allow-empty", "-m", "ledger")
    scratch_git(seed, "push", "-q", str(origin), "main", "tdd/9-slug")
    clone = tmp_path / "lane"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], capture_output=True)
    monkeypatch.setattr(sys.modules["github"], "gh_issue_view", lambda number, field: "taken:other\n", raising=False)
    want = scratch_wt_path(clone, 9)

    code, out, err = run_cli(issue_worktree, ["9", "slug"], cwd=clone)

    assert (code, out, "tdd/9-slug is already on origin — another run" in err,
            os.path.exists(want)) == (2, "", True, False)


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_resume_by_the_lane_that_took_the_issue_recreates_the_worktree_at_the_origin_branch_tip_with_its_committed_ledger_issue_3096(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], capture_output=True)
    seed = scratch_repo(tmp_path / "seed")
    scratch_git(seed, "switch", "-q", "-c", "tdd/9-slug")
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-9.md").write_text("- [x] done step\n")
    scratch_git(seed, "add", ".tdd/issue-9.md")
    scratch_git(seed, "commit", "-q", "-m", "ledger")
    scratch_git(seed, "push", "-q", str(origin), "main", "tdd/9-slug")
    tip = scratch_git(seed, "rev-parse", "HEAD")
    clone = tmp_path / "lane"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], capture_output=True)
    monkeypatch.setattr(sys.modules["github"], "gh_issue_view", lambda number, field: "taken:main\n", raising=False)
    want = scratch_wt_path(clone, 9)

    code, out, _ = run_cli(issue_worktree, ["9", "slug"], cwd=clone)

    ledger = pathlib.Path(want, ".tdd", "issue-9.md")
    assert (code, out.strip(), ledger.read_text() if ledger.exists() else None,
            scratch_git(want, "rev-parse", "HEAD") if os.path.isdir(want) else None) == (
        0, want, "- [x] done step\n", tip)


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_resume_with_a_veri_label_carrying_a_lane_matches_the_taken_label_of_the_text_after_its_last_colon_issue_3096(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], capture_output=True)
    seed = scratch_repo(tmp_path / "seed")
    scratch_git(seed, "switch", "-q", "-c", "tdd/9-slug")
    scratch_git(seed, "commit", "-q", "--allow-empty", "-m", "ledger")
    scratch_git(seed, "push", "-q", str(origin), "main", "tdd/9-slug")
    clone = tmp_path / "lane"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], capture_output=True)
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:other")
    monkeypatch.setattr(sys.modules["github"], "gh_issue_view", lambda number, field: "taken:other\n", raising=False)
    want = scratch_wt_path(clone, 9)

    code, out, _ = run_cli(issue_worktree, ["9", "slug"], cwd=clone)

    assert (code, out.strip(), os.path.isdir(want)) == (0, want, True)


@pytest.mark.process("git clone, push and worktree add against a local bare repository as origin")
def test_resume_by_lane_ma_is_refused_when_the_issue_carries_taken_main_since_the_lane_label_matches_whole_issue_3096(
        tmp_path, monkeypatch, issue_worktree, run_cli):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], capture_output=True)
    seed = scratch_repo(tmp_path / "seed")
    scratch_git(seed, "switch", "-q", "-c", "tdd/9-slug")
    scratch_git(seed, "commit", "-q", "--allow-empty", "-m", "ledger")
    scratch_git(seed, "push", "-q", str(origin), "main", "tdd/9-slug")
    clone = tmp_path / "lane"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], capture_output=True)
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:ma")
    monkeypatch.setattr(sys.modules["github"], "gh_issue_view", lambda number, field: "taken:main\n", raising=False)
    want = scratch_wt_path(clone, 9)

    code, out, _ = run_cli(issue_worktree, ["9", "slug"], cwd=clone)

    assert (code, out, os.path.exists(want)) == (2, "", False)

"""Cases for veri/verify.py that start a real process: verify.sh rebase."""
import importlib
import subprocess

import pytest

from repo_builder import new_repo, origin_head_at
from verify_process_support import (
    SPEC,
    based,
    no_ambient_leaf_args,  # noqa: F401
)


@pytest.mark.process("a real git scratch repository whose rebased range the marker check reads, and a stub claude that records any start")
def test_verify_sh_rebase_exits_1_without_launching_the_leaf_naming_the_commit_and_file_that_added_a_conflict_marker_a_later_commit_removed_2516(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "docs").mkdir()
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 2 |\n")
    onto = commit("onto")
    origin_head_at(repo)
    (repo / "docs" / "backend.md").write_text(
        "| a | b |\n|---|---|\n<<<<<<< HEAD\n| 1 | 2 |\n=======\n| 1 | 3 |\n>>>>>>> topic\n")
    marked = commit("rebase resolution keeping the markers")
    (repo / "notes.txt").write_text("unrelated\n")
    commit("an unrelated commit")
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 3 |\n")
    commit("a later commit removes the markers")
    pre_rebase = onto
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(repo), "rebase", str(tmp_path / "spec.md"), onto, pre_rebase],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, marked in out, "docs/backend.md" in out, started.exists()) == (1, True, True, False)


@pytest.mark.process("a real git scratch repository whose rebased range the marker check reads, and a stub claude that records any start")
def test_verify_sh_rebase_exits_1_without_launching_the_leaf_when_a_commit_added_only_a_closing_conflict_marker_2516(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "docs").mkdir()
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 2 |\n")
    onto = commit("onto")
    origin_head_at(repo)
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 2 |\n>>>>>>> topic\n")
    marked = commit("rebase resolution keeping a closing marker")
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 3 |\n")
    commit("a later commit removes the marker")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(repo), "rebase", str(tmp_path / "spec.md"), onto, onto],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, marked in out, "docs/backend.md" in out, started.exists()) == (1, True, True, False)


@pytest.mark.process("a real git scratch repository whose rebased range the marker check reads, and a stub claude that records any start")
def test_verify_sh_rebase_launches_the_leaf_and_returns_its_verdict_when_no_commit_of_the_range_adds_a_conflict_marker_2516(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "docs").mkdir()
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 2 |\n")
    onto = commit("onto")
    origin_head_at(repo)
    (repo / "docs" / "backend.md").write_text("Title\n=======\n| a | b |\n|---|---|\n| 1 | 3 |\n")
    commit("a clean resolution with a setext heading")
    (repo / "notes.txt").write_text("unrelated\n")
    commit("an unrelated commit")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(repo), "rebase", str(tmp_path / "spec.md"), onto, onto],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, "docs/backend.md" in out, started.exists()) == (0, False, True)


def rebased_repo_and_recorder(tmp_path):
    """A scratch repo with one clean commit past <onto>, and a stub claude that records any start."""
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "docs").mkdir()
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 2 |\n")
    onto = commit("onto")
    origin_head_at(repo)
    (repo / "notes.txt").write_text("unrelated\n")
    commit("a clean rebased commit")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    return repo, onto, claude, started


def run_rebase_verify(run_cli, tmp_path, repo, onto, claude):
    return run_cli(
        importlib.import_module("veri.verify"), [*based(repo), "rebase", str(tmp_path / "spec.md"), onto, onto],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)


@pytest.mark.process("a real git scratch repository whose working tree holds an uncommitted change to a tracked file, and a stub claude that records any start")
def test_verify_sh_rebase_exits_2_without_launching_the_leaf_naming_a_tracked_file_left_modified_and_uncommitted_4552(
        run_cli, tmp_path):
    repo, onto, claude, started = rebased_repo_and_recorder(tmp_path)
    (repo / "docs" / "backend.md").write_text("| a | b |\n|---|---|\n| 1 | 3 |\n")

    code, _, err = run_rebase_verify(run_cli, tmp_path, repo, onto, claude)

    assert (code, err.rstrip().endswith(": docs/backend.md"), started.exists()) == (2, True, False)


@pytest.mark.process("a real git scratch repository whose index file is corrupt, so git status fails, and a stub claude that records any start")
def test_verify_sh_rebase_exits_2_without_launching_the_leaf_when_git_status_fails_4552(run_cli, tmp_path):
    repo, onto, claude, started = rebased_repo_and_recorder(tmp_path)
    (repo / ".git" / "index").write_bytes(b"not an index")

    code, _, err = run_rebase_verify(run_cli, tmp_path, repo, onto, claude)

    assert (code, "git status failed" in err, started.exists()) == (2, True, False)


@pytest.mark.process("a real git scratch repository whose tracked files are committed but which holds an untracked file, and a stub claude that records any start")
def test_verify_sh_rebase_launches_the_leaf_when_only_an_untracked_file_is_present_4552(run_cli, tmp_path):
    repo, onto, claude, started = rebased_repo_and_recorder(tmp_path)
    (repo / "scratch.txt").write_text("untracked\n")

    code, _, _ = run_rebase_verify(run_cli, tmp_path, repo, onto, claude)

    assert (code, started.exists()) == (0, True)

"""Cases for veri/preflight.py that start a real process: detach-command.sh itself, not a fake of it."""
import hashlib
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo
from test_run_dir_process import bare_repository, separate_git_dir, submodule


@pytest.fixture
def detached(tmp_path, monkeypatch):
    """preflight_support.detached in a scratch run directory; every script it names is really run, and its argv kept in `.seen`."""
    support = importlib.import_module("veri.preflight_support")
    (tmp_path / ".tdd").mkdir()
    seen = []

    def run_script(name, *args, cwd=None, env=None):
        seen.append((os.path.basename(name), *args))
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(support, "run_script", run_script)

    def call(name, cmd):
        return support.detached(name, cmd, support.Job(str(tmp_path), dict(os.environ, VERI_POLL="0.05")))

    call.seen = seen
    return call


@pytest.mark.process("the real detach-command.sh, starting and waiting on a detached sh")
def test_a_compound_tier_command_is_run_by_the_real_detach_command_through_a_shell_and_its_output_is_recorded_4856(
        tmp_path, detached):
    code = detached("probe", "echo two words && echo more")

    tdd = tmp_path / ".tdd"
    assert (code, (tdd / "probe.exit").read_text().strip(), (tdd / "probe.out").read_text()) == (0, "0",
                                                                                                 "two words\nmore\n")
    assert detached.seen[0] == ("detach-command.sh", "start", "probe", "sh", "-c", "echo two words && echo more")


@pytest.mark.process("the real detach-command.sh, starting and waiting on a detached sh that fails")
def test_a_tier_command_that_fails_comes_back_non_zero_from_the_real_detach_command(tmp_path, detached):
    code = detached("red", "sh -c 'exit 7'")

    assert (code, (tmp_path / ".tdd" / "red.exit").read_text().strip()) == (1, "7")


def step_one_in(repo, monkeypatch):
    """preflight.check_environment run from <repo>: git really runs there, every other call answers 0; returns its result,
    None when steps 1 and 2 passed."""
    preflight = importlib.import_module("veri.preflight")

    def run_script(name, *args, cwd=None, env=None):
        if os.path.basename(name) != "git":
            return 0, "", ""
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    monkeypatch.chdir(repo)
    return preflight.check_environment()


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in it")
def test_step_1_passes_when_the_only_untracked_path_is_a_worktree_registered_directly_under_the_root_4840(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"README": "x\n"})
    git(repo, "worktree", "add", "-q", ".claude-wt-x", "-b", "x")

    assert step_one_in(repo, monkeypatch) is None


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in it")
def test_step_1_passes_when_the_only_untracked_content_is_a_registered_worktree_below_an_untracked_parent_4840(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"README": "x\n"})
    (repo / "sub").mkdir()
    git(repo, "worktree", "add", "-q", "sub/wt", "-b", "x")

    assert step_one_in(repo, monkeypatch) is None


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in it")
def test_step_1_still_refuses_an_untracked_directory_that_is_no_registered_worktree_beside_one_that_is_4840(
        tmp_path, monkeypatch, capsys):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"README": "x\n"})
    git(repo, "worktree", "add", "-q", ".claude-wt-x", "-b", "x")
    (repo / "junk").mkdir()
    (repo / "junk" / "notes.txt").write_text("x\n")

    code = step_one_in(repo, monkeypatch)

    assert (code, capsys.readouterr().out.splitlines()[-1]) == (1, "stopped at 1 git status --porcelain")


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in a subdirectory of it")
def test_step_1_run_from_a_subdirectory_passes_a_worktree_registered_under_the_root_4840(tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"src__main.py": "x\n"})
    git(repo, "worktree", "add", "-q", ".claude-wt-x", "-b", "x")

    assert step_one_in(repo / "src", monkeypatch) is None


@pytest.mark.process("git makes a submodule or --separate-git-dir checkout, then check_readiness's git calls run in it")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_check_readiness_skips_the_permission_rows_on_the_checkouts_own_record_6671(
        tmp_path, monkeypatch, capsys, make_checkout):
    readiness = importlib.import_module("veri.preflight_readiness")
    checkout = make_checkout(tmp_path)
    (checkout / ".tdd").mkdir()
    origin = hashlib.sha256(git(checkout, "remote", "get-url", "origin").encode()).hexdigest()
    version = readiness.ready_check.PERMISSIONS_CHECK_VERSION
    (checkout / ".tdd" / "permissions-checked").write_text(
        f"login=octo\norigin={origin}\nversion={version}\ndate=2026-01-02\n")
    ready_checks = []

    def run_script(name, *args, cwd=None, env=None):
        if os.path.basename(name) == "ready-check.sh":
            ready_checks.append(args)
            return 0, "", ""
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(readiness.preflight_support, "run_script", run_script)
    monkeypatch.chdir(checkout)

    answer = readiness.check_readiness('{"login": "octo"}')

    assert (answer, ready_checks) == (None, [("--no-suites", "--no-permissions")])
    assert "permission rows skipped: checked 2026-01-02\n" in capsys.readouterr().out


@pytest.mark.process("git makes a bare repository and its linked worktree, then check_readiness's git calls run in it")
def test_check_readiness_runs_the_permission_rows_and_leaves_a_bare_repositorys_record_alone_6671(
        tmp_path, monkeypatch, capsys):
    readiness = importlib.import_module("veri.preflight_readiness")
    bare = bare_repository(tmp_path)
    linked = tmp_path / "linked"
    git(bare, "worktree", "add", "-q", str(linked), "-b", "r")
    (bare / ".tdd").mkdir()
    origin = hashlib.sha256(git(linked, "remote", "get-url", "origin").encode()).hexdigest()
    version = readiness.ready_check.PERMISSIONS_CHECK_VERSION
    record = f"login=octo\norigin={origin}\nversion={version}\ndate=2026-01-02\n"
    (bare / ".tdd" / "permissions-checked").write_text(record)
    passing = "".join(f"ok    {name}\n" for name in readiness.ready_check.permission_row_names())
    ready_checks = []

    def run_script(name, *args, cwd=None, env=None):
        if os.path.basename(name) == "ready-check.sh":
            ready_checks.append(args)
            return 0, passing, ""
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(readiness.preflight_support, "run_script", run_script)
    monkeypatch.chdir(linked)

    answer = readiness.check_readiness('{"login": "octo"}')

    assert (answer, ready_checks) == (None, [("--no-suites",)])
    assert (bare / ".tdd" / "permissions-checked").read_text() == record
    assert "permission rows skipped" not in capsys.readouterr().out

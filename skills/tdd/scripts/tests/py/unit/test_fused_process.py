"""Cases for veri/fused.py and veri/fused_step.py that start a real process: run_script's stdin and its file
redirections, and append_repair's commit."""
import importlib
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo


@pytest.mark.process("a real sh whose stdout and stderr fused.run_script sends to files")
def test_run_script_sends_stdout_and_stderr_to_the_named_files_and_returns_them_empty(tmp_path):
    fused = importlib.import_module("veri.fused")

    got = fused.run_script("/bin/sh", "-c", "echo out; echo err >&2; exit 4", cwd=str(tmp_path), out="o.txt",
                           err="e.txt")

    assert got == (4, "", "")
    assert ((tmp_path / "o.txt").read_text(), (tmp_path / "e.txt").read_text()) == ("out\n", "err\n")


@pytest.mark.process("a real sh reading the stdin fused.run_script feeds it")
def test_run_script_feeds_stdin_and_captures_what_is_not_redirected(tmp_path):
    fused = importlib.import_module("veri.fused")

    assert fused.run_script("/bin/sh", "-c", "wc -l | tr -d ' '; echo e >&2", stdin="a\nb\n",
                            cwd=str(tmp_path)) == (0, "2\n", "e\n")


@pytest.mark.process("git commits of a real repository whose conductor.pid names a real live process")
def test_6185_append_repair_of_a_step_add_committed_makes_one_commit_under_its_subject_and_returns_0(tmp_path):
    fused_step = importlib.import_module("veri.fused_step")
    pid_file = importlib.import_module("veri.pid_file")
    repo = new_repo(tmp_path / "wt")
    git(repo, "config", "user.name", "veri")
    git(repo, "config", "user.email", "veri@example.test")
    base = commit_all(repo, "base", **{".tdd__issue-12.md": "# x\n\n- [x] one ⟦criterion 1⟧\n"
                                       "- [ ] two ⟦diff-checked⟧ ⟦test-quality⟧ ⟦criterion 1⟧\n"})
    conductor = subprocess.Popen(["sleep", "30"])
    try:
        pid_file.record(str(repo / ".tdd" / "conductor.pid"), conductor.pid)
        try:
            got = fused_step.append_repair(fused_step.StageRun("tick", str(repo), "12"),
                                           ["fix it ⟦diff-checked⟧ ⟦quality-repair⟧"], "plan: quality-repair step")
        except fused_step.Stop as stop:
            got = stop.args
    finally:
        conductor.kill()
        conductor.wait()

    assert got == 0
    assert git(repo, "log", "--format=%s", base + "..HEAD").split("\n") == ["plan: quality-repair step"]
    assert git(repo, "show", "HEAD:.tdd/issue-12.md").count("fix it") == 1


@pytest.mark.process("git commits of a real repository with no conductor.pid")
def test_6185_append_repair_of_a_step_add_left_uncommitted_commits_ledger_and_added_file_as_one_commit(tmp_path):
    fused_step = importlib.import_module("veri.fused_step")
    repo = new_repo(tmp_path / "wt")
    git(repo, "config", "user.name", "veri")
    git(repo, "config", "user.email", "veri@example.test")
    base = commit_all(repo, "base", **{".tdd__issue-12.md": "# x\n\n- [x] one ⟦criterion 1⟧\n"
                                       "- [ ] two ⟦diff-checked⟧ ⟦test-quality⟧ ⟦criterion 1⟧\n"})

    got = fused_step.append_repair(fused_step.StageRun("tick", str(repo), "12"),
                                   ["fix it ⟦diff-checked⟧ ⟦quality-repair⟧"], "plan: quality-repair step")

    assert got == 0
    assert git(repo, "log", "--format=%s", base + "..HEAD").split("\n") == ["plan: quality-repair step"]
    assert sorted(git(repo, "show", "--name-only", "--format=", "HEAD").split()) == [
        ".tdd/issue-12-added.md", ".tdd/issue-12.md"]
    assert git(repo, "show", "HEAD:.tdd/issue-12.md").count("fix it") == 1
    assert git(repo, "status", "--porcelain", "--", ".tdd/issue-12.md", ".tdd/issue-12-added.md") == ""

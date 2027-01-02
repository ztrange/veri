"""Process-starting case split from unit/test_fused_process.py, for veri/fused.py: append_repair beside a real live
conductor."""
import importlib
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo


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

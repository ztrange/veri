"""Characterization of how veri/verify_branch.py treats the tip that passed review, driven through main()."""
import importlib
import os

import pytest

BASE = "abc1234def5678"
HEAD = "a" * 40
MOVED = "b" * 40
CALLERS = "c" * 40
REPAIRS_SPENT = "plan: verify-branch repair step\n" * 4


class Processes:
    """A run_script stand-in. In the worktree `git rev-parse HEAD` answers HEAD once and then <later>."""

    def __init__(self, wt, leaf=0, later=(0, MOVED + "\n", ""), launch=0):
        self.wt, self.leaf, self.later, self.launch = wt, leaf, later, launch
        self.started, self.reads = [], 0

    def __call__(self, name, *args, cwd=None, env=None, stdin=None, out=None, err=None, run=None):
        base = os.path.basename(name)
        self.started.append(base)
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "detach-leaf.sh":
            return self.launch, "", ""
        if base == "wait-leaf.sh":
            return self.leaf, "", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            if cwd != self.wt:
                return 0, CALLERS + "\n", ""
            self.reads += 1
            return (0, HEAD + "\n", "") if self.reads == 1 else self.later
        if base == "git" and args[:1] == ("log",):
            return 0, REPAIRS_SPENT, ""
        return 0, "", ""


class Stage:
    def __init__(self, monkeypatch, run_cli, tmp_path):
        self.fused = importlib.import_module("veri.fused")
        self.module = importlib.import_module("veri.verify_branch")
        self.monkeypatch, self.run_cli = monkeypatch, run_cli
        repo = tmp_path / "repo"
        self.wt = repo / ".tdd" / "wt" / "12"
        (self.wt / ".tdd").mkdir(parents=True)
        (repo / ".git").mkdir()
        (self.wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
        (repo / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
        self.elsewhere = tmp_path / "elsewhere"
        (self.elsewhere / ".tdd").mkdir(parents=True)
        (self.elsewhere / ".git").mkdir()
        (self.elsewhere / ".tdd" / "issue-12-preflight").write_text(
            "worktree=%s\nfast_cmd=make quick\n" % self.wt)
        self.passed = self.wt / ".tdd" / "issue-12-branch-passed"
        self.verified = self.wt / ".tdd" / "issue-12-branch-verified"

    def run(self, **answers):
        processes = Processes(str(self.wt), **answers)
        self.monkeypatch.setattr(self.fused, "run_script", processes)
        code, out, err = self.run_cli(self.module, ["12"], cwd=str(self.elsewhere))
        return processes, code, out, err


@pytest.fixture
def stage(monkeypatch, run_cli, tmp_path):
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    return Stage(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("held", [HEAD + "\n", HEAD, "  %s \n\n" % HEAD])
def test_6600_no_leaf_is_launched_when_the_worktrees_passed_file_holds_head(stage, held):
    stage.passed.write_text(held)
    processes, code, _, _ = stage.run()
    assert (code, "detach-leaf.sh" in processes.started, processes.reads) == (0, False, 1)
    assert (stage.passed.read_text(), stage.verified.read_text()) == (held, HEAD + "\n")

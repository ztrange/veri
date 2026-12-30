"""Characterization of how veri/verify_branch.py starts the branch verifier leaf, driven through main()."""
import importlib
import os

import pytest

BASE = "abc1234def5678"
TIP = "f" * 40


class Processes:
    """A run_script stand-in: stop-requested.sh answers <stop>, the leaf's wait runs out."""

    def __init__(self, stop=(3, "")):
        self.stop, self.starts = stop, []

    def __call__(self, name, *args, cwd=None, env=None, stdin=None, out=None, err=None, run=None):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            self.starts.append({"argv": [name, *args], "cwd": cwd, "env": env, "out": out, "err": err,
                                "caller_env": dict(os.environ)})
        if base == "stop-requested.sh":
            return self.stop[0], self.stop[1], ""
        if base == "wait-leaf.sh":
            return 3, "", ""
        if base == "git" and args[:1] == ("rev-parse",):
            return 0, TIP + "\n", ""
        return 0, "", ""


@pytest.fixture
def stage(monkeypatch, run_cli, tmp_path):
    """main(["12"]) called from a directory that is neither the run's worktree nor inside its repository."""
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / "repo" / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / "repo" / ".git").mkdir()
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / "repo" / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / ".tdd").mkdir(parents=True)
    (elsewhere / ".git").mkdir()
    (elsewhere / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make quick\n" % wt)

    def run(processes, env=None):
        monkeypatch.setattr(fused, "run_script", processes)
        return run_cli(verify_branch, ["12"], env=env, cwd=str(elsewhere))

    run.wt, run.repo = str(wt), tmp_path / "repo"
    return run


def test_6600_the_leafs_stdout_is_the_reason_file_and_its_stderr_the_err_file(stage):
    processes = Processes()
    stage(processes)
    [start] = processes.starts
    assert (start["out"], start["err"]) == (".tdd/verify-branch.reason", ".tdd/verify-branch.err")

"""Characterization of how veri/verify_branch.py starts the branch verifier leaf, driven through main()."""
import importlib
import os

import pytest

from conftest import SCRIPTS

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


def test_6600_the_branch_verifier_leaf_starts_in_the_runs_worktree(stage):
    processes = Processes()
    code, out, _ = stage(processes)
    assert [start["cwd"] for start in processes.starts] == [stage.wt]
    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-branch")


def test_6600_the_branch_verifier_leaf_is_started_with_this_whole_command_line(stage):
    processes = Processes()
    stage(processes)
    assert [start["argv"] for start in processes.starts] == [[
        str(SCRIPTS / "detach-leaf.sh"), str(SCRIPTS / "supervise.sh"), "verdict-branch",
        str(SCRIPTS / "run-verdict.sh"), "--fast-cmd", "make quick", "--branch-base", BASE,
        "branch", ".tdd/issue-12-spec.md"]]


def test_6600_the_leaf_gets_the_callers_environment_with_veri_test_cmd_and_veri_issue_set_for_the_run(stage):
    processes = Processes()
    stage(processes, env={"VERI_TEST_CMD": "callers test", "VERI_ISSUE": "999", "CALLERS_OWN": "kept"})
    [start] = processes.starts
    assert start["env"] == dict(start["caller_env"], VERI_TEST_CMD="make quick", VERI_ISSUE="12")
    assert start["env"]["CALLERS_OWN"] == "kept"


def test_6600_the_leafs_stdout_is_the_reason_file_and_its_stderr_the_err_file(stage):
    processes = Processes()
    stage(processes)
    [start] = processes.starts
    assert (start["out"], start["err"]) == (".tdd/verify-branch.reason", ".tdd/verify-branch.err")


def test_6600_with_no_branch_base_record_it_exits_2_and_starts_no_leaf(stage):
    (stage.repo / ".tdd" / "issue-12-branch-base").unlink()
    processes = Processes()
    code, out, _ = stage(processes)
    assert (code, out.splitlines()[-1]) == (2, "stopped at 1 branch-base record of issue 12")
    assert processes.starts == []


@pytest.mark.parametrize("answer, expected, last", [
    ((0, "now\n"), 1, "stopped at 1 stop-requested.sh exit 0 now"),
    ((0, ""), 1, "stopped at 1 stop-requested.sh exit 0"),
    ((1, ""), 1, "stopped at 1 stop-requested.sh exit 1"),
    ((2, ""), 2, "stopped at 1 stop-requested.sh exit 2"),
])
def test_6600_with_a_stop_pending_it_ends_on_that_stop_and_starts_no_leaf(stage, answer, expected, last):
    processes = Processes(stop=answer)
    code, out, _ = stage(processes)
    assert (code, out.splitlines()[-1]) == (expected, last)
    assert processes.starts == []


def test_6600_a_stop_at_the_ledger_still_starts_the_leaf(stage):
    processes = Processes(stop=(0, "at-ledger\n"))
    code, _, _ = stage(processes)
    assert (code, len(processes.starts)) == (3, 1)

"""Cases for revise.sh (PRD 038.9) that start a real process: the shim's usage, and the tree a re-verify judges."""
import importlib
import json
import os
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo

STEP = "one thing works ⟦criterion 1⟧"


@pytest.mark.process("revise.sh's /bin/sh shim exec'd on the interpreter with no argument")
def test_the_shim_with_no_argument_prints_its_usage_and_exits_2_4433(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "revise.sh")], cwd=tmp_path, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)

    assert (ran.returncode, ran.stdout, ran.stderr) == (
        2, "", "usage: revise.sh <n> <phase>  (phase: red, green, refactor or diff)\n")


@pytest.mark.process("git, the worktree whose HEAD and tree revise.sh's re-verify is launched on")
def test_6032_a_refactor_revise_leaving_a_clean_tree_launches_verify_refactor_at_head_and_commits_nothing(
        tmp_path, run_cli, monkeypatch):
    fused = importlib.import_module("veri.fused")
    module = importlib.import_module("veri.revise")
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    head = commit_all(wt, "green", **{".gitignore": ".tdd/\n", "src__a.py": "a = 1\n"})
    files = {"issue-12-branch-base": head + "\n",
             "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % wt,
             "issue-12.md": "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n" % STEP,
             "issue-12-spec.md": "# spec\n",
             "issue-12-red-half": "step=%s\ntest_path=tests/test_a.py\n" % STEP,
             "issue-12-refactor-half-rejected-wait": json.dumps(
                 {"conductor": None, "at": "verdict-refactor", "step": STEP,
                  "values": {"green_sha": head, "test_path": "tests/test_a.py"}}),
             "revise-refactor-1.out": "the revise-refactor-1 report\n",
             "verify-refactor.reason": "VERDICT: REJECT\nduplicated code\n"}
    (wt / ".tdd").mkdir()
    for name, text in files.items():
        (wt / ".tdd" / name).write_text(text)
    real, heads_at_verdict = fused.run_script, []

    def run_script(name, *args, **kw):
        if name == "git":
            return real(name, *args, **kw)
        script = os.path.basename(name)
        if script == "detach-leaf.sh" and args[1] == "verdict-refactor":
            heads_at_verdict.append(git(wt, "rev-parse", "HEAD"))
        if script == "stop-requested.sh":
            return 3, "", ""
        return 0, "OUTCOME: REWRITTEN\n" if script == "extract-result.sh" else "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    identity = {"GIT_%s_%s" % (who, key): value for who in ("AUTHOR", "COMMITTER")
                for key, value in (("NAME", "veri"), ("EMAIL", "veri@example.test"))}

    code, out, err = run_cli(module, ["12", "refactor"], env=identity, cwd=str(tmp_path))

    assert code == 0, out + err
    assert heads_at_verdict == [head]
    assert git(wt, "rev-parse", "HEAD") == head


@pytest.mark.process("git, the commit revise.sh makes of the revise leaf's changes before its re-verify")
def test_6032_a_refactor_revise_commits_the_leafs_tracked_and_untracked_changes_before_launching_verify_refactor(
        tmp_path, run_cli, monkeypatch):
    fused = importlib.import_module("veri.fused")
    module = importlib.import_module("veri.revise")
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    head = commit_all(wt, "green", **{".gitignore": ".tdd/\n", "src__a.py": "a = 1\n"})
    files = {"issue-12-branch-base": head + "\n",
             "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % wt,
             "issue-12.md": "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n" % STEP,
             "issue-12-spec.md": "# spec\n",
             "issue-12-red-half": "step=%s\ntest_path=tests/test_a.py\n" % STEP,
             "issue-12-refactor-half-rejected-wait": json.dumps(
                 {"conductor": None, "at": "verdict-refactor", "step": STEP,
                  "values": {"green_sha": head, "test_path": "tests/test_a.py"}}),
             "revise-refactor-1.out": "the revise-refactor-1 report\n",
             "verify-refactor.reason": "VERDICT: REJECT\nduplicated code\n"}
    (wt / ".tdd").mkdir()
    for name, text in files.items():
        (wt / ".tdd" / name).write_text(text)
    real, at_verdict = fused.run_script, []

    def run_script(name, *args, **kw):
        if name == "git":
            return real(name, *args, **kw)
        script = os.path.basename(name)
        if script == "detach-leaf.sh" and args[1] == "revise-refactor-1":
            (wt / "src" / "a.py").write_text("a = 2\n")
            (wt / "helper.py").write_text("b = 1\n")
        if script == "detach-leaf.sh" and args[1] == "verdict-refactor":
            at_verdict.append((git(wt, "diff", "--name-only", head, "HEAD"),
                               git(wt, "status", "--porcelain"),
                               git(wt, "log", "--format=%s", head + "..HEAD")))
        if script == "stop-requested.sh":
            return 3, "", ""
        return 0, "OUTCOME: REWRITTEN\n" if script == "extract-result.sh" else "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    identity = {"GIT_%s_%s" % (who, key): value for who in ("AUTHOR", "COMMITTER")
                for key, value in (("NAME", "veri"), ("EMAIL", "veri@example.test"))}

    code, out, err = run_cli(module, ["12", "refactor"], env=identity, cwd=str(tmp_path))

    assert code == 0, out + err
    [(committed, left, subjects)] = at_verdict
    assert (committed.split(), left.strip()) == (["helper.py", "src/a.py"], "")
    [subject] = subjects.strip().splitlines()
    assert subject.startswith("refactor: ") and "one thing works" in subject

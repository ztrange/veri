"""Cases for step-close.sh (PRD 027.8, #4029) that start a real process: the shim's usage, and the clear, the
`chore: refactor verified` commit and its push made by the real clear-refactor-pending.sh, git and push-branch.sh."""
import importlib
import json
import os
import shlex
import shutil
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo, origin_head_at
from stub_script import write_stub

STEP = "one thing works ⟦criterion 1⟧"
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.com"}
REAL = ("git", "clear-refactor-pending.sh", "push-branch.sh", "next-unchecked.sh", "ledger-steps.sh")


@pytest.mark.process("step-close.sh's /bin/sh shim exec'd on the interpreter with no argument")
def test_4029_the_shim_with_no_argument_prints_its_usage_and_exits_2(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "step-close.sh")], cwd=tmp_path, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)

    assert (ran.returncode, ran.stdout, ran.stderr) == (2, "", "usage: step-close.sh <n>\n")


@pytest.mark.process("step-close's clear, git add and commit, and push-branch.sh to a bare origin, all real")
def test_4029_the_clear_commit_and_push_land_the_cleared_ledger_and_the_owed_file_on_origin(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    step_close = importlib.import_module("veri.step_close")
    real = fused.run_script
    env = {**os.environ, **IDENTITY}

    def git(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin = tmp_path / "origin.git"
    git("init", "-q", "--bare", str(origin), cwd=tmp_path)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    for args in (["init", "-q", "-b", "work"], ["add", "-A"], ["commit", "-q", "-m", "plan"]):
        git(*args, cwd=wt)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] two\n" % STEP)
    for args in (["add", "-f", ".tdd/issue-12.md"], ["commit", "-q", "-m", "green"],
                 ["remote", "add", "origin", str(origin)], ["push", "-q", "-u", "origin", "work"]):
        git(*args, cwd=wt)
    green = git("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("## one thing works\n\n- structural | split g\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-refactor-half").write_text("step=%s\ngreen_sha=%s\nverdict_log=none\n" % (STEP, green))
    (wt / ".tdd" / "stage-rl.t").write_text("100\n")

    def answer(name, *args, **kw):
        base = os.path.basename(name)
        if base in REAL:
            return real(name, *args, **kw)
        return {"stop-requested.sh": (3, "", ""), "criterion-finished.sh": (3, "", ""),
                "run-affordable.sh": (0, "", "")}.get(base, (0, "", ""))

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(step_close, ["12"], cwd=str(tmp_path), env={**IDENTITY, "VERI_ISSUE": "12"})

    assert code == 0, out + err
    assert git("log", "-1", "--format=%s", cwd=wt) == "chore: refactor verified for one thing works (#12)\n"
    assert sorted(git("show", "--name-only", "--format=", "HEAD", cwd=wt).split()) == [
        ".tdd/issue-12-refactor-owed.md", ".tdd/issue-12.md"]
    assert "- [x] %s\n" % STEP in git("show", "HEAD:.tdd/issue-12.md", cwd=wt)
    assert git("rev-parse", "work", cwd=origin) == git("rev-parse", "HEAD", cwd=wt)
    assert out.splitlines()[-1] == "next=cycle"
    assert git("status", "--porcelain", cwd=wt) == ""


@pytest.mark.process("run-step.sh, step-close.sh, tests-frozen.sh, supervise.sh, verify.sh and git, all real, over a"
                     " bare origin, with a stub claude and a stub gh")
@pytest.mark.tree_audit("the scripts directory, copied so the case can give the copy its own prompt template")
def test_6483_run_step_from_step_close_re_records_a_check_helper_case_on_a_pass_and_check_earlier_then_exits_0(
        tmp_path):
    scripts = tmp_path / "scripts"
    shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (scripts / "prompts" / "verify-test-change.md").write_text("{{SHARED}}\n{{TEST_CHANGES}}\n")
    reply = {"type": "result", "subtype": "success", "is_error": False,
             "result": "VERDICT: PASS\nthe case makes every check it made"}
    claude = write_stub(tmp_path / "claude", f"printf '%s\\n' {shlex.quote(json.dumps(reply))}\n")
    (tmp_path / "bin").mkdir()
    write_stub(tmp_path / "bin" / "gh", "exit 0\n")
    env = {k: v for k, v in os.environ.items() if k == "VERI_VENV" or not k.startswith(("VERI_", "CLAUDE_"))}
    env.update(HOME=str(tmp_path), CLAUDE_BIN=str(claude), VERI_ISSUE="12", VERI_STUCK_RETRIES="0",
               VERI_NO_VERDICT_RETRIES="0", VERI_POLL="0.02", PATH=f"{tmp_path / 'bin'}{os.pathsep}{env['PATH']}",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.com")
    earlier = "step one adds a case ⟦criterion 1⟧"
    step = "the sum is tidied ⟦criterion 2⟧"
    helper = "def check(got, want):\n    if got != want:\n        raise AssertionError(got)\n\n\n"
    locked = helper + "def test_sum():\n    check(1 + 2, 3)\n"
    ignored = "".join(line + "\n" for line in importlib.import_module("veri.ensure_run_state_ignored").RULE)

    def run(script, *args, cwd):
        return subprocess.run([str(scripts / script), *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60)

    git(tmp_path, "init", "-q", "--bare", "origin.git")
    main = new_repo(tmp_path / "main")
    base = commit_all(main, "base", **{".gitignore": ignored, "spec.md": "## Problem\n\nx\n"})
    git(main, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(main, "push", "-q", "-u", "origin", "main")
    origin_head_at(main)
    wt = main / ".tdd" / "wt" / "12"
    git(main, "worktree", "add", "-q", "-b", "tdd/12-tidy", str(wt))
    (main / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd").mkdir(exist_ok=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("## Problem\n\nx\n")

    def plan(first, second, subject):
        (wt / ".tdd" / "issue-12.md").write_text(
            "# Plan for #12\n\n- %s\n- %s\n- [ ] a later step ⟦criterion 2⟧\n" % (first % earlier, second % step))
        git(wt, "add", "-f", ".tdd/issue-12.md")
        return commit_all(wt, subject, allow_empty=True)

    plan("[ ] %s", "[ ] %s", "plan")
    (wt / "tests").mkdir()
    suite = wt / "tests" / "test_suite.py"
    suite.write_text(locked)
    recorded = run("tests-frozen.sh", "record", "--step", earlier, "tests/test_suite.py", cwd=wt)
    assert recorded.returncode == 0, recorded.stderr
    commit_all(wt, "red")
    plan("[x] %s", "[ ] %s", "green one")
    green = plan("[x] %s", "[x] %s ⟂ refactor pending", "green two")
    suite.write_text(locked.replace("check(1 + 2, 3)", "got = 1 + 2\n    check(got, 3)"))
    commit_all(wt, "refactor")
    (wt / ".tdd" / "verdict-refactor.exit").write_text("0")
    (wt / ".tdd" / "issue-12-refactor-half").write_text("step=%s\ngreen_sha=%s\nverdict_log=none\n" % (step, green))
    (wt / ".tdd" / "stage-rl.t").write_text("100\n")

    done = run("run-step.sh", "12", "--from", "step-close", cwd=wt)

    assert done.returncode == 0, done.stdout + done.stderr
    assert "verdict-test-change" in done.stdout
    assert "rerecord-approved" in done.stdout
    assert done.stdout.splitlines()[-1] == "next=cycle"
    checked = run("tests-frozen.sh", "check-earlier", ".tdd/issue-12.md", "--step", "a later step ⟦criterion 2⟧", cwd=wt)
    assert (checked.returncode, checked.stdout) == (0, ""), checked.stderr


@pytest.mark.process("run-step.sh, step-close.sh, tests-frozen.sh, supervise.sh, verify.sh and git, all real, over a"
                     " bare origin, with a stub claude and a stub gh")
def test_6483_run_step_from_step_close_re_records_a_moved_and_changed_case_on_a_pass_and_check_earlier_then_exits_0(
        tmp_path):
    reply = {"type": "result", "subtype": "success", "is_error": False,
             "result": "VERDICT: PASS\nanother case makes the check the moved one lost"}
    claude = write_stub(tmp_path / "claude", f"printf '%s\\n' {shlex.quote(json.dumps(reply))}\n")
    (tmp_path / "bin").mkdir()
    write_stub(tmp_path / "bin" / "gh", "exit 0\n")
    env = {k: v for k, v in os.environ.items() if k == "VERI_VENV" or not k.startswith(("VERI_", "CLAUDE_"))}
    env.update(HOME=str(tmp_path), CLAUDE_BIN=str(claude), VERI_ISSUE="12", VERI_STUCK_RETRIES="0",
               VERI_NO_VERDICT_RETRIES="0", VERI_POLL="0.02", PATH=f"{tmp_path / 'bin'}{os.pathsep}{env['PATH']}",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.com")
    earlier = "step one adds a case ⟦criterion 1⟧"
    step = "the sum is tidied ⟦criterion 2⟧"
    locked = "def test_sum():\n    got = 1 + 2\n    assert got == 3\n    assert got > 0\n"
    ignored = "".join(line + "\n" for line in importlib.import_module("veri.ensure_run_state_ignored").RULE)

    def run(script, *args, cwd):
        return subprocess.run([os.path.join(SCRIPTS, script), *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60)

    git(tmp_path, "init", "-q", "--bare", "origin.git")
    main = new_repo(tmp_path / "main")
    base = commit_all(main, "base", **{".gitignore": ignored, "spec.md": "## Problem\n\nx\n"})
    git(main, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(main, "push", "-q", "-u", "origin", "main")
    origin_head_at(main)
    wt = main / ".tdd" / "wt" / "12"
    git(main, "worktree", "add", "-q", "-b", "tdd/12-tidy", str(wt))
    (main / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd").mkdir(exist_ok=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("## Problem\n\nx\n")

    def plan(first, second, subject):
        (wt / ".tdd" / "issue-12.md").write_text(
            "# Plan for #12\n\n- %s\n- %s\n- [ ] a later step ⟦criterion 2⟧\n" % (first % earlier, second % step))
        git(wt, "add", "-f", ".tdd/issue-12.md")
        return commit_all(wt, subject, allow_empty=True)

    plan("[ ] %s", "[ ] %s", "plan")
    (wt / "tests").mkdir()
    suite = wt / "tests" / "test_suite.py"
    suite.write_text(locked)
    recorded = run("tests-frozen.sh", "record", "--step", earlier, "tests/test_suite.py", cwd=wt)
    assert recorded.returncode == 0, recorded.stderr
    commit_all(wt, "red")
    plan("[x] %s", "[ ] %s", "green one")
    green = plan("[x] %s", "[x] %s ⟂ refactor pending", "green two")
    (wt / "tests" / "unit").mkdir()
    (wt / "tests" / "unit" / "test_suite.py").write_text(locked.replace("    assert got > 0\n", ""))
    suite.unlink()
    commit_all(wt, "refactor")
    (wt / ".tdd" / "verdict-refactor.exit").write_text("0")
    (wt / ".tdd" / "issue-12-refactor-half").write_text("step=%s\ngreen_sha=%s\nverdict_log=none\n" % (step, green))
    (wt / ".tdd" / "stage-rl.t").write_text("100\n")

    done = run("run-step.sh", "12", "--from", "step-close", cwd=wt)

    assert done.returncode == 0, done.stdout + done.stderr
    assert "rerecord-approved" in done.stdout
    checked = run("tests-frozen.sh", "check-earlier", ".tdd/issue-12.md", "--step", "a later step ⟦criterion 2⟧", cwd=wt)
    assert (checked.returncode, checked.stdout) == (0, ""), checked.stderr

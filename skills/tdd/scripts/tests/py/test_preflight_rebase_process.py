"""Cases for veri/preflight.py that start a real process: a resume's rebase, its push and the setup command after it."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo


@pytest.mark.process("rebase-onto-default.sh, push-branch.sh --rebased-from and git against a bare origin, all "
                     "real, in a handed-back worktree of a pushed run branch")
@pytest.mark.parametrize("reached_origin", ["pushed, then an unpushed local commit",
                                            "push-branch.sh, then a commit BAIL.md step 5 pushed with git push -u"])
def test_5049_a_resume_rebase_over_a_moved_main_pushes_the_rebased_branch_without_a_refusal(
        tmp_path, monkeypatch, run_cli, reached_origin):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)
    (other / "base.txt").write_text("base\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "base"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    (wt / "work.txt").write_text("work\n")
    for args in (["checkout", "-q", "-b", "tdd/12-x"], ["add", "-A"], ["add", "-f", ".tdd/issue-12.md"],
                 ["commit", "-q", "-m", "work"]):
        run(*args, cwd=wt)
    (wt / "later.txt").write_text("later\n")
    if reached_origin.startswith("pushed"):
        run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
        for args in (["add", "-A"], ["commit", "-q", "-m", "chore: a conductor commit never pushed (#12)"]):
            run(*args, cwd=wt)
    else:
        monkeypatch.setattr(importlib.import_module("veri.pointer_comment"), "after_push", lambda: None)
        pushed = run_cli(importlib.import_module("veri.push_branch"), [], cwd=str(wt),
                         env={**identity, "VERI_ISSUE": "12", "VERI_ACTOR": "conductor", "VERI_PUSH_RETRIES": "0"})
        assert pushed[0] == 0, pushed
        for args in (["add", "-A"], ["commit", "-q", "-m", "chore: the bail's ledger commit (#12)"],
                     ["push", "-q", "-u", "origin", "tdd/12-x"]):
            run(*args, cwd=wt)
    pre = run("rev-parse", "HEAD", cwd=wt).strip()
    (other / "moved.txt").write_text("moved\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "main moved"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "push-branch.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    events = wt / ".tdd" / "events.jsonl"
    tip = run("rev-parse", "HEAD", cwd=wt).strip()
    assert tip != pre
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            events.is_file() and "push-rejected" in events.read_text()) == (0, tip, False), out + err


@pytest.mark.process("preflight then resume-start with git and rebase-onto-default.sh real against a bare origin, the "
                     "develop-rebase leaf stubbed by a real git rebase that settles the conflict")
def test_5336_a_landed_blocker_behind_a_conflicting_sibling_is_in_head_before_the_retried_steps_first_leaf(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    resume_start = importlib.import_module("veri.resume_start")
    fused = importlib.import_module("veri.fused")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity, "GIT_EDITOR": "true"}

    def run(*args, cwd, check=True):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=check,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)
    (other / "shared.txt").write_text("base\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "base"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    (wt / "shared.txt").write_text("the done step's edit\n")
    for args in (["checkout", "-q", "-b", "tdd/12-x"], ["add", "-A"], ["add", "-f", ".tdd/issue-12.md"],
                 ["commit", "-q", "-m", "one (#12)"], ["push", "-q", "-u", "origin", "tdd/12-x"]):
        run(*args, cwd=wt)
    pre = run("rev-parse", "HEAD", cwd=wt).strip()
    (other / "test_blocker.py").write_text("def test_blocker():\n    pass\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "the coverage blocker (#11)"]):
        run(*args, cwd=other)
    blocker = run("rev-parse", "HEAD", cwd=other).strip()
    (other / "shared.txt").write_text("a sibling's edit\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "a sibling"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})
    assert "pre_rebase_sha=" + pre in out, out + err
    assert run("rev-parse", "HEAD", cwd=wt).strip() == pre

    (wt / ".tdd" / "issue-12-run-start").write_text("run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("## Acceptance criteria\n\n- [x] first\n- [ ] second\n")
    calls = []

    def leaf(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        calls.append((what,) + args[:2])
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            run("rebase", "origin/main", cwd=wt, check=False)
            (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
            run("add", "shared.txt", cwd=wt)
            run("-c", "core.editor=true", "rebase", "--continue", cwd=wt)
            (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
            return 0, "", ""
        if what == "extract-result.sh":
            return 0, "REBASE: RESOLVED\n", ""
        if what == "gh":
            return 0, "https://github.com/o/r/pull/77\n", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        if what in ("next-unchecked.sh", "ledger-steps.sh"):
            return 0, "two ⟦criterion 2⟧\n", ""
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", leaf)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=identity)

    names = [c[0] for c in calls]
    assert code == 0, out + err
    assert subprocess.run(["git", "merge-base", "--is-ancestor", blocker, "HEAD"], cwd=wt, timeout=60).returncode == 0
    assert (wt / "test_blocker.py").is_file()
    assert "bail.sh" not in names
    assert names.index("rebase-onto-default.sh") < names.index("next-unchecked.sh")


@pytest.mark.process("git init, commit, clone and push run for real in scratch repositories, then preflight with git, "
                     "rebase-onto-default.sh and worktree-setup.sh real in a handed-back worktree")
def test_a_resume_rebase_that_changes_the_setup_line_runs_the_new_command_before_the_baseline_suite_6279(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    other = new_repo(tmp_path / "other")
    base = commit_all(other, "base", **{"CLAUDE.md": "veri: setup: `echo old >> setup-log`\n",
                                        ".gitignore": "".join(line + "\n" for line in (*rule, "setup-log"))})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(other), str(origin))
    wt = tmp_path / ".tdd" / "wt" / "12"
    git(tmp_path, "clone", "-q", str(origin), str(wt))
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    git(wt, "add", "-f", ".tdd/issue-12.md")
    git(wt, "commit", "-q", "-m", "ledger")
    commit_all(other, "a longer setup line",
               **{"CLAUDE.md": "veri: setup: `echo old >> setup-log && echo new >> setup-log`\n"})
    git(other, "push", "-q", str(origin), "main")
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    log, at_baseline = wt / "setup-log", []

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "worktree-setup.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "detach-command.sh" and args[0] == "start":
            at_baseline.append(log.read_text())
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    assert (code, at_baseline[:1]) == (0, ["old\nold\nnew\n"]), out + err


@pytest.mark.process("git init, commit, clone and push run for real in scratch repositories, then preflight with git, "
                     "rebase-onto-default.sh and worktree-setup.sh real in a handed-back worktree")
@pytest.mark.parametrize("moved_main", [{"other.txt": "x\n"}, None], ids=["rebased-same-line", "nothing-rebased"])
def test_a_resume_that_leaves_the_setup_line_unchanged_runs_the_setup_command_once_6279(
        tmp_path, monkeypatch, run_cli, moved_main):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    other = new_repo(tmp_path / "other")
    base = commit_all(other, "base", **{"CLAUDE.md": "veri: setup: `echo old >> setup-log`\n",
                                        ".gitignore": "".join(line + "\n" for line in (*rule, "setup-log"))})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(other), str(origin))
    wt = tmp_path / ".tdd" / "wt" / "12"
    git(tmp_path, "clone", "-q", str(origin), str(wt))
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    git(wt, "add", "-f", ".tdd/issue-12.md")
    git(wt, "commit", "-q", "-m", "ledger")
    if moved_main:
        commit_all(other, "main moves", **moved_main)
        git(other, "push", "-q", str(origin), "main")
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    log, at_baseline = wt / "setup-log", []

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "worktree-setup.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "detach-command.sh" and args[0] == "start":
            at_baseline.append(log.read_text())
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    assert (code, at_baseline[:1], (wt / "other.txt").is_file()) == (0, ["old\n"], bool(moved_main)), out + err

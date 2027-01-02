"""stack_recover.py: a not joined run is rebased onto the default branch."""
import importlib
import os
import re
import subprocess

import pytest
from stack_recover_support import BASE, TIP, D, World


@pytest.fixture
def stack_recover():
    return importlib.import_module("veri.stack_recover")


def test_a_not_joined_run_with_no_live_conductor_has_its_rebase_onto_default_sh_run_in_its_worktree_after_its_branchs_push_and_exits_0_when_it_exits_0(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def script(name, *args, limit=None, cwd=None):
        if name == "rebase-onto-default.sh":
            rebases.append((len(world.log), None if cwd is None else os.path.realpath(cwd)))
        return faked_script(name, *args, limit=limit, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    pushes = [i for i, call in enumerate(world.log) if call[:2] == ("git", "push") and "--delete" not in call
              and call[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    after = [at > pushes[0] if pushes else None for at, _ in rebases]
    assert (code, [where for _, where in rebases], after) == (0, [os.path.realpath(run)], [True]), (
        out_, err, world.log)


def test_stack_fix_script_starts_the_sibling_script_with_the_cwd_it_is_given_as_its_working_directory(
        tmp_path, fake_processes):
    stack_fix = importlib.import_module("veri.stack_fix")
    run = tmp_path / ".tdd" / "wt" / "7"
    run.mkdir(parents=True)
    fake = fake_processes.answers({"rebase-onto-default.sh": (0, "", "")})

    code, said = stack_fix.script("rebase-onto-default.sh", cwd=str(run))

    started = [(os.path.basename(argv[0]), None if kwargs.get("cwd") is None else os.path.realpath(kwargs["cwd"]))
               for argv, kwargs in fake.seen]
    assert (code, started) == (0, [("rebase-onto-default.sh", os.path.realpath(run))])


def test_a_runs_rebase_onto_default_sh_exiting_other_than_0_is_named_with_its_issue_and_exit_the_other_runs_still_pushed_opened_and_rebased_and_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    tips = {"7": D, "8": "e" * 40}
    refs = {"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE}
    for issue, sha in tips.items():
        refs.update({"refs/heads/tdd/%s-x" % issue: sha, "tdd/%s-x" % issue: sha})
    world = World(monkeypatch, tmp_path, refs=refs)
    (tmp_path / ".tdd").mkdir()
    for issue in tips:
        (tmp_path / ".tdd" / ("issue-%s-branch-base" % issue)).write_text(BASE + "\n")
        (tmp_path / ".git" / "worktrees" / issue).mkdir(parents=True)
        (tmp_path / ".git" / "worktrees" / issue / "HEAD").write_text("ref: refs/heads/tdd/%s-x\n" % issue)
        (tmp_path / ".tdd" / "wt" / issue).mkdir(parents=True)
        (tmp_path / ".tdd" / "wt" / issue / ".git").write_text(
            "gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / issue))
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def run_of(cwd):
        name = os.path.basename(os.path.normpath(str(cwd))) if cwd is not None else None
        return name if name in tips else None

    def out(*args, cwd=None):
        issue = run_of(cwd)
        if issue and args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                              ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/%s-x" % issue
        if issue and args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/%s-x" % issue
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def script(name, *args, limit=None, cwd=None):
        if name == "rebase-onto-default.sh":
            rebases.append(run_of(cwd))
            if len(rebases) == 1:
                world.log.append((name,) + args)
                return 1, ""
        return faked_script(name, *args, limit=limit, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    failed = rebases[0] if rebases else None
    pushed = sorted({args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "") for args in world.pushed
                     if "--delete" not in args and args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "")
                     in ("tdd/7-x", "tdd/8-x")})
    opened = sorted(line.rsplit(" ", 1)[-1] for line in out_.splitlines() if line.startswith("opened "))
    named = [line for line in err.splitlines() if "rebase-onto-default.sh" in line
             and re.search(r"\b%s\b" % failed, line) and re.search(r"\b1\b", line)]
    assert (code, sorted(rebases), pushed, opened, named != []) == (
        2, ["7", "8"], ["tdd/7-x", "tdd/8-x"], ["issue#7", "issue#8"], True), (out_, err, world.log)

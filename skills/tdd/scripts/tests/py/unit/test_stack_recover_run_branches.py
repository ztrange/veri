"""stack_recover.py: which not joined runs have their branch pushed after a clean recovery."""
import importlib
import os
import re
import subprocess

import pytest
from stack_recover_support import BASE, TIP, D, World


@pytest.fixture
def stack_recover():
    return importlib.import_module("veri.stack_recover")


def test_after_a_clean_push_and_cleanup_the_branch_of_each_run_with_a_branch_base_record_not_joined_on_origin_stack_and_no_live_conductor_is_pushed(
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
    git = importlib.import_module("veri.git")
    faked_out, faked_network = git.out, git.network

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        if args[:2] == ("worktree", "list"):
            world.log.append(("git",) + args)
            return "worktree %s\nHEAD %s\nbranch refs/heads/stack\n\nworktree %s\nHEAD %s\nbranch refs/heads/tdd/7-x\n" % (
                tmp_path, TIP, run, D)
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)

    code, out_, err = run_cli(stack_recover, [])

    stack = world.pushed.index(("push", "--force-with-lease=stack:" + BASE, "origin", TIP + ":refs/heads/stack"))
    branch = [args for args in world.pushed[stack + 1:]
              if "--delete" not in args and args[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    assert (code, branch != []) == (0, True), (err, world.pushed)


def test_a_runs_branch_is_read_from_its_own_worktree_so_with_the_main_tree_on_stack_the_runs_branch_is_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "stack": TIP, "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git = importlib.import_module("veri.git")
    faked_out, faked_network = git.out, git.network

    def head_of(cwd):
        inside = cwd is not None and os.path.realpath(cwd) == os.path.realpath(run)
        return "tdd/7-x" if inside else "stack"

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return head_of(cwd)
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/" + head_of(cwd)
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)

    code, out_, err = run_cli(stack_recover, [])

    stack = world.pushed.index(("push", "--force-with-lease=stack:" + BASE, "origin", TIP + ":refs/heads/stack"))
    written = [args[-1].rsplit(":", 1)[-1].removeprefix("refs/heads/") for args in world.pushed[stack + 1:]
               if "--delete" not in args]
    assert (code, "tdd/7-x" in written, "stack" in written) == (0, True, False), (err, world.pushed)


@pytest.mark.parametrize("failing", ["stack push", "cleanup"])
def test_when_the_stack_push_or_its_cleanup_does_not_exit_clean_a_run_with_a_branch_base_record_not_joined_and_no_live_conductor_is_left_untouched(
        monkeypatch, tmp_path, run_cli, stack_recover, failing):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D},
                  pushes={"refs/heads/stack": (128, "fatal: the remote hung up\n")} if failing == "stack push" else None,
                  answers={"stack-pr.sh": (2, "")} if failing == "cleanup" else None)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network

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

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        return subprocess.CompletedProcess(["gh", *args], 0, "", "")

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)

    code, out_, err = run_cli(stack_recover, [])

    branch = [args for args in world.pushed
              if "--delete" not in args and args[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    scripts = [ran[0] for ran in world.scripts if ran[0] not in ("merge-lock.sh", "stack-pr.sh")]
    reads = [call for call in world.log if call[0] == "gh"]
    assert (code != 0, branch, scripts, reads) == (True, [], [], []), (err, world.log)


J = "e" * 40  # a commit on origin/<stack> whose Veri-Joined trailer names tdd/7-x


K = "f" * 40  # a newer commit on origin/<stack> with no Veri-Joined trailer


ON_ORIGIN = {K: "", J: "issue#7 tdd/7-x"}  # origin/<stack>'s commits, newest first, to their Veri-Joined trailers


def test_a_run_with_a_branch_base_record_whose_branch_a_veri_joined_trailer_on_origin_stack_names_is_left_alone(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D},
                  trailers={sha: said + "\n" if said else "" for sha, said in ON_ORIGIN.items()})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        if args[:1] == ("log",) and "origin/stack..stack" not in args:
            world.log.append(("git",) + args)
            shas = list(ON_ORIGIN)[::-1] if "--reverse" in args else list(ON_ORIGIN)
            form = next((arg.split("=", 1)[1] for arg in args if arg.startswith(("--format=", "--pretty="))), "%H")
            return "\n".join(re.sub(r"%\(trailers[^)]*\)", ON_ORIGIN[sha], form.replace("%H", sha)) for sha in shas)
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        return subprocess.CompletedProcess(["gh", *args], 0, "", "")

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)

    code, out_, err = run_cli(stack_recover, [])

    branch = [args for args in world.pushed
              if "--delete" not in args and args[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    scripts = [ran[0] for ran in world.scripts if ran[0] not in ("merge-lock.sh", "stack-pr.sh")]
    reads = [call for call in world.log if call[0] == "gh"]
    assert (code, branch, scripts, reads) == (0, [], [], []), (err, world.log)


def test_a_not_joined_run_whose_conductor_is_live_is_named_live_on_stderr_and_nothing_of_it_is_pushed_opened_or_rebased_the_exit_unchanged(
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
        (tmp_path / ".tdd" / "wt" / issue / ".tdd").mkdir(parents=True)
        (tmp_path / ".tdd" / "wt" / issue / ".git").write_text(
            "gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / issue))
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid").write_text("4242\n")
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    pid_file = importlib.import_module("veri.pid_file")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def run_of(cwd):
        name = os.path.basename(os.path.normpath(str(cwd))) if cwd is not None else None
        return name if name in tips else None

    def live_conductor(path):
        return "4242" if run_of(path) == "7" else None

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
        return faked_script(name, *args, limit=limit, cwd=cwd)

    monkeypatch.setattr(pid_file, "live_conductor", live_conductor)
    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    pushed = sorted({args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "") for args in world.pushed
                     if "--delete" not in args and args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "")
                     in ("tdd/7-x", "tdd/8-x")})
    opened = sorted(line.rsplit(" ", 1)[-1] for line in out_.splitlines() if line.startswith("opened "))
    live = [line for line in err.splitlines() if line.endswith("issue#7 live: left to its own next rebase")]
    assert (code, sorted(rebases), pushed, opened, len(live)) == (0, ["8"], ["tdd/8-x"], ["issue#8"], 1), (
        out_, err, world.log)


def test_a_branch_base_record_whose_run_worktree_has_been_removed_does_not_crash_it_and_the_other_not_joined_runs_are_still_pushed_opened_and_rebased(
        monkeypatch, tmp_path, run_cli, stack_recover):
    tips = {"8": D, "9": "e" * 40}
    refs = {"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE}
    for issue, sha in tips.items():
        refs.update({"refs/heads/tdd/%s-x" % issue: sha, "tdd/%s-x" % issue: sha})
    world = World(monkeypatch, tmp_path, refs=refs)
    (tmp_path / ".tdd").mkdir()
    for issue in ("7", *tips):
        (tmp_path / ".tdd" / ("issue-%s-branch-base" % issue)).write_text(BASE + "\n")
    for issue in tips:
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
        if cwd is not None and not os.path.isdir(cwd):
            raise git.GitFailed(args, None, "No such file or directory: %r" % cwd)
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
        return faked_script(name, *args, limit=limit, cwd=cwd)

    listed = os.listdir
    monkeypatch.setattr(os, "listdir", lambda path=".": sorted(listed(path)))
    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    pushed = sorted({args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "") for args in world.pushed
                     if "--delete" not in args and args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "")
                     in ("tdd/8-x", "tdd/9-x")})
    opened = sorted(line.rsplit(" ", 1)[-1] for line in out_.splitlines() if line.startswith("opened "))
    assert (code, sorted(rebases), pushed, opened) == (0, ["8", "9"], ["tdd/8-x", "tdd/9-x"], ["issue#8", "issue#9"]), (
        out_, err, world.log)

"""stack_recover.py: a not joined run's draft pull request."""
import importlib
import json
import re
import subprocess

import pytest
from stack_recover_support import BASE, TIP, D, World


@pytest.fixture
def stack_recover():
    return importlib.import_module("veri.stack_recover")


PR7 = "https://github.com/owner/repo/pull/77"  # the draft pull request GitHub opens for tdd/7-x


def test_a_not_joined_run_whose_branch_already_has_a_pull_request_gets_none_opened_and_no_opened_line(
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
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network
    existing = {"html_url": PR7, "number": 77, "draft": True, "state": "open",
                "head": {"ref": "tdd/7-x", "label": "owner:tdd/7-x", "repo": {"full_name": "owner/repo"}},
                "base": {"ref": "stack", "repo": {"full_name": "owner/repo"}}}
    opens = []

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
        if "POST" in args or args[:2] == ("pr", "create"):
            opens.append(args)
            return subprocess.CompletedProcess(["gh", *args], 0, PR7 + "\n", "")
        if args[:2] in (("pr", "list"), ("pr", "view")):
            said = PR7 if "-q" in args or "--jq" in args else json.dumps([existing] if args[1] == "list" else existing)
            return subprocess.CompletedProcess(["gh", *args], 0, said + "\n", "")
        if args[:1] == ("api",) and "pulls" in args[-1] and not re.search(r"/pulls/\d+$", args[-1]):
            return subprocess.CompletedProcess(["gh", *args], 0, json.dumps([existing]) + "\n", "")
        return subprocess.CompletedProcess(["gh", *args], 0, "[]\n", "")

    def gh_api(path, stderr=None):
        return run_gh("api", path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out_, err = run_cli(stack_recover, [])

    opened = [line for line in out_.splitlines() if line.startswith("opened ")]
    assert (code, opened, opens) == (0, [], []), (out_, err, world.log)


def test_a_not_joined_run_with_no_live_conductor_and_no_pull_request_gets_its_draft_opened_onto_the_stack_and_an_opened_line(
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
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network
    created = {"html_url": PR7, "number": 77, "draft": True, "state": "open"}
    opens = []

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
        quiet = "-q" in args or "--jq" in args
        if "POST" in args or args[:2] == ("pr", "create") or (args[:1] == ("api",) and any(
                arg.startswith(("draft=", "head=")) for arg in args)):
            opens.append(args)
            said = PR7 if quiet or args[:2] == ("pr", "create") else json.dumps(created)
            return subprocess.CompletedProcess(["gh", *args], 0, said + "\n", "")
        if args[:2] in (("pr", "list"), ("pr", "view")):
            return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")
        if args[:1] == ("api",) and re.search(r"/pulls/\d+$", args[-1]):
            return subprocess.CompletedProcess(["gh", *args], 0, json.dumps({"state": "closed", "merged": True}), "")
        return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")

    def gh_api(path, stderr=None):
        return run_gh("api", path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out_, err = run_cli(stack_recover, [])

    def named(args, field, flag):
        for i, arg in enumerate(args):
            if arg.startswith(field + "="):
                return arg.split("=", 1)[1]
            if arg == flag and i + 1 < len(args):
                return args[i + 1]
        return None

    opened = [line for line in out_.splitlines() if line.startswith("opened ")]
    asked = [(named(args, "base", "--base"), named(args, "head", "--head"),
              "draft=true" in args or "--draft" in args,
              (named(args, "body", "--body") or "").startswith("<!-- veri:run-body -->\nCloses #7"))
             for args in opens]
    assert (code, opened, asked) == (0, ["opened %s issue#7" % PR7], [("stack", "tdd/7-x", True, True)]), (
        out_, err, world.log)


def test_a_not_joined_run_with_no_live_conductor_and_no_pull_request_gets_a_draft_titled_with_its_issues_title_from_github_and_a_body_stating_its_ledgers_step_count(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    ledger = ("# Plan for #7 — a title\n\n- [x] the first step ⟦criterion 1⟧\n"
              "- [ ] the second step ⟦criterion 1⟧\n- [ ] the third step ⟦criterion 2⟧\n")
    (run / ".tdd" / "issue-7.md").write_text(ledger)
    title = "Recovered runs reopen their claim"
    issue = {"number": 7, "title": title, "state": "open", "body": ""}
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network
    opens = []

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        if args[:1] == ("show",) and args[-1].endswith(":.tdd/issue-7.md"):
            world.log.append(("git",) + args)
            return ledger
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        quiet = "-q" in args or "--jq" in args
        if "POST" in args or args[:2] == ("pr", "create") or (args[:1] == ("api",) and any(
                arg.startswith(("draft=", "head=")) for arg in args)):
            opens.append(args)
            said = PR7 if quiet or args[:2] == ("pr", "create") else json.dumps(
                {"html_url": PR7, "number": 77, "draft": True, "state": "open"})
            return subprocess.CompletedProcess(["gh", *args], 0, said + "\n", "")
        if args[:2] == ("issue", "view") or any(re.search(r"issues/7$", arg) for arg in args):
            return subprocess.CompletedProcess(["gh", *args], 0, (title if quiet else json.dumps(issue)) + "\n", "")
        if args[:2] in (("pr", "list"), ("pr", "view")):
            return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")
        if args[:1] == ("api",) and re.search(r"/pulls/\d+$", args[-1]):
            return subprocess.CompletedProcess(["gh", *args], 0, json.dumps({"state": "closed", "merged": True}), "")
        return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")

    def gh_api(path, stderr=None):
        return run_gh("api", path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out_, err = run_cli(stack_recover, [])

    def named(args, field, flag):
        for i, arg in enumerate(args):
            if arg.startswith(field + "="):
                return arg.split("=", 1)[1]
            if arg == flag and i + 1 < len(args):
                return args[i + 1]
        return None

    asked = [(title in (named(args, "title", "--title") or ""),
              "3 steps planned" in (named(args, "body", "--body") or "")) for args in opens]
    assert (code, asked) == (0, [(True, True)]), (out_, err, world.log)


def _one_not_joined_run(monkeypatch, tmp_path, push=(0, ""), listing=(0, "[]"), create=(0, PR7)):
    """A World with one not-joined run, issue 7 on tdd/7-x with no live conductor, whose plain push answers <push>
    (exit code, stderr), whose `pulls?head=` listing answers <listing> (exit code, stdout) and whose draft creation
    answers <create> (exit code, stdout)."""
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network, faked_gh = git.out, git.network, github.run_gh
    world.creates = []

    def out(*args, cwd=None):
        if args == ("symbolic-ref", "--short", "HEAD"):
            return "tdd/7-x"
        if args[:1] == ("show",) and args[-1].endswith(":.tdd/issue-7.md"):
            return "# Plan for #7\n\n- [ ] the step ⟦criterion 1⟧\n"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args == ("push", "origin", "tdd/7-x"):
            world.log.append(("git",) + args)
            return subprocess.CompletedProcess(["git", *args], push[0], "", push[1])
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        if args[:1] == ("api",) and "pulls?head=" in args[-1]:
            world.log.append(("gh",) + args)
            return subprocess.CompletedProcess(["gh", *args], listing[0], listing[1], "")
        if any(arg == "draft=true" for arg in args):
            world.creates.append(args)
            return subprocess.CompletedProcess(["gh", *args], create[0], create[1], "")
        return faked_gh(*args, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: run_gh("api", path, stderr=stderr))
    return world


def _rebased(world):
    return [call for call in world.scripts if call[0] == "rebase-onto-default.sh"]


def test_a_run_whose_push_fails_gets_no_draft_and_no_rebase_and_the_recovery_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path, push=(1, "rejected"))

    code, out_, err = run_cli(stack_recover, [])

    assert (code, world.creates, _rebased(world), "opened" in out_, "issue#7" in err) == (
        2, [], [], False, True), (out_, err, world.log)


def test_a_run_whose_draft_creation_fails_prints_no_opened_line_and_the_recovery_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path, create=(1, ""))

    code, out_, err = run_cli(stack_recover, [])

    assert (code, len(world.creates), "opened" in out_, "issue#7" in err) == (2, 1, False, True), (
        out_, err, world.log)


def test_an_empty_pull_request_listing_is_no_answer_so_the_run_gets_no_draft_and_the_recovery_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path, listing=(0, ""))

    code, out_, err = run_cli(stack_recover, [])

    assert (code, world.creates, "opened" in out_, "Traceback" in err, "issue#7" in err) == (
        2, [], False, False, True), (out_, err, world.log)


def test_a_run_whose_push_draft_and_listing_answer_gets_its_opened_line_and_its_rebase(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path)

    code, out_, err = run_cli(stack_recover, [])

    assert (code, out_.splitlines()[-1], len(_rebased(world))) == (0, "opened %s issue#7" % PR7, 1), (
        out_, err, world.log)
    assert ("gh", "api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/7-x") in world.log

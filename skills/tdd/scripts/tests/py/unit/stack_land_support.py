"""What the stack_land cases share: World, the stack branch named and every sibling script, git and gh call answered in-process."""
import importlib
import json
import re
import subprocess

from veri import github_pulls, github_stack


class World:
    """What stack_branch.named answers, and every sibling script run; <answers> maps a script's name to its (exit code,
    stdout), (0, "") for one it does not name. git (git.out) names <default> as origin's default branch and answers
    <ahead> to `rev-list --count`; GitHub (github.gh_api) lists <onto>, the open pull requests as REST records, and
    reads every pull request as merged and every issue as closed, save those numbered in <open_issues>. origin
(git.network, its calls kept in <network>) fetches and pushes, and its heads are <heads>, a branch name to its commit.
GitHub opens a pull request (github_stack.pr_open, each kept in <opened> as (head, base), its body in <bodies>) at <opens>, its
url; every other gh command (github.run_gh) is kept in <gh>, each answering 0. `git log` of a range from origin/<default> answers <subjects>; the pull requests merged into a base (github_pulls.merged_pulls) are <merged>,
(number, body) pairs from this repository. origin/<default> is an ancestor of the cut (`merge-base --is-ancestor`) when
<ancestor>; a worktree added, its rebase, and `rev-parse HEAD` in it answer, the last <rebased>, save that the rebase onto
origin/<default> fails with a conflict when <rebase_conflict>. `git log` of that range asking for the Veri-Suite trailer
answers <suites>. Every git, script and gh
call is also kept, in order, in <log>: ("git", *args), (script, *args) and ("gh", *args)."""

    def __init__(self, monkeypatch, named, answers=None, default="trunk", ahead=0, onto=(), heads=None,
                 opens="https://github.com/owner/repo/pull/90", subjects="", merged=(), open_issues=(), ancestor=True,
                 rebased=None, rebase_conflict=False, suites=""):
        self.scripts, self.network, self.opened, self.bodies, self.gh, self.log = [], [], [], [], [], []
        self.limits = []  # (script, the bound it ran under, None for none), one per script run
        heads = heads or {}
        answers = answers or {}
        stack_branch = importlib.import_module("veri.stack_branch")
        git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")

        def out(*args, cwd=None):
            self.log.append(("git",) + args)
            if args[:2] == ("merge-base", "--is-ancestor"):
                if ancestor:
                    return ""
                raise git.GitFailed(args, 1, "")
            if rebase_conflict and args[-2:] == ("rebase", "origin/" + default):
                raise git.GitFailed(args, 1, "CONFLICT (content): Merge conflict in a.txt\n")
            if "worktree" in args or "rebase" in args:
                return ""
            if args[-2:] == ("rev-parse", "HEAD"):
                return rebased
            if args[:1] == ("symbolic-ref",):
                return "origin/" + default
            if args[:2] == ("rev-list", "--count"):
                return str(ahead)
            if args[:1] == ("log",) and any("Veri-Suite" in arg for arg in args):
                return suites
            if args[:1] == ("log",) and any(arg.startswith("origin/%s.." % default) for arg in args):
                return subjects
            raise git.GitFailed(args, 128, "not faked")

        def gh_api(path, stderr=None):
            issue = re.fullmatch(r"repos/[^/]+/[^/]+/issues/(\d+)", path)
            if issue:
                said = {"state": "open" if int(issue[1]) in open_issues else "closed"}
                return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")
            said = {"state": "closed", "merged": True} if re.fullmatch(r"repos/[^/]+/[^/]+/pulls/\d+", path) else list(onto)
            return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

        def network(*args, cwd=None):
            self.network.append(args)
            self.log.append(("git",) + args)
            said = ""
            if args[:1] == ("ls-remote",):
                said = "".join("%s\trefs/heads/%s\n" % (sha, name) for name, sha in heads.items()
                               if "refs/heads/" + name in args)
            return subprocess.CompletedProcess(["git", *args], 0, said, "")

        monkeypatch.setattr(git, "out", out)
        monkeypatch.setattr(git, "network", network)
        def pr_open(head, base, title, body):
            self.opened.append((head, base))
            self.bodies.append(body)
            return opens

        monkeypatch.setattr(github, "gh_api", gh_api)
        monkeypatch.setattr(github_stack, "pr_open", pr_open)
        monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
            self.gh.append(("gh",) + args) or self.log.append(("gh",) + args)
            or subprocess.CompletedProcess(["gh", *args], 0, "", "")))
        monkeypatch.setattr(github_pulls, "merged_pulls", lambda base, repo=None: github.pulls_in(json.dumps([
            {"number": number, "body": body, "state": "MERGED", "baseRefName": base, "isCrossRepository": False}
            for number, body in merged])))

        def answer(root):
            if isinstance(named, BaseException):
                raise named
            return named

        def script(name, *args, limit=None):
            self.limits.append((name, limit))
            self.scripts.append((name,) + args)
            self.log.append((name,) + args)
            return answers.get(name, (0, ""))

        monkeypatch.setattr(stack_branch, "named", answer)
        monkeypatch.setattr(importlib.import_module("veri.stack_fix"), "script", script)

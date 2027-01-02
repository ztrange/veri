"""The faked world the tests of stack_recover.py share."""
import importlib
import json
import re
import subprocess

BASE = "1" * 40  # origin/<stack> as fetched


TIP = "9" * 40  # the local <stack>'s tip


URL = "https://github.com/owner/repo/pull/50"  # the stack's tracking pull request


DRAFT = "https://github.com/owner/repo/pull/70"  # the draft pull request GitHub opens for a run's branch


class World:
    """A repository at <tmp_path> (a main working tree, so no outage file but the one a case writes) whose stack
    branch is <named> (stack_branch.named; an exception is raised). Its refs are <refs> (a ref name to a sha), by default
    the local stack at TIP and origin's at BASE, plus origin's run branches <branches> (a name to a sha). A sha is an
    ancestor of another when the pair is in <ancestors> (by default BASE of TIP), or the two are equal. `git log` of a
    range answers <commits>, newest first as git does, oldest first with --reverse, and fails when <log_fails>; `git show` of a commit's Veri-Joined trailer answers <trailers>' entry, else
    nothing. origin (git.network) fetches with <fetch>, an (exit code, stderr) pair, and answers every push with
    <pushes>' entry for the ref it writes (`refs/heads/<name>`, or the name a delete names), else (0, ""). GitHub reads
    each pull request of <pulls> (its number to its record, or to a list of raw answers given in turn), every other one
    as merged, and finds no pull request in a listing (`[]`, or nothing under --jq/-q); a pull request it is asked to
    create (`gh api -X POST …/pulls` or `gh pr create`) is opened as DRAFT. The sibling scripts, run from any <cwd>,
    answer <answers>' entry, (exit code, stdout): merge-lock.sh (0, ""), stack-pr.sh (0, URL), any other, so
    rebase-onto-default.sh, (0, ""). Every git, script and GitHub call is kept, in order, in <log>: ("git", *args),
    (script, *args), ("gh", path) for a gh_api read and ("gh", *args) for any other gh call; the pushes, deletes among
    them, in <pushed>, and the scripts in <scripts>."""

    def __init__(self, monkeypatch, tmp_path, named="stack", refs=None, branches=None, ancestors=((BASE, TIP),),
                 commits=(), trailers=None, fetch=(0, ""), pushes=None, pulls=None, answers=None, log_fails=False):
        (tmp_path / ".git").mkdir(exist_ok=True)
        monkeypatch.chdir(tmp_path)
        self.log, self.pushed, self.scripts = [], [], []
        refs = dict({"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE} if refs is None else refs)
        refs.update({"refs/remotes/origin/" + name: sha for name, sha in (branches or {}).items()})
        trailers, pushes, pulls = trailers or {}, pushes or {}, pulls or {}
        answers = dict({"stack-pr.sh": (0, URL + "\n")}, **(answers or {}))
        git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")

        def out(*args, cwd=None):
            self.log.append(("git",) + args)
            if args[:1] == ("rev-parse",):
                if args[-1] in refs:
                    return refs[args[-1]]
                raise git.GitFailed(args, 1, "")
            if args[:2] == ("merge-base", "--is-ancestor"):
                if args[2] == args[3] or (args[2], args[3]) in ancestors:
                    return ""
                raise git.GitFailed(args, 1, "")
            if args[:1] == ("log",):
                if log_fails:
                    raise git.GitFailed(args, 128, "fatal: bad revision")
                return "\n".join(commits if "--reverse" in args else reversed(commits))
            if args[:1] == ("show",):
                return trailers.get(args[-1], "")
            raise git.GitFailed(args, 128, "not faked")

        def network(*args, cwd=None):
            self.log.append(("git",) + args)
            if args[:1] == ("fetch",):
                return subprocess.CompletedProcess(["git", *args], fetch[0], "", fetch[1])
            self.pushed.append(args)
            if "--delete" in args:
                written = args[args.index("--delete") + 1]
            else:
                written = args[-1].split(":", 1)[1]
            code, said = pushes.get(written, (0, ""))
            return subprocess.CompletedProcess(["git", *args], code, "", said)

        def read(path):
            number = re.fullmatch(r"repos/[^/]+/[^/]+/pulls/(\d+)", path)
            if not number and re.search(r"/pulls(\?|$)", path):
                return "[]"
            said = pulls.get(int(number[1]), {"state": "closed", "merged": True}) if number else {}
            return said.pop(0) if isinstance(said, list) else json.dumps(said)

        def gh_api(path, stderr=None):
            self.log.append(("gh", path))
            return subprocess.CompletedProcess(["gh", "api", path], 0, read(path), "")

        def run_gh(*args, stderr=None):
            self.log.append(("gh",) + args)
            quiet = "--jq" in args or "-q" in args
            if args[:2] == ("pr", "create"):
                said = DRAFT + "\n"
            elif args[:1] == ("api",) and "draft=true" in args:
                said = DRAFT + "\n" if quiet else json.dumps({"html_url": DRAFT, "number": 70, "draft": True})
            elif args[:1] == ("api",) and "POST" in args:
                said = json.dumps({"html_url": DRAFT, "number": 70, "draft": True, "state": "open"})
            elif args[:2] == ("pr", "list"):
                said = "" if quiet else "[]\n"
            elif args[:1] == ("api",):
                said = "" if quiet else read(next(arg for arg in args[1:] if not arg.startswith("-")))
            else:
                said = ""
            return subprocess.CompletedProcess(["gh", *args], 0, said, "")

        def answer(root):
            if isinstance(named, BaseException):
                raise named
            return named

        def script(name, *args, limit=None, cwd=None):
            self.log.append((name,) + args)
            self.scripts.append((name,) + args)
            return answers.get(name, (0, ""))

        monkeypatch.setattr(git, "out", out)
        monkeypatch.setattr(git, "network", network)
        monkeypatch.setattr(github, "gh_api", gh_api)
        monkeypatch.setattr(github, "run_gh", run_gh)
        monkeypatch.setattr(importlib.import_module("veri.stack_branch"), "named", answer)
        monkeypatch.setattr(importlib.import_module("veri.stack_fix"), "script", script)


D = "d" * 40  # the local tip of tdd/7-x, a run with a branch-base record that origin/<stack> has not joined

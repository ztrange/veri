"""The git reads and worktree add of issue_worktree and stack_cuts, and the names issue_claims shares with them."""
import subprocess
import sys

from git import default_branch, git, symref_default

PREFIX = "issue-worktree: "
HEADS = "refs/heads/"
ORIGIN_REFS = "refs/remotes/origin/"


class UnknownDefaultBranch(Exception):
    """The default branch cannot be told; str() says why."""


def ref_exists(ref):
    return git("show-ref", "--verify", "--quiet", ref).returncode == 0


def origin_url():
    got = git("remote", "get-url", "origin", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return got.stdout if got.returncode == 0 else None


def origin_default_branch():
    """The default branch of a clone with an origin; UnknownDefaultBranch when it cannot be told."""
    name = default_branch(remote=False)
    if not name:
        answer = git("ls-remote", "--symref", "origin", "HEAD",
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        name = symref_default(answer.stdout) or ""
    if not name:
        raise UnknownDefaultBranch("cannot determine origin's default branch"
                                   " (no refs/remotes/origin/HEAD, and the remote did not name one)")
    return name


def local_default_branch():
    """The default branch of a clone with no origin; UnknownDefaultBranch when it cannot be told."""
    name = default_branch(remote=False) or next(
        (name for name in ("main", "master") if ref_exists(HEADS + name)), "")
    if not name:
        raise UnknownDefaultBranch("cannot determine the default branch (no origin/HEAD, no local main or master)")
    return name


def worktree_add(*args):
    return git("worktree", "add", "-q", *args, stdout=sys.stderr).returncode


def issue_of(branch):
    return branch.split("-", 1)[0].removeprefix("tdd/")

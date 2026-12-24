"""The cut of a run's branch from the stack branch: created on origin when missing, and recorded as the run's base."""
import os

import entry
import git as git_module
import run_dir
from worktree_git import HEADS, ORIGIN_REFS, PREFIX, issue_of, origin_default_branch, worktree_add


def created_meanwhile(stack):
    """True when origin now holds refs/heads/<stack>: a push of it was refused because another machine created it."""
    listed = git_module.network("ls-remote", "--heads", "origin", HEADS + stack)
    return listed.returncode == 0 and bool(listed.stdout.strip())


def create_stack_branch(stack):
    """None once origin holds <stack>, created at origin's default branch, else the refusal's code."""
    default = origin_default_branch()
    fetched = git_module.network("fetch", "-q", "origin",
                                 "+" + HEADS + default + ":" + ORIGIN_REFS + default)
    if fetched.returncode != 0:
        return entry.refuse("git fetch origin %s got no answer (%s) — refusing to create the stack branch %s from a"
                            " stale origin/%s"
                            % (default, " ".join((fetched.stderr or "").split()), stack, default),
                            prefix=PREFIX)
    pushed = git_module.network("push", "origin", ORIGIN_REFS + default + ":" + HEADS + stack)
    if pushed.returncode != 0 and not created_meanwhile(stack):
        return entry.refuse("pushing the stack branch %s to origin at origin/%s was refused or got no answer (%s)"
                            " — no branch and no worktree made"
                            % (stack, default, " ".join((pushed.stderr or "").split())), prefix=PREFIX)
    return None


def add_and_record(path, branch, start, base):
    code = worktree_add("--no-track", "-b", branch, path, start)
    if code == 0:
        record_base(path, issue_of(branch), *base)
    return code


def stack_cut(path, branch, stack):
    """Cut <branch> at <path> from origin/<stack> as just fetched. Every network call is bounded by
    VERI_GIT_NETWORK_TIMEOUT."""
    listed = git_module.network("ls-remote", "--heads", "origin", HEADS + stack)
    if listed.returncode != 0:
        return entry.refuse("git ls-remote origin %s got no answer (%s) — cannot tell whether the stack branch exists"
                            % (stack, " ".join((listed.stderr or "").split())), prefix=PREFIX)
    if not listed.stdout.strip() and (refused := create_stack_branch(stack)) is not None:
        return refused
    fetched = git_module.network("fetch", "-q", "origin", "+" + HEADS + stack + ":" + ORIGIN_REFS + stack)
    if fetched.returncode != 0:
        return entry.refuse("git fetch origin %s got no answer (%s) — refusing to cut %s from a stale origin/%s"
                            % (stack, " ".join((fetched.stderr or "").split()), branch, stack), prefix=PREFIX)
    read = git_module.git("rev-parse", "--verify", "--quiet", ORIGIN_REFS + "%s^{commit}" % stack,
                          capture_output=True, text=True)
    base_sha = read.stdout.strip() if read.returncode == 0 else ""
    if not base_sha:
        return entry.refuse("git rev-parse origin/%s got no answer (exit %d) — no branch and no worktree made"
                            % (stack, read.returncode), prefix=PREFIX)
    return add_and_record(path, branch, "origin/" + stack, (stack, base_sha))


def local_stack_cut(path, branch, stack):
    """Cut <branch> at <path> from the local <stack> branch, asking origin nothing: `.tdd/github-outage` names Git
    Operations and neither Issues nor API Requests, so a fetch or ls-remote of origin would get no answer."""
    read = git_module.git("rev-parse", "--verify", "--quiet", HEADS + "%s^{commit}" % stack,
                          capture_output=True, text=True)
    base_sha = read.stdout.strip() if read.returncode == 0 else ""
    if not base_sha:
        return entry.refuse("GitHub reports a Git Operations outage and this clone holds no local %s branch to cut"
                            " from — no branch and no worktree made" % stack, prefix=PREFIX)
    return add_and_record(path, branch, stack, (stack, base_sha))


def record_base(path, issue, stack, base_sha):
    """Record in the run's own state the base its branch was cut from: `.tdd/issue-<n>-base`, the stack's name, written
    once at the cut, never rewritten, read by stack_branch.run_base; and `.tdd/issue-<n>-base-sha`, origin/<stack>'s sha
    as read for the cut, the `<old-base>` a join's `git rebase --onto` starts from (D27), rewritten by the join."""
    record = run_dir.issue_file(path, issue, "-base")
    os.makedirs(os.path.dirname(record), exist_ok=True)
    if not os.path.exists(record):
        with open(record, "w") as f:
            f.write(stack + "\n")
    with open(run_dir.issue_file(path, issue, "-base-sha"), "w") as f:
        f.write(base_sha + "\n")

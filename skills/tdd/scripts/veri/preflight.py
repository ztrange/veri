"""preflight.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys
import time  # noqa: F401
import types

import event
import git
import github_outage
import preflight_baseline
import preflight_readiness
import preflight_support
import ready_check  # noqa: F401
import run_dir
import run_pins
import run_records
import stack_branch
import tunables
from preflight_baseline import baseline_suite, finish
from preflight_readiness import check_environment, check_readiness, today  # noqa: F401
from preflight_support import (
    CARRIED,
    Stop,
    call,
    checked,
    detached,  # noqa: F401
    issue_body,
    label,  # noqa: F401
    load_pending,
    run_script,  # noqa: F401
    script,
    stopped,
)

USAGE = "usage: preflight.sh <n> <slug>"


STEPS = [
    (1, "git repo and clean tree"),
    (2, "gh and claude authenticated"),
    (3, "suite green at baseline"),
    (4, "default branch"),
    (5, "tunables parse"),
    (6, "leaf models parse"),
    (7, "size the hard timeout"),
]


# The calls PREFLIGHT.md step 3 names for a worktree issue-worktree.sh handed back, in the order this script makes them
# (RP4, RP5); unit/test_preflight_steps.py fails when one of them is missing here (RP15).
HANDED_BACK = ("resume-clean.sh", "rebase-onto-default.sh", "event.sh resume-rebase",
               "tests-frozen.sh rerecord-rebased", "push-branch.sh --rebased-from")

def handed_back(n, wt, ledger):
    """PREFLIGHT.md step 3's block for a worktree issue-worktree.sh handed back: discard a killed leaf's leftovers,
    rebase onto the default branch and, when that moved the branch, mark it and re-record the frozen tests (RP4)."""
    stray = checked(3, script("resume-clean.sh"), cwd=wt)
    CARRIED["stray"] = [line[3:] for line in stray.splitlines() if line.strip()]
    code, out, _ = call(script("rebase-onto-default.sh"), cwd=wt)
    if code not in (0, 1, 3):
        raise Stop(3, "rebase-onto-default.sh", code)
    if code != 0:
        return
    pre = out.split("\n", 1)[0].strip()
    CARRIED["rebased_from"] = pre
    head = checked(3, "git", "rev-parse", "HEAD", cwd=wt).strip()
    checked(3, script("event.sh"), "resume-rebase", "from=" + pre, "rebased=" + head, cwd=wt,
            env=tunables.with_values(VERI_ISSUE=n, VERI_ACTOR="conductor"))
    checked(3, script("tests-frozen.sh"), "rerecord-rebased", ledger, pre, cwd=wt, ok=(0, 3))


def recorded_base(n, wt, main):
    """The branch base a fresh launch recorded under <main>, else, with no local record, the copy origin's
    refs/veri/runs/<n> carries, written back to the record; a base missing, unreadable, not a hex commit name or not an
    ancestor of HEAD in <wt> (a git that cannot tell included) stops step 3 with exit 2 naming the record."""
    path = run_dir.issue_file(main, n, run_pins.BRANCH_BASE)
    carried = False
    try:
        base = run_pins.branch_base(n, main)
    except FileNotFoundError:
        base, carried = (run_records.read(n, os.path.basename(path), wt) or "").strip(), True
    except OSError:
        base = None
    if (base is None or not re.fullmatch(r"[0-9a-f]{7,40}", base)
            or call("git", "merge-base", "--is-ancestor", base, "HEAD", cwd=wt)[0] != 0):
        raise Stop(3, "branch-base record " + path, 2)
    if carried:
        run_pins.write_branch_base(main, n, base)
    return base


def fresh_base(wt, main):
    """The merge base of HEAD and the branch the run was cut from: origin/<stack> when its cut recorded a stack, as
    rebase-onto-default.sh re-records it, else origin/HEAD; the local <stack>, or the local default branch read from
    refs/remotes/origin/HEAD, when <main>'s .tdd/github-outage names Git Operations. Exit 2 when it cannot be told,
    never an empty record."""
    try:
        # run_base checks the cut's record against the named stack; with no record it would ask git for the default.
        if stack_branch.recorded_base(wt):
            down = github_outage.git_operations_down(main)
            stack = stack_branch.run_base(wt, remote=not down)[0]
            ref = stack if down else "origin/" + stack
        elif github_outage.git_operations_down(main):
            ref = git.default_branch(cwd=wt, remote=False)
            if ref is None:
                raise Stop(3, "branch base: no refs/remotes/origin/HEAD names the local default branch", 2)
        else:
            ref = "origin/HEAD"
    except stack_branch.Refused as refused:
        raise Stop(3, "branch base: " + str(refused), 2) from refused
    # git merge-base exits 1 when there is no common ancestor, so a 0 always printed one.
    code, out, _ = call("git", "merge-base", "HEAD", ref, cwd=wt)
    if code != 0:
        raise Stop(3, "git merge-base HEAD %s exit %d" % (ref, code), 2)
    return out.strip()


def set_up(n, slug, detect):
    """The run's worktree, made ready for its baseline suite: (worktree, fast tier command, issue body file)."""
    wt = checked(3, script("issue-worktree.sh"), n, slug).strip()
    checked(3, script("stop-requested.sh"), "--clear", cwd=wt, ok=(0, 3))
    marker = run_dir.run_file(wt, "ci-conflict-rebased")
    if os.path.exists(marker):
        os.remove(marker)
    ledger = os.path.relpath(run_dir.ledger(".", n))
    resume = os.path.exists(os.path.join(wt, ledger))
    CARRIED["run"] = "resume" if resume else "fresh"
    if not resume:
        checked(3, script("unlabel-issue.sh"), n, cwd=wt)
    checked(3, script("worktree-setup.sh"), n, cwd=wt, ok=(0, 3))
    if os.path.exists(run_dir.run_file(wt, "handed-back")):
        handed_back(n, wt, ledger)
    body_file = issue_body(n, wt)
    checked(3, script("requirements-preflight.sh"), body_file, *([ledger] if resume else []), cwd=wt)
    # The fast command every leaf and verifier is handed is read at the branch base, the merge base of HEAD and
    # origin/HEAD (origin/<stack> on a stacked run) a verifier reads its run lines at, so a CLAUDE.md a leaf committed
    # on a resumed branch never sets it; with no base, detect-test-command.sh refuses (exit 2), never reading the
    # working tree (#4263). A fresh run records it in the main working tree once the branch is cut, and a resume reads
    # it back from there, never recomputing it from refs a leaf can rewrite (#4374).
    main = run_dir.main_tree_from_files(wt)
    if resume:
        base = recorded_base(n, wt, main)
    else:
        base = fresh_base(wt, main)
        run_pins.write_branch_base(main, n, base)
    fast = checked(3, detect, "--tier", "fast", "--issue", body_file, "--at", base, wt, cwd=wt).strip()
    return wt, fast, body_file


def main(argv):
    if len(argv) != 2:
        sys.stderr.write(USAGE + "\n")
        return 2
    n = argv[0]
    CARRIED.clear()
    wt = os.path.abspath(run_dir.worktree("", n))
    if not os.path.isdir(os.path.join(wt, ".tdd")):
        # Unmarked: the stage's lines would create the worktree's directory, which a stop before step 3 must not leave.
        # A conductor's launch has made it (its pid file) before preflight runs, so every launched preflight is marked.
        return stopping(run, argv, wt)
    return event.stage("preflight", lambda: stopping(run, argv, wt), wt,
                       event.context(tunables.with_values(VERI_ISSUE=n)))


def stopping(step, *args):
    """`step(*args)`, a `Stop` it raises turned into its exit code."""
    try:
        return step(*args)
    except Stop as s:
        return stopped(s.step, s.what, s.code)


def fresh_setup(n, slug, detect):
    """A launch with no waiting preflight to resume: the environment and readiness checks, then the worktree's set-up;
    the exit code preflight stops with, else (worktree, fast tier command, issue body file)."""
    answered = {}
    stop = check_environment(answered)
    if stop is not None:
        return stop
    stop = check_readiness(answered.get("user", ""))
    if stop is not None:
        return stop
    return set_up(n, slug, detect)


def run(argv, wt):
    n, slug = argv
    env = tunables.with_values(VERI_ISSUE=n)
    detect = script("detect-test-command.sh")
    saved = load_pending(wt, n)
    fast = body_file = None
    if saved is None:
        ready = fresh_setup(n, slug, detect)
        if isinstance(ready, int):
            return ready
        wt, fast, body_file = ready
    got = {}
    code = event.stage("baseline", lambda: stopping(baseline_suite, n, wt, saved, fast, body_file, detect, env, got),
                       wt, event.context(env))
    if code != 0:
        return code
    return stopping(finish, n, wt, got["baseline"], got["full"], got["fast"], got["alone"], got["reused"],
                    got["full_secs"])


class _Preflight(types.ModuleType):
    """An attribute set on preflight is set on each split-out module that defines the name too."""

    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        for module in (preflight_support, preflight_readiness, preflight_baseline):
            if name in vars(module):
                setattr(module, name, value)


sys.modules[__name__].__class__ = _Preflight


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])

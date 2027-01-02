"""preflight.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import os
import sys
from typing import NamedTuple

import conductor_launch
import event
import fused
import git
import github_outage
import leaf_launch_env
import pinned_scripts
import preflight_support
import restart_marker
import run_dir
import run_pins
import stack_branch
import tunables
from preflight_baseline import Launch, Settled, baseline_suite, finish
from preflight_readiness import check_environment, check_readiness
from preflight_support import (
    CARRIED,
    Stop,
    call,
    checked,
    drop_pending,
    issue_body,
    label,
    load_pending,
    script,
    stopped,
)
from preflight_test_change import (
    REBASED_FROM,
    SET_UP_STEP,
    RefusedRerecord,
    launch_test_change,
    ledger_path,
    recorded_base,
    refused_cases,
    settle_test_change,
    without_put_back,
)

USAGE = "usage: preflight.sh <n> <slug>"
WORKTREE_SETUP = "worktree-setup.sh"


def handed_back(n, wt, ledger):
    """PREFLIGHT.md step 3's block for a worktree issue-worktree.sh handed back: discard a killed leaf's leftovers,
    rebase onto the default branch and, when that moved the branch, mark it, re-record the frozen tests (RP4) and run
    worktree-setup.sh again."""
    stray = checked(SET_UP_STEP, script("resume-clean.sh"), cwd=wt)
    CARRIED["stray"] = [line[3:] for line in stray.splitlines() if line.strip()]
    if os.path.exists(run_dir.run_file(wt, "restart-pending")):
        return
    code, out, _ = call(script("rebase-onto-default.sh"), "--graded-only", cwd=wt)
    if code not in (0, 1, 3):
        raise Stop(SET_UP_STEP, "rebase-onto-default.sh", code)
    if code == 1:
        CARRIED["conflict"] = [line.strip() for line in out.splitlines() if line.strip()]
        CARRIED["pre_rebase_sha"] = checked(SET_UP_STEP, "git", "rev-parse", "HEAD", cwd=wt).strip()
    if code != 0:
        return
    pre = out.split("\n", 1)[0].strip()
    CARRIED["rebased_from"] = pre
    lease = run_dir.run_file(wt, run_dir.REBASE_LEASE)
    if pre and not os.path.exists(lease):
        with open(lease, "w") as f:
            f.write(pre)
    head = checked(SET_UP_STEP, "git", "rev-parse", "HEAD", cwd=wt).strip()
    checked(SET_UP_STEP, script("event.sh"), "resume-rebase", "from=" + pre, "rebased=" + head, cwd=wt,
            env=tunables.with_values(VERI_ISSUE=n, VERI_ACTOR="conductor"))
    rerecord_or_judge(n, wt, ledger, pre)
    checked(SET_UP_STEP, script(WORKTREE_SETUP), n, cwd=wt, ok=(0, 3))


def rerecord_or_judge(n, wt, ledger, pre):
    """Re-records the frozen tests the rebase from <pre> moved; the cases refused go to the test-change verdict."""
    rerecord = (script("tests-frozen.sh"), "rerecord-rebased", ledger, pre)
    code, out, _ = call(*rerecord, cwd=wt)
    if code not in (0, 3):
        cases = refused_cases(wt, ledger, out)
        if code != 1 or not cases:
            raise Stop(SET_UP_STEP, label(*rerecord), code)
        with open(run_dir.issue_file(wt, n, REBASED_FROM), "a") as f:
            f.write(pre + "\n")
        unjudged = without_put_back(wt, ledger, cases)
        if unjudged:
            refused = RefusedRerecord(n, wt, label(*rerecord), code, unjudged)
            launch_test_change(refused)
            settle_test_change(refused)


def fresh_base(wt, main):
    """The merge base of HEAD and the branch the run was cut from: origin/<stack> when its cut recorded a stack, as
    rebase-onto-default.sh re-records it, else origin/HEAD (origin/<default> as the remote names it when that ref is
    absent); the local <stack>, or the local default branch read from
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
                raise Stop(SET_UP_STEP, "branch base: no refs/remotes/origin/HEAD names the local default branch", 2)
        elif git.default_branch(cwd=wt, remote=False) is not None:
            ref = "origin/HEAD"
        else:
            name = git.default_branch(cwd=wt)
            if name is None:
                raise Stop(SET_UP_STEP,
                           "branch base: no refs/remotes/origin/HEAD, and the remote names no default branch", 2)
            ref = "origin/" + name
    except stack_branch.Refused as refused:
        raise Stop(SET_UP_STEP, "branch base: " + str(refused), 2) from refused
    # git merge-base exits 1 when there is no common ancestor, so a 0 always printed one.
    code, out, _ = call("git", "merge-base", "HEAD", ref, cwd=wt)
    if code != 0:
        raise Stop(SET_UP_STEP, "git merge-base HEAD %s exit %d" % (ref, code), 2)
    return out.strip()


def refuse_unreachable(wt):
    if not pinned_scripts.cloud_root():
        return
    snapshot = os.path.dirname(preflight_support.SCRIPTS)
    for need, path, bits in (("write the worktree", wt, 0o3), ("read the skill snapshot", snapshot, 0o5),
                             ("read $VERI_VENV", tunables.venv_dir(), 0o5)):
        blocked = pinned_scripts.leaf_user_blocked_at(path, bits)
        if blocked:
            sys.stderr.write("preflight.sh: setup-failed: uid 1000 cannot %s %s: %s is owned by uid %d\n"
                             % (need, path, blocked, os.stat(blocked).st_uid))
            raise Stop(SET_UP_STEP, "setup-failed", 2)


class Invocation(NamedTuple):
    n: str
    slug: str
    detect: str


def set_up(invocation):
    """The run's worktree, made ready for its baseline suite: (worktree, fast tier command, issue body file)."""
    n, slug, detect = invocation
    wt = checked(SET_UP_STEP, script("issue-worktree.sh"), n, slug).strip()
    checked(SET_UP_STEP, script("stop-requested.sh"), "--clear", cwd=wt, ok=(0, 3))
    marker = run_dir.run_file(wt, "ci-conflict-rebased")
    if os.path.exists(marker):
        os.remove(marker)
    ledger = ledger_path(n)
    resume = os.path.exists(os.path.join(wt, ledger))
    CARRIED["run"] = "resume" if resume else "fresh"
    if not resume:
        checked(SET_UP_STEP, script("unlabel-issue.sh"), n, cwd=wt)
    checked(SET_UP_STEP, script(WORKTREE_SETUP), n, cwd=wt, ok=(0, 3))
    refuse_unreachable(wt)
    if os.path.exists(run_dir.run_file(wt, "handed-back")):
        handed_back(n, wt, ledger)
    return prepared(wt, detect, *(resumed_inputs(n, wt) if resume else fresh_inputs(n, wt)))


def resumed_inputs(n, wt):
    """A resumed run's (issue body file, branch base), the base the one its fresh launch recorded."""
    body_file = issue_body(n, wt)
    checked(SET_UP_STEP, script("requirements-preflight.sh"), body_file, ledger_path(n), cwd=wt)
    return body_file, recorded_base(n, wt, run_dir.main_tree_from_files(wt))


def fresh_inputs(n, wt):
    """A fresh run's (issue body file, branch base), the base recorded in the main working tree."""
    body_file = issue_body(n, wt)
    checked(SET_UP_STEP, script("requirements-preflight.sh"), body_file, cwd=wt)
    main = run_dir.main_tree_from_files(wt)
    base = fresh_base(wt, main)
    run_pins.write_branch_base(main, n, base)
    return body_file, base


def prepared(wt, detect, body_file, base):
    """set_up's answer for a worktree that is set up: (worktree, fast tier command, issue body file)."""
    # The fast command every leaf and verifier is handed is read at the branch base, the merge base of HEAD and
    # origin/HEAD (origin/<stack> on a stacked run) a verifier reads its run lines at, so a CLAUDE.md a leaf committed
    # on a resumed branch never sets it; with no base, detect-test-command.sh refuses (exit 2), never reading the
    # working tree (#4263). A fresh run records it in the main working tree once the branch is cut, and a resume reads
    # it back from there, never recomputing it from refs a leaf can rewrite (#4374).
    fast = checked(SET_UP_STEP, detect, "--tier", "fast", "--issue", body_file, "--at", base, wt, cwd=wt).strip()
    return wt, fast, body_file


def main(argv):
    if len(argv) != 2:
        sys.stderr.write(USAGE + "\n")
        return 2
    n = argv[0]
    CARRIED.clear()
    tree = run_dir.main_tree_from_files()
    os.chdir(tree)
    wt = run_dir.worktree(tree, n)
    if not os.path.isdir(os.path.join(wt, ".tdd")):
        # Unmarked: the stage's lines would create the worktree's directory, which a stop before step 3 must not leave.
        # A conductor's launch has made it (its pid file) before preflight runs, so every launched preflight is marked.
        return stopping(run, argv, wt)
    code = event.stage("preflight", lambda: stopping(run, argv, wt),
                       event.RunPlace(wt, event.context(tunables.with_values(VERI_ISSUE=n))))
    if code == 0:
        with contextlib.suppress(FileNotFoundError):
            restart_marker.clear(wt)
    return code


def stopping(step, *args):
    """`step(*args)`, a `Stop` it raises turned into its exit code, a `Waiting` into the `waiting on` line and 3."""
    try:
        return step(*args)
    except Stop as s:
        return stopped(s.step, s.what, s.code)
    except fused.Stop as s:
        return stopped(s.where, s.what, s.code or 1)
    except fused.Waiting as waiting:
        sys.stdout.write("waiting on %s\n" % waiting.name)
        return 3


def fresh_setup(invocation):
    """A launch with no waiting preflight to resume: the environment and readiness checks, then the worktree's set-up;
    the exit code preflight stops with, else (worktree, fast tier command, issue body file)."""
    answered = {}
    stop = check_environment(answered)
    if stop is not None:
        return stop
    stop = check_readiness(answered.get("user", ""))
    if stop is not None:
        return stop
    return set_up(invocation)


def run(argv, wt):
    n, slug = argv
    env = tunables.with_values(VERI_ISSUE=n)
    detect = script("detect-test-command.sh")
    saved = load_pending(wt, n)
    fast = body_file = None
    if saved and saved[0] == fused.TEST_CHANGE_LEAF:
        settle_test_change(RefusedRerecord(n, wt, *saved[1:]))
        drop_pending(wt, n)
        checked(SET_UP_STEP, script(WORKTREE_SETUP), n, cwd=wt, ok=(0, 3))
        wt, fast, body_file = prepared(wt, detect, *resumed_inputs(n, wt))
        saved = None
    elif saved is None:
        ready = fresh_setup(Invocation(n, slug, detect))
        if isinstance(ready, int):
            return ready
        wt, fast, body_file = ready
    got = {}
    leaf_env = leaf_launch_env.leaf_environment(env)
    pinned_scripts.trust(leaf_env, pinned_scripts.safe_directories(env))
    if conductor_launch.BASELINE_TMPDIR in env:
        leaf_env["TMPDIR"] = env[conductor_launch.BASELINE_TMPDIR]
    launch = Launch(n, wt, fast, body_file, detect, leaf_env)
    code = event.stage("baseline",
                       lambda: stopping(baseline_suite, launch, saved, got),
                       event.RunPlace(wt, event.context(env)))
    if code != 0:
        return code
    pinned_scripts.hand_to_leaf_user(wt)
    return stopping(finish, n, wt, Settled(**got))


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])

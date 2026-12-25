"""queued-merge.sh's online join: onto the stack branch on origin, and the reading of whether a pull request joins."""
import os
import subprocess

import git
import merge_common
import queued_merge_checks as checks
import queued_merge_common as common
import run_dir
import stack_branch

JOIN_ATTEMPTS = 5


def _joined(pid, repo, pr, worktree, branch, stack):
    """The join with the lock held, never releasing it: rebase onto origin/<stack>, push the run's branch under a lease,
    check the rebased tip, push it to <stack> as a compare-and-swap that can only fast-forward what was fetched (leased
    to the fetched stack, the tip descending from it): a push refused because origin's stack moved, or was rewound,
    starts again from the fetch, at most JOIN_ATTEMPTS times; a stack origin no longer has is exit 2. Returns an exit
    code, or raises checks.Stop."""
    checks.passed(checks.unchecked_steps(worktree, branch))
    lease = checks.tip(worktree, "nothing pushed")
    for _ in range(JOIN_ATTEMPTS):
        code, lease = _attempt(worktree, branch, stack, lease)
        if code is not None:
            return code
    common.say("origin's %s moved on each of %d attempts; nothing more pushed" % (stack, JOIN_ATTEMPTS))
    return 2


def _attempt(worktree, branch, stack, lease):
    """One attempt from the fetch on: (exit code, the lease on the run's branch), the code None to start again."""
    onto = _fetched_stack(worktree, branch, stack, lease)
    base = _rebased(worktree, branch, stack, onto)
    # The checked tip, saved now: it alone is pushed, to the run branch and to the stack.
    checked = common.rev(worktree, "HEAD")
    failed = _push_branch(worktree, branch, lease, checked)
    if failed:
        checks.refuse("%s; nothing pushed to %s" % (failed, stack))
    if base:
        # The run's commits now sit on <onto>, on origin too: the next join replays them from there.
        with open(run_dir.issue_file(worktree, run_dir.branch_issue(branch), "-base-sha"), "w") as f:
            f.write(onto + "\n")
    _check_tip(worktree, stack, checked)
    return _push_stack(worktree, stack, onto, checked), checked


def _push_branch(worktree, branch, lease, head):
    """Push <head> to the run's branch on origin, leased on <lease>: "" pushed, else what failed."""
    pushed = git.network("-C", worktree, "push", "--force-with-lease=%s:%s" % (branch, lease),
                         "origin", "%s:refs/heads/%s" % (head, branch))
    if pushed.returncode:
        return "the leased push of %s failed (exit %d): %s" % (branch, pushed.returncode, pushed.stderr.strip())
    return ""


def _fetched_stack(worktree, branch, stack, lease):
    """Origin's <stack> sha, fetched now; a stack that cannot be joined ends the join."""
    fetch = git.network("-C", worktree, "fetch", "--prune", "origin")
    if fetch.returncode:
        checks.refuse("git fetch origin got no answer (%s); nothing pushed" % fetch.stderr.strip())
    onto = common.rev(worktree, "refs/remotes/origin/" + stack)
    if not onto:
        checks.refuse("origin has no %s branch (deleted?); a join never recreates a stack, only a launch does — "
                      "nothing pushed" % stack)
    frozen, said = checks.stack_red(worktree)
    if frozen == 0:
        red = (said.split() + ["", ""])[:2]
        checks.refuse("the stack is frozen: CI's latest answer on origin/%s is red at %s (%s); nothing rebased or "
                      "pushed, the run kept to join once the stack is green. Next: stack-culprit.sh %s"
                      % (stack, red[0], red[1], red[0]), 1)
    if frozen != 3:
        checks.refuse("stack-red.sh exited %d, so whether the stack is red is not known; nothing rebased or pushed"
                      % frozen)
    if common.rev(worktree, "refs/remotes/origin/" + branch) != lease:
        checks.refuse("origin/%s is not the run's tip %s (a commit the worktree lacks, or none pushed); nothing "
                      "pushed" % (branch, lease))
    return onto


def _linear(worktree, stack, onto, before):
    """0 when <onto>..<before> holds no merge commit, else 2, said."""
    # A plain rebase: a join may never lose work. A commit rewound off the stack that the run still carries comes
    # back; the stack is only rewritten by a slice landing, which keeps every patch (git skips identical ones).
    merges = common.git(worktree, "rev-list", "--merges", "%s..%s" % (onto, before))
    if merges.returncode:
        common.say("git rev-list --merges %s..%s failed (exit %d); nothing pushed"
                   % (onto, before, merges.returncode))
        return 2
    if merges.stdout.strip():
        common.say("the run's history holds a merge commit (%s) and must be linear: a rebase would flatten it; "
                   "nothing pushed. Rebase the run's branch onto origin/%s so its history is linear, push it, and "
                   "join again" % (merges.stdout.split()[0], stack))
        return 2
    return 0


def _rebased(worktree, branch, stack, onto):
    """Rebase the run onto origin/<stack> and check its content: the recorded base sha or None."""
    before = common.rev(worktree, "HEAD")
    checks.passed(_linear(worktree, stack, onto, before))
    # A run whose cut recorded the stack's sha replays only its own commits (D27): a landing rewrites the stack, and
    # a plain rebase would replay the landed commits, conflicting where the default branch moved near one.
    base = checks.base_sha(worktree, branch)
    rebase = common.git(worktree, "rebase", *(["--onto", "origin/" + stack, base] if base else ["origin/" + stack]))
    if rebase.returncode and not common.rebasing(worktree):
        checks.refuse("git rebase onto origin/%s was refused without a conflict (exit %d); nothing pushed" % (
            stack, rebase.returncode))
    if rebase.returncode:
        common.git(worktree, "rebase", "--abort")
        checks.refuse("rebasing %s onto origin/%s conflicted (%s); aborted, nothing pushed" % (
            branch, stack, " ".join((rebase.stdout + rebase.stderr).split())[:400]), 1)
    differs = checks.content_differs(worktree, before, onto, base)
    if differs:
        checks.passed(checks.put_back(worktree, before, differs))
    return base


def _check_tip(worktree, stack, checked):
    """End the join unless the tip checks pass on <checked> and leave the worktree as it was."""
    checks.passed(checks.tip_checks(worktree, stack))
    changed = checks.changed(worktree, checked)
    if changed:
        checks.refuse("the fast tier or prose-owed.sh changed the worktree: %s; nothing pushed to %s"
                      % (changed, stack))


def _push_stack(worktree, stack, onto, head):
    """Push <head> to origin's <stack>, leased on <onto>: 0 pushed, 2 refused for good, None when the stack moved."""
    if not head or common.git(worktree, "merge-base", "--is-ancestor", onto, head).returncode:
        common.say("the rebased tip %s does not descend from origin/%s at %s; nothing pushed to it"
                   % (head, stack, onto))
        return 2
    # A compare-and-swap that can only fast-forward: the lease is the stack as fetched, and the tip descends from
    # it.
    if not git.network("-C", worktree, "push", "--force-with-lease=%s:%s" % (stack, onto), "origin",
                       "%s:refs/heads/%s" % (head, stack)).returncode:
        return 0
    if (git.network("-C", worktree, "fetch", "--prune", "origin").returncode
            or common.rev(worktree, "refs/remotes/origin/" + stack) == onto):
        common.say("the push of %s to %s was refused and origin's %s did not move; nothing more pushed"
                   % (head, stack, stack))
        return 2
    common.say("origin's %s moved during the join; starting again from the fetch" % stack)
    return None


def _state(pull):
    """What a read of the pull request answered, for a message: GitHub's text is untrusted, so repr'd and cut short."""
    if pull is None:
        return "no answer"
    return "state %s, merged %s" % (repr(pull.get("state"))[:40], repr(pull.get("merged"))[:40])


def _confirmed(repo, pr, stack, window):
    """0 when a read of <pr> over the settle window answers merged: true; 2 naming the last state read otherwise."""
    answers = merge_common.settle(lambda: common.pull(repo, pr), window)
    if merge_common.merged(answers[-1]):
        return 0
    common.say("%s did not read merged after the push to %s (last read: %s); the stack is left as pushed" % (
        pr, stack, _state(answers[-1])))
    return 2


def join(run, stack, window):
    """Join <run> to <stack> under the merge lock, released on every exit path."""
    pid, repo, pr, worktree, branch = run
    code = common.take_lock(pid, pr, worktree)
    if code:
        return code
    try:
        code = _joined(pid, repo, pr, worktree, branch, stack)
        code = code or _confirmed(repo, pr, stack, window)
    except checks.Stop as stop:
        code = stop.code
    finally:
        released = common.release(pid)
    if code:
        return code
    tracked, said = _track(worktree)
    said = " ".join(said.split())[:200] or "it said nothing"
    # The join has already succeeded: a tracking pull request not (re)opened is said, never the join's failure.
    if tracked == 3:
        common.say("joined, but stack-pr.sh exit 3 says the stack is not ahead of the default branch right after the "
                   "push (%s); no tracking pull request opened" % said)
    elif tracked:
        common.say("joined, but stack-pr.sh failed, exit %d (%s); the stack's tracking pull request may be missing" % (
            tracked, said))
    return _join_cleanup(worktree, branch, released)


def _track(worktree):
    """stack-pr.sh run in <worktree>, so the first join after a landing reopens the tracking pull request:
    (exit code, its stderr). Bounded like the join's git network calls: after VERI_GIT_NETWORK_TIMEOUT seconds its
    whole process group is killed and the call answers 2, its stderr naming the limit."""
    run = common.bounded([os.path.join(common.SCRIPTS, "stack-pr.sh")], common.NETWORK, cwd=worktree,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return run.returncode, run.stderr or ""


def _join_cleanup(worktree, branch, released):
    """After a confirmed join, the lock already released: delete the run's remote branch, remove its worktree and
    its local branch; the main clone is not moved, since a join does not move the default branch. 0, or 2 naming
    each step that failed (a failed release among them)."""
    failed = ["release"] if released else []
    clone = os.path.dirname(
        common.git(worktree, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    common.delete_branch(failed, worktree, branch, lambda cwd, *args: git.network("-C", cwd, *args))
    common.delete_run_records(failed, worktree, branch, lambda cwd, *args: git.network("-C", cwd, *args))
    common.step(failed, "worktree remove", worktree, "worktree", "remove", worktree)
    common.step(failed, "local branch delete", clone, "branch", "-D", branch)
    if failed:
        common.say("joined, but cleanup failed: %s" % ", ".join(failed))
        return 2
    return 0


def stack_base(repo, pr, worktree, branch=None):
    """(stack, None) when the worktree's CLAUDE.md names a stack and <pr> reads as based on it, to join; (None, None) to
    merge as before; (None, (message, code)) to refuse before the lock. Raises stack_branch.Refused for a name that
    cannot be a stack."""
    stack = stack_branch.named(worktree)
    record = stack_branch.recorded_base(worktree)
    recorded = record[1].strip() if record else None
    if record and recorded != stack:
        return None, ("%s records the base %r its run was cut from, but the worktree's CLAUDE.md names %s; neither"
                      " joined nor merged" % (record[0], recorded[:80], repr(stack) if stack else "no stack"), 2)
    if not stack:
        return None, None
    pull = common.pull(repo, pr)
    base = pull.get("base") if isinstance(pull, dict) else None
    ref = base.get("ref") if isinstance(base, dict) else None
    if not isinstance(ref, str) or not ref:
        return None, ("could not read the base branch of %s from GitHub; neither joined nor merged" % pr, 2)
    if ref != stack:
        return None, None
    default = (base.get("repo") or {}).get("default_branch") if isinstance(base.get("repo"), dict) else None
    if not isinstance(default, str) or not default:
        return None, ("could not read the default branch of %s's repository from GitHub; nothing joined" % pr, 2)
    if default == stack:
        return None, ("the stack branch %s is the default branch of %s's repository; a join there would be a direct"
                      " push to it — nothing joined" % (stack, pr), 2)
    if pull.get("merged") is True:
        return None, ("%s already reads merged into %s; nothing to join" % (pr, stack), 3)
    if pull.get("state") != "open":
        return None, ("%s reads %s and not merged; nothing joined" % (pr, repr(pull.get("state"))[:40]), 2)
    head = pull.get("head") if isinstance(pull.get("head"), dict) else {}
    tip = common.rev(worktree, "HEAD")
    if head.get("ref") != branch or not tip or head.get("sha") != tip:
        return None, ("%s's head reads %s at %s, not the branch %s at %s being joined; nothing joined" % (
            pr, repr(head.get("ref"))[:80], repr(head.get("sha"))[:50], branch, tip or "an unresolvable HEAD"), 2)
    return stack, None

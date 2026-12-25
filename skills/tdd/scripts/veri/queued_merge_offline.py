"""queued-merge.sh's offline join: onto the local stack while `.tdd/github-outage` exists, with its full-suite gate."""
import os
import subprocess
import sys

import git
import queued_merge_checks as checks
import queued_merge_common as common
import stack_branch


def outage(worktree):
    """True when `.tdd/github-outage` exists in the main working tree <worktree> belongs to, read with no process."""
    clone = common.main_clone(worktree)
    return bool(clone) and os.path.exists(os.path.join(clone, ".tdd", "github-outage"))


def offline_stack(worktree):
    """The stack to join offline while the outage file exists: the stack the worktree's CLAUDE.md names, read with no
    call to origin, when the run's cut recorded it in `.tdd/issue-<n>-base`; None to go on as online."""
    record = stack_branch.recorded_base(worktree)
    if not record:
        return None
    stack = stack_branch.named(worktree, remote=False)
    return stack if stack and record[1].strip() == stack else None


def join_offline(run, stack, skip=None):
    """The offline join (PRD 033.2a): onto the local <stack> under the merge lock, released on every exit path, with no
    call to GitHub. Returns an exit code."""
    pid, _, pr, worktree, branch = run
    code = common.take_lock(pid, pr, worktree)
    if code:
        return code
    try:
        code = _joined_offline(pr, worktree, branch, stack, skip)
    finally:
        released = common.release(pid)
    if code:
        return code
    return _offline_cleanup(worktree, branch, released)


def _offline_cleanup(worktree, branch, released):
    """After an offline join, the lock already released: remove the run's worktree and its local branch, and leave its
    remote branch and run records for the recovery, which needs GitHub. 0, or 2 naming each step that failed."""
    failed = ["release"] if released else []
    clone = common.main_clone(worktree)
    common.step(failed, "worktree remove", worktree, "worktree", "remove", worktree)
    common.step(failed, "local branch delete", clone, "branch", "-D", branch)
    if failed:
        common.say("joined offline, but cleanup failed: %s" % ", ".join(failed))
        return 2
    return 0


def _holder(worktree, stack):
    """The worktree <stack> is checked out in, "" when none is; None when `git worktree list` fails."""
    listed = common.git(worktree, "worktree", "list", "--porcelain")
    if listed.returncode:
        return None
    for block in listed.stdout.split("\n\n"):
        lines = block.splitlines()
        if lines and "branch refs/heads/" + stack in lines:
            return lines[0].removeprefix("worktree ")
    return ""


def _local_stack(worktree, stack):
    """The local <stack>'s sha, created at origin/<stack> as last fetched when absent: (sha, None), or ("", refusal)."""
    holder = _holder(worktree, stack)
    if holder is None:
        return "", "git worktree list failed, so whether %s is checked out is not known" % stack
    if holder:
        return "", "the local %s is checked out in %s, a second writer" % (stack, holder)
    fetched = common.git(worktree, "rev-parse", "--verify", "refs/remotes/origin/" + stack).stdout.strip()
    if not fetched:
        return "", "origin/%s does not resolve as last fetched" % stack
    onto = common.git(worktree, "rev-parse", "--verify", "refs/heads/" + stack).stdout.strip()
    if not onto:
        made = common.git(worktree, "branch", stack, fetched)
        if made.returncode:
            return "", "creating the local %s at origin/%s %s failed (exit %d): %s" % (
                stack, stack, fetched, made.returncode, " ".join(made.stderr.split())[:200])
        return fetched, None
    if common.git(worktree, "merge-base", "--is-ancestor", fetched, onto).returncode:
        return "", "the local %s at %s does not descend from origin/%s at %s" % (stack, onto, stack, fetched)
    return onto, None


def _joined_offline(pr, worktree, branch, stack, skip=None):
    """The offline join with the lock held: _prepared's guards, the rebase onto the local <stack>, the tip checks and
    the full suite, the Veri-Joined amend and a fast-forward of the local <stack>. <skip> ("<model-id> <reason>") skips
    the full suite. Returns an exit code."""
    before, onto, code = _prepared(worktree, branch, stack)
    if code:
        return code
    base, code = _rebased_offline(worktree, branch, stack)
    if code:
        return code
    checked = common.rev(worktree, "HEAD")
    if not checked:
        return checks.put_back(worktree, before, "git rev-parse HEAD failed on the rebased tip")
    if checked == onto:
        return _rejoined(pr, worktree, branch, stack, before, onto)
    differs = checks.content_differs(worktree, before, onto, base)
    if differs:
        return checks.put_back(worktree, before, differs)
    code = checks.tip_checks(worktree, stack)
    if code:
        return code
    suite, code = _gated(worktree, stack, checked, skip)
    if code:
        return code
    joined, code = _amended(worktree, stack, ("Veri-Joined: %s %s" % (pr, branch), "Veri-Joined-Onto: " + onto,
                                              "Veri-Suite: " + suite))
    return code or _moved(worktree, stack, onto, joined)


def _prepared(worktree, branch, stack):
    """The online join's guards that need no network (an unticked ledger step, the freeze stack-red.sh reads from
    `.tdd/stack-local-red` (exit 1 while it exits 0, 2 on any exit but 0 and 3), an unresolvable HEAD, a merge commit
    in the run's history): (the run's tip, the local <stack>'s sha, 0), else (None, None, exit code)."""
    code = checks.unchecked_steps(worktree, branch) or _unfrozen(worktree, stack)
    if code:
        return None, None, code
    before = common.rev(worktree, "HEAD")
    if not before:
        common.say("the worktree's HEAD does not resolve; nothing joined")
        return None, None, 2
    onto, refusal = _local_stack(worktree, stack)
    if refusal:
        common.say(refusal + "; nothing joined")
        return None, None, 2
    code = _linear(worktree, stack, onto, before)
    if code:
        return None, None, code
    return before, onto, 0


def _unfrozen(worktree, stack):
    """0 when stack-red.sh says the local <stack> is not frozen, 1 when it is, 2 when it gives no answer."""
    frozen, said = checks.stack_red(worktree)
    if frozen == 0:
        common.say("the local %s is frozen: stack-red.sh says %s; nothing joined, the run kept to join once a green "
                   "full run on the stack's tip lifts it. Next: queued-merge.sh --local-green"
                   % (stack, " ".join(said.split())[:300]))
        return 1
    if frozen != 3:
        common.say("stack-red.sh exited %d, so whether the local %s is frozen is not known; nothing joined"
                   % (frozen, stack))
        return 2
    return 0


def _linear(worktree, stack, onto, before):
    """0 when <onto>..<before> holds no merge commit, else 2, said."""
    merges = common.git(worktree, "rev-list", "--merges", "%s..%s" % (onto, before))
    if merges.returncode:
        common.say("git rev-list --merges %s..%s failed (exit %d); nothing joined" % (onto, before, merges.returncode))
        return 2
    if merges.stdout.strip():
        common.say("the run's history holds a merge commit (%s) and must be linear: a rebase would flatten it; nothing"
                   " joined. Rebase the run's branch onto the local %s so its history is linear, and join again"
                   % (merges.stdout.split()[0], stack))
        return 2
    return 0


def _rebased_offline(worktree, branch, stack):
    """Rebase the run onto the local <stack>: (the recorded base sha or None, exit code)."""
    try:
        base = checks.base_sha(worktree, branch)
    except checks.Garbled as garbled:
        common.say(str(garbled))
        return None, 2
    rebase = common.git(worktree, "rebase", *(["--onto", stack, base] if base else [stack]))
    if rebase.returncode and not common.rebasing(worktree):
        common.say("git rebase onto the local %s was refused without a conflict (exit %d); nothing joined" % (
            stack, rebase.returncode))
        return base, 2
    if rebase.returncode:
        common.git(worktree, "rebase", "--abort")
        common.say("rebasing %s onto the local %s conflicted (%s); aborted, nothing joined" % (
            branch, stack, " ".join((rebase.stdout + rebase.stderr).split())[:400]))
        return base, 1
    return base, 0


def _gated(worktree, stack, checked, skip):
    """The full suite on <checked>, or its skip: (the Veri-Suite value, 0), else (value or None, exit code)."""
    if skip:
        common.say("the full suite skipped on the rebased tip by --skip-suite %s" % skip)
        code, suite = 0, "skipped " + skip
    else:
        code, suite = _full_gate(worktree, stack)
    if code == 1:
        return suite, _freeze(worktree, stack, checked, suite)
    if code:
        return suite, code
    changed = checks.changed(worktree, checked)
    if changed:
        common.say("the fast tier, prose-owed.sh or the full suite changed the worktree: %s; the local %s not moved" % (
            changed, stack))
        return suite, 2
    return suite, 0


def _amended(worktree, stack, trailers):
    """Amend the rebased tip with <trailers>: (the amended sha, 0), else (sha or "", 2)."""
    flags = [arg for trailer in trailers for arg in ("--trailer", trailer)]
    amend = common.git(worktree, "commit", "--amend", "--no-edit", "--no-verify", "--allow-empty", *flags)
    joined = common.rev(worktree, "HEAD")
    if amend.returncode or not joined:
        common.say("amending the rebased tip with its Veri-Joined trailer failed (exit %d): %s; the local %s not "
                   "moved" % (amend.returncode, " ".join(amend.stderr.split())[:200], stack))
        return joined, 2
    return joined, 0


def _moved(worktree, stack, onto, joined):
    """Fast-forward the local <stack> from <onto> to <joined> and print it: 0, or 2 when it is not moved."""
    # Only a fast-forward moves the local stack: the amended tip must descend from the stack it was rebased onto.
    if common.git(worktree, "merge-base", "--is-ancestor", onto, joined).returncode:
        common.say("the joined tip %s does not descend from the local %s at %s; the local %s not moved" % (
            joined, stack, onto, stack))
        return 2
    moved = common.git(worktree, "update-ref", "refs/heads/" + stack, joined, onto)
    if moved.returncode:
        common.say("moving the local %s from %s to %s failed (exit %d): %s" % (
            stack, onto, joined, moved.returncode, " ".join(moved.stderr.split())[:200]))
        return 2
    print("joined offline, no tag %s" % joined)
    return 0


def _rejoined(pr, worktree, branch, stack, before, onto):
    """The rebased tip is the local <stack>'s own tip <onto>: the run adds no commit to it. Exit 3 when <onto> carries
    this run's `Veri-Joined: <pr> <branch>` trailer (a retry after an offline join whose cleanup failed), the branch put
    back to <before>; exit 2 otherwise. Either way nothing is amended and the stack does not move."""
    shown = common.git(worktree, "show", "-s", stack_branch.VERI_JOINED_FORMAT, onto)
    if shown.returncode:
        return checks.put_back(worktree, before, "git show %s failed (exit %d), so whether the run joined it is not "
                               "known" % (onto, shown.returncode))
    if "%s %s" % (pr, branch) not in [line.strip() for line in shown.stdout.splitlines()]:
        return checks.put_back(worktree, before, "the rebased tip is the local %s's own tip %s, which carries no "
                               "Veri-Joined trailer of %s %s: the run adds no commit, and amending it would rewrite "
                               "the stack" % (stack, onto, pr, branch))
    if before != onto and git.git("-C", worktree, "reset", "--hard", before, capture_output=True, text=True).returncode:
        common.say("the local %s at %s already carries this run's Veri-Joined trailer, but putting the branch back "
                   "failed: run git -C %s reset --hard %s; nothing joined again" % (stack, onto, worktree, before))
        return 2
    common.say("the local %s at %s already carries this run's Veri-Joined trailer: joined before; nothing joined "
               "again" % (stack, onto))
    return 3


def _full_gate(worktree, stack):
    """The all-tier command `detect-test-command.sh --tier all` prints, run on the rebased tip in <worktree>: (code, the
    Veri-Suite trailer's value, or on red the failed cases): 0 "passed" green, 0 "not gated" with no command (said in
    one stderr line), 1 red, 2 when the command cannot be read. The run's output is captured, then written out as it
    came."""
    found = common.start("detect-test-command.sh", "--tier", "all", cwd=worktree, capture=True)
    full = found.stdout.strip()
    if found.returncode not in (0, 3):
        common.say("detect-test-command.sh --tier all exited %d; the local %s not moved" % (found.returncode, stack))
        return 2, None
    if not full:
        common.say("no all-tier command (detect-test-command.sh --tier all printed nothing); the join onto the local "
                   "%s is not gated" % stack)
        return 0, "not gated"
    run = subprocess.run(["sh", "-c", full], cwd=worktree, capture_output=True, text=True)
    sys.stdout.write(run.stdout or "")
    sys.stderr.write(run.stderr or "")
    if run.returncode:
        common.say("the full suite (%s) is red on the rebased tip; the local %s not moved" % (full, stack))
        return 1, _failed_cases(run)
    return 0, "passed"


def _failed_cases(run):
    """The cases a red full run names, one per pytest `FAILED <case>` or `ERROR <case>` line of its output; when it
    names none, one line saying so with its exit code."""
    cases = [line.split()[1] for line in ((run.stdout or "") + (run.stderr or "")).splitlines()
             if line.startswith(("FAILED ", "ERROR ")) and len(line.split()) > 1]
    return cases or ["(no FAILED or ERROR line in the full suite's output; exit %d)" % run.returncode]


def _freeze(worktree, stack, checked, cases):
    """After a red gate on <checked>: when a commit of origin/<stack>..<stack> carries `Veri-Suite: skipped`, write
    `.tdd/stack-local-red` in the main working tree (<checked>, then one line per failed case), since the red may then
    be a skipped join's and not the candidate's own (PRD 033.2b, OL9). 1 (the gate's red) once written or with no
    skipped commit, 2 when the range cannot be read or the file cannot be written."""
    span = "refs/remotes/origin/%s..refs/heads/%s" % (stack, stack)
    logged = common.git(worktree, "log", "--format=%(trailers:key=Veri-Suite,valueonly,unfold)", span)
    if logged.returncode:
        common.say("the full suite is red, but git log of %s failed (exit %d), so whether a Veri-Suite: skipped join "
                   "sits on the local %s is not known; nothing frozen" % (span, logged.returncode, stack))
        return 2
    if not any(line.strip().startswith("skipped") for line in logged.stdout.splitlines()):
        return 1
    path = os.path.join(common.main_clone(worktree), ".tdd", "stack-local-red")  # resolved already: outage needed it
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in [checked] + cases))
    except OSError as error:
        common.say("the full suite is red over a Veri-Suite: skipped join, but writing %s failed (%s); nothing "
                   "frozen" % (path, error))
        return 2
    common.say("a Veri-Suite: skipped join sits on the local %s, so the red may not be this run's: wrote %s, which "
               "freezes joins until queued-merge.sh --local-green runs green" % (stack, path))
    return 1

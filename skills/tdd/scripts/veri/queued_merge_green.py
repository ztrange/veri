"""queued-merge.sh's --skip-suite and --local-green: the argument that skips the offline join's gate, and the full run
that lifts the local freeze."""
import os
import re
import subprocess
import sys

import queued_merge_common as common
import run_dir
import stack_branch

USAGE = ("usage: queued-merge.sh [--skip-suite <model-id> <reason>] [--tag <vN.M>] "
         "<pr-url|issue#<n>> <worktree> <branch> <tag-message|->\n"
         "       queued-merge.sh --local-green")
SKIPPER = re.compile(r"opus|fable", re.IGNORECASE)


def skip_suite(argv):
    """(skip, rest, None) from argv: skip is "<model-id> <reason>" when argv starts with --skip-suite, else None;
    (None, None, code) refusing an id naming neither opus nor fable, or a blank reason (PRD 033.2b, OL6)."""
    if argv[:1] != ["--skip-suite"]:
        return None, argv, None
    if len(argv) != 7:
        print(USAGE, file=sys.stderr)
        return None, None, 2
    model, reason = argv[1], " ".join(argv[2].split())
    if not SKIPPER.search(model):
        common.say("--skip-suite takes a model id naming opus or fable, not %r: a model below Opus never skips the "
                   "gate; nothing done" % model[:80])
        return None, None, 2
    if not reason:
        common.say("--skip-suite needs a reason after the model id; nothing done")
        return None, None, 2
    return "%s %s" % (model, reason), argv[3:], None


def local_green(argv):
    """--local-green (PRD 033.2b, OL20), run in the target repository's clone during an outage: under the merge lock,
    the all-tier command on the local stack's tip in a worktree added there and removed after; green removes
    `.tdd/stack-local-red` (0), red keeps it (1). 2 outside an outage, with no stack named or on no answer; 3 when no
    `.tdd/stack-local-red` exists, nothing locked or run."""
    if argv:
        print(USAGE, file=sys.stderr)
        return 2
    clone, stack, red, code = _frozen_stack()
    if code is not None:
        return code
    pid = str(os.getpid())
    code = common.script("merge-lock.sh", "take", "--pid", pid)
    if code:
        common.say("taking the merge lock failed (exit %d)" % code)
        return code
    code, released = _run_then(lambda: _green_tip(clone, stack, red, pid), lambda: common.release(pid))
    return 2 if released else code


def _run_then(run, cleanup):
    """(run's answer, cleanup's answer): <cleanup> is called even when <run> raises or is interrupted."""
    try:
        answer = run()
    finally:
        cleaned = cleanup()
    return answer, cleaned


def _frozen_stack():
    """(clone, stack, red, None) for an outage's frozen local stack, else (None, None, None, code): 2 or 3 as
    local_green's."""
    try:
        clone = run_dir.main_tree_from_files()
    except OSError as error:
        common.say("the main working tree cannot be read (%s); nothing run" % error)
        return None, None, None, 2
    if not os.path.exists(os.path.join(clone, ".tdd", "github-outage")):
        common.say("--local-green runs only during a GitHub outage (.tdd/github-outage exists); online, CI's answer "
                   "on the stack lifts a freeze; nothing run")
        return None, None, None, 2
    try:
        stack = stack_branch.named(clone, remote=False)
    except stack_branch.Refused as refused:
        common.say("%s; nothing run" % refused)
        return None, None, None, 2
    if not stack:
        common.say("the repository's CLAUDE.md names no stack branch, so there is no local stack to run; nothing run")
        return None, None, None, 2
    red = os.path.join(clone, ".tdd", "stack-local-red")
    if not os.path.exists(red):
        common.say("%s does not exist, so the local %s is not frozen; nothing run" % (red, stack))
        return None, None, None, 3
    return clone, stack, red, None


def _green_tip(clone, stack, red, pid):
    """The all-tier command on the local <stack>'s tip, in a worktree added at it and removed after, with the lock held:
    0 green and <red> removed, 1 red and <red> kept, 2 on no answer (a failed worktree removal included)."""
    tip = common.rev(clone, "refs/heads/" + stack)
    if not tip:
        common.say("the local %s does not resolve; %s kept" % (stack, red))
        return 2
    worktree = os.path.join(clone, ".tdd", "local-green-" + pid)
    added = common.git(clone, "worktree", "add", "--detach", worktree, tip)
    if added.returncode:
        common.say("git worktree add --detach %s %s failed (exit %d): %s; %s kept" % (
            worktree, tip, added.returncode, " ".join(added.stderr.split())[:200], red))
        return 2
    code, removed = _run_then(lambda: _green_run(worktree, stack, tip, red),
                              lambda: common.git(clone, "worktree", "remove", "--force", worktree))
    if removed.returncode:
        common.say("git worktree remove --force %s failed (exit %d): %s" % (
            worktree, removed.returncode, " ".join(removed.stderr.split())[:200]))
        return 2
    return code


def _green_run(worktree, stack, tip, red):
    found = common.start("detect-test-command.sh", "--tier", "all", cwd=worktree, capture=True)
    full = found.stdout.strip()
    if found.returncode not in (0, 3) or not full:
        common.say("no all-tier command for the local %s's tip (detect-test-command.sh --tier all exited %d%s), so no "
                   "green run can lift the freeze; %s kept"
                   % (stack, found.returncode, "" if full else ", printing nothing", red))
        return 2
    if subprocess.run(["sh", "-c", full], cwd=worktree).returncode:
        common.say("the full suite (%s) is red on the local %s's tip %s; %s kept" % (full, stack, tip, red))
        return 1
    try:
        os.remove(red)
    except OSError as error:
        common.say("the full suite is green on the local %s's tip %s, but removing %s failed (%s)"
                   % (stack, tip, red, error))
        return 2
    common.say("the full suite is green on the local %s's tip %s; removed %s, so joins go on" % (stack, tip, red))
    return 0

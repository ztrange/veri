"""The content and tip checks both of queued_merge's joins share."""
import os
import re
import subprocess

import git
import queued_merge_common as common
import run_dir


class Stop(Exception):
    """The join ends here with exit <code>, its reason already said."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def refuse(message, code=2):
    """Say <message> and end the join with exit <code>."""
    common.say(message)
    raise Stop(code)


def passed(code):
    """End the join with <code>, a check's exit code whose reason is already said, unless it is 0."""
    if code:
        raise Stop(code)


def under_lock(run, joining):
    """Run <joining> under the merge lock taken for <run>, released on every exit path: (its code or a Stop's, what the
    release answered). A lock not taken answers (its code, 0) with <joining> never run."""
    pid, _, pr, worktree, _ = run
    code = common.take_lock(pid, pr, worktree)
    if code:
        return code, 0
    try:
        code = joining()
    except Stop as stop:
        code = stop.code
    finally:
        released = common.release(pid)
    return code, released


def tip(worktree, undone):
    """The sha of <worktree>'s HEAD; one that does not resolve ends the join, <undone> saying what was not done."""
    return common.rev(worktree, "HEAD") or refuse("the worktree's HEAD does not resolve; " + undone)


def unchecked_steps(worktree, branch):
    """0 when the run's committed ledger has no unticked line but its `⟦full-suite⟧` ones, which a stacked run never
    ticks (CI on the stack's tip is that run); 1 naming the first other one; 2 when the ledger cannot be read."""
    issue = run_dir.branch_issue(branch)
    if issue is None:
        return 0
    path = run_dir.ledger(worktree, issue)
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError) as error:
        common.say("the ledger %s cannot be read (%s); nothing pushed" % (path, error))
        return 2
    for line in lines:
        if line.startswith("- [ ] ") and "⟦full-suite⟧" not in line:
            common.say("the ledger %s has an unchecked step: %s; nothing pushed" % (path, line[6:]))
            return 1
    return 0


def content_differs(worktree, before, onto, base=None):
    """None when the rebased HEAD's tree equals the tree of merging <before> (the run's pre-rebase tip) with <onto> (the
    stack as fetched), from <base> (the run's recorded base sha) when given: complete by construction, since it compares
    content, not commits. Otherwise the refusal: a merge-tree that fails or reports conflicts is named as that, a
    differing tree names the first paths that differ."""
    merged = common.git(worktree, "merge-tree", "--write-tree", *(["--merge-base=" + base] if base else []),
                        before, onto)
    if merged.returncode == 1:
        return ("git merge-tree --write-tree %s %s reports a conflict, so the rebased tip cannot be checked"
                % (before, onto))
    expected = merged.stdout.split("\n", 1)[0].strip() if not merged.returncode else ""
    if not expected:
        return "git merge-tree --write-tree %s %s failed (exit %d): %s" % (
            before, onto, merged.returncode, " ".join(merged.stderr.split())[:200])
    actual = common.rev(worktree, "HEAD^{tree}")
    if not actual:
        return "git rev-parse HEAD^{tree} failed on the rebased tip"
    if actual == expected:
        return None
    names = common.git(worktree, "diff", "--name-only", expected, actual).stdout.split()
    return "the rebased tip's content is not the merge of the run's tip %s and origin's stack %s; differing: %s" % (
        before, onto, " ".join(names[:5]) or "(git diff named no path)")


def put_back(worktree, before, message):
    """Refuse with <message>, the local branch put back to the run's pre-rebase tip <before>, so the worktree agrees
    with origin's run branch again; exit 2. A reset that fails is said, with the exact command to run."""
    reset = git.git("-C", worktree, "reset", "--hard", before, capture_output=True, text=True)
    if reset.returncode:
        message += "; putting the branch back failed (%s): run git -C %s reset --hard %s" % (
            " ".join(reset.stderr.split())[:200], worktree, before)
    common.say(message + "; nothing pushed")
    return 2


def base_sha(worktree, branch):
    """The sha the run's cut recorded in `.tdd/issue-<n>-base-sha` (or its last join rewrote there), None when the file
    is absent: a run cut before it existed rebases as before. A record that is not one commit sha ends the join."""
    path = run_dir.issue_file(worktree, run_dir.branch_issue(branch), "-base-sha")
    try:
        with open(path) as f:
            text = f.read()
    except FileNotFoundError:
        return None
    if not re.fullmatch(r"[0-9a-f]{7,40}\n?", text):
        refuse("%s holds %r, not one commit sha; nothing rebased or pushed" % (path, text[:80]))
    return text.strip()


def changed(worktree, checked):
    """None when <worktree>'s HEAD is still the <checked> tip and nothing is uncommitted; else what changed, said."""
    head, status = common.rev(worktree, "HEAD"), common.git(worktree, "status", "--porcelain")
    if head == checked and not status.returncode and not status.stdout.strip():
        return None
    return "HEAD is %s, the checked tip %s%s" % (head or "unresolvable", checked, "; uncommitted: " + " ".join(
        status.stdout.split()[1::2][:5]) if status.stdout.strip() else "")


def tip_checks(worktree, stack):
    """The fast tier and prose-owed.sh on the rebased tip in <worktree>: 0 green, 1 red or a unit owing a grade, 2 no
    answer."""
    found = common.start(common.Script("detect-test-command.sh", cwd=worktree, capture=True), "--tier", "fast")
    fast = found.stdout.strip()
    if found.returncode or not fast:
        common.say("no fast-tier command for the rebased tip (detect-test-command.sh exited %d); nothing pushed to "
                   "%s" % (found.returncode, stack))
        return 2
    if subprocess.run(["sh", "-c", fast], cwd=worktree).returncode:
        common.say("the fast tier (%s) is red on the rebased tip; nothing pushed to %s" % (fast, stack))
        return 1
    owed = common.start(common.Script("prose-owed.sh", cwd=worktree), worktree).returncode
    if owed:
        common.say("prose-owed.sh exited %d on the rebased tip; nothing pushed to %s" % (owed, stack))
        return 1 if owed == 1 else 2
    return 0


def stack_red(worktree):
    """stack-red.sh run in <worktree>: (exit code, its stdout), its stderr passed through. Bounded like
    queued_merge_join's _track."""
    run = common.bounded([os.path.join(common.SCRIPTS, "stack-red.sh")], common.NETWORK, cwd=worktree,
                         stdout=subprocess.PIPE, text=True)
    return run.returncode, run.stdout or ""

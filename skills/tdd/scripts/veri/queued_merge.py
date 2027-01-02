"""queued-merge.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import glob
import json
import os
import re
import subprocess
import sys

import ci_on_pr
import entry
import event
import gh_call_log
import merge_common
import paths
import pinned_scripts
import queued_merge_cleanup as cleanup
import queued_merge_common as common
import queued_merge_green as green
import queued_merge_join as joining
import queued_merge_offline as offline
import run_dir
import stack_branch
import tunables
import version_tag
from github import NoAnswer, TimedOut, gh_json_page, run_gh
from github_pulls import FIRST_PULL_URL, head_pulls_path

USAGE = green.USAGE
SCRIPTS = paths.resolved_scripts_of(__file__)
RELEASE_FILES = cleanup.RELEASE_FILES

RELEASE, LEAVE = "release", "leave"
_BASE = "origin/main"
_CLEAR_BY_HAND = "lock kept, clear it with merge-lock.sh release --force"
_RERUN_TAKES_OVER = ("lock kept; once the cause is dealt with, running queued-merge.sh again for the same PR takes the "
                     "lock over, with no merge-lock.sh release --force")

_Run = collections.namedtuple("_Run", "pid repo pr worktree branch")
_Request = collections.namedtuple("_Request", "pr worktree branch message skip tag")


def _merged(repo, pr):
    """GitHub's pull record when it answers merged: true; None when it answers anything else."""
    pull = common.pull(repo, pr)
    return pull if pull and pull.get("merged") is True else None


def _closed(repo, pr):
    pull = common.pull(repo, pr)
    return bool(pull) and pull.get("state") == "closed" and pull.get("merged") is False


def _refused(message, code=2):
    """A refusal that frees the lock: main releases it once, after the message."""
    common.say(message)
    return code, RELEASE


def _before_rebase(run):
    """The checks made before the rebase: (lease, None) to go, ("", (message, code)) to refuse. No lock logic."""
    _, repo, pr, worktree, branch = run
    if _merged(repo, pr) is not None:
        return "", ("%s is already merged; nothing rebased or pushed" % pr, 2)
    if _closed(repo, pr):
        return "", ("%s is closed and unmerged; nothing rebased or pushed" % pr, 2)
    pull = common.pull(repo, pr)
    head_sha = ((pull or {}).get("head") or {}).get("sha")
    if not isinstance(head_sha, str) or not head_sha:
        return "", ("could not read the head of %s from GitHub; nothing rebased or pushed" % pr, 2)
    if not common.git(worktree, "merge-base", "--is-ancestor", head_sha, _BASE).returncode:
        return "", ("the head %s of %s is already on %s; nothing rebased or pushed" % (head_sha, pr, _BASE), 2)
    lease = common.rev(worktree, "refs/remotes/origin/%s" % branch)
    if not lease:
        return "", ("origin/%s does not resolve; no lease to pin" % branch, 2)
    if not common.synced(worktree, lease):
        return "", ("origin/%s has commits the worktree lacks; nothing pushed" % branch, 2)
    return lease, None


def _before_merge(run, before, head):
    """The checks between the pushed head's CI and the merge call: None to go, (message, code) to refuse."""
    pid, repo, pr, worktree, branch = run
    if ci_on_pr.declared(worktree) == "0" and before != head:
        found = subprocess.run([os.path.join(SCRIPTS, "detect-test-command.sh"), "--tier", "all"],
                               cwd=worktree, capture_output=True, text=True)
        full = found.stdout.strip()
        if found.returncode or not full:
            return ("no full test command for the rebased tree (%s); not merged" % (
                "detect-test-command.sh exited %d" % found.returncode if found.returncode
                else "detect-test-command.sh printed nothing"), 2)
        if common.gate(pid, "sh", "-c", full, keep=True, cwd=worktree):
            return "the full test command (%s) is red on the rebased tree; not merged" % full, 1
    own = re.match(r"tdd/(\d+)-", branch)
    if own:
        paths = glob.glob(run_dir.ledger(worktree, own.group(1)))
    else:
        changed = common.git(worktree, "diff", "--name-only", _BASE + "...HEAD", "--", ".tdd/issue-*.md")
        if changed.returncode:
            return ("git diff --name-only %s...HEAD failed (exit %d): %s; not merged" % (
                _BASE, changed.returncode, changed.stderr.strip()), 2)
        paths = changed.stdout.split()
    return _closes_refusal(repo, pr, paths)


def _closes_refusal(repo, pr, ledgers):
    """None when the PR body closes every ledger's issue, (message, code) to refuse."""
    for path in ledgers:
        number = re.match(r"issue-(\d+)\.md", os.path.basename(path))
        if not number:
            continue
        try:
            shown = gh_json_page("pr-body.json", "repos/%s/pulls/%s" % (repo, common.number(pr)),
                                 "pr", "view", pr, "--json", "body")
        except NoAnswer:
            return "could not read the PR body of %s; not merged" % pr, 2
        body = json.loads(shown).get("body")
        if body is None:
            return "could not read the PR body of %s; not merged" % pr, 2
        if not re.search(r"Closes #%s\b" % number.group(1), body):
            return "the PR body of %s lacks the line 'Closes #%s'; not merged" % (pr, number.group(1)), 2
    return None


def _await_ci(pid, pr, worktree, head):
    """Wait for the pushed head's CI: None when it is green, (code, outcome) to stop."""
    lookup = []

    def wait():
        run = common.start(common.Script("merge-lock.sh", cwd=worktree, capture=True), "gate", "--keep", "--pid", pid,
                           "--", os.path.join(SCRIPTS, "wait-ci.sh"), pr, "540", "", head)
        sys.stdout.write(run.stdout or "")
        sys.stderr.write(run.stderr or "")
        lookup[:] = [ci_on_pr.WORKFLOW_LOOKUP_REFUSAL in (run.stderr or "")]
        return run.returncode

    code = merge_common.ci_wait(wait)
    if code and lookup[0]:
        common.say("wait-ci.sh could not find the pull_request workflow; %s" % _CLEAR_BY_HAND)
        return code, LEAVE
    if code:
        return code, RELEASE
    return None


def _only_graded_unmerged(worktree):
    unmerged = common.git(worktree, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
    return bool(unmerged) and all(os.path.basename(path) == "GRADED" for path in unmerged)


def _rebase(pid, worktree):
    code = common.rebase(pid, worktree, ("rebase", _BASE))
    if code and _only_graded_unmerged(worktree):
        common.git(worktree, "rebase", "--abort")
        code = common.gate(pid, os.path.join(SCRIPTS, "rebase-onto-default.sh"), "--graded-only", keep=True,
                           cwd=worktree)
    return code


def _to_merge(run):
    """Fetch, rebase, push, wait for CI and check before the merge: (head, None) to merge, ("", (code, outcome)) to
    stop."""
    pid, _, pr, worktree, branch = run
    fetch = common.network_gate(pid, "git", "-C", worktree, "fetch", "origin")
    if fetch.returncode:
        # A gate killed at the bound never released the lock its failure releases: main does.
        return "", (fetch.returncode, RELEASE if isinstance(fetch, TimedOut) else LEAVE)
    lease, refusal = _before_rebase(run)
    if refusal:
        return "", _refused(*refusal)
    before = common.rev(worktree, "HEAD")
    code = _rebase(pid, worktree)
    if code:
        common.say(_RERUN_TAKES_OVER)
        return "", (code, LEAVE)
    push = common.network_gate(pid, "git", "-C", worktree, "push", "--force-with-lease=%s:%s" % (branch, lease),
                               "origin", "HEAD:refs/heads/%s" % branch, keep=True)
    if push.returncode:
        common.say("the leased push was killed at the bound; %s" % _CLEAR_BY_HAND
                   if isinstance(push, TimedOut) else _RERUN_TAKES_OVER)
        return "", (push.returncode, LEAVE)
    head = common.rev(worktree, "HEAD")
    if not head:
        return "", _refused("the pushed head does not resolve")
    stop = _await_ci(pid, pr, worktree, head)
    if stop:
        return "", stop
    refusal = _before_merge(run, before, head)
    if refusal:
        return "", _refused(*refusal)
    return head, None


def _locked(run, message, tag, window):
    """Everything after the lock is taken: returns (exit code, RELEASE | LEAVE), never releasing itself.

    main releases the lock exactly once when the outcome is RELEASE. LEAVE means the lock needs
    nothing more from main, for one of two reasons:

    Kept on purpose, held for the next merge or the operator to recover:
      - the rebase stops (a conflict, a dirty "would be overwritten" stop, a phantom stop past the
        retry bound): exits git's code, nothing pushed;
      - the push under the pinned lease is refused: exits git's code.

    Already settled by the callee:
      - the first fetch: a gate without --keep releases the lock itself on failure;
      - the wait-ci gate, kept: main releases on its failure except a workflow lookup refusal, which keeps the lock;
      - cleanup.cleanup: releases the lock after the tag, branch delete and worktree removal.

    An exception escaping before the merge call is exit 2, named in entry.refusal's form: RELEASE, or LEAVE when
    a rebase is stopped mid-way in the worktree, kept as a rebase stop keeps it;
    after the call, cleanup.cleanup releases from a copy of the scripts, so no blanket release is safe there.
    """
    pid, repo, pr, worktree, branch = run
    try:
        head, stop = _to_merge(run)
    except Exception as error:
        sys.stderr.write(entry.refusal(main, error))
        if common.rebasing(worktree):
            common.say("a rebase is stopped in %s; %s" % (worktree, _CLEAR_BY_HAND))
            return 2, LEAVE
        return 2, RELEASE
    if stop:
        return stop
    return _merge_and_settle(run, head, message, tag, window)


def _merge_and_settle(run, head, message, tag, window):
    """Merge the pushed head and clean up once it reads merged: returns (exit code, RELEASE | LEAVE), as _locked."""
    pid, repo, pr, worktree, branch = run
    # The merge call keeps the lock even when it errors: an errored call may have landed, and the
    # settle window below re-reads the PR while still holding it, so a landed merge reaches cleanup.cleanup
    # with the lock its release expects, and no other merge takes the lock mid-window. A call killed at VERI_GH_TIMEOUT
    # is one that exited non-zero: it may have landed too.
    def merge(*cmd):
        code = common.network_gate(pid, *cmd, keep=True, limit="VERI_GH_TIMEOUT").returncode
        gh_call_log.note(cmd, code)
        return code

    count = common.git(worktree, "rev-list", "--count", "%s..%s" % (_BASE, head)).stdout.strip()
    method = "merge" if (entry.whole_number(count) or 0) > 100 else "rebase"
    code = merge_common.merge(merge, pr, repo, common.number(pr), head, method=method)
    answers = merge_common.settle(lambda: common.pull(repo, pr), window, wait_first=bool(code))
    pull = answers[-1] if merge_common.merged(answers[-1]) else None
    answered = any(read is not None for read in answers)
    if pull is None and not answered:
        call = "exited %d" % code if code else "succeeded"
        return _refused(
            "the merge call %s and the state of %s could not be read; nothing tagged or cleaned up" % (call, pr))
    if pull is None and code:
        return _refused(
            "%s did not read merged after the merge call exited %d; nothing tagged or cleaned up" % (pr, code), code)
    if pull is None:
        return _refused("%s is not reported merged; no tag, branch delete or worktree removal" % pr, 1)
    return cleanup.cleanup(pid, cleanup.MergedPull(pull, pr, message, tag, worktree, branch)), LEAVE


def _tag_and_positionals(argv):
    """(tag or None, [pr, worktree, branch, message], None) from argv, or (None, None, code) refusing it."""
    tag = None
    if len(argv) == 6 and argv[0] == "--tag":
        tag, argv = argv[1], argv[2:]
    if len(argv) != 4:
        print(USAGE, file=sys.stderr)
        return None, None, 2
    if tag is not None and not version_tag.VERSION.fullmatch(tag):
        common.say("--tag takes a vN.M, not %r; nothing done" % tag)
        return None, None, 2
    if tag is not None and argv[3] == "-":
        common.say("a named tag needs a message, not -; nothing done")
        return None, None, 2
    return tag, argv, None


def main(argv):
    if argv[:1] == ["--local-green"]:
        return green.local_green(argv[1:])
    skip, argv, refused = green.skip_suite(argv)
    if refused is not None:
        return refused
    tag, positionals, refused = _tag_and_positionals(argv)
    if refused is not None:
        return refused
    pr, worktree, branch, message = positionals
    if pinned_scripts.cloud_root():
        worktree = os.path.realpath(worktree)
        pinned_scripts.trust(os.environ, [worktree])
    issue = run_dir.branch_issue(branch)
    by_issue = issue is not None and pr == "issue#" + issue  # branch_issue is digits only: no second digit check
    if by_issue and not offline.outage(worktree):
        pr = run_gh("api", head_pulls_path(branch), "-q", FIRST_PULL_URL).stdout.strip()
        if not pr:
            print("no pull request has the head %s; stack-recover.sh opens it" % branch, file=sys.stderr)
            return 2
    url = re.fullmatch(r"https://github\.com/[^/]+/[^/]+/pull/\d+", pr)
    if not url and not (by_issue and offline.outage(worktree)):
        print(USAGE, file=sys.stderr)
        return 2
    request = _Request(pr, worktree, branch, message, skip, tag)
    clone = common.main_clone(worktree)
    if clone is None:
        return _merge(request)
    context = event.context(tunables.with_values(VERI_ISSUE=issue)) if issue else None
    return event.stage("merge", lambda: _merge(request),
                       event.RunPlace(clone, context, True))


def _settle_window_of_valid_tunables():
    """(window, None) when the tunables a merge reads are usable, else (None, refusal message)."""
    driver = tunables.get("VERI_GH_DRIVER")
    if driver not in ("auto", "rest", "graphql"):
        return None, "VERI_GH_DRIVER is '%s': expected auto, rest or graphql" % driver
    window, refusal = merge_common.settle_window()
    if refusal:
        return None, refusal
    # Read as github.wait_seconds reads them when the call is bounded: set but empty is refused, not the default.
    for name in (common.NETWORK, "VERI_GH_TIMEOUT"):
        limit = tunables.get(name)
        if entry.whole_number(limit, 1) is None:
            return None, "%s is '%s': expected a whole number of seconds of at least 1" % (name, limit)
    return window, None


def _offline_join(run, skip):
    """The offline join's exit code, or None when this merge is not an offline join."""
    if not offline.outage(run.worktree):
        return None
    try:
        stack = offline.offline_stack(run.worktree)
    except stack_branch.Refused as refused:
        common.say("%s; nothing joined" % refused)
        return 2
    if not stack:
        return None
    return offline.join_offline(run, stack, skip)


def _ended_before_the_lock(run, skip, tag):
    """The exit code of a merge refused or joined offline before the lock, or None to carry on."""
    if tag:
        found = common.network_git(run.worktree, "ls-remote", "origin", "refs/tags/%s" % tag)
        if found.returncode:
            common.say("git ls-remote origin refs/tags/%s failed (exit %d); nothing done" % (tag, found.returncode))
            return 2
        if found.stdout.strip():
            common.say("the tag %s already exists on origin; nothing done" % tag)
            return 2
    code = _offline_join(run, skip)
    if code is not None:
        return code
    if skip:
        common.say("--skip-suite skips only the offline join's gate, and this join is not offline (no "
                   ".tdd/github-outage, or the run's recorded base names no stack); nothing done")
        return 2
    return None


def _merge(request):
    pr, worktree, branch, message, skip, tag = request
    window, refusal = _settle_window_of_valid_tunables()
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    repo = common.repo(pr)
    pid = str(os.getpid())
    run = _Run(pid, repo, pr, worktree, branch)
    code = _ended_before_the_lock(run, skip, tag)
    if code is not None:
        return code
    stack, refusal = joining.stack_base(repo, pr, worktree, branch)
    if refusal:
        common.say(refusal[0])
        return refusal[1]
    if stack:
        return joining.join(run, stack, window)
    code = common.take_lock(pid, pr, worktree)
    if code:
        return code
    code, outcome = _locked(run, message, tag, window)
    if outcome is RELEASE:
        common.release(pid)
    return code


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])

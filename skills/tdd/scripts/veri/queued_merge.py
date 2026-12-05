"""queued-merge.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import ci_on_pr
import entry
import event
import git
import merge_common
import paths
import queued_merge_common as common
import queued_merge_join as joining
import queued_merge_offline as offline
import run_dir
import run_records
import stack_branch
import tunables
from github import NoAnswer, TimedOut, gh_json_page, run_gh

USAGE = ("usage: queued-merge.sh [--skip-suite <model-id> <reason>] <pr-url|issue#<n>> <worktree> <branch> "
         "<tag-message|->\n"
         "       queued-merge.sh --local-green")
SKIPPER = re.compile(r"opus|fable", re.IGNORECASE)
FETCH_ATTEMPTS = 5
SCRIPTS = paths.resolved_scripts_of(__file__)
VERSION_TAG = re.compile(r"v[0-9]+\.[0-9]+")

RELEASE, LEAVE = "release", "leave"

RELEASE_FILES = ("merge-lock.sh", "lib/shim-python.sh", "lib/venv-python.sh", "veri/merge_lock.py",
                 "veri/tunables.py", "veri/entry.py", "veri/pycache_prefix.py")


def _merged(repo, pr):
    """GitHub's pull record when it answers merged: true; None when it answers anything else."""
    pull = common.pull(repo, pr)
    return pull if pull and pull.get("merged") is True else None


def _closed(repo, pr):
    pull = common.pull(repo, pr)
    return bool(pull) and pull.get("state") == "closed" and pull.get("merged") is False


def _merge_commit(worktree, pull, pr):
    """The merge commit GitHub reports for <pr>, fetched into <worktree>; "" when either step fails."""
    sha = pull.get("merge_commit_sha") or ""
    if not isinstance(sha, str) or not sha:
        common.say("GitHub reports no merge commit for %s" % pr)
        return ""
    for attempt in range(FETCH_ATTEMPTS):
        if attempt:
            time.sleep(float(tunables.get("VERI_FETCH_RETRY_SLEEP", unless_empty=True)))
        fetch = common.network_git(worktree, "fetch", "origin")
        if isinstance(fetch, TimedOut):
            break  # the retries wait for a merge commit not yet visible, not out a hung network
        if not fetch.returncode and not common.git(worktree, "cat-file", "-e", sha + "^{commit}").returncode:
            return sha
    if fetch.returncode:
        common.say("git fetch origin failed (exit %d): %s" % (fetch.returncode, fetch.stderr.strip()))
        return ""
    common.say("merge commit %s of %s is not in the clone after a fetch" % (sha, pr))
    return ""


def _tag(worktree, message, pull, pr):
    """Tag the PR's own merge commit, never a re-read origin/main: a concurrent merge may already sit on it."""
    target = _merge_commit(worktree, pull, pr)
    if not target:
        return False
    tags = [t for t in common.git(worktree, "tag", "--sort=-v:refname").stdout.split() if VERSION_TAG.fullmatch(t)]
    if not tags:
        common.say("no vN.M tag to bump from; no tag cut")
        return False
    major, minor = tags[0].removeprefix("v").split(".")
    name = "v%s.%d" % (major, int(minor) + 1)
    if common.git(worktree, "tag", "-a", name, "-m", message, target).returncode:
        common.say("git tag failed; tag %s not published" % name)
        return False
    try:
        oid = git.out("-C", worktree, "rev-parse", "--verify", "refs/tags/" + name)
    except git.GitFailed:
        oid = ""  # publishing goes on; only a later delete needs it, and refuses without it
    try:
        pushed = common.network_git(worktree, "push", "origin", name)
    except Exception as error:
        # Raised after the cut: the tag this run cut must not outlive it unnamed.
        common.say("publishing tag %s raised %s: %s; tag %s cut, may have been published, and %s" % (
            name, type(error).__name__, error, name, _untag(worktree, name, oid)))
        return False
    if pushed.returncode:
        failed = "git push failed (exit %d): %s;" % (pushed.returncode, (pushed.stderr or "").strip())
        published = "may have been published" if isinstance(pushed, TimedOut) else "not published"
        common.say("%s tag %s cut, %s, and %s" % (failed, name, published, _untag(worktree, name, oid)))
        return False
    return name


def _untag(worktree, name, oid):
    """Delete refs/tags/<name> only while it still points at <oid>, the object this run cut: what became of it, said.
    Never raises; with no <oid> read, nothing is deleted."""
    if not oid:
        return "tag %s left in the clone: its object could not be read" % name
    try:
        deleted = git.git("-C", worktree, "update-ref", "-d", "refs/tags/" + name, oid, capture_output=True, text=True)
    except Exception as error:
        return "tag %s left in the clone: git update-ref -d raised %s: %s" % (name, type(error).__name__, error)
    if deleted.returncode:
        return "tag %s left in the clone: git update-ref -d failed (exit %d): %s" % (
            name, deleted.returncode, deleted.stderr.strip())
    return "removed"


def _cleanup(pid, pr, pull, worktree, branch, message):
    """Tag, delete the branch, remove the worktree, release the lock: every step runs, each failure is named."""
    failed = []
    clone = os.path.dirname(
        common.git(worktree, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    spare = tempfile.mkdtemp(prefix="queued-merge-scripts-")
    scripts = os.path.join(spare, "scripts")
    for name in RELEASE_FILES:
        os.makedirs(os.path.dirname(os.path.join(scripts, name)), exist_ok=True)
        shutil.copy2(os.path.join(SCRIPTS, name), os.path.join(scripts, name))
    name = ""
    if message != "-":
        try:
            name = _tag(worktree, message, pull, pr)
        except Exception as error:
            common.say("cutting the tag raised %s: %s" % (type(error).__name__, error))
            name = ""
        if not name:
            failed.append("tag")
    if message == "-" or name:
        issue = re.match(r"tdd/(\d+)-", branch)
        if issue:
            event.mark(worktree, {"issue": issue.group(1)}, "merged",
                       ["pr=" + pr, "tag=" + name, "message=" + (message if name else "")])
    common.delete_branch(failed, worktree, branch, common.network_git)
    run_issue = run_dir.branch_issue(branch)
    if run_issue:
        records = common.network_git(worktree, "push", "origin", "--delete", run_records.ref(run_issue))
        if records.returncode and "remote ref does not exist" not in (records.stderr or ""):
            common.say("run records delete failed (exit %d): %s" % (records.returncode, (records.stderr or "").strip()))
            failed.append("run records delete")
    common.step(failed, "worktree remove", worktree, "worktree", "remove", worktree)
    common.step(failed, "local branch delete", clone, "branch", "-D", branch)
    if common.release(pid, scripts, clone):
        failed.append("release")
    shutil.rmtree(spare)
    current = common.git(clone, "branch", "--show-current").stdout.strip()
    if current not in ("", "main"):
        common.say("fast-forward of main to origin/main not done: the main clone is on %s" % current)
        failed.append("fast-forward")
    else:
        common.step(failed, "fast-forward of main to origin/main", clone, "pull", "--ff-only", ".", "origin/main",
                    label="fast-forward")
    if failed:
        common.say("merged, but cleanup failed: %s" % ", ".join(failed))
        return 2
    return 0


def _refused(message, code=2):
    """A refusal that frees the lock: main releases it once, after the message."""
    common.say(message)
    return code, RELEASE


def _before_rebase(repo, pr, worktree, branch):
    """The checks made before the rebase: (lease, None) to go, ("", (message, code)) to refuse. No lock logic."""
    if _merged(repo, pr) is not None:
        return "", ("%s is already merged; nothing rebased or pushed" % pr, 2)
    if _closed(repo, pr):
        return "", ("%s is closed and unmerged; nothing rebased or pushed" % pr, 2)
    pull = common.pull(repo, pr)
    head_sha = ((pull or {}).get("head") or {}).get("sha")
    if not isinstance(head_sha, str) or not head_sha:
        return "", ("could not read the head of %s from GitHub; nothing rebased or pushed" % pr, 2)
    if not common.git(worktree, "merge-base", "--is-ancestor", head_sha, "origin/main").returncode:
        return "", ("the head %s of %s is already on origin/main; nothing rebased or pushed" % (head_sha, pr), 2)
    lease = common.rev(worktree, "refs/remotes/origin/%s" % branch)
    if not lease:
        return "", ("origin/%s does not resolve; no lease to pin" % branch, 2)
    if not common.synced(worktree, lease):
        return "", ("origin/%s has commits the worktree lacks; nothing pushed" % branch, 2)
    return lease, None


def _before_merge(pid, repo, pr, worktree, branch, before, head):
    """The checks between the pushed head's CI and the merge call: None to go, (message, code) to refuse."""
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
        changed = common.git(worktree, "diff", "--name-only", "origin/main...HEAD", "--", ".tdd/issue-*.md")
        if changed.returncode:
            return ("git diff --name-only origin/main...HEAD failed (exit %d): %s; not merged" % (
                changed.returncode, changed.stderr.strip()), 2)
        paths = changed.stdout.split()
    for path in paths:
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


def _to_merge(pid, repo, pr, worktree, branch):
    """Fetch, rebase, push, wait for CI and check before the merge: (head, None) to merge, ("", (code, outcome)) to
    stop."""
    fetch = common.network_gate(pid, "git", "-C", worktree, "fetch", "origin")
    if fetch.returncode:
        # A gate killed at the bound never released the lock its failure releases: main does.
        return "", (fetch.returncode, RELEASE if isinstance(fetch, TimedOut) else LEAVE)
    lease, refusal = _before_rebase(repo, pr, worktree, branch)
    if refusal:
        return "", _refused(*refusal)
    before = common.rev(worktree, "HEAD")
    code = common.rebase(pid, worktree, ("rebase", "origin/main"))
    if code:
        return "", (code, LEAVE)
    push = common.network_gate(pid, "git", "-C", worktree, "push", "--force-with-lease=%s:%s" % (branch, lease),
                               "origin", "HEAD:refs/heads/%s" % branch, keep=True)
    if isinstance(push, TimedOut):
        common.say("the leased push was killed at the bound; lock kept, clear it with merge-lock.sh release --force")
    if push.returncode:
        return "", (push.returncode, LEAVE)
    head = common.rev(worktree, "HEAD")
    if not head:
        return "", _refused("the pushed head does not resolve")
    code = merge_common.ci_wait(lambda: common.gate(pid, os.path.join(SCRIPTS, "wait-ci.sh"), pr, "540", "", head,
                                                       cwd=worktree))
    if code:
        return "", (code, LEAVE)
    refusal = _before_merge(pid, repo, pr, worktree, branch, before, head)
    if refusal:
        return "", _refused(*refusal)
    return head, None


def _locked(pid, repo, pr, worktree, branch, message, window):
    """Everything after the lock is taken: returns (exit code, RELEASE | LEAVE), never releasing itself.

    main releases the lock exactly once when the outcome is RELEASE. LEAVE means the lock needs
    nothing more from main, for one of two reasons:

    Kept on purpose, held for the next merge or the operator to recover:
      - the rebase stops (a conflict, a dirty "would be overwritten" stop, a phantom stop past the
        retry bound): exits git's code, nothing pushed;
      - the push under the pinned lease is refused: exits git's code.

    Already settled by the callee:
      - the first fetch, the wait-ci gate: a gate without --keep releases the lock itself on failure;
      - _cleanup: releases the lock after the tag, branch delete and worktree removal.

    An exception escaping before the merge call is exit 2, named in entry.refusal's form: RELEASE, or LEAVE when
    a rebase is stopped mid-way in the worktree, kept as a rebase stop keeps it;
    after the call, _cleanup releases from a copy of the scripts, so no blanket release is safe there.
    """
    try:
        head, stop = _to_merge(pid, repo, pr, worktree, branch)
    except Exception as error:
        sys.stderr.write(entry.refusal(main, error))
        if common.rebasing(worktree):
            common.say("a rebase is stopped in %s; lock kept, clear it with merge-lock.sh release --force" % worktree)
            return 2, LEAVE
        return 2, RELEASE
    if stop:
        return stop
    # The merge call keeps the lock even when it errors: an errored call may have landed, and the
    # settle window below re-reads the PR while still holding it, so a landed merge reaches _cleanup
    # with the lock its release expects, and no other merge takes the lock mid-window. A call killed at VERI_GH_TIMEOUT
    # is one that exited non-zero: it may have landed too.
    def merge(*cmd):
        return common.network_gate(pid, *cmd, keep=True, limit="VERI_GH_TIMEOUT").returncode

    code = merge_common.merge(merge, pr, repo, common.number(pr), head)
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
    return _cleanup(pid, pr, pull, worktree, branch, message), LEAVE


def _skip_suite(argv):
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


def _local_green(argv):
    """--local-green (PRD 033.2b, OL20), run in the target repository's clone during an outage: under the merge lock,
    the all-tier command on the local stack's tip in a worktree added there and removed after; green removes
    `.tdd/stack-local-red` (0), red keeps it (1). 2 outside an outage, with no stack named or on no answer; 3 when no
    `.tdd/stack-local-red` exists, nothing locked or run."""
    if argv:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        clone = run_dir.main_tree_from_files()
    except OSError as error:
        common.say("the main working tree cannot be read (%s); nothing run" % error)
        return 2
    if not os.path.exists(os.path.join(clone, ".tdd", "github-outage")):
        common.say("--local-green runs only during a GitHub outage (.tdd/github-outage exists); online, CI's answer "
                   "on the stack lifts a freeze; nothing run")
        return 2
    try:
        stack = stack_branch.named(clone, remote=False)
    except stack_branch.Refused as refused:
        common.say("%s; nothing run" % refused)
        return 2
    if not stack:
        common.say("the repository's CLAUDE.md names no stack branch, so there is no local stack to run; nothing run")
        return 2
    red = os.path.join(clone, ".tdd", "stack-local-red")
    if not os.path.exists(red):
        common.say("%s does not exist, so the local %s is not frozen; nothing run" % (red, stack))
        return 3
    pid = str(os.getpid())
    code = common.script("merge-lock.sh", "take", "--pid", pid)
    if code:
        common.say("taking the merge lock failed (exit %d)" % code)
        return code
    try:
        code = _green_tip(clone, stack, red, pid)
    finally:
        released = common.release(pid)
    return 2 if released else code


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
    try:
        code = _green_run(worktree, stack, tip, red)
    finally:
        # An error or Ctrl-C mid-suite still removes the worktree this run added, and only it.
        removed = common.git(clone, "worktree", "remove", "--force", worktree)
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


def main(argv):
    if argv[:1] == ["--local-green"]:
        return _local_green(argv[1:])
    skip, argv, refused = _skip_suite(argv)
    if refused is not None:
        return refused
    if len(argv) != 4:
        print(USAGE, file=sys.stderr)
        return 2
    pr, worktree, branch, message = argv
    issue = run_dir.branch_issue(branch)
    by_issue = issue is not None and pr == "issue#" + issue  # branch_issue is digits only: no second digit check
    if by_issue and not offline.outage(worktree):
        pr = run_gh("api", "repos/{owner}/{repo}/pulls?head={owner}:%s" % branch, "-q",
                    ".[0].html_url // empty").stdout.strip()
        if not pr:
            print("no pull request has the head %s; stack-recover.sh opens it" % branch, file=sys.stderr)
            return 2
    url = re.fullmatch(r"https://github\.com/[^/]+/[^/]+/pull/\d+", pr)
    if not url and not (by_issue and offline.outage(worktree)):
        print(USAGE, file=sys.stderr)
        return 2
    clone = common.main_clone(worktree)
    if clone is None:
        return _merge(pr, worktree, branch, message, skip)
    return event.stage("merge", lambda: _merge(pr, worktree, branch, message, skip), clone,
                       event.context(tunables.with_values(VERI_ISSUE=issue)) if issue else None,
                       journal_only_on_main=True)


def _merge(pr, worktree, branch, message, skip=None):
    driver = tunables.get("VERI_GH_DRIVER")
    if driver not in ("auto", "rest", "graphql"):
        print("VERI_GH_DRIVER is '%s': expected auto, rest or graphql" % driver, file=sys.stderr)
        return 2
    window, refusal = merge_common.settle_window()
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    # Read as github.wait_seconds reads them when the call is bounded: set but empty is refused, not the default.
    for name in (common.NETWORK, "VERI_GH_TIMEOUT"):
        limit = tunables.get(name)
        if entry.whole_number(limit, 1) is None:
            print("%s is '%s': expected a whole number of seconds of at least 1" % (name, limit), file=sys.stderr)
            return 2
    repo = common.repo(pr)
    pid = str(os.getpid())
    if offline.outage(worktree):
        try:
            stack = offline.offline_stack(worktree)
        except stack_branch.Refused as refused:
            common.say("%s; nothing joined" % refused)
            return 2
        if stack:
            return offline.join_offline(pid, pr, worktree, branch, stack, skip)
    if skip:
        common.say("--skip-suite skips only the offline join's gate, and this join is not offline (no "
                   ".tdd/github-outage, or the run's recorded base names no stack); nothing done")
        return 2
    stack, refusal = joining.stack_base(repo, pr, worktree, branch)
    if refusal:
        common.say(refusal[0])
        return refusal[1]
    if stack:
        return joining.join(pid, repo, pr, worktree, branch, stack, window)
    code = common.script("merge-lock.sh", "take", "--pid", pid)
    if code:
        common.say("taking the merge lock failed (exit %d)" % code)
        return code
    code, outcome = _locked(pid, repo, pr, worktree, branch, message, window)
    if outcome is RELEASE:
        common.release(pid)
    return code


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])

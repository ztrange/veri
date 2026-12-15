"""queued-merge.sh's tag cut and cleanup after the online merge: the version tag on the merge commit, the branch, run
records and worktree removal, and the lock release from a copy of the scripts."""
import os
import re
import shutil
import tempfile
import time

import event
import git
import github
import owed_ops
import queued_merge_common as common
import run_dir
import run_records
import tunables
from github import TimedOut

FETCH_ATTEMPTS = 5
VERSION_TAG = re.compile(r"v[0-9]+\.[0-9]+")

RELEASE_FILES = ("merge-lock.sh", "lib/shim-python.sh", "lib/venv-python.sh", "veri/merge_lock.py",
                 "veri/tunables.py", "veri/entry.py", "veri/pycache_prefix.py")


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


def _delete_run_records(worktree, run_issue, failed):
    """Delete origin's run records for <run_issue>, the cloud branch too; a refused delete is named or owed."""
    records = common.network_git(worktree, "push", "origin", "--delete", run_records.ref(run_issue))
    if records.returncode and "remote ref does not exist" not in (records.stderr or ""):
        if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
            owed_ops._record(int(run_issue), "delete " + run_records.ref(run_issue))
        else:
            common.say("run records delete failed (exit %d): %s" % (
                records.returncode, (records.stderr or "").strip()))
            failed.append("run records delete")
    owed = "refs/heads/veri-runs/%s" % run_issue
    refused = common.network_git(worktree, "push", "origin", "--delete", owed).returncode
    if refused and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        github.gh_comment_post(
            run_issue, github.published("veri-owed: delete refs/heads/veri-runs/%s" % run_issue))
        github.gh_issue_add_label(run_issue, "veri-owed")


def cleanup(pid, pr, pull, worktree, branch, message):
    """Tag, delete the branch, remove the worktree, release the lock: every step runs, each failure is named."""
    failed = []
    clone = os.path.dirname(
        common.git(worktree, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    spare = tempfile.mkdtemp(prefix="queued-merge-scripts-")
    scripts = os.path.join(spare, "scripts")
    for name in RELEASE_FILES:
        os.makedirs(os.path.dirname(os.path.join(scripts, name)), exist_ok=True)
        shutil.copy2(os.path.join(common.SCRIPTS, name), os.path.join(scripts, name))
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
            event.record_merged(worktree, issue.group(1), pr, name, message if name else "")
    common.delete_branch(failed, worktree, branch, common.network_git)
    run_issue = run_dir.branch_issue(branch)
    if run_issue:
        _delete_run_records(worktree, run_issue, failed)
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

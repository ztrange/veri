"""queued-merge.sh's tag cut and cleanup after the online merge: the version tag on the merge commit, the branch, run
records and worktree removal, and the lock release from a copy of the scripts."""
import os
import re
import shutil
import tempfile
import time
from dataclasses import dataclass

import event
import git
import owed_ops
import queued_merge_common as common
import run_dir
import stack_tag
import tunables
import version_tag
from github import TimedOut

FETCH_ATTEMPTS = 5

RELEASE_FILES = ("merge-lock.sh", "lib/shim-python.sh", "lib/venv-python.sh", "veri/merge_lock.py",
                 "veri/tunables.py", "veri/entry.py", "veri/pycache_prefix.py",
                 "veri/run_dir.py")


@dataclass(frozen=True)
class MergedPull:
    pull: dict
    pr: str
    message: str
    assigned: str
    worktree: str
    branch: str


def _merge_commit(merged):
    """The merge commit GitHub reports for the merged PR, fetched into its worktree; "" when either step fails."""
    worktree, pull, pr = merged.worktree, merged.pull, merged.pr
    sha = pull.get("merge_commit_sha") or ""
    if not isinstance(sha, str) or not sha:
        common.say("GitHub reports no merge commit for %s" % pr)
        return ""
    for attempt in range(FETCH_ATTEMPTS):
        if attempt:
            time.sleep(float(tunables.get("VERI_FETCH_RETRY_SLEEP", unless_empty=True)))
        fetch = common.network_git(worktree, "fetch", owed_ops.REMOTE)
        if isinstance(fetch, TimedOut):
            break  # the retries wait for a merge commit not yet visible, not out a hung network
        if not fetch.returncode and not common.git(worktree, "cat-file", "-e", sha + "^{commit}").returncode:
            return sha
    if fetch.returncode:
        common.say("git fetch origin failed (exit %d): %s" % (fetch.returncode, fetch.stderr.strip()))
        return ""
    common.say("merge commit %s of %s is not in the clone after a fetch" % (sha, pr))
    return ""


def _tag(failed, merged):
    """Tag the PR's own merge commit, never a re-read origin/main: a concurrent merge may already sit on it."""
    worktree = merged.worktree
    target = _merge_commit(merged)
    if not target:
        return False
    common.network_git(worktree, "fetch", "--tags", owed_ops.REMOTE)
    tags = common.git(worktree, "tag", "--sort=-v:refname").stdout.split()
    tags += stack_tag.undrained_tags(common.repo(merged.pr)) + owed_ops.kept_tags(worktree)
    name = merged.assigned or version_tag.next_tag(sorted(tags, reverse=True, key=version_tag.version_key))
    if name is None:
        common.say("no vN.M tag to bump from; no tag cut")
        return False
    if common.git(worktree, "tag", "-a", name, "-m", merged.message, target).returncode:
        common.say("git tag failed; tag %s not published" % name)
        return False
    try:
        oid = git.out("-C", worktree, "rev-parse", "--verify", "refs/tags/" + name)
    except git.GitFailed:
        oid = ""  # publishing goes on; only a later delete needs it, and refuses without it
    return _push_tag(failed, worktree, name, oid)


def _push_tag(failed, worktree, name, oid):
    """Push the tag just cut: <name>, or False when publishing raised; a refused push names "tag" in <failed>."""
    try:
        pushed = common.network_git(worktree, "push", owed_ops.REMOTE, name)
    except Exception as error:
        # Raised after the cut: the tag this run cut must not outlive it unnamed.
        common.say("publishing tag %s raised %s: %s; tag %s cut, may have been published, and %s" % (
            name, type(error).__name__, error, name, _untag(worktree, name, oid)))
        return False
    if pushed.returncode:
        refusal = "git push failed (exit %d): %s;" % (pushed.returncode, (pushed.stderr or "").strip())
        published = "may have been published" if isinstance(pushed, TimedOut) else "not published"
        common.say("%s tag %s cut, %s, and %s" % (refusal, name, published, _untag(worktree, name, oid)))
        failed.append("tag")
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


def _tag_and_record(failed, merged):
    """Cut the tag unless the merge's message is "-", and record the `merged` event of a run branch."""
    name = ""
    if merged.message != "-":
        try:
            name = _tag(failed, merged)
        except Exception as error:
            common.say("cutting the tag raised %s: %s" % (type(error).__name__, error))
            name = ""
        if not name:
            failed.append("tag")
    issue = re.match(r"tdd/(\d+)-", merged.branch)
    if issue:
        event.record_merged(merged.worktree, issue.group(1), merged.pr,
                            event.Release(name or "", merged.message if name else ""))


def _fast_forward(failed, clone):
    """Fast-forward the main clone to origin/main, unless it is on another branch."""
    current = common.git(clone, "branch", "--show-current").stdout.strip()
    if current not in ("", "main"):
        common.say("fast-forward of main to origin/main not done: the main clone is on %s" % current)
        failed.append("fast-forward")
    else:
        event.preload_metrics()
        common.step(failed, common.Step("fast-forward of main to origin/main", clone, label="fast-forward"),
                    "pull", "--ff-only", ".", "origin/main")


def remove_worktree_and_branch(failed, worktree, clone, branch):
    common.step(failed, common.Step("worktree remove", worktree), "worktree", "remove", worktree)
    if clone:
        common.step(failed, common.Step("local branch delete", clone), "branch", "-D", branch)
    else:
        failed.append("local branch delete")


def cleanup(pid, merged):
    """Tag, delete the branch, remove the worktree, release the lock: every step runs, each failure is named."""
    worktree, branch = merged.worktree, merged.branch
    failed = []
    clone = run_dir.main_tree(worktree, missing=None)
    spare = tempfile.mkdtemp(prefix="queued-merge-scripts-")
    scripts = os.path.join(spare, "scripts")
    for name in RELEASE_FILES:
        os.makedirs(os.path.dirname(os.path.join(scripts, name)), exist_ok=True)
        shutil.copy2(os.path.join(common.SCRIPTS, name), os.path.join(scripts, name))
    _tag_and_record(failed, merged)
    common.delete_branch(failed, worktree, branch, common.network_git)
    common.delete_run_records(failed, worktree, branch, common.network_git)
    remove_worktree_and_branch(failed, worktree, clone, branch)
    if common.release(pid, scripts, clone):
        failed.append("release")
    shutil.rmtree(spare)
    if clone:
        _fast_forward(failed, clone)
    else:
        failed.append("fast-forward")
    if failed:
        common.say("merged, but cleanup failed: %s" % ", ".join(failed))
        return 2
    return 0

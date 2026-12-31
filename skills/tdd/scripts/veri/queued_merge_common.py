"""The git and process helpers queued_merge's jobs share."""
import collections
import json
import os
import subprocess
import sys

import event
import github
import merge_lock
import owed_ops
import paths
import run_dir
import run_records
from github import TimedOut, bounded_group, gh_api

REFRESH_RETRIES = 10
SCRIPTS = paths.resolved_scripts_of(__file__)
NETWORK = "VERI_GIT_NETWORK_TIMEOUT"
rebasing = merge_lock.rebasing


Script = collections.namedtuple("Script", "name scripts cwd capture", defaults=(SCRIPTS, None, False))


def start(call, *args):
    try:
        return subprocess.run([os.path.join(call.scripts, call.name), *args], cwd=call.cwd,
                              capture_output=call.capture, text=True)
    except OSError:
        return subprocess.CompletedProcess(call.name, 2, "", "")


def script(name, *args, scripts=SCRIPTS, cwd=None):
    return start(Script(name, scripts, cwd), *args).returncode


def gate(pid, *cmd, keep=False, cwd=None):
    return script("merge-lock.sh", "gate", *(["--keep"] if keep else []), "--pid", pid, "--", *cmd, cwd=cwd)


def bounded(argv, limit, **kwargs):
    """<argv> under github.bounded_group, killed with its whole process group after <limit>'s seconds: a call that
    timed out answers 2, its line naming the call and the limit on the stream the caller captures, else on ours."""
    try:
        run = bounded_group(argv, limit_name=limit, **kwargs)
    except OSError as error:
        return subprocess.CompletedProcess(argv, 2, "", str(error))
    if isinstance(run, TimedOut):
        run.returncode = 2
    return run


def network_gate(pid, *cmd, keep=False, limit=NETWORK):
    """gate for a network call, bounded by <limit> (VERI_GIT_NETWORK_TIMEOUT unless named): the CompletedProcess, a
    TimedOut when killed."""
    return bounded(
        [os.path.join(SCRIPTS, "merge-lock.sh"), "gate", *(["--keep"] if keep else []), "--pid", pid, "--", *cmd],
        limit)


def _gate_output(pid, *cmd):
    run = start(Script("merge-lock.sh", capture=True), "gate", "--keep", "--pid", pid, "--", *cmd)
    sys.stdout.write(run.stdout or "")
    sys.stderr.write(run.stderr or "")
    return run.returncode, (run.stdout or "") + (run.stderr or "")


def rebase(pid, worktree, git_args):
    code, output = _gate_output(pid, "git", "-C", worktree, *git_args)
    for _ in range(REFRESH_RETRIES):
        if (not code or "would be overwritten by merge" not in output
                or git(worktree, "status", "--porcelain").stdout.strip()):
            break
        gate(pid, "git", "-C", worktree, "update-index", "--really-refresh", keep=True)
        event.mark_at(event.RunPlace(worktree, {}), "rebase-refresh-retry")
        code, output = _gate_output(pid, "git", "-C", worktree, "rebase", "--continue")
    return code


def git(worktree, *args):
    return subprocess.run(["git", "-C", worktree, *args], capture_output=True, text=True)


def network_git(worktree, *args):
    """git for a network call, bounded by VERI_GIT_NETWORK_TIMEOUT: a call killed at the bound answers 2."""
    return bounded(["git", "-C", worktree, *args], NETWORK, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def repo(pr):
    return pr.removeprefix("https://github.com/").rsplit("/pull/", 1)[0]


def number(pr):
    return pr.rsplit("/pull/", 1)[-1]


def say(message):
    print("queued-merge: %s" % message, file=sys.stderr)


def lock_said(code, doing):
    """A merge-lock.sh call's exit <code>, a failure said on stderr as <doing> the lock."""
    if code:
        say("%s the merge lock failed (exit %d)" % (doing, code))
    return code


def take_lock(pid, pr, worktree):
    """merge-lock.sh take for <pr>'s merge: its exit code, a failure said on stderr."""
    return lock_said(script("merge-lock.sh", "take", "--pid", pid, "--pr", pr, "--worktree", worktree), "taking")


def release(pid, scripts=SCRIPTS, cwd=None):
    return lock_said(script("merge-lock.sh", "release", "--pid", pid, scripts=scripts, cwd=cwd), "releasing")


def rev(worktree, ref):
    run = git(worktree, "rev-parse", "--verify", ref)
    return run.stdout.strip() if run.returncode == 0 else ""


def synced(worktree, lease):
    if not git(worktree, "merge-base", "--is-ancestor", lease, "HEAD").returncode:
        return True
    return (not git(worktree, "merge-base", "--is-ancestor", "HEAD", lease).returncode
            and not git(worktree, "status", "--porcelain").stdout.strip()
            and not git(worktree, "merge", "--ff-only", lease).returncode)


def pull(repo, pr):
    """GitHub's pull record for <pr> as a dict; None when it cannot be read."""
    run = gh_api("repos/%s/pulls/%s" % (repo, number(pr)))
    try:
        pull = json.loads(run.stdout) if run.returncode == 0 else None
    except ValueError:
        return None
    return pull if isinstance(pull, dict) else None


Step = collections.namedtuple("Step", "what cwd label runner", defaults=(None, git))


def step(failed, call, *args):
    run = call.runner(call.cwd, *args)
    if run.returncode:
        say("%s failed (exit %d): %s" % (call.what, run.returncode, run.stderr.strip()))
        failed.append(call.label or call.what)


def delete_branch(failed, worktree, branch, runner):
    """Delete origin's <branch> under a lease pinned to the head this run pushed, so a commit pushed to it since is
    never deleted unseen. A refused or unanswered delete is read again: origin listing no such branch (GitHub may have
    deleted a merged PR's branch already) counts as deleted; listing it, or no answer, appends 'branch delete'."""
    run = runner(worktree, "push", "origin", "--delete", branch,
                 "--force-with-lease=%s:%s" % (branch, rev(worktree, "HEAD")))
    if not run.returncode:
        return
    listed = runner(worktree, "ls-remote", "--heads", "origin", "refs/heads/" + branch)
    if not listed.returncode and not (listed.stdout or "").strip():
        return
    issue = run_dir.branch_issue(branch)
    if issue and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        try:
            if not owed_ops.record(int(issue), "delete refs/heads/" + branch):
                return
        except github.NoAnswer as error:
            say("branch delete failed (exit %d) and could not be recorded owed on #%s: GitHub gave no answer: %s"
                % (run.returncode, issue, (error.detail or str(error.answer) or "").strip()))
            failed.append("branch delete")
            return
    say("branch delete failed (exit %d): %s" % (run.returncode, (run.stderr or "").strip()))
    failed.append("branch delete")


def delete_run_records(failed, worktree, branch, runner):
    """Delete origin's refs/veri/runs/<n> for the run behind <branch>, if any, and its branch veri-runs/<n>. A ref
    origin does not hold counts as deleted; a refused delete is recorded owed in a cloud session and returned in the
    owed list, else appends 'run records delete'."""
    run_issue = run_dir.branch_issue(branch)
    if not run_issue:
        return []
    return (_delete_records_ref(failed, worktree, run_issue, runner)
            + _delete_records_branch(failed, worktree, run_issue, runner))


def _delete_records_ref(failed, worktree, run_issue, runner):
    """delete_run_records' delete of refs/veri/runs/<run_issue>: the owed list."""
    owed = []
    records = runner(worktree, "push", "origin", "--delete", run_records.ref(run_issue))
    if not records.returncode or "remote ref does not exist" in (records.stderr or ""):
        pass
    elif os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        operation = "delete " + run_records.ref(run_issue)
        try:
            if owed_ops.record(int(run_issue), operation):
                say("run records delete failed (exit %d): %s" % (records.returncode, (records.stderr or "").strip()))
                failed.append("run records delete")
            else:
                owed.append(operation)
        except github.NoAnswer as error:
            say("run records delete failed (exit %d) and could not be recorded owed on #%s: GitHub gave no answer: %s"
                % (records.returncode, run_issue, (error.detail or str(error.answer) or "").strip()))
            failed.append("run records delete")
    else:
        say("run records delete failed (exit %d): %s" % (records.returncode, (records.stderr or "").strip()))
        failed.append("run records delete")
    return owed


def _delete_records_branch(failed, worktree, run_issue, runner):
    """delete_run_records' delete of the branch veri-runs/<run_issue>: the owed list."""
    owed = []
    cloud = run_records.delete_branch(run_issue, worktree, runner)
    if cloud and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        operation = "delete refs/heads/veri-runs/%s" % run_issue
        try:
            code = owed_ops.record(int(run_issue), operation)
        except github.NoAnswer as error:
            say("run records delete failed (%s) and could not be recorded owed on #%s: GitHub gave no answer: %s"
                % (cloud, run_issue, (error.detail or str(error.answer) or "").strip()))
            failed.append("run records delete")
            return owed
        if code:
            say("run records delete failed (%s) on #%s: owed-ops record exited %d (see its line above)"
                % (cloud, run_issue, code))
            failed.append("run records delete")
        else:
            owed.append(operation)
    return owed


def main_clone(worktree):
    """The main working tree <worktree> belongs to, read from its `.git` as git reads it, with no process: the merge's
    stage is run there, never in the worktree the merge removes, and its lines reach only the issue's journal, never
    the main clone's `.tdd/events.jsonl` (event.stage's journal_only_on_main). None when <worktree> has no `.git`, or
    git's files name no main working tree or cannot be read."""
    if not os.path.exists(os.path.join(worktree, ".git")):
        return None
    try:
        main = run_dir.main_tree_from_files(worktree)
        return main if os.path.isdir(os.path.join(worktree, ".git")) else os.path.realpath(main)
    except (OSError, UnicodeDecodeError):
        return None

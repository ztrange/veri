"""push-branch.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import errno
import os
import re
import shutil
import subprocess
import sys

import entry
import event
import github_outage
import paths
import pointer_comment
import run_dir
import run_records
import tunables

SCRIPTS = paths.scripts_of(__file__)
USAGE = "usage: push-branch.sh [--rebased-from=<sha>]"
REBASED = re.compile(r"--rebased-from=([0-9a-f]{7,40})")
REJECTIONS = ("non-fast-forward", "fetch first", "stale info")


def run(args, **kwargs):
    path = shutil.which(args[0]) or args[0]
    try:
        return subprocess.run([path, *args[1:]], **kwargs)
    except OSError as error:
        # hazard: a shell runs an executable with no #! line as a script; exec refuses it with ENOEXEC.
        if error.errno != errno.ENOEXEC:
            raise
        return subprocess.run(["sh", path, *args[1:]], **kwargs)


def record(*fields):
    if event.mark_at(event.RunPlace("", event.context(tunables.environment())), fields[0], fields[1:]) != 0:
        return 2
    return 0


def mirror(what, update):
    """Run <update>, a mirror of the run that a landed push refreshes; any exception it raises is one stderr line
    naming <what>, never push-branch.sh's exit code: the branch is already on the remote."""
    try:
        update()
    except Exception as error:
        print(f"push-branch.sh: {what} not updated: {type(error).__name__}: {' '.join(str(error).split())}",
              file=sys.stderr)


def output(args):
    return run(args, stdout=subprocess.PIPE, text=True).stdout.rstrip("\n")


def current_branch():
    return output(["git", "rev-parse", "--abbrev-ref", "HEAD"])


def lease(pre):
    """The lease for pushing a branch rebased from <pre>, its pre-rebase HEAD: `<branch>:` when there is no
    refs/remotes/origin/<branch> (the push lands only where the branch is absent), `<branch>:<tracking sha>` when that
    sha is in <pre>'s history (all the remote held when last seen is in the rewrite; a push since is refused as stale
    info). Otherwise the tracking sha is a commit only a fetch brought in, another writer's, which the push would
    clobber: no push, a recorded push-rejected and the exit code of that refusal, 1 (2 on a failed event write)."""
    branch = current_branch()
    tracking = output(["git", "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}^{{commit}}"])
    if not tracking:
        return f"--force-with-lease={branch}:"
    if run(["git", "merge-base", "--is-ancestor", tracking, pre]).returncode == 0:
        return f"--force-with-lease={branch}:{tracking}"
    print(f"push refused: origin/{branch} at {tracking} is not in the pre-rebase history {pre}; "
          "another writer moved the branch", file=sys.stderr)
    return record("push-rejected", f"remote_sha={tracking}",
                  f"error=origin/{branch} not in the pre-rebase history {pre}") or 1


def failed(attempts):
    print(f"push-branch.sh: push failed after {attempts} attempts; the branch is not on the remote",
          file=sys.stderr)


def tunable(name, default):
    value = tunables.read(name) or default
    if entry.whole_number(value, 0) is None:
        print(f"push-branch.sh: {name} must be a non-negative integer, got '{value}'",
              file=sys.stderr)
        return None
    return value


def main(argv):
    if argv and (len(argv) != 1 or not REBASED.fullmatch(argv[0])):
        print("push-branch.sh: the only argument is --rebased-from=<sha>, "
              f"got '{' '.join(argv)}'", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    landed = []
    code = event.stage("push", lambda: push(argv, landed))
    if landed:
        # After the stage ends, so the snapshot refs/veri/runs/<n> carries the push's stage closed, never unended.
        mirror("refs/veri/runs/<n>", run_records.after_push)
        mirror("the pointer comment", pointer_comment.after_push)
    return code


def push(argv, landed):
    """The push itself, its exit code; `landed` gains True when the branch reached the remote."""
    if github_outage.git_operations_down(run_dir.main_tree_from_files()):
        return record("push-deferred")
    retries = tunable("VERI_PUSH_RETRIES", "3")
    if retries is None:
        return 2
    backoff = tunable("VERI_PUSH_BACKOFF", "2")
    if backoff is None:
        return 2
    lease_file = run_dir.run_file("", run_dir.REBASE_LEASE)
    leased_push = os.path.isfile(lease_file)
    pre = REBASED.fullmatch(argv[0]).group(1) if argv else None
    if leased_push:
        pre = open(lease_file).read().strip()
    if pre is not None:
        leased = lease(pre)
        if not isinstance(leased, str):
            return leased
        argv = [leased]
    attempt = 0
    retries = int(retries)
    while attempt <= retries:
        attempt += 1
        pushed = run(["git", "push", *argv, "--set-upstream", "origin", "HEAD"],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if pushed.returncode == 0:
            if leased_push:
                os.remove(lease_file)
            landed.append(True)
            return 0
        out = pushed.stdout.rstrip("\n")
        if "[rejected]" in out and any(reason in out for reason in REJECTIONS):
            branch = current_branch()
            listed = output(["git", "ls-remote", "origin", f"refs/heads/{branch}"])
            remote_sha = "\n".join(line.split("\t")[0] for line in listed.split("\n")) if listed else ""
            print(f"push rejected (non-fast-forward): origin/{branch} is at {remote_sha}",
                  file=sys.stderr)
            return record("push-rejected", f"remote_sha={remote_sha}", f"error={out}") or 1
        if attempt <= retries:
            run(["sleep", backoff])
            backoff = str(int(backoff) * 2)
    failed(attempt)
    return record("push-failed", f"error={out}", f"attempts={attempt}")


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])

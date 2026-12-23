"""The helpers run-conductor's stages share: the run's pid and pin paths, its worktree check and git in a clone."""
import os
import subprocess

import event
import pinned_scripts
import run_dir
from issue_thread import run_worktree


def pid_file_path(issue):
    return run_dir.run_file(run_worktree(issue), "conductor.pid")


def record_path(issue):
    return run_dir.issue_file(event.toplevel(), issue, "-skill-commit")


def released_path(issue):
    return run_dir.issue_file(event.toplevel(), issue, "-released")


def is_registered_worktree(issue):
    run_wt = run_worktree(issue)
    env = dict(os.environ)
    if pinned_scripts.cloud_root():
        pinned_scripts.trust(env, [run_wt])
    top = git(run_wt, "rev-parse", "--show-toplevel",
              env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return top.returncode == 0 and top.stdout.rstrip("\n") == os.path.realpath(run_wt)


def git(base, *args, **kwargs):
    return subprocess.run(git_argv(base, *args), **kwargs)


def git_argv(base, *args):
    return ["git", "-C", base] + list(args)

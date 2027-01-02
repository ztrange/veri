"""Scratch repositories and the fixtures the test_issue_worktree_*_process.py files share."""
import subprocess

import pytest


@pytest.fixture(autouse=True)
def case_works_in_its_scratch_tree(tmp_path, monkeypatch):
    """issue_worktree.py runs git with no cwd; from the case's own tmp_path the git guard sees every call."""
    monkeypatch.chdir(tmp_path)


def scratch_git(repo, *args):
    """Real git in <repo> under a fixed identity; its stdout, stripped."""
    done = subprocess.run(["git", "-C", str(repo), "-c", "user.name=veri", "-c", "user.email=veri@example.test", *args],
                          capture_output=True, text=True)
    return done.stdout.strip()


def scratch_repo(path):
    path.mkdir(parents=True)
    scratch_git(path, "init", "-q", "-b", "main")
    scratch_git(path, "commit", "-q", "--allow-empty", "-m", "initial")
    return path.resolve()


def scratch_wt_path(repo, n):
    return "%s/.tdd/wt/%s" % (repo.resolve(), n)


def scratch_registry(repo):
    return (scratch_git(repo, "worktree", "list", "--porcelain"),
            scratch_git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"))


def scratch_clone(tmp_path, name):
    upstream = scratch_repo(tmp_path / (name + "-upstream"))
    clone = tmp_path / (name + "-clone")
    subprocess.run(["git", "clone", "-q", str(upstream), str(clone)], capture_output=True)
    return upstream, clone

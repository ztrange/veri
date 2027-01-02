"""queued-merge.sh through the real /bin/sh shim: the metrics written after the merge."""
import json
import os
import shutil
import subprocess

import pytest

from queued_merge_process_support import FAKE_GH_WITH_BODY, SCRIPTS, plant
from repo_builder import git


@pytest.mark.tree_audit("copies the scripts directory, its tests left out, into a scratch skill clone")
@pytest.mark.process("queued-merge.sh of a scratch skill clone run as its /bin/sh shim against real git, a scratch bare remote and a linked run worktree, with gh planted on PATH")
def test_queued_merge_from_a_clone_whose_metrics_cannot_be_loaded_exits_0_cleaned_up_with_one_stderr_line_about_it_6449(
        tmp_path):
    remote, seed, clone = tmp_path / "remote.git", tmp_path / "seed", tmp_path / "clone"
    worktree = clone / ".tdd" / "wt" / "7"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True, cwd=tmp_path)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True, cwd=tmp_path)
    shutil.copytree(SCRIPTS, seed / "skills" / "tdd" / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "tests"))
    metrics = seed / "skills" / "tdd" / "scripts" / "veri" / "metrics.py"
    metrics.write_text('raise ImportError("this metrics cannot be loaded")\n')
    (seed / ".gitignore").write_text(".tdd/\n__pycache__/\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "remote", "add", "origin", str(remote))
    git(seed, "push", "-q", "origin", "main")
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True, cwd=tmp_path)
    git(clone, "worktree", "add", "-q", "-b", "tdd/7-slug", str(worktree))
    git(worktree, "commit", "-q", "--allow-empty", "-m", "run work")
    git(worktree, "push", "-q", "origin", "tdd/7-slug")
    metrics.write_text('raise ImportError("this newer metrics cannot be loaded either")\n')
    git(seed, "commit", "-q", "-am", "main moved, changing metrics.py")
    git(seed, "push", "-q", "origin", "main")
    moved = git(seed, "rev-parse", "HEAD")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_WITH_BODY)
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "REAL_GIT": shutil.which("git"),
           "WORKTREE": str(worktree), "CALL_LOG": str(call_log), "PR_BODY": "Closes #7",
           "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
           "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test"}

    run = subprocess.run(["/bin/sh", str(clone / "skills" / "tdd" / "scripts" / "queued-merge.sh"),
                          "https://github.com/o/r/pull/7", str(worktree), "tdd/7-slug", "-"],
                         cwd=clone, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    about_metrics = [line.startswith("event: cannot write metrics file ")
                     for line in run.stderr.splitlines() if "metrics" in line]
    assert (run.returncode, about_metrics, worktree.exists(), git(clone, "branch", "--list", "tdd/7-slug"),
            git(remote, "branch", "--list", "tdd/7-slug"), git(clone, "rev-parse", "HEAD"),
            (clone / ".tdd" / "merge.lock").exists()) == (0, [True], False, "", "", moved, False), run.stderr


@pytest.mark.tree_audit("copies the scripts directory, its tests left out, into a scratch skill clone")
@pytest.mark.process("queued-merge.sh of a scratch skill clone run as its /bin/sh shim against real git, a scratch bare remote and a linked run worktree, with gh planted on PATH")
def test_queued_merge_whose_fast_forward_replaces_metrics_writes_the_metrics_file_with_the_code_it_started_with_6449(
        tmp_path):
    remote, seed, clone = tmp_path / "remote.git", tmp_path / "seed", tmp_path / "clone"
    worktree = clone / ".tdd" / "wt" / "7"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True, cwd=tmp_path)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True, cwd=tmp_path)
    shutil.copytree(SCRIPTS, seed / "skills" / "tdd" / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "tests"))
    (seed / ".gitignore").write_text(".tdd/\n__pycache__/\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "remote", "add", "origin", str(remote))
    git(seed, "push", "-q", "origin", "main")
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True, cwd=tmp_path)
    git(clone, "worktree", "add", "-q", "-b", "tdd/7-slug", str(worktree))
    git(worktree, "commit", "-q", "--allow-empty", "-m", "run work")
    git(worktree, "push", "-q", "origin", "tdd/7-slug")
    newer = seed / "skills" / "tdd" / "scripts" / "veri"
    (newer / "metrics.py").write_text(
        "from metrics_fold import Journal as Journal\n\n\n"
        "def publish(target, issue, path, ledger, run):\n"
        "    open(target, 'w').write('{}')\n")
    with open(newer / "metrics_fold.py", "a") as fold:
        fold.write("\n\ndef fold(*args, **kwargs):\n    raise RuntimeError('the newer metrics_fold')\n")
    git(seed, "commit", "-q", "-am", "main moved, changing metrics.py and metrics_fold.py")
    git(seed, "push", "-q", "origin", "main")
    moved = git(seed, "rev-parse", "HEAD")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_WITH_BODY)
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "REAL_GIT": shutil.which("git"),
           "WORKTREE": str(worktree), "CALL_LOG": str(call_log), "PR_BODY": "Closes #7",
           "VERI_HOME": str(tmp_path / "home"),
           "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
           "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test"}

    run = subprocess.run(["/bin/sh", str(clone / "skills" / "tdd" / "scripts" / "queued-merge.sh"),
                          "https://github.com/o/r/pull/7", str(worktree), "tdd/7-slug", "-"],
                         cwd=clone, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    written = list((tmp_path / "home" / "runs").glob("*/7.metrics.json"))
    merge_stage = json.loads(written[0].read_text()).get("stages", {}).get("merge", {}) if written else {}
    about_metrics = [line for line in (run.stdout + run.stderr).splitlines() if "metrics" in line]
    assert (run.returncode, git(clone, "rev-parse", "HEAD"), about_metrics, merge_stage.get("ok")) == (
        0, moved, [], 1), run.stderr

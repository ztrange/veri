"""queued-merge.sh through the real /bin/sh shim, in a cloud root session whose run worktree another user owns."""
import os
import shutil
import subprocess

import pytest

from queued_merge_process_support import FAKE_GH_WITH_BODY, SCRIPTS, plant
from repo_builder import git

GIT_HOLDING_THE_WORKTREE_FOREIGN = """#!/bin/sh
case "$PWD/ $* " in
  "$WORKTREE/"*|*" -C $WORKTREE "*) export GIT_TEST_ASSUME_DIFFERENT_OWNER=1 ;;
esac
exec "$REAL_GIT" "$@"
"""


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git, a scratch bare remote and a linked run worktree git holds to be another user's, with gh planted on PATH and git behind a planted shim that execs it")
def test_queued_merge_in_a_cloud_root_session_merges_from_a_run_worktree_another_user_owns_with_no_safe_directory_set_6069(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    remote, clone = tmp_path / "remote.git", tmp_path / "repo"
    worktree = clone / ".tdd" / "wt" / "7"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
    git(clone, "checkout", "-q", "-b", "main")
    (clone / ".gitignore").write_text(".tdd/\n")
    git(clone, "add", ".gitignore")
    git(clone, "commit", "-q", "-m", "initial")
    git(clone, "push", "-q", "origin", "main")
    git(clone, "worktree", "add", "-q", "-b", "tdd/7-slug", str(worktree))
    git(worktree, "commit", "-q", "--allow-empty", "-m", "run work")
    git(worktree, "push", "-q", "origin", "tdd/7-slug")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_WITH_BODY)
    plant(bin_dir, "git", GIT_HOLDING_THE_WORKTREE_FOREIGN)
    for service in ("upload", "receive"):
        git(clone, "config", f"remote.origin.{service}pack", f"GIT_TEST_ASSUME_DIFFERENT_OWNER=0 git-{service}-pack")
    (tmp_path / "root").mkdir()
    (tmp_path / "root" / "sitecustomize.py").write_text("import os\nos.geteuid = lambda: 0\n")
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_CONFIG_")}
    env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", PYTHONPATH=str(tmp_path / "root"), CLAUDE_CODE_REMOTE="true",
               REAL_GIT=shutil.which("git"), WORKTREE=str(worktree), CALL_LOG=str(call_log), PR_BODY="Closes #7",
               VERI_MERGE_LOCK_POLL="0.05", VERI_POLL="0", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="veri", GIT_AUTHOR_EMAIL="veri@example.test",
               GIT_COMMITTER_NAME="veri", GIT_COMMITTER_EMAIL="veri@example.test")

    run = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(worktree),
                          "tdd/7-slug", "-"], cwd=clone, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)

    merge_calls = [c for c in call_log.read_text().splitlines() if "/merge" in c or c.startswith("gh pr merge")]
    assert (run.returncode, "dubious ownership" in run.stderr, len(merge_calls), worktree.exists()) == (
        0, False, 1, False), run.stderr


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git with a scratch global config file, a scratch bare remote and a linked run worktree git holds to be another user's, with gh planted on PATH and git behind a planted shim that execs it")
def test_queued_merge_in_a_cloud_root_session_writes_no_safe_directory_to_the_global_or_the_repository_git_config_6069(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    remote, clone = tmp_path / "remote.git", tmp_path / "repo"
    worktree = clone / ".tdd" / "wt" / "7"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
    git(clone, "checkout", "-q", "-b", "main")
    (clone / ".gitignore").write_text(".tdd/\n")
    git(clone, "add", ".gitignore")
    git(clone, "commit", "-q", "-m", "initial")
    git(clone, "push", "-q", "origin", "main")
    git(clone, "worktree", "add", "-q", "-b", "tdd/7-slug", str(worktree))
    git(worktree, "commit", "-q", "--allow-empty", "-m", "run work")
    git(worktree, "push", "-q", "origin", "tdd/7-slug")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_WITH_BODY)
    plant(bin_dir, "git", GIT_HOLDING_THE_WORKTREE_FOREIGN)
    for service in ("upload", "receive"):
        git(clone, "config", f"remote.origin.{service}pack", f"GIT_TEST_ASSUME_DIFFERENT_OWNER=0 git-{service}-pack")
    (tmp_path / "root").mkdir()
    (tmp_path / "root" / "sitecustomize.py").write_text("import os\nos.geteuid = lambda: 0\n")
    call_log, global_config = tmp_path / "calls.log", tmp_path / "gitconfig"
    call_log.write_text("")
    global_config.write_text("")
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_CONFIG_")}
    env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", PYTHONPATH=str(tmp_path / "root"), CLAUDE_CODE_REMOTE="true",
               REAL_GIT=shutil.which("git"), WORKTREE=str(worktree), CALL_LOG=str(call_log), PR_BODY="Closes #7",
               VERI_MERGE_LOCK_POLL="0.05", VERI_POLL="0", HOME=str(tmp_path), GIT_CONFIG_GLOBAL=str(global_config),
               GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="veri", GIT_AUTHOR_EMAIL="veri@example.test",
               GIT_COMMITTER_NAME="veri", GIT_COMMITTER_EMAIL="veri@example.test")

    run = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(worktree),
                          "tdd/7-slug", "-"], cwd=clone, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)

    written = [key for config in (global_config, clone / ".git" / "config")
               for key in git(clone, "config", "--file", str(config), "--list", "--name-only").split()
               if key == "safe.directory"]
    assert (run.returncode, written) == (0, []), run.stderr


GIT_HOLDING_THE_WORKTREE_FOREIGN_HOWEVER_IT_IS_SPELLED = """#!/bin/sh
dir=$PWD
if [ "$1" = -C ]; then dir=$2; fi
case "$(cd "$dir" 2>/dev/null && pwd -P)/" in
  "$WORKTREE/"*) export GIT_TEST_ASSUME_DIFFERENT_OWNER=1 ;;
esac
exec "$REAL_GIT" "$@"
"""


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git, a scratch bare remote and a linked run worktree git holds to be another user's, named by a relative path with a trailing slash, with gh planted on PATH and git behind a planted shim that execs it")
def test_queued_merge_in_a_cloud_root_session_given_a_relative_trailing_slash_worktree_path_meets_no_dubious_ownership_refusal_6069(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    remote, clone = tmp_path / "remote.git", tmp_path / "repo"
    worktree = clone / ".tdd" / "wt" / "7"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
    git(clone, "checkout", "-q", "-b", "main")
    (clone / ".gitignore").write_text(".tdd/\n")
    git(clone, "add", ".gitignore")
    git(clone, "commit", "-q", "-m", "initial")
    git(clone, "push", "-q", "origin", "main")
    git(clone, "worktree", "add", "-q", "-b", "tdd/7-slug", str(worktree))
    git(worktree, "commit", "-q", "--allow-empty", "-m", "run work")
    git(worktree, "push", "-q", "origin", "tdd/7-slug")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_WITH_BODY)
    plant(bin_dir, "git", GIT_HOLDING_THE_WORKTREE_FOREIGN_HOWEVER_IT_IS_SPELLED)
    for service in ("upload", "receive"):
        git(clone, "config", f"remote.origin.{service}pack", f"GIT_TEST_ASSUME_DIFFERENT_OWNER=0 git-{service}-pack")
    (tmp_path / "root").mkdir()
    (tmp_path / "root" / "sitecustomize.py").write_text("import os\nos.geteuid = lambda: 0\n")
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_CONFIG_")}
    env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", PYTHONPATH=str(tmp_path / "root"), CLAUDE_CODE_REMOTE="true",
               REAL_GIT=shutil.which("git"), WORKTREE=str(worktree.resolve()), CALL_LOG=str(call_log),
               PR_BODY="Closes #7", VERI_MERGE_LOCK_POLL="0.05", VERI_POLL="0", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="veri", GIT_AUTHOR_EMAIL="veri@example.test",
               GIT_COMMITTER_NAME="veri", GIT_COMMITTER_EMAIL="veri@example.test")

    run = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7",
                          ".tdd/wt/7/", "tdd/7-slug", "-"], cwd=clone, env=env, stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, timeout=60)

    merge_calls = [c for c in call_log.read_text().splitlines() if "/merge" in c or c.startswith("gh pr merge")]
    assert (run.returncode, "dubious ownership" in run.stderr, len(merge_calls), worktree.exists()) == (
        0, False, 1, False), run.stderr

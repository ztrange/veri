"""queued-merge.sh through the real /bin/sh shim: the push under the pinned lease."""
import os
import shutil
import subprocess

import pytest

from queued_merge_process_support import FAKE_GH_GREEN, SCRIPTS, plant

FAKE_GIT_PUSH_REFUSED = """#!/bin/sh
echo "git $*" >> "$CALL_LOG"
case " $* " in
  *" push --force-with-lease=feature:1111111 "*) echo "! [rejected] feature -> feature (stale info)" >&2; exit 1 ;;
esac
case "$*" in
  *"rev-parse --verify refs/remotes/origin/"*) echo 1111111; exit 0 ;;
  *"rev-parse --verify HEAD"*) echo abc1234abc1234abc1234abc1234abc1234abcde; exit 0 ;;
  *"diff --name-only origin/main...HEAD"*) exit 0 ;;
  *"merge-base --is-ancestor"*"origin/main"*) exit 1 ;;
  *"merge-base --is-ancestor"*|*"cat-file -e"*) exit 0 ;;
esac
for word in "$@"; do
  case "$word" in
    push|rebase|fetch|pull|worktree) exit 0 ;;
  esac
done
exec "$REAL_GIT" "$@"
"""


@pytest.mark.process("queued-merge.sh and merge-lock.sh run as /bin/sh shims in a scratch repository, with gh and git planted on PATH")
def test_queued_merge_whose_push_under_the_pinned_lease_is_refused_exits_1_and_keeps_the_merge_lock_held_2372(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    real_git = shutil.which("git")
    for args in (["init", "-q", "-b", "main"],
                 ["-c", "user.name=veri", "-c", "user.email=veri@example.test", "commit", "-q", "--allow-empty", "-m", "initial"]):
        subprocess.run([real_git, "-C", str(repo), *args], check=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_GREEN)
    plant(bin_dir, "git", FAKE_GIT_PUSH_REFUSED)
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "REAL_GIT": real_git, "CALL_LOG": str(call_log),
           "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0"}
    run = dict(cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    stopped = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(repo), "feature", "-"],
                             timeout=30, **run)
    taken = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(os.getpid())],
                           timeout=10, **run)
    second = "held" if (taken.returncode, taken.stderr.startswith("stale lock: ")) == (2, True) else taken.returncode

    pushes = [c.split()[:-1] for c in call_log.read_text().splitlines() if " push " in c]
    assert (stopped.returncode, second, pushes) == (
        1, "held", [["git", "-C", str(repo), "push", "--force-with-lease=feature:1111111", "origin"]])


FAKE_GH_HEAD_OF_WORKTREE = """#!/bin/sh
case "$*" in "api -i "*/pulls*|"api -i "*check-runs*|"api -i "*/status) printf 'HTTP/2.0 200 OK\\r\\nContent-Type: application/json\\r\\n\\r\\n'; shift 2; set -- api "$@" ;; esac
marker="$(dirname "$0")/.merge-landed"
for a in "$@"; do
  case "$a" in merge|*/merge) : > "$marker" ;; esac
done
head=$("$REAL_GIT" -C "$WORKTREE" rev-parse HEAD)
case "$*" in
  *"check-runs?page=1"*|*"check-runs?per_page=100&page=1"*) echo '{"check_runs": [{"name": "CI", "status": "completed", "conclusion": "failure"}]}' ;;
  *check-runs*) echo '{"check_runs": []}' ;;
  *"/status"*) echo '{"statuses": []}' ;;
  *"/pulls/"*) if [ -e "$marker" ]; then echo "{\\"merged\\": false, \\"mergeable\\": true, \\"draft\\": false, \\"head\\": {\\"sha\\": \\"$head\\"}}"; else echo "{\\"state\\": \\"open\\", \\"merged\\": false, \\"mergeable\\": true, \\"draft\\": false, \\"head\\": {\\"sha\\": \\"$head\\"}}"; fi ;;
  *) echo '[]' ;;
esac
exit 0
"""


FAKE_GIT_MOVING_REMOTE = """#!/bin/sh
case "$*" in
  *"merge-base --is-ancestor"*"origin/main"*) exit 1 ;;
  *" rebase "*)
    "$REAL_GIT" "$@" || exit $?
    if [ -n "$MOVE_REMOTE" ]; then
      "$REAL_GIT" -C "$MOVE_REMOTE" -c user.name=veri -c user.email=veri@example.test commit -q --allow-empty -m raced || exit 1
      "$REAL_GIT" -C "$MOVE_REMOTE" push -q origin HEAD:refs/heads/feature || exit 1
    fi
    exit 0 ;;
esac
exec "$REAL_GIT" "$@"
"""


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git, a scratch bare remote and a detached-HEAD worktree, with gh planted on PATH")
def test_queued_merge_lease_push_from_a_detached_head_updates_the_remote_branch_but_a_remote_moved_past_the_lease_is_still_refused_3459(tmp_path):
    real_git = shutil.which("git")
    ident = ["-c", "user.name=veri", "-c", "user.email=veri@example.test"]

    def git(repo, *args):
        done = subprocess.run([real_git, "-C", str(repo), *ident, *args], check=True, capture_output=True, text=True, cwd=tmp_path)
        return done.stdout.strip()

    remote = tmp_path / "remote.git"
    subprocess.run([real_git, "init", "-q", "--bare", "-b", "main", str(remote)], check=True, cwd=tmp_path)
    seed = tmp_path / "seed"
    subprocess.run([real_git, "clone", "-q", str(remote), str(seed)], check=True, capture_output=True, cwd=tmp_path)
    git(seed, "checkout", "-q", "-b", "main")
    git(seed, "commit", "-q", "--allow-empty", "-m", "initial")
    git(seed, "push", "-q", "origin", "main")
    git(seed, "checkout", "-q", "-b", "feature")
    (seed / "f.txt").write_text("feature\n")
    git(seed, "add", "f.txt")
    git(seed, "commit", "-q", "-m", "feature work")
    git(seed, "push", "-q", "origin", "feature")
    worktree = tmp_path / "wt"
    subprocess.run([real_git, "clone", "-q", "-b", "feature", str(remote), str(worktree)], check=True, capture_output=True, cwd=tmp_path)
    mover = tmp_path / "mover"
    subprocess.run([real_git, "clone", "-q", "-b", "feature", str(remote), str(mover)], check=True, capture_output=True, cwd=tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_HEAD_OF_WORKTREE)
    plant(bin_dir, "git", FAKE_GIT_MOVING_REMOTE)

    def queued_merge(move):
        git(seed, "checkout", "-q", "main")
        git(seed, "commit", "-q", "--allow-empty", "-m", "main moved")
        git(seed, "push", "-q", "origin", "main")
        git(worktree, "fetch", "-q", "origin")
        git(worktree, "checkout", "-q", "--detach", "origin/feature")
        env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "REAL_GIT": real_git,
               "MOVE_REMOTE": str(mover) if move else "", "WORKTREE": str(worktree), "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0",
               "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
               "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test"}
        return subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(worktree), "feature", "-"],
                              cwd=worktree, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, timeout=30)

    queued_merge(move=False)
    pushed = git(remote, "rev-parse", "refs/heads/feature") == git(worktree, "rev-parse", "HEAD")

    git(mover, "fetch", "-q", "origin")
    git(mover, "reset", "-q", "--hard", "origin/feature")
    before = git(remote, "rev-parse", "refs/heads/feature")
    refused = queued_merge(move=True)
    raced = git(remote, "rev-parse", "refs/heads/feature")

    assert (pushed, refused.returncode, raced == git(mover, "rev-parse", "HEAD"), raced != before) == (True, 1, True, True)

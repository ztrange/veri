"""queued-merge.sh through the real /bin/sh shim, in a checkout whose git folder is elsewhere."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from queued_merge_process_support import FAKE_GH_WITH_BODY, SCRIPTS, plant
from repo_builder import commit_all, git
from stub_script import write_stub
from test_run_dir_process import separate_git_dir, submodule


@pytest.mark.process("queued-merge.sh as a /bin/sh shim in a submodule or --separate-git-dir checkout made by real git, with gh planted on PATH")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_queued_merge_cleans_up_in_a_checkout_whose_git_folder_is_elsewhere_6698(tmp_path, make_checkout):
    tmp_path = tmp_path.resolve()
    checkout = make_checkout(tmp_path)
    exclude = Path(git(checkout, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text(".tdd/\n")
    worktree = checkout / ".tdd" / "wt" / "12"
    git(checkout, "worktree", "add", "-q", "-b", "tdd/12-slug", str(worktree))
    commit_all(worktree, "feature work", f__txt="feature\n")
    git(worktree, "push", "-q", "-u", "origin", "tdd/12-slug")
    upstream = commit_all(tmp_path / "source", "merged upstream", allow_empty=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    plant(bin_dir, "gh", FAKE_GH_WITH_BODY)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "REAL_GIT": shutil.which("git"),
           "WORKTREE": str(worktree), "CALL_LOG": str(tmp_path / "calls.log"), "PR_BODY": "Closes #12",
           "VERI_HOME": str(tmp_path / "home"), "CLAUDE_CODE_REMOTE": "",
           "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
           "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test"}

    run = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(worktree), "tdd/12-slug", "-"],
                         cwd=checkout, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)

    assert (run.returncode, worktree.exists(), git(checkout, "branch", "--list", "tdd/12-slug"),
            git(checkout, "rev-parse", "main") == upstream) == (0, False, "", True), run.stderr


JOIN_GH = """case "$*" in
  *actions/runs?branch=stack*) echo '{"total_count": 0, "workflow_runs": []}' ;;
  *pulls/7*)
    head="$(git --git-dir="$ORIGIN" rev-parse refs/heads/tdd/12-slug)"
    merged=false
    git --git-dir="$ORIGIN" merge-base --is-ancestor "$head" refs/heads/stack && merged=true
    printf '{"state": "open", "merged": %s, "base": {"ref": "stack", "repo": {"default_branch": "main"}}, "head": {"ref": "tdd/12-slug", "sha": "%s"}}\\n' "$merged" "$head" ;;
  *) exit 1 ;;
esac
"""


@pytest.mark.process("queued-merge.sh as a /bin/sh shim joining a stack from a submodule or --separate-git-dir checkout made by real git, with a stub gh on PATH")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_queued_merge_join_cleans_up_in_a_checkout_whose_git_folder_is_elsewhere_6698(tmp_path, make_checkout):
    tmp_path = tmp_path.resolve()
    checkout = make_checkout(tmp_path)
    source = tmp_path / "source"
    commit_all(source, "name the stack", **{"CLAUDE.md": "veri: stack branch: stack\nveri: fast tests: true\n"})
    git(source, "branch", "stack")
    git(checkout, "fetch", "-q", "origin")
    exclude = Path(git(checkout, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text(".tdd/\n")
    worktree = checkout / ".tdd" / "wt" / "12"
    git(checkout, "worktree", "add", "-q", "-b", "tdd/12-slug", str(worktree), "origin/stack")
    (worktree / ".tdd").mkdir()
    (worktree / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] a step\n")
    commit_all(worktree, "feature work", f__txt="feature\n")
    git(worktree, "push", "-q", "-u", "origin", "tdd/12-slug")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    write_stub(str(bin_dir / "gh"), JOIN_GH)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "ORIGIN": str(source / ".git"),
           "VERI_GH_DRIVER": "graphql", "VERI_HOME": str(tmp_path / "home"), "CLAUDE_CODE_REMOTE": "",
           "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
           "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test"}

    run = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(worktree),
                          "tdd/12-slug", "-"], cwd=checkout, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=30)

    assert (run.returncode, worktree.exists(), git(checkout, "branch", "--list", "tdd/12-slug")) == (
        0, False, ""), run.stderr

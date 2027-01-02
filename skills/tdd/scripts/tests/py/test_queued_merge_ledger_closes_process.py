"""queued-merge.sh through the real /bin/sh shim, on a non-tdd branch: Closes for the ledgers the PR adds."""
import os
import shutil
import subprocess

import pytest

from queued_merge_process_support import FAKE_GH_WITH_BODY, SCRIPTS, plant

FAKE_GIT_FAILING_LEDGER_DIFF = """#!/bin/sh
case "$*" in
  *"diff --name-only origin/main...HEAD"*) echo "fatal: bad revision 'origin/main...HEAD'" >&2; exit 128 ;;
esac
exec "$REAL_GIT" "$@"
"""


def queued_merge_on_a_non_tdd_branch(tmp_path, pr_body, failing_diff=False):
    """claude/x adds ledger .tdd/issue-200.md over a main that already holds .tdd/issue-100.md;
    returns the run and the merge PUTs gh saw."""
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
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-100.md").write_text("old ledger\n")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", "origin", "main")
    git(seed, "checkout", "-q", "-b", "claude/x")
    (seed / ".tdd" / "issue-200.md").write_text("new ledger\n")
    (seed / "docs").mkdir()
    (seed / "docs" / "issue-300.md").write_text("a doc, not a ledger\n")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "claude work")
    git(seed, "push", "-q", "origin", "claude/x")
    worktree = tmp_path / "wt"
    subprocess.run([real_git, "clone", "-q", "-b", "claude/x", str(remote), str(worktree)], check=True, capture_output=True, cwd=tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    graphql_refused = FAKE_GH_WITH_BODY.replace(
        '''  *"pr view"*) echo "{\\"body\\": \\"$PR_BODY\\"}" ;;''',
        '''  *"pr view"*) echo "HTTP 403: Resource not accessible (graphql)" >&2; exit 1 ;;''')
    assert graphql_refused != FAKE_GH_WITH_BODY
    plant(bin_dir, "gh", graphql_refused)
    if failing_diff:
        plant(bin_dir, "git", FAKE_GIT_FAILING_LEDGER_DIFF)
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "REAL_GIT": real_git, "WORKTREE": str(worktree),
           "CALL_LOG": str(call_log), "PR_BODY": pr_body, "VERI_MERGE_LOCK_POLL": "0.05", "VERI_POLL": "0",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
           "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test"}

    run = subprocess.run(["/bin/sh", str(SCRIPTS / "queued-merge.sh"), "https://github.com/o/r/pull/7", str(worktree), "claude/x", "-"],
                         cwd=worktree, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, timeout=30)

    put_merge = [c for c in call_log.read_text().splitlines() if c.startswith("gh api") and "-X PUT" in c and "/merge" in c]
    return run, put_merge


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git, a scratch bare remote and a non-tdd branch, with gh planted on PATH")
def test_queued_merge_on_a_non_tdd_branch_demands_closes_only_for_the_ledgers_the_pr_adds_not_those_already_on_main_3490(tmp_path):
    run, put_merge = queued_merge_on_a_non_tdd_branch(tmp_path, "Closes #200")

    assert ("lacks the line" in run.stderr, len(put_merge)) == (False, 1), run.stderr


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git, a scratch bare remote and a non-tdd branch, with gh planted on PATH")
def test_queued_merge_on_a_non_tdd_branch_whose_pr_body_lacks_closes_for_the_ledger_it_adds_exits_2_and_merges_nothing_3490(tmp_path):
    run, put_merge = queued_merge_on_a_non_tdd_branch(tmp_path, "Closes #999")

    assert (run.returncode, "lacks the line" in run.stderr, len(put_merge)) == (2, True, 0), run.stderr


@pytest.mark.process("queued-merge.sh runs as a /bin/sh shim against real git, a scratch bare remote and a non-tdd branch, with gh and git planted on PATH")
def test_queued_merge_on_a_non_tdd_branch_whose_ledger_diff_fails_exits_2_naming_the_diff_and_merges_nothing_3490(tmp_path):
    run, put_merge = queued_merge_on_a_non_tdd_branch(tmp_path, "Closes #999", failing_diff=True)

    assert (run.returncode, "git diff" in run.stderr, len(put_merge)) == (2, True, 0), run.stderr

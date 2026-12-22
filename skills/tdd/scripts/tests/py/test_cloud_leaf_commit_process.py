"""A cloud-root run's leaf user committing, for real, in the worktree issue-worktree.sh cut."""
import os
import pathlib
import shutil
import subprocess
import tempfile

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "issue-worktree.sh"


@pytest.fixture
def scratch():
    """A directory uid 1000 can reach, which pytest's mode-0700 basetemp is not."""
    path = pathlib.Path(tempfile.mkdtemp(dir="/tmp"))
    path.chmod(0o755)
    yield path
    shutil.rmtree(path)


@pytest.mark.process("real git, committing as uid 1000 in a worktree issue-worktree.sh cut as uid 0")
@pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown to uid 1000 and switch to it")
def test_uid_1000_commits_an_edit_in_the_worktree_a_cloud_root_session_cut_issue_6068(scratch):
    repo = scratch / "repo"
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(HOME=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], cwd=scratch, env=env, check=True)
    (repo / "file").write_text("base\n")
    for argv in (["add", "file"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(repo), *argv], cwd=repo, env=env, check=True)
    cut = subprocess.run([str(SCRIPT), "6068", "cloud"], cwd=repo, env={**env, "CLAUDE_CODE_REMOTE": "true"},
                         capture_output=True, text=True, umask=0o022)
    assert cut.returncode == 0, cut.stderr
    leaf_env = {**env, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"}

    commit = subprocess.run(["sh", "-c", "echo edit >> file && git commit -q -a -m edit"],
                            cwd=cut.stdout.strip(), env=leaf_env, user=1000, group=1000, extra_groups=[],
                            capture_output=True, text=True)

    assert commit.returncode == 0, commit.stderr

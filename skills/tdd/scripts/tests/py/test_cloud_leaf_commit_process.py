"""A cloud-root run's leaf user committing, for real, in the worktree issue-worktree.sh cut."""
import hashlib
import itertools
import os
import pathlib
import shutil
import subprocess
import tempfile

import pytest

from repo_builder import new_repo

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
    new_repo(repo)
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


@pytest.mark.process("real git, cutting a worktree and handing it back outside a cloud-root session")
def test_outside_a_cloud_root_session_a_cut_and_a_hand_back_change_no_owner_mode_or_git_setting_of_the_clone_issue_6068(
        scratch):
    repo = scratch / "repo"
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(HOME=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid",
               CLAUDE_CODE_REMOTE="false" if os.geteuid() == 0 else "true")
    new_repo(repo)
    (repo / "file").write_text("base\n")
    for argv in (["add", "file"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(repo), *argv], cwd=repo, env=env, check=True)

    def owners_and_modes(paths):
        return {str(path): (found.st_uid, found.st_gid, found.st_mode)
                for path in paths for found in [path.lstat()]}

    def settings():
        return subprocess.run(["git", "config", "--list", "--show-origin"], cwd=repo, env=env,
                              capture_output=True, text=True, check=True).stdout

    clone = [repo, *repo.rglob("*")]
    before = owners_and_modes(clone), settings()

    cut, handed_back = (subprocess.run([str(SCRIPT), "6068", "cloud"], cwd=repo, env=env,
                                       capture_output=True, text=True, umask=0o022) for _ in range(2))

    worktree = "%s/.tdd/wt/6068\n" % repo.resolve()
    assert (cut.returncode, cut.stdout, handed_back.returncode, handed_back.stdout) == (
        0, worktree, 0, worktree), cut.stderr + handed_back.stderr
    assert (owners_and_modes(clone), settings()) == before


def object_directory(content):
    return hashlib.sha1(b"blob %d\0%s" % (len(content), content.encode())).hexdigest()[:2]


@pytest.mark.process("real git, committing in turn as uid 1000 and uid 0 in a worktree issue-worktree.sh cut as uid 0")
@pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown to uid 1000 and switch to it")
def test_uid_1000_commits_again_after_root_commits_in_the_worktree_a_cloud_root_session_cut_issue_6068(scratch):
    repo = scratch / "repo"
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(HOME=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    new_repo(repo)
    (repo / "file").write_text("base\n")
    for argv in (["add", "file"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(repo), *argv], cwd=repo, env=env, check=True)
    cut = subprocess.run([str(SCRIPT), "6068", "cloud"], cwd=repo, env={**env, "CLAUDE_CODE_REMOTE": "true"},
                         capture_output=True, text=True, umask=0o022)
    assert cut.returncode == 0, cut.stderr
    leaf_env = {**env, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"}

    def commit(name, content, message, **user):
        return subprocess.run(
            ["sh", "-c", 'printf %s "$1" > "$2" && git add "$2" && git commit -q -m "$3"', "sh",
             content, name, message],
            cwd=cut.stdout.strip(), env=leaf_env, capture_output=True, text=True, umask=0o022, **user)

    leaf_user = {"user": 1000, "group": 1000, "extra_groups": []}
    first = commit("file", "edit\n", "first", **leaf_user)
    assert first.returncode == 0, first.stderr
    rooted = next(content for content in map("root {}\n".format, itertools.count())
                  if not (repo / ".git" / "objects" / object_directory(content)).exists())
    subprocess.run(["git", "checkout", "-q", "-b", "root/side"], cwd=cut.stdout.strip(), env=leaf_env,
                   umask=0o022, check=True)
    by_root = commit("root", rooted, "by root")
    assert by_root.returncode == 0, by_root.stderr
    sharing = next(content for content in map("again {}\n".format, itertools.count())
                   if object_directory(content) == object_directory(rooted))

    again = commit("again", sharing, "again", **leaf_user)

    assert again.returncode == 0, again.stderr


@pytest.mark.process("real git, committing as uid 1000 in an all-root worktree issue-worktree.sh handed back to uid 0")
@pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown to uid 1000 and switch to it")
def test_uid_1000_commits_an_edit_in_a_root_owned_worktree_a_cloud_root_session_was_handed_back_issue_6068(scratch):
    repo = scratch / "repo"
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(HOME=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    new_repo(repo)
    (repo / "file").write_text("base\n")
    for argv in (["add", "file"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(repo), *argv], cwd=repo, env=env, check=True)
    cut, handed_back = (subprocess.run([str(SCRIPT), "6068", "cloud"], cwd=repo,
                                       env={**env, "CLAUDE_CODE_REMOTE": remote},
                                       capture_output=True, text=True, umask=0o022) for remote in ("false", "true"))
    assert (cut.returncode, handed_back.returncode, handed_back.stdout) == (0, 0, cut.stdout), (
        cut.stderr + handed_back.stderr)
    leaf_env = {**env, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"}

    commit = subprocess.run(["sh", "-c", "echo edit >> file && git commit -q -a -m edit"],
                            cwd=handed_back.stdout.strip(), env=leaf_env, user=1000, group=1000, extra_groups=[],
                            capture_output=True, text=True)

    assert commit.returncode == 0, commit.stderr


@pytest.mark.process("real git, committing as uid 0 then uid 1000 in a worktree issue-worktree.sh cut as uid 0")
@pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown to uid 1000 and switch to it")
def test_uid_1000_commits_after_root_makes_the_first_commit_in_the_worktree_a_cloud_root_session_cut_issue_6068(
        scratch):
    repo = scratch / "repo"
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(HOME=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    new_repo(repo)
    (repo / "file").write_text("base\n")
    for argv in (["add", "file"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(repo), *argv], cwd=repo, env=env, check=True)
    cut = subprocess.run([str(SCRIPT), "6068", "cloud"], cwd=repo, env={**env, "CLAUDE_CODE_REMOTE": "true"},
                         capture_output=True, text=True, umask=0o022)
    assert cut.returncode == 0, cut.stderr
    leaf_env = {**env, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"}

    def commit(name, **user):
        return subprocess.run(
            ["sh", "-c", 'echo "$1" > "$1" && git add "$1" && git commit -q -m "$1"', "sh", name],
            cwd=cut.stdout.strip(), env=leaf_env, capture_output=True, text=True, umask=0o022, **user)

    by_root = commit("root")
    assert by_root.returncode == 0, by_root.stderr

    by_leaf = commit("leaf", user=1000, group=1000, extra_groups=[])

    assert by_leaf.returncode == 0, by_leaf.stderr


@pytest.mark.process("real git, rebasing as uid 0 then appending as uid 1000 in a worktree issue-worktree.sh cut as uid 0")
@pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown to uid 1000 and switch to it")
def test_uid_1000_appends_to_a_file_a_cloud_root_rebase_rewrote_in_the_worktree_issue_6140(scratch):
    origin, repo = scratch / "origin", scratch / "repo"
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(HOME=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

    def commit_at_origin(content):
        (origin / "file").write_text(content)
        for argv in (["add", "file"], ["commit", "-q", "-m", content]):
            subprocess.run(["git", "-C", str(origin), *argv], cwd=origin, env=env, check=True)

    new_repo(origin)
    commit_at_origin("base\n")
    subprocess.run(["git", "clone", "-q", str(origin), str(repo)], cwd=scratch, env=env, check=True)
    cut = subprocess.run([str(SCRIPT), "6140", "cloud"], cwd=repo, env={**env, "CLAUDE_CODE_REMOTE": "true"},
                         capture_output=True, text=True, umask=0o022)
    assert cut.returncode == 0, cut.stderr
    worktree = pathlib.Path(cut.stdout.strip())
    session_env = {**env, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"}
    leaf = {"cwd": worktree, "env": session_env, "user": 1000, "group": 1000, "extra_groups": [],
            "capture_output": True, "text": True}
    work = subprocess.run(["sh", "-c", "echo work > work && git add work && git commit -q -m work"], **leaf)
    assert work.returncode == 0, work.stderr
    commit_at_origin("moved\n")

    rebase = subprocess.run([str(SCRIPT.with_name("rebase-onto-default.sh"))], cwd=worktree,
                            env={**session_env, "CLAUDE_CODE_REMOTE": "true"},
                            capture_output=True, text=True, umask=0o022)
    assert (rebase.returncode, (worktree / "file").read_text()) == (0, "moved\n"), rebase.stderr

    append = subprocess.run(["sh", "-c", "echo leaf >> file"], **leaf)

    assert (append.returncode, (worktree / "file").read_text()) == (0, "moved\nleaf\n"), append.stderr

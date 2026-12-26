"""Cases for go-red-step.sh (#4443) that start a real process: the shim's usage, and the defining-file lookup in a git
repository."""
import importlib
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, new_repo


@pytest.mark.process("go-red-step.sh's /bin/sh shim exec'd on the interpreter with no argument")
def test_4443_the_shim_with_no_argument_prints_its_usage_and_exits_2(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "go-red-step.sh")], cwd=tmp_path, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)

    assert (ran.returncode, ran.stdout, ran.stderr) == (2, "", "usage: go-red-step.sh <n>\n")


@pytest.mark.process("git init, add and commit, for a worktree with an ignored folder")
def test_6333_a_copy_of_the_test_file_in_a_folder_git_ignores_is_not_a_defining_file(tmp_path):
    go_red_step = importlib.import_module("veri.go_red_step")
    body = "def test_a(): pass\n"
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "seed", **{"t__test_x.py": body, ".gitignore": "build\n"})
    (repo / "build" / "t").mkdir(parents=True)
    (repo / "build" / "t" / "test_x.py").write_text(body)

    assert go_red_step.defining_file(str(repo), "test_a") == "t/test_x.py"


@pytest.mark.process("git init, add and commit, for a worktree with an untracked test file")
def test_6333_an_untracked_test_file_that_git_does_not_ignore_is_a_defining_file(tmp_path):
    go_red_step = importlib.import_module("veri.go_red_step")
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "seed", **{".gitignore": "build\n"})
    (repo / "t").mkdir()
    (repo / "t" / "test_x.py").write_text("def test_a(): pass\n")

    assert go_red_step.defining_file(str(repo), "test_a") == "t/test_x.py"

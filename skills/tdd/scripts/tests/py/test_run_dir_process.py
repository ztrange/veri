"""veri/run_dir.py against the layouts real git writes."""
import importlib
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo


def submodule(tmp_path):
    source = new_repo(tmp_path / "source")
    commit_all(source, "a", allow_empty=True)
    superproject = new_repo(tmp_path / "super")
    git(superproject, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), "lib/sub")
    return superproject / "lib" / "sub"


def separate_git_dir(tmp_path):
    source = new_repo(tmp_path / "source")
    commit_all(source, "a", allow_empty=True)
    subprocess.run(["git", "clone", "-q", "--separate-git-dir", str(tmp_path / "sepgit"), str(source),
                    str(tmp_path / "sep")], cwd=tmp_path, check=True)
    return tmp_path / "sep"


@pytest.mark.process("git")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_main_tree_from_files_answers_the_checkout_in_the_layouts_git_makes_6670(tmp_path, make_checkout):
    run_dir = importlib.import_module("veri.run_dir")
    checkout = make_checkout(tmp_path)
    git(checkout, "worktree", "add", "-q", ".tdd/wt/12", "-b", "r")

    answers = [run_dir.main_tree_from_files(checkout), run_dir.main_tree_from_files(checkout / ".tdd" / "wt" / "12")]

    assert answers == [str(checkout)] * 2

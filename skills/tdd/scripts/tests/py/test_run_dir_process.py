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


@pytest.mark.process("git")
@pytest.mark.parametrize("make_checkout, linked",
                         [(submodule, None), (submodule, "super/lib/sub/.tdd/wt/12"), (submodule, "outside"),
                          (separate_git_dir, None), (separate_git_dir, "sep/.tdd/wt/12")],
                         ids=["submodule", "submodule-worktree-below", "submodule-worktree-outside",
                              "separate-git-dir", "separate-git-dir-worktree-below"])
def test_main_tree_answers_the_checkout_in_the_layouts_git_makes_6671(tmp_path, make_checkout, linked):
    run_dir = importlib.import_module("veri.run_dir")
    checkout = make_checkout(tmp_path)
    if linked:
        git(checkout, "worktree", "add", "-q", str(tmp_path / linked), "-b", "r")

    assert run_dir.main_tree(tmp_path / linked if linked else checkout) == str(checkout)


@pytest.mark.process("git")
@pytest.mark.parametrize("reached", ["clone", "link"], ids=["directly", "through-a-symlink"])
def test_main_tree_answers_the_path_git_lists_for_a_plain_clone_holding_a_head_file_6671(tmp_path, reached):
    run_dir = importlib.import_module("veri.run_dir")
    clone = new_repo(tmp_path / "clone")
    (clone / "HEAD").write_text("not a git directory\n")
    (tmp_path / "link").symlink_to(clone)

    assert run_dir.main_tree(tmp_path / reached) == str(clone)


@pytest.mark.process("git")
@pytest.mark.parametrize("start", ["clone", "clone/below", "linked", "linked/below"],
                         ids=["clone-root", "clone-below", "worktree-root", "worktree-below"])
def test_main_tree_answers_the_clone_in_a_plain_clone_and_its_linked_worktree_6671(tmp_path, start):
    run_dir = importlib.import_module("veri.run_dir")
    clone = new_repo(tmp_path / "clone")
    commit_all(clone, "a", allow_empty=True)
    git(clone, "worktree", "add", "-q", str(tmp_path / "linked"), "-b", "r")
    (tmp_path / start).mkdir(exist_ok=True)

    assert run_dir.main_tree(tmp_path / start) == str(clone)


@pytest.mark.process("git")
def test_main_tree_answers_the_path_git_lists_for_a_worktree_below_a_clone_reached_through_a_symlink_6671(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    clone = new_repo(tmp_path / "clone")
    commit_all(clone, "a", allow_empty=True)
    git(clone, "worktree", "add", "-q", ".tdd/wt/12", "-b", "r")
    (tmp_path / "link").symlink_to(clone)

    assert run_dir.main_tree(tmp_path / "link" / ".tdd" / "wt" / "12") == str(clone)


def bare_repository(tmp_path):
    source = new_repo(tmp_path / "source")
    commit_all(source, "a", allow_empty=True)
    git(tmp_path, "clone", "-q", "--bare", str(source), str(tmp_path / "bare.git"))
    return tmp_path / "bare.git"


@pytest.mark.process("git")
@pytest.mark.parametrize("make_repository", [bare_repository, separate_git_dir], ids=["bare", "separate-git-dir"])
def test_main_tree_raises_no_main_tree_in_a_linked_worktree_that_names_none_6671(tmp_path, make_repository):
    run_dir = importlib.import_module("veri.run_dir")
    linked = tmp_path / "outside"
    git(make_repository(tmp_path), "worktree", "add", "-q", str(linked), "-b", "r")

    with pytest.raises(run_dir.NoMainTree) as raised:
        run_dir.main_tree(linked)

    assert f"{linked}: its main working tree cannot be found" in str(raised.value)


@pytest.mark.process("git")
@pytest.mark.parametrize("make_repository", [bare_repository, separate_git_dir], ids=["bare", "separate-git-dir"])
def test_main_tree_returns_the_callers_missing_in_a_linked_worktree_that_names_none_6671(tmp_path, make_repository):
    run_dir = importlib.import_module("veri.run_dir")
    linked = tmp_path / "outside"
    git(make_repository(tmp_path), "worktree", "add", "-q", str(linked), "-b", "r")
    given = ["", None, "fallback"]

    assert [run_dir.main_tree(linked, missing=missing) for missing in given] == given


@pytest.mark.process("git")
@pytest.mark.parametrize("start", ["sep", "sep/.tdd/wt/12"], ids=["checkout", "worktree-below"])
def test_main_tree_answers_the_checkout_of_a_separate_git_dir_named_dot_git_elsewhere_6671(tmp_path, start):
    run_dir = importlib.import_module("veri.run_dir")
    checkout = tmp_path / "sep"
    (tmp_path / "elsewhere").mkdir()
    git(tmp_path, "init", "-q", "--separate-git-dir", str(tmp_path / "elsewhere" / ".git"), str(checkout))
    commit_all(checkout, "a", allow_empty=True)
    if tmp_path / start != checkout:
        git(checkout, "worktree", "add", "-q", str(tmp_path / start), "-b", "r")

    assert run_dir.main_tree(tmp_path / start) == str(checkout)


@pytest.mark.process("git")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_main_tree_answers_the_checkout_from_two_levels_below_it_as_from_its_root_6671(tmp_path, make_checkout):
    run_dir = importlib.import_module("veri.run_dir")
    checkout = make_checkout(tmp_path)
    below = checkout / "below" / "deeper"
    below.mkdir(parents=True)

    assert [run_dir.main_tree(checkout), run_dir.main_tree(below)] == [str(checkout)] * 2


@pytest.mark.process("git")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_journal_path_of_a_linked_worktree_in_the_layouts_git_makes_is_the_plain_clones_6672(
        tmp_path, monkeypatch, make_checkout):
    journal_files = importlib.import_module("veri.journal_files")
    url = "https://github.com/acme/widgets.git"
    plain = new_repo(tmp_path / "plain")
    git(plain, "remote", "add", "origin", url)
    checkout = make_checkout(tmp_path)
    git(checkout, "remote", "set-url", "origin", url)
    git(checkout, "worktree", "add", "-q", ".tdd/wt/12", "-b", "r")
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")

    answers = [journal_files.journal_path(str(tree), "12") for tree in (plain, checkout / ".tdd" / "wt" / "12")]

    assert answers == [str(tmp_path / "runs" / "acme-widgets" / "12.jsonl")] * 2

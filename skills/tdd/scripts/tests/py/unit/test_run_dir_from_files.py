"""Finding a run's main tree from the files alone: a plain clone, a linked worktree, a separate git directory."""
import importlib
import os

import pytest
from run_dir_support import lay_out


def test_main_tree_from_files_in_a_plain_clone_is_the_directory_holding_the_git_directory_from_any_depth(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    (tmp_path / ".git").mkdir()
    (tmp_path / "a" / "b").mkdir(parents=True)

    assert [run_dir.main_tree_from_files(tmp_path), run_dir.main_tree_from_files(tmp_path / "a" / "b")] == [
        str(tmp_path), str(tmp_path)]


def test_main_tree_from_files_in_a_linked_worktree_follows_the_gitdirs_commondir_to_the_main_tree(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


def test_main_tree_from_files_resolves_a_relative_gitdir_against_the_directory_holding_the_git_file(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, "../main/.git/worktrees/linked")

    assert run_dir.main_tree_from_files(tmp_path / "linked" / "src") == str(tmp_path / "main")


def test_main_tree_from_files_with_no_repository_above_start_answers_start_itself(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    (tmp_path / "x").mkdir()

    assert run_dir.main_tree_from_files(tmp_path / "x") == str(tmp_path / "x")


@pytest.mark.parametrize("checkout, gitdir, pointer", [
    ("super/lib/sub", "super/.git/modules/lib/sub", "../../.git/modules/lib/sub"),
    ("sep", "sepgit", "{tmp}/sepgit"),
], ids=["submodule", "separate-git-dir"])
def test_main_tree_from_files_answers_a_checkout_whose_git_file_names_the_repositorys_own_git_directory_6670(
        fake_processes, tmp_path, checkout, gitdir, pointer):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    (tmp_path / "super" / ".git").mkdir(parents=True)
    (tmp_path / gitdir / "objects").mkdir(parents=True)
    (tmp_path / checkout / "src" / "deep").mkdir(parents=True)
    (tmp_path / checkout / ".git").write_text("gitdir: %s\n" % pointer.format(tmp=tmp_path))

    answers = [run_dir.main_tree_from_files(tmp_path / checkout),
               run_dir.main_tree_from_files(tmp_path / checkout / "src" / "deep")]

    assert (answers, started.argvs) == ([str(tmp_path / checkout)] * 2, [])


@pytest.mark.parametrize("admin_exists", [False, True], ids=["missing-git-directory", "lost-commondir"])
def test_main_tree_from_files_says_the_main_working_tree_of_a_git_file_naming_no_readable_commondir_cannot_be_found_6670(
        tmp_path, admin_exists):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "main/.git/worktrees/linked"
    if admin_exists:
        admin.mkdir(parents=True)
    (tmp_path / "linked" / "src").mkdir(parents=True)
    (tmp_path / "linked" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "linked" / "src")

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / "linked") in message,
            "main working tree" in message, "cannot be found" in message, str(admin / "commondir") in message) == (
        FileNotFoundError, 1, True, True, True, True)


def test_main_tree_from_files_answers_a_separate_git_dir_checkout_from_a_linked_worktree_below_it_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "sepgit"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\trepositoryformatversion = 0\n\tbare = false\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "sep/.tdd/wt/12").mkdir(parents=True)
    (tmp_path / "sep/.git").write_text("gitdir: %s\n" % common)
    (tmp_path / "sep/.tdd/wt/12/.git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "sep/.tdd/wt/12"), started.argvs) == (str(tmp_path / "sep"), [])


def test_main_tree_from_files_prefers_a_checkout_above_over_the_parent_of_a_separate_git_dir_named_dot_git_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "store/.git"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\trepositoryformatversion = 0\n\tbare = false\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "store/sep/.tdd/wt/12").mkdir(parents=True)
    (tmp_path / "store/sep/.git").write_text("gitdir: %s\n" % common)
    (tmp_path / "store/sep/.tdd/wt/12/.git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "store/sep/.tdd/wt/12"), started.argvs) == (
        str(tmp_path / "store/sep"), [])


@pytest.mark.parametrize("worktree, above", [("swt", None), ("other/swt", "other/.git")],
                         ids=["no-repository-above", "another-repositorys-checkout-above"])
def test_main_tree_from_files_says_no_main_working_tree_from_a_separate_git_dir_worktree_not_below_its_checkout_6670(
        tmp_path, worktree, above):
    run_dir = importlib.import_module("veri.run_dir")
    common = tmp_path / "sepgit"
    admin = common / "worktrees" / "swt"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\trepositoryformatversion = 0\n\tbare = false\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "sep").mkdir()
    (tmp_path / "sep/.git").write_text("gitdir: %s\n" % common)
    if above:
        (tmp_path / above / "objects").mkdir(parents=True)
    (tmp_path / worktree).mkdir(parents=True)
    (tmp_path / worktree / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / worktree)

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / worktree) in message,
            "main working tree" in message, "cannot be found" in message) == (FileNotFoundError, 1, True, True, True)


def test_main_tree_from_files_names_the_common_directory_no_checkout_above_leads_to_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    common = tmp_path / "sepgit"
    admin = common / "worktrees" / "swt"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\tbare = false\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "swt").mkdir()
    (tmp_path / "swt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "swt")

    assert str(caught.value).endswith(f" {common}")


def test_main_tree_from_files_follows_symlinks_when_matching_a_checkout_above_a_linked_worktree_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "sepgit"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\trepositoryformatversion = 0\n\tbare = false\n")
    (admin / "commondir").write_text("../..\n")
    for link in ("checkout-link", "worktree-link"):
        (tmp_path / link).symlink_to(common)
    (tmp_path / "sep/.tdd/wt/12").mkdir(parents=True)
    (tmp_path / "sep/.git").write_text("gitdir: %s\n" % (tmp_path / "checkout-link"))
    (tmp_path / "sep/.tdd/wt/12/.git").write_text("gitdir: %s\n" % (tmp_path / "worktree-link/worktrees/12"))

    assert (run_dir.main_tree_from_files(tmp_path / "sep/.tdd/wt/12"), started.argvs) == (str(tmp_path / "sep"), [])


def test_main_tree_from_files_counts_a_git_directory_that_is_the_common_directory_as_leading_to_it_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    for checkout, common, setting in (("linked-git", "store", ""), ("named", "named/.git", "\tworktree = ..\n")):
        admin = tmp_path / common / "worktrees" / "12"
        admin.mkdir(parents=True)
        (tmp_path / common / "objects").mkdir()
        (tmp_path / common / "config").write_text("[core]\n\tbare = false\n" + setting)
        (admin / "commondir").write_text("../..\n")
        (tmp_path / checkout / ".tdd/wt/12").mkdir(parents=True)
        (tmp_path / checkout / ".tdd/wt/12/.git").write_text("gitdir: %s\n" % admin)
    (tmp_path / "linked-git" / ".git").symlink_to(tmp_path / "store")

    answers = [run_dir.main_tree_from_files(tmp_path / name / ".tdd/wt/12") for name in ("linked-git", "named")]

    assert (answers, started.argvs) == ([str(tmp_path / "linked-git"), str(tmp_path / "named")], [])


def test_main_tree_from_files_passes_on_unchanged_an_os_error_other_than_a_missing_file_from_reading_commondir_6670(
        tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "main/.git/worktrees/linked"
    (admin / "commondir").mkdir(parents=True)
    (tmp_path / "linked").mkdir()
    (tmp_path / "linked" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(OSError) as caught:
        run_dir.main_tree_from_files(tmp_path / "linked")

    error = caught.value
    assert (type(error), error.filename, error.__cause__) == (IsADirectoryError, str(admin / "commondir"), None)


def test_main_tree_from_files_answers_the_main_tree_when_its_config_holds_non_utf_8_bytes_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config").write_bytes(
        b"[core]\n\trepositoryformatversion = 0\n\tbare = false\n[user]\n\tname = Ren\xe9\n")

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


def test_main_tree_from_files_skips_a_config_or_config_worktree_that_is_not_a_file_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config").mkdir()
    (tmp_path / "main/.git/config.worktree").mkdir()

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


@pytest.mark.parametrize("name", ["config", "config.worktree"])
def test_main_tree_from_files_passes_on_unchanged_an_os_error_from_reading_the_common_directorys_config_6670(
        monkeypatch, tmp_path, name):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git" / name).write_text("[core]\n\tbare = false\n")
    error = PermissionError("unreadable")

    def unreadable(path, *args, **kwargs):
        if os.path.basename(path) == name:
            raise error
        return open(path, *args, **kwargs)

    monkeypatch.setattr(run_dir, "open", unreadable, raising=False)

    with pytest.raises(OSError) as caught:
        run_dir.main_tree_from_files(tmp_path / "linked")

    assert caught.value is error


def test_main_tree_from_files_passes_over_a_git_entry_that_is_neither_a_directory_nor_a_file_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    (tmp_path / ".git").mkdir()
    (tmp_path / "inner").mkdir()
    os.mkfifo(tmp_path / "inner" / ".git")

    assert run_dir.main_tree_from_files(tmp_path / "inner") == str(tmp_path)


def test_main_tree_from_files_answers_the_clone_past_an_undecodable_git_file_above_the_worktree_6688(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "main" / ".git" / "worktrees" / "w"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "up" / "wts" / "w").mkdir(parents=True)
    (tmp_path / "up" / "wts" / "w" / ".git").write_text("gitdir: %s\n" % admin)
    (tmp_path / "up" / ".git").write_bytes(b"gitdir: /x/\xff\xfe\n")

    assert run_dir.main_tree_from_files(tmp_path / "up" / "wts" / "w") == str(tmp_path / "main")


def test_main_tree_from_files_raises_the_decode_error_of_an_undecodable_git_file_in_the_core_worktree_checkout_6688(
        tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\tbare = false\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    (tmp_path / "super/lib/sub/.git").write_bytes(b"gitdir: /x/\xff\xfe\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(UnicodeDecodeError):
        run_dir.main_tree_from_files(tmp_path / "outside")

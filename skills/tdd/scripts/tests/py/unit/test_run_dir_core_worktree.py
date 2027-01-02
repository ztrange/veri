"""Finding a run's main tree from the files alone: the checkout core.worktree names, a submodule's included."""
import importlib

import pytest


@pytest.mark.parametrize("worktree", ["super/lib/sub/.tdd/wt/12", "outside"], ids=["below-the-checkout", "outside-it"])
def test_main_tree_from_files_answers_a_submodules_checkout_from_a_linked_worktree_of_the_submodule_6670(
        fake_processes, tmp_path, worktree):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text(
        "[core]\n\trepositoryformatversion = 0\n\tbare = false\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    (tmp_path / "super/lib/sub/.git").write_text("gitdir: ../../.git/modules/lib/sub\n")
    (tmp_path / worktree).mkdir(parents=True)
    (tmp_path / worktree / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / worktree), started.argvs) == (str(tmp_path / "super/lib/sub"), [])


@pytest.mark.parametrize("name", ["a#b", "a;b"], ids=["hash", "semicolon"])
def test_main_tree_from_files_reads_a_quoted_core_worktree_holding_a_comment_character_whole_6670(
        fake_processes, tmp_path, name):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "super/.git/modules/lib" / name
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text('[core]\n\tbare = false\n\tworktree = "../../../../lib/%s"\n' % name)
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib" / name).mkdir(parents=True)
    (tmp_path / "super/lib" / name / ".git").write_text("gitdir: ../../.git/modules/lib/%s\n" % name)
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / "super/lib" / name), [])


def test_main_tree_from_files_answers_a_submodules_checkout_whose_path_holds_a_backslash_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "super/.git/modules/lib/a\\b"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\tbare = false\n\tworktree = ../../../../lib/a\\\\b\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib/a\\b").mkdir(parents=True)
    (tmp_path / "super/lib/a\\b/.git").write_text("gitdir: ../../.git/modules/lib/a\\b\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / "super/lib/a\\b"), [])


def test_main_tree_from_files_answers_a_submodules_checkout_whose_path_holds_a_double_quote_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / 'super/.git/modules/lib/a"b'
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text('[core]\n\tbare = false\n\tworktree = ../../../../lib/a\\"b\n')
    (admin / "commondir").write_text("../..\n")
    (tmp_path / 'super/lib/a"b').mkdir(parents=True)
    (tmp_path / 'super/lib/a"b/.git').write_text('gitdir: ../../.git/modules/lib/a"b\n')
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / 'super/lib/a"b'), [])


def test_main_tree_from_files_reads_a_quoted_core_worktree_holding_an_escaped_quote_before_a_comment_character_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / 'super/.git/modules/lib/a"#b'
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text('[core]\n\tbare = false\n\tworktree = "../../../../lib/a\\"#b"\n')
    (admin / "commondir").write_text("../..\n")
    (tmp_path / 'super/lib/a"#b').mkdir(parents=True)
    (tmp_path / 'super/lib/a"#b/.git').write_text('gitdir: ../../.git/modules/lib/a"#b\n')
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / 'super/lib/a"#b'), [])


def test_main_tree_from_files_reads_a_core_worktree_moved_to_config_worktree_as_the_submodules_checkout_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text(
        "[core]\n\trepositoryformatversion = 1\n\tbare = false\n[extensions]\n\tworktreeConfig = true\n")
    (common / "config.worktree").write_text("[core]\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    (tmp_path / "super/lib/sub/.git").write_text("gitdir: ../../.git/modules/lib/sub\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / "super/lib/sub"), [])


def test_main_tree_from_files_prefers_core_worktree_in_config_worktree_over_the_one_in_config_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text(
        "[core]\n\trepositoryformatversion = 1\n\tbare = false\n\tworktree = ../../../../lib/stale\n"
        "[extensions]\n\tworktreeConfig = true\n")
    (common / "config.worktree").write_text("[core]\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    for checkout in ("super/lib/sub", "super/lib/stale"):
        (tmp_path / checkout).mkdir(parents=True)
        (tmp_path / checkout / ".git").write_text("gitdir: ../../.git/modules/lib/sub\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert run_dir.main_tree_from_files(tmp_path / "outside") == str(tmp_path / "super/lib/sub")


@pytest.mark.parametrize("pointer", [None, "../../.git/modules/lib/other"], ids=["no-git-file", "another-git-directory"])
def test_main_tree_from_files_says_no_main_working_tree_when_core_worktree_names_no_checkout_of_the_repository_6670(
        tmp_path, pointer):
    run_dir = importlib.import_module("veri.run_dir")
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\tbare = false\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/.git/modules/lib/other/objects").mkdir(parents=True)
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    if pointer:
        (tmp_path / "super/lib/sub/.git").write_text("gitdir: %s\n" % pointer)
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "outside")

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / "outside") in message,
            "main working tree" in message, "cannot be found" in message) == (FileNotFoundError, 1, True, True, True)


def test_main_tree_from_files_names_the_checkout_core_worktree_gave_that_is_not_the_repositorys_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\tbare = false\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "outside")

    named = str(caught.value).partition("cannot be found, ")[2].partition(" is not ")[0]
    assert named == str(tmp_path / "super/lib/sub")


def test_main_tree_from_files_reads_a_core_worktree_continued_with_a_backslash_as_one_value_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    common = tmp_path / "super/.git/modules/lib/sub"
    admin = common / "worktrees" / "12"
    admin.mkdir(parents=True)
    (common / "objects").mkdir()
    (common / "config").write_text("[core]\n\tbare = false\n\tworktree = ../../../../lib/\\\nsub\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    (tmp_path / "super/lib/sub/.git").write_text("gitdir: ../../.git/modules/lib/sub\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % admin)

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / "super/lib/sub"), [])


@pytest.mark.parametrize("comment", ["#", ";"], ids=["hash", "semicolon"])
def test_main_tree_from_files_does_not_continue_a_comment_line_ending_in_a_backslash_6670(tmp_path, comment):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\t%s note \\\n\tbare = true\n" % comment)
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_follows_symlinks_when_checking_the_checkout_core_worktree_names_6670(
        fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    started = fake_processes.answers({})
    modules = tmp_path / "super/.git/modules/lib"
    admin = modules / "sub/worktrees/12"
    admin.mkdir(parents=True)
    (modules / "sub/objects").mkdir()
    (modules / "sub/config").write_text("[core]\n\tbare = false\n\tworktree = ../../../../lib/sub\n")
    (admin / "commondir").write_text("../..\n")
    for link in ("checkout-link", "worktree-link"):
        (modules / link).symlink_to(modules / "sub")
    (tmp_path / "super/lib/sub").mkdir(parents=True)
    (tmp_path / "super/lib/sub/.git").write_text("gitdir: %s\n" % (modules / "checkout-link"))
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / ".git").write_text("gitdir: %s\n" % (modules / "worktree-link/worktrees/12"))

    assert (run_dir.main_tree_from_files(tmp_path / "outside"), started.argvs) == (
        str(tmp_path / "super/lib/sub"), [])


def test_main_tree_from_files_answers_a_checkout_holding_its_own_objects_whatever_core_worktree_names_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    (tmp_path / "sepgit/objects").mkdir(parents=True)
    (tmp_path / "sepgit/config").write_text("[core]\n\tbare = false\n\tworktree = ../elsewhere\n")
    (tmp_path / "sep").mkdir()
    (tmp_path / "sep" / ".git").write_text("gitdir: %s\n" % (tmp_path / "sepgit"))

    assert run_dir.main_tree_from_files(tmp_path / "sep") == str(tmp_path / "sep")

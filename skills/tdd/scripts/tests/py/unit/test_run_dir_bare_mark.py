"""Finding a run's main tree from the files alone: a bare repository, and every spelling of its bare mark."""
import importlib
import os

import pytest
from run_dir_support import lay_out


@pytest.mark.parametrize("repository", ["bare.git", "project/.git"], ids=["bare.git", "dot-git-marked-bare"])
def test_main_tree_from_files_says_a_linked_worktree_of_a_bare_repository_has_no_main_working_tree_6670(
        tmp_path, repository):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / repository / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / repository / "objects").mkdir()
    (tmp_path / repository / "config").write_text("[core]\n\trepositoryformatversion = 0\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / "bwt") in message,
            "main working tree" in message, "cannot be found" in message) == (FileNotFoundError, 1, True, True, True)


def test_main_tree_from_files_names_the_common_directory_it_found_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "bare.git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "bare.git" / "objects").mkdir()
    (tmp_path / "bare.git" / "config").write_text("[core]\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    named = str(caught.value).partition("cannot be found, ")[2].removesuffix(" is bare")
    assert os.path.normpath(named) == str(tmp_path / "bare.git")


def test_main_tree_from_files_reads_a_bare_mark_moved_to_config_worktree_as_no_main_working_tree_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text(
        "[core]\n\trepositoryformatversion = 1\n[extensions]\n\tworktreeConfig = true\n")
    (tmp_path / "project" / ".git" / "config.worktree").write_text("[core]\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / "bwt") in message,
            "main working tree" in message, "cannot be found" in message,
            "is bare" in message) == (FileNotFoundError, 1, True, True, True, True)


@pytest.mark.parametrize("mark", ["bare=true", "bare = yes"], ids=["no-spaces", "yes"])
def test_main_tree_from_files_reads_a_bare_mark_spelled_otherwise_than_git_writes_it_as_no_main_working_tree_6670(
        tmp_path, mark):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\trepositoryformatversion = 0\n\t%s\n" % mark)
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / "bwt") in message,
            "main working tree" in message,
            "cannot be found" in message, message.endswith(" is bare")) == (FileNotFoundError, 1, True, True, True, True)


def test_main_tree_from_files_reads_a_bare_mark_under_a_section_name_padded_with_a_space_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core ]\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_says_a_git_file_reaching_a_bare_repository_directly_has_no_main_working_tree_6670(
        tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    (tmp_path / "proj" / ".bare" / "objects").mkdir(parents=True)
    (tmp_path / "proj" / ".bare" / "config").write_text("[core]\n\trepositoryformatversion = 0\n\tbare = true\n")
    (tmp_path / "proj" / ".git").write_text("gitdir: ./.bare\n")

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "proj")

    message = str(caught.value)
    assert (type(caught.value), len(message.splitlines()), str(tmp_path / "proj") in message,
            "main working tree" in message, "cannot be found" in message) == (FileNotFoundError, 1, True, True, True)


def test_main_tree_from_files_reads_a_bare_mark_under_a_section_name_in_any_case_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[CoRe]\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_a_bare_mark_on_the_same_line_as_its_section_header_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core] bare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_a_bare_mark_under_a_key_in_any_case_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tBaRe = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_the_last_of_two_bare_marks_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = false\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_a_bare_key_with_no_value_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


@pytest.mark.parametrize("comment", ["#", ";"], ids=["hash", "semicolon"])
def test_main_tree_from_files_reads_a_bare_mark_followed_by_a_trailing_comment_6670(tmp_path, comment):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = true %s note\n" % comment)
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_a_non_zero_integer_bare_mark_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = 2\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_an_integer_bare_mark_with_a_k_m_or_g_suffix_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    for value in ("1k", "1m", "1g"):
        (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = %s\n" % value)

        with pytest.raises(FileNotFoundError) as caught:
            run_dir.main_tree_from_files(tmp_path / "bwt")

        assert str(caught.value).endswith(" is bare"), value


def test_main_tree_from_files_reads_a_bare_mark_value_in_any_case_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    for value in ("TRUE", "Yes", "On", "1K"):
        (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = %s\n" % value)

        with pytest.raises(FileNotFoundError) as caught:
            run_dir.main_tree_from_files(tmp_path / "bwt")

        assert str(caught.value).endswith(" is bare"), value


def test_main_tree_from_files_reads_a_bare_value_merely_containing_a_true_spelling_as_not_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    for value in ("untrue", "trueish", "10x"):
        (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = %s\n" % value)

        assert run_dir.main_tree_from_files(tmp_path / "bwt") == str(tmp_path / "project"), value


def test_main_tree_from_files_reads_a_signed_non_zero_integer_bare_mark_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    for value in ("+1", "-1"):
        (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = %s\n" % value)

        with pytest.raises(FileNotFoundError) as caught:
            run_dir.main_tree_from_files(tmp_path / "bwt")

        assert str(caught.value).endswith(" is bare"), value


def test_main_tree_from_files_reads_an_integer_bare_mark_with_a_leading_zero_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = 01\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")


def test_main_tree_from_files_reads_a_zero_bare_mark_as_not_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = 0\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    assert run_dir.main_tree_from_files(tmp_path / "bwt") == str(tmp_path / "project")


def test_main_tree_from_files_reads_a_bare_key_with_an_empty_value_as_not_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config").write_text("[core]\n\tbare =\n")

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


def test_main_tree_from_files_reads_a_key_merely_ending_in_bare_as_not_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config").write_text("[core]\n\tnotbare = true\n")

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


def test_main_tree_from_files_reads_a_bare_mark_under_a_core_subsection_as_not_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config").write_text('[core]\n\tbare = false\n[core "x"]\n\tbare = true\n')

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


def test_main_tree_from_files_reads_a_bare_mark_before_any_section_header_as_not_bare_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config").write_text("\tbare = true\n[core]\n\trepositoryformatversion = 0\n")

    assert run_dir.main_tree_from_files(tmp_path / "linked") == str(tmp_path / "main")


def test_main_tree_from_files_does_not_read_config_once_config_worktree_marks_the_repository_bare_6670(
        monkeypatch, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/config.worktree").write_text("[core]\n\tbare = true\n")
    (tmp_path / "main/.git/config").write_text("[core]\n\trepositoryformatversion = 1\n")

    def unreadable(path, *args, **kwargs):
        if os.path.basename(path) == "config":
            raise PermissionError("unreadable")
        return open(path, *args, **kwargs)

    monkeypatch.setattr(run_dir, "open", unreadable, raising=False)

    with pytest.raises(OSError) as caught:
        run_dir.main_tree_from_files(tmp_path / "linked")

    assert (type(caught.value), str(caught.value).endswith(" is bare")) == (FileNotFoundError, True)


def test_main_tree_from_files_reads_a_bare_mark_under_an_indented_section_header_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("  [core]\n\tbare = true\n")
    (admin / "commondir").write_text("../..\n")
    (tmp_path / "bwt").mkdir()
    (tmp_path / "bwt" / ".git").write_text("gitdir: %s\n" % admin)

    with pytest.raises(FileNotFoundError) as caught:
        run_dir.main_tree_from_files(tmp_path / "bwt")

    assert str(caught.value).endswith(" is bare")

"""In-process cases for veri/run_dir.py, the one spelling of a path inside a run's .tdd/ directory."""
import importlib
import os

import pytest


def test_run_file_names_a_plain_file_and_a_glob_inside_the_runs_tdd_directory():
    run_dir = importlib.import_module("veri.run_dir")

    assert [run_dir.run_file("/repo/.tdd/wt/42", "events.jsonl"),
            run_dir.run_file("/repo/.tdd/wt/42", "*.conductor.out")] == [
        "/repo/.tdd/wt/42/.tdd/events.jsonl",
        "/repo/.tdd/wt/42/.tdd/*.conductor.out",
    ]


def test_main_tree_paths_name_the_tdd_directory_the_runs_directory_and_one_run():
    run_dir = importlib.import_module("veri.run_dir")

    assert [run_dir.main_file("/repo", "merge.lock"),
            run_dir.worktrees("/repo"),
            run_dir.worktree("/repo", 42),
            run_dir.worktree("/repo", "42")] == [
        "/repo/.tdd/merge.lock",
        "/repo/.tdd/wt",
        "/repo/.tdd/wt/42",
        "/repo/.tdd/wt/42",
    ]


def test_main_of_worktree_is_the_main_tree_a_run_directory_sits_under_and_none_for_any_other_directory():
    run_dir = importlib.import_module("veri.run_dir")

    assert [run_dir.main_of_worktree("/repo/.tdd/wt/42"),
            run_dir.main_of_worktree("/repo/.tdd/wt/42/"),
            run_dir.main_of_worktree("/repo"),
            run_dir.main_of_worktree("/repo/.tdd/other/42"),
            run_dir.main_of_worktree("/wt/42")] == ["/repo", "/repo", None, None, None]


def test_issue_file_names_a_per_issue_file_of_a_run_and_the_ledger_is_its_md_form():
    run_dir = importlib.import_module("veri.run_dir")

    assert [run_dir.issue_file("/repo/.tdd/wt/7", 7),
            run_dir.issue_file("/repo/.tdd/wt/7", "7", "-skill-commit"),
            run_dir.issue_file("/repo/.tdd/wt/7", 7, "-spec.md"),
            run_dir.ledger("/repo/.tdd/wt/7", 7)] == [
        "/repo/.tdd/wt/7/.tdd/issue-7",
        "/repo/.tdd/wt/7/.tdd/issue-7-skill-commit",
        "/repo/.tdd/wt/7/.tdd/issue-7-spec.md",
        "/repo/.tdd/wt/7/.tdd/issue-7.md",
    ]


PORCELAIN = "worktree /repo\nHEAD abc\nbranch refs/heads/main\n\nworktree /repo/.tdd/wt/42\nHEAD def\n"


def git_says(monkeypatch, fake_processes, tmp_path, code=0, out="", error=None):
    """Fake the one `git worktree list --porcelain` call; returns the fake, whose seen holds the argv/kwargs it was made with."""
    monkeypatch.chdir(tmp_path)
    return fake_processes.answers({"git ": error if error else (code, out, "")})


def test_main_tree_is_the_first_worktree_git_lists_as_a_str(monkeypatch, fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    seen = git_says(monkeypatch, fake_processes, tmp_path, out=PORCELAIN)

    assert run_dir.main_tree() == "/repo"
    assert seen.argvs[0] == ["git", "worktree", "list", "--porcelain"]


def test_main_tree_takes_a_first_line_without_the_worktree_prefix_as_the_tree(monkeypatch, fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    git_says(monkeypatch, fake_processes, tmp_path, out="/repo\n")

    assert run_dir.main_tree() == "/repo"


def test_main_tree_asks_git_from_the_given_directory(monkeypatch, fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    seen = git_says(monkeypatch, fake_processes, tmp_path, out=PORCELAIN)

    run_dir.main_tree("/repo/.tdd/wt/42")

    assert seen.seen[0][1]["cwd"] == "/repo/.tdd/wt/42"


@pytest.mark.parametrize("answer", [
    {"error": FileNotFoundError("git")},
    {"error": NotADirectoryError("/nope")},
    {"code": 128, "out": ""},
    {"code": 1, "out": PORCELAIN},
    {"code": 0, "out": ""},
], ids=["no-git", "bad-cwd", "not-a-repo", "failed-with-output", "empty"])
def test_main_tree_raises_no_main_tree_when_git_gives_no_answer(monkeypatch, fake_processes, tmp_path, answer):
    run_dir = importlib.import_module("veri.run_dir")
    git_says(monkeypatch, fake_processes, tmp_path, **answer)

    with pytest.raises(run_dir.NoMainTree):
        run_dir.main_tree()


@pytest.mark.parametrize("missing", ["", None, "/nowhere"], ids=["empty", "none", "path"])
@pytest.mark.parametrize("answer", [
    {"error": FileNotFoundError("git")},
    {"code": 128, "out": ""},
    {"code": 0, "out": ""},
], ids=["no-git", "not-a-repo", "empty"])
def test_main_tree_returns_the_missing_value_the_caller_gave_instead_of_raising(monkeypatch, fake_processes, tmp_path, answer, missing):
    run_dir = importlib.import_module("veri.run_dir")
    git_says(monkeypatch, fake_processes, tmp_path, **answer)

    assert run_dir.main_tree(missing=missing) is missing


def test_main_tree_ignores_missing_when_git_names_a_tree(monkeypatch, fake_processes, tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    git_says(monkeypatch, fake_processes, tmp_path, code=0, out=PORCELAIN)

    assert run_dir.main_tree(missing="") == "/repo"


def lay_out(tmp_path, pointer, commondir="../..", admin="main/.git/worktrees/linked"):
    """A main tree with a `.git` directory and a linked tree whose `.git` file says `gitdir: <pointer>`."""
    (tmp_path / "main" / ".git").mkdir(parents=True)
    (tmp_path / admin).mkdir(parents=True)
    (tmp_path / admin / "commondir").write_text(commondir + "\n")
    (tmp_path / "linked" / "src" / "deep").mkdir(parents=True)
    (tmp_path / "linked" / ".git").write_text("gitdir: %s\n" % pointer)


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


def test_main_tree_from_files_called_from_a_subdirectory_of_a_linked_worktree_answers_the_main_tree(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    lay_out(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))

    assert run_dir.main_tree_from_files(tmp_path / "linked" / "src" / "deep") == str(tmp_path / "main")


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


def test_main_tree_from_files_reads_a_bare_mark_spelled_on_as_a_bare_mark_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    admin = tmp_path / "project" / ".git" / "worktrees" / "bwt"
    admin.mkdir(parents=True)
    (tmp_path / "project" / ".git" / "objects").mkdir()
    (tmp_path / "project" / ".git" / "config").write_text("[core]\n\tbare = on\n")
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


def test_main_tree_from_files_answers_a_checkout_holding_its_own_objects_whatever_core_worktree_names_6670(tmp_path):
    run_dir = importlib.import_module("veri.run_dir")
    (tmp_path / "sepgit/objects").mkdir(parents=True)
    (tmp_path / "sepgit/config").write_text("[core]\n\tbare = false\n\tworktree = ../elsewhere\n")
    (tmp_path / "sep").mkdir()
    (tmp_path / "sep" / ".git").write_text("gitdir: %s\n" % (tmp_path / "sepgit"))

    assert run_dir.main_tree_from_files(tmp_path / "sep") == str(tmp_path / "sep")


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

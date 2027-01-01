"""Cases for veri/file_length.py that start a real process."""
import importlib
import pathlib
import subprocess

import pytest

import repo_builder

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]


def lines(count):
    return "x\n" * count


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_only_the_source_files_added_since_the_base_and_over_their_limit_and_exits_1(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(301)})
    repo_builder.commit_all(repo, "add", **{
        "old.py": lines(302),
        "long.sh": lines(301),
        "test_long.py": lines(501),
        "exact.py": lines(300),
        "tests__exact.py": lines(500),
        "notes.md": lines(600),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["long.sh 301 300", "test_long.py 501 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_a_new_over_long_file_with_a_non_ascii_path_unquoted_under_the_default_quotepath(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "core.quotepath", "true")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})
    repo_builder.commit_all(repo, "add", **{"café.py": lines(301)})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["café.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_nothing_and_exits_0_when_no_file_new_since_the_base_is_over_its_limit(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(301)})
    repo_builder.commit_all(repo, "add", **{
        "old.py": lines(302),
        "exact.py": lines(300),
        "test_exact.py": lines(500),
        "notes.md": lines(600),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out) == (0, ""), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_does_not_print_an_over_long_file_renamed_and_edited_since_the_base_under_diff_renames_false(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "diff.renames", "false")
    body = "".join(f"line {number}\n" for number in range(301))
    base = repo_builder.commit_all(repo, "base", **{"old.py": body})
    (repo / "old.py").unlink()
    repo_builder.commit_all(repo, "move", **{
        "moved.py": body.replace("line 150\n", "changed\n"),
        "long.py": lines(301),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["long.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_does_not_print_a_new_symbolic_link_to_a_file_over_the_limit(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(301)})
    (repo / "link.py").symlink_to("old.py")
    repo_builder.commit_all(repo, "add", **{"long.py": lines(301)})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["long.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_does_not_print_an_over_long_file_gitattributes_marks_linguist_generated(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})
    repo_builder.commit_all(repo, "add", **{
        ".gitattributes": "b*.py linguist-generated\n"
                          "true.py linguist-generated=true\n"
                          "unset.py -linguist-generated\n"
                          "false.py linguist-generated=false\n",
        "bare.py": lines(301),
        "true.py": lines(301),
        "unset.py": lines(301),
        "false.py": lines(301),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["false.py 301 300", "unset.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_takes_the_new_file_limits_from_the_file_length_line_of_the_root_claude_md(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{
        "CLAUDE.md": "# notes\n\nveri: file length: new 100/200, existing 50/60\n",
    })
    repo_builder.commit_all(repo, "add", **{
        "long.py": lines(101),
        "test_long.py": lines(201),
        "exact.py": lines(100),
        "test_exact.py": lines(200),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["long.py 101 100", "test_long.py 201 200"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_nothing_says_why_on_stderr_and_exits_2_for_a_base_that_names_no_commit(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.commit_all(repo, "base", **{"long.py": lines(301)})

    code, out, err = run_cli(file_length, ["no-such-base"], cwd=str(repo))

    assert (code, out, "no-such-base" in err) == (2, "", True), err


@pytest.mark.process("the file-length.sh shim, and its git calls in a repository built by repo_builder")
def test_6766_file_length_sh_checks_the_files_new_since_the_base_it_is_given(tmp_path):
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})
    repo_builder.commit_all(repo, "add", **{"long.py": lines(301)})
    repo_builder.commit_all(repo, "later", **{"short.py": lines(1)})

    ran = subprocess.run([str(SCRIPTS / "file-length.sh"), base], cwd=repo, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (1, "long.py 301 300\n"), ran.stderr

"""Cases for `file-length.sh --idle` (veri/file_length.py) that start a real process."""
import importlib
import time

import pytest

import repo_builder


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder")
def test_main_given_idle_exits_2_naming_origin_head_when_it_names_no_default_branch_and_asks_no_remote(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    origin = repo_builder.new_repo(tmp_path / "origin")
    repo_builder.commit_all(origin, "base", **{"short.py": "x\n"})
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.commit_all(repo, "base", **{"short.py": "x\n"})
    repo_builder.git(repo, "remote", "add", "origin", str(origin))

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (2, ""), err
    assert "refs/remotes/origin/HEAD" in err and "usage:" not in err, err
    repo_builder.origin_head_at(repo)
    assert run_cli(file_length, ["--idle", "7"], cwd=str(repo)) == (0, "", "")


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits dated")
def test_main_given_idle_prints_the_long_source_files_of_the_default_branch_unchanged_for_those_days_and_exits_1(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")

    def commit(days_ago, **files):
        for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(name, f"@{int(time.time()) - days_ago * 86400} +0000")
        repo_builder.commit_all(repo, "dated", **files)

    long = "x\n" * 401
    commit(30, **{"idle.py": long, "busy.py": long, "notes.md": long, "within.py": "x\n" * 400})
    commit(3, **{"busy.py": long + "y\n"})
    commit(2, **{"short.py": "x\n"})
    repo_builder.origin_head_at(repo)
    commit(0, **{"idle.py": "x\n"})

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "idle.py 401 400\n"), err
    assert run_cli(file_length, ["--idle", "2"], cwd=str(repo))[:2] == (1, "busy.py 402 400\nidle.py 401 400\n")


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commit dated")
def test_main_given_idle_exits_2_naming_a_file_length_line_of_another_form_in_the_root_claude_md(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, f"@{int(time.time()) - 30 * 86400} +0000")
    line = "veri: file length: 200 lines"
    repo_builder.commit_all(repo, "base", **{"idle.py": "x\n" * 401, "CLAUDE.md": f"# notes\n\n{line}\n"})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (2, ""), err
    assert line in err, err
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: file length: new 100/200, existing 400/1000\n")
    assert run_cli(file_length, ["--idle", "7"], cwd=str(repo))[:2] == (1, "idle.py 401 400\n")


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commit dated")
def test_main_given_idle_holds_code_and_tests_each_to_its_own_declared_existing_file_limit(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, f"@{int(time.time()) - 30 * 86400} +0000")
    repo_builder.commit_all(repo, "base", **{
        "CLAUDE.md": "veri: file length: new 100/200, existing 250/600\n",
        "over.py": "x\n" * 251, "at.py": "x\n" * 250,
        "test_over.py": "x\n" * 601, "test_at.py": "x\n" * 600})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["over.py 251 250", "test_over.py 601 600"]), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits dated")
def test_main_given_idle_prints_the_files_longest_first_whatever_the_order_of_their_paths_and_commits(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    for days_ago, name, lines in ((50, "z.py", 404), (40, "a.py", 402), (30, "test_b.py", 1001)):
        for variable in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(variable, f"@{int(time.time()) - days_ago * 86400} +0000")
        repo_builder.commit_all(repo, "dated", **{name: "x\n" * lines})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "test_b.py 1001 1000\nz.py 404 400\na.py 402 400\n"), err


@pytest.mark.process("file-length --idle's git calls in shallow clones of a repository built by repo_builder")
def test_main_given_idle_exits_2_saying_the_clone_is_shallow_only_when_its_history_does_not_reach_back_those_days(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    origin = repo_builder.new_repo(tmp_path / "origin")
    for days_ago, name, lines in ((40, "idle.py", 401), (30, "old.py", 1), (3, "new.py", 1)):
        for variable in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(variable, f"@{int(time.time()) - days_ago * 86400} +0000")
        repo_builder.commit_all(origin, "dated", **{name: "x\n" * lines})
    for depth, clone in ((1, "cut"), (2, "deep")):
        repo_builder.git(tmp_path, "clone", "-q", "--depth", str(depth), f"file://{origin}", clone)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(tmp_path / "cut"))

    assert (code, out) == (2, ""), err
    assert "shallow" in err and "usage:" not in err, err
    assert run_cli(file_length, ["--idle", "7"], cwd=str(tmp_path / "deep"))[:2] == (1, "idle.py 401 400\n")


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits and merges dated")
def test_main_given_idle_takes_a_file_a_merge_within_those_days_brought_a_change_of_as_changed_however_old_the_commit(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")

    def dated(days_ago):
        for variable in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(variable, f"@{int(time.time()) - days_ago * 86400} +0000")

    long = "x\n" * 401
    dated(30)
    repo_builder.commit_all(repo, "base", **{"idle.py": long, "merged.py": long})
    for days_ago, branch, name in ((25, "late", "merged.py"), (22, "early", "idle.py")):
        dated(days_ago)
        repo_builder.git(repo, "checkout", "-q", "-b", branch, "main")
        repo_builder.commit_all(repo, "on a branch", **{name: long + "y\n"})
    repo_builder.git(repo, "checkout", "-q", "main")
    for days_ago, branch in ((20, "early"), (2, "late")):
        dated(days_ago)
        repo_builder.git(repo, "merge", "-q", "--no-ff", "-m", "merge", branch)
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "idle.py 402 400\n"), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commit dated")
def test_main_given_idle_does_not_print_an_idle_long_file_gitattributes_marks_linguist_generated(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, f"@{int(time.time()) - 30 * 86400} +0000")
    long = "x\n" * 401
    repo_builder.commit_all(repo, "base", **{
        ".gitattributes": "b*.py linguist-generated\n"
                          "true.py linguist-generated=true\n"
                          "unset.py -linguist-generated\n"
                          "false.py linguist-generated=false\n",
        "bare.py": long, "true.py": long, "unset.py": long, "false.py": long, "unmarked.py": long})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (
        1, ["false.py 401 400", "unmarked.py 401 400", "unset.py 401 400"]), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits and merges dated")
def test_main_given_idle_prints_a_file_a_branch_merged_within_those_days_only_took_from_the_default_branch_by_merging_it(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")

    def dated(days_ago):
        for variable in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(variable, f"@{int(time.time()) - days_ago * 86400} +0000")

    long = "x\n" * 401
    dated(30)
    repo_builder.commit_all(repo, "base", **{"idle.py": long, "branch.py": long})
    repo_builder.git(repo, "checkout", "-q", "-b", "work")
    dated(25)
    repo_builder.commit_all(repo, "on the branch", **{"branch.py": long + "y\n"})
    repo_builder.git(repo, "checkout", "-q", "main")
    dated(20)
    repo_builder.commit_all(repo, "on the default branch", **{"idle.py": long + "y\n"})
    repo_builder.git(repo, "checkout", "-q", "work")
    dated(3)
    repo_builder.git(repo, "merge", "-q", "--no-ff", "-m", "merge main", "main")
    repo_builder.git(repo, "checkout", "-q", "main")
    dated(2)
    repo_builder.git(repo, "merge", "-q", "--no-ff", "-m", "merge work", "work")
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "idle.py 402 400\n"), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits dated")
def test_main_given_idle_prints_a_long_idle_source_file_in_a_subdirectory_by_its_path_from_the_root(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")

    def commit(days_ago, **files):
        for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(name, f"@{int(time.time()) - days_ago * 86400} +0000")
        repo_builder.commit_all(repo, "dated", **files)

    long = "x\n" * 401
    commit(30, **{"pkg/deep/idle.py": long, "pkg/deep/busy.py": long})
    commit(2, **{"pkg/deep/busy.py": long + "y\n"})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "pkg/deep/idle.py 401 400\n"), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commit dated")
def test_main_given_idle_counts_a_last_line_with_no_newline_in_a_files_length(tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, f"@{int(time.time()) - 30 * 86400} +0000")
    repo_builder.commit_all(repo, "base", **{"over.py": "x\n" * 400 + "x", "at.py": "x\n" * 400})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "over.py 401 400\n"), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits dated")
def test_main_given_idle_does_not_print_a_long_file_with_a_non_ascii_name_changed_within_those_days(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "core.quotepath", "true")

    def commit(days_ago, **files):
        for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(name, f"@{int(time.time()) - days_ago * 86400} +0000")
        repo_builder.commit_all(repo, "dated", **files)

    long = "x\n" * 401
    commit(30, **{"idlé.py": long, "busé.py": long})
    commit(2, **{"busé.py": long + "y\n"})
    repo_builder.origin_head_at(repo)

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "idlé.py 401 400\n"), err


@pytest.mark.process("file-length --idle's git calls in a repository built by repo_builder, its commits dated")
def test_main_given_idle_takes_its_list_of_files_from_the_default_branch_not_from_the_checked_out_branch(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, f"@{int(time.time()) - 30 * 86400} +0000")
    long = "x\n" * 401
    repo_builder.commit_all(repo, "base", **{"idle.py": long})
    repo_builder.origin_head_at(repo)
    repo_builder.git(repo, "checkout", "-q", "-b", "work")
    (repo / "idle.py").unlink()
    repo_builder.commit_all(repo, "on the checked-out branch", **{"only_here.py": long})

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(repo))

    assert (code, out) == (1, "idle.py 401 400\n"), err


@pytest.mark.process("file-length --idle's git calls in shallow clones of a repository built by repo_builder")
def test_main_given_idle_judges_a_shallow_clones_reach_on_the_default_branch_not_on_the_checked_out_branch(
        tmp_path, run_cli, monkeypatch):
    file_length = importlib.import_module("veri.file_length")

    def dated(days_ago):
        for variable in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(variable, f"@{int(time.time()) - days_ago * 86400} +0000")

    origin = repo_builder.new_repo(tmp_path / "origin")
    for days_ago, name, lines in ((40, "idle.py", 401), (30, "old.py", 1), (3, "new.py", 1)):
        dated(days_ago)
        repo_builder.commit_all(origin, "dated", **{name: "x\n" * lines})
    for depth, clone, checked_out_days_ago in ((2, "deep", 0), (1, "cut", 30)):
        repo_builder.git(tmp_path, "clone", "-q", "--depth", str(depth), f"file://{origin}", clone)
        repo_builder.git(tmp_path / clone, "checkout", "-q", "--orphan", "work")
        dated(checked_out_days_ago)
        repo_builder.commit_all(tmp_path / clone, "a history of its own")

    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(tmp_path / "deep"))

    assert (code, out) == (1, "idle.py 401 400\n"), err
    code, out, err = run_cli(file_length, ["--idle", "7"], cwd=str(tmp_path / "cut"))
    assert (code, out) == (2, ""), err
    assert "shallow" in err, err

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

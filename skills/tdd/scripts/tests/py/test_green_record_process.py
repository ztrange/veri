"""Process cases for veri/green_record.py and timed-test-run.sh's record: a real git repository computes the tree key."""
import hashlib
import importlib
import os
import subprocess

import pytest


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A committed repository ignoring `.tdd/` and `*.log`, with one tracked file, as the working directory."""
    root = tmp_path / "repo"
    root.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", str(root)], cwd=tmp_path, check=True)
    (root / ".gitignore").write_text(".tdd/\n*.log\n")
    (root / "a.txt").write_text("a\n")
    subprocess.run(git + ["add", "-A"], cwd=root, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "c"], cwd=root, check=True)
    monkeypatch.chdir(root)
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    return root


def _index(root):
    return (root / ".git" / "index").read_bytes(), subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=root,
                                                                  capture_output=True, text=True).stdout


@pytest.mark.process("real git add and write-tree over a temporary index in a git-init'd repository")
def test_issue_4860_the_tree_key_covers_uncommitted_and_untracked_files_and_leaves_the_index_unchanged(repo):
    green_record = importlib.import_module("veri.green_record")
    clean = green_record.tree(str(repo))
    (repo / "a.txt").write_text("edited\n")
    edited = green_record.tree(str(repo))
    index = _index(repo)
    (repo / "new.txt").write_text("new\n")
    untracked = green_record.tree(str(repo))
    (repo / "x.log").write_text("ignored\n")
    ignored = green_record.tree(str(repo))

    head = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, capture_output=True, text=True).stdout.strip()
    assert (clean == head, len({clean, edited, untracked}), ignored == untracked) == (True, 3, True)
    assert _index(repo) == index


@pytest.mark.process("real git computing the tree key and a real sh -c run as the wrapped command")
def test_issue_4860_a_green_run_is_reused_after_an_ignored_only_change_and_rerun_after_an_untracked_file_appears(
        repo, run_cli):
    timed_test_run = importlib.import_module("veri.timed_test_run")
    (repo / "requirements-dev.txt").write_text("pytest==9\n")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q",
                    "--allow-empty", "-m", "c"], cwd=repo, check=True)
    argv = ["fast", "", "sh", "-c", "echo ran >> runs.log"]

    first = run_cli(timed_test_run, argv, cwd=repo)
    (repo / "more.log").write_text("ignored\n")
    second = run_cli(timed_test_run, argv, cwd=repo)
    (repo / "new.txt").write_text("untracked\n")
    third = run_cli(timed_test_run, argv, cwd=repo)

    file = repo / ".tdd" / "test-records" / "repo.json"
    assert [code for code, _, _ in (first, second, third)] == [0, 0, 0]
    assert ("reused the green run" in second[1], "reused the green run" in third[1]) == (True, False)
    assert (repo / "runs.log").read_text() == "ran\nran\n"
    assert file.is_file() and hashlib.sha256(b"pytest==9\n").hexdigest() in file.read_text()
    assert not os.path.exists(repo / ".git" / "index.lock")

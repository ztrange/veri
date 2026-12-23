"""In-process cases for veri/conductor_common.py, the helpers run-conductor's stages share."""
import ast
import importlib
import os
import pathlib
import subprocess
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]
for path in (SCRIPTS, SCRIPTS / "veri"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture
def common():
    return importlib.import_module("veri.conductor_common")


@pytest.fixture
def main_tree(tmp_path, monkeypatch):
    main = pathlib.Path(os.path.realpath(tmp_path))
    (main / ".git").mkdir()
    monkeypatch.chdir(main)
    return main


def git_answering(monkeypatch, returncode, stdout):
    calls = []

    def run(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, returncode, stdout)

    monkeypatch.setattr(subprocess, "run", run)
    return calls


def test_pid_file_path_is_conductor_pid_in_the_state_of_the_issues_worktree(common, main_tree):
    assert common.pid_file_path("4242") == str(main_tree / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid")


def test_record_path_and_released_path_are_the_issues_records_in_the_tree_holding_the_current_directory(
        common, main_tree):
    state = main_tree / ".tdd"

    assert (common.record_path("4242"), common.released_path("4242")) == (
        str(state / "issue-4242-skill-commit"), str(state / "issue-4242-released"))


def test_git_argv_runs_git_in_the_base_directory_with_the_arguments_in_order(common):
    assert common.git_argv("/clone", "rev-parse", "HEAD") == ["git", "-C", "/clone", "rev-parse", "HEAD"]


def test_git_runs_that_command_line_with_the_callers_keywords_and_returns_the_answer(common, monkeypatch):
    calls = git_answering(monkeypatch, 3, "out")

    answer = common.git("/clone", "status", "--short", text=True, stdout=subprocess.PIPE)

    assert (answer.returncode, answer.stdout, calls) == (
        3, "out", [(["git", "-C", "/clone", "status", "--short"], {"text": True, "stdout": subprocess.PIPE})])


@pytest.mark.parametrize("returncode, named, registered", [
    (0, "4242", True),
    (128, "4242", False),
    (0, "other", False),
])
def test_is_registered_worktree_holds_only_when_git_names_the_issues_worktree_as_its_top_level(
        common, main_tree, monkeypatch, returncode, named, registered):
    monkeypatch.setattr(importlib.import_module("pinned_scripts"), "cloud_root", lambda: False)
    run_wt = str(main_tree / ".tdd" / "wt" / "4242")
    calls = git_answering(monkeypatch, returncode, str(main_tree / ".tdd" / "wt" / named) + "\n")

    assert common.is_registered_worktree("4242") is registered
    assert [argv for argv, _ in calls] == [["git", "-C", run_wt, "rev-parse", "--show-toplevel"]]


def test_is_registered_worktree_in_a_cloud_root_session_has_git_trust_the_worktree_without_changing_the_environment(
        common, main_tree, monkeypatch):
    monkeypatch.setattr(importlib.import_module("pinned_scripts"), "cloud_root", lambda: True)
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)
    run_wt = str(main_tree / ".tdd" / "wt" / "4242")
    calls = git_answering(monkeypatch, 0, run_wt + "\n")
    before = dict(os.environ)

    common.is_registered_worktree("4242")

    env = calls[0][1]["env"]
    assert (env["GIT_CONFIG_COUNT"], env["GIT_CONFIG_KEY_0"], env["GIT_CONFIG_VALUE_0"]) == (
        "1", "safe.directory", run_wt)
    assert dict(os.environ) == before


def test_conductor_common_never_imports_run_conductor():
    tree = ast.parse((SCRIPTS / "veri" / "conductor_common.py").read_text())
    imported = [alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names]
    imported += [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]

    assert [name for name in imported if "run_conductor" in name] == []

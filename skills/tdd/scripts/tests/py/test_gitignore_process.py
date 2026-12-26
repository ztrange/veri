"""The repository's .gitignore admits exactly the .tdd/ kinds veri commits (PRD 025.10)."""
import importlib
import subprocess

import pytest

from conftest import SCRIPTS

GITIGNORE = SCRIPTS.parents[2] / ".gitignore"
IGNORED = (".tdd/issue-1-pr-body.md", ".tdd/issue-1-spec.md", ".tdd/issue-1-pairs.md", ".tdd/issue-1-mutations.md",
           ".tdd/events.jsonl")
COMMITTED = (".tdd/issue-1.md", ".tdd/issue-1-added.md", ".tdd/issue-1-refactor-owed.md", ".tdd/issue-1-metrics.md")


@pytest.mark.process("git")
def test_4048_check_ignore_ignores_run_state_and_admits_the_four_committed_kinds(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    (tmp_path / ".gitignore").write_bytes(GITIGNORE.read_bytes())
    answer = subprocess.run(["git", "-C", str(tmp_path), "check-ignore", "--no-index", *IGNORED, *COMMITTED],
                            stdout=subprocess.PIPE, text=True)

    assert answer.stdout.splitlines() == list(IGNORED)


@pytest.mark.process("git")
def test_6314_the_file_a_push_remembers_its_pointer_comment_in_is_ignored_by_the_repositorys_gitignore(
        tmp_path, monkeypatch):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    (tmp_path / ".gitignore").write_bytes(GITIGNORE.read_bytes())
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda issue: [])
    monkeypatch.setattr(github, "gh_comment_post", lambda issue, body: '{"id": 100}')

    importlib.import_module("veri.pointer_comment").write("7", pushed_at="2001-02-03T04:05:06+00:00")

    answer = subprocess.run(["git", "check-ignore", ".tdd/issue-7-pointer-comment"], stdout=subprocess.PIPE, text=True)
    assert ((tmp_path / ".tdd" / "issue-7-pointer-comment").is_file(), answer.stdout.splitlines()) == (
        True, [".tdd/issue-7-pointer-comment"])

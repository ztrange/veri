"""In-process cases for veri/github.py: where the gh login and kept answers live in and outside a run's worktree."""
import importlib
import importlib.util
import json

import pytest

from gh_login import new_process


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_6334_outside_a_runs_worktree_the_gh_login_is_kept_in_the_process_only_and_a_new_process_asks_again(
        fake_processes, monkeypatch, tmp_path):
    author_trust = importlib.import_module("veri.author_trust")
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    (main / ".tdd").mkdir()
    monkeypatch.chdir(main)
    fake = fake_processes.answers({"gh api user": (0, '{"login": "veri-bot"}', "")})
    mine = {"author_association": "NONE", "user": {"login": "veri-bot"}}

    first_process = [author_trust.trusted_comment(mine), author_trust.trusted_comment(mine)]
    reads_by_first_process = fake.calls.count("gh api user")
    new_process()
    second_process = author_trust.trusted_comment(mine)

    assert (first_process, reads_by_first_process, second_process, fake.calls.count("gh api user"),
            [path for path in main.rglob("*") if path.is_file()]) == ([True, True], 1, True, 2, [])


def test_6334_in_a_runs_worktree_a_gh_login_read_gh_does_not_answer_is_not_kept_and_the_next_process_asks_again(
        fake_processes, monkeypatch, tmp_path):
    author_trust = importlib.import_module("veri.author_trust")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    monkeypatch.chdir(run)
    mine = {"author_association": "NONE", "user": {"login": "veri-bot"}}
    unanswered = fake_processes.answers({"gh api user": (1, "", "HTTP 502")})

    first_process = author_trust.trusted_comment(mine)
    new_process()
    answered = fake_processes.answers({"gh api user": (0, '{"login": "veri-bot"}', "")})
    second_process = author_trust.trusted_comment(mine)

    assert (first_process, unanswered.calls.count("gh api user"),
            second_process, answered.calls.count("gh api user")) == (False, 1, True, 1)


def test_6334_issue_comments_not_asked_to_keep_its_answers_writes_no_file_in_a_runs_worktree_and_a_new_process_reads_plainly(
        github, fake_processes, monkeypatch, tmp_path):
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    monkeypatch.chdir(run)
    monkeypatch.setattr(github, "_TAGGED", {})
    body = '[{"id":1,"body":"hello"}]'

    def gh(line, **kwargs):
        head = 'HTTP/2.0 200 OK\nEtag: W/"abc"\n\n' if " -i " in line else ""
        return (0, head + body, "")
    fake = fake_processes.answers({"gh api -i ": gh}, default=gh)

    first_process = github.issue_comments(7)
    github._TAGGED.clear()
    second_process = github.issue_comments(7)

    plain = ["gh", "api", "repos/{owner}/{repo}/issues/7/comments?per_page=100&page=1"]
    assert (first_process, second_process, fake.argvs, [path for path in (tmp_path / "main").rglob("*") if path.is_file()]) == (
        json.loads(body), json.loads(body), [plain, plain], [run / ".git"])

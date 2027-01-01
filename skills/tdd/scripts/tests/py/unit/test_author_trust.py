"""In-process cases for veri/author_trust.py, whose comments and issues veri trusts."""
import importlib
import subprocess

import pytest

from gh_login import answer_user


@pytest.fixture
def author_trust(monkeypatch):
    module = importlib.import_module("veri.author_trust")
    monkeypatch.setattr(module, "_TRUSTING_LOGIN", {})
    return module


def run_worktree(tmp_path):
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    return run


def comment(association="NONE", login="veri-bot"):
    return {"author_association": association, "user": {"login": login}}


def test_authenticated_login_reads_gh_api_through_the_github_module(author_trust, monkeypatch, tmp_path):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    asked = []

    def gh_api(path, stderr=None):
        asked.append((path, stderr))
        return subprocess.CompletedProcess([], 0, '{"login": "veri-bot"}', "")
    monkeypatch.setattr(importlib.import_module("github"), "gh_api", gh_api)

    assert (author_trust.login_once_per_run(), asked) == ("veri-bot", [("user", subprocess.PIPE)])


@pytest.mark.parametrize("answer, detail", [
    ((1, "", "HTTP 502"), "HTTP 502"),
    ((1, '{"login": "veri-bot"}', ""), "gh api user named no login"),
    ((0, "{}", ""), "gh api user named no login"),
    ((0, "not json", ""), "gh api user named no login"),
    ((0, "[]", ""), "gh api user named no login"),
])
def test_authenticated_login_without_a_login_raises_no_answer_with_ghs_stderr(
        author_trust, fake_processes, monkeypatch, tmp_path, answer, detail):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"gh api user": answer})

    with pytest.raises(importlib.import_module("github").NoAnswer) as refused:
        author_trust.login_once_per_run()

    assert refused.value.args == ("", detail)


def test_the_trusted_associations_count_member_for_issues_only(author_trust):
    assert (author_trust.TRUSTED_ASSOCIATIONS, author_trust.ISSUE_AUTHOR_ASSOCIATIONS) == (
        ("OWNER", "COLLABORATOR"), ("OWNER", "MEMBER", "COLLABORATOR"))


@pytest.mark.parametrize("record, association", [
    ({"author_association": "MEMBER"}, "MEMBER"),
    ({"author_association": ""}, "unknown"),
    ({"author_association": 1}, "unknown"),
    ({}, "unknown"),
    (None, "unknown"),
])
def test_author_association_answers_unknown_for_one_it_cannot_read(author_trust, record, association):
    assert author_trust.author_association(record) == association


def test_trusted_author_decides_by_the_associations_given(author_trust):
    member = {"author_association": "MEMBER"}

    assert (author_trust.trusted_author({"author_association": "OWNER"}), author_trust.trusted_author(member),
            author_trust.trusted_author(member, author_trust.ISSUE_AUTHOR_ASSOCIATIONS),
            author_trust.trusted_author({})) == (True, False, True, False)


def test_login_record_is_none_outside_a_runs_worktree(author_trust, monkeypatch, tmp_path):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)

    assert author_trust._login_record() is None


def test_login_record_names_the_runs_gh_login_file(author_trust, fake_processes, monkeypatch, tmp_path):
    run = run_worktree(tmp_path)
    (run / ".tdd" / "issue-7-gh-login").write_text("recorded-bot")
    monkeypatch.chdir(run)
    fake_processes.answers({"gh api user": (0, '{"login": "veri-bot"}', "")})

    assert author_trust.login_once_per_run() == "recorded-bot"


def test_login_once_per_run_keeps_the_login_in_the_runs_record(author_trust, fake_processes, monkeypatch, tmp_path):
    run = run_worktree(tmp_path)
    monkeypatch.chdir(run)
    fake = fake_processes.answers({"gh api user": (0, '{"login": "veri-bot"}', "")})

    logins = [author_trust.login_once_per_run(), author_trust.login_once_per_run()]

    assert (logins, fake.calls.count("gh api user"), (run / ".tdd" / "issue-7-gh-login").read_text()) == (
        ["veri-bot", "veri-bot"], 1, "veri-bot")


def test_login_once_per_run_keeps_nothing_when_gh_gives_no_login(author_trust, fake_processes, monkeypatch, tmp_path):
    run = run_worktree(tmp_path)
    monkeypatch.chdir(run)
    fake_processes.answers({"gh api user": (1, "", "HTTP 502")})

    with pytest.raises(importlib.import_module("github").NoAnswer):
        author_trust.login_once_per_run()

    assert not (run / ".tdd" / "issue-7-gh-login").exists()


def test_trusting_login_keeps_an_answer_but_not_a_failed_read(author_trust, fake_processes, monkeypatch, tmp_path):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    unanswered = fake_processes.answers({"gh api user": (1, "", "HTTP 502")})
    first = author_trust.trusted_comment(comment())
    answered = fake_processes.answers({"gh api user": (0, '{"login": "veri-bot"}', "")})

    later = [author_trust.trusted_comment(comment()), author_trust.trusted_comment(comment())]

    assert (first, unanswered.calls.count("gh api user"), later, answered.calls.count("gh api user")) == (
        False, 1, [True, True], 1)


@pytest.mark.parametrize("record, trusted", [
    (comment("OWNER", "someone"), True),
    (comment("COLLABORATOR", "someone"), True),
    (comment("MEMBER", "someone"), False),
    (comment("NONE", "veri-bot"), True),
    (comment("NONE", "someone"), False),
    ({"author_association": "OWNER"}, False),
    ({"author_association": "OWNER", "user": None}, False),
    (comment("OWNER", ""), False),
    (None, False),
])
def test_trusted_comment_trusts_by_association_or_the_authenticated_login(author_trust, monkeypatch, tmp_path, record, trusted):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    answer_user(monkeypatch, "veri-bot")

    assert author_trust.trusted_comment(record) is trusted

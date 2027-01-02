"""In-process cases for veri/github.py: gh_issue_edit, gh_issue_create and gh_issue_comment."""
import importlib
import importlib.util

import pytest
from github_support import fake_gh, inheriting


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_gh_issue_edit_patches_the_issue_body_from_the_file_and_answers_nothing_of_its_stdout(fake_processes, monkeypatch, capsys, github):
    patch = ("gh", "api", "-X", "PATCH", "repos/{owner}/{repo}/issues/60", "-F", "body=@/tmp/body.md")
    fake = fake_processes.answers({}, default=inheriting({patch: (0, '{"number":60,"body":"New body."}\n', "")}))

    answer = github.gh_issue_edit("60", "/tmp/body.md")

    assert answer is None
    assert fake.argvs == [list(patch)]
    assert capsys.readouterr().out == ""


def test_gh_issue_edit_is_a_no_answer_with_gh_stderr_passed_through_when_the_patch_fails(fake_processes, monkeypatch, capsys, github):
    patch = ("gh", "api", "-X", "PATCH", "repos/{owner}/{repo}/issues/60", "-F", "body=@/tmp/body.md")
    refusal = "gh: HTTP 502: Bad Gateway (https://api.github.com/repos/o/r/issues/60)\n"
    fake = fake_processes.answers({}, default=inheriting({patch: (1, "", refusal)}))

    with pytest.raises(github.NoAnswer):
        github.gh_issue_edit("60", "/tmp/body.md")

    assert fake.argvs == [list(patch)]
    assert capsys.readouterr().err == refusal


def test_gh_issue_create_runs_only_the_rest_create_call_and_answers_its_stdout(fake_processes, monkeypatch, github):
    create = ("gh", "api", "repos/{owner}/{repo}/issues", "-f", "title=T", "-f", "body=B", "-q", ".html_url")
    fake = fake_gh(fake_processes, {
        create: (0, "https://github.com/o/r/issues/61\n", ""),
    })

    answer = github.gh_issue_create("T", "B")

    assert answer == "https://github.com/o/r/issues/61\n"
    assert fake.argvs == [list(create)]


def test_gh_issue_create_sends_each_label_as_a_labels_array_field_after_title_and_body(fake_processes, monkeypatch, github):
    create = ("gh", "api", "repos/{owner}/{repo}/issues", "-f", "title=T", "-f", "body=B",
              "-f", "labels[]=ready-for-agent", "-f", "labels[]=filed-by:x", "-q", ".html_url")
    fake = fake_gh(fake_processes, {
        create: (0, "https://github.com/o/r/issues/62\n", ""),
    })

    answer = github.gh_issue_create("T", "B", "ready-for-agent", "filed-by:x")

    assert answer == "https://github.com/o/r/issues/62\n"
    assert fake.argvs == [list(create)]


def test_gh_issue_comment_asks_gh_for_the_html_url_alone_and_answers_it_not_the_whole_comment_json(fake_processes, monkeypatch, github):
    url = "https://github.com/o/r/issues/7#issuecomment-99"
    post = ("gh", "api", "repos/{owner}/{repo}/issues/7/comments", "-f", "body=B")
    fake_gh(fake_processes, {
        post + ("-q", ".html_url"): (0, url + "\n", ""),
        post: (0, '{"id":99,"html_url":"%s","body":"B"}\n' % url, ""),
    })

    answer = github.gh_issue_comment("7", "B")

    assert answer == url + "\n"


def test_gh_issue_create_is_a_no_answer_with_gh_stderr_passed_through_when_the_create_fails(fake_processes, monkeypatch, capsys, github):
    create = ("gh", "api", "repos/{owner}/{repo}/issues", "-f", "title=T", "-f", "body=B", "-q", ".html_url")
    refusal = "gh: HTTP 422: Validation Failed (https://api.github.com/repos/o/r/issues)\n"
    fake = fake_processes.answers({}, default=inheriting({create: (1, "", refusal)}))

    with pytest.raises(github.NoAnswer):
        github.gh_issue_create("T", "B")

    assert fake.argvs == [list(create)]
    assert capsys.readouterr().err == refusal

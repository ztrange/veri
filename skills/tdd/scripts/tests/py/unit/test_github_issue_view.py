"""In-process cases for veri/github.py: gh_issue_view on its GraphQL and REST routes."""
import importlib
import importlib.util

import pytest
from github_support import fake_gh, full_page, inheriting


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_gh_issue_view_answers_the_gh_issue_view_body_and_makes_no_gh_api_call_when_it_succeeds(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (0, "## What to build\n\nA thing.\n", ""),
    })

    answer = github.gh_issue_view("60", "body")

    assert answer == "## What to build\n\nA thing.\n"
    assert fake.argvs == [["gh", "issue", "view", "60", "--json", "body", "-q", ".body"]]


def test_gh_issue_view_answers_the_gh_issue_view_title_and_makes_no_gh_api_call_when_it_succeeds(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "title", "-q", ".title"): (0, "A run's journal names its issue\n", ""),
    })

    answer = github.gh_issue_view("60", "title")

    assert answer == "A run's journal names its issue\n"
    assert fake.argvs == [["gh", "issue", "view", "60", "--json", "title", "-q", ".title"]]


def test_rest_gh_issue_view_answers_the_rest_title_for_title(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    fake = fake_gh(fake_processes, {
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"title":"A run\'s journal names its issue","body":"A thing.","labels":[]}\n', ""),
    })

    answer = github.gh_issue_view("60", "title")

    assert answer == "A run's journal names its issue\n"
    assert fake.argvs == [["gh", "api", "repos/{owner}/{repo}/issues/60"]]


def test_graphql_gh_issue_view_answers_the_gh_issue_view_state_for_state_issue_5537(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "state", "-q", ".state"): (0, "CLOSED\n", ""),
    })

    answer = github.gh_issue_view("60", "state")

    assert answer == "CLOSED\n"
    assert fake.argvs == [["gh", "issue", "view", "60", "--json", "state", "-q", ".state"]]


def test_rest_gh_issue_view_answers_the_rest_state_for_state_issue_5537(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    fake = fake_gh(fake_processes, {
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"state":"closed","title":"t","body":"A thing.","labels":[]}\n', ""),
    })

    answer = github.gh_issue_view("60", "state")

    assert answer == "closed\n"
    assert fake.argvs == [["gh", "api", "repos/{owner}/{repo}/issues/60"]]


def test_gh_issue_view_answers_the_gh_issue_view_label_names_and_makes_no_gh_api_call_when_it_succeeds(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "labels", "-q", ".labels[].name"): (0, "bug\nready-for-agent\n", ""),
    })

    answer = github.gh_issue_view("60", "labels")

    assert answer == "bug\nready-for-agent\n"
    assert fake.argvs == [["gh", "issue", "view", "60", "--json", "labels", "-q", ".labels[].name"]]


def test_gh_issue_view_answers_the_rest_body_and_drops_the_graphql_stderr_when_gh_issue_view_fails(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    refusal = "GraphQL: Resource not accessible by integration\n"
    answers = {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (1, "", refusal),
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"body":"## What to build\\n\\nA thing.","labels":[]}\n', ""),
    }
    fake = fake_processes.answers({}, default=inheriting(answers))

    answer = github.gh_issue_view("60", "body")

    assert answer == "## What to build\n\nA thing.\n"
    assert fake.argvs == [
        ["gh", "issue", "view", "60", "--json", "body", "-q", ".body"],
        ["gh", "api", "repos/{owner}/{repo}/issues/60"],
    ]
    assert capsys.readouterr().err == ""


def test_gh_issue_view_answers_an_empty_body_from_the_rest_route_when_the_issue_body_is_null(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (1, "", ""),
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"body":null,"labels":[]}\n', ""),
    })

    answer = github.gh_issue_view("60", "body")

    assert answer == "\n"
    assert fake.argvs == [
        ["gh", "issue", "view", "60", "--json", "body", "-q", ".body"],
        ["gh", "api", "repos/{owner}/{repo}/issues/60"],
    ]


def test_gh_issue_view_answers_the_label_names_one_per_line_from_the_rest_route_for_labels(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "labels", "-q", ".labels[].name"): (1, "", ""),
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"body":"A thing.","labels":[{"name":"bug"},{"name":"ready-for-agent"}]}\n', ""),
    })

    answer = github.gh_issue_view("60", "labels")

    assert answer == "bug\nready-for-agent\n"
    assert fake.argvs == [
        ["gh", "issue", "view", "60", "--json", "labels", "-q", ".labels[].name"],
        ["gh", "api", "repos/{owner}/{repo}/issues/60"],
    ]


def test_gh_issue_view_answers_the_comment_bodies_of_every_page_for_comments_issue_3687(fake_processes, monkeypatch, github):
    base = "repos/{owner}/{repo}/issues/3241/comments"
    fake = fake_gh(fake_processes, {
        ("gh", "api", base + "?page=1"): (0, full_page({"body": "first comment"}, key="body"), ""),
        ("gh", "api", base + "?page=2"): (0, '[{"body":"### \u26d4 Preflight refused\\n\\nwhy"}]\n', ""),
        ("gh", "api", base + "?page=3"): (0, "[]\n", ""),
    })

    answer = github.gh_issue_view("3241", "comments")

    assert "### \u26d4 Preflight refused" in answer
    assert "first comment" in answer
    assert fake.argvs


def test_graphql_gh_issue_view_answers_the_comment_bodies_of_every_page_not_the_label_names_for_comments_issue_3687(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    base = "repos/{owner}/{repo}/issues/3241/comments"
    fake_gh(fake_processes, {
        ("gh", "issue", "view", "3241", "--json", "comments", "-q", ".labels[].name"): (0, "taken:mu\n", ""),
        ("gh", "api", base + "?page=1"): (0, full_page({"body": "first comment"}, key="body"), ""),
        ("gh", "api", base + "?page=2"): (0, '[{"body":"### \u26d4 Preflight refused\\n\\nwhy"}]\n', ""),
        ("gh", "api", base + "?page=3"): (0, "[]\n", ""),
    })

    answer = github.gh_issue_view("3241", "comments")

    assert "### \u26d4 Preflight refused" in answer
    assert "first comment" in answer


def test_rest_gh_issue_view_with_an_unknown_field_is_a_no_answer_not_the_issue_body_issue_3687(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    fake_gh(fake_processes, {
        ("gh", "api", "repos/{owner}/{repo}/issues/3241"): (
            0, '{"number":3241,"body":"## Problem","labels":[{"name":"taken:mu"}]}\n', ""),
    })

    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("3241", "assignees")


def test_graphql_gh_issue_view_with_an_unknown_field_is_a_no_answer_not_the_label_names_issue_3687(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    fake_gh(fake_processes, {
        ("gh", "issue", "view", "3241", "--json", "assignees", "-q", ".labels[].name"): (0, "taken:mu\n", ""),
    })

    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("3241", "assignees")


def test_gh_issue_view_for_comments_is_a_no_answer_not_a_json_decode_error_when_a_comments_page_fails_issue_3687(fake_processes, monkeypatch, github):
    base = "repos/{owner}/{repo}/issues/3241/comments"
    fake_gh(fake_processes, {
        ("gh", "api", base + "?page=1"): (0, full_page({"body": "first comment"}, key="body"), ""),
        ("gh", "api", base + "?page=2"): (1, "", "gh: HTTP 502: Bad Gateway\n"),
    })

    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("3241", "comments")


def test_gh_issue_view_is_a_no_answer_with_the_rest_stderr_then_the_json_decode_line_when_both_routes_fail_with_an_empty_rest_stdout(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    graphql_refusal = "GraphQL: Resource not accessible by integration\n"
    rest_refusal = "gh: HTTP 502: Bad Gateway (https://api.github.com/repos/o/r/issues/60)\n"
    decode_line = "json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)\n"
    answers = {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (1, "", graphql_refusal),
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (1, "", rest_refusal),
    }
    fake = fake_processes.answers({}, default=inheriting(answers))

    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("60", "body")

    assert fake.argvs == [
        ["gh", "issue", "view", "60", "--json", "body", "-q", ".body"],
        ["gh", "api", "repos/{owner}/{repo}/issues/60"],
    ]
    assert capsys.readouterr().err == rest_refusal + decode_line


def test_gh_issue_view_is_a_no_answer_with_the_json_decode_line_when_gh_api_exits_0_with_a_non_json_stdout(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (1, "", ""),
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (0, "<html>Bad Gateway</html>\n", ""),
    })

    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("60", "body")

    assert capsys.readouterr().err == "json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)\n"


def test_gh_issue_view_is_a_no_answer_with_no_json_decode_line_when_gh_api_exits_non_zero_with_a_json_stdout(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (1, "", ""),
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            1, '{"message":"Not Found","documentation_url":"https://docs.github.com/rest","status":"404"}\n', ""),
    })

    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("60", "body")

    assert capsys.readouterr().err == ""

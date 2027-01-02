"""In-process cases for veri/github.py: VERI_GH_DRIVER and VERI_GH_JSON choosing the route a read takes."""
import importlib
import importlib.util
import os
import sys

import pytest
from github_support import fake_gh, inheriting, unsized_argvs
from veri import github_ready


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_gh_json_answers_the_rest_pages_when_veri_gh_json_is_unset_and_no_gh_args_are_given(fake_processes, monkeypatch, github):
    path = "repos/{owner}/{repo}/issues"
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    fake = fake_gh(fake_processes, {
        ("gh", "api", path + "?page=1"): (0, '[{"number":4}]\n', ""),
        ("gh", "api", path + "?page=2"): (0, "[]\n", ""),
    })

    answer = github.gh_json("issues.json", path)

    assert answer == '[{"number":4}]'
    calls = unsized_argvs(fake)
    assert calls[:1] == [["gh", "api", path + "?page=1"]]
    assert calls[1:] in ([], [["gh", "api", path + "?page=2"]])


def test_gh_json_answers_the_gh_list_answer_when_veri_gh_json_is_unset_and_gh_args_are_given(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    path = "repos/{owner}/{repo}/pulls?state=open"
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    fake = fake_gh(fake_processes, {
        ("gh", "pr", "list", "--json", "number"): (0, '[{"number":7},{"number":9}]', ""),
    })

    answer = github.gh_json("prs.json", path, "pr", "list", "--json", "number")

    assert answer == '[{"number":7},{"number":9}]'
    assert fake.argvs == [["gh", "pr", "list", "--json", "number"]]


def test_with_veri_gh_driver_unset_the_graphql_route_reads_run_only_their_rest_call_and_a_rest_failure_is_a_no_answer(fake_processes, monkeypatch, github):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    path = "repos/{owner}/{repo}/pulls?state=open"
    fake = fake_gh(fake_processes, {
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"body":"A thing.","labels":[]}\n', ""),
        ("gh", "api", path + "&page=1"): (0, '[{"number":7}]\n', ""),
        ("gh", "api", path + "&page=2"): (0, "[]\n", ""),
        ("gh", "api", "repos/{owner}/{repo}/issues/61"): (1, "", ""),
    })

    assert github.gh_issue_view("60", "body") == "A thing.\n"
    assert github.gh_list(path, "pr", "list", "--json", "number") == '[{"number":7}]'
    assert github.gh_json("prs.json", path, "pr", "list", "--json", "number") == '[{"number":7}]'
    with pytest.raises(github.NoAnswer):
        github.gh_issue_view("61", "body")

    empty_page = ["gh", "api", path + "&page=2"]
    assert [call for call in unsized_argvs(fake) if call != empty_page] == [
        ["gh", "api", "repos/{owner}/{repo}/issues/60"],
        ["gh", "api", path + "&page=1"],
        ["gh", "api", path + "&page=1"],
        ["gh", "api", "repos/{owner}/{repo}/issues/61"],
    ]


def test_with_veri_gh_driver_rest_the_graphql_route_reads_run_only_rest_and_a_rest_failure_is_a_no_answer_with_gh_api_stderr(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    path = "repos/{owner}/{repo}/pulls?state=open"
    broken = "repos/{owner}/{repo}/issues?state=open"
    refusal = "gh: HTTP 502: Bad Gateway\n"
    answers = {
        ("gh", "api", "repos/{owner}/{repo}/issues/60"): (
            0, '{"number":60,"body":"A thing.","labels":[]}\n', ""),
        ("gh", "api", path + "&page=1"): (0, '[{"number":7}]\n', ""),
        ("gh", "api", path + "&page=2"): (0, "[]\n", ""),
        ("gh", "api", "repos/{owner}/{repo}/issues/61"): (1, "", refusal),
        ("gh", "api", broken + "&page=1"): (1, "", refusal),
    }
    fake = fake_processes.answers({}, default=inheriting(answers))

    assert github.gh_issue_view("60", "body") == "A thing.\n"
    assert github.gh_list(path, "pr", "list", "--json", "number") == '[{"number":7}]'
    assert github.gh_json("prs.json", path, "pr", "list", "--json", "number") == '[{"number":7}]'
    capsys.readouterr()
    errs = []
    for read in (lambda: github.gh_issue_view("61", "body"),
                 lambda: github.gh_list(broken, "issue", "list", "--json", "number"),
                 lambda: github.gh_json("issues.json", broken, "issue", "list", "--json", "number")):
        with pytest.raises(github.NoAnswer):
            read()
        errs.append(capsys.readouterr().err)

    assert [call for call in fake.argvs if call[1] != "api"] == []
    assert [err.startswith(refusal) for err in errs] == [True, True, True]


def test_with_veri_gh_driver_graphql_the_graphql_route_reads_answer_graphql_stdout_and_a_graphql_failure_is_a_no_answer_with_no_gh_api_call(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    path = "repos/{owner}/{repo}/pulls?state=open"
    fake = fake_gh(fake_processes, {
        ("gh", "issue", "view", "60", "--json", "body", "-q", ".body"): (0, "A thing.\n", ""),
        ("gh", "pr", "list", "--json", "number"): (0, '[{"number":7}]', ""),
        ("gh", "issue", "view", "61", "--json", "body", "-q", ".body"): (1, "", ""),
        ("gh", "issue", "list", "--json", "number"): (1, "", ""),
    })

    assert github.gh_issue_view("60", "body") == "A thing.\n"
    assert github.gh_list(path, "pr", "list", "--json", "number") == '[{"number":7}]'
    assert github.gh_json("prs.json", path, "pr", "list", "--json", "number") == '[{"number":7}]'
    for read in (lambda: github.gh_issue_view("61", "body"),
                 lambda: github.gh_list(path, "issue", "list", "--json", "number"),
                 lambda: github.gh_json("issues.json", path, "issue", "list", "--json", "number")):
        with pytest.raises(github.NoAnswer):
            read()

    assert [call for call in fake.argvs if call[1] == "api"] == []


def test_the_rest_only_operations_run_their_rest_call_and_no_graphql_call_under_each_veri_gh_driver(fake_processes, monkeypatch, github):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    path = "repos/{owner}/{repo}/issues"
    patch = ("gh", "api", "-X", "PATCH", path + "/60", "-F", "body=@/tmp/body.md")
    create = ("gh", "api", path, "-f", "title=T", "-f", "body=B", "-q", ".html_url")
    fake = fake_gh(fake_processes, {
        patch: (0, "", ""),
        create: (0, "https://github.com/o/r/issues/61\n", ""),
        ("gh", "api", path + "?page=1"): (0, '[{"number":4}]\n', ""),
        ("gh", "api", path + "?page=2"): (0, "[]\n", ""),
    })
    operations = (lambda: github.gh_issue_edit("60", "/tmp/body.md"),
                  lambda: github.gh_issue_create("T", "B"),
                  lambda: github.gh_rest_list(path),
                  lambda: github.gh_json("issues.json", path))
    observed = {}
    for driver in (None, "auto", "rest", "graphql"):
        if driver is None:
            monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
        else:
            monkeypatch.setenv("VERI_GH_DRIVER", driver)
        del fake.seen[:]
        answers = []
        for operation in operations:
            try:
                answers.append(operation())
            except Exception as error:
                answers.append(type(error).__name__)
        empty_page = ["gh", "api", path + "?page=2"]
        observed[driver] = (answers, [call for call in unsized_argvs(fake) if call != empty_page])

    pages = [["gh", "api", path + "?page=1"]]
    expected = ([None, "https://github.com/o/r/issues/61\n", '[{"number":4}]', '[{"number":4}]'],
                [list(patch), list(create)] + pages + pages)
    assert observed == {driver: expected for driver in (None, "auto", "rest", "graphql")}


def test_with_veri_gh_json_set_gh_json_answers_the_fixture_file_contents_and_starts_no_process_under_each_veri_gh_driver(fake_processes, monkeypatch, tmp_path, github):
    fixture = '[{"number":7,"title":"A thing"}]\n'
    (tmp_path / "prs.json").write_text(fixture)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake = fake_gh(fake_processes, {})
    path = "repos/{owner}/{repo}/pulls?state=open"
    observed = {}
    for driver in (None, "auto", "rest", "graphql"):
        if driver is None:
            monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
        else:
            monkeypatch.setenv("VERI_GH_DRIVER", driver)
        del fake.seen[:]
        answers = []
        for args in ((), ("pr", "list", "--json", "number,title")):
            try:
                answers.append(github.gh_json("prs.json", path, *args))
            except Exception as error:
                answers.append(type(error).__name__)
        observed[driver] = (answers, list(fake.argvs))

    assert observed == {driver: ([fixture, fixture], []) for driver in (None, "auto", "rest", "graphql")}


def test_with_veri_gh_driver_empty_or_unknown_every_public_function_starts_no_gh_process_and_is_a_no_answer_naming_the_variable_and_value(fake_processes, monkeypatch, capsys):
    fake = fake_gh(fake_processes, {})
    reads = []

    class RecordingEnviron(dict):
        def get(self, key, default=None):
            reads.append(key)
            return dict.get(self, key, default)

        def __getitem__(self, key):
            reads.append(key)
            return dict.__getitem__(self, key)

    environ = RecordingEnviron(os.environ)
    environ.pop("VERI_GH_JSON", None)
    environ["VERI_GH_DRIVER"] = "gql"
    monkeypatch.setattr(os, "environ", environ)
    monkeypatch.delitem(sys.modules, "veri.github", raising=False)
    monkeypatch.delattr(importlib.import_module("veri"), "github", raising=False)

    import veri.github as github

    assert (reads, fake.argvs, capsys.readouterr().err) == ([], [], "")

    path = "repos/{owner}/{repo}/issues"
    operations = (lambda: github.gh_rest_list(path),
                  lambda: github.gh_list(path, "issue", "list", "--json", "number"),
                  lambda: github.gh_json("issues.json", path, "issue", "list", "--json", "number"),
                  lambda: github.gh_json("issues.json", path),
                  lambda: github.gh_issue_view("60", "body"),
                  lambda: github.gh_issue_edit("60", "/tmp/body.md"),
                  lambda: github.gh_issue_create("T", "B"))
    observed = {}
    for driver in ("", "REST", "gql"):
        environ["VERI_GH_DRIVER"] = driver
        outcomes = []
        for operation in operations:
            del fake.seen[:]
            try:
                operation()
                outcome = "answered"
            except Exception as error:
                outcome = type(error).__name__
            err = capsys.readouterr().err
            outcomes.append((outcome, list(fake.argvs), err.count("\n"),
                             "VERI_GH_DRIVER" in err, "'%s'" % driver in err))
        observed[driver] = outcomes

    refused = [("NoAnswer", [], 1, True, True)] * len(operations)
    assert observed == {driver: refused for driver in ("", "REST", "gql")}


def test_gh_pr_ready_reads_an_empty_veri_gh_driver_as_empty_and_refuses_it_not_as_the_default_rest(monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "")

    with pytest.raises(github.NoAnswer):
        github_ready.gh_pr_ready("12")

    assert capsys.readouterr().err == "VERI_GH_DRIVER is '': expected auto, rest or graphql\n"


@pytest.mark.parametrize("driver", ["rest", "graphql", "auto"])
def test_gh_json_page_with_no_gh_args_reads_the_path_through_gh_api_never_running_bare_gh_under_each_driver_3991(
        fake_processes, monkeypatch, github, driver):
    monkeypatch.setenv("VERI_GH_DRIVER", driver)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    path = "repos/o/r/issues/1/comments"
    fake = fake_gh(fake_processes, {("gh", "api", path): (0, '[{"body": "x"}]', "")})

    page = github.gh_json_page("", path)

    assert (page, fake.argvs) == ('[{"body": "x"}]', [["gh", "api", path]])

"""In-process cases for veri/github_adapters.py, called directly with scripted GhCalls."""
import importlib
import json
import subprocess

import pytest


@pytest.fixture
def adapters():
    return importlib.import_module("veri.github_adapters")


def ran(stdout="", returncode=0, stderr=""):
    return subprocess.CompletedProcess(["gh"], returncode, stdout, stderr)


class Gh:
    """A GhCalls whose members record (name, *args) in <made> and answer from <answers>, one list per name."""

    def __init__(self, adapters, **answers):
        self.made = []
        self.answers = answers
        self.calls = adapters.GhCalls(
            run_gh=lambda *args, stderr=None: self.answer("run_gh", *args),
            gh_api_tagged=lambda path, stderr=None: self.answer("gh_api_tagged", path),
            api_said=self.api_said,
            pages=lambda path, reader=None: self.pages(path, reader),
            echoed_api=lambda *args: self.answer("echoed_api", *args),
            retry_refused=lambda call, stream: call(),
            comments=lambda number: self.answer("comments", number))

    def answer(self, name, *args):
        self.made.append((name, *args))
        return self.answers[name].pop(0)

    def api_said(self, path, reader=None):
        if reader:
            return reader(path)
        return self.answer("api_said", path)

    def pages(self, path, reader):
        self.made.append(("pages", path, reader))
        yield from self.answers["pages"]


@pytest.mark.parametrize("driver, name", [(None, "RestOnlyAdapter"), ("auto", "FallbackAdapter"),
                                          ("rest", "RestOnlyAdapter"), ("graphql", "GraphQLOnlyAdapter")])
def test_select_picks_the_adapter_veri_gh_driver_names_and_hands_it_the_calls_6472(monkeypatch, adapters, driver, name):
    if driver:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    calls = Gh(adapters).calls

    chosen = adapters.select("list", calls)

    assert type(chosen) is getattr(adapters, name)
    assert chosen.calls is calls


def test_select_answers_a_json_read_from_the_veri_gh_json_directory_and_no_other_operation_6472(monkeypatch, tmp_path, adapters):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    (tmp_path / "prs.json").write_text("[1]\n")
    calls = Gh(adapters).calls

    fixture = adapters.select("json", calls)

    assert type(fixture) is adapters.FixtureAdapter
    assert fixture.json("prs.json", "unread", "unread") == "[1]\n"
    assert fixture.page("prs.json", "unread") == "[1]\n"
    assert type(adapters.select("list", calls)) is adapters.RestOnlyAdapter


def test_select_refuses_an_unknown_driver_with_a_stderr_line_and_no_answer_6472(monkeypatch, capsys, adapters):
    monkeypatch.setenv("VERI_GH_DRIVER", "soap")

    with pytest.raises(adapters.NoAnswer) as raised:
        adapters.select("list", Gh(adapters).calls)

    assert (raised.value.answer, raised.value.detail) == ("", "")
    assert capsys.readouterr().err == "VERI_GH_DRIVER is 'soap': expected auto, rest or graphql\n"


def test_graphql_adapter_answers_ghs_stdout_and_raises_its_stderr_when_gh_fails_6472(adapters):
    gh = Gh(adapters, run_gh=[ran("out\n"), ran(returncode=1, stderr="boom\n")])
    adapter = adapters.GraphQLAdapter(gh.calls)

    assert adapter.issue_view(7, "title") == "out\n"
    with pytest.raises(adapters.NoAnswer) as raised:
        adapter.list("issue", "list")

    assert (raised.value.answer, raised.value.detail) == ("", "boom\n")
    assert gh.made == [("run_gh", "issue", "view", 7, "--json", "title", "-q", ".title"),
                       ("run_gh", "issue", "list")]


def test_rest_adapter_list_joins_pages_until_one_is_short_6472(adapters):
    full, short = json.dumps([1, 2]), json.dumps([3])
    gh = Gh(adapters, pages=[ran(full + "\n"), ran(short + "\n"), ran("[4]")])

    assert adapters.RestAdapter(gh.calls).list("p?per_page=2") == full + short


def test_rest_adapter_list_keeps_what_it_read_in_the_no_answer_of_a_failed_page_6472(adapters):
    gh = Gh(adapters, pages=[ran("[1]"), ran(returncode=1, stderr="boom\n")])

    with pytest.raises(adapters.NoAnswer) as raised:
        adapters.RestAdapter(gh.calls).list("p?per_page=1")

    assert (raised.value.answer, raised.value.detail) == ("[1]", "boom\n")


def test_rest_adapter_views_and_writes_an_issue_through_the_calls_6472(adapters):
    issue = json.dumps({"labels": [{"name": "a"}, {"name": "b"}]})
    gh = Gh(adapters, api_said=[ran(issue)], echoed_api=["", "c-url", "i-url"])
    adapter = adapters.RestAdapter(gh.calls)

    assert adapter.issue_view(7, "labels") == "a\nb\n"
    adapter.issue_edit(7, "f.md")
    assert adapter.issue_comment(7, "hi") == "c-url"
    assert adapter.issue_create("t", "b", "l") == "i-url"

    path = "repos/{owner}/{repo}/issues"
    assert gh.made == [
        ("api_said", path + "/7"),
        ("echoed_api", "-X", "PATCH", path + "/7", "-F", "body=@f.md"),
        ("echoed_api", path + "/7/comments", "-f", "body=hi", "-q", ".html_url"),
        ("echoed_api", path, "-f", "title=t", "-f", "body=b", "-f", "labels[]=l", "-q", ".html_url")]


@pytest.mark.parametrize("name", ["GraphQLAdapter", "RestAdapter"])
def test_an_issues_comments_are_read_through_the_comments_call_6472(adapters, name):
    gh = Gh(adapters, comments=["one\n"])

    assert getattr(adapters, name)(gh.calls).issue_view(7, "comments") == "one\n"
    assert gh.made == [("comments", 7)]


def test_rest_only_adapter_reads_an_open_pulls_page_tagged_and_any_other_plain_6472(adapters):
    gh = Gh(adapters, gh_api_tagged=[ran("tagged")], api_said=[ran("plain"), ran(returncode=1)])
    adapter = adapters.RestOnlyAdapter(gh.calls)

    assert adapter.page("f", "pulls?state=open&x", "pr", "list") == "tagged"
    assert adapter.page("f", "pulls?state=all&x") == "plain"
    with pytest.raises(adapters.NoAnswer):
        adapter.page("f", "pulls/1")

    assert gh.made == [("gh_api_tagged", "pulls?state=open&x"), ("api_said", "pulls?state=all&x"),
                       ("api_said", "pulls/1")]


def test_graphql_only_adapter_runs_the_gh_arguments_and_reads_rest_when_given_none_6472(adapters):
    gh = Gh(adapters, run_gh=[ran("g1"), ran("g2")], api_said=[ran("r")])
    adapter = adapters.GraphQLOnlyAdapter(gh.calls)

    assert adapter.list("path", "pr", "list") == "g1"
    assert adapter.page("f", "path", "pr", "view") == "g2"
    assert adapter.page("f", "path") == "r"
    assert gh.made == [("run_gh", "pr", "list"), ("run_gh", "pr", "view"), ("api_said", "path")]


def test_fallback_adapter_reads_rest_when_graphql_gives_no_answer_6472(adapters):
    refused = ran(returncode=1, stderr="no")
    gh = Gh(adapters, run_gh=[refused, refused, refused], pages=[ran("[1]")],
            api_said=[ran("page"), ran(json.dumps({"title": "T"}))])
    adapter = adapters.FallbackAdapter(gh.calls)

    assert adapter.list("p", "pr", "list") == "[1]"
    assert adapter.page("f", "p", "pr", "view") == "page"
    assert adapter.issue_view(7, "title") == "T\n"
    assert gh.made == [
        ("run_gh", "pr", "list"), ("pages", "p", None),
        ("run_gh", "pr", "view"), ("api_said", "p"),
        ("run_gh", "issue", "view", 7, "--json", "title", "-q", ".title"), ("api_said", "repos/{owner}/{repo}/issues/7")]


def test_the_shared_path_helpers_size_number_and_end_a_list_6472(adapters):
    paths = adapters.page_paths("p?state=open")

    assert [next(paths), next(paths)] == ["p?state=open&per_page=100&page=1", "p?state=open&per_page=100&page=2"]
    assert adapters.sized("p?per_page=5") == "p?per_page=5"
    assert adapters.issue_path(7) == "repos/{owner}/{repo}/issues/7"
    assert adapters.ends_list("p?per_page=2", [1])
    assert not adapters.ends_list("p?per_page=2", [1, 2])

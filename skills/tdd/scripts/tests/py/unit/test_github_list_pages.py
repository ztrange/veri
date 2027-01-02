"""In-process cases for veri/github.py: gh_rest_list and gh_list, reading a list page by page."""
import importlib
import importlib.util
import json
import re

import pytest
from github_support import fake_gh, full_page, inheriting, unsized, unsized_argvs
from veri import github_issues


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_gh_rest_list_answers_each_page_back_to_back_until_the_first_bare_empty_page(fake_processes, monkeypatch, github):
    path = "repos/{owner}/{repo}/pulls"
    first = full_page({"number": 1}, {"number": 2})
    fake = fake_gh(fake_processes, {
        ("gh", "api", path + "?page=1"): (0, first, ""),
        ("gh", "api", path + "?page=2"): (0, '[{"number":3}]', ""),
        ("gh", "api", path + "?page=3"): (0, "[]", ""),
    })

    answer = github.gh_rest_list(path)

    assert answer == first + '[{"number":3}]'
    calls = unsized_argvs(fake)
    assert calls[:2] == [["gh", "api", path + "?page=1"], ["gh", "api", path + "?page=2"]]
    assert calls[2:] in ([], [["gh", "api", path + "?page=3"]])


def test_gh_rest_list_drops_the_trailing_newlines_gh_api_prints_after_each_page(fake_processes, monkeypatch, github):
    path = "repos/{owner}/{repo}/issues"
    first = full_page({"number": 1})
    fake_gh(fake_processes, {
        ("gh", "api", path + "?page=1"): (0, first + "\n", ""),
        ("gh", "api", path + "?page=2"): (0, '[{"number":2}]\n\n', ""),
        ("gh", "api", path + "?page=3"): (0, "[]\n", ""),
    })

    assert github.gh_rest_list(path) == first + '[{"number":2}]'


def test_gh_rest_list_joins_page_with_an_ampersand_when_the_path_already_holds_a_query(fake_processes, monkeypatch, github):
    path = "repos/{owner}/{repo}/commits/abc123/check-runs?per_page=100"
    fake = fake_gh(fake_processes, {
        ("gh", "api", path + "&page=1"): (0, '[{"id":1}]', ""),
        ("gh", "api", path + "&page=2"): (0, "[]", ""),
    })

    answer = github.gh_rest_list(path)

    assert answer == '[{"id":1}]'
    calls = unsized_argvs(fake)
    assert calls[:1] == [["gh", "api", unsized(path + "&page=1")]]
    assert calls[1:] in ([], [["gh", "api", unsized(path + "&page=2")]])


def test_gh_rest_list_stops_at_the_first_page_matching_a_caller_given_empty_pattern(fake_processes, monkeypatch, github):
    path = "repos/{owner}/{repo}/commits/abc123/check-runs"
    first = '{"total_count":101,"check_runs":%s}' % full_page(key="id")
    fake = fake_gh(fake_processes, {
        ("gh", "api", path + "?page=1"): (0, first, ""),
        ("gh", "api", path + "?page=2"): (0, '{"total_count":101,"check_runs": [ ]}', ""),
    })

    answer = github.gh_rest_list(path, r'"check_runs": *\[ *\]')

    assert answer == first
    assert unsized_argvs(fake) == [
        ["gh", "api", path + "?page=1"],
        ["gh", "api", path + "?page=2"],
    ]


def test_gh_rest_list_is_a_no_answer_when_page_two_fails_with_gh_stderr_passed_through(fake_processes, monkeypatch, capsys, github):
    path = "repos/{owner}/{repo}/pulls"
    refusal = "gh: HTTP 502: Bad Gateway (https://api.github.com/repos/o/r/pulls?page=2)\n"
    answers = {
        ("gh", "api", path + "?page=1"): (0, full_page({"number": 1}), ""),
        ("gh", "api", path + "?page=2"): (1, "", refusal),
    }
    fake = fake_processes.answers({}, default=inheriting(answers))

    with pytest.raises(github.NoAnswer):
        github.gh_rest_list(path)

    assert unsized_argvs(fake) == [
        ["gh", "api", path + "?page=1"],
        ["gh", "api", path + "?page=2"],
    ]
    assert capsys.readouterr().err == refusal


def test_gh_rest_list_hands_the_pages_fetched_before_a_failing_page_along_with_the_no_answer(fake_processes, monkeypatch, github):
    path = "repos/{owner}/{repo}/issues?per_page=2"
    fake_gh(fake_processes, {
        ("gh", "api", path + "&page=1"): (0, '[{"number":1},{"number":2}]\n', ""),
        ("gh", "api", path + "&page=2"): (0, '[{"number":3},{"number":4}]\n', ""),
        ("gh", "api", path + "&page=3"): (1, "", "gh: Bad Gateway (HTTP 502)\n"),
    })

    with pytest.raises(github.NoAnswer) as no_answer:
        github.gh_rest_list(path)

    assert no_answer.value.answer == '[{"number":1},{"number":2}][{"number":3},{"number":4}]'


@pytest.mark.parametrize("read", [
    pytest.param(lambda github: github.gh_rest_list("repos/{owner}/{repo}/pulls"), id="gh_rest_list"),
    pytest.param(lambda github: github.rest_items("repos/{owner}/{repo}/pulls/3/files"), id="rest_items"),
    pytest.param(lambda github: github.gh_issue_view(7, "comments"), id="issue_view_comments"),
    pytest.param(lambda github: github_issues.gh_issue_list("--state", "open", "--search", "x", "--json", "number,comments"),
                 id="issue_search_with_comments"),
    pytest.param(lambda github: importlib.import_module("veri.ci_checks").sha_state("o/r", "a" * 40),
                 id="sha_state_check_runs"),
])
def test_every_list_read_asks_for_100_a_page_6310(fake_processes, monkeypatch, tmp_path, github, read):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    asked = []

    def one_item_lists(line, **kwargs):
        path = line.split()[-1]
        if path.endswith("/status"):
            return (0, '{"statuses":[]}', "")
        asked.append(path)
        first = re.search(r"[?&]page=1(?!\d)", path)
        if "/check-runs" in path:
            runs = [{"name": "unit", "status": "completed", "conclusion": "success"}] if first else []
            return (0, json.dumps({"total_count": 1, "check_runs": runs}), "")
        items = [{"number": 7, "title": "t", "html_url": "u", "body": "b", "filename": "f"}] if first else []
        return (0, json.dumps({"items": items} if path.startswith("search/") else items), "")

    fake_processes.answers({}, default=one_item_lists)

    read(github)

    assert asked
    assert [path for path in asked if not re.search(r"[?&]per_page=100(&|$)", path)] == []


@pytest.mark.parametrize("length, calls", [(3, 1), (150, 2)], ids=["one_page", "mid_second_page"])
@pytest.mark.parametrize("read", [
    pytest.param(lambda github: [item["number"] for page in re.findall(
        r"\[[^\[\]]*\]", github.gh_rest_list("repos/{owner}/{repo}/pulls")) for item in json.loads(page)],
        id="gh_rest_list"),
    pytest.param(lambda github: [item["number"] for item in github.issue_comments(7)], id="issue_comments"),
    pytest.param(lambda github: [int(body) for body in github.gh_issue_view(7, "comments").split()],
                 id="issue_view_comments"),
    pytest.param(lambda github: [item["number"] for item in json.loads(
        github_issues.gh_issue_list("--state", "open", "--search", "x", "--json", "number"))], id="issue_search"),
    pytest.param(lambda github: [item["number"] for item in json.loads(github_issues.gh_issue_list("--state", "open"))],
                 id="issue_list"),
])
def test_a_list_ends_at_a_page_shorter_than_asked_for_6310(fake_processes, monkeypatch, github, read, length, calls):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    items = [{"number": n, "title": "t", "html_url": "u", "body": str(n), "state": "open"}
             for n in range(1, length + 1)]
    asked = []

    def pages(line, **kwargs):
        path = line.split()[-1]
        asked.append(path)
        sized = re.search(r"[?&]per_page=(\d+)", path)
        size = int(sized.group(1)) if sized else 30
        page = int(re.search(r"[?&]page=(\d+)", path).group(1))
        found = items[(page - 1) * size:page * size]
        return (0, json.dumps({"total_count": length, "items": found} if path.startswith("search/") else found), "")

    fake_processes.answers({}, default=pages)

    assert read(github) == list(range(1, length + 1))
    assert len(asked) == calls


@pytest.mark.parametrize("length", [100, 200])
@pytest.mark.parametrize("read", [
    pytest.param(lambda github: [item["number"] for page in re.findall(
        r"\[[^\[\]]*\]", github.gh_rest_list("repos/{owner}/{repo}/pulls")) for item in json.loads(page)],
        id="gh_rest_list"),
    pytest.param(lambda github: [item["number"] for item in github.issue_comments(7)], id="issue_comments"),
    pytest.param(lambda github: [int(body) for body in github.gh_issue_view(7, "comments").split()],
                 id="issue_view_comments"),
    pytest.param(lambda github: [item["number"] for item in json.loads(github_issues.gh_issue_list("--state", "open"))],
                 id="issue_list"),
])
def test_a_list_whose_last_page_is_exactly_full_is_read_whole_6310(fake_processes, monkeypatch, github, read, length):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    items = [{"number": n, "body": str(n), "state": "open"} for n in range(1, length + 1)]

    def pages(line, **kwargs):
        path = line.split()[-1]
        sized = re.search(r"[?&]per_page=(\d+)", path)
        size = int(sized.group(1)) if sized else 30
        page = int(re.search(r"[?&]page=(\d+)", path).group(1))
        return (0, json.dumps(items[(page - 1) * size:page * size]), "")

    fake_processes.answers({}, default=pages)

    assert read(github) == list(range(1, length + 1))


@pytest.mark.parametrize("read", [
    pytest.param(lambda github: github.issue_comments(7), id="issue_comments"),
    pytest.param(lambda github: github.gh_issue_view(7, "comments"), id="issue_view_comments"),
    pytest.param(lambda github: github_issues.gh_issue_list("--state", "open", "--search", "x", "--json", "number"),
                 id="issue_search"),
    pytest.param(lambda github: github_issues.gh_issue_list("--state", "open"), id="issue_list"),
])
def test_a_list_whose_second_page_fails_is_no_answer_not_a_shorter_list_6310(fake_processes, monkeypatch, github, read):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    first = [{"number": n, "title": "t", "html_url": "u", "body": "b", "state": "open"} for n in range(1, 101)]

    def pages(line, **kwargs):
        path = line.split()[-1]
        search = path.startswith("search/")
        if re.search(r"[?&]page=1(?!\d)", path):
            return (0, json.dumps({"total_count": 150, "items": first} if search else first), "")
        return (1, json.dumps({"total_count": 150, "items": []} if search else []), "gh: HTTP 502: Bad Gateway\n")

    fake_processes.answers({}, default=pages)

    with pytest.raises(github.NoAnswer):
        read(github)


def test_gh_list_answers_the_gh_call_stdout_and_makes_no_gh_api_call_when_it_succeeds(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    path = "repos/{owner}/{repo}/pulls?state=open"
    fake = fake_gh(fake_processes, {
        ("gh", "pr", "list", "--json", "number"): (0, '[{"number":7},{"number":9}]', ""),
    })

    answer = github.gh_list(path, "pr", "list", "--json", "number")

    assert answer == '[{"number":7},{"number":9}]'
    assert fake.argvs == [["gh", "pr", "list", "--json", "number"]]


@pytest.mark.parametrize("key, read", [
    pytest.param("check_runs", lambda github: [run["id"] for page in importlib.import_module("veri.json_documents").documents(github.gh_rest_list(
        "repos/o/r/commits/abc1234/check-runs", r'"check_runs": *\[ *\]')) for run in page["check_runs"]],
        id="check_runs_gh_rest_list"),
    pytest.param("items", lambda github: [item["number"] for item in json.loads(
        github_issues.gh_issue_list("--state", "open", "--search", "x", "--json", "number"))], id="issue_search"),
])
def test_no_call_follows_once_total_count_items_are_read_6310(fake_processes, monkeypatch, github, key, read):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    items = [{"id": n, "number": n, "title": "t", "html_url": "u"} for n in range(1, 101)]
    asked = []

    def pages(line, **kwargs):
        path = line.split()[-1]
        asked.append(path)
        sized = re.search(r"[?&]per_page=(\d+)", path)
        size = int(sized.group(1)) if sized else 30
        page = int(re.search(r"[?&]page=(\d+)", path).group(1))
        return (0, json.dumps({"total_count": len(items), key: items[(page - 1) * size:page * size]}), "")

    fake_processes.answers({}, default=pages)

    assert read(github) == list(range(1, 101))
    assert len(asked) == 1


@pytest.mark.parametrize("key, read", [
    pytest.param("check_runs", lambda github: [run["id"] for page in importlib.import_module("veri.json_documents").documents(github.gh_rest_list(
        "repos/o/r/commits/abc1234/check-runs", r'"check_runs": *\[ *\]')) for run in page["check_runs"]],
        id="check_runs_gh_rest_list"),
    pytest.param("items", lambda github: [item["number"] for item in json.loads(
        github_issues.gh_issue_list("--state", "open", "--search", "x", "--json", "number"))], id="issue_search"),
])
def test_total_count_read_across_two_full_pages_costs_two_calls_6310(fake_processes, monkeypatch, github, key, read):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    items = [{"id": n, "number": n, "title": "t", "html_url": "u"} for n in range(1, 201)]
    asked = []

    def pages(line, **kwargs):
        path = line.split()[-1]
        asked.append(path)
        sized = re.search(r"[?&]per_page=(\d+)", path)
        size = int(sized.group(1)) if sized else 30
        page = int(re.search(r"[?&]page=(\d+)", path).group(1))
        return (0, json.dumps({"total_count": len(items), key: items[(page - 1) * size:page * size]}), "")

    fake_processes.answers({}, default=pages)

    assert read(github) == list(range(1, 201))
    assert len(asked) == 2


def test_gh_list_answers_the_rest_pages_and_drops_the_graphql_stderr_when_the_gh_call_fails(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    path = "repos/{owner}/{repo}/pulls?state=open"
    refusal = "GraphQL: Resource not accessible by integration\n"
    first = full_page({"number": 7})
    answers = {
        ("gh", "pr", "list", "--json", "number"): (1, "", refusal),
        ("gh", "api", path + "&page=1"): (0, first + "\n", ""),
        ("gh", "api", path + "&page=2"): (0, '[{"number":9}]\n', ""),
        ("gh", "api", path + "&page=3"): (0, "[]\n", ""),
    }
    fake = fake_processes.answers({}, default=inheriting(answers))

    answer = github.gh_list(path, "pr", "list", "--json", "number")

    assert answer == first + '[{"number":9}]'
    calls = unsized_argvs(fake)
    assert calls[:3] == [
        ["gh", "pr", "list", "--json", "number"],
        ["gh", "api", path + "&page=1"],
        ["gh", "api", path + "&page=2"],
    ]
    assert calls[3:] in ([], [["gh", "api", path + "&page=3"]])
    assert capsys.readouterr().err == ""


def test_gh_list_is_a_no_answer_with_the_rest_stderr_passed_through_when_both_routes_fail(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    path = "repos/{owner}/{repo}/pulls?state=open"
    graphql_refusal = "GraphQL: Resource not accessible by integration\n"
    rest_refusal = "gh: HTTP 502: Bad Gateway (https://api.github.com/repos/o/r/pulls?state=open&page=1)\n"
    answers = {
        ("gh", "pr", "list", "--json", "number"): (1, "", graphql_refusal),
        ("gh", "api", path + "&page=1"): (1, "", rest_refusal),
    }
    fake = fake_processes.answers({}, default=inheriting(answers))

    with pytest.raises(github.NoAnswer):
        github.gh_list(path, "pr", "list", "--json", "number")

    assert unsized_argvs(fake) == [
        ["gh", "pr", "list", "--json", "number"],
        ["gh", "api", path + "&page=1"],
    ]
    assert capsys.readouterr().err == rest_refusal

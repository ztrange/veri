"""In-process cases for veri/github.py: gh_issue_list on the REST route."""
import importlib
import importlib.util
import json
import re

import pytest
from github_support import fake_gh, unsized
from veri import github_issues


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_gh_issue_list_reads_the_rest_issues_listing_dropping_pull_requests_and_upper_casing_state_issue_4663(fake_processes, monkeypatch, github, driver):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    path = "repos/{owner}/{repo}/issues?state=all&per_page=100&page="
    first = [{"number": 1, "state": "open", "title": "a"}]
    first += [{"number": n, "state": "open", "pull_request": {}} for n in [2, *range(100, 198)]]
    fake = fake_gh(fake_processes, {
        ("gh", "api", path + "1"): (0, json.dumps(first), ""),
        ("gh", "api", path + "2"): (0, '[{"number":3,"state":"closed","title":"c"}]', ""),
        ("gh", "api", path + "3"): (0, "[]", ""),
    })

    answer = github_issues.gh_issue_list("--state", "all", "--limit", "1000", "--json", "number,state")

    assert json.loads(answer) == [{"number": 1, "state": "OPEN"}, {"number": 3, "state": "CLOSED"}]
    assert [call[:3] for call in fake.argvs if call[1] != "api"] == []


def test_4663_gh_issue_list_under_rest_never_runs_gh_issue_list(fake_processes, monkeypatch, github):
    from urllib.parse import unquote_plus
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    listing = re.compile(r"gh api search/issues\?.*page=(\d+)")
    queries = []

    def rest_listing(line, **kwargs):
        found = listing.fullmatch(unsized(line))
        if not found:
            raise AssertionError("unexpected command: %r" % (line,))
        if "repo:{owner}/{repo}" not in line:
            return (1, "", "gh: Validation Failed (HTTP 422)")  # gh substitutes only a literal placeholder
        queries.append(unquote_plus(line))
        items = [{"number": 7, "title": "x in title", "html_url": "https://github.example/o/r/issues/7"}]
        return (0, json.dumps({"items": items if found.group(1) == "1" else []}), "")

    fake_processes.answers({}, default=rest_listing)
    calls = []
    real = github.run_gh

    def spy(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(github, "run_gh", spy)

    out = github_issues.gh_issue_list("--state", "open", "--limit", "5", "--search", "x in:title", "--json", "number,title")

    assert [c for c in calls if c[:2] == ("issue", "list")] == []
    assert json.loads(out) == [{"number": 7, "title": "x in title", "url": "https://github.example/o/r/issues/7"}]
    assert queries and all("repo:{owner}/{repo} is:issue" in q and "state:open" in q and "x in:title" in q for q in queries)


def test_4663_gh_issue_list_search_with_state_all_sends_no_state_qualifier_since_github_search_answers_none(
        fake_processes, monkeypatch, github):
    from urllib.parse import unquote_plus
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    listing = re.compile(r"gh api search/issues\?.*page=(\d+)")
    queries = []

    def github_search(line, **kwargs):
        found = listing.fullmatch(unsized(line))
        if not found:
            raise AssertionError("unexpected command: %r" % (line,))
        if "repo:{owner}/{repo}" not in line:
            return (1, "", "gh: Validation Failed (HTTP 422)")
        asked = unquote_plus(line)
        queries.append(asked)
        items = [{"number": 7, "title": "x", "html_url": "u7"}]
        return (0, json.dumps({"items": items if found.group(1) == "1" and "state:all" not in asked else []}), "")

    fake_processes.answers({}, default=github_search)

    out = github_issues.gh_issue_list("--state", "all", "--limit", "5", "--search", "x in:title", "--json", "number")

    assert ([r["number"] for r in json.loads(out)], [q for q in queries if "state:" in q]) == ([7], [])


def test_4663_gh_issue_list_search_raises_no_answer_when_the_rest_search_read_exits_non_zero(fake_processes, monkeypatch, github):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    fake_processes.answers({}, default=lambda line, **kwargs: (1, "", "HTTP 422: search failed"))

    with pytest.raises(github.NoAnswer):
        github_issues.gh_issue_list("--state", "open", "--limit", "5", "--search", "x in:title", "--json", "number,title")

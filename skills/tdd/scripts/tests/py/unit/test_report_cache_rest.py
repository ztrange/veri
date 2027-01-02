"""Cases for veri/report_cache.py reading through the REST driver."""
import importlib

import pytest
from report_cache_support import _graphql_driver  # noqa: F401


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_refresh_snapshots_every_issue_the_rest_search_answers_issue_4663(
        fake_processes, run_cli, monkeypatch, tmp_path, driver):
    import json
    import re
    from urllib.parse import unquote_plus

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    (tmp_path / ".git").mkdir()
    items = [
        {"number": 7, "title": "open one", "state": "open", "labels": [{"name": "bug"}, {"name": "ready"}],
         "closed_at": None, "updated_at": "2026-10-20T10:00:00Z", "created_at": "2026-10-01T10:00:00Z",
         "body": "open body", "html_url": "https://github.example/acme/widgets/issues/7"},
        {"number": 8, "title": "closed one", "state": "closed", "labels": [],
         "closed_at": "2026-10-21T09:00:00Z", "updated_at": "2026-10-21T09:00:00Z", "created_at": "2026-10-02T10:00:00Z",
         "body": "closed body", "html_url": "https://github.example/acme/widgets/issues/8"},
    ]

    def gh(line, **kwargs):
        if line.startswith("gh api graphql") or line.startswith("gh issue list"):
            return (1, "", "HTTP 403: GraphQL refused")
        if line.startswith("gh api search/issues"):
            if "repo:{owner}/{repo}" not in line:
                return (1, "", "gh: Validation Failed (HTTP 422)")  # gh substitutes only a literal placeholder
            asked = unquote_plus(line)
            page = int(re.search(r"[?&]page=(\d+)", asked).group(1))
            listing = "sort=updated" in asked and "order=desc" in asked and "state:all" not in asked
            return (0, json.dumps({"items": items if listing and page == 1 else []}), "")
        return (0, "{}", "")

    fake_processes.answers({"gh": gh})

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    kept = {i["number"]: i for i in cache["issues"]}
    assert (code, sorted(kept)) == (0, [7, 8])
    assert [(kept[n]["title"], kept[n]["state"], kept[n]["labels"], kept[n]["closedAt"], kept[n]["updatedAt"])
            for n in (7, 8)] == [
        ("open one", "OPEN", [{"name": "bug"}, {"name": "ready"}], None, "2026-10-20T10:00:00Z"),
        ("closed one", "CLOSED", [], "2026-10-21T09:00:00Z", "2026-10-21T09:00:00Z")]


def test_rest_search_listing_returns_at_most_limit_rows_and_maps_created_at_issue_4663(fake_processes, monkeypatch):
    import json

    github = importlib.import_module("veri.github")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    items = [{"number": n, "title": "t%d" % n, "state": "open", "labels": [], "closed_at": None,
              "updated_at": "2026-10-2%dT10:00:00Z" % n, "created_at": "2026-10-0%dT10:00:00Z" % n,
              "body": "", "html_url": "u%d" % n} for n in (1, 2, 3, 4)]

    def gh(line, **kwargs):
        if line.startswith("gh api search/issues") and "page=1" in line:
            return (0, json.dumps({"items": items}), "")
        return (1, "", "HTTP 403: no page after the first is read")

    fake_processes.answers({"gh": gh})

    rows = json.loads(github.gh_issue_list(
        "--state", "all", "--limit", "3", "--json", "number,createdAt", "--search", "sort:updated-desc"))

    assert [(r["number"], r["createdAt"]) for r in rows] == [
        (1, "2026-10-01T10:00:00Z"), (2, "2026-10-02T10:00:00Z"), (3, "2026-10-03T10:00:00Z")]


def test_refresh_snapshots_the_body_of_a_prd_issue_as_the_rest_search_answers_it_issue_4663(
        fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import re
    from urllib.parse import unquote_plus

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    (tmp_path / ".git").mkdir()
    items = [{"number": 7, "title": "PRD 001 parent", "state": "open", "labels": [], "closed_at": None,
              "updated_at": "2026-10-20T10:00:00Z", "created_at": "2026-10-01T10:00:00Z",
              "body": "prd prose from rest", "html_url": "https://github.example/acme/widgets/issues/7"}]

    def gh(line, **kwargs):
        if line.startswith("gh api search/issues"):
            if "repo:{owner}/{repo}" not in line:
                return (1, "", "gh: Validation Failed (HTTP 422)")  # gh substitutes only a literal placeholder
            asked = unquote_plus(line)
            page = int(re.search(r"[?&]page=(\d+)", asked).group(1))
            listing = "sort=updated" in asked and "order=desc" in asked and "state:all" not in asked
            return (0, json.dumps({"items": items if listing and page == 1 else []}), "")
        return (1, "", "HTTP 403: GraphQL refused")

    fake_processes.answers({"gh": gh})

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [(i["number"], i.get("body")) for i in cache["issues"]]) == (0, [(7, "prd prose from rest")])


def test_rest_search_listing_maps_labels_to_names_only_and_null_labels_to_empty_issue_4663(fake_processes, monkeypatch):
    import json
    import re

    github = importlib.import_module("veri.github")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    base = {"title": "t", "state": "open", "closed_at": None, "updated_at": "2026-10-20T10:00:00Z",
            "created_at": "2026-10-01T10:00:00Z", "body": "", "html_url": "u"}
    items = [dict(base, number=1, labels=[{"id": 5, "name": "bug", "color": "ff0000"}]),
             dict(base, number=2, labels=None),
             dict(base, number=3)]

    def gh(line, **kwargs):
        first_of_100 = re.search(r"[?&]per_page=100(?!\d)", line) and re.search(r"[?&]page=1(?!\d)", line)
        if line.startswith("gh api search/issues") and first_of_100:
            return (0, json.dumps({"items": items}), "")
        return (0, json.dumps({"items": []}), "")

    fake_processes.answers({"gh": gh})

    rows = json.loads(github.gh_issue_list(
        "--state", "all", "--limit", "10", "--json", "number,labels","--search", "sort:updated-desc"))

    assert [(r["number"], r["labels"]) for r in rows] == [(1, [{"name": "bug"}]), (2, []), (3, [])]


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_refresh_reads_the_comments_of_a_prd_issue_from_rest_for_its_wall_time_issue_4663(
        fake_processes, run_cli, monkeypatch, tmp_path, driver):
    import json
    import re

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    (tmp_path / ".git").mkdir()
    item = {"number": 7, "title": "PRD 001 parent", "state": "open", "labels": [], "closed_at": None,
            "updated_at": "2026-10-20T10:00:00Z", "created_at": "2026-10-01T10:00:00Z",
            "body": "", "html_url": "https://github.example/acme/widgets/issues/7"}
    metrics = "### 📊 Metrics\n\nWall time for the issue: 321 s\n"

    def gh(line, **kwargs):
        if line.startswith("gh api graphql") or line.startswith("gh issue list"):
            return (1, "", "HTTP 403: GraphQL refused")
        page = re.search(r"[?&]page=(\d+)", line)
        first = page is not None and page.group(1) == "1"
        if line.startswith("gh api search/issues"):
            return (0, json.dumps({"items": [item] if first else []}), "")
        if "/issues/7/comments" in line:
            return (0, json.dumps([{"body": metrics}] if first else []), "")
        return (1, "", "HTTP 404: unexpected read")

    fake_processes.answers({"gh": gh})

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [(i["number"], i["wallSeconds"]) for i in cache["issues"]]) == (0, [(7, 321)])


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_refresh_reads_prd_comments_in_created_windows_when_the_one_search_gets_no_answer_issue_4663(
        fake_processes, run_cli, monkeypatch, tmp_path, driver):
    import json
    import re

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    (tmp_path / ".git").mkdir()
    item = {"number": 7, "title": "PRD 001 parent", "state": "open", "labels": [], "closed_at": None,
            "updated_at": "2026-10-20T10:00:00Z", "created_at": "2026-10-01T10:00:00Z",
            "body": "", "html_url": "https://github.example/acme/widgets/issues/7"}
    metrics = "### 📊 Metrics\n\nWall time for the issue: 321 s\n"
    comment_reads = []
    searches = []

    def gh(line, **kwargs):
        if line.startswith("gh api graphql") or line.startswith("gh issue list"):
            return (1, "", "HTTP 403: GraphQL refused")
        page = re.search(r"[?&]page=(\d+)", line)
        first = page is not None and page.group(1) == "1"
        if line.startswith("gh api search/issues"):
            searches.append(line)
            return (0, json.dumps({"items": [item] if first else []}), "")
        if "/issues/7/comments" in line:
            comment_reads.append(line)
            if len(comment_reads) == 1:
                return (1, "", "HTTP 504: comments search timed out")
            return (0, json.dumps([{"body": metrics}] if first else []), "")
        return (1, "", "HTTP 404: unexpected read")

    fake_processes.answers({"gh": gh})

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [(i["number"], i["wallSeconds"]) for i in cache["issues"]],
            any("created%3A2026-10-01T10%3A00%3A00Z..2026-10-01T10%3A00%3A00Z" in s for s in searches)) == (
        0, [(7, 321)], True)


@pytest.mark.parametrize("caller", ["report_cache", "dispatch"])
def test_a_failing_rest_issues_listing_gives_each_caller_its_no_answer_path_issue_4663(
        fake_processes, run_cli, monkeypatch, tmp_path, caller):
    import json

    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")

    def gh(line, **kwargs):
        if line.startswith("gh api graphql") or line.startswith("gh issue list"):
            return (1, "", "HTTP 403: GraphQL refused")
        return (1, "", "HTTP 404: Not Found")

    fake_processes.answers({"gh": gh})

    if caller == "dispatch":
        dispatch = importlib.import_module("veri.dispatch")
        watch_runs = importlib.import_module("veri.watch_runs")
        with pytest.raises(watch_runs.QueueUnreadable) as raised:
            dispatch.answered("issue states", dispatch.issue_states, ["7"])
        assert str(raised.value).strip() == "dispatch.sh: reading issue states failed: HTTP 404: Not Found"
        return

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache_file = tmp_path / ".tdd" / "report-cache.json"
    cache_file.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": []}))
    before = cache_file.read_bytes()

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, err.strip().endswith("report-cache.sh: the REST issues listing failed: HTTP 404: Not Found"),
            cache_file.read_bytes() == before) == (2, True, True)

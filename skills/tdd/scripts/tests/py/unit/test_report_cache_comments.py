"""Cases for the comment reads of veri/report_cache.py."""
import importlib

import pytest
from report_cache_support import _graphql_driver  # noqa: F401


def test_incremental_refresh_replaces_the_links_of_a_refetched_issue_so_a_link_from_a_new_comment_appears_2736(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"cache_format": 2, "fetched_at": "2026-10-01T00:00:00Z", "issues": [
        {"number": 900, "title": "PRD 001 parent", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None,
         "links": [5], "body": "see #5"},
        {"number": 7, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None,
         "links": [3]}]}))
    live = [{"number": 900, "title": "PRD 001 parent", "state": "OPEN", "labels": [], "closedAt": None,
             "updatedAt": "2026-10-02T09:00:00Z", "body": "see #5",
             "comments": [{"body": "also #6"}]}]
    reads = []

    def fake_gh_issue_list(*args):
        reads.append(args[args.index("--search") + 1].split())
        return json.dumps(live)

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    issues = {i["number"]: i for i in json.loads(cache.read_text())["issues"]}
    windowed = [term for term in reads[0] if term.startswith("updated:>=")]
    assert (code, err, windowed, issues[900]["links"], issues[7]["links"]) == (
        0, "", ["updated:>=2026-10-01T00:00:00Z"], [5, 6], [3])


def test_refresh_asks_gh_for_comments_only_through_separate_reads_restricted_to_prd_titles_and_the_last_7_days_of_closures(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [{"number": 7, "title": "plain", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-20T10:00:00Z"}]
    calls = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        fields = args[args.index("--json") + 1]
        search = args[args.index("--search") + 1] if "--search" in args else ""
        calls.append((fields, search))
        answer = [] if fields == "number,comments" else issues
        return (0, json.dumps(answer), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    paged_asks_comments = [("comments" in fields.split(",")) for fields, _ in calls if fields != "number,comments"]
    comment_searches = [search for fields, search in calls if fields == "number,comments"]
    assert (code, paged_asks_comments, any("PRD" in s for s in comment_searches),
            any("closed:>=" in s for s in comment_searches)) == (0, [False], True, True)


def test_refresh_keeps_links_wall_seconds_and_lane_for_prd_and_recently_closed_issues_and_every_other_field_for_all(fake_processes, run_cli, monkeypatch, tmp_path):
    import datetime
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    recent = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    metrics = "### 📊 Metrics\n\nWall time for the issue: 120 s\nLane: mu\n"
    paged = [
        {"number": 900, "title": "PRD 014 parent", "state": "OPEN", "labels": [{"name": "prd"}], "closedAt": None,
         "updatedAt": "2026-10-20T10:00:00Z", "body": "see #5\n\n## Blocked by\n\n- #3\n"},
        {"number": 901, "title": "plain", "state": "CLOSED", "labels": [], "closedAt": recent,
         "updatedAt": recent, "body": "fixes #8"},
        {"number": 902, "title": "old one", "state": "CLOSED", "labels": [], "closedAt": "2026-01-02T00:00:00Z",
         "updatedAt": "2026-01-02T00:00:00Z", "body": "old #9\n\n## Blocked by\n\n- #4\n"},
    ]
    commented = {"PRD": [{"number": 900, "comments": [{"body": "also #6"}]}],
                 "closed:>=": [{"number": 901, "comments": [{"body": metrics}]}]}

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        if args[args.index("--json") + 1] != "number,comments":
            return (0, json.dumps(paged), "")
        search = args[args.index("--search") + 1]
        rows = [row for term, found in commented.items() if term in search for row in found]
        return (0, json.dumps(rows), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    issues = {i["number"]: i for i in json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())["issues"]}
    assert (code, issues) == (0, {
        900: {"number": 900, "title": "PRD 014 parent", "state": "OPEN", "labels": [{"name": "prd"}], "closedAt": None,
              "updatedAt": "2026-10-20T10:00:00Z", "body": "see #5\n\n## Blocked by\n\n- #3\n",
              "blockedBy": [3], "links": [3, 5, 6], "wallSeconds": None, "lane": None},
        901: {"number": 901, "title": "plain", "state": "CLOSED", "labels": [], "closedAt": recent,
              "updatedAt": recent, "blockedBy": [], "links": [8], "wallSeconds": 120, "lane": "mu"},
        902: {"number": 902, "title": "old one", "state": "CLOSED", "labels": [], "closedAt": "2026-01-02T00:00:00Z",
              "updatedAt": "2026-01-02T00:00:00Z", "blockedBy": [4], "links": [4, 9], "wallSeconds": None, "lane": None},
    })


def test_refresh_fetches_comments_of_an_issue_closed_6_days_ago_and_not_of_one_closed_8_days_ago_3279(run_cli, monkeypatch, tmp_path):
    import datetime
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    now = datetime.datetime.now(datetime.timezone.utc)
    inside = (now - datetime.timedelta(days=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
    outside = (now - datetime.timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
    metrics = "### 📊 Metrics\n\nWall time for the issue: 120 s\nLane: mu\n"
    paged = [
        {"number": 910, "title": "inside", "state": "CLOSED", "labels": [], "closedAt": inside,
         "updatedAt": inside, "body": ""},
        {"number": 911, "title": "outside", "state": "CLOSED", "labels": [], "closedAt": outside,
         "updatedAt": outside, "body": ""},
    ]
    comments = [{"body": "see #5\n\n" + metrics}]

    def fake_gh_issue_list(*args):
        if args[args.index("--json") + 1] != "number,comments":
            return json.dumps(paged)
        search = args[args.index("--search") + 1]
        if not search.startswith("closed:>="):
            return json.dumps([])
        since = search[len("closed:>="):]
        return json.dumps([{"number": i["number"], "comments": comments} for i in paged if i["closedAt"][:10] >= since])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    issues = {i["number"]: i for i in json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())["issues"]}
    assert (code, [(n, issues[n]["links"], issues[n]["wallSeconds"]) for n in (910, 911)]) == (
        0, [(910, [5], 120), (911, [], None)])


def test_refresh_whose_comments_search_returns_search_cap_rows_exits_2_and_writes_no_cache_3279(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    paged = [{"number": 7, "title": "plain", "state": "OPEN", "labels": [], "closedAt": None,
              "updatedAt": "2026-10-20T10:00:00Z", "body": ""}]

    searches = []

    def fake_gh_issue_list(*args):
        fields = args[args.index("--json") + 1]
        if fields == "number,createdAt":
            return json.dumps([{"number": n, "createdAt": "2026-10-01T10:00:0%dZ" % n} for n in range(1, 6)])
        if fields != "number,comments":
            return json.dumps(paged)
        searches.append(args[args.index("--search") + 1])
        if searches[-1] != "PRD in:title":
            return json.dumps([])
        return json.dumps([{"number": n, "comments": []} for n in range(1, report_cache.SEARCH_CAP + 1)])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, (tmp_path / ".tdd" / "report-cache.json").exists(), [s for s in searches if "created:" in s]) == (
        2, False, [])


def test_refresh_whose_comments_search_fails_and_whose_created_listing_returns_search_cap_rows_exits_2_naming_the_cap_and_writes_no_cache(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    paged = [{"number": 7, "title": "plain", "state": "OPEN", "labels": [], "closedAt": None,
              "updatedAt": "2026-10-20T10:00:00Z", "body": ""}]

    def fake_gh_issue_list(*args):
        fields = args[args.index("--json") + 1]
        if fields == "number,createdAt":
            return json.dumps([{"number": n, "createdAt": "2026-10-01T10:00:%02dZ" % (n % 60)}
                               for n in range(1, report_cache.SEARCH_CAP + 1)])
        if fields == "number,comments":
            if "created:" in args[args.index("--search") + 1]:
                return json.dumps([])
            raise report_cache.github.NoAnswer("HTTP 504: 504 Gateway Timeout")
        return json.dumps(paged)

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "1000-row cap" in err, (tmp_path / ".tdd" / "report-cache.json").exists()) == (2, True, False)


@pytest.mark.parametrize("value", ["x", "0", "-3", "2.5"])
def test_refresh_with_a_bad_comment_chunk_exits_2_naming_the_knob_and_its_value_before_any_gh_call(run_cli, monkeypatch, tmp_path, value):
    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    calls = []
    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", lambda *args: calls.append(args) or "[]")
    monkeypatch.setenv("VERI_COMMENT_CHUNK", value)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "VERI_COMMENT_CHUNK" in err and value in err, calls) == (2, True, [])


def test_refresh_with_an_empty_comment_chunk_reads_windows_of_25(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [{"number": n, "title": "PRD %03d" % n, "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-20T10:00:00Z", "createdAt": "2026-10-01T10:00:%02dZ" % n,
               "body": "", "comments": []} for n in range(1, 31)]
    reads = []
    _windowed_comments_gh(fake_processes, issues, reads)
    monkeypatch.setenv("VERI_COMMENT_CHUNK", "")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, len(reads)) == (0, 2 * 2)


def _windowed_comments_gh(fake_processes, issues, comment_reads, window_fails=False):
    """gh issue list that times out on a comments search with no created: window, as GitHub does for ~280 PRDs;
    <window_fails> also fails every created: window with a 502. Returns the fake_processes fake."""
    import json
    import re

    def fake_run(line, **kwargs):
        args = [str(arg) for arg in fake.argvs[-1]]
        if window_fails and "created:" in line:
            return (1, "", "HTTP 502: window failed")
        if args[0] == "git":
            return (0, "", "")
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        fields = args[args.index("--json") + 1]
        search = args[args.index("--search") + 1] if "--search" in args else ""
        if fields == "number,createdAt":
            return (0, json.dumps([{"number": i["number"], "createdAt": i["createdAt"]} for i in issues]), "")
        if fields == "number,comments":
            window = re.search(r"created:(\S+)\.\.(\S+)", search)
            if not window:
                return (1, "", "HTTP 504: 504 Gateway Timeout")
            comment_reads.append(search)
            rows = [{"number": i["number"], "comments": i["comments"]} for i in issues
                    if window.group(1) <= i["createdAt"] <= window.group(2)]
            return (0, json.dumps(rows), "")
        return (0, json.dumps(
            [{k: v for k, v in i.items() if k not in ("comments", "createdAt")} for i in issues]), "")

    fake = fake_processes.answers({}, default=fake_run)
    return fake


def test_refresh_whose_comments_search_times_out_reads_it_in_created_windows_and_keeps_every_link(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [{"number": n, "title": "PRD %03d" % n, "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-20T10:00:00Z", "createdAt": "2026-10-%02dT10:00:00Z" % n,
               "body": "", "comments": [{"body": "child #%d" % (100 + n)}]} for n in range(1, 6)]
    reads = []
    _windowed_comments_gh(fake_processes, issues, reads)
    monkeypatch.setenv("VERI_COMMENT_CHUNK", "2")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    links = {i["number"]: i["links"] for i in cache["issues"]}
    assert (code, links, len(reads) >= 3) == (0, {n: [100 + n] for n in range(1, 6)}, True)


def test_refresh_whose_windowed_comments_read_also_fails_exits_2_naming_the_failure(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [{"number": 1, "title": "PRD 001", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-20T10:00:00Z", "createdAt": "2026-10-01T10:00:00Z",
               "body": "", "comments": []}]
    _windowed_comments_gh(fake_processes, issues, [], window_fails=True)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "window failed" in err, (tmp_path / ".tdd" / "report-cache.json").exists()) == (2, True, False)

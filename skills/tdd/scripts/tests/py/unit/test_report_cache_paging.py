"""Cases for veri/report_cache.py reading every issue over several pages."""
import importlib

from report_cache_support import _graphql_driver  # noqa: F401


def test_refresh_with_no_cache_and_over_100_issues_sharing_one_updated_at_second_never_exits_0_with_a_partial_cache_2272(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    same_second = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T12:00:00Z"}
        for n in range(1, 151)
    ]
    older = [
        {"number": 1000 + n, "title": "older %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-%02dT00:00:00Z" % (1 + n)}
        for n in range(30)
    ]
    everything = sorted(i["number"] for i in same_second + older)

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        limit = int(args[args.index("--limit") + 1])
        search = args[args.index("--search") + 1] if "--search" in args else ""
        pool = sorted(same_second + older, key=lambda i: i["updatedAt"], reverse=True)
        for term in search.split():
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
        return (0, json.dumps(pool[:limit]), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else None
    assert (code, kept) in [(0, everything), (2, None)]


def test_refresh_with_no_cache_and_150_issues_sharing_one_updated_at_second_writes_all_200_and_exits_0_2324(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    same_second = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T12:00:00Z", "body": "", "comments": []}
        for n in range(1, 151)
    ]
    older = [
        {"number": 1000 + n, "title": "older %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-%02dT00:00:00Z" % (1 + n % 28), "body": "", "comments": []}
        for n in range(50)
    ]

    def fake_gh_issue_list(*args):
        limit = int(args[args.index("--limit") + 1])
        search = args[args.index("--search") + 1] if "--search" in args else ""
        pool = sorted(same_second + older, key=lambda i: (i["updatedAt"], i["number"]), reverse=True)
        for term in search.split():
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
            elif term.startswith("updated:<"):
                pool = [i for i in pool if i["updatedAt"] < term[len("updated:<"):]]
        return json.dumps(pool[:limit])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else None
    assert (code, kept) == (0, sorted(i["number"] for i in same_second + older))


def test_refresh_with_no_cache_over_100_issues_never_repeats_a_gh_issue_list_request_within_the_refresh_2324(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (1 + n // 24, n % 24), "body": "", "comments": []}
        for n in range(1, 251)
    ]
    requests = []

    def fake_gh_issue_list(*args):
        limit = int(args[args.index("--limit") + 1])
        terms = (args[args.index("--search") + 1] if "--search" in args else "").split()
        pool = sorted(issues, key=lambda i: (i["updatedAt"], i["number"]), reverse=True)
        for term in terms:
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
        requests.append((limit, tuple(t for t in terms if t != "sort:updated-desc")))
        return json.dumps(pool[:limit])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, [r for r in requests if requests.count(r) > 1]) == (0, [])


def test_refresh_with_no_cache_and_1700_issues_sharing_one_updated_at_second_under_a_1000_row_search_cap_never_exits_0_with_a_partial_cache_2395(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T12:00:00Z", "body": "", "comments": []}
        for n in range(1, 1701)
    ]

    def fake_gh_issue_list(*args):
        limit = int(args[args.index("--limit") + 1])
        if "--search" in args:
            limit = min(limit, 1000)
        pool = sorted(issues, key=lambda i: (i["updatedAt"], i["number"]), reverse=True)
        for term in (args[args.index("--search") + 1] if "--search" in args else "").split():
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
        return json.dumps(pool[:limit])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else None
    everything = sorted(i["number"] for i in issues)
    assert (code == 0 and kept == everything) or (code != 0 and kept is None), (code, None if kept is None else len(kept))


def test_refresh_with_no_cache_over_one_page_returns_every_issue_when_one_outside_the_first_unsorted_page_was_updated_later_2709(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T%02d:%02d:00Z" % divmod(300 - n, 60), "body": "", "comments": []}
        for n in range(1, 151)
    ]

    def fake_gh_issue_list(*args):
        limit = int(args[args.index("--limit") + 1])
        terms = (args[args.index("--search") + 1] if "--search" in args else "").split()
        if "sort:updated-desc" in terms:
            pool = sorted(issues, key=lambda i: (i["updatedAt"], i["number"]), reverse=True)
        else:
            pool = sorted(issues, key=lambda i: i["number"], reverse=True)
        for term in terms:
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
        return json.dumps(pool[:limit])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else None
    assert (code, kept) == (0, list(range(1, 151)))


def test_refresh_with_a_cache_over_one_page_returns_every_issue_of_its_window_when_one_outside_the_first_unsorted_page_was_updated_later_2709(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 900, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []}]}))
    windowed = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T%02d:%02d:00Z" % divmod(300 - n, 60), "body": "", "comments": []}
        for n in range(1, 151)
    ]
    older = [
        {"number": 1000 + n, "title": "older %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-%02dT00:00:00Z" % (1 + n), "body": "", "comments": []}
        for n in range(5)
    ]

    def fake_gh_issue_list(*args):
        limit = int(args[args.index("--limit") + 1])
        terms = (args[args.index("--search") + 1] if "--search" in args else "").split()
        if "sort:updated-desc" in terms:
            pool = sorted(windowed + older, key=lambda i: (i["updatedAt"], i["number"]), reverse=True)
        else:
            pool = sorted(windowed + older, key=lambda i: i["number"], reverse=True)
        for term in terms:
            if term.startswith("updated:>="):
                pool = [i for i in pool if i["updatedAt"] >= term[len("updated:>="):]]
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
        return json.dumps(pool[:limit])

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    kept = sorted(i["number"] for i in json.loads(cache.read_text())["issues"])
    assert (code, kept) == (0, list(range(1, 151)) + [900])


def test_refresh_whose_fetch_sees_an_issue_updated_after_it_read_it_leaves_a_window_the_next_refresh_reads_it_from_2709(run_cli, monkeypatch, tmp_path):
    import json
    import types

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    real = report_cache.datetime
    clock = {"now": real.datetime(2026, 10, 20, 10, 0, 0, tzinfo=real.timezone.utc)}

    class FakeDatetime(real.datetime):
        @classmethod
        def now(cls, tz=None):
            return clock["now"]

    monkeypatch.setattr(report_cache, "datetime", types.SimpleNamespace(datetime=FakeDatetime, timezone=real.timezone, timedelta=real.timedelta))
    issues = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T00:00:00Z", "body": ""}
        for n in range(1, 4)
    ]
    reads = []
    asked = []

    def fake_gh_issue_list(*args):
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return "[]"
        asked.append("comments" in fields.split(","))
        terms = (args[args.index("--search") + 1] if "--search" in args else "").split()
        pool = list(issues)
        for term in terms:
            if term.startswith("updated:>="):
                pool = [i for i in pool if i["updatedAt"] >= term[len("updated:>="):]]
        answer = json.dumps(pool)
        if not reads:
            issues[1]["updatedAt"] = "2026-10-20T10:00:03Z"
            clock["now"] = real.datetime(2026, 10, 20, 10, 0, 5, tzinfo=real.timezone.utc)
        reads.append(terms)
        return answer

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    first = run_cli(report_cache, ["refresh"], cwd=tmp_path)
    clock["now"] = real.datetime(2026, 10, 20, 10, 1, 0, tzinfo=real.timezone.utc)
    second = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cached = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())["issues"]
    updated = {i["number"]: i["updatedAt"] for i in cached}
    assert (first[0], second[0], updated[2], any(asked)) == (0, 0, "2026-10-20T10:00:03Z", False)

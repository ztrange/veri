"""Cases for the page retries of veri/report_cache.py."""
import importlib

import pytest
from report_cache_support import _graphql_driver  # noqa: F401


def test_refresh_with_no_cache_fetches_in_bounded_pages_and_merges_them_into_the_cache_a_single_answer_would_give_2244(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    everything = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (1 + n // 24, n % 24)}
        for n in range(1, 251)
    ]
    limits = []
    asked = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        asked.append("comments" in fields.split(","))
        limit = int(args[args.index("--limit") + 1])
        limits.append(limit)
        if limit > 100:
            return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")
        pool = sorted(everything, key=lambda i: i["updatedAt"], reverse=True)
        search = args[args.index("--search") + 1] if "--search" in args else ""
        for bound in search.split():
            if bound.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= bound[len("updated:<="):]]
            elif bound.startswith("updated:<"):
                pool = [i for i in pool if i["updatedAt"] < bound[len("updated:<"):]]
        return (0, json.dumps(pool[:limit]), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else []
    assert (code, kept, max(limits), any(asked)) == (0, list(range(1, 251)), 100, False)


def test_refresh_with_no_cache_retries_a_page_whose_gh_read_fails_once_and_still_writes_the_full_cache_2244(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    everything = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (1 + n // 24, n % 24)}
        for n in range(1, 251)
    ]
    failed = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        limit = int(args[args.index("--limit") + 1])
        search = args[args.index("--search") + 1] if "--search" in args else ""
        if search and not failed:
            failed.append(search)
            return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")
        pool = sorted(everything, key=lambda i: i["updatedAt"], reverse=True)
        for bound in search.split():
            if bound.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= bound[len("updated:<="):]]
            elif bound.startswith("updated:<"):
                pool = [i for i in pool if i["updatedAt"] < bound[len("updated:<"):]]
        return (0, json.dumps(pool[:limit]), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else []
    assert (code, kept) == (0, list(range(1, 251)))


def test_refresh_with_no_cache_whose_page_keeps_failing_exits_2_after_bounded_attempts_and_leaves_nothing_in_tdd_2244(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    first_page = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (1 + n // 24, n % 24)}
        for n in range(1, 101)
    ]
    failing_calls = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        if "updated:<=" not in " ".join(args):
            return (0, json.dumps(first_page), "")
        failing_calls.append(args)
        if len(failing_calls) > 50:
            raise AssertionError("retried without bound")
        return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, "504" in err, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (2, "", True, [])


def test_refresh_takes_its_page_retry_count_and_sleep_from_the_one_tunable_reader_2244(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRIES", "2")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    calls = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        calls.append(args)
        if len(calls) > 50:
            raise AssertionError("retried without bound")
        return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, len(calls)) == (2, 2)


def test_refresh_with_no_cache_whose_first_page_fails_every_retry_at_100_fetches_it_again_at_a_smaller_limit_and_writes_the_full_cache_2279(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    everything = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (1 + n // 24, n % 24)}
        for n in range(1, 121)
    ]
    limits = []
    asked = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        asked.append("comments" in fields.split(","))
        limit = int(args[args.index("--limit") + 1])
        limits.append(limit)
        if len(limits) > 100:
            raise AssertionError("retried without bound")
        if limit > 50:
            return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")
        pool = sorted(everything, key=lambda i: i["updatedAt"], reverse=True)
        search = args[args.index("--search") + 1] if "--search" in args else ""
        for bound in search.split():
            if bound.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= bound[len("updated:<="):]]
            elif bound.startswith("updated:<"):
                pool = [i for i in pool if i["updatedAt"] < bound[len("updated:<"):]]
        return (0, json.dumps(pool[:limit]), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = tmp_path / ".tdd" / "report-cache.json"
    kept = sorted(i["number"] for i in json.loads(written.read_text())["issues"]) if written.exists() else []
    assert (code, kept, limits[0], any(asked)) == (0, list(range(1, 121)), 100, False)


def test_refresh_with_no_cache_whose_first_page_fails_at_every_size_exits_2_with_the_gh_message_after_bounded_calls_and_writes_nothing_2279(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    limits = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        limits.append(int(args[args.index("--limit") + 1]))
        if len(limits) > 50:
            raise AssertionError("retried without bound")
        return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, "gh issue list failed: HTTP 504" in err, 0 < len(limits) <= 10, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (2, "", True, True, [])


def test_refresh_with_a_well_formed_cache_retries_a_failed_gh_read_pages_the_updated_issues_and_merges_them_2279(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 900, "title": "old", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []}]}))
    updated = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (1 + n // 24, n % 24)}
        for n in range(1, 251)
    ]
    searches = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        limit = int(args[args.index("--limit") + 1])
        search = args[args.index("--search") + 1] if "--search" in args else ""
        searches.append(search)
        if len(searches) == 1:
            return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")
        pool = sorted(updated, key=lambda i: i["updatedAt"], reverse=True)
        for bound in search.split():
            if bound.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= bound[len("updated:<="):]]
        return (0, json.dumps(pool[:limit]), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    kept = sorted(i["number"] for i in json.loads(cache.read_text())["issues"])
    first = [t for t in searches[0].split() if t.startswith("updated:>=")]
    assert (code, first, kept) == (0, ["updated:>=2026-10-01T00:00:00Z"], list(range(1, 251)) + [900])


def test_refresh_with_a_well_formed_cache_bounds_every_later_page_by_fetched_at_so_older_issues_stay_out_2279(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 900, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []}]}))
    recent = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-%02dT%02d:00:00Z" % (2 + n // 24, n % 24)}
        for n in range(1, 121)
    ]
    older = [
        {"number": 1000 + n, "title": "older %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-%02dT%02d:00:00Z" % (1 + n // 24, n % 24)}
        for n in range(30)
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        limit = int(args[args.index("--limit") + 1])
        search = args[args.index("--search") + 1] if "--search" in args else ""
        pool = sorted(recent + older, key=lambda i: i["updatedAt"], reverse=True)
        for term in search.split():
            if term.startswith("updated:>="):
                pool = [i for i in pool if i["updatedAt"] >= term[len("updated:>="):]]
            if term.startswith("updated:<="):
                pool = [i for i in pool if i["updatedAt"] <= term[len("updated:<="):]]
        return (0, json.dumps(pool[:limit]), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    kept = sorted(i["number"] for i in json.loads(cache.read_text())["issues"])
    assert (code, kept) == (0, list(range(1, 121)) + [900])


def test_refresh_with_many_page_retries_never_asks_for_limit_0_exits_2_and_writes_no_cache_2286(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    monkeypatch.setenv("VERI_PAGE_RETRIES", "10")
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    limits = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        limit = int(args[args.index("--limit") + 1])
        limits.append(limit)
        if limit == 0:
            return (0, "[]", "")
        return (1, "", "HTTP 504: 504 Gateway Timeout (https://api.github.com/graphql)")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, 0 in limits, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (2, False, [])


def test_refresh_reads_an_empty_page_retries_as_empty_and_fails_not_as_the_default_3(fake_processes, run_cli, monkeypatch, tmp_path):
    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    fake_processes.answers({}, default=lambda line, **kwargs: (1, "", "gh: HTTP 502"))
    monkeypatch.setenv("VERI_PAGE_RETRIES", "")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, len(err.splitlines()), err.startswith("report-cache.sh: ValueError:")) == (2, "", 1, True)


def test_refresh_reads_an_empty_page_retry_sleep_as_empty_and_fails_not_as_the_default_2(fake_processes, run_cli, monkeypatch, tmp_path):
    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    fake_processes.answers({}, default=lambda line, **kwargs: (1, "", "gh: HTTP 502"))
    monkeypatch.setattr(report_cache.time, "sleep", lambda seconds: pytest.fail("slept %r" % seconds))
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, len(err.splitlines()), err.startswith("report-cache.sh: ValueError:")) == (2, "", 1, True)

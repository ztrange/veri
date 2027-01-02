"""Cases for veri/report_cache.py rebuilding a cache it cannot update."""
import importlib

from report_cache_support import _graphql_driver  # noqa: F401


def test_refresh_with_a_truncated_cache_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text('{"fetched_at": "2026-10-20T00:00:00Z", "issues": [{"number": 7, "tit')
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    assert [i["number"] for i in json.loads(cache.read_text())["issues"]] == [8]


def test_refresh_with_a_cache_lacking_fetched_at_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"issues": [{"number": 7, "title": "old", "state": "OPEN"}]}))
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    written = json.loads(cache.read_text())
    assert ("fetched_at" in written, [i["number"] for i in written["issues"]]) == (True, [8])


def test_refresh_with_a_cache_lacking_issues_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z"}))
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    written = json.loads(cache.read_text())
    assert ("fetched_at" in written, [i["number"] for i in written["issues"]]) == (True, [8])


def test_refresh_with_a_cache_that_is_a_json_list_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps([{"number": 1}]))
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    written = json.loads(cache.read_text())
    assert ("fetched_at" in written, [i["number"] for i in written["issues"]]) == (True, [8])


def test_refresh_with_a_cache_that_is_a_json_null_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text("null")
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    written = json.loads(cache.read_text())
    assert ("fetched_at" in written, [i["number"] for i in written["issues"]]) == (True, [8])


def test_refresh_with_a_corrupt_cache_and_a_failing_gh_issue_list_exits_2_with_the_gh_message_and_leaves_the_corrupt_file_byte_identical_2160(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text('{"fetched_at": "2026-10-01T00:00:00Z", "issues": [{"numb')
    before = cache.read_bytes()

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        return (1, "", "gh: HTTP 502")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, "gh issue list failed" in err, "HTTP 502" in err, cache.read_bytes() == before) == (2, "", True, True, True)


def test_refresh_with_a_well_formed_cache_searches_updated_since_fetched_at_and_writes_nothing_to_stderr_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "old", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []}]}))
    calls = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        calls.append(args)
        return (0, "[]", "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    searches = [t for c in calls if "--search" in c for t in c[c.index("--search") + 1].split()
                if t.startswith("updated:>=")]
    assert (code, err, searches) == (0, "", ["updated:>=2026-10-01T00:00:00Z"])


def test_refresh_with_a_cache_that_is_not_utf8_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_bytes(b'{"fetched_at": "\xff\xfe\x80", "issues": []}')
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    assert [i["number"] for i in json.loads(cache.read_text())["issues"]] == [8]


def test_refresh_with_a_cache_whose_fetched_at_is_not_a_string_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": 5, "issues": [{"number": 7, "title": "old", "state": "OPEN"}]}))
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]
    searched = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        fields = args[args.index("--json") + 1]
        if fields == "number,comments":
            return (0, "[]", "")
        searched.append(("updated:>=" in " ".join(args), "comments" in fields.split(",")))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "report-cache.json" in err and "rebuilding" in err, searched) == (0, True, [(False, False)])
    assert [i["number"] for i in json.loads(cache.read_text())["issues"]] == [8]


def test_refresh_with_a_cache_whose_cache_format_is_not_2_rebuilds_in_full_and_reads_an_issue_older_than_its_fetched_at_2709(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "issues": [
        {"number": 900, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None}]}))
    live = [
        {"number": 5, "title": "skipped by the old fetch", "state": "CLOSED", "labels": [], "closedAt": "2026-09-20T00:00:00Z",
         "updatedAt": "2026-09-20T00:00:00Z", "body": "", "comments": []},
        {"number": 900, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "body": "", "comments": []},
    ]
    reads = []

    def fake_gh_issue_list(*args):
        terms = (args[args.index("--search") + 1] if "--search" in args else "").split()
        reads.append(terms)
        pool = list(live)
        for term in terms:
            if term.startswith("updated:>="):
                pool = [i for i in pool if i["updatedAt"] >= term[len("updated:>="):]]
        return json.dumps(pool)

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    kept = sorted(i["number"] for i in json.loads(cache.read_text())["issues"])
    windowed = [term for term in reads[0] if term.startswith("updated:>=")]
    assert (code, windowed, kept) == (0, [], [5, 900])


def test_refresh_writes_cache_format_2_so_the_next_refresh_updates_incrementally_with_an_updated_since_term_2709(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    live = [
        {"number": n, "title": "issue %d" % n, "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-05T00:00:00Z", "body": "", "comments": []}
        for n in range(1, 4)
    ]
    reads = []

    def fake_gh_issue_list(*args):
        reads.append((args[args.index("--search") + 1] if "--search" in args else "").split())
        return json.dumps(live)

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    first = run_cli(report_cache, ["refresh"], cwd=tmp_path)
    after_first = len(reads)
    second = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    windowed = [term for term in reads[after_first] if term.startswith("updated:>=")]
    assert (first[0], second[0], len(windowed)) == (0, 0, 1)


def test_refresh_with_a_cache_whose_issues_lack_links_names_it_on_stderr_rebuilds_with_a_full_fetch_and_exits_0_2736(run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"cache_format": 2, "fetched_at": "2026-10-01T00:00:00Z", "issues": [
        {"number": 900, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None}]}))
    live = [
        {"number": 900, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "body": "see #5", "comments": []},
        {"number": 5, "title": "other", "state": "CLOSED", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-20T00:00:00Z", "body": "", "comments": []},
    ]
    reads = []

    def fake_gh_issue_list(*args):
        terms = (args[args.index("--search") + 1] if "--search" in args else "").split()
        reads.append(terms)
        pool = list(live)
        for term in terms:
            if term.startswith("updated:>="):
                pool = [i for i in pool if i["updatedAt"] >= term[len("updated:>="):]]
        return json.dumps(pool)

    monkeypatch.setattr(report_cache.github_issues, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    issues = {i["number"]: i for i in json.loads(cache.read_text())["issues"]}
    windowed = [term for term in reads[0] if term.startswith("updated:>=")]
    named = len(err.strip().splitlines()) == 1 and "links" in err
    assert (code, windowed, named, {n: i.get("links") for n, i in issues.items()}) == (0, [], True, {900: [5], 5: []})

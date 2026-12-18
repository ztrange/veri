"""Cases for veri/report_cache.py."""
import importlib

import pytest


@pytest.fixture(autouse=True)
def _graphql_driver(monkeypatch):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")


def test_no_subcommand_or_an_unknown_one_exits_2_with_the_usage_on_stderr(run_cli):
    report_cache = importlib.import_module("veri.report_cache")

    results = [run_cli(report_cache, argv) for argv in ([], ["bogus"])]

    assert [(code, out) for code, out, _ in results] == [(2, ""), (2, "")]
    assert all(err.startswith("usage: report-cache.sh") for _, _, err in results)


def test_refresh_with_no_cache_writes_every_issue_open_and_closed_with_fetched_at_and_exits_0(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": 7, "title": "open one", "state": "OPEN", "labels": [{"name": "bug"}],
         "closedAt": None, "updatedAt": "2026-10-20T10:00:00Z"},
        {"number": 8, "title": "closed one", "state": "CLOSED", "labels": [],
         "closedAt": "2026-10-21T09:00:00Z", "updatedAt": "2026-10-21T09:00:00Z"},
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    kept = {i["number"]: i for i in cache["issues"]}
    assert (code, sorted(kept), kept[8]["state"], kept[8]["closedAt"], kept[7]["title"], bool(cache["fetched_at"])) == (
        0, [7, 8], "CLOSED", "2026-10-21T09:00:00Z", "open one", True)


@pytest.mark.process("git worktree")
def test_refresh_from_a_linked_worktree_writes_the_cache_under_the_main_working_tree(run_cli, monkeypatch, tmp_path):
    import json
    import subprocess

    report_cache = importlib.import_module("veri.report_cache")
    real_run = subprocess.run
    main = tmp_path / "main"
    linked = tmp_path / "linked"
    main.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    real_run(git + ["init", "-q"], cwd=main, check=True)
    real_run(git + ["commit", "-q", "--allow-empty", "-m", "base"], cwd=main, check=True)
    real_run(git + ["worktree", "add", "-q", "--detach", str(linked)], cwd=main, check=True)
    issues = [{"number": 7, "title": "open one", "state": "OPEN", "labels": [],
               "closedAt": None, "updatedAt": "2026-10-20T10:00:00Z"}]

    def fake_run(args, **kwargs):
        args = [str(arg) for arg in args]
        if args[:3] == ["gh", "issue", "list"]:
            return subprocess.CompletedProcess(args, 0, json.dumps(issues), "")
        return real_run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=linked)

    assert (code, (main / ".tdd" / "report-cache.json").is_file(), (linked / ".tdd" / "report-cache.json").exists()) == (0, True, False)


def test_refresh_carries_the_issue_numbers_under_each_blocked_by_section_empty_when_none(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": 7, "title": "blocked", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T10:00:00Z",
         "body": "## Problem\n\nSee #99.\n\n## Blocked by\n\n- #3\n- #5\n\n## Notes\n\n#42\n"},
        {"number": 8, "title": "free", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T11:00:00Z", "body": "## Problem\n\nx\n\n## Blocked by\n\nNone.\n"},
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    blockers = {i["number"]: i.get("blockedBy") for i in cache["issues"]}
    assert (code, blockers) == (0, {7: [3, 5], 8: []})


def test_refresh_carries_the_wall_seconds_of_the_last_metrics_comment_null_with_a_null_lane_when_none(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    metrics = "### 📊 Metrics\n\nWall time for the issue: %d s, from the last `resume`.\n"
    issues = [
        {"number": 7, "title": "measured", "state": "CLOSED", "labels": [],
         "closedAt": "2026-10-21T09:00:00Z", "updatedAt": "2026-10-21T09:00:00Z",
         "comments": [{"body": metrics % 100}, {"body": "thanks"}, {"body": metrics % 250}]},
        {"number": 8, "title": "unmeasured", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T11:00:00Z", "comments": [{"body": "no report here"}]},
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    walls = {i["number"]: (i.get("wallSeconds"), i.get("lane")) for i in cache["issues"]}
    assert (code, walls) == (0, {7: (250, None), 8: (None, None)})


def test_refresh_carries_links_sorted_deduplicated_from_body_and_comments_without_own_number_2736(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": 7, "title": "PRD 001 parent", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T10:00:00Z",
         "body": "Children: #12 #5 and #12 again, self #7.\n",
         "comments": [{"body": "also #9, #5 and #7"}, {"body": "nothing"}]},
        {"number": 8, "title": "plain", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T11:00:00Z", "body": "no links", "comments": [{"body": "none"}]},
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    links = {i["number"]: i.get("links") for i in cache["issues"]}
    assert (code, links) == (0, {7: [5, 9, 12], 8: []})


def test_refresh_keeps_the_body_of_a_prd_titled_issue_only_and_no_issue_keeps_comments_2736(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [
        {"number": 7, "title": "PRD 001 parent", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T10:00:00Z", "body": "prd prose #5"},
        {"number": 8, "title": "plain", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-20T11:00:00Z", "body": "plain prose"},
    ]
    comments = [{"number": 7, "comments": [{"body": "c"}]}, {"number": 8, "comments": [{"body": "c"}]}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        answer = comments if args[args.index("--json") + 1] == "number,comments" else issues
        return (0, json.dumps(answer), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    shape = {i["number"]: (i.get("body"), "comments" in i) for i in cache["issues"]}
    assert (code, shape) == (0, {7: ("prd prose #5", False), 8: (None, False)})


def test_refresh_reads_the_wall_seconds_from_a_metrics_block_under_another_heading(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    done = "### ✅ Done\n\nMerged.\n\n### 📊 Metrics\n\nWall time for the issue: 321 s, from the last `resume`.\n"
    issues = [
        {"number": 7, "title": "done", "state": "CLOSED", "labels": [],
         "closedAt": "2026-10-21T09:00:00Z", "updatedAt": "2026-10-21T09:00:00Z",
         "comments": [{"body": done}]},
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    walls = {i["number"]: i.get("wallSeconds") for i in cache["issues"]}
    assert (code, walls) == (0, {7: 321})


def test_refresh_with_a_cache_asks_only_for_issues_updated_since_fetched_at_and_merges_them_by_number(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    before = {"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []},
        {"number": 8, "title": "stale", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T11:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []},
    ]}
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps(before))
    received = [
        {"number": 8, "title": "fresh", "state": "CLOSED", "labels": [],
         "closedAt": "2026-10-02T09:00:00Z", "updatedAt": "2026-10-02T09:00:00Z"},
        {"number": 9, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-03T09:00:00Z"},
    ]
    asked = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        if args[args.index("--json") + 1] == "number,comments":
            return (0, "[]", "")
        asked.append([term for i, arg in enumerate(args) if arg == "--search"
                      for term in args[i + 1].split() if term.startswith("updated:>=")])
        return (0, json.dumps(received), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    titles = {i["number"]: i["title"] for i in cache["issues"]}
    assert (code, asked, titles, cache["fetched_at"] > before["fetched_at"]) == (
        0, [["updated:>=2026-10-01T00:00:00Z"]], {7: "kept", 8: "fresh", 9: "new"}, True)


def test_refresh_whose_gh_read_fails_exits_2_with_one_stderr_line_and_leaves_the_cache_byte_identical(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache_file = tmp_path / ".tdd" / "report-cache.json"
    cache_file.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None}]}))
    before = cache_file.read_bytes()

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (1, "", "gh: HTTP 502")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, len(err.splitlines()), "HTTP 502" in err, cache_file.read_bytes() == before) == (2, "", 1, True, True)


def test_refresh_whose_gh_read_is_unparseable_exits_2_with_one_stderr_line_and_leaves_the_cache_byte_identical(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache_file = tmp_path / ".tdd" / "report-cache.json"
    cache_file.write_text(json.dumps({"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None}]}))
    before = cache_file.read_bytes()

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, "<html>rate limited</html>", "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, len(err.splitlines()), err.startswith("report-cache.sh:"), cache_file.read_bytes() == before) == (2, "", 1, True, True)


def test_refresh_reads_the_lane_line_of_the_last_metrics_comment_into_the_issue_lane(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    metrics = "### 📊 Metrics\n\nOutcome: merged.\nLane: %s\nWall time for the issue: 100 s, from the last `resume`.\n"
    issues = [
        {"number": 7, "title": "laned", "state": "CLOSED", "labels": [],
         "closedAt": "2026-10-21T09:00:00Z", "updatedAt": "2026-10-21T09:00:00Z",
         "comments": [{"body": metrics % "old-lane"}, {"body": "thanks"}, {"body": metrics % "fast-lane"}]},
    ]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    lanes = {i["number"]: i.get("lane") for i in cache["issues"]}
    assert (code, lanes) == (0, {7: "fast-lane"})


def test_refresh_reads_through_the_github_port_so_a_bad_gh_driver_exits_2_naming_it_with_no_gh_started(fake_processes, run_cli, monkeypatch, tmp_path):

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    started = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        started.append([str(arg) for arg in args])
        return (0, "[]", "")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setenv("VERI_PAGE_RETRY_SLEEP", "0")
    monkeypatch.setenv("VERI_GH_DRIVER", "bogus")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, out, "VERI_GH_DRIVER" in err, started, (tmp_path / ".tdd" / "report-cache.json").exists()) == (
        2, "", True, [], False)


def test_refresh_whose_os_replace_raises_leaves_the_previous_cache_byte_identical_and_parseable_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import os

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "old", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-19T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None}]}))
    before = cache.read_bytes()
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        return (0, json.dumps(issues), "")

    def failing_replace(src, dst):
        raise OSError("interrupted before replace")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setattr(os, "replace", failing_replace)

    try:
        run_cli(report_cache, ["refresh"], cwd=tmp_path)
    except OSError:
        pass

    after = cache.read_bytes()
    assert (after == before, json.loads(after)["issues"][0]["title"]) == (True, "old")


def test_refresh_that_succeeds_leaves_no_temp_file_in_tdd_beside_the_cache_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z", "cache_format": 2, "issues": []}))
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (0, ["report-cache.json"])


def test_refresh_with_a_stray_temp_file_left_in_tdd_exits_0_and_writes_a_complete_cache_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json.tmp").write_text('{"fetched_at": "2026-10-2')
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [i["number"] for i in written["issues"]]) == (0, [8])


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


def test_two_refreshes_interleaved_mid_write_leave_a_cache_that_parses_whole_from_one_writer_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import os

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    answers = {
        "A": [{"number": 7, "title": "from writer A", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}],
        "B": [{"number": n, "title": "from writer B, a longer answer", "state": "OPEN", "labels": [],
               "closedAt": None, "updatedAt": "2026-10-21T11:00:00Z"} for n in (8, 9)],
    }
    writer = ["A"]
    b_code = []
    b_replaces = []
    real_dump, real_replace = json.dump, os.replace

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, json.dumps(answers[writer[-1]]), "")

    def interleaving_dump(obj, out, **kwargs):
        if writer[-1] == "B":
            return real_dump(obj, out, **kwargs)
        text = json.dumps(obj, **kwargs)
        out.write(text[: len(text) // 2])
        out.flush()
        writer.append("B")
        try:
            b_code.append(report_cache.main(["refresh"]))
        finally:
            writer.pop()
        out.write(text[len(text) // 2:])

    def deferring_replace(src, dst):
        if writer[-1] == "B":
            b_replaces.append((src, dst))
            return None
        return real_replace(src, dst)

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setattr(json, "dump", interleaving_dump)
    monkeypatch.setattr(os, "replace", deferring_replace)

    a_code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)
    b_lost = None
    for src, dst in b_replaces:
        try:
            real_replace(src, dst)
        except OSError as failure:
            b_lost = failure

    titles = {i["title"] for i in json.loads(cache.read_text())["issues"]}
    assert (a_code, b_code, b_lost, titles in ({"from writer A"}, {"from writer B, a longer answer"})) == (0, [0], None, True)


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


def test_refresh_whose_os_replace_raises_removes_its_own_temp_file_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import os

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z", "cache_format": 2, "issues": []}))

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, "[]", "")

    def failing_replace(src, dst):
        raise OSError("interrupted before replace")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setattr(os, "replace", failing_replace)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "interrupted before replace" in err, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (
        2, True, ["report-cache.json"])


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
    tunables = report_cache.tunables
    values = {"VERI_PAGE_RETRIES": "2", "VERI_PAGE_RETRY_SLEEP": "0"}
    real_read = tunables.read
    monkeypatch.setattr(tunables, "read", lambda name, default="", unless_empty=None:
                        values.get(name) or real_read(name, default, unless_empty))
    monkeypatch.setattr(report_cache.time, "sleep", lambda seconds: None)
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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

    first = run_cli(report_cache, ["refresh"], cwd=tmp_path)
    clock["now"] = real.datetime(2026, 10, 20, 10, 1, 0, tzinfo=real.timezone.utc)
    second = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cached = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())["issues"]
    updated = {i["number"]: i["updatedAt"] for i in cached}
    assert (first[0], second[0], updated[2], any(asked)) == (0, 0, "2026-10-20T10:00:03Z", False)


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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    issues = {i["number"]: i for i in json.loads(cache.read_text())["issues"]}
    windowed = [term for term in reads[0] if term.startswith("updated:>=")]
    named = len(err.strip().splitlines()) == 1 and "links" in err
    assert (code, windowed, named, {n: i.get("links") for n, i in issues.items()}) == (0, [], True, {900: [5], 5: []})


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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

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

    monkeypatch.setattr(report_cache.github, "gh_issue_list", fake_gh_issue_list)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "1000-row cap" in err, (tmp_path / ".tdd" / "report-cache.json").exists()) == (2, True, False)


@pytest.mark.parametrize("value", ["x", "0", "-3", "2.5"])
def test_refresh_with_a_bad_comment_chunk_exits_2_naming_the_knob_and_its_value_before_any_gh_call(run_cli, monkeypatch, tmp_path, value):
    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    calls = []
    monkeypatch.setattr(report_cache.github, "gh_issue_list", lambda *args: calls.append(args) or "[]")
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


@pytest.mark.process("git started for real over a scratch repository holding annotated tags cut at set dates")
def test_refresh_records_the_landed_tags_cut_since_status_last_with_name_date_and_subject_and_not_an_older_one(run_cli, monkeypatch, tmp_path):
    import json
    import os
    import subprocess

    report_cache = importlib.import_module("veri.report_cache")
    real_run = subprocess.run

    def git(*words, date=None):
        env = {**os.environ, **({"GIT_COMMITTER_DATE": date} if date else {})}
        return real_run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *words], cwd=tmp_path,
                        check=True, capture_output=True, text=True, env=env).stdout
    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "first")
    git("tag", "-a", "v0.1", "-m", "Old capability", date="2026-01-01T00:00:00Z")
    git("tag", "-a", "v0.2", "-m", "New capability", date="2026-09-01T00:00:00Z")
    git("tag", "-a", "v0.10", "-m", "Newest capability", date="2026-10-01T00:00:00Z")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "status-last").write_text(json.dumps({"time": "2026-06-01T00:00:00Z"}))
    shown = git("tag", "--list", "--format=%(refname:short)\t%(creatordate:format-local:%Y-%m-%d %H:%M)\t%(contents:subject)")
    expected = sorted(tuple(line.split("\t")) for line in shown.splitlines() if not line.startswith("v0.1\t"))

    def fake_run(args, **kwargs):
        args = [str(arg) for arg in args]
        if args[:3] == ["gh", "issue", "list"]:
            return subprocess.CompletedProcess(args, 0, "[]", "")
        return real_run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    record = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text()).get("landed")
    listed = sorted((t["name"], t["date"], t["subject"]) for t in record or [])
    assert (code, listed) == (0, expected), record


def test_refresh_whose_git_tag_list_cannot_start_still_writes_the_cache_with_an_empty_landed_record_and_exits_0(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    issues = [{"number": 7, "title": "open one", "state": "OPEN", "labels": [],
               "closedAt": None, "updatedAt": "2026-10-20T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        args = [str(arg) for arg in args]
        if args[0] == "git" and "tag" in args:
            raise FileNotFoundError(2, "No such file or directory", "git")
        if args[0] == "git":
            return (0, "", "")
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [i["number"] for i in cache["issues"]], cache.get("landed")) == (0, [7], [])


@pytest.mark.process("git started for real over a scratch repository holding annotated tags")
def test_refresh_records_the_since_time_of_status_last_and_the_no_cut_default_0_when_there_is_none(run_cli, monkeypatch, tmp_path):
    import calendar
    import json
    import os
    import subprocess

    report_cache = importlib.import_module("veri.report_cache")
    real_run = subprocess.run
    real_run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "init", "-q"], cwd=tmp_path, check=True)
    real_run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "first"],
             cwd=tmp_path, check=True)
    real_run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "tag", "-a", "v0.1", "-m", "Old"],
             cwd=tmp_path, check=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "status-last").write_text(json.dumps({"time": "2026-06-01T00:00:00Z"}))

    def fake_run(args, **kwargs):
        args = [str(arg) for arg in args]
        if args[:3] == ["gh", "issue", "list"]:
            return subprocess.CompletedProcess(args, 0, "[]", "")
        return real_run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", fake_run)

    def recorded():
        code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)
        return code, json.loads((tmp_path / ".tdd" / "report-cache.json").read_text()).get("since")

    with_file = recorded()
    os.remove(tmp_path / ".tdd" / "status-last")
    without_file = recorded()

    assert (with_file, without_file) == ((0, calendar.timegm((2026, 6, 1, 0, 0, 0))), (0, 0))


@pytest.mark.parametrize("content", ["{not json", "{}", '{"time": "yesterday"}'])
def test_refresh_with_a_malformed_status_last_still_writes_the_cache_with_the_no_cut_default_and_exits_0(fake_processes, run_cli, monkeypatch, tmp_path, content):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "status-last").write_text(content)

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        args = [str(arg) for arg in args]
        if args[0] == "git":
            return (0, "", "")
        return (0, "[]", "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, cache.get("since"), cache.get("landed")) == (0, 0, [])


def test_refresh_over_a_format_2_cache_written_before_the_record_keeps_its_issues_fetches_incrementally_and_writes_the_record(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    before = {"fetched_at": "2026-10-01T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "kept", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-09-30T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None, "links": []},
    ]}
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps(before))
    asked = []

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        args = [str(arg) for arg in args]
        if args[0] == "git":
            return (0, "", "")
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        if args[args.index("--json") + 1] != "number,comments":
            asked.append([term for i, arg in enumerate(args) if arg == "--search"
                          for term in args[i + 1].split() if term.startswith("updated:>=")])
        return (0, "[]", "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, err, asked, [i["number"] for i in cache["issues"]], cache.get("landed"), cache.get("since")) == (
        0, "", [["updated:>=2026-10-01T00:00:00Z"]], [7], [], 0)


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


def test_blocked_by_reads_an_issue_url_as_solvable_issues_does_and_a_heading_with_trailing_whitespace():
    report_cache = importlib.import_module("veri.report_cache")
    url = "## Blocked by\n\n- #3\n- https://github.com/acme/widgets/issues/34\n\n## Notes\n\n#9\n"

    assert (report_cache.blocked_by(url), report_cache.blocked_by("## Blocked by  \n\n- #5\n"),
            report_cache.blocked_by(None), report_cache.blocked_by("no section #4")) == ([3, 34], [5], [], [])


def refresh_from(run_cli, fake_processes, cwd):
    """Runs `refresh` from `cwd` with gh answering one open issue; returns the exit code."""
    import json

    report_cache = importlib.import_module("veri.report_cache")
    issues = [{"number": 7, "title": "open one", "state": "OPEN", "labels": [],
               "closedAt": None, "updatedAt": "2026-10-20T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        args = [str(arg) for arg in args]
        if args[0] == "git":
            return (0, "", "")
        if args[:3] != ["gh", "issue", "list"]:
            raise AssertionError("unexpected call: %s" % " ".join(args))
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)
    return run_cli(report_cache, ["refresh"], cwd=cwd)[0]


def linked_checkout(tmp_path, pointer, admin="main/.git/worktrees/linked", commondir="../.."):
    """A main tree and a linked tree laid out by hand (no git): the linked tree's `.git` file says
    `gitdir: <pointer>` and the admin directory holds a `commondir` file."""
    (tmp_path / "main" / ".git").mkdir(parents=True)
    (tmp_path / admin).mkdir(parents=True)
    (tmp_path / admin / "commondir").write_text(commondir + "\n")
    (tmp_path / "linked").mkdir()
    (tmp_path / "linked" / ".git").write_text("gitdir: %s\n" % pointer)
    return tmp_path / "main", tmp_path / "linked"


def test_refresh_from_a_subdirectory_of_a_linked_worktree_writes_the_cache_under_the_main_working_tree(
        run_cli, monkeypatch, tmp_path, fake_processes):
    main, linked = linked_checkout(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (linked / "src" / "deep").mkdir(parents=True)

    code = refresh_from(run_cli, fake_processes, linked / "src" / "deep")

    assert (code, (main / ".tdd" / "report-cache.json").is_file(), (linked / "src" / "deep" / ".tdd").exists()) == (
        0, True, False)


def test_refresh_from_a_worktree_whose_git_file_holds_a_relative_gitdir_writes_the_cache_under_the_main_working_tree(
        run_cli, monkeypatch, tmp_path, fake_processes):
    main, linked = linked_checkout(tmp_path, "../main/.git/worktrees/linked")

    code = refresh_from(run_cli, fake_processes, linked)

    assert (code, (main / ".tdd" / "report-cache.json").is_file(), (linked / ".tdd").exists()) == (0, True, False)


def test_refresh_from_a_worktree_whose_gitdir_is_not_three_levels_under_the_main_tree_follows_its_commondir(
        run_cli, monkeypatch, tmp_path, fake_processes):
    main, linked = linked_checkout(tmp_path, str(tmp_path / "admin/linked"), admin="admin/linked",
                                   commondir=str(tmp_path / "main/.git"))

    code = refresh_from(run_cli, fake_processes, linked)

    assert (code, (main / ".tdd" / "report-cache.json").is_file(), (tmp_path / ".tdd").exists()) == (0, True, False)


def test_refresh_from_a_worktree_whose_gitdir_has_no_commondir_file_dies_on_the_one_line_entry_refusal(
        run_cli, monkeypatch, tmp_path):
    main, linked = linked_checkout(tmp_path, str(tmp_path / "main/.git/worktrees/linked"))
    (tmp_path / "main/.git/worktrees/linked/commondir").unlink()
    report_cache = importlib.import_module("veri.report_cache")

    code, out, err = run_cli(report_cache, ["refresh"], cwd=linked)

    assert (code, out, len(err.splitlines()), err.startswith("report-cache.sh: FileNotFoundError:"),
            "commondir" in err, "Traceback" in err) == (2, "", 1, True, True, False)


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
            page = int(re.search(r"page=(\d+)", asked).group(1))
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
            page = int(re.search(r"page=(\d+)", asked).group(1))
            listing = "sort=updated" in asked and "order=desc" in asked and "state:all" not in asked
            return (0, json.dumps({"items": items if listing and page == 1 else []}), "")
        return (1, "", "HTTP 403: GraphQL refused")

    fake_processes.answers({"gh": gh})

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    cache = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [(i["number"], i.get("body")) for i in cache["issues"]]) == (0, [(7, "prd prose from rest")])


def test_rest_search_listing_maps_labels_to_names_only_and_null_labels_to_empty_issue_4663(fake_processes, monkeypatch):
    import json

    github = importlib.import_module("veri.github")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    base = {"title": "t", "state": "open", "closed_at": None, "updated_at": "2026-10-20T10:00:00Z",
            "created_at": "2026-10-01T10:00:00Z", "body": "", "html_url": "u"}
    items = [dict(base, number=1, labels=[{"id": 5, "name": "bug", "color": "ff0000"}]),
             dict(base, number=2, labels=None),
             dict(base, number=3)]

    def gh(line, **kwargs):
        if line.startswith("gh api search/issues") and "page=1" in line:
            return (0, json.dumps({"items": items}), "")
        return (0, json.dumps({"items": []}), "")

    fake_processes.answers({"gh": gh})

    rows = json.loads(github.gh_issue_list(
        "--state", "all", "--limit", "10", "--json", "number,labels", "--search", "sort:updated-desc"))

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
        page = re.search(r"page=(\d+)", line)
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
        page = re.search(r"page=(\d+)", line)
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
        import types
        complaints = []
        state = types.SimpleNamespace(seen=["7"], holding=set(), started_at=0)
        world = types.SimpleNamespace(
            last_activity=lambda issue: 0, clock=lambda: 10 ** 9, complain=complaints.append,
            issue_states=lambda issues: dispatch.answered("issue states", dispatch.issue_states, issues), say=lambda text: None)
        code = dispatch._stalled(state, world)
        assert (code, [c.strip() for c in complaints]) == (
            2, ["dispatch.sh: reading issue states failed: HTTP 404: Not Found"])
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

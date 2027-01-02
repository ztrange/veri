"""Cases for the fields veri/report_cache.py carries for each issue."""
import importlib

from report_cache_support import _graphql_driver  # noqa: F401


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


def test_blocked_by_reads_an_issue_url_as_solvable_issues_does_and_a_heading_with_trailing_whitespace():
    report_cache = importlib.import_module("veri.report_cache")
    url = "## Blocked by\n\n- #3\n- https://github.com/acme/widgets/issues/34\n\n## Notes\n\n#9\n"

    assert (report_cache.blocked_by(url), report_cache.blocked_by("## Blocked by  \n\n- #5\n"),
            report_cache.blocked_by(None), report_cache.blocked_by("no section #4")) == ([3, 34], [5], [], [])

"""Cases for veri/report_cache.py."""
import importlib

import pytest
from report_cache_support import _graphql_driver  # noqa: F401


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

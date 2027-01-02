"""In-process cases for veri/workqueue.py: `next`, its reading of the queue and of the issue listing."""
import importlib
import json
import subprocess
import sys

import pytest
from workqueue_support import (
    PS_STARTED,
    fake_git,
    no_ambient_tunables,  # noqa: F401
)


@pytest.fixture
def workqueue():
    return importlib.import_module("veri.workqueue")


def test_next_prints_the_workers_first_queued_item_with_no_open_blocker_reading_blockers_against_the_origin_slug(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    before = (b"beta\t1\tqueued\t\nalpha\t2\trunning\t\nalpha\t012\tqueued\t\nalpha\t14\tqueued\t\n"
              b"alpha\t13\tqueued\t\nalpha\t99\tqueued\t\ngamma\t12\tqueued\t\n")
    queue.write_bytes(before)
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text(json.dumps([
        {"number": 1, "state": "OPEN", "body": ""},
        {"number": 2, "state": "OPEN", "body": ""},
        {"number": 5, "state": "open", "body": ""},
        {"number": 6, "state": "CLOSED", "body": ""},
        {"number": 7, "state": "Open", "body": None},
        {"number": 12, "state": "OPEN", "body": "Work.\n\n## Blocked by\n\n- #5\n- #6\n"},
        {"number": 14, "state": "OPEN", "body": "Work.\n\n## Blocked by\n\n- https://github.com/ztrange/veri/issues/7\n"},
        {"number": 13, "state": "OPEN", "body": "Work.\n\n## Blocked by\n\n- https://github.com/other/repo/issues/7\n- #6\n"},
    ]))
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    fake_git(fake_processes, tmp_path, origin="https://github.com/ztrange/veri.git")
    assert run(["next", "alpha"]) == (0, "13\n", "")
    fake_git(fake_processes, tmp_path, origin="git@github.com:ztrange/veri.git")
    assert run(["next", "alpha"]) == (0, "13\n", "")
    assert run(["next", "gamma"]) == (3, "", "")
    assert run(["next", "delta"]) == (3, "", "")
    fake_git(fake_processes, tmp_path)
    assert run(["next", "alpha"]) == (0, "99\n", "")
    assert queue.read_bytes() == before


def test_next_reads_a_queue_line_of_three_tab_fields_and_a_queued_issue_whose_body_is_null(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    before = b"alpha\t7\tqueued\n"
    queue.write_bytes(before)
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text(json.dumps([{"number": 7, "state": "OPEN", "body": None}]))
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))
    fake_git(fake_processes, tmp_path)

    code = workqueue.main(["next", "alpha"])
    out, err = capsys.readouterr()
    assert (code, out, err) == (0, "7\n", "")
    assert queue.read_bytes() == before


def test_next_fetches_the_listing_first_from_the_fixture_or_gh_pages_returning_2_on_a_failed_page_and_dying_uncaught_on_a_bad_queue_or_listing(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t12\tqueued\t\n")
    fixture = tmp_path / "gh"
    fixture.mkdir()
    listing = "repos/{owner}/{repo}/issues?state=all&per_page=100&page=%d"
    pages = {}
    requests = []

    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if list(args[:3]) == ["git", "remote", "get-url"]:
            return (2, "", "error: No such remote 'origin'\n")
        if list(args[:2]) == ["gh", "api"]:
            requests.append(args[2])
            returncode, stdout, stderr = pages[args[2]]
            if kwargs.get("stderr") is None:
                sys.stderr.write(stderr)
            return (returncode, stdout,
                                               stderr if kwargs.get("stderr") == subprocess.PIPE else None)
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})

    def run(argv):
        requests.clear()
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    def dies(argv, error):
        requests.clear()
        with pytest.raises(error):
            workqueue.main(argv)
        capsys.readouterr()
        return list(requests)

    monkeypatch.setenv("VERI_GH_JSON", str(fixture))
    assert dies(["next", "alpha"], FileNotFoundError) == []
    (fixture / "issues.json").write_text("not json")
    assert dies(["next", "alpha"], json.JSONDecodeError) == []

    monkeypatch.delenv("VERI_GH_JSON")
    first_page = [{"number": 12, "state": "OPEN", "body": ""}] + [{"number": 1000 + n, "state": "CLOSED", "body": ""} for n in range(99)]
    pages.update({listing % 1: (0, json.dumps(first_page) + "\n", ""),
                  listing % 2: (0, "[]\n", "")})
    assert run(["next", "alpha"]) == (0, "12\n", "")
    assert requests == [listing % 1, listing % 2]

    pages[listing % 2] = (1, "", "gh: Server Error (HTTP 502)\n")
    assert run(["next", "alpha"]) == (2, "", "gh: Server Error (HTTP 502)\n")
    assert requests == [listing % 1, listing % 2]

    pages[listing % 2] = (0, "[]\n", "")
    assert dies(["next"], IndexError) == [listing % 1, listing % 2]
    for line in (b"alpha\t12\n", b"alpha\ttwelve\tqueued\t\n"):
        queue.write_bytes(line)
        assert dies(["next", "alpha"], ValueError) == [listing % 1, listing % 2]
    queue.unlink()
    assert dies(["next", "alpha"], FileNotFoundError) == [listing % 1, listing % 2]


def test_next_against_a_gh_that_serves_issues_over_three_pages_and_refuses_repositories_id_with_the_proxys_403_prints_the_same_issue_as_a_single_page(tmp_path, monkeypatch, run_cli, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t71\tqueued\t\nalpha\t73\tqueued\t\n")
    issues = [
        {"number": 70, "state": "closed", "body": ""},
        {"number": 71, "state": "open", "body": "Work.\n\n## Blocked by\n\n- #74\n"},
        {"number": 72, "state": "closed", "body": ""},
        {"number": 73, "state": "open", "body": "Work.\n\n## Blocked by\n\n- #72\n"},
        {"number": 74, "state": "open", "body": ""},
        {"number": 75, "state": "closed", "body": ""},
    ]
    proxy = "gh: Numeric-ID repository paths (repositories/{id}/...) are not supported through this proxy. (HTTP 403)\n"

    def serve(per_page):
        def gh_api(args):
            path = args[2]
            if "repositories/" in path:
                sys.stderr.write(proxy)
                return (1, "", None)
            assert path.startswith("repos/{owner}/{repo}/issues"), path
            page = int(path.rsplit("page=", 1)[1])
            chunk = issues[(page - 1) * per_page:page * per_page]
            if page * per_page < len(issues):
                chunk += [{"number": 1000 + 100 * page + n, "state": "closed", "body": ""} for n in range(100 - len(chunk))]
            return (0, json.dumps(chunk) + "\n", None)

        fake_git(fake_processes, tmp_path, gh_api=gh_api)

    serve(len(issues))
    one = run_cli(workqueue, ["next", "alpha"])
    serve(2)
    three = run_cli(workqueue, ["next", "alpha"])
    assert one == (0, "73\n", "")
    assert three == one


def test_next_against_a_gh_that_refuses_graphql_with_the_403_and_answers_rest_a_page_at_a_time_prints_the_same_issue_stderr_and_exit_code_as_against_a_working_gh_across_more_than_one_page_of_issues(tmp_path, monkeypatch, run_cli, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t20\tqueued\t\nalpha\t22\tqueued\t\n")
    filler = [{"number": 100 + k, "state": "closed", "body": None} for k in range(110)]
    issues = filler + [
        {"number": 5, "state": "open", "body": None},
        {"number": 6, "state": "closed", "body": None},
        {"number": 20, "state": "open", "body": "Work.\n\n## Blocked by\n\n- #5\n"},
        {"number": 22, "state": "open", "body": "Work.\n\n## Blocked by\n\n- #6\n"},
    ]
    refusal = "HTTP 403: GitHub GraphQL is not available from Claude Code sessions; use the REST API (gh api repos/{owner}/{repo}/...)\n"

    def serve(graphql):
        def gh_api(args):
            if args[2] == "graphql":
                assert graphql == "working"
                return (0, "{}\n", None)
            page = int(args[2].rsplit("page=", 1)[1])
            return (0, json.dumps(issues[(page - 1) * 100:page * 100]) + "\n", None)

        def routed(line, **kwargs):
            if graphql == "refused":
                sys.stderr.write(refusal)
                return (1, "", None)
            return (0, "[]\n", None)

        fake_git(fake_processes, tmp_path, origin="https://github.com/ztrange/veri.git", gh_api=gh_api,
                 extra={"gh issue": routed, "gh pr": routed, "gh repo": routed})

    serve("working")
    working = run_cli(workqueue, ["next", "alpha"])
    serve("refused")
    refused = run_cli(workqueue, ["next", "alpha"])
    assert working == (0, "22\n", "")
    assert refused == working


def test_next_through_the_cli_reads_an_issues_document_over_256_kib_as_it_reads_a_small_one(tmp_path, monkeypatch, run_cli, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t2\tqueued\t\nalpha\t3\tqueued\t\n")

    def fixture(name, pad):
        directory = tmp_path / name
        directory.mkdir()
        (directory / "issues.json").write_text(json.dumps([
            {"number": n, "title": "issue %d" % n, "labels": [], "state": "OPEN",
             "body": "## What to build\n\n" + pad + "\n\n## Blocked by\n\n" + ("- #1\n" if n == 2 else "None.\n")}
            for n in range(1, 41)]))
        return directory

    short, long = fixture("short", "short"), fixture("long", "x" * 8192)
    assert (long / "issues.json").stat().st_size > 262144

    small = run_cli(workqueue, ["next", "alpha"], env={"VERI_GH_JSON": str(short)})
    large = run_cli(workqueue, ["next", "alpha"], env={"VERI_GH_JSON": str(long)})
    assert small == (0, "3\n", "")
    assert large == small

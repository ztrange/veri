"""In-process cases for veri/wait_ci.py: reading the checks of the head sha it was given."""
import importlib
import json
import re

import pytest
from wait_ci_support import (
    COMMITS,
    FULL_SHA,
    OPEN_PULL,
    PR,
    PULL,
    SHA,
    STATUS,
    UNREACHABLE,
    check_run,
    kept,
    legacy,
    make_fake_processes,
    served,
    sha_bodies,
)

from process_fakes import installer


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_reads_the_given_shas_own_check_runs_to_pending_unreadable_red_green_or_never_green_on_all_skipped(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(name, status, conclusion=None):
        return check_run(name, FULL_SHA, status, conclusion)
    by_sha = f"wait-ci.sh: could not read the checks of {FULL_SHA}\n"

    def waited(name, pages, statuses=(), state="pending"):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        served(fake_processes, sha_bodies(pages, statuses, state))
        return run_cli(wait_ci, [PR, "60", "60", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    success = run("gates", "completed", "success")
    observed = {
        "in progress": waited("race", [[run("gates", "in_progress")]]),
        "unreadable": waited("unread", [UNREACHABLE]),
        "failure": waited("redsha", [[run("gates", "completed", "failure")]]),
        "neutral and skipped beside in progress": waited("quietsha", [[
            run("lint", "completed", "neutral"), run("docs", "completed", "skipped"), run("gates", "in_progress")]]),
        "failure beyond the first page": waited("pagedsha", [
            [run(f"gates-{i}", "completed", "success") for i in range(1, 101)],
            [run("gates-101", "completed", "failure")]]),
        "runs and statuses all succeeded": waited("greensha", [[success]], [legacy("success")], "success"),
        "all skipped": waited("skippedsha", [[run("gates", "completed", "skipped"), run("docs", "completed", "skipped")]]),
    }

    assert observed == {
        "in progress": (3, "", ""),
        "unreadable": (2, "", "gh: error connecting to api.github.com\n" * 3 + by_sha),
        "failure": (1, "gates\n", ""),
        "neutral and skipped beside in progress": (3, "", ""),
        "failure beyond the first page": (1, "gates-101\n", ""),
        "runs and statuses all succeeded": (0, "", ""),
        "all skipped": (3, "", ""),
    }


def test_main_reads_the_shas_legacy_statuses_and_with_no_head_sha_the_rest_pull_head_whether_graphql_works_or_is_refused(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(status, conclusion=None):
        return check_run("gates", FULL_SHA, status, conclusion)
    by_sha = "gh: error connecting to api.github.com\n" * 3 + f"wait-ci.sh: could not read the checks of {FULL_SHA}\n"
    refusal = ("HTTP 403: GitHub GraphQL is not available from Claude Code sessions; "
               "use the REST API (gh api repos/{owner}/{repo}/...)\n")

    def waited(name, runs, status=None, given=FULL_SHA, graphql="working"):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        bodies = {
            PULL: OPEN_PULL,
            f"{COMMITS}/check-runs?page=1": runs if isinstance(runs, tuple) else json.dumps(
                {"total_count": len(runs), "check_runs": runs}),
            f"{COMMITS}/check-runs?page=2": json.dumps({"total_count": 0, "check_runs": []}),
            f"{COMMITS}/status": status if status is not None else json.dumps(
                {"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}),
        }
        served(fake_processes, bodies, lambda line: graphql == "refused" and (
            line.split(" ")[1] in ("issue", "pr", "repo") or line.startswith("gh api graphql")) and (1, "", refusal))
        return run_cli(wait_ci, [PR, "60", "60"] + ([given] if given else []), env={"VERI_POLL": "0"}, cwd=work)

    def statuses(state, *contexts):
        return json.dumps({"state": state, "sha": FULL_SHA, "total_count": len(contexts), "statuses": list(contexts)})

    success = run("completed", "success")
    observed = {
        "legacy failure": waited("statussha-failure", [success], statuses("failure", legacy("failure"))),
        "legacy error": waited("statussha-error", [success], statuses("error", legacy("error"))),
        "status unreadable": waited("unstatus", [success], UNREACHABLE),
        "status with no statuses key": waited(
            "nostatuses", [success], json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0})),
        "legacy pending": waited("pendingstatus", [success], statuses("pending", legacy("pending"))),
        "no runs and no statuses": waited("nonesha", []),
        "no head-sha, own run in progress": waited("nohead", [run("in_progress")], given=None),
    }
    for route in ("working", "refused"):
        for want, runs, status in (
                ("green", [success], statuses("success")),
                ("red", [run("completed", "failure")], None),
                ("pending", [run("in_progress")], None),
                ("unread", UNREACHABLE, None)):
            observed[f"no head-sha, {route} GraphQL, {want}"] = waited(
                f"gql-{route}-{want}", runs, status, given=None, graphql=route)

    assert observed == {
        "legacy failure": (1, "", ""),
        "legacy error": (1, "", ""),
        "status unreadable": (2, "", by_sha),
        "status with no statuses key": (0, "", ""),
        "legacy pending": (3, "", ""),
        "no runs and no statuses": (3, "", ""),
        "no head-sha, own run in progress": (3, "", ""),
        **{f"no head-sha, {route} GraphQL, {want}": answer
           for route in ("working", "refused")
           for want, answer in (("green", (0, "", "")), ("red", (1, "gates\n", "")),
                                ("pending", (3, "", "")), ("unread", (2, "", by_sha)))},
    }


def test_main_reads_the_rest_head_large_documents_and_every_check_run_page_and_names_the_sha_on_a_failed_later_page(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(name, conclusion):
        return check_run(name, FULL_SHA, "completed", conclusion)
    other = "fedcba9876543210fedcba9876543210fedcba98"
    proxy = ("gh: Numeric-ID repository paths (repositories/{id}/...) are not supported through this proxy. "
             "Use repos/{owner}/{repo}/... endpoints instead. (HTTP 403)\n")
    bad_gateway = (1, "", "gh: error connecting to api.github.com\n")
    sizes = {}

    def waited(name, pages, statuses=(), broken=None):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([bad_gateway if n == broken else page for n, page in enumerate(pages, start=1)],
                            statuses, "success")
        sizes[name] = [len(bodies[f"{COMMITS}/check-runs?page=1"]), len(bodies[f"{COMMITS}/status"])]
        served(fake_processes, bodies, lambda line: (
            (1, "", proxy) if "repositories/" in line else
            (0, json.dumps({"headRefOid": other, "statusCheckRollup": []}), "") if line.startswith("gh pr view")
            else None))
        return run_cli(wait_ci, [PR, "60", "60", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    def padded(pad):
        return ([dict(run(f"gates-{n}", "success"), output={"summary": pad}) for n in range(40)],
                [{"context": f"legacy-{n}", "state": "success", "description": pad} for n in range(40)])

    short_runs, short_statuses = padded("short")
    long_runs, long_statuses = padded("x" * 8192)
    paged = [[run("gates-1", "success"), run("gates-2", "neutral")],
             [run("gates-3", "success"), run("gates-4", "skipped")],
             [run("gates-5", "failure")]]
    full_pages = [page + [run("filler", "success")] * (100 - len(page)) for page in paged[:-1]] + paged[-1:]
    by_sha = "gh: error connecting to api.github.com\n" * 3 + f"wait-ci.sh: could not read the checks of {FULL_SHA}\n"

    observed = {
        "REST head while pr view reports another": waited("rest-only", [[run("gates", "success")]],
                                                          [legacy("success")]),
        "small documents": waited("large-short", [short_runs], short_statuses),
        "documents over 256 KiB": waited("large-long", [long_runs], long_statuses),
        "both large documents over 256 KiB": all(size > 262144 for size in sizes["large-long"]),
        "five runs on one page": waited("proxy-one", [[r for page in paged for r in page]]),
        "the same runs over three pages": waited("proxy-three", full_pages),
        "first and only page fails": waited("flaky-1", full_pages, broken=1),
        "a later page fails": waited("flaky-2", full_pages, broken=2),
    }

    assert observed == {
        "REST head while pr view reports another": (0, "", ""),
        "small documents": (0, "", ""),
        "documents over 256 KiB": (0, "", ""),
        "both large documents over 256 KiB": True,
        "five runs on one page": (1, "gates-5\n", ""),
        "the same runs over three pages": (1, "gates-5\n", ""),
        "first and only page fails": (2, "", by_sha),
        "a later page fails": (2, "", by_sha),
    }


def test_main_exits_1_on_101_check_runs_whose_last_failed_served_at_the_page_size_asked_for_issue_6310(
        monkeypatch, capsys, tmp_path, wait_ci):
    runs = [check_run(f"gates-{n}", SHA, "completed", "success") for n in range(100)]
    runs.append(check_run("last", SHA, "completed", "failure"))

    def answer(line, **_):
        if line == PULL:
            return 0, json.dumps({"mergeable": True, "head": {"sha": SHA}}), ""
        if line == STATUS:
            return 0, json.dumps({"statuses": []}), ""
        if "/check-runs" in line:
            asked = dict(re.findall(r"[?&](per_page|page)=(\d+)", line))
            size, page = int(asked.get("per_page", 30)), int(asked.get("page", 1))
            return 0, json.dumps({"total_count": len(runs), "check_runs": runs[(page - 1) * size:page * size]}), ""
        return 0, "0\n", ""

    monkeypatch.chdir(tmp_path)
    installer(monkeypatch).answers({}, default=answer)

    code = wait_ci.main([PR, "60", "120", SHA])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (1, "last\n", "")


def test_main_records_no_deadline_and_ends_its_slice_with_3_while_the_pull_head_differs_from_the_given_sha_issue_1896(
        tmp_path, wait_ci, fake_processes, run_cli):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    behind = f"gh api repos/o/r/commits/{other}"
    bodies = {
        PULL: json.dumps({"number": 1, "state": "open", "draft": False, "head": {"sha": other}}),
        f"{behind}/status": json.dumps({"state": "pending", "sha": other, "total_count": 0, "statuses": []}),
        f"{behind}/check-runs?page=1": json.dumps({"total_count": 1, "check_runs": [check_run("gates", other, "in_progress")]}),
        f"{behind}/check-runs?page=2": json.dumps({"total_count": 1, "check_runs": []}),
    }

    served(fake_processes, bodies)
    code, _, _ = run_cli(wait_ci, [PR, "120", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, sorted(p.name for p in kept(work / ".tdd"))) == (3, [f"ci-head-{FULL_SHA}"])


def test_main_records_the_deadline_at_the_first_call_that_sees_the_given_head_and_a_later_call_inherits_it_issue_1896(
        tmp_path, wait_ci, fake_processes, run_cli):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    head = {"sha": other}
    argv = [PR, "120", "600", FULL_SHA]
    bodies = {
        PULL: lambda: json.dumps({"number": 1, "state": "open", "draft": False, "head": {"sha": head["sha"]}}),
    }
    for sha in (other, FULL_SHA):
        base = f"gh api repos/o/r/commits/{sha}"
        bodies.update({
            f"{base}/status": json.dumps({"state": "pending", "sha": sha, "total_count": 0, "statuses": []}),
            f"{base}/check-runs?page=1": json.dumps({"total_count": 1, "check_runs": [check_run("gates", sha, "in_progress")]}),
            f"{base}/check-runs?page=2": json.dumps({"total_count": 1, "check_runs": []}),
        })

    readings = served(fake_processes, {}, lambda line: bodies[line]() if line == PULL else bodies.get(line))
    behind = run_cli(wait_ci, argv, env={"VERI_POLL": "0"}, cwd=work)
    readings.fresh = True
    recorded_behind = mark.exists()
    head["sha"] = FULL_SHA
    first_seen = len(readings)
    readings.fresh = True
    at_head = run_cli(wait_ci, argv, env={"VERI_POLL": "0"}, cwd=work)
    recorded = mark.read_text()
    readings.fresh = True
    later = run_cli(wait_ci, argv, env={"VERI_POLL": "0"}, cwd=work)

    assert (behind, recorded_behind, at_head, recorded, later, mark.read_text()) == (
        (3, "", ""), False, (3, "", ""), f"{60 * first_seen + 600}\n", (3, "", ""), f"{60 * first_seen + 600}\n")


def test_main_with_no_head_sha_records_the_deadline_for_the_pull_head_on_its_first_pending_call_issue_1896(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    base = f"gh api repos/o/r/commits/{FULL_SHA}"
    bodies = {
        PULL: json.dumps({"number": 1, "state": "open", "draft": False, "head": {"sha": FULL_SHA}}),
        f"{base}/status": json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}),
        f"{base}/check-runs?page=1": json.dumps({"total_count": 1, "check_runs": [check_run("gates", FULL_SHA, "in_progress")]}),
        f"{base}/check-runs?page=2": json.dumps({"total_count": 1, "check_runs": []}),
    }

    served(fake_processes, bodies)
    code, _, _ = run_cli(wait_ci, [PR, "120", "600"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text()) == (3, "600\n")


def test_main_keys_its_deadline_mark_by_the_head_sha_it_was_given_not_by_the_pull_requests_head_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    wanted = "0123456789abcdef0123456789abcdef01234567"
    (work / ".tdd" / f"ci-deadline-{wanted}").write_text("0\n")
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("999999\n")
    reads = []

    def answer(line):
        if line == PULL:
            return OPEN_PULL
        if line == f"{COMMITS}/status":
            reads.append(line)
            return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, sha_bodies([[]], [], "pending"), answer)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", wanted], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(reads)) == (2, 3)


def test_main_refuses_a_head_sha_that_is_not_40_hex_with_2_and_one_stderr_line_naming_it_before_any_process_issue_3099(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    observed = []
    for given in (FULL_SHA[:10], FULL_SHA + "0", "z" * 40):
        lines = []

        def answer(line, lines=lines):
            lines.append(line)
            return OPEN_PULL if line == PULL else None

        clock = served(fake_processes, sha_bodies([[]], [], "pending"), answer)
        code, out, err = run_cli(wait_ci, [PR, "5", "5", given], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, out, err.count("\n"), given in err, "40" in err, len(lines) + len(clock)))

    assert observed == [(2, "", 1, True, True, 0)] * 3


def test_main_refuses_an_uppercase_40_hex_head_sha_with_2_issue_3099(tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    served(fake_processes, sha_bodies([[]], [], "pending"), lambda line: OPEN_PULL if line == PULL else None)
    code, out, err = run_cli(wait_ci, [PR, "5", "5", FULL_SHA.upper()], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, err.count("\n")) == (2, "", 1)

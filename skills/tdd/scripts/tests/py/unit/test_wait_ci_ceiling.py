"""In-process cases for veri/wait_ci.py: the deadline from the CI workflow's recent runs and the VER_CI_CEILING cap."""
import importlib
import json

import pytest
from wait_ci_support import COMMITS, FULL_SHA, PR, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_records_a_deadline_from_the_ci_workflows_recent_runs_or_its_capped_total_and_caps_its_slice(
        tmp_path, wait_ci, fake_processes, run_cli):
    paths = {"CI": ".github/workflows/ci.yml", "Pages": ".github/workflows/pages.yml"}

    def ci_runs(rows):
        return [{"databaseId": 1000 - n, "workflowName": wf, "path": paths[wf], "status": status,
                 "conclusion": conclusion, "startedAt": "2026-09-28T10:00:00Z",
                 "updatedAt": "2026-09-28T10:%02d:%02dZ" % divmod(seconds, 60)}
                for n, (wf, status, conclusion, seconds) in enumerate(rows)]

    def listed(line, runs):
        args = line.split(" ")[3:]
        def opt(*names):
            return next((args[i + 1] for i, a in enumerate(args[:-1]) if a in names), None)
        workflow, status = opt("--workflow", "-w"), opt("--status", "-s")
        runs = [r for r in runs if workflow is None or workflow in (r["workflowName"], r["path"])]
        runs = [r for r in runs if status is None or status in (r["status"], r["conclusion"])]
        return runs[:int(opt("--limit", "-L") or 20)]

    def waited(name, argv, runs=(), fails=False):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
        listings = []

        def run_list(line):
            if not line.startswith("gh run list "):
                return None
            listings.append(line)
            return (1, "", "HTTP 502: Bad Gateway\n") if fails else (0, json.dumps(listed(line, ci_runs(runs))), "")

        readings = served(fake_processes, bodies, run_list)
        code, out, err = run_cli(wait_ci, [PR] + argv, env={"VERI_POLL": "0"}, cwd=work)
        mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
        recorded = int(mark.read_text()) - readings[0] if mark.exists() else None
        return code, out, err, recorded, readings[-1] - readings[0], bool(listings)

    def done(conclusion, seconds):
        return ("CI", "completed", conclusion, seconds)
    mixed = [("CI", "in_progress", "", 3000), ("Pages", "completed", "success", 3000), done("success", 200),
             done("cancelled", 3000), done("failure", 220), done("skipped", 3000), done("success", 160),
             done("success", 230), done("failure", 190), done("success", 3000)]
    def five(*seconds):
        return [done(c, s) for c, s in zip(("success", "failure", "success", "success", "failure"), seconds, strict=True)]
    few = [done("success", 100), done("cancelled", 3000), done("failure", 120), done("skipped", 3000),
           done("success", 80)]
    fewer = "wait-ci.sh: fewer than 5 success or failure runs of workflow CI found; bounding the wait at 540 s\n"
    silent = "HTTP 502: Bad Gateway\nwait-ci.sh: gh run list could not answer; bounding the wait at 540 s\n"

    observed = {
        "omitted total, 2 × mean of 5": waited("computed-omitted", ["60"], mixed),
        "empty total, 2 × mean of 5": waited("computed-empty", ["60", "", FULL_SHA], mixed),
        "25 skipped runs first": waited("computed-deep", ["60"], [done("skipped", 3000)] * 25 + five(100, 120, 80, 110, 90)),
        "60 skipped runs first": waited("computed-deeper", ["60"], [done("skipped", 3000)] * 60 + five(150, 130, 170, 140, 160)),
        "slow runs, not capped at 600": waited("computed-slow", ["60"], five(400, 420, 380, 450, 350)),
        "fewer than 5 runs": waited("computed-few", ["60"], few),
        "gh run list fails": waited("computed-gh-fail", ["60"], mixed, fails=True),
        "slice 900, total 600": waited("slice-cap", ["900", "600", FULL_SHA], mixed),
        "explicit total 300": waited("explicit-low", ["60", "300", FULL_SHA], mixed, fails=True),
        "explicit total 1200": waited("explicit-high", ["60", "1200", FULL_SHA], mixed, fails=True),
    }

    assert observed == {
        "omitted total, 2 × mean of 5": (3, "", "", 400, 60, True),
        "empty total, 2 × mean of 5": (3, "", "", 400, 60, True),
        "25 skipped runs first": (3, "", "", 200, 60, True),
        "60 skipped runs first": (3, "", "", 300, 60, True),
        "slow runs, not capped at 600": (3, "", "", 800, 60, True),
        "fewer than 5 runs": (3, "", fewer, 540, 60, True),
        "gh run list fails": (3, "", silent, 540, 60, True),
        "slice 900, total 600": (3, "", "", 600, 540, False),
        "explicit total 300": (3, "", "", 300, 60, False),
        "explicit total 1200": (3, "", "", 600, 60, False),
    }


def test_main_records_a_deadline_1500_s_past_its_first_call_when_ver_ci_ceiling_is_1800_issue_5290(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "ceiling"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    readings = served(fake_processes, bodies)
    code, out, err = run_cli(wait_ci, [PR, "1500", "1500", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": "1800"}, cwd=work)
    recorded = int((work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text()) - readings[0]
    assert (code, recorded) == (3, 1500)


def test_main_keeps_polling_a_pending_pr_until_1500_s_into_the_call_when_ver_ci_ceiling_is_1800_issue_5290(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "slice-ceiling"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    readings = served(fake_processes, bodies)
    code, out, err = run_cli(wait_ci, [PR, "1500", "1500", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": "1800"}, cwd=work)
    assert (code, readings[-1] - readings[0]) == (3, 1500)


@pytest.mark.parametrize(("seconds", "expected"), [(1620, 3240), (400, 800)])
def test_main_records_twice_the_mean_of_the_last_five_runs_even_above_600_s_when_ver_ci_ceiling_is_unset_issue_5470(
        tmp_path, wait_ci, fake_processes, run_cli, seconds, expected):
    work = tmp_path / "unset-ceiling"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    runs = json.dumps([{"databaseId": 1000 - n, "conclusion": "success", "startedAt": "2026-09-28T10:00:00Z",
                        "updatedAt": "2026-09-28T10:%02d:%02dZ" % divmod(seconds, 60)} for n in range(5)])

    def run_list(line):
        return (0, runs, "") if line.startswith("gh run list ") else None

    readings = served(fake_processes, bodies, run_list)
    code, out, err = run_cli(wait_ci, [PR, "60", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    recorded = int((work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text()) - readings[0]
    assert (code, recorded) == (3, expected)


@pytest.mark.parametrize(("ceiling", "expected"), [("600", 600), ("1800", 1800)])
def test_main_caps_its_computed_deadline_at_the_ver_ci_ceiling_set_600_included_issue_5470(
        tmp_path, wait_ci, fake_processes, run_cli, ceiling, expected):
    work = tmp_path / "set-ceiling"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    runs = json.dumps([{"databaseId": 1000 - n, "conclusion": "success", "startedAt": "2026-09-28T10:00:00Z",
                        "updatedAt": "2026-09-28T10:16:40Z"} for n in range(5)])

    def run_list(line):
        return (0, runs, "") if line.startswith("gh run list ") else None

    readings = served(fake_processes, bodies, run_list)
    code, out, err = run_cli(wait_ci, [PR, "60", "", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": ceiling}, cwd=work)
    recorded = int((work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text()) - readings[0]
    assert (code, recorded) == (3, expected)


@pytest.mark.parametrize("unreadable", [True, False], ids=["gh fails", "fewer than 5 runs"])
def test_main_called_again_on_each_exit_3_answers_0_on_checks_green_at_1080_s_when_ver_ci_ceiling_is_1800_and_the_ci_runs_cannot_be_read_issue_5411(
        tmp_path, wait_ci, fake_processes, run_cli, unreadable):
    work = tmp_path / "slow-ci"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[]], [], "pending")
    clock = []

    def answered(line):
        if line.startswith("gh run list "):
            return (1, "", "HTTP 502: Bad Gateway\n") if unreadable else (0, "[]", "")
        if line == f"{COMMITS}/check-runs?page=1":
            done = bool(clock[0]) and clock[0][-1] - clock[0][0] >= 1080
            runs = [check_run(name, FULL_SHA, "completed", "success") if done else check_run(name, FULL_SHA, "in_progress")
                    for name in ("test", "e2e", "integration")]
            return 0, json.dumps({"total_count": 3, "check_runs": runs}), ""
        return None

    clock.append(served(fake_processes, bodies, answered))
    codes = []
    while not codes or codes[-1] == 3 and len(codes) < 5:
        codes.append(run_cli(wait_ci, [PR, "540", "", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": "1800"}, cwd=work)[0])
    assert (codes, clock[0][-1] - clock[0][0] >= 1080) == ([3, 0], True)


def test_main_ends_its_540_s_call_at_540_s_with_exit_3_on_a_ci_still_running_when_ver_ci_ceiling_is_1800_issue_5411(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "bounded-slice"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("integration", FULL_SHA, "in_progress")]], [], "pending")
    slow = json.dumps([{"databaseId": 1000 - n, "conclusion": "success", "startedAt": "2026-09-28T10:00:00Z",
                        "updatedAt": "2026-09-28T10:18:00Z"} for n in range(5)])
    readings = served(fake_processes, bodies, lambda line: (0, slow, "") if line.startswith("gh run list ") else None)
    code, out, err = run_cli(wait_ci, [PR, "540", "", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": "1800"}, cwd=work)
    assert (code, readings[-1] - readings[0]) == (3, 540)


def test_main_ends_its_call_at_540_s_with_exit_3_on_a_ci_still_running_when_ver_ci_ceiling_is_its_default_600_issue_5411(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "default-slice"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run(name, FULL_SHA, "in_progress") for name in ("test", "e2e", "integration")]],
                        [], "pending")
    slow = json.dumps([{"databaseId": 1000 - n, "conclusion": "success", "startedAt": "2026-09-28T10:00:00Z",
                        "updatedAt": "2026-09-28T10:16:40Z"} for n in range(5)])
    readings = served(fake_processes, bodies, lambda line: (0, slow, "") if line.startswith("gh run list ") else None)
    code, out, err = run_cli(wait_ci, [PR, "540", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    assert (code, readings[-1] - readings[0]) == (3, 540)


@pytest.mark.parametrize("unreadable", [True, False], ids=["gh fails", "fewer than 5 runs"])
@pytest.mark.parametrize("ceiling, bound", [("300", 300), ("600", 540), ("1800", 1800)])
def test_main_bounds_the_wait_at_540_or_the_ver_ci_ceiling_set_when_the_ci_runs_cannot_be_read_issue_5290(
        tmp_path, wait_ci, fake_processes, run_cli, ceiling, bound, unreadable):
    work = tmp_path / "fallback-ceiling"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")

    def run_list(line):
        if not line.startswith("gh run list "):
            return None
        return (1, "", "HTTP 502: Bad Gateway\n") if unreadable else (0, "[]", "")

    readings = served(fake_processes, bodies, run_list)
    code, out, err = run_cli(wait_ci, [PR, "60", "", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": ceiling}, cwd=work)
    recorded = int((work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text()) - readings[0]
    assert (code, recorded, f"bounding the wait at {bound} s\n" in err) == (3, bound, True)


@pytest.mark.parametrize("env, expected", [
    ({}, (3, 600, 540)),
    ({"VERI_CI_CEILING": ""}, (3, 600, 540)),
    ({"VERI_CI_CEILING": "600"}, (3, 600, 540)),
    ({"VERI_CI_CEILING": "0"}, (3, 0, 0)),
    ({"VERI_CI_CEILING": "300"}, (3, 300, 300)),
], ids=["unset", "empty", "600", "zero", "300"])
def test_main_caps_arguments_of_1500_s_at_540_slice_and_600_total_unless_ver_ci_ceiling_names_another_issue_5290(
        tmp_path, wait_ci, fake_processes, run_cli, env, expected):
    work = tmp_path / "caps"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    readings = served(fake_processes, bodies)
    code, out, err = run_cli(wait_ci, [PR, "1500", "1500", FULL_SHA], env={"VERI_POLL": "0", **env}, cwd=work)
    recorded = int((work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text()) - readings[0]
    assert (code, recorded, readings[-1] - readings[0]) == expected

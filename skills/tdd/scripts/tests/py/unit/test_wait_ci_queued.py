"""In-process cases for veri/wait_ci.py: checks that stay queued or that GitHub never started."""
import importlib
import json

import pytest
from wait_ci_support import (
    FULL_SHA,
    PAGE_1,
    PAGE_2,
    PR,
    PULL,
    SHA,
    STATUS,
    check_run,
    make_fake_processes,
    served,
    sha_bodies,
)


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_records_no_deadline_while_every_pending_check_is_queued_and_counts_one_from_the_first_in_progress_call_issue_2145(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    rollup = {"runs": [check_run("gates", FULL_SHA, "queued")]}

    def answer(line):
        return sha_bodies([rollup["runs"]], [], "pending").get(line)

    served(fake_processes, {}, answer)
    observed = []
    # The clock reads 0, 60, ... and each pending call reads it twice: queued first at 0, in
    # progress first at 240, so the deadline is 240 + 300 = 540, and the call at 360 is still
    # inside it. Counted from the first queued sighting it would be 300, and that call answers 2.
    for runs in ([check_run("gates", FULL_SHA, "queued")], [check_run("gates", FULL_SHA, "queued")],
                 [check_run("gates", FULL_SHA, "in_progress")],
                 [check_run("gates", FULL_SHA, "in_progress")],
                 [check_run("gates", FULL_SHA, "completed", "success")]):
        rollup["runs"] = runs
        code, _, _ = run_cli(wait_ci, [PR, "60", "300", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, mark.exists()))

    assert observed == [(3, False), (3, False), (3, True), (3, True), (0, True)]


@pytest.mark.parametrize("queue_wait, limit", [(None, 3600), ("", 3600), ("120", 120)])
def test_main_exits_2_saying_the_checks_never_started_when_they_stay_queued_past_the_queue_wait_issue_2145(
        tmp_path, wait_ci, fake_processes, run_cli, queue_wait, limit):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "queued")]], [], "pending")
    clock = {"now": 1000}

    def answer(line, **_):
        if line == "date +%s":
            clock["now"] += 30
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        return 0, bodies[line], ""

    fake_processes(answer)
    env = {"VERI_POLL": "0"}
    if queue_wait is not None:
        env["VERI_CI_QUEUE_WAIT"] = queue_wait
    first, _, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env=env, cwd=work)
    queued_at = int((work / ".tdd" / f"ci-queued-{FULL_SHA}").read_text())
    clock["now"] = queued_at + limit - 120
    at_limit, _, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env=env, cwd=work)
    clock["now"] = queued_at + limit + 1 - 60
    past_limit, _, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env=env, cwd=work)

    assert (first, at_limit, past_limit, "never started" in err) == (3, 3, 2, True)


def test_main_exits_2_naming_the_checks_and_githubs_message_without_a_rerun_on_a_head_github_never_started_issue_6365(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6365")
    message = "The job was not started because an Actions budget is preventing further use."
    runs = [{"id": number, "name": name, "status": "completed", "conclusion": "failure",
             "details_url": f"https://github.com/o/r/actions/runs/55/job/{number}",
             "output": {"annotations_count": 1}}
            for number, name in ((7, "e2e"), (8, "lint"))]
    bodies = {
        PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        PAGE_1: json.dumps({"check_runs": runs}),
        PAGE_2: json.dumps({"check_runs": []}),
        STATUS: json.dumps({"statuses": []}),
        "gh api repos/o/r/check-runs/7/annotations": json.dumps([{"message": message}]),
        "gh api repos/o/r/check-runs/8/annotations": json.dumps([{"message": message}]),
        "date +%s": "1000\n",
    }
    calls = fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    captured = capsys.readouterr()

    assert (code, captured.out, [c for c in calls if c.startswith("gh run rerun")]) == (2, "", [])
    assert all(word in captured.err for word in ("e2e", "lint", message)), captured.err


def test_main_waits_under_a_fresh_deadline_on_checks_running_again_after_a_never_started_stop_issue_6365(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("0\n")
    message = "The job was not started because an Actions budget is preventing further use."
    stopped = {**check_run("e2e", FULL_SHA, "completed", "failure"), "id": 7, "output": {"annotations_count": 1}}
    bodies = sha_bodies([[stopped]], [], "pending")
    bodies["gh api repos/o/r/check-runs/7/annotations"] = json.dumps([{"message": message}])
    served(fake_processes, bodies)
    env = {"VERI_POLL": "0"}

    first, _, _ = run_cli(wait_ci, [PR, "60", "600", FULL_SHA], env=env, cwd=work)
    bodies.update(sha_bodies([[check_run("e2e", FULL_SHA, "in_progress")]], [], "pending"))
    second, _, err = run_cli(wait_ci, [PR, "60", "600", FULL_SHA], env=env, cwd=work)

    assert (first, second) == (2, 3), err


def test_main_waits_on_checks_queued_again_after_a_never_started_stop_despite_an_older_queued_mark_issue_6365(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-queued-{FULL_SHA}"
    mark.write_text("0\n")
    message = "The job was not started because an Actions budget is preventing further use."
    stopped = {**check_run("e2e", FULL_SHA, "completed", "failure"), "id": 7, "output": {"annotations_count": 1}}
    bodies = sha_bodies([[stopped]], [], "pending")
    bodies["gh api repos/o/r/check-runs/7/annotations"] = json.dumps([{"message": message}])
    readings = served(fake_processes, bodies)
    readings.extend([0] * 100)
    env = {"VERI_POLL": "0", "VERI_CI_QUEUE_WAIT": "900"}

    first, _, _ = run_cli(wait_ci, [PR, "60", "600", FULL_SHA], env=env, cwd=work)
    bodies.update(sha_bodies([[check_run("e2e", FULL_SHA, "queued")]], [], "pending"))
    second, _, err = run_cli(wait_ci, [PR, "60", "600", FULL_SHA], env=env, cwd=work)

    assert (first, second) == (2, 3), err

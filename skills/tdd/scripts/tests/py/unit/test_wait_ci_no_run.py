"""In-process cases for veri/wait_ci.py: the grace given to a head with no CI run."""
import importlib
import json

import pytest
from veri import ci_marks
from wait_ci_support import COMMITS, FULL_SHA, PR, PULL, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_keeps_waiting_past_the_no_run_grace_and_exits_0_when_a_none_heads_check_run_appears_and_completes_green_issue_3455(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    pull = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                       "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    runs = {"now": []}
    clock = {"now": 1000}

    def answer(line, **_):
        if line == "date +%s":
            clock["now"] += 30
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            return 0, pull, ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line == f"{COMMITS}/status":
            return 0, json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}), ""
        if line == f"{COMMITS}/check-runs?page=1":
            return 0, json.dumps({"total_count": len(runs["now"]), "check_runs": runs["now"]}), ""
        if line.startswith(f"{COMMITS}/check-runs?page="):
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    observed = []
    for at, now in ((0, []), (300, [check_run("gates", FULL_SHA, "in_progress")]),
                    (360, [check_run("gates", FULL_SHA, "completed", "success")])):
        clock["now"] = 1000 + at
        runs["now"] = now
        code, _, err = run_cli(wait_ci, [PR, "60", "3600", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_NO_RUN_WAIT": "120"}, cwd=work)
        observed.append((code, "no CI run for" in err))

    assert observed == [(3, False), (3, False), (0, False)]


def test_main_waits_at_599_seconds_and_exits_2_naming_the_full_head_at_600_under_the_default_no_run_wait_issue_3491(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    ci_marks.record(str(work), "reready", FULL_SHA, wait_ci.REREADY_BOUND)
    pull = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                       "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    clock = {"now": 1000}

    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            return 0, pull, ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line == f"{COMMITS}/status":
            return 0, json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}), ""
        if line.startswith(f"{COMMITS}/check-runs?page="):
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    observed = []
    for at in (0, 599, 600):
        clock["now"] = 1000 + at
        code, _, err = run_cli(wait_ci, [PR, "0", "3600", FULL_SHA],
                               env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, f"no CI run for {FULL_SHA}" in err))

    assert observed == [(3, False), (3, False), (2, True)]


def test_main_exits_2_naming_no_ci_run_for_the_full_head_when_a_ready_heads_state_stays_none_for_the_default_no_run_wait_issue_3455(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    ci_marks.record(str(work), "reready", FULL_SHA, wait_ci.REREADY_BOUND)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    clock = {"now": 0}

    def answer(line, **kwargs):
        if line == "date +%s":
            clock["now"] += 30
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        body = workflows(line) or bodies.get(line, (1, "", f"unexpected: {line}\n"))
        code, out, err = (0, body, "") if isinstance(body, str) else body
        return code, out, err

    fake_processes(answer)

    observed = []
    for at in (1000, 1500, 1640):
        clock["now"] = at
        code, out, err = run_cli(wait_ci, [PR, "60", "3600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, out, f"no CI run for {FULL_SHA}" in err))

    assert observed == [(3, "", False), (3, "", False), (2, "", True)]


def test_main_exits_2_naming_no_ci_run_for_the_full_head_earlier_than_the_default_when_ci_no_run_wait_is_an_explicit_60_issue_3455(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    ci_marks.record(str(work), "reready", FULL_SHA, wait_ci.REREADY_BOUND)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_NO_RUN_WAIT": "60"}, cwd=work)

    assert (code, out, f"no CI run for {FULL_SHA}" in err) == (2, "", True)


def test_main_exits_2_naming_ci_no_run_wait_when_it_is_not_a_non_negative_whole_number_issue_3455(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_NO_RUN_WAIT": "-5"}, cwd=work)

    assert (code, out, "VERI_CI_NO_RUN_WAIT" in err) == (2, "", True)


def test_main_exits_2_naming_ci_no_run_wait_when_it_is_digits_followed_by_a_non_digit_issue_3455(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_NO_RUN_WAIT": "5x"}, cwd=work)

    assert (code, out, "VERI_CI_NO_RUN_WAIT" in err) == (2, "", True)


def test_main_restarts_the_no_run_grace_for_a_new_head_and_ends_its_slice_with_3_not_2_issue_3455(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    old, new = "a" * 40, "b" * 40
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    state = {"clock": 0, "pulls": 0}

    def answer(line, **_):
        if line == "date +%s":
            state["clock"] += 30
            return 0, f"{state['clock']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            state["pulls"] += 1
            head = old if state["pulls"] <= 2 else new
            return 0, json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                  "head": {"sha": head}}), ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": []}), ""
        if "/check-runs?page=" in line:
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)

    code, out, err = run_cli(wait_ci, [PR, "150", "3600"],
                             env={"VERI_POLL": "0", "VERI_CI_NO_RUN_WAIT": "100"}, cwd=work)

    assert (code, out, "no CI run for" in err, state["pulls"] > 2) == (3, "", False, True)


def test_main_counts_the_no_run_grace_across_calls_for_one_head_and_exits_2_once_it_passes_issue_3476(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    ci_marks.record(str(work), "reready", FULL_SHA, wait_ci.REREADY_BOUND)
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    state = {"clock": 0}

    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{state['clock']}\n", ""
        if line.startswith("sleep "):
            state["clock"] += 1
            return 0, "", ""
        if line == PULL:
            return 0, json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                  "head": {"sha": FULL_SHA}}), ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": []}), ""
        if "/check-runs?page=" in line:
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)

    observed = []
    for start in (100, 103, 110):
        state["clock"] = start
        code, out, err = run_cli(wait_ci, [PR, "3", "3600", FULL_SHA],
                                 env={"VERI_POLL": "1", "VERI_CI_NO_RUN_WAIT": "10"}, cwd=work)
        observed.append((code, f"no CI run for {FULL_SHA}" in err))

    assert observed == [(3, False), (3, False), (2, True)]


def test_main_treats_a_corrupt_no_run_sighting_file_as_no_sighting_and_rewrites_it_issue_3476(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    sighting = work / ".tdd" / f"ci-none-{FULL_SHA}"
    sighting.write_text("not-a-number\n")
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    state = {"clock": 100}

    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{state['clock']}\n", ""
        if line.startswith("sleep "):
            state["clock"] += 1
            return 0, "", ""
        if line == PULL:
            return 0, json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                  "head": {"sha": FULL_SHA}}), ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": []}), ""
        if "/check-runs?page=" in line:
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)

    code, out, err = run_cli(wait_ci, [PR, "3", "3600", FULL_SHA],
                             env={"VERI_POLL": "1", "VERI_CI_NO_RUN_WAIT": "10"}, cwd=work)

    assert (code, f"no CI run for {FULL_SHA}" in err, sighting.read_text().strip()) == (3, False, "100")


def test_main_clears_the_no_run_sighting_when_a_call_sees_a_check_run_so_a_later_none_call_starts_a_new_grace_issue_3476(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    state = {"clock": 0, "runs": []}

    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{state['clock']}\n", ""
        if line.startswith("sleep "):
            state["clock"] += 1
            return 0, "", ""
        if line == PULL:
            return 0, json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                  "head": {"sha": FULL_SHA}}), ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": []}), ""
        if line.endswith("/check-runs?page=1"):
            return 0, json.dumps({"total_count": len(state["runs"]), "check_runs": state["runs"]}), ""
        if "/check-runs?page=" in line:
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)

    observed = []
    for start, runs in ((100, []), (103, [check_run("gates", FULL_SHA, "in_progress")]), (112, [])):
        state["clock"] = start
        state["runs"] = runs
        code, out, err = run_cli(wait_ci, [PR, "3", "3600", FULL_SHA],
                                 env={"VERI_POLL": "1", "VERI_CI_NO_RUN_WAIT": "10"}, cwd=work)
        observed.append((code, f"no CI run for {FULL_SHA}" in err))

    assert observed == [(3, False), (3, False), (3, False)]


def test_main_keeps_waiting_with_default_tunables_when_a_none_heads_check_run_appears_150_seconds_late_and_exits_0_on_green_issue_3491(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    pull = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                       "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request\njobs: {}\n"
    runs = {"now": []}
    clock = {"now": 1000}

    def answer(line, **_):
        if line == "date +%s":
            clock["now"] += 30
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            return 0, pull, ""
        if ".github/workflows" in line:
            if line.split("?")[0].endswith("ci.yml"):
                return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                      "content": base64.b64encode(workflow.encode()).decode()}), ""
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        if line == f"{COMMITS}/status":
            return 0, json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}), ""
        if line == f"{COMMITS}/check-runs?page=1":
            return 0, json.dumps({"total_count": len(runs["now"]), "check_runs": runs["now"]}), ""
        if line.startswith(f"{COMMITS}/check-runs?page="):
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    observed = []
    for at, now in ((0, []), (150, []), (170, [check_run("gates", FULL_SHA, "in_progress")]),
                    (230, [check_run("gates", FULL_SHA, "completed", "success")])):
        clock["now"] = 1000 + at
        runs["now"] = now
        code, _, err = run_cli(wait_ci, [PR, "60", "3600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, "no CI run for" in err))

    assert observed == [(3, False), (3, False), (3, False), (0, False)]

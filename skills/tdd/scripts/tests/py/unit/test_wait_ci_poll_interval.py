"""In-process cases for veri/wait_ci.py: the sleep between two reads of pending checks."""
import importlib
import json

import pytest
from wait_ci_support import PAGE_1, PAGE_2, PR, PULL, SHA, STATUS, make_fake_processes


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_sleeps_ver_ci_poll_not_ver_poll_between_two_reads_of_pending_checks_issue_6302(
        tmp_path, wait_ci, fake_processes, run_cli):
    calls = fake_processes.answers({
        "date +%s": [(0, f"{now}\n", "") for now in (0, 0, 40, 80)],
        "sleep ": (0, "", ""),
        PULL: (0, json.dumps({"mergeable": True, "head": {"sha": SHA}}), ""),
        PAGE_1: (0, json.dumps({"check_runs": [{"status": "in_progress", "conclusion": None}]}), ""),
        PAGE_2: (0, json.dumps({"check_runs": []}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
    }, exact=False).calls

    code = run_cli(wait_ci, [PR, "60", "120", SHA], env={"VERI_CI_POLL": "7", "VERI_POLL": "3"}, cwd=tmp_path)[0]

    assert (code, [c for c in calls if c.startswith("sleep ")]) == (3, ["sleep 7", "sleep 7"])


def test_main_sleeps_ver_poll_between_two_reads_of_pending_checks_when_ver_ci_poll_is_empty_issue_6302(
        tmp_path, wait_ci, fake_processes, run_cli):
    calls = fake_processes.answers({
        "date +%s": [(0, f"{now}\n", "") for now in (0, 0, 40, 80)],
        "sleep ": (0, "", ""),
        PULL: (0, json.dumps({"mergeable": True, "head": {"sha": SHA}}), ""),
        PAGE_1: (0, json.dumps({"check_runs": [{"status": "in_progress", "conclusion": None}]}), ""),
        PAGE_2: (0, json.dumps({"check_runs": []}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
    }, exact=False).calls

    code = run_cli(wait_ci, [PR, "60", "120", SHA], env={"VERI_CI_POLL": "", "VERI_POLL": "3"}, cwd=tmp_path)[0]

    assert (code, [c for c in calls if c.startswith("sleep ")]) == (3, ["sleep 3", "sleep 3"])


def test_main_sleeps_60_s_between_two_reads_of_pending_checks_when_ver_ci_poll_and_ver_poll_are_unset_issue_6302(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    for name in ("VERI_CI_POLL", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [{"status": "in_progress", "conclusion": None}]}),
              PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []})}
    now, sleeps = [0], []

    def answer(line, **_):
        if line.startswith("sleep "):
            sleeps.append(line)
            now[0] += int(line.split()[1])
        return 0, f"{now[0]}\n" if line == "date +%s" else bodies.get(line, ""), ""

    fake_processes(answer)

    code = run_cli(wait_ci, [PR, "120", "600", SHA], cwd=tmp_path)[0]

    assert (code, sleeps) == (3, ["sleep 60", "sleep 60"])


def test_main_sleeps_only_the_time_left_of_its_slice_then_reads_once_more_and_exits_3_issue_6302(
        tmp_path, wait_ci, fake_processes, run_cli):
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [{"status": "in_progress", "conclusion": None}]}),
              PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []})}
    now, events = [0], []

    def answer(line, **_):
        if line == PULL:
            events.append("read")
        if line.startswith("sleep "):
            seconds = float(line.split()[1])
            events.append(seconds)
            now[0] += int(seconds)
        return 0, f"{now[0]}\n" if line == "date +%s" else bodies.get(line, ""), ""

    fake_processes(answer)

    code = run_cli(wait_ci, [PR, "100", "600", SHA], env={"VERI_CI_POLL": "60"}, cwd=tmp_path)[0]

    assert (code, events) == (3, ["read", 60, "read", 40, "read"])


@pytest.mark.parametrize("status, reported", [("queued", SHA), ("in_progress", "def456" * 6 + "def4")],
                         ids=["queued checks", "a pull request that reports another head"])
def test_main_cuts_the_sleep_of_a_wait_with_no_ci_deadline_to_the_time_left_of_its_slice_issue_6302(
        status, reported, tmp_path, wait_ci, fake_processes, run_cli):
    now, events = [0], []

    def answer(line, **_):
        if line == PULL:
            events.append("read")
            return 0, json.dumps({"mergeable": True, "head": {"sha": reported}}), ""
        if line.startswith("sleep "):
            seconds = float(line.split()[1])
            events.append(seconds)
            now[0] += int(seconds)
            return 0, "", ""
        if line == "date +%s":
            return 0, f"{now[0]}\n", ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": []}), ""
        runs = [{"status": status, "conclusion": None}] if line.endswith("check-runs?page=1") else []
        return 0, json.dumps({"check_runs": runs}), ""

    fake_processes(answer)

    code = run_cli(wait_ci, [PR, "100", "600", SHA], env={"VERI_CI_POLL": "60"}, cwd=tmp_path)[0]

    assert (code, events) == (3, ["read", 60, "read", 40, "read"])


@pytest.mark.parametrize("value", ["-5", "5x", "soon"])
def test_main_exits_2_naming_a_ver_ci_poll_that_is_not_a_non_negative_number_before_any_gh_call_issue_6302(
        value, tmp_path, wait_ci, fake_processes, run_cli):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [{"status": "in_progress", "conclusion": None}]}),
              PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []})}
    clock = iter(range(0, 10 ** 9, 100))

    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{next(clock)}\n", ""
        return 0, "[]" if line.startswith("gh run list ") else bodies.get(line, ""), ""

    calls = fake_processes(answer)

    code, _, err = run_cli(wait_ci, [PR, "60", "", SHA], env={"VERI_CI_POLL": value}, cwd=tmp_path)

    assert (code, [c for c in calls if c.startswith("gh ")]) == (2, []), err
    assert len(err.splitlines()) == 1 and "VERI_CI_POLL" in err and value in err, err

"""In-process cases for veri/wait_ci.py: what follows the re-run of a cancelled-only head."""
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


def test_main_exits_2_saying_so_after_one_rerun_when_the_ci_rerun_event_cannot_be_written_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    monkeypatch.setenv("VERI_AWAKE_CLOCK", "exp-failing-clock")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, **_):
        if line == "exp-failing-clock":
            return 1, "", ""
        if line == PAGE_1:
            check = {"name": "e2e", "status": "completed",
                     "conclusion": "success" if calls.count("gh run rerun 77 --failed") > 1 else "cancelled",
                     "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
            return 0, json.dumps({"check_runs": [check]}), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")], "ci-rerun" in err) == (
        2, ["gh run rerun 77 --failed"], True), err


def test_main_waits_on_the_reruns_pending_checks_past_a_deadline_recorded_before_the_rerun_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / f"ci-deadline-{SHA}").write_text("500\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    reads_after_rerun = []

    def answer(line, **_):
        if line == PAGE_1:
            status, conclusion, completed_at = "completed", "cancelled", "2000-01-01T00:00:00Z"
            if "gh run rerun 77 --failed" in calls:
                reads_after_rerun.append(line)
                status, conclusion, completed_at = ("in_progress", None, None) if len(reads_after_rerun) == 1 else (
                    "completed", "success", "2999-01-01T00:00:00Z")
            check = {"name": "e2e", "status": status, "conclusion": conclusion, "completed_at": completed_at,
                     "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
            return 0, json.dumps({"check_runs": [check]}), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")]) == (0, ["gh run rerun 77 --failed"]), err


def test_main_waits_on_the_reruns_queued_checks_past_a_queued_mark_left_before_the_rerun_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / f"ci-queued-{SHA}").write_text("500\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    monkeypatch.setenv("VERI_CI_QUEUE_WAIT", "120")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    reads_after_rerun = []

    def answer(line, **_):
        if line == PAGE_1:
            status, conclusion, completed_at = "completed", "cancelled", "2000-01-01T00:00:00Z"
            if "gh run rerun 77 --failed" in calls:
                reads_after_rerun.append(line)
                status, conclusion, completed_at = ("queued", None, None) if len(reads_after_rerun) == 1 else (
                    "completed", "success", "2999-01-01T00:00:00Z")
            check = {"name": "e2e", "status": status, "conclusion": conclusion, "completed_at": completed_at,
                     "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
            return 0, json.dumps({"check_runs": [check]}), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")]) == (0, ["gh run rerun 77 --failed"]), err


def test_main_reruns_a_cancelled_only_head_and_writes_ci_rerun_for_the_state_label_issue_when_veri_issue_is_unset_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "6121")
    for name in ("VERI_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, **_):
        if line == PAGE_1:
            rerun = "gh run rerun 77 --failed" in calls
            check = {"name": "e2e", "status": "completed", "conclusion": "success" if rerun else "cancelled",
                     "completed_at": "2999-01-01T00:00:00Z" if rerun else "2000-01-01T00:00:00Z",
                     "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
            return 0, json.dumps({"check_runs": [check]}), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err
    journal = tmp_path / ".tdd" / "events.jsonl"
    events = [json.loads(text) for text in journal.read_text().splitlines()] if journal.exists() else []
    written = [(e.get("head"), e.get("issue")) for e in events if e.get("event") == "ci-rerun"]

    assert (code, [c for c in calls if c.startswith("gh run rerun")], written) == (
        0, ["gh run rerun 77 --failed"], [(SHA, "6121")]), err


def test_main_writes_ci_rerun_for_veri_issue_when_the_state_label_issue_differs_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "12")
    for name in ("VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, **_):
        if line == PAGE_1:
            rerun = "gh run rerun 77 --failed" in calls
            check = {"name": "e2e", "status": "completed", "conclusion": "success" if rerun else "cancelled",
                     "completed_at": "2999-01-01T00:00:00Z" if rerun else "2000-01-01T00:00:00Z",
                     "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
            return 0, json.dumps({"check_runs": [check]}), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err
    journal = tmp_path / ".tdd" / "events.jsonl"
    events = [json.loads(text) for text in journal.read_text().splitlines()] if journal.exists() else []

    assert [(e.get("head"), e.get("issue")) for e in events if e.get("event") == "ci-rerun"] == [(SHA, "6121")], err


def test_main_exits_2_naming_the_check_and_cancelled_on_another_runs_cancelled_check_while_the_reruns_checks_are_unlisted_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 1763300000, "awake": 0, "issue": "6121", "event": "ci-rerun", "head": SHA, "run": "77",
         "files": "e2e"}) + "\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    checks = [{"name": name, "status": "completed", "conclusion": conclusion,
               "completed_at": "2000-01-01T00:00:00Z",
               "details_url": "https://github.com/o/r/actions/runs/%d/job/1" % run}
              for name, conclusion, run in (("e2e", "cancelled", 77), ("lint", "cancelled", 88),
                                            ("unit", "success", 88))]
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": checks}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    clock = iter(range(1000, 10 ** 9, 30))
    calls = fake_processes(
        lambda line, **_: (0, "%d\n" % next(clock) if line == "date +%s" else bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")], "lint" in err, "cancelled" in err) == (
        2, [], True, True), err


def test_main_reruns_the_one_actions_run_of_a_cancelled_only_head_other_than_the_given_sha_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL", "VERI_CI_HEAD_WAIT"):
        monkeypatch.delenv(name, raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled", "completed_at": "2000-01-01T00:00:00Z",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    clock = iter(range(1000, 10 ** 9, 30))
    calls = fake_processes(
        lambda line, **_: (0, "%d\n" % next(clock) if line == "date +%s" else bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", "f" * 40])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")]) == (3, ["gh run rerun 77 --failed"]), err


def test_main_exits_3_on_a_cancelled_only_head_other_than_the_given_sha_with_no_rerun_left_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    monkeypatch.setenv("VERI_CI_FLAKE_RERUNS", "0")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_POLL", "VERI_CI_HEAD_WAIT"):
        monkeypatch.delenv(name, raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled", "completed_at": "2000-01-01T00:00:00Z",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    clock = iter(range(1000, 10 ** 9, 30))
    calls = fake_processes(
        lambda line, **_: (0, "%d\n" % next(clock) if line == "date +%s" else bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", "f" * 40])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")]) == (3, []), err


@pytest.mark.parametrize("state", ["failure", "error"])
def test_main_exits_1_without_a_rerun_when_a_failed_commit_status_sits_beside_a_cancelled_only_check_issue_6121(
        state, monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled", "completed_at": "2000-01-01T00:00:00Z",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": [{"context": "legacy", "state": state}]})}
    clock = iter(range(1000, 10 ** 9, 30))
    calls = fake_processes(
        lambda line, **_: (0, "%d\n" % next(clock) if line == "date +%s" else bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")]) == (1, []), err

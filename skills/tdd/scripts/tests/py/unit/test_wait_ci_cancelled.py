"""In-process cases for veri/wait_ci.py: a head whose only non-passing checks are cancelled, re-run once or refused."""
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


@pytest.fixture
def ci_checks():
    return importlib.import_module("veri.ci_checks")


def test_sha_state_answers_cancelled_with_their_names_on_a_completed_head_whose_only_non_passing_checks_are_cancelled_issue_6121(
        monkeypatch, ci_checks, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    runs = [{"name": name, "status": "completed", "conclusion": conclusion}
            for name, conclusion in (("unit", "success"), ("e2e", "cancelled"), ("lint", "skipped"),
                                     ("build", "cancelled"))]
    bodies = {PAGE_1: json.dumps({"check_runs": runs}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    assert ci_checks.sha_state("o/r", SHA) == ("cancelled", "e2e,build", False)


def test_sha_state_answers_pending_while_a_check_has_not_completed_beside_a_cancelled_one_issue_6121(
        monkeypatch, ci_checks, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    runs = [{"name": "unit", "status": "in_progress", "conclusion": None},
            {"name": "e2e", "status": "completed", "conclusion": "cancelled"}]
    bodies = {PAGE_1: json.dumps({"check_runs": runs}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    assert ci_checks.sha_state("o/r", SHA) == ("pending", "", False)


def test_sha_state_answers_pending_while_a_legacy_status_is_pending_beside_a_cancelled_check_issue_6121(
        monkeypatch, ci_checks, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    runs = [{"name": "e2e", "status": "completed", "conclusion": "cancelled"}]
    bodies = {PAGE_1: json.dumps({"check_runs": runs}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": [{"context": "legacy", "state": "pending"}]})}
    fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    assert ci_checks.sha_state("o/r", SHA) == ("pending", "", False)


def test_main_reruns_the_one_actions_run_of_a_cancelled_only_head_and_exits_0_on_its_green_checks_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    job = "https://github.com/o/r/actions/runs/77/job/%d"

    def checks(conclusion, completed_at):
        return json.dumps({"check_runs": [
            {"name": name, "status": "completed", "conclusion": conclusion, "completed_at": completed_at,
             "details_url": job % number} for number, name in enumerate(("e2e", "build"))]})

    def answer(line, **_):
        if line == PAGE_1:
            rerun = "gh run rerun 77 --failed" in calls
            return 0, checks("success", "2999-01-01T00:00:00Z") if rerun else checks(
                "cancelled", "2000-01-01T00:00:00Z"), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    capsys.readouterr()
    journal = tmp_path / ".tdd" / "events.jsonl"
    events = [json.loads(text) for text in journal.read_text().splitlines()] if journal.exists() else []
    written = [(e.get("head"), str(e.get("run")), e.get("files")) for e in events if e.get("event") == "ci-rerun"]

    assert (code, [c for c in calls if c.startswith("gh run rerun")], written) == (
        0, ["gh run rerun 77 --failed"], [(SHA, "77", "e2e,build")])


def test_main_exits_2_naming_ci_flake_reruns_and_its_value_without_a_rerun_on_a_cancelled_only_head_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    monkeypatch.setenv("VERI_CI_FLAKE_RERUNS", "two")
    monkeypatch.delenv("VERI_POLL", raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []}), "date +%s": "1000\n"}
    calls = fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")],
            "VERI_CI_FLAKE_RERUNS" in err, "'two'" in err) == (2, [], True, True)


def test_main_exits_2_naming_the_check_and_cancelled_when_the_rerun_head_is_cancelled_again_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, **_):
        if line == PAGE_1:
            made = calls.count("gh run rerun 77 --failed")
            check = {"name": "e2e", "status": "completed", "conclusion": "success" if made > 1 else "cancelled",
                     "completed_at": "2999-01-01T00:00:00Z" if made else "2000-01-01T00:00:00Z",
                     "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
            return 0, json.dumps({"check_runs": [check]}), ""
        bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
                  PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}),
                  "date +%s": "1000\n"}
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")], "e2e" in err, "cancelled" in err) == (
        2, ["gh run rerun 77 --failed"], True, True), err


def test_main_exits_2_naming_the_check_and_cancelled_without_a_rerun_when_no_issue_is_known_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_ISSUE", "VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled",
             "completed_at": "2999-01-01T00:00:00Z",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []}), "date +%s": "1000\n"}
    calls = fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (code, [c for c in calls if c.startswith("gh run rerun")], "e2e" in err, "cancelled" in err) == (
        2, [], True, True), err


def test_main_exits_2_naming_the_checks_and_cancelled_without_a_rerun_when_they_are_not_of_one_actions_run_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    job = "https://github.com/o/r/actions/runs/%d/job/1"
    urls = {"no run": (job % 77, "https://ci.example/build/5"), "two runs": (job % 77, job % 78)}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_2: json.dumps({"check_runs": []}), STATUS: json.dumps({"statuses": []}), "date +%s": "1000\n"}
    calls = fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    observed = {}
    for which, pair in urls.items():
        bodies[PAGE_1] = json.dumps({"check_runs": [
            {"name": name, "status": "completed", "conclusion": "cancelled", "details_url": url}
            for name, url in zip(("e2e", "build"), pair, strict=True)]})
        code = wait_ci.main([PR, "60", "120", SHA])
        err = capsys.readouterr().err
        observed[which] = (code, "e2e" in err, "build" in err, "cancelled" in err)

    assert ([c for c in calls if c.startswith("gh run rerun")], observed) == (
        [], {"no run": (2, True, True, True), "two runs": (2, True, True, True)})


def test_main_exits_2_naming_the_check_and_cancelled_and_counts_the_attempt_when_gh_refuses_the_rerun_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled",
             "completed_at": "2000-01-01T00:00:00Z",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    clock = iter(range(1000, 10 ** 9, 30))

    def answer(line, **_):
        if line == "date +%s":
            return 0, "%d\n" % next(clock), ""
        if line == "gh run rerun 77 --failed":
            return 1, "", "HTTP 403: This workflow run cannot be retried\n"
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err
    journal = tmp_path / ".tdd" / "events.jsonl"
    events = [json.loads(text) for text in journal.read_text().splitlines()] if journal.exists() else []
    written = [(e.get("head"), str(e.get("run"))) for e in events if e.get("event") == "ci-rerun"]

    assert (code, [c for c in calls if c.startswith("gh run rerun")], written, "e2e" in err, "cancelled" in err) == (
        2, ["gh run rerun 77 --failed"], [(SHA, "77")], True, True), err


def test_main_exits_2_naming_the_check_and_cancelled_on_a_later_call_after_gh_refused_the_rerun_issue_6121(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "6121")
    for name in ("VERI_STATE_LABEL_ISSUE", "VERI_CI_FLAKE_RERUNS", "VERI_POLL"):
        monkeypatch.delenv(name, raising=False)
    check = {"name": "e2e", "status": "completed", "conclusion": "cancelled",
             "completed_at": "2000-01-01T00:00:00Z",
             "details_url": "https://github.com/o/r/actions/runs/77/job/1"}
    bodies = {PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
              PAGE_1: json.dumps({"check_runs": [check]}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    clock = iter(range(1000, 10 ** 9, 30))

    def answer(line, **_):
        if line == "date +%s":
            return 0, "%d\n" % next(clock), ""
        if line == "gh run rerun 77 --failed":
            return 1, "", "HTTP 403: This workflow run cannot be retried\n"
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)
    first = wait_ci.main([PR, "60", "120", SHA])
    capsys.readouterr()
    later = wait_ci.main([PR, "60", "120", SHA])
    err = capsys.readouterr().err

    assert (first, later, [c for c in calls if c.startswith("gh run rerun")], "e2e" in err, "cancelled" in err) == (
        2, 2, ["gh run rerun 77 --failed"], True, True), err

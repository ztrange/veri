"""In-process cases for veri/wait_ci.py: the second check of an unchanged pending wait, sent with the first tags."""
import importlib
import json

import pytest
from wait_ci_support import SHA, early_read, make_fake_processes


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_second_check_of_an_unchanged_pending_wait_sends_each_first_answers_tag_and_waits_on_over_its_304s_6315(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    repo = "repos/o/kept-6315"
    paths = [f"{repo}/pulls/1", f"{repo}/commits/{SHA}/check-runs?page=1", f"{repo}/commits/{SHA}/status"]
    bodies = dict(zip(paths, (
        json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        json.dumps({"total_count": 1, "check_runs": [{"status": "in_progress", "conclusion": None}]}),
        json.dumps({"statuses": []}),
    ), strict=True))
    tags = {path: f'W/"tag-{i}"' for i, path in enumerate(paths)}
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_POLL", "1")
    readings = iter([1000, 1010])
    statuses, others = [], []

    def answer(line, **_):
        if early_read(line, calls):
            return 0, "1000\n", ""
        if not line.startswith("gh "):
            others.append(line)
            return 0, f"{next(readings)}\n" if line == "date +%s" else "", ""
        path = line.split()[-1]
        head = f"HTTP/2.0 %s\nContent-Type: application/json\nEtag: {tags[path]}\n\n"
        if f"If-None-Match: {tags[path]} " in line:
            statuses.append(304)
            return 1, head % "304 Not Modified", "gh: HTTP 304\n"
        statuses.append(200)
        return 0, (head % "200 OK" if line.startswith("gh api -i ") else "") + bodies[path], ""

    calls = fake_processes.answers({"gh api -i ": answer}, default=answer).calls
    code = wait_ci.main(["https://github.com/o/kept-6315/pull/1", "10", "100", SHA])
    captured = capsys.readouterr()

    first = [f"gh api -i {path}" for path in paths]
    second = [f"gh api -i -H If-None-Match: {tags[path]} {path}" for path in paths]
    assert ([c for c in calls if c.startswith("gh ")], statuses, others, code, captured.out, captured.err) == (
        first + second, [200] * 3 + [304] * 3, ["date +%s", "sleep 1", "date +%s"], 3, "", "")


def test_main_exits_0_at_the_second_check_when_its_check_runs_read_alone_is_answered_200_with_a_green_check_6315(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    repo = "repos/o/turned-green-6315"
    pull, runs, status = f"{repo}/pulls/1", f"{repo}/commits/{SHA}/check-runs?page=1", f"{repo}/commits/{SHA}/status"
    check_runs = iter(
        (f'W/"runs-{state}"', json.dumps({"total_count": 1, "check_runs": [{"status": state, "conclusion": verdict}]}))
        for state, verdict in (("in_progress", None), ("completed", "success")))
    unchanged = {pull: ('W/"pull"', json.dumps({"mergeable": True, "head": {"sha": SHA}})),
                 status: ('W/"status"', json.dumps({"statuses": []}))}
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_POLL", "1")
    answered = []

    def answer(line, **_):
        if early_read(line, calls):
            return 0, "1000\n", ""
        if not line.startswith("gh "):
            return 0, "1000\n" if line == "date +%s" else "", ""
        path = line.split()[-1]
        tag, body = next(check_runs) if path == runs else unchanged[path]
        head = f"HTTP/2.0 %s\nContent-Type: application/json\nEtag: {tag}\n\n"
        if f"If-None-Match: {tag} " in line:
            answered.append((path, 304))
            return 1, head % "304 Not Modified", "gh: HTTP 304\n"
        answered.append((path, 200))
        return 0, head % "200 OK" + body, ""

    calls = fake_processes.answers({"gh api -i ": answer}, default=answer).calls
    code = wait_ci.main(["https://github.com/o/turned-green-6315/pull/1", "10", "100", SHA])
    captured = capsys.readouterr()

    assert (code, answered, captured.out, captured.err) == (
        0, [(pull, 200), (runs, 200), (status, 200), (pull, 304), (runs, 200), (status, 304)], "", "")


def test_main_exits_1_at_the_second_check_when_its_check_runs_read_alone_is_answered_200_with_a_red_check_6315(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    repo = "repos/o/turned-red-6315"
    pull, runs, status = f"{repo}/pulls/1", f"{repo}/commits/{SHA}/check-runs?page=1", f"{repo}/commits/{SHA}/status"
    check_runs = iter(
        (f'W/"runs-{state}"', json.dumps(
            {"total_count": 1, "check_runs": [{"name": "gates", "status": state, "conclusion": verdict}]}))
        for state, verdict in (("in_progress", None), ("completed", "failure")))
    unchanged = {pull: ('W/"pull"', json.dumps({"mergeable": True, "head": {"sha": SHA}})),
                 status: ('W/"status"', json.dumps({"statuses": []}))}
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_POLL", "1")
    answered = []

    def answer(line, **_):
        if early_read(line, calls):
            return 0, "1000\n", ""
        if not line.startswith("gh "):
            return 0, "1000\n" if line == "date +%s" else "", ""
        path = line.split()[-1]
        tag, body = next(check_runs) if path == runs else unchanged[path]
        head = f"HTTP/2.0 %s\nContent-Type: application/json\nEtag: {tag}\n\n"
        if f"If-None-Match: {tag} " in line:
            answered.append((path, 304))
            return 1, head % "304 Not Modified", "gh: HTTP 304\n"
        answered.append((path, 200))
        return 0, head % "200 OK" + body, ""

    calls = fake_processes.answers({"gh api -i ": answer}, default=answer).calls
    code = wait_ci.main(["https://github.com/o/turned-red-6315/pull/1", "10", "100", SHA])
    captured = capsys.readouterr()

    assert (code, answered, captured.out, captured.err) == (
        1, [(pull, 200), (runs, 200), (status, 200), (pull, 304), (runs, 200), (status, 304)], "gates\n", "")

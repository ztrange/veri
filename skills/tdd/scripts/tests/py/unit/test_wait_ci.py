"""In-process cases for veri/wait_ci.py, the module wait-ci.sh is a shim over."""
import importlib
import json
import os
import re
import sys

import pytest
from veri import ci_marks

from process_fakes import HANGS, installer

USAGE = "usage: wait-ci.sh <pr-url> [slice-seconds] [total-seconds] [head-sha] | --fresh-window <head-sha>\n"


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


@pytest.fixture
def ci_wait_bound():
    return importlib.import_module("veri.ci_wait_bound")


@pytest.fixture
def ci_checks():
    return importlib.import_module("veri.ci_checks")


def unsized(line):
    """<line> with a check-runs read's `per_page=100` struck from its query."""
    return re.sub(r"(/check-runs\?)per_page=100&|(/check-runs\?\S*)&per_page=100(?!\S)", r"\1\2", line)


@pytest.fixture
def fake_processes(fake_processes):
    """conftest's fake, answering and recording a check-runs read as `unsized`."""
    recorded = []

    def unsizing(what):
        if isinstance(what, list):
            return [unsizing(each) for each in what]

        def answering(line, **kwargs):
            line = recorded[-1][-1] = unsized(line)
            if isinstance(what, BaseException) or isinstance(what, type) and issubclass(what, BaseException):
                raise what
            return what(line, **kwargs) if callable(what) else what
        return answering

    def install(answer):
        recorded.append(fake_processes(unsizing(answer)))
        return recorded[-1]

    def answers(table, default=None, exact=False):
        keys = {}
        for prefix, what in table.items():
            sized = (prefix, prefix.replace("/check-runs?", "/check-runs?per_page=100&"))
            if "/check-runs?" in prefix:
                sized += (prefix + "&per_page=100",)
            keys.update({key: unsizing(what) for key in sized})
        fake = fake_processes.answers(keys, default=None if default is None else unsizing(default), exact=exact)
        recorded.append(fake.calls)
        return fake

    install.answers = answers
    return install


def kept(tdd, deep=False):
    """The entries of <tdd> (every file under it when <deep>) but `events.jsonl`, which holds the ci-wait stage's lines
    (#4230), not a mark wait-ci.sh keeps."""
    return [p for p in (tdd.rglob("*") if deep else tdd.iterdir())
            if p.name != "events.jsonl" and (p.is_file() or not deep)]


def test_main_refuses_a_missing_or_empty_pr_url_with_its_usage_and_no_process(monkeypatch, capsys, wait_ci, fake_processes):
    calls = fake_processes(lambda line, **_: (0, "", ""))

    observed = []
    for argv in ([], ["", "60"]):
        code = wait_ci.main(argv)
        captured = capsys.readouterr()
        observed.append((code, captured.out, captured.err))

    assert calls == []
    assert observed == [(2, "", USAGE), (2, "", USAGE)]


PR = "https://github.com/o/r/pull/1"
SHA = "abc123" * 6 + "abc1"
PULL = "gh api repos/o/r/pulls/1"
PAGE_1 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=1"
PAGE_2 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=2"
STATUS = f"gh api repos/o/r/commits/{SHA}/status"
UNREADABLE = f"wait-ci.sh: could not read the checks of {PR}\n"
PULL_THRICE = [PULL, "date +%s", "sleep 10", PULL, "sleep 20", PULL, "date +%s"]


def early_read(line, calls):
    """True, and the read struck from <calls>, for a `date +%s` made before the first read of the pull."""
    if line == "date +%s" and all(c == line or c.startswith("gh run list") for c in calls):
        calls.pop()
        return True
    return False


def one_poll(fake_processes, capsys, wait_ci, pull, conclusions, states):
    """main([PR, 60, 120, SHA]) over <pull> (None: gh fails), one check-run page of completed
    runs concluding <conclusions>, and a /status of <states>; (code, stdout, stderr, calls)."""
    runs = [{"status": "completed", "conclusion": c} for c in conclusions]
    bodies = {
        PAGE_1: json.dumps({"total_count": len(runs), "check_runs": runs}),
        PAGE_2: json.dumps({"total_count": len(runs), "check_runs": []}),
        STATUS: json.dumps({"state": "x", "statuses": [{"state": s} for s in states]}),
    }

    clock = []

    def answer(line, **_):
        if early_read(line, calls):
            return 0, "0\n", ""
        if line == "date +%s":
            clock.append(1000 * len(clock))
            return 0, f"{clock[-1]}\n", ""
        if line == PULL:
            return (1, "", "") if pull is None else (0, json.dumps(pull), "")
        if line in bodies:
            return 0, bodies[line], ""
        return 0, "", ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    captured = capsys.readouterr()
    return code, captured.out, captured.err, [c for c in calls if c != PAGE_2]


def test_main_folds_one_poll_of_completed_runs_to_green_red_or_headless(monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    head = {"mergeable": True, "head": {"sha": SHA}}
    read_all = [PULL, PAGE_1, STATUS]
    cases = [
        (head, ["success", "neutral", "skipped"], [], (0, "", "", read_all)),
        (head, ["success"], ["success"], (0, "", "", read_all)),
        (head, ["success", "failure"], [], (1, "", "", read_all)),
        (head, ["SUCCESS"], [], (1, "", "", read_all)),
        (head, ["success"], ["failure"], (1, "", "", read_all)),
        (head, ["success"], ["success", "error"], (1, "", "", read_all)),
        ({"mergeable": True, "head": {"sha": None}}, ["success"], [], (2, "", UNREADABLE, PULL_THRICE)),
        ({"mergeable": True, "head": {"sha": ""}}, ["success"], [], (2, "", UNREADABLE, PULL_THRICE)),
    ]

    observed = []
    for n, (pull, conclusions, states, _) in enumerate(cases):
        (tmp_path / str(n) / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(tmp_path / str(n))
        recorded = []
        code, out, err, _ = one_poll(lambda answer: recorded.append(fake_processes(answer)) or recorded[-1],  # noqa: B023
                                     capsys, wait_ci, pull, conclusions, states)
        observed.append((code, out, err, *recorded))

    assert observed == [expected for *_, expected in cases]


def test_main_folds_an_absent_or_null_statuses_or_check_runs_key_as_empty(monkeypatch, capsys, wait_ci, fake_processes):
    head = json.dumps({"mergeable": True, "head": {"sha": SHA}})
    run = {"status": "completed", "conclusion": "success"}
    page_3 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=3"
    one_run = json.dumps({"total_count": 1, "check_runs": [run]})
    no_runs = json.dumps({"check_runs": []})
    scenarios = [
        {PAGE_1: one_run, PAGE_2: no_runs, STATUS: json.dumps({"state": "x"})},
        {PAGE_1: one_run, PAGE_2: no_runs, STATUS: json.dumps({"state": "x", "statuses": None})},
        {PAGE_1: json.dumps({"check_runs": [run] * 100}), PAGE_2: json.dumps({"total_count": 101}), page_3: no_runs,
         STATUS: json.dumps({"state": "x", "statuses": [{"state": "success"}]})},
    ]

    observed = []
    for bodies in scenarios:
        bodies = {PULL: head, "date +%s": "0\n", **bodies}
        fake_processes(lambda line, bodies=bodies, **_: (0, bodies.get(line, ""), ""))
        code = wait_ci.main([PR, "60", "120", SHA])
        captured = capsys.readouterr()
        observed.append((code, captured.out, captured.err))

    assert observed == [(0, "", "")] * 3


def test_main_folds_null_unfinished_skipped_absent_conflicting_or_foreign_checks_to_a_verdict(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    other = "def456" * 6 + "def4"
    def done(c):
        return {"status": "completed", "conclusion": c}
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    pending = (3, "", "", True)
    cases = [
        (True, SHA, [done(None)], ["success"], pending),
        (True, SHA, [{"status": "queued", "conclusion": "failure"}, done("success")], [], pending),
        (True, SHA, [done("success")], ["whatever"], (0, "", "", False)),
        (True, SHA, [done("success")], ["pending"], pending),
        (True, SHA, [done("skipped"), done("skipped")], ["success"], pending),
        (True, SHA, [], ["success"], pending),
        (False, SHA, [], [], (2, "", conflict, False)),
        (False, SHA, [done("success")], [], (0, "", "", False)),
        (False, SHA, [], ["success"], pending),
        (None, SHA, [], [], pending),
        (True, SHA, [], [], pending),
        (True, other, [done("success")], ["success"], pending),
    ]

    observed = []
    for i, (mergeable, head, runs, states, _) in enumerate(cases):
        work = tmp_path / str(i)
        (work / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(work)
        bodies = {
            PULL: json.dumps({"mergeable": mergeable, "head": {"sha": head}}),
            f"gh api repos/o/r/commits/{head}/check-runs?page=1": json.dumps({"check_runs": runs}),
            f"gh api repos/o/r/commits/{head}/check-runs?page=2": json.dumps({"check_runs": []}),
            f"gh api repos/o/r/commits/{head}/status": json.dumps({"statuses": [{"state": s} for s in states]}),
            "date +%s": "1000\n",
        }
        def answer(line, bodies=bodies, **_):
            early_read(line, calls)  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
            return 0, bodies.get(line, ""), ""

        calls = fake_processes(answer)
        code = wait_ci.main([PR, "0", "120", SHA])
        captured = capsys.readouterr()
        observed.append((code, captured.out, captured.err, "date +%s" in calls))

    assert observed == [expected for *_, expected in cases]


def test_main_reads_check_run_pages_to_the_empty_one_and_answers_2_when_gh_or_a_body_fails(
        monkeypatch, capsys, wait_ci, tmp_path, fake_processes):
    page_3 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=3"
    head = json.dumps({"mergeable": True, "head": {"sha": SHA}})
    one_run = json.dumps({"check_runs": [{"status": "completed", "conclusion": "success"}]})
    full = json.dumps({"check_runs": [{"status": "completed", "conclusion": "success"}] * 100})
    no_runs = json.dumps({"check_runs": []})
    green = json.dumps({"statuses": [{"state": "success"}]})
    gh_err = "gh: error connecting to api.github.com\n"
    failed = (1, "", gh_err)
    by_sha = f"wait-ci.sh: could not read the checks of {SHA}\n"
    traced = "Traceback (most recent call last):\n"
    def thrice(reads):
        return reads + ["date +%s", "sleep 10"] + reads + ["sleep 20"] + reads + ["date +%s"]
    cases = [
        ({PULL: head, PAGE_1: full, PAGE_2: '{"x": [1], "check_runs":  [  ], "total_count": 1}',
          page_3: failed, STATUS: green},
         (0, "", "", [PULL, PAGE_1, PAGE_2, STATUS])),
        ({PULL: head, PAGE_1: full, PAGE_2: failed, STATUS: green},
         (2, "", gh_err * 3 + by_sha, thrice([PULL, PAGE_1, PAGE_2]))),
        ({PULL: head, PAGE_1: no_runs, STATUS: failed},
         (2, "", gh_err * 3 + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: failed},
         (2, "", gh_err * 3 + UNREADABLE, PULL_THRICE)),
        ({PULL: head, PAGE_1: '{"check_runs": [{"status": ', PAGE_2: no_runs, STATUS: green},
         (2, "", traced + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: head, PAGE_1: one_run, PAGE_2: no_runs, STATUS: '[{"state": "success"}]'},
         (2, "", traced + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: head, PAGE_1: one_run, PAGE_2: no_runs, STATUS: '{"statuses": [{"context": "ci"}]}'},
         (2, "", traced + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: '{"mergeable": true, "head": '},
         (2, "", traced + UNREADABLE, PULL_THRICE)),
        ({PULL: json.dumps({"mergeable": True, "head": {}})},
         (2, "", traced + UNREADABLE, PULL_THRICE)),
    ]

    observed = []
    for n, (bodies, _) in enumerate(cases):
        (tmp_path / str(n) / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(tmp_path / str(n))
        clock = []

        def answer(line, bodies=bodies, clock=clock, **kwargs):
            if early_read(line, calls):  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
                return 0, "0\n", None
            if line == "date +%s":
                clock.append(1000 * len(clock))
                return 0, f"{clock[-1]}\n", None
            reply = "" if line.startswith("sleep ") else bodies.get(line, (1, "", f"unexpected: {line}\n"))
            code, out, err = (0, reply, "") if isinstance(reply, str) else reply
            if kwargs.get("stderr") is None:
                sys.stderr.write(err)
                err = None
            return code, out, err

        calls = fake_processes.answers({}, default=answer).calls
        try:
            code = wait_ci.main([PR, "60", "120", SHA])
        except Exception as e:
            code = f"raised {type(e).__name__}"
        captured = capsys.readouterr()
        err = captured.err
        if err.startswith(traced):
            err = traced + err.splitlines(keepends=True)[-1]
        if bodies.get(PAGE_1) != full:
            calls = [c for c in calls if c != PAGE_2]
        observed.append((code, captured.out, err, calls))

    assert observed == [expected for _, expected in cases]


def test_main_polls_until_its_slice_or_deadline_and_records_the_deadline_in_tdd(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    past = f"wait-ci.sh: checks of {PR} still pending past the deadline recorded for {SHA}\n"
    bad_sleep = "sleep: invalid time interval 'abc'\n"
    tick = ["date +%s", "sleep 1"]
    cases = [
        ([PR, "20", "100", SHA], None, True, {}, [1000, 1010, 1020],
         (3, "", "", {f"ci-deadline-{SHA}": "1100\n"}, tick * 2 + ["date +%s"])),
        ([PR, "60", "120"], None, True, {f"ci-deadline-{SHA}": "1000\n"}, [1000],
         (2, "", past, {f"ci-deadline-{SHA}": "1000\n"}, ["date +%s"])),
        ([PR, "60", "10", SHA], None, True, {}, [1000, 1010],
         (3, "", "", {f"ci-deadline-{SHA}": "1010\n"}, tick + ["date +%s"])),
        ([PR, "20", "100", SHA], "abc", True, {}, [1000, 1010, 1020],
         (3, "", bad_sleep * 2, {f"ci-deadline-{SHA}": "1100\n"},
          ["date +%s", "sleep abc", "date +%s", "sleep abc", "date +%s"])),
        ([PR, "20", "100", SHA], None, False, {}, [1000, 1010, 1020],
         (3, "", True, None, tick * 2 + ["date +%s"])),
        ([PR, "20", "100", "def456" * 6 + "def4"], None, True, {}, [1000, 1010, 1020],
         (3, "", "", {"ci-head-" + "def456" * 6 + "def4": "1000\n"}, tick * 2 + ["date +%s"])),
        ([PR, "", "10000", SHA], None, True, {}, [1000, 1539, 1540],
         (3, "", "", {f"ci-deadline-{SHA}": "1600\n"}, tick * 2 + ["date +%s"])),
    ]
    bodies = {
        PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        PAGE_1: json.dumps({"check_runs": [{"status": "completed", "conclusion": None}]}),
        PAGE_2: json.dumps({"check_runs": []}),
        STATUS: json.dumps({"statuses": []}),
    }

    observed = []
    for i, (argv, poll, tdd, marks, clock, expected) in enumerate(cases):
        work = tmp_path / str(i)
        work.mkdir()
        if tdd:
            (work / ".tdd").mkdir()
            for name, text in marks.items():
                (work / ".tdd" / name).write_text(text)
        monkeypatch.chdir(work)
        monkeypatch.setenv("VERI_POLL", "1" if poll is None else poll)
        readings = iter(clock)

        def answer(line, clock=clock, readings=readings, **kwargs):
            if early_read(line, calls):  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
                code, out, err = 0, f"{clock[0]}\n", ""
            elif line == "date +%s":
                code, out, err = 0, f"{next(readings)}\n", ""
            elif line.startswith("sleep "):
                code, out, err = (1, "", bad_sleep) if line == "sleep abc" else (0, "", "")
            else:
                code, out, err = 0, bodies.get(line, ""), ""
            if kwargs.get("stderr") is None:
                sys.stderr.write(err)
                err = None
            return code, out, err

        calls = fake_processes.answers({}, default=answer).calls
        code = wait_ci.main(argv)
        captured = capsys.readouterr()
        err = captured.err if isinstance(expected[2], str) else bool(captured.err)
        recorded = None if not (work / ".tdd").exists() else {
            str(p.relative_to(work / ".tdd")): p.read_text()
            for p in kept(work / ".tdd", deep=True)}
        observed.append((code, captured.out, err, recorded,
                         [c for c in calls if not c.startswith("gh ")]))

    assert observed == [expected for *_, expected in cases]


def test_main_reads_its_numeric_arguments_with_leading_zeros_as_decimal_and_refuses_a_deadline_file_without_one_issue_776(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    mark = f"ci-deadline-{SHA}"
    tick = ["date +%s", "sleep 1"]
    raised = "raised"
    locked = "locked"
    refused = f"wait-ci.sh: deadline file .tdd/{mark} is unreadable or not a non-negative whole number\n"
    cases = [
        ([PR, "1000", "700", SHA], {}, [1000, 1540],
         (3, "", "", {mark: "1600\n"}, tick + ["date +%s"])),
        ([PR, "060", "0100", SHA], {}, [1000, 1059, 1060],
         (3, "", "", {mark: "1100\n"}, tick * 2 + ["date +%s"])),
        ([PR, "09", "100", SHA], {}, [1000, 1009], (3, "", "", {mark: "1100\n"}, tick + ["date +%s"])),
        ([PR, "1.5", "100", SHA], {}, [1000],
         (2, "", "wait-ci.sh: slice-seconds '1.5' is not a non-negative whole number\n", {}, [])),
        ([PR, "60", "09", SHA], {}, [1000, 1009], (3, "", "", {mark: "1009\n"}, tick + ["date +%s"])),
        ([PR, "60", "1.5", SHA], {}, [1000],
         (2, "", "wait-ci.sh: total-seconds '1.5' is not a non-negative whole number\n", {}, [])),
        ([PR, "abc", "100", SHA], {}, [1000],
         (2, "", "wait-ci.sh: slice-seconds 'abc' is not a non-negative whole number\n", {}, [])),
        ([PR, "60", "abc", SHA], {}, [1000],
         (2, "", "wait-ci.sh: total-seconds 'abc' is not a non-negative whole number\n", {}, [])),
        ([PR, "-5", "100", SHA], {}, [1000],
         (2, "", "wait-ci.sh: slice-seconds '-5' is not a non-negative whole number\n", {}, [])),
        ([PR, "60", "0", SHA], {}, [1000], (3, "", "", {mark: "1000\n"}, ["date +%s"])),
        ([PR, "60", "-5", SHA], {}, [1000],
         (2, "", "wait-ci.sh: total-seconds '-5' is not a non-negative whole number\n", {}, [])),
        ([PR, "0", "100", SHA], {mark: "1100\n\n\n"}, [1000],
         (3, "", "", {mark: "1100\n\n\n"}, ["date +%s"])),
        ([PR, "0", "100", SHA], {mark: "01100\n"}, [1000],
         (3, "", "", {mark: "01100\n"}, ["date +%s"])),
        ([PR, "60", "100", SHA], {mark: ""}, [1000], (2, "", refused, {mark: ""}, ["date +%s"])),
        ([PR, "60", "100", SHA], {mark: "0x10"}, [1000], (2, "", refused, {mark: "0x10"}, ["date +%s"])),
        ([PR, "60", "100", SHA], {mark: "now\n"}, [1000], (2, "", refused, {mark: "now\n"}, ["date +%s"])),
        ([PR, "60", "100", SHA], {mark: "abc\n"}, [1000], (2, "", refused, {mark: "abc\n"}, ["date +%s"])),
        ([PR, "60", "100", SHA], {mark: "5000 x\n"}, [1000],
         (2, "", refused, {mark: "5000 x\n"}, ["date +%s"])),
        ([PR, "60", "100", SHA], {mark: locked}, [1000], (2, "", refused, {}, ["date +%s"])),
        ([PR, "60", "120", SHA, "extra", "more"], {}, [1000, 1060],
         (3, "", "", {mark: "1120\n"}, tick + ["date +%s"])),
    ]
    bodies = {
        PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        PAGE_1: json.dumps({"check_runs": [{"status": "completed", "conclusion": None}]}),
        PAGE_2: json.dumps({"check_runs": []}),
        STATUS: json.dumps({"statuses": []}),
    }
    monkeypatch.setenv("VERI_POLL", "1")

    observed = []
    for i, (argv, marks, clock, expected) in enumerate(cases):
        work = tmp_path / str(i)
        (work / ".tdd").mkdir(parents=True)
        for name, text in marks.items():
            if text == locked:
                (work / ".tdd" / name).mkdir()
            else:
                (work / ".tdd" / name).write_text(text)
        monkeypatch.chdir(work)
        readings = iter(clock)

        def answer(line, clock=clock, readings=readings, **kwargs):
            if early_read(line, calls):  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
                out = f"{clock[0]}\n"
            elif line == "date +%s":
                out = f"{next(readings, 99999)}\n"
            else:
                out = bodies.get(line, "")
            return 0, out, "" if kwargs.get("stderr") else None

        calls = fake_processes.answers({}, default=answer).calls
        try:
            code = wait_ci.main(argv)
        except Exception:
            code = raised
        captured = capsys.readouterr()
        err = None if expected[2] is None else (
            captured.err if isinstance(expected[2], str) else bool(captured.err))
        recorded = {str(p.relative_to(work / ".tdd")): p.read_text()
                    for p in kept(work / ".tdd", deep=True)}
        observed.append((code, captured.out, err, recorded,
                         [c for c in calls if not c.startswith("gh ")]))

    assert observed == [expected for *_, expected in cases]


def test_main_bounds_an_omitted_or_empty_total_by_the_mean_of_the_last_five_ci_runs(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    mark = f"ci-deadline-{SHA}"
    listing = "gh run list --repo o/r --workflow CI --status %s --limit 5 --json databaseId,conclusion,startedAt,updatedAt"
    success, failure = listing % "success", listing % "failure"
    tick = ["date +%s", "sleep 1", "date +%s"]
    traceback = "traceback"

    def runs(*spans, updated="%02d:%02d:%02dZ"):
        return json.dumps([
            {"databaseId": i, "conclusion": "x", "startedAt": "2026-01-01T00:00:00Z",
             "updatedAt": "2026-01-01T" + updated % (s // 3600, s // 60 % 60, s % 60)}
            for i, s in spans])

    mixed = {success: runs((9, 120), (7, 125), (5, 132)), failure: runs((8, 120), (6, 130), (1, 10000))}
    long = {success: runs((9, 400), (7, 400), (5, 400)), failure: runs((8, 400), (6, 400), (1, 10))}
    instant = {success: runs((9, 0), (7, 0), (5, 0)), failure: runs((8, 0), (6, 0))}
    few = {success: runs((9, 120), (7, 120)), failure: runs((8, 120), (6, 120))}
    fewer = "wait-ci.sh: fewer than 5 success or failure runs of workflow CI found; bounding the wait at 540 s\n"
    silent = "wait-ci.sh: gh run list could not answer; bounding the wait at 540 s\n"
    cases = [
        ([PR, "30"], mixed, (3, "", "", {mark: "1251\n"}, [success, failure] + tick)),
        ([PR, "30", "", SHA], mixed, (3, "", "", {mark: "1251\n"}, [success, failure] + tick)),
        ([PR, "30", "", SHA], long, (3, "", "", {mark: "1800\n"}, [success, failure] + tick)),
        ([PR, "30", "", SHA], instant, (3, "", "", {mark: "1000\n"}, [success, failure, "date +%s"])),
        ([PR, "30", "", SHA], few, (3, "", fewer, {mark: "1540\n"}, [success, failure] + tick)),
        ([PR, "30", "", SHA], {success: None}, (3, "", silent, {mark: "1540\n"}, [success] + tick)),
        ([PR, "30", "", SHA], {success: "not json", failure: "[]"},
         (3, "", traceback, {mark: "1030\n"}, [success, failure] + tick)),
        ([PR, "30", "", SHA], {success: runs((9, 120), (7, 120), (5, 120), updated="%02d:%02d:%02d.5Z"),
                               failure: runs((8, 120), (6, 120))},
         (3, "", traceback, {mark: "1030\n"}, [success, failure] + tick)),
        ([PR, "30", "100", SHA], mixed, (3, "", "", {mark: "1100\n"}, tick)),
    ]
    bodies = {
        PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        PAGE_1: json.dumps({"check_runs": [{"status": "completed", "conclusion": None}]}),
        PAGE_2: json.dumps({"check_runs": []}),
        STATUS: json.dumps({"statuses": []}),
    }
    monkeypatch.setenv("VERI_POLL", "1")

    observed = []
    for i, (argv, pages, expected) in enumerate(cases):
        work = tmp_path / str(i)
        (work / ".tdd").mkdir(parents=True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
        monkeypatch.chdir(work)
        readings = iter([1000, 1030])

        def answer(line, pages=pages, readings=readings, **kwargs):
            code = 0
            if early_read(line, calls):  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
                out = "1000\n"
            elif line == "date +%s":
                out = f"{next(readings, 99999)}\n"
            elif line in pages:
                code, out = (1, "") if pages[line] is None else (0, pages[line])
            else:
                out = bodies.get(line, "")
            return code, out, "" if kwargs.get("stderr") else None

        calls = fake_processes.answers({}, default=answer).calls
        try:
            code = wait_ci.main(argv)
        except Exception as error:
            code = type(error).__name__
        captured = capsys.readouterr()
        err = captured.err
        if expected[2] == traceback and err.startswith("Traceback") and "bounding" not in err:
            err = traceback
        recorded = {str(p.relative_to(work / ".tdd")): p.read_text()
                    for p in kept(work / ".tdd", deep=True)}
        observed.append((code, captured.out, err, recorded,
                         [c for c in calls if not c.startswith("gh api ")]))

    assert observed == [expected for *_, expected in cases]


def test_main_splits_the_pr_url_at_its_last_pull_and_keys_the_deadline_by_a_head_holding_a_space(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    pr = "https://github.com/o/r/pull/9/pull/7"
    head = "abc 123"
    commits = f"gh api repos/o/r/pull/9/commits/{head}"
    bodies = {
        "gh api repos/o/r/pull/9/pulls/7": json.dumps({"mergeable": True, "head": {"sha": head}}),
        f"{commits}/check-runs?page=1": json.dumps(
            {"total_count": 1, "check_runs": [{"status": "completed", "conclusion": None}]}),
        f"{commits}/status": json.dumps({"statuses": []}),
        "date +%s": "1000\n",
    }
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    def answer(line, **_):
        early_read(line, calls)
        return 0, bodies.get(line, ""), ""

    calls = fake_processes(answer)

    code = wait_ci.main([pr, "0", "100"])
    captured = capsys.readouterr()

    assert (code, captured.out, captured.err, calls,
            {p.name: p.read_text() for p in kept(tmp_path / ".tdd")}) == (
        3, "", "", list(bodies), {f"ci-deadline-{head}": "1100\n"})


PAGE = re.compile(r"gh api repos/o/r/commits/(.+)/check-runs\?page=(\d+)")


def world(fake_processes, heads, runs, statuses=(), tick=60):
    """Fakes gh and the clock: the n-th read of the pull answers heads[n] (None: gh fails),
    its check-run page runs[n], /status <statuses>, and each `date +%s` <tick> more seconds;
    answers the {"reads", "clock"} counts."""
    state = {"reads": 0, "clock": 0, "fresh": True}

    def answer(line, **_):
        if line == PULL:
            state["fresh"] = False
        if line == "date +%s" and state["fresh"]:
            return 0, "0\n", ""
        if line == "date +%s":
            state["clock"] += 1
            return 0, f"{(state['clock'] - 1) * tick}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            if heads is None:
                return 1, "", "gh: error connecting to api.github.com\n"
            head = heads[min(state["reads"], len(heads) - 1)]
            state["reads"] += 1
            return 0, json.dumps({"mergeable": True, "head": {"sha": head}}), ""
        found = PAGE.fullmatch(line)
        if found:
            rows = [] if found.group(2) != "1" else runs[min(state["reads"] - 1, len(runs) - 1)]
            return 0, json.dumps({"check_runs": rows}), ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": list(statuses)}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    return state


FULL_SHA = "89abcdef0123456789abcdef0123456789abcdef"
COMMITS = f"gh api repos/o/r/commits/{FULL_SHA}"
NOT_FOUND = (1, '{"message":"Not Found"}\n', "gh: Not Found (HTTP 404)\n")
UNREACHABLE = (1, "", "gh: error connecting to api.github.com\n")
OPEN_PULL = json.dumps({"number": 1, "state": "open", "draft": False, "head": {"sha": FULL_SHA}})


class Readings(list):
    fresh = True


def served(fake_processes, bodies, refused=lambda line: None):
    """Fakes `date +%s` as a clock 60 s on per read, `sleep` as instant, and every other line by
    <refused>'s answer or else <bodies>: a string is stdout of a 0 exit, a tuple (code, stdout,
    stderr); stderr reaches sys.stderr unless the caller captures it. Answers the clock readings it gave."""
    readings = Readings()

    def answer(line, **kwargs):
        if line == PULL:
            readings.fresh = False
        if line == "date +%s" and readings.fresh:
            return 0, "0\n", ""
        if line == "date +%s":
            readings.append(60 * len(readings))
            return 0, f"{readings[-1]}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        body = refused(line) or bodies.get(line, (1, "", f"unexpected: {line}\n"))
        code, out, err = (0, body, "") if isinstance(body, str) else body
        if kwargs.get("stderr") is None:
            sys.stderr.write(err)
        return code, out, err

    fake_processes(answer)
    return readings


def check_run(name, sha, status, conclusion=None):
    return {"name": name, "head_sha": sha, "status": status, "conclusion": conclusion}


def legacy(state):
    return {"context": "legacy", "state": state}


def sha_bodies(pages, statuses, state):
    """The open pull, the sha's status document and its check-run pages, a tuple page standing for gh's
    answer, then the empty page that ends them."""
    bodies = {
        PULL: OPEN_PULL,
        f"{COMMITS}/status": json.dumps(
            {"state": state, "sha": FULL_SHA, "total_count": len(statuses), "statuses": list(statuses)}),
    }
    for n, page in enumerate(list(pages) + [[]], start=1):
        bodies[f"{COMMITS}/check-runs?page={n}"] = page if isinstance(page, tuple) else json.dumps(
            {"total_count": sum(len(p) for p in pages if isinstance(p, list)), "check_runs": page})
    return bodies


def test_main_keeps_its_bound_across_reads_calls_and_the_head_sha_it_was_given_and_names_a_pr_it_cannot_read(
        tmp_path, wait_ci, fake_processes, run_cli):
    pending, done = {"status": "in_progress", "conclusion": None}, {"status": "completed", "conclusion": "success"}
    old, new, given = "0123456789abcdef" * 2 + "01234567", "76543210fedcba98" * 2 + "76543210", "89abcdef" * 5
    past = "still pending past the deadline recorded for"

    def calls(name, heads, runs, *argvs):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        state = world(fake_processes, heads, runs)
        answers = []
        for argv in argvs:
            state["fresh"] = True
            code, out, err = run_cli(wait_ci, [PR, *argv], env={"VERI_POLL": "0"}, cwd=work)
            answers.append((code, UNREADABLE in err, past in err))
        return answers

    observed = {
        "late": calls("late-1800", [SHA], [[pending], [pending], [done]], ["1800"])
                + calls("late-60", [SHA], [[pending], [pending], [done]], ["60"]),
        "gh fails": calls("gh-fails", None, [[pending]], ["1800"]),
        "headless": calls("headless", [None], [[pending]], ["1800"]),
        "across": calls("across", ["fedcba9876543210" * 2 + "fedcba98"], [[pending]], ["120", "120"], ["120", "120"]),
        "total": calls("total", ["00112233445566778899aabbccddeeff00112233"], [[pending]],
                       ["240", "600"], ["240", "600"]),
        "stale head": calls("stale-head", [old], [[done]], ["60", "60", given]),
        "stale across": calls("stale-across", [old, old, new], [[done]], ["60", "60", given], ["60", "60", given]),
    }

    assert observed == {
        "late": [(0, False, False), (3, False, False)],
        "gh fails": [(2, True, False)],
        "headless": [(2, True, False)],
        "across": [(3, False, False), (2, False, True)],
        "total": [(3, False, False), (3, False, False)],
        "stale head": [(3, False, False)],
        "stale across": [(3, False, False), (3, False, False)],
    }


def test_main_reads_the_rollup_and_legacy_status_contexts_to_pending_green_red_or_unreadable(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(status, conclusion=None):
        return check_run("gates", SHA, status, conclusion)
    success, in_progress = run("completed", "success"), run("in_progress")

    def waited(name, runs, statuses=()):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        state = world(fake_processes, [SHA], [runs], statuses, tick=900)
        code, _, _ = run_cli(wait_ci, [PR, "1800", "1800"], env={"VERI_POLL": "0"}, cwd=work)
        return code, state["reads"], state["clock"] <= 3

    observed = {
        "pending": waited("pending", [success, in_progress]),
        "green": waited("green", [success, run("completed", "neutral"), run("completed", "skipped")]),
        "red": waited("red", [success, run("completed", "failure")]),
        "empty is never 0": waited("empty", []),
        "legacy PENDING": waited("legacy-pending", [success], [legacy("pending")]),
        "legacy EXPECTED": waited("legacy-expected", [success], [legacy("pending")]),
        "legacy FAILURE": waited("legacy-failure", [success], [legacy("failure")]),
        "legacy ERROR": waited("legacy-error", [success], [legacy("error")]),
        "legacy SUCCESS beside a pending run": waited("legacy-success-pending", [in_progress], [legacy("success")]),
        "legacy SUCCESS beside a green run": waited("legacy-success-green", [success], [legacy("success")]),
        "all skipped": waited("all-skipped", [run("completed", "skipped"), run("completed", "skipped")]),
        "legacy with no state": waited("stateless", [success], [{"context": "legacy"}])[:2],
    }

    assert observed == {
        "pending": (3, 2, True),
        "green": (0, 1, True),
        "red": (1, 1, True),
        "empty is never 0": (2, 3, True),
        "legacy PENDING": (3, 2, True),
        "legacy EXPECTED": (3, 2, True),
        "legacy FAILURE": (1, 1, True),
        "legacy ERROR": (1, 1, True),
        "legacy SUCCESS beside a pending run": (3, 2, True),
        "legacy SUCCESS beside a green run": (0, 1, True),
        "all skipped": (3, 2, True),
        "legacy with no state": (2, 3),
    }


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


def test_main_names_a_conflicting_pr_at_its_first_read_only_while_its_head_has_no_check_and_otherwise_decides_by_its_checks_issue_688(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(status, conclusion=None):
        return check_run("gates", FULL_SHA, status, conclusion)
    other = "0123456789abcdef" * 2 + "01234567"
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    past = f"wait-ci.sh: checks of {PR} still pending past the deadline recorded for {FULL_SHA}\n"

    def waited(name, mergeable, runs, *argvs):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([runs] if runs else [], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": mergeable,
                                   "head": {"sha": FULL_SHA}})
        reads = []
        served(fake_processes, bodies, lambda line: reads.append(line) if line == PULL else None)
        answers = []
        for argv in argvs:
            code, out, err = run_cli(wait_ci, [PR, *argv], env={"VERI_POLL": "0"}, cwd=work)
            answers.append((code, out, err))
        return answers, len(reads)

    observed = {
        "conflicting, no check": waited("conflict", False, [], ["540", "600", FULL_SHA]),
        "conflicting, no check, another head given": waited("conflict-stale", False, [], ["540", "600", other]),
        "unknown, no check": waited("unknown", None, [], ["540", "600", FULL_SHA]),
        "conflicting, green": waited("conflict-green", False, [run("completed", "success")],
                                     ["540", "600", FULL_SHA])[0],
        "conflicting, red": waited("conflict-red", False,
                                   [run("completed", "success"), run("completed", "failure")],
                                   ["540", "600", FULL_SHA])[0],
        "conflicting, pending": waited("conflict-pending", False, [run("in_progress")], ["540", "600", FULL_SHA])[0],
        "conflicting, pending across the deadline": waited("conflict-across", False, [run("in_progress")],
                                                           ["120", "120", FULL_SHA], ["120", "120", FULL_SHA])[0],
    }

    assert observed == {
        "conflicting, no check": ([(2, "", conflict)], 1),
        "conflicting, no check, another head given": ([(2, "", conflict)], 1),
        "unknown, no check": ([(3, "", "")], 10),
        "conflicting, green": [(0, "", "")],
        "conflicting, red": [(1, "gates\n", "")],
        "conflicting, pending": [(3, "", "")],
        "conflicting, pending across the deadline": [(3, "", ""), (2, "", past)],
    }


def test_main_names_a_conflicting_pr_at_its_first_read_when_its_head_has_only_skipped_check_runs_issue_2141(
        tmp_path, wait_ci, fake_processes, run_cli):
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "skipped")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": False,
                               "head": {"sha": FULL_SHA}})
    reads = []
    served(fake_processes, bodies, lambda line: reads.append(line) if line == PULL else None)

    answer = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (answer, len(reads)) == ((2, "", conflict), 1)


def test_main_ends_its_slice_with_3_when_mergeability_is_unknown_and_its_head_has_only_skipped_check_runs_issue_2141(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "skipped")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": None,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    answer = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert answer == (3, "", "")


def test_main_refuses_a_missing_pr_url_or_a_bad_number_and_records_the_deadline_in_its_own_working_directory_issue_775_776(
        tmp_path, wait_ci, fake_processes, run_cli):
    def bad(which, value):
        return f"wait-ci.sh: {which} '{value}' is not a non-negative whole number\n"
    mark = f"ci-deadline-{FULL_SHA}"

    def waited(name, argv, status="in_progress", conclusion=None):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([[check_run("gates", FULL_SHA, status, conclusion)]], [], "pending")
        reads = []
        served(fake_processes, bodies, lambda line: reads.append(line) if line.startswith("gh ") else None)
        code, out, err = run_cli(wait_ci, argv, env={"VERI_POLL": "0"}, cwd=work)
        recorded = {p.name: p.read_text() for p in kept(work / ".tdd")}
        return code, out, err, recorded, bool(reads)

    observed = {
        "no argument": waited("none", []),
        "empty pr-url, slice 60": waited("empty", ["", "60"]),
        "slice abc": waited("slice-abc", [PR, "abc", "100"]),
        "total xyz": waited("total-xyz", [PR, "60", "xyz"]),
        "slice 1.5": waited("slice-fraction", [PR, "1.5", "100"]),
        "total 1.5": waited("total-fraction", [PR, "60", "1.5"]),
        "total abc": waited("total-abc", [PR, "60", "abc"]),
        "pending, from another working directory": waited("elsewhere-pending", [PR, "540", "600"]),
        "green, from another working directory": waited("elsewhere-green", [PR, "540", "600"],
                                                        "completed", "success"),
    }

    assert observed == {
        "no argument": (2, "", USAGE, {}, False),
        "empty pr-url, slice 60": (2, "", USAGE, {}, False),
        "slice abc": (2, "", bad("slice-seconds", "abc"), {}, False),
        "total xyz": (2, "", bad("total-seconds", "xyz"), {}, False),
        "slice 1.5": (2, "", bad("slice-seconds", "1.5"), {}, False),
        "total 1.5": (2, "", bad("total-seconds", "1.5"), {}, False),
        "total abc": (2, "", bad("total-seconds", "abc"), {}, False),
        "pending, from another working directory": (3, "", "", {mark: "600\n"}, True),
        "green, from another working directory": (0, "", "", {}, True),
    }


def test_main_exits_2_naming_draft_and_records_no_deadline_on_a_draft_pr_issue_2147(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)

    def answer(line):
        if line == PULL:
            return json.dumps({"number": 1, "state": "open", "draft": True, "head": {"sha": FULL_SHA}})
        return sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending").get(line)

    served(fake_processes, {}, answer)
    code, _, err = run_cli(wait_ci, [PR, "120", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, "draft" in err, sorted(p.name for p in kept(work / ".tdd"))) == (2, True, [])


def test_main_on_a_non_draft_pr_still_records_its_deadline_and_ends_0_green_1_red_2_past_it_3_pending_issue_2147(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    base = f"gh api repos/o/r/commits/{FULL_SHA}"
    state = {"runs": []}

    def answer(line):
        if line == PULL:
            return OPEN_PULL
        if line == f"{base}/check-runs?page=1":
            return json.dumps({"total_count": 1, "check_runs": state["runs"]})
        if line == f"{base}/check-runs?page=2":
            return json.dumps({"total_count": 1, "check_runs": []})
        if line == f"{base}/status":
            return json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []})

    served(fake_processes, {}, answer)
    observed = []
    for conclusion in (None, "success", "failure"):
        state["runs"] = [check_run("gates", FULL_SHA, "completed" if conclusion else "in_progress", conclusion)]
        code, _, _ = run_cli(wait_ci, [PR, "120", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, mark.exists()))
    mark.write_text("0\n")
    state["runs"] = [check_run("gates", FULL_SHA, "in_progress")]
    code, _, _ = run_cli(wait_ci, [PR, "120", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    observed.append((code, mark.exists()))

    assert observed == [(3, True), (0, True), (1, True), (2, True)]


def test_main_counts_a_failed_read_of_the_checks_as_one_pending_poll_and_reads_again_issue_1553(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def refused(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 2:
                return (1, "", "gh: HTTP 500: Internal Server Error\n")

    served(fake_processes, bodies, refused)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "1800", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 3)


def test_main_exits_2_naming_the_checks_only_after_three_consecutive_failed_reads_issue_1553(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def refused(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            return (1, "", "")

    served(fake_processes, bodies, refused)
    code, _, err = run_cli(wait_ci, [PR, "1800", "0", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads), err) == (
        2, 3, f"wait-ci.sh: could not read the checks of {FULL_SHA}\n")


def test_main_keeps_reading_through_http_5xx_failures_until_the_deadline_passes_then_exits_2_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("600\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    status_reads = []

    def unavailable(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, bodies, unavailable)
    code, _, err = run_cli(wait_ci, [PR, "1800", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads) > 3, err.endswith(
        f"wait-ci.sh: could not read the checks of {FULL_SHA}\n")) == (2, True, True)


def test_main_returns_the_answer_of_a_read_that_succeeds_after_more_than_three_http_5xx_failures_before_the_deadline_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def unavailable_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, bodies, unavailable_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 6)


def test_main_returns_the_answer_of_a_read_that_succeeds_after_more_than_three_http_429_failures_before_the_deadline_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def rate_limited_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: HTTP 429: Too Many Requests\n")

    served(fake_processes, bodies, rate_limited_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 6)


def test_main_returns_the_answer_of_a_read_that_succeeds_after_more_than_three_http_403_rate_limit_failures_before_the_deadline_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def limited_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    served(fake_processes, bodies, limited_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads)) == (0, 6)


def test_main_waits_until_the_rate_limit_reset_before_the_deadline_then_reads_again_and_exits_0_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    reads, slept = [], []

    def limited_once(line):
        if line == f"{COMMITS}/status":
            reads.append(line)
            if len(reads) == 1:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, "1000\n", ""
            if line.startswith("sleep "):
                slept.append(float(line.split()[1]))
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1500)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, limited_once)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(reads), sum(slept) >= 500) == (0, 2, True)


def test_main_exits_2_without_sleeping_when_the_rate_limit_reset_falls_past_the_deadline_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    slept = []

    def always_limited(line):
        if line == f"{COMMITS}/status":
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, "6000\n", ""
            if line.startswith("sleep "):
                slept.append(float(line.split()[1]))
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 9601)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, always_limited)
    code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, sum(slept) < 500, "rate limit" in err and "9601" in err and "6000" in err) == (2, True, True)


def test_main_records_the_deadline_before_waiting_for_a_rate_limit_reset_and_exits_2_when_it_falls_at_or_past_it_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, (mark, now, reset, refusals) in enumerate([(None, 1000, 1500, 1), ("6000\n", 6000, 9700, None)]):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        if mark:
            (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text(mark)
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        reads, slept = [], []
        def limited(line, reads=reads, refusals=refusals):
            if line == f"{COMMITS}/status":
                reads.append(line)
                if refusals is None or len(reads) <= refusals:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        def clocked(inner, now=now):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{now}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)
        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, reset=reset, **__: reset)
        monkeypatch.setattr(veri.github.time, "sleep", slept.append)
        served(clocked, bodies, limited)
        code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        recorded = (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text().strip()
        observed.append((code, len(reads), sum(slept) >= 500, recorded, "rate limit" in err and str(reset) in err))
    assert observed == [(0, 2, True, "1600", False), (2, 1, False, "6000", True)]


def test_main_asks_again_a_minute_apart_until_a_read_is_answered_when_the_reset_falls_at_or_past_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, reset in enumerate((1600, 1601)):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 1000}, []

        def limited_three_times(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                if len(asked) <= 3:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, reset=reset, **__: reset)
        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_three_times)
        code, _, _ = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        recorded = (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text().strip()
        observed.append((code, len(asked), all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False)), recorded))

    assert observed == [(0, 4, True, "1600")] * 2


def test_main_cuts_its_minute_sleep_at_the_slice_end_and_exits_3_with_no_further_read_when_the_reset_is_past_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, asked, waited = {"now": 1000}, [], []

    def always_limited(line):
        if line == f"{COMMITS}/status":
            asked.append(clock["now"])
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def slept(seconds):
        clock["now"] += int(float(seconds))
        waited.append(int(float(seconds)))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1900)
    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, bodies, always_limited)
    code, _, _ = run_cli(wait_ci, [PR, "100", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, asked, waited) == (3, [1000, 1060], [60, 40])


def test_main_makes_no_gh_call_until_a_reset_at_most_an_hour_away_then_reports_the_checks_when_refused_at_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    rate_limit = "gh api rate_limit --jq .resources.core.reset"
    observed = []
    for conclusion in ("success", "failure"):
        work = tmp_path / conclusion
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", conclusion)]], [], "success")
        clock, refused, early = {"now": 6000}, [], []

        def limited_until_the_reset(line, clock=clock, refused=refused):
            if line == f"{COMMITS}/status" and clock["now"] < 9600:
                refused.append(line)
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, refused=refused, early=early):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line.startswith("gh ") and refused and clock["now"] < 9600:
                    if (line, clock["now"]) != (rate_limit, 6000):
                        early.append((line, clock["now"]))
                if line == rate_limit:
                    return 0, "9600\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_until_the_reset)
        code, out, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        observed.append((code, "gates" in out, early))

    assert observed == [(0, False, []), (1, True, [])]


def test_main_makes_no_gh_call_before_the_time_an_earlier_call_cut_at_its_slice_end_was_waiting_for_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for deadline, start, reset, until, slices in ((1600, 1000, 1900, 1060, (30, 20, 540)),
                                                  (6000, 6000, 9600, 9600, (100, 100, 7200))):
        work = tmp_path / str(until)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text(f"{deadline}\n")
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": start}, []

        def limited_until(line, clock=clock, until=until):
            if line == f"{COMMITS}/status" and clock["now"] < until:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, asked=asked, reset=reset):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line.startswith("gh "):
                    asked.append(clock["now"])
                if line.startswith("gh run list "):
                    return 0, "[]", ""
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{reset}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_until)
        codes, early = [], set()
        for call, span in enumerate(slices):
            asked.clear()
            code, _, _ = run_cli(wait_ci, [PR, str(span), "", FULL_SHA],
                                 env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
            codes.append(code)
            if call:
                early.update(at for at in asked if at < until)
        observed.append((codes, sorted(early)))

    assert observed == [([3, 3, 0], []), ([3, 3, 0], [])]


def test_main_with_no_head_sha_makes_no_gh_call_before_the_time_an_earlier_call_for_that_pr_was_waiting_for_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    other_sha = "f" * 40
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    other = {line.replace(FULL_SHA, other_sha).replace("pulls/1", "pulls/2"): body.replace(FULL_SHA, other_sha)
             for line, body in done.items()}
    observed = []
    for n, (refused_read, reset, until, slices) in enumerate((
            (f"{COMMITS}/status", 1900, 1060, (30, 20, 540)),
            (PULL, 1900, 1060, (30, 20, 540)),
            (f"{COMMITS}/status", 4000, 4000, (700, 100, 7200)),
            (PULL, 4000, 4000, (700, 100, 7200)))):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        clock, asked = {"now": 1000}, []

        def limited_until(line, clock=clock, refused_read=refused_read, until=until):
            if line == refused_read and clock["now"] < until:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, asked=asked, reset=reset):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line.startswith("gh "):
                    asked.append(clock["now"])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{reset}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        def call(pr, span, work=work, asked=asked):
            asked.clear()
            code, _, _ = run_cli(wait_ci, [pr, str(span), "600"],
                                 env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
            return code, list(asked)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, {**done, **other}, limited_until)
        first, _ = call(PR, slices[0])
        other_code, other_asked = call("https://github.com/o/r/pull/2", 540)
        second, second_asked = call(PR, slices[1])
        third, third_asked = call(PR, slices[2])
        observed.append(([first, second, third], (other_code, other_asked[:1]), sorted(set(second_asked)), third_asked[:1]))

    assert observed == [([3, 3, 0], (0, [1030]), [], [1060])] * 2 + [([3, 3, 0], (0, [1700]), [], [4000])] * 2


def test_main_moves_the_deadline_later_by_the_refused_time_on_reaching_a_reset_past_it_and_waits_for_pending_checks_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5700}

    def limited_then_pending(line):
        if line == f"{COMMITS}/status" and clock["now"] < 7200:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7300 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_then_pending)
    codes = [run_cli(wait_ci, [PR, span, "6000", FULL_SHA],
                     env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)[0]
             for span in ("200", "7200")]

    assert (codes, mark.read_text().strip()) == ([3, 0], "7500")


def test_main_moves_the_deadline_later_by_the_refused_time_and_waits_for_pending_checks_when_the_reset_falls_just_past_it_before_the_next_minute_read_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5950}

    def limited_until_the_reset_then_pending(line):
        if line == f"{COMMITS}/status" and clock["now"] < 6005:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 6030 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "6005\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_until_the_reset_then_pending)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "5", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, mark.read_text().strip()) == (0, "6055")


def test_main_moves_the_deadline_later_by_the_whole_refused_time_when_reads_stay_refused_after_the_reset_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5700}

    def limited_past_the_reset_then_pending(line):
        if line == f"{COMMITS}/status" and clock["now"] < 7320:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7560 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_past_the_reset_then_pending)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, mark.read_text().strip()) == (0, "7620")


def test_main_goes_on_by_the_moved_deadline_when_the_same_call_polled_pending_checks_under_the_old_one_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5700}

    def pending_then_limited_then_pending(line):
        if line == f"{COMMITS}/status" and 5760 <= clock["now"] < 7200:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7300 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, pending_then_limited_then_pending)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, clock["now"] >= 7300) == (0, True)


def test_main_moves_the_deadline_later_only_by_the_time_since_the_first_new_refusal_after_an_answered_read_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, refused = {"now": 5000}, []

    def limited_twice_with_pending_between(line):
        if line == f"{COMMITS}/status" and (clock["now"] < 5100 or 5700 <= clock["now"] < 7200):
            refused.append(clock["now"])
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7300 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_twice_with_pending_between)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, refused[:3], mark.read_text().strip()) == (0, [5000, 5060, 5720], "7480")


def test_main_waits_past_the_deadline_and_leaves_no_empty_keyed_mark_when_the_pr_head_read_is_refused_with_no_sha_given_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, asked = {"now": 1000}, []

    def limited_until_the_reset(line):
        if line == PULL:
            asked.append(clock["now"])
            if clock["now"] < 1900:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "1900\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, bodies, limited_until_the_reset)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "600"],
                         env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
    unkeyed = sorted(mark.name for mark in (work / ".tdd").glob("ci-*-"))

    assert (code, asked[-1], unkeyed) == (0, 1900, [])


def test_main_asks_a_minute_apart_after_the_waited_for_reset_whatever_reset_is_then_stated_and_exits_0_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for later in (7200, 10800):
        work = tmp_path / str(later)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 6000}, []

        def limited_past_the_reset(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                if clock["now"] < 7440:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, later=later):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{7200 if clock['now'] < 7200 else later}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_past_the_reset)
        code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        apart = all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False))
        observed.append((code, apart, asked[-1] <= 7500))

    assert observed == [(0, True, True)] * 2


def test_main_exits_2_naming_the_reset_and_the_deadline_when_reads_are_still_refused_five_minutes_after_the_reset_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, slices in enumerate((("7200",), ("1400", "7200"))):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
        mark.write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 5900}, []

        def always_limited(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{7200 if clock['now'] < 7200 else 10800}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, always_limited)
        codes = []
        for span in slices:
            code, _, err = run_cli(wait_ci, [PR, span, "6000", FULL_SHA],
                                   env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
            codes.append(code)
        deadline = mark.read_text().strip()
        observed.append((codes, "7200" in err and deadline in err, 7500 <= asked[-1] <= 7560))

    assert observed == [([2], True, True), ([3, 2], True, True)]


def test_main_asks_a_minute_apart_until_five_minutes_after_a_reset_already_past_at_the_first_refusal_after_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for reset, answered_from, last_from, last_to in ((6000, 6200, 6200, 6260), (6001, 9999, 6301, 6361)):
        work = tmp_path / str(reset)
        (work / ".tdd").mkdir(parents=True)
        mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
        mark.write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 6030}, []

        def limited_until(line, clock=clock, asked=asked, answered_from=answered_from):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                if clock["now"] < answered_from:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, reset=reset):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{reset}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_until)
        code, _, err = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        apart = all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False))
        named = code != 2 or str(reset) in err and mark.read_text().strip() in err
        observed.append((code, apart, last_from <= asked[-1] <= last_to, named))

    assert observed == [(0, True, True, True), (2, True, True, True)]


def test_main_keeps_the_reset_already_past_at_the_first_refusal_after_the_deadline_when_a_later_one_is_then_stated_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for later in (10800, 7200):
        work = tmp_path / str(later)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 6030}, []

        def always_limited(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, later=later):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{6001 if clock['now'] == 6030 else later}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, always_limited)
        code, _, err = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        apart = all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False))
        observed.append((code, apart, 6301 <= asked[-1] <= 6361, "6001" in err and "6000" in err))

    assert observed == [(2, True, True, True)] * 2


def test_main_fresh_window_drops_the_waited_for_reset_so_the_next_wait_asks_again_a_minute_after_a_refusal_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, asked, stated = {"now": 6030}, [], {"reset": 7200, "answered_from": 99999}

    def limited_until(line):
        if line == f"{COMMITS}/status":
            asked.append(clock["now"])
            if clock["now"] < stated["answered_from"]:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, f"{stated['reset']}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, bodies, limited_until)
    env = {"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}
    earlier, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA], env=env, cwd=work)
    run_cli(wait_ci, ["--fresh-window", FULL_SHA], cwd=work)
    clock["now"], stated["reset"], stated["answered_from"] = 7600, 10800, 10800
    asked.clear()
    code, _, _ = run_cli(wait_ci, [PR, "7200", "600", FULL_SHA], env=env, cwd=work)

    deadline = (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text().strip()

    assert (earlier, code, asked, deadline) == (2, 0, [*range(7600, 8201, 60), 10800], "11400")


def test_main_waits_for_the_rate_limit_reset_of_the_check_runs_read_and_of_the_pr_head_read_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, refused_line in enumerate([f"{COMMITS}/check-runs?page=1", PULL]):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        reads, slept = [], []
        def limited_once(line, reads=reads, refused_line=refused_line):
            if line == refused_line:
                reads.append(line)
                if len(reads) == 1:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        def clocked(inner):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, "1000\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)
        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1500)
        monkeypatch.setattr(veri.github.time, "sleep", slept.append)
        served(clocked, bodies, limited_once)
        code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, len(reads), sum(slept) >= 500))
    assert observed == [(0, 2, True), (0, 2, True)]


def test_main_takes_the_backoff_retry_without_a_traceback_when_the_rate_limit_reset_is_unknown_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    reads, slept = [], []
    def limited_once(line):
        if line == f"{COMMITS}/status":
            reads.append(line)
            if len(reads) == 1:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, "1000\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)
    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: None)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, limited_once)
    code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    assert (code, len(reads), "Traceback" in err, slept) == (0, 2, False, [])


def backoff_run(wait_ci, fake_processes, run_cli, work, env, fails, clock=None):
    """Runs wait-ci over a status endpoint that answers HTTP 503 on its <fails> -numbered reads,
    pending on the others until the last; answers (code, sleeps, status reads)."""
    (work / ".tdd").mkdir(parents=True, exist_ok=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    if not mark.exists():
        mark.write_text("6000\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    green = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    reads, sleeps, ticks, pulled = [], [], [], []

    def answer(line):
        if line == f"{COMMITS}/status":
            reads.append(line)
            if len(reads) in fails:
                return (1, "", "gh: HTTP 503: Service Unavailable\n")
        return (green if len(reads) >= final_read else pending).get(line)

    final_read = max(fails)

    def recording(inner):
        def spy(line, **kwargs):
            if line.startswith("sleep "):
                sleeps.append(float(line.split()[1]))
            if line == PULL:
                pulled.append(1)
            if clock is not None and line == "date +%s" and pulled:
                ticks.append(1)
                return 0, f"{clock[min(len(ticks) - 1, len(clock) - 1)]}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    served(recording, {}, answer)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env=env, cwd=work)
    return code, sleeps, len(reads)


def test_main_doubles_its_wait_from_the_poll_interval_per_consecutive_unread_read_by_default_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "3"}, fails={1, 2, 3, 4})

    assert (code, sleeps, reads) == (0, [3.0, 6.0, 12.0, 24.0], 5)


def test_main_caps_one_backoff_sleep_at_60_seconds_issue_3089(tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "40"}, fails={1, 2, 3, 4})

    assert (code, sleeps, reads) == (0, [40.0, 60.0, 60.0, 60.0], 5)


def test_main_sleeps_the_poll_interval_flat_between_retries_when_the_backoff_is_0_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "3", "VERI_CI_RETRY_BACKOFF": "0"}, fails={1, 2, 3, 4})

    assert (code, sleeps, reads) == (0, [3.0, 3.0, 3.0, 3.0], 5)


def test_main_restarts_its_backoff_at_the_poll_interval_after_a_read_that_succeeds_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_POLL": "3"}, fails={1, 2, 4})

    assert (code, sleeps, reads) == (0, [3.0, 6.0, 3.0, 3.0], 5)


def test_main_ends_with_2_at_the_very_second_of_its_deadline_and_retries_one_second_before_it_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("1000\n")
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, work,
                                      {"VERI_POLL": "0"}, fails=set(range(1, 99)), clock=[999, 1000])

    assert (code, reads) == (2, 4)


def test_main_refuses_a_ci_retry_backoff_other_than_0_1_or_empty_with_2_naming_the_value_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    observed = []
    for value in ("abc", "2", "-1", "1.5"):
        calls = fake_processes(lambda line, **_: (0, "", ""))
        code, _, err = run_cli(wait_ci, [PR, "60", "60", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_RETRY_BACKOFF": value}, cwd=work)
        observed.append((code, err, calls))

    assert observed == [(2, "wait-ci.sh: VERI_CI_RETRY_BACKOFF '%s' is not 0 or 1\n" % value, [])
                        for value in ("abc", "2", "-1", "1.5")]


def test_main_retries_http_5xx_reads_from_its_first_call_with_no_deadline_mark_written_beforehand_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    status_reads = []

    def unavailable_five_times(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            if len(status_reads) <= 5:
                return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, bodies, unavailable_five_times)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads), (work / ".tdd" / f"ci-deadline-{FULL_SHA}").exists()) == (0, 6, True)


def test_main_exits_2_naming_the_checks_on_the_first_read_failing_with_an_http_404_without_retrying_or_sleeping_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    status_reads = []
    sleeps = []

    def missing(line):
        if line == f"{COMMITS}/status":
            status_reads.append(line)
            return (1, "", "gh: Not Found (HTTP 404)\n")

    def recording(answer):
        def spy(line, **kwargs):
            if line.startswith("sleep "):
                sleeps.append(line)
            return answer(line, **kwargs)
        fake_processes(spy)

    served(recording, bodies, missing)
    code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(status_reads), sleeps, err.endswith(
        f"wait-ci.sh: could not read the checks of {FULL_SHA}\n")) == (2, 1, [], True)


def test_main_resets_the_failed_read_count_on_a_successful_poll_so_alternating_failures_never_end_the_wait_issue_1553(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending")
    green = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    polls = []

    def alternating(line):
        if line == f"{COMMITS}/check-runs?page=1":
            polls.append(line)
        body = (green if len(polls) >= 7 else pending).get(line)
        if line == f"{COMMITS}/status" and len(polls) in (1, 3, 5):
            return (1, "", "gh: HTTP 500: Internal Server Error\n")
        return body

    served(fake_processes, {}, alternating)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "1800", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(polls)) == (0, 7)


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


def test_main_prints_the_names_of_the_failed_check_runs_as_one_comma_joined_line_on_exit_1_issue_1904(
        monkeypatch, capsys, wait_ci, fake_processes):
    def named(name, conclusion, status="completed"):
        return {"name": name, "status": status, "conclusion": conclusion}

    runs = [named("build", "failure"), named("lint", "success"), named("docs", "SKIPPED"),
            named("Test", "TIMED_OUT"), named("soft", "Neutral"), named("slow", None, "in_progress")]
    bodies = {
        PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        PAGE_1: json.dumps({"total_count": len(runs), "check_runs": runs}),
        PAGE_2: json.dumps({"total_count": len(runs), "check_runs": []}),
        STATUS: json.dumps({"state": "x", "statuses": []}),
        "date +%s": "0\n",
    }
    fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    captured = capsys.readouterr()

    assert (code, captured.out) == (1, "build,Test\n")


def test_main_prints_nothing_on_stdout_on_exit_0_2_or_3_issue_1904(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    def named(name, conclusion, status="completed"):
        return {"name": name, "status": status, "conclusion": conclusion}

    cases = [
        (True, [named("build", "success"), named("docs", "skipped")], 0),
        (False, [], 2),
        (True, [named("build", "failure", "queued"), named("lint", "success")], 3),
    ]

    observed = []
    for i, (mergeable, runs, _) in enumerate(cases):
        work = tmp_path / str(i)
        (work / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(work)
        monkeypatch.setenv("VERI_POLL", "0")
        bodies = {
            PULL: json.dumps({"mergeable": mergeable, "head": {"sha": SHA}}),
            PAGE_1: json.dumps({"total_count": len(runs), "check_runs": runs}),
            PAGE_2: json.dumps({"total_count": len(runs), "check_runs": []}),
            STATUS: json.dumps({"state": "x", "statuses": []}),
                    "date +%s": "1000\n",
        }
        fake_processes(lambda line, bodies=bodies, **_: (0, bodies.get(line, ""), ""))
        code = wait_ci.main([PR, "0", "0", SHA])
        observed.append((code, capsys.readouterr().out))

    assert observed == [(code, "") for *_, code in cases]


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


def test_main_exits_0_on_the_first_poll_of_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_0_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    reads = []
    served(fake_processes, bodies, lambda line: reads.append(line) if line == PULL else None)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out, len(reads), err.count("\n"), "no checks" in err, "VERI_CI_ON_PR=0" in err,
            sorted(p.name for p in kept(work / ".tdd"))) == (0, "", 1, 1, True, True, [])


def test_main_exits_0_for_a_no_checks_pr_when_the_claude_md_line_says_ci_on_pr_0_and_the_variable_is_unset_and_a_workflow_triggers_on_pull_request(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / "CLAUDE.md").write_text("veri: ci on pr: 0\n")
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

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out) == (0, "")


def test_main_exits_2_with_one_stderr_line_naming_a_claude_md_ci_on_pr_line_that_is_neither_0_nor_1(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: maybe\n")
    served(fake_processes, sha_bodies([], [], "pending"))

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "veri: ci on pr:" in err and "maybe" in err, len(err.splitlines())) == (2, "", True, 1)


def test_4332_a_no_checks_pr_under_ci_on_pr_0_exits_0_with_stderr_naming_has_no_checks_the_text_pr_ready_wait_reads(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"},
                             cwd=work)

    assert (code, "has no checks" in err) == (0, True)


@pytest.mark.parametrize("ci_on_pr", [None, "1"])
def test_main_still_ends_its_slice_with_3_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_or_1_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli, ci_on_pr):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)
    env = {"VERI_POLL": "0"}
    if ci_on_pr:
        env["VERI_CI_ON_PR"] = ci_on_pr

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env=env, cwd=work)

    assert (code, out) == (3, "")


def test_main_still_ends_1_naming_the_failed_check_run_when_ci_on_pr_is_0_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("build", FULL_SHA, "completed", "failure")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                           env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out) == (1, "build\n")


def test_main_still_ends_its_slice_with_3_on_a_pending_check_run_when_ci_on_pr_is_0_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("build", FULL_SHA, "in_progress")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                           env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out) == (3, "")


def test_main_still_reads_a_mismatched_head_as_pending_with_3_when_ci_on_pr_is_0_and_no_checks_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", "0123456789abcdef0123456789abcdef01234567"],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out, "says none will come" in err) == (3, "", False)


def test_main_refuses_a_ci_on_pr_other_than_0_1_or_empty_with_2_naming_the_value_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "maybe"}, cwd=work)

    assert (code, out, "maybe" in err) == (2, "", True)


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


def test_main_keeps_its_wait_with_3_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_only_a_pull_request_target_workflow_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request_target\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out) == (3, "")


def test_main_exits_0_warning_no_check_will_come_when_ci_on_pr_is_unset_and_a_push_only_workflow_mentions_pull_request_in_a_step_and_a_comment_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    answers = {}
    for name, on in (("inline", "on: push\n"), ("map", "on:\n  push:\n    branches: [main]\n")):
        work = tmp_path / ("work-" + name)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        workflow = ("name: CI\n# runs on push, not on pull_request\n%sjobs:\n  t:\n    steps:\n"
                    "      - run: echo pull_request\n" % on)

        def workflows(line, workflow=workflow):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(workflow.encode()).decode()})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[name] = (code, out, "no check will come" in err)

    assert answers == {"inline": (0, "", True), "map": (0, "", True)}


def test_main_keeps_its_wait_with_3_on_a_no_checks_pr_whose_only_workflow_holds_pull_request_in_a_form_not_read_as_a_mapping_in_full_issue_4570(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    forms = {
        "double-quoted-on": ("base64", "\"on\":\n  pull_request:\n"),
        "single-quoted-on": ("base64", "'on':\n  pull_request:\n"),
        "json": ("base64", "{\"on\": {\"pull_request\": {}}, \"jobs\": {}}\n"),
        "flow-root": ("base64", "{on: pull_request, jobs: {}}\n"),
        "flow-root-list": ("base64", "{on: [pull_request], jobs: {}}\n"),
        "over-1-mb": ("none", ""),
    }
    answers = {}
    for name, (encoding, workflow) in forms.items():
        work = tmp_path / ("work-" + name)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        content = base64.b64encode(workflow.encode()).decode() if encoding == "base64" else workflow

        def workflows(line, encoding=encoding, content=content):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": encoding, "content": content})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[name] = (code, out)

    assert answers == {name: (3, "") for name in forms}

def test_main_exits_0_warning_no_check_will_come_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_no_workflows_directory_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})

    def workflows(line):
        return NOT_FOUND if ".github/workflows" in line else None

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "no check will come" in err) == (0, "", True)


def test_main_counts_a_trigger_list_holding_pull_request_as_triggering_and_a_push_only_list_as_not_when_ci_on_pr_is_unset_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    answers = {}
    for trigger in ("[push, pull_request]", "[push]"):
        work = tmp_path / ("work-" + trigger.strip("[]").replace(", ", "-"))
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        workflow = "name: CI\non: %s\njobs: {}\n" % trigger

        def workflows(line, workflow=workflow):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(workflow.encode()).decode()})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[trigger] = (code, out, "no check will come" in err)

    assert answers == {"[push, pull_request]": (3, "", False), "[push]": (0, "", True)}


def test_main_counts_an_on_map_holding_a_pull_request_key_as_triggering_and_the_same_map_without_it_as_not_when_ci_on_pr_is_unset_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    answers = {}
    for name, on in (("with", "on:\n  push:\n    branches: [main]\n  pull_request:\n    branches: [main]\n"),
                     ("without", "on:\n  push:\n    branches: [main]\n")):
        work = tmp_path / ("work-" + name)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        workflow = "name: CI\n%sjobs: {}\n" % on

        def workflows(line, workflow=workflow):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(workflow.encode()).decode()})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[name] = (code, out, "no check will come" in err)

    assert answers == {"with": (3, "", False), "without": (0, "", True)}


def test_main_exits_0_warning_no_check_will_come_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_only_workflow_call_and_schedule_workflows_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    files = {"call.yml": "name: Call\non:\n  workflow_call:\njobs: {}\n",
             "nightly.yml": "name: Nightly\non:\n  schedule:\n    - cron: '0 0 * * *'\njobs: {}\n"}

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        path = line.split("?")[0]
        for name, text in files.items():
            if path.endswith(name):
                return json.dumps({"name": name, "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(text.encode()).decode()})
        return json.dumps([{"name": n, "type": "file", "path": ".github/workflows/" + n} for n in files])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "no check will come" in err) == (0, "", True)


def test_main_keeps_its_wait_with_3_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_1_and_the_head_tree_has_no_pull_request_workflow_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: push\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "1"}, cwd=work)

    assert (code, out, "no check will come" in err) == (3, "", False)


def test_main_still_exits_2_naming_the_conflict_on_a_conflicting_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_no_pull_request_workflow_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": False,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: push\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, err) == (2, "", conflict)


def test_main_writes_no_deadline_mark_for_a_draft_pr_whose_reads_fail_and_ends_2_unreadable_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    reads = []

    def answer(line):
        if line == PULL:
            return json.dumps({"number": 1, "state": "open", "draft": True, "head": {"sha": FULL_SHA}})
        if line == f"{COMMITS}/status":
            reads.append(line)
            return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, sha_bodies([[]], [], "pending"), answer)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(reads), sorted(p.name for p in kept(work / ".tdd"))) == (2, 3, [])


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


def head_world(fake_processes, clock, reported):
    """A PR whose pull read reports head <reported["sha"]>, its checks pending, the clock at <clock["now"]>."""
    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        sha = reported["sha"]
        if line == PULL:
            return 0, json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True, "head": {"sha": sha}}), ""
        base = f"gh api repos/o/r/commits/{sha}"
        if line == f"{base}/status":
            return 0, json.dumps({"state": "pending", "sha": sha, "total_count": 0, "statuses": []}), ""
        if line == f"{base}/check-runs?page=1":
            return 0, json.dumps({"total_count": 1, "check_runs": [check_run("gates", sha, "in_progress")]}), ""
        if line.startswith(f"{base}/check-runs?page="):
            return 0, json.dumps({"total_count": 1, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    return fake_processes(answer)


def test_main_given_a_head_sha_the_pr_never_reports_writes_a_head_mark_and_exits_2_naming_both_shas_600_seconds_later_issue_3978(
        tmp_path, wait_ci, fake_processes, run_cli):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    clock = {"now": 1000}
    head_world(fake_processes, clock, {"sha": other})

    first = run_cli(wait_ci, [PR, "0", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    mark = (work / ".tdd" / f"ci-head-{FULL_SHA}").read_text()
    clock["now"] = 1600
    later = run_cli(wait_ci, [PR, "540", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (first[0], mark, later[0], FULL_SHA in later[2] and other in later[2]) == (3, "1000\n", 2, True)


def test_main_removes_the_head_mark_on_a_read_of_the_expected_head_and_a_later_mismatch_starts_a_new_one_issue_3978(
        tmp_path, wait_ci, fake_processes, run_cli):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-head-{FULL_SHA}"
    clock = {"now": 1000}
    reported = {"sha": other}
    head_world(fake_processes, clock, reported)
    argv = [PR, "0", "3600", FULL_SHA]

    observed = []
    for at, sha in ((1000, other), (1300, FULL_SHA), (1500, other), (2000, other)):
        clock["now"], reported["sha"] = at, sha
        code, _, _ = run_cli(wait_ci, argv, env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, mark.read_text() if mark.exists() else None))

    assert observed == [(3, "1000\n"), (3, None), (3, "1500\n"), (3, "1500\n")]


@pytest.mark.parametrize("value", ["-5", "5x", "soon"])
def test_main_exits_2_naming_ci_head_wait_before_any_read_when_it_is_not_a_non_negative_whole_number_issue_3978(
        tmp_path, wait_ci, fake_processes, run_cli, value):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    calls = head_world(fake_processes, {"now": 1000}, {"sha": "fedcba9876543210fedcba9876543210fedcba98"})

    code, out, err = run_cli(wait_ci, [PR, "0", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_HEAD_WAIT": value}, cwd=work)

    assert (code, out, "VERI_CI_HEAD_WAIT" in err, [c for c in calls if c.startswith("gh ")]) == (2, "", True, [])


@pytest.mark.parametrize("value", ["-5", "5x", "soon"])
def test_main_exits_2_naming_ci_ceiling_and_its_value_when_it_is_not_a_non_negative_whole_number_issue_5290(
        tmp_path, wait_ci, fake_processes, run_cli, value):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    calls = head_world(fake_processes, {"now": 1000}, {"sha": "fedcba9876543210fedcba9876543210fedcba98"})

    code, out, err = run_cli(wait_ci, [PR, "0", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": value}, cwd=work)

    assert (code, out, "VERI_CI_CEILING" in err and value in err and "Traceback" not in err,
            [c for c in calls if c.startswith("gh ")]) == (2, "", True, [])


def test_main_fresh_window_removes_one_shas_marks_reads_no_checks_and_exits_0(wait_ci, fake_processes, run_cli, tmp_path):
    other = "f" * 40
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    for kind in ("deadline", "queued", "none"):
        (tdd / f"ci-{kind}-{SHA}").write_text("1000\n")
        (tdd / f"ci-{kind}-{other}").write_text("1000\n")
    calls = fake_processes(lambda line, **_: (1, "", f"unexpected: {line}\n"))

    code, out, _ = run_cli(wait_ci, ["--fresh-window", SHA], cwd=tmp_path)

    assert (code, out, calls, sorted(p.name for p in kept(tdd))) == (
        0, "", [], sorted(f"ci-{k}-{other}" for k in ("deadline", "queued", "none")))


def test_main_fresh_window_removes_the_head_mark_of_its_sha_and_no_other_issue_3978(wait_ci, fake_processes, run_cli, tmp_path):
    other = "f" * 40
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    for sha in (SHA, other):
        (tdd / f"ci-head-{sha}").write_text("1000\n")
    fake_processes(lambda line, **_: (1, "", f"unexpected: {line}\n"))

    code, _, _ = run_cli(wait_ci, ["--fresh-window", SHA], cwd=tmp_path)

    assert (code, sorted(p.name for p in kept(tdd))) == (0, [f"ci-head-{other}"])


def test_main_fresh_window_with_some_marks_absent_exits_0_and_a_wrong_argument_count_removes_nothing(wait_ci, fake_processes, run_cli, tmp_path):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    fake_processes(lambda line, **_: (1, "", f"unexpected: {line}\n"))
    (tdd / f"ci-queued-{SHA}").write_text("1000\n")

    partial = run_cli(wait_ci, ["--fresh-window", SHA], cwd=tmp_path)
    left_after_partial = sorted(p.name for p in kept(tdd))
    for kind in ("deadline", "queued", "none"):
        (tdd / f"ci-{kind}-{SHA}").write_text("1000\n")
    extra = run_cli(wait_ci, ["--fresh-window", SHA, "extra"], cwd=tmp_path)

    assert (partial[0], "Traceback" in partial[2], left_after_partial, extra[0],
            sorted(p.name for p in kept(tdd))) == (
        0, False, [], 2, sorted(f"ci-{k}-{SHA}" for k in ("deadline", "queued", "none")))


def test_main_caps_a_rate_limit_sleep_at_the_time_left_until_the_slice_end_when_the_clock_has_advanced_issue_3758(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    observed = []
    # call starts at 1000 with a 540 s slice (ends 1540); the refusal lands at <refused_at>
    for case, (refused_at, reset, left) in enumerate(((1100, 1590, 440), (1600, 1650, 0))):
        work = tmp_path / f"work{case}"
        (work / ".tdd").mkdir(parents=True)
        clock, reads, slept = {"now": 1000}, [], []

        def limited_once(line, reads=reads, clock=clock, refused_at=refused_at):
            if line == f"{COMMITS}/status":
                reads.append(line)
                if len(reads) == 1:
                    clock["now"] = refused_at
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def clocked(inner, clock=clock):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, reset=reset, **__: reset)
        monkeypatch.setattr(veri.github.time, "sleep", slept.append)
        served(clocked, bodies, limited_once)
        code, _, _ = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, slept, left))

    assert observed == [(3, [440], 440), (3, [0], 0)]


def test_main_caps_the_rate_limit_sleep_of_the_pr_head_read_at_the_time_left_until_the_slice_end_and_exits_3_issue_3758(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, reads, slept = {"now": 1000}, [], []

    def limited_once(line):
        if line == PULL:
            reads.append(line)
            if len(reads) == 1:
                clock["now"] = 1100
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1590)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, limited_once)
    code, _, _ = run_cli(wait_ci, [PR, "540", "600"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, slept, len(reads)) == (3, [440], 1)


def test_main_reads_an_empty_ci_retry_backoff_and_an_empty_no_run_wait_as_their_defaults_not_as_refusals(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[]], [], "pending")
    bodies[PULL] = json.dumps(dict(json.loads(OPEN_PULL), mergeable=True))
    clock, later, slept, unread, readied = {"now": 0}, [599, 600, 601], [], [UNREACHABLE, UNREACHABLE], []

    def answer(line, **kwargs):
        if line == "date +%s":
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            slept.append(line.removeprefix("sleep "))
            if slept[-1] not in ("5", "10"):
                clock["now"] = later.pop(0)
            return 0, "", ""
        if line == "gh api repos/{owner}/{repo}/pulls/1 -q .node_id":
            readied.append(clock["now"])
            return 0, "", ""
        if line == f"{COMMITS}/status" and unread:
            return unread.pop()
        body = bodies.get(line, (1, "", f"unexpected: {line}\n"))
        return (0, body, "") if isinstance(body, str) else body

    fake_processes(answer)
    code, _, _ = run_cli(wait_ci, [PR, "601", "2000", FULL_SHA],
                         env={"VERI_POLL": "5", "VERI_CI_POLL": "300", "VERI_CI_CEILING": "2000", "VERI_CI_ON_PR": "1",
                              "VERI_CI_RETRY_BACKOFF": "", "VERI_CI_NO_RUN_WAIT": ""}, cwd=work)

    assert (code, slept, sorted(set(readied))) == (3, ["5", "10", "300", "2", "1"], [600])


def test_main_with_every_pr_read_timing_out_exits_2_naming_the_pr_once_its_deadline_has_passed_never_3_3983(
        tmp_path, wait_ci, fake_processes, run_cli):
    """Each `gh api` read of the pull never returns; the clock (`date +%s`) moves 1000 s per read, past the 120 s deadline."""
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    clock = []

    def answer(line, **kwargs):
        if line == "date +%s":
            clock.append(1000 * len(clock))
            return 0, f"{clock[-1]}\n", ""
        if line == PULL:
            return HANGS
        return 0, "", ""

    fake_processes(answer)
    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_GH_TIMEOUT": "5"}, cwd=work)

    timed_out = "gh api repos/o/r/pulls/1: no answer after 5s (VERI_GH_TIMEOUT)\n"
    assert (code, out, err) == (2, "", timed_out * 3 + UNREADABLE)


@pytest.mark.parametrize("config", ["workflow-on-pr", "ci-on-pr-0", "no-pull-request-workflow"])
def test_4018_the_rerun_filter_drops_only_the_re_run_runs_own_old_checks_and_a_list_it_empties_reads_pending(
        tmp_path, wait_ci, fake_processes, run_cli, config):
    import time
    rerun_at = 1763300000
    def stamp(offset):
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(rerun_at + offset))

    def run(name, run_id, conclusion, offset, status="completed"):
        return dict(check_run(name, FULL_SHA, status, conclusion), completed_at=stamp(offset) if conclusion else None,
                    details_url="https://github.com/o/r/actions/runs/%s/job/1" % run_id)

    env = {"VERI_POLL": "0", **({"VERI_CI_ON_PR": "0"} if config == "ci-on-pr-0" else
                                {"VERI_CI_ON_PR": "1"} if config == "workflow-on-pr" else {})}

    def waited(name, page, journal_ahead=0):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / "events.jsonl").write_text(json.dumps(
            {"ts": rerun_at + journal_ahead, "awake": 0, "issue": "4018", "event": "ci-rerun", "head": FULL_SHA,
             "run": "9", "files": "t"}) + "\n")
        bodies = sha_bodies([page], (), "pending")
        bodies[f"gh api repos/o/r/contents/.github/workflows?ref={FULL_SHA}"] = (1, "", "HTTP 404: Not Found\n")
        served(fake_processes, bodies)
        return run_cli(wait_ci, [PR, "60", "60", FULL_SHA], env=env, cwd=work)[0]

    observed = {
        "another workflow's red is read beside a green re-run": waited(
            "two-workflows", [run("gates", "9", "failure", -600), run("gates", "9", "success", 300),
                              run("lint", "8", "failure", -600)]),
        "the re-run's checks not listed yet": waited("not-listed", [run("gates", "9", "failure", -600)]),
        "the journal 30 s ahead of GitHub, the re-run green 20 s in": waited(
            "skew", [run("gates", "9", "failure", -600), run("gates", "9", "success", 20)], journal_ahead=30),
    }

    assert observed == {
        "another workflow's red is read beside a green re-run": 1,
        "the re-run's checks not listed yet": 3,
        "the journal 30 s ahead of GitHub, the re-run green 20 s in": 3,
    }


def test_4018_while_no_check_of_the_re_run_s_run_is_left_after_the_filter_the_head_reads_pending_whatever_others_say(
        tmp_path, wait_ci, fake_processes, run_cli):
    import time
    rerun_at = 1763300000
    def stamp(offset):
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(rerun_at + offset))

    def run(name, run_id, conclusion, offset):
        return dict(check_run(name, FULL_SHA, "completed", conclusion), completed_at=stamp(offset),
                    details_url="https://github.com/o/r/actions/runs/%s/job/1" % run_id)

    def waited(name, page, journal_ahead=0):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / "events.jsonl").write_text(json.dumps(
            {"ts": rerun_at + journal_ahead, "awake": 0, "issue": "4018", "event": "ci-rerun", "head": FULL_SHA,
             "run": "9", "files": "t"}) + "\n")
        served(fake_processes, sha_bodies([page], (), "pending"))
        return run_cli(wait_ci, [PR, "60", "60", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)[0]

    old_red, other_green, other_red = run("g", "9", "failure", -600), run("lint", "8", "success", -600), \
        run("lint", "8", "failure", -600)
    observed = {
        "old red beside another workflow's green": waited("probe", [old_red, other_green]),
        "skew 30 s, the re-run red at +20 s, another green": waited(
            "skew", [old_red, run("g", "9", "failure", 20), other_green], journal_ahead=30),
        "the re-run's new red listed": waited("new-red", [old_red, run("g", "9", "failure", 300), other_green]),
        "the re-run's new green listed beside another green": waited(
            "new-green", [old_red, run("g", "9", "success", 300), other_green]),
        "another red, re-run not listed": waited("other-red-unlisted", [old_red, other_red]),
        "another red, re-run green": waited("other-red-new-green", [old_red, run("g", "9", "success", 300), other_red]),
        "another red, skew": waited("other-red-skew", [old_red, run("g", "9", "success", 20), other_red],
                                    journal_ahead=30),
    }

    assert observed == {
        "old red beside another workflow's green": 3,
        "skew 30 s, the re-run red at +20 s, another green": 3,
        "the re-run's new red listed": 1,
        "the re-run's new green listed beside another green": 0,
        "another red, re-run not listed": 1,
        "another red, re-run green": 1,
        "another red, skew": 1,
    }


def test_4018_after_a_ci_rerun_event_for_the_head_a_check_run_completed_before_it_is_never_the_answer(
        tmp_path, wait_ci, fake_processes, run_cli):
    import time
    rerun_at = 1763300000
    def stamp(offset):
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(rerun_at + offset))

    def run(name, conclusion, offset, status="completed"):
        return dict(check_run(name, FULL_SHA, status, conclusion), completed_at=stamp(offset) if conclusion else None,
                    details_url="https://github.com/o/r/actions/runs/9/job/1")

    def waited(name, page, rerun=True):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        if rerun:
            (work / ".tdd" / "events.jsonl").write_text(json.dumps(
                {"ts": rerun_at, "awake": 0, "issue": "4018", "event": "ci-rerun", "head": FULL_SHA, "run": "9",
                 "files": "t"}) + "\n")
        served(fake_processes, sha_bodies([page], (), "pending"))
        return run_cli(wait_ci, [PR, "60", "60", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)[0]

    observed = {
        "old failure only": waited("old-red", [run("gates", "failure", -600)]),
        "old success only": waited("old-green", [run("gates", "success", -600)]),
        "old failure beside the re-run in progress": waited(
            "old-red-new-running", [run("gates", "failure", -600), run("gates", None, 0, "in_progress")]),
        "old failure beside a green re-run": waited(
            "old-red-new-green", [run("gates", "failure", -600), run("gates", "success", 300)]),
        "a red re-run": waited("new-red", [run("gates", "failure", 300)]),
        "no re-run event": waited("no-event", [run("gates", "failure", -600)], rerun=False),
    }

    assert observed == {
        "old failure only": 3,
        "old success only": 3,
        "old failure beside the re-run in progress": 3,
        "old failure beside a green re-run": 0,
        "a red re-run": 1,
        "no re-run event": 1,
    }


@pytest.mark.parametrize("conclusions, code", [(["success"], 0), (["failure"], 1), ([None], 3)],
                         ids=["green", "red", "pending past the slice"])
def test_4230_wait_ci_runs_as_stage_ci_wait_of_the_runs_issue_ending_with_its_exit_code(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path, events, conclusions, code):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "12")

    returned = one_poll(fake_processes, capsys, wait_ci, {"mergeable": True, "head": {"sha": SHA}}, conclusions, [])[0]

    stages = [(r["event"], r["stage"], r.get("status"), r["issue"]) for r in events.records(tmp_path) if "stage" in r]
    assert (returned, stages) == (code, [("stage-start", "ci-wait", None, "12"),
                                         ("stage-end", "ci-wait", str(code), "12")])


def test_4866_wait_ci_run_from_a_main_working_tree_writes_its_ci_wait_stage_to_the_journal_only(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    os.mkdir(tmp_path / ".git")
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "12")

    returned, _, err, _ = one_poll(fake_processes, capsys, wait_ci, {"mergeable": True, "head": {"sha": SHA}},
                                   ["success"], [])

    journal = tmp_path / "runs" / "acme-widgets" / "12.jsonl"
    stages = [(r["event"], r["stage"]) for r in map(json.loads, journal.read_text().splitlines())]
    assert (returned, (tmp_path / ".tdd" / "events.jsonl").exists(), stages, "cannot write" in err) == (
        0, False, [("stage-start", "ci-wait"), ("stage-end", "ci-wait")], False), err


def test_4230_wait_ci_fresh_window_is_no_wait_and_marks_no_stage(monkeypatch, wait_ci, fake_processes, tmp_path, events):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)

    returned = wait_ci.main(["--fresh-window", SHA])

    assert (returned, [r for r in events.records(tmp_path) if "stage" in r]) == (0, [])


@pytest.mark.parametrize("argv", [[PR, "x"], [PR, "60", "-1"], [PR, "60", "120", "nothex"]],
                         ids=["bad slice", "bad total", "bad head sha"])
def test_4230_wait_ci_refusing_its_arguments_exits_2_and_marks_no_stage(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path, events, argv):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes(lambda line, **_: (0, "", ""))

    returned = wait_ci.main(argv)

    assert (returned, [r for r in events.records(tmp_path) if "stage" in r]) == (2, [])


def test_main_exits_0_on_a_no_checks_pr_whose_push_only_workflow_sits_beside_a_gitkeep_and_a_readme_issue_4570(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    contents = {"ci.yml": "on: push\n", ".gitkeep": "", "README.md": "# workflows\n"}

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        name = line.split("?")[0].rsplit("/", 1)[-1]
        if name in contents:
            return json.dumps({"name": name, "type": "file", "encoding": "base64",
                               "content": base64.b64encode(contents[name].encode()).decode()})
        return json.dumps([{"name": n, "type": "file", "path": ".github/workflows/" + n} for n in contents])

    served(fake_processes, bodies, workflows)
    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "no check will come" in err) == (0, "", True)


def ready_pr_checks(fake_processes, tmp_path, runs, draft=False):
    """Fakes the clock, 30 s on per read, and gh for a ready (a draft, given <draft>), mergeable PR whose
    head's check-run page answers runs["now"] (called with the clock's second when it is a function) and whose one
    workflow, ci.yml, triggers on pull_request; puts the clock at runs["clock"] and answers the working directory to
    call wait-ci.sh in."""
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    pull = json.dumps({"number": 1, "state": "open", "draft": draft, "mergeable": True,
                       "head": {"sha": FULL_SHA}})
    clock = {"now": 1000}
    runs["clock"] = clock

    def answer(line, **_):
        if line == "date +%s":
            clock["now"] += 30
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            return 0, pull, ""
        if line == f"{COMMITS}/status":
            return 0, json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}), ""
        if line == f"{COMMITS}/check-runs?page=1":
            now = runs["now"](clock["now"]) if callable(runs["now"]) else runs["now"]
            return 0, json.dumps({"total_count": len(now), "check_runs": now}), ""
        if line.startswith(f"{COMMITS}/check-runs?page="):
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        if ".github/workflows/ci.yml" in line:
            return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                  "content": base64.b64encode(b"on: pull_request\n").decode()}), ""
        if ".github/workflows" in line:
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    return work


def call_until_settled(run_cli, wait_ci, work):
    """Calls `wait-ci.sh <PR> 540 "" <FULL_SHA>` in <work> again on each exit 3, at most 20 times, as
    pr-ready-wait.sh does; answers the last exit code, the number of calls and the last stderr."""
    code, calls, err = 3, 0, ""
    while code == 3 and calls < 20:
        calls += 1
        code, _, err = run_cli(wait_ci, [PR, "540", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    return code, calls, err


def test_4992_a_ready_prs_head_whose_only_check_run_skipped_is_re_readied_and_exits_0_once_a_green_run_answers(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        runs["now"] = [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_ready_prs_head_whose_checks_stay_skipped_is_re_readied_no_more_than_the_bound_across_calls(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    re_readied = []

    monkeypatch.setattr(veri.github, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]})
    code, calls, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, calls > 1, "still pending past the deadline" in err, len(re_readied)) == (2, True, True, 2)


def test_4992_a_ready_prs_head_with_no_run_for_the_no_run_wait_is_re_readied_and_exits_0_once_a_green_run_answers(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        runs["now"] = [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_ready_prs_head_still_without_a_run_after_the_bounded_re_readies_exits_2_naming_no_ci_run_for_it(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    re_readied = []

    monkeypatch.setattr(veri.github, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, {"now": []})
    code, _, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, f"no CI run for {FULL_SHA}" in err, len(re_readied)) == (2, True, 2)


def test_4992_a_draft_prs_head_with_no_run_for_the_no_run_wait_inside_its_recorded_deadline_is_never_re_readied(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    re_readied = []

    monkeypatch.setattr(veri.github, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, {"now": []}, draft=True)
    ci_marks.record(str(work), "deadline", FULL_SHA, 100000)
    code, _, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, f"no CI run for {FULL_SHA}" in err, re_readied) == (2, True, [])


def test_4992_a_draft_prs_head_whose_checks_stay_skipped_inside_its_recorded_deadline_is_never_re_readied(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    re_readied = []

    monkeypatch.setattr(veri.github, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]},
                           draft=True)
    ci_marks.record(str(work), "deadline", FULL_SHA, 100000)
    code, calls, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, calls, re_readied) == (3, 20, [])


def test_4992_a_skipped_check_whose_readying_run_appears_on_the_next_read_is_never_re_readied_and_exits_0_on_that_run(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    skipped = check_run("gates", FULL_SHA, "completed", "skipped")

    def checks(now):
        if now < 1085:
            return [skipped]
        if now < 1300:
            return [skipped, check_run("gates", FULL_SHA, "in_progress", None)]
        return [skipped, check_run("gates", FULL_SHA, "completed", "success")]

    re_readied = []

    monkeypatch.setattr(veri.github, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": checks})
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, re_readied) == (0, [])


def test_4992_a_re_readied_head_whose_new_run_finishes_past_the_first_deadline_exits_0_under_the_default_no_run_wait(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: ([check_run("gates", FULL_SHA, "in_progress", None)] if now < at + 400
                                   else [check_run("gates", FULL_SHA, "completed", "success")])

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.delenv("VERI_CI_NO_RUN_WAIT", raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied), "past the deadline" in err) == (0, 1, False)


def test_4992_a_re_readied_head_gets_a_fresh_no_run_wait_so_a_run_starting_inside_it_is_not_re_readied_again(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: [] if now < at + 120 else [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "300")
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_re_readied_head_polls_its_new_run_past_the_deadline_the_call_had_read_and_exits_0_on_it(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: ([check_run("gates", FULL_SHA, "in_progress", None)] if now < at + 90
                                   else [check_run("gates", FULL_SHA, "completed", "success")])

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, err = run_cli(wait_ci, [PR, "540", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(re_readied), "past the deadline" in err) == (0, 1, False)


def test_4992_a_re_readied_head_still_skipped_only_on_its_next_read_restarts_the_grace_and_is_not_re_readied_again(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    skipped = check_run("gates", FULL_SHA, "completed", "skipped")
    runs = {"now": [skipped]}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: [skipped] if now < at + 45 else [skipped, check_run("gates", FULL_SHA,
                                                                                         "completed", "success")]

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_head_read_skipped_then_pending_then_skipped_again_restarts_the_grace_and_is_never_re_readied(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    skipped = check_run("gates", FULL_SHA, "completed", "skipped")

    def checks(now):
        if now < 1045:
            return [skipped]
        if now < 1200:
            return [skipped, check_run("gates", FULL_SHA, "in_progress", None)]
        if now < 1245:
            return [skipped]
        return [skipped, check_run("gates", FULL_SHA, "completed", "success")]

    re_readied = []

    monkeypatch.setattr(veri.github, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": checks})
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, re_readied) == (0, [])


def test_4992_a_no_run_re_ready_in_a_call_that_read_an_earlier_deadline_polls_its_new_run_past_that_deadline(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: ([check_run("gates", FULL_SHA, "in_progress", None)] if now < at + 300
                                   else [check_run("gates", FULL_SHA, "completed", "success")])

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    ci_marks.record(str(work), "deadline", FULL_SHA, 1200)
    code, _, err = run_cli(wait_ci, [PR, "540", "540", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(re_readied), "past the deadline" in err) == (0, 1, False)


def test_4992_a_head_still_skipped_only_exactly_the_skipped_grace_after_its_first_sighting_is_re_readied_on_that_read(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    runs = {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]}
    sighted, re_readied_at = [], []
    record = ci_marks.record

    def recording(run, kind, key, value):
        if kind == "skipped":
            sighted.append(value)
        return record(run, kind, key, value)

    def gh_pr_reready(*args, **kwargs):
        re_readied_at.append(runs["clock"]["now"])
        runs["now"] = [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    monkeypatch.setattr(ci_marks, "record", recording)
    code, _, _ = run_cli(wait_ci, [PR, "540", "540", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, [at - sighted[0] for at in re_readied_at]) == (0, [wait_ci.SKIPPED_GRACE])


def test_ci_bound_in_a_tree_with_no_pull_request_workflow_lists_no_runs_and_bounds_the_wait_at_the_cap_issue_5289(
        monkeypatch, capsys, tmp_path, ci_wait_bound, fake_processes):
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "release.yml").write_text("name: Release\non: [push]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    bound = ci_wait_bound.ci_bound("o/r")

    assert ([c for c in calls if c.startswith("gh run list")], bound, "bounding the wait at 540 s" in capsys.readouterr().err) \
        == ([], "540", True)


def test_ci_bound_lists_the_runs_of_the_workflow_triggered_on_pull_request_not_one_named_ci_issue_5289(
        monkeypatch, tmp_path, ci_wait_bound, fake_processes):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    (workflows / "release.yml").write_text("name: Release\non: [push]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    ci_wait_bound.ci_bound("o/r")

    listed = [c.split(" ")[c.split(" ").index("--workflow") + 1] for c in calls if c.startswith("gh run list")]
    assert set(listed) == {"Checks"}


def test_main_with_the_total_omitted_exits_2_when_gh_run_list_cannot_find_the_workflow_issue_5289(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")

    def run_list(line):
        if line.startswith("gh run list "):
            return 1, "", "could not find any workflows named Checks\n"

    served(fake_processes, bodies, run_list)
    code, _, _ = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert code == 2


def listed_workflows(calls):
    return [re.search(r"--workflow (.+?) --(?:status|event)", c).group(1) for c in calls if c.startswith("gh run list")]


@pytest.mark.parametrize("declared, listed", [
    ('name: "My CI"', "My CI"),
    ("name: 'My CI'", "My CI"),
    ("name: My CI", "My CI"),
    ("", "checks.yml"),
])
def test_ci_bound_names_the_pull_request_workflow_without_quotes_or_by_its_file_when_it_has_no_name_issue_5289(
        monkeypatch, tmp_path, ci_wait_bound, fake_processes, declared, listed):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("%s\non: [pull_request]\njobs: {}\n" % declared)
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    ci_wait_bound.ci_bound("o/r")

    assert set(listed_workflows(calls)) == {listed}


def test_ci_bound_ignores_a_file_that_is_not_a_workflow_issue_5289(monkeypatch, tmp_path, ci_wait_bound, fake_processes):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "a-notes.txt").write_text("name: Notes\non: [pull_request]\n")
    (workflows / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    ci_wait_bound.ci_bound("o/r")

    assert set(listed_workflows(calls)) == {"Checks"}


def test_main_with_the_total_omitted_exits_2_naming_both_when_two_workflows_trigger_on_pull_request_issue_5289(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "lint.yml").write_text("name: Lint\non: [pull_request]\njobs: {}\n")
    (work / ".github" / "workflows" / "test.yml").write_text("name: Test\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    lines = []
    served(fake_processes, bodies, lambda line: lines.append(line))

    code, _, err = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, "lint.yml" in err and "test.yml" in err, [c for c in lines if c.startswith("gh run list")]) \
        == (2, True, [])


def test_main_with_the_total_omitted_starts_its_stderr_with_the_workflow_lookup_refusal_when_it_cannot_find_the_workflow_issue_5351(
        tmp_path, wait_ci, fake_processes, run_cli):
    from veri import ci_on_pr
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "lint.yml").write_text("name: Lint\non: [pull_request]\njobs: {}\n")
    (work / ".github" / "workflows" / "test.yml").write_text("name: Test\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    served(fake_processes, bodies, lambda line: None)

    code, _, err = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, err.startswith("wait-ci.sh: " + ci_on_pr.WORKFLOW_LOOKUP_REFUSAL)) == (2, True), err


def test_main_with_the_total_omitted_exits_2_when_a_workflow_on_pull_request_has_no_name_and_gh_cannot_find_it_issue_5289(
        tmp_path, wait_ci, fake_processes, run_cli):
    from veri import ci_on_pr
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "checks.yml").write_text("on: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")

    lines = []

    def run_list(line):
        lines.append(line)
        if line.startswith("gh run list "):
            return 1, "", "could not find any workflows named checks.yml\n"

    served(fake_processes, bodies, run_list)
    code, _, err = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, err.startswith("wait-ci.sh: " + ci_on_pr.WORKFLOW_LOOKUP_REFUSAL), listed_workflows(lines)) \
        == (2, True, ["checks.yml"])


def test_pull_request_workflow_name_finds_the_one_real_pull_request_workflow_when_another_mentions_it_only_in_an_on_block_comment_issue_5351(
        tmp_path, monkeypatch, ci_wait_bound):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "a.yml").write_text("name: A\non:\n  pull_request:\njobs: {}\n")
    (workflows / "b.yml").write_text(
        "name: B\non:\n  # A pull_request run presents a subject\n  workflow_run:\n    workflows: [A]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)

    assert ci_wait_bound.pull_request_workflow_name() == "A"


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


def test_sha_state_answers_red_naming_every_non_passing_check_when_a_cancelled_check_sits_beside_a_failed_one_issue_6121(
        monkeypatch, ci_checks, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    runs = [{"name": name, "status": "completed", "conclusion": conclusion}
            for name, conclusion in (("unit", "success"), ("e2e", "cancelled"), ("build", "failure"))]
    bodies = {PAGE_1: json.dumps({"check_runs": runs}), PAGE_2: json.dumps({"check_runs": []}),
              STATUS: json.dumps({"statuses": []})}
    fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    assert ci_checks.sha_state("o/r", SHA) == ("red", "e2e,build", False)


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


def test_main_starts_its_retry_backoff_at_ver_poll_not_ver_ci_poll_issue_6302(
        tmp_path, wait_ci, fake_processes, run_cli):
    code, sleeps, reads = backoff_run(wait_ci, fake_processes, run_cli, tmp_path / "work",
                                      {"VERI_CI_POLL": "7", "VERI_POLL": "3"}, fails={1, 2})

    assert (code, sleeps, reads) == (0, [3.0, 6.0], 3)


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

"""In-process cases for veri/wait_ci.py: its slice, total and deadline arguments and the deadline it records."""
import importlib
import json
import sys

import pytest
from wait_ci_support import (
    FULL_SHA,
    PAGE_1,
    PAGE_2,
    PR,
    PULL,
    SHA,
    STATUS,
    USAGE,
    check_run,
    early_read,
    kept,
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

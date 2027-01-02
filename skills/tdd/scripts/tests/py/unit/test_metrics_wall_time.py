"""In-process cases for veri/metrics.py: the walls and the issue's wall time."""
import importlib
import json
import re

import pytest
from metrics_support import (
    cells,
    conductor,
    no_records_on_origin,  # noqa: F401
    render,
    table,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_main_reads_walls_off_the_awake_clock_and_falls_back_to_the_wall_clock_saying_so(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def run(ts_awake, attempts=(), done=True):
        (start, start_awake), *rest = ts_awake
        events = conductor("s", start, "step-start")
        if start_awake is not None:
            events[0]["awake"] = start_awake
        for (ts, awake, phase_event, fields) in attempts:
            event = {"ts": ts, "issue": "108", "actor": "developer", "phase": "red", "step": "s",
                     "event": phase_event, **fields}
            if awake is not None:
                event["awake"] = awake
            events.append(event)
        for (ts, awake), kind in zip(rest, ["step-done", "done"] if done else ["step-done"], strict=False):
            extra = {"pr": "https://github.com/ztrange/veri/pull/998"} if kind == "done" else {}
            events += conductor("s", ts, kind, **extra)
            if awake is not None:
                events[-1]["awake"] = awake
        return events

    def line(out, prefix):
        found = [line for line in out.split("\n") if line.startswith(prefix)]
        return found[0][len(prefix):].split(" s", 1)[0] if found else None

    def walls(out):
        return (line(out, "Wall time for the issue: "),
                cells(out, "#### By step", ["wall s"]).get("s", [None])[0],
                {row["phase"]: row["wall s"] for row in table(out, "#### By phase")})

    def wall_clock(out):
        return "Every figure in this report is wall-clock" in out

    not_running = "Seconds the machine was not running inside that span: "

    slept = report("slept", run([(80000, 5000), (80100, 5100), (90217, 5217)]))
    assert line(slept, "Wall time for the issue: ") == "217"
    assert line(slept, not_running) == "10000"

    level = report("level", run([(70000, 4000), (70100, 4100), (70217, 4217)]))
    assert line(level, not_running) == "0"

    ahead = report("ahead", run([(70000, 4000), (70100, 4100), (70217, 4218)]))
    assert line(ahead, not_running) == "0"
    assert line(ahead, "Wall time for the issue: ") == "217"

    step_slept = report("step_slept", run([(60000, 3000), (70100, 3100), (70150, 3150)], attempts=[
        (60010, 3010, "launch", {"attempt": "1", "name": "develop-red"}),
        (70050, 3050, "exit", {"attempt": "1", "status": "0", "secs": "40"})]))
    assert walls(step_slept)[1] == "100"
    assert not wall_clock(step_slept)

    phase_slept = report("phase_slept", run([(50000, 2000), (60100, 2100), (60150, 2150)], attempts=[
        (50010, 2010, "launch", {"attempt": "1", "name": "develop-red"}),
        (60050, 2050, "exit", {"attempt": "1", "status": "0", "secs": "10040"})]))
    assert walls(phase_slept)[2] == {"red": "40"}

    unclocked = report("unclocked", run([(40000, None), (40100, None), (40150, None)], attempts=[
        (40010, None, "launch", {"attempt": "1", "name": "develop-red"}),
        (40050, None, "exit", {"attempt": "1", "status": "0", "secs": "40"})]))
    assert walls(unclocked) == ("150", "100", {"red": "40"})
    assert wall_clock(unclocked)

    mixed = report("mixed", run([(30000, None), (40100, 1100), (40150, 1150)], attempts=[
        (30010, None, "launch", {"attempt": "1", "name": "develop-red"}),
        (30040, None, "exit", {"attempt": "1", "status": "2", "cause": "no heartbeat for 300s (window 120s)", "secs": "30"}),
        (30050, 1050, "launch", {"attempt": "2", "name": "develop-red"}),
        (40090, 1090, "exit", {"attempt": "2", "status": "0", "secs": "10040"})]))
    assert walls(mixed) == ("10150", "10100", {"red": "10070"})
    assert wall_clock(mixed)

    empty = report("empty", [])
    assert wall_clock(empty)


def test_issue_2322_a_step_added_record_with_no_ts_and_no_awake_among_timed_records_still_reports_the_awake_clock(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [
        {"ts": 80000, "awake": 5000, "issue": "108", "event": "step-start", "step": "s"},
        {"event": "step-added", "actor": "add-ledger-step", "step": "x"},
        {"ts": 80100, "awake": 5100, "issue": "108", "event": "step-done", "step": "s"},
        {"ts": 90217, "awake": 5217, "issue": "108", "event": "done", "pr": "https://github.com/ztrange/veri/pull/998"}])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Seconds the machine was not running inside that span: 10000 s" in out
    assert "Every figure in this report is wall-clock" not in out


def test_6232_the_report_wall_time_is_the_done_marks_wall_seconds_summed_over_the_launches(tmp_path, monkeypatch, capsys,
                                                                                           metrics):
    event = importlib.import_module("veri.event")
    (tmp_path / ".git").mkdir()
    write_log(tmp_path, [{"ts": ts, "awake": ts, "event": name} for ts, name in (
        (1000, "conductor-start"), (1600, "step"),
        (5000, "conductor-start"), (5500, "bail"), (6000, "comment"),
        (20000, "conductor-start"), (20010, "resume"))])
    monkeypatch.setattr(event, "awake_reading", lambda: b"20100")
    event.append_at(event.RunPlace(str(tmp_path), {"issue": "108"}), "done", ["pr=https://x/pull/1"], ts=20100)
    done = json.loads((tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    monkeypatch.chdir(tmp_path)

    stated = re.findall(r"^Wall time for the issue: (\d+) s", render(metrics, capsys), re.MULTILINE)

    assert (done["wall_seconds"], stated) == ("1200", ["1200"])


def test_6232_the_report_seconds_the_machine_was_not_running_count_only_time_inside_launches(tmp_path, monkeypatch,
                                                                                             capsys, metrics):
    write_log(tmp_path, [{"ts": ts, "awake": awake, "issue": "108", "event": name} for ts, awake, name in (
        (1000, 1000, "conductor-start"), (1600, 1500, "step"),
        (5200, 1500, "conductor-start"), (5300, 1600, "done"))])
    monkeypatch.chdir(tmp_path)

    stated = re.findall(r"^Seconds the machine was not running inside that span: (\d+) s", render(metrics, capsys),
                        re.MULTILINE)

    assert stated == ["100"]


def test_6232_the_report_wall_time_sentence_says_it_sums_the_launches_without_the_time_between_them(tmp_path, monkeypatch,
                                                                                                   capsys, metrics):
    write_log(tmp_path, [{"ts": ts, "awake": ts, "issue": "108", "event": name}
                         for ts, name in ((1000, "conductor-start"), (1100, "done"))])
    monkeypatch.chdir(tmp_path)

    stated = [line for line in render(metrics, capsys).split("\n") if line.startswith("Wall time for the issue: ")]

    assert stated == ["Wall time for the issue: 100 s, summed over the run's launches, without the time between them."]


def test_6232_a_line_with_no_awake_reading_after_done_leaves_the_report_stating_the_done_marks_wall_seconds(
        tmp_path, monkeypatch, capsys, metrics):
    event = importlib.import_module("veri.event")
    (tmp_path / ".git").mkdir()
    write_log(tmp_path, [{"ts": 1000, "awake": 1000, "event": "conductor-start"}])
    monkeypatch.setattr(event, "awake_reading", lambda: b"3000")
    event.append_at(event.RunPlace(str(tmp_path), {"issue": "108"}), "done", ["pr=https://x/pull/1"], ts=5000)
    journal = tmp_path / ".tdd" / "events.jsonl"
    done = json.loads(journal.read_text().splitlines()[-1])
    with journal.open("a") as lines:
        lines.write(json.dumps({"ts": 5010, "issue": "108", "event": "comment"}) + "\n")
    monkeypatch.chdir(tmp_path)

    stated = re.findall(r"^Wall time for the issue: (\d+) s", render(metrics, capsys), re.MULTILINE)

    assert (done["wall_seconds"], stated) == ("2000", ["2000"])


def test_6429_the_issue_wall_counts_a_skill_repin_directly_before_a_conductor_start_with_the_launch_that_follows(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"issue": "108", "event": event, "ts": ts, "awake": awake} for event, ts, awake in (
        ("conductor-start", 1000, 50000), ("test-run", 1900, 50900), ("skill-repin", 2200, 260),
        ("conductor-start", 2204, 264), ("done", 2304, 364))])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Wall time for the issue: 1004 s," in out

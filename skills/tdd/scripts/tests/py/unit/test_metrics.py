"""In-process cases for veri/metrics.py, the module metrics.sh is a shim over."""
import importlib
import json
import re

import pytest
from metrics_support import (
    ONE_STEP,
    cells,
    conductor,
    cost,
    leaf,
    no_records_on_origin,  # noqa: F401
    render,
    table,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_main_refuses_a_missing_or_empty_issue_number_with_its_usage_before_reading_any_tdd_file(tmp_path, monkeypatch, capsys, metrics):
    (tmp_path / ".tdd" / "events.jsonl").mkdir(parents=True)
    (tmp_path / ".tdd" / "issue-.md").mkdir()
    monkeypatch.chdir(tmp_path)

    seen = []
    for argv in ([], [""]):
        code = metrics.main(argv)
        out, err = capsys.readouterr()
        seen.append((code, out, err))

    assert seen == [(2, "", "usage: metrics.sh <issue-number> [--json]\n")] * 2


CUT = {"event": "metrics-cut", "issue": "108", "pr": "https://github.com/o/r/pull/7", "ts": 400, "wall_seconds": "300"}


@pytest.mark.parametrize("after, outcome, wall", [  # the JSON figures read the done mark alone, as before #4332
    ([], "Outcome: the run landed — its draft PR is https://github.com/o/r/pull/7.", "300"),
    ([{"event": "step-added", "issue": "108", "ts": 500}], "Outcome: none yet — the run is still going.", "unknown"),
    ([{"event": "resume", "issue": "108", "ts": 500}], "Outcome: none yet — the run is still going.", "unknown"),
    ([{"event": "done", "issue": "108", "pr": "https://github.com/o/r/pull/8", "ts": 900, "wall_seconds": "800"}],
     "Outcome: the run landed — its draft PR is https://github.com/o/r/pull/8.", "800")],
    ids=["the cut stands", "a step-added after it", "a resume after it", "the done mark after it"])
def test_4332_a_standing_metrics_cut_ends_the_report_in_place_of_done_and_a_later_mark_overrides_it(
        tmp_path, monkeypatch, capsys, metrics, after, outcome, wall):
    import conftest
    write_log(tmp_path, ONE_STEP + [CUT] + after)
    conftest.live_conductor(monkeypatch, tmp_path / ".tdd", "108")
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)
    figures = json.loads(render(metrics, capsys, ("108", "--json")))

    assert outcome + "\n" in out
    assert "Wall time for the issue: %s s," % wall in out
    assert (figures["run"]["outcome"], figures["run"]["wall_seconds"]) == (
        ("landed", 800) if after and after[0]["event"] == "done" else ("running", None))


@pytest.mark.parametrize("later", ["done", "bail", "stop", "preflight-refused"])
def test_4332_a_metrics_cut_an_ending_mark_follows_no_longer_stands(metrics, later):
    marks = [dict(ONE_STEP[0]), dict(CUT), {"event": later, "issue": "108", "ts": 900}]

    assert metrics.cut_as_done(marks) == (marks, None)


@pytest.mark.parametrize("log, raised", [
    (None, FileNotFoundError),
    ("not json\n", ValueError),
    ("[1, 2]\n", ValueError),
])
def test_a_missing_or_malformed_log_raises_before_anything_is_printed(tmp_path, monkeypatch, capsys, metrics, log, raised):
    (tmp_path / ".tdd").mkdir()
    if log is not None:
        write_log(tmp_path, ONE_STEP, raw=log)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(raised):
        metrics.main(["108"])

    assert capsys.readouterr().out == ""


def test_a_non_numeric_secs_raises_while_the_log_is_read_before_the_first_line(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "exit", "step": "1", "phase": "red", "attempt": "1",
                                     "status": "0", "secs": "abc"}])
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError):
        metrics.main(["108"])

    assert capsys.readouterr().out == ""


def test_an_exception_after_the_first_line_leaves_the_lines_before_it_on_stdout(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "usage", "step": "1", "phase": "red", "attempt": "1",
                                     "actor": "developer", "model": 5}])
    monkeypatch.chdir(tmp_path)

    with pytest.raises(AttributeError):
        metrics.main(["108"])

    out = capsys.readouterr().out
    assert out.startswith("### 📊 Metrics — issue 108\n")
    assert "Steps done: 1 of unknown planned.\n" in out
    assert "Models requested" not in out


def test_an_exit_whose_status_is_the_integer_2_is_not_counted_as_a_kill(tmp_path, monkeypatch, capsys, metrics):
    attempt = {"step": "1", "phase": "red", "attempt": "1", "secs": "0"}
    write_log(tmp_path, ONE_STEP + [dict(attempt, event="launch"), dict(attempt, event="exit", status=2),
                                    dict(attempt, event="launch", phase="green"),
                                    dict(attempt, event="exit", phase="green", status="2")])
    monkeypatch.chdir(tmp_path)

    phases = {row["phase"]: row["kills"] for row in table(render(metrics, capsys), "#### By phase")}

    assert phases == {"red": "0", "green": "1"}


def test_test_runs_without_seconds_are_skipped_and_a_run_without_a_tier_lands_in_unknown_padded(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "test-run", "tier": "fast", "seconds": 3},
                                    {"event": "test-run", "tier": "fast", "seconds": ""},
                                    {"event": "test-run", "tier": "fast"},
                                    {"event": "test-run", "tier": "fast", "seconds": 4},
                                    {"event": "test-run", "seconds": 7}])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert ("#### Test-command seconds, by tier\n\n"
            "| tier | run 1 s | run 2 s |\n"
            "| --- | ---: | ---: |\n"
            "| fast | 3 | 4 |\n"
            "| unknown | 7 |  |\n") in out


def test_two_main_calls_in_one_process_render_independent_reports(tmp_path, monkeypatch, capsys, metrics):
    one, many = tmp_path / "one", tmp_path / "many"
    attempt = {"step": "1", "phase": "red", "attempt": "1", "secs": "5"}
    for root, launches in ((one, 1), (many, 3)):
        root.mkdir()
        write_log(root, ONE_STEP + [dict(attempt, event="launch"), dict(attempt, event="exit", status="0")] * launches
                  + [{"event": "done", "pr": "p"}])

    monkeypatch.chdir(one)
    first = render(metrics, capsys)
    monkeypatch.chdir(many)
    render(metrics, capsys)
    monkeypatch.chdir(one)
    again = render(metrics, capsys)

    assert again == first
    assert [row["attempts"] for row in table(first, "#### By phase")] == ["1"]


def test_main_reports_counts_budgets_times_costs_rework_and_waste_per_phase_and_step(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    COUNTS = ["attempts", "PASS", "REJECT", "kills"]
    COSTS = ["turns", "input", "output", "cache read", "cache creation", "$"]
    LOST = ["rework wall s", "rework $", "waste wall s", "waste $"]

    phases = report("phases", conductor("s", 990, "step-start")
                    + leaf("s", 1000, "developer", "red", 1, 100) + leaf("s", 1110, "verifier", "red", 1, 20, verdict="PASS")
                    + leaf("s", 1200, "developer", "green", 1, 100) + leaf("s", 1310, "verifier", "green", 1, 20, verdict="REJECT")
                    + leaf("s", 1340, "developer", "green", 2, 60) + leaf("s", 1410, "verifier", "green", 2, 20, verdict="REJECT")
                    + leaf("s", 1440, "developer", "green", 3, 60, status="2") + leaf("s", 1510, "developer", "green", 3, 60, status="2")
                    + leaf("s", 1580, "developer", "green", 3, 60, status="2") + leaf("s", 1650, "developer", "green", 3, 50)
                    + leaf("s", 1710, "verifier", "green", 3, 20, verdict="PASS") + conductor("s", 1740, "step-done"))
    assert cells(phases, "#### By phase", COUNTS) == {"red": ["2", "1", "0", "0"], "green": ["9", "1", "2", "3"]}

    steps = report("steps", conductor("one", 2000, "step-start")
                   + leaf("one", 2010, "developer", "red", 1, 90) + leaf("one", 2110, "verifier", "red", 1, 20, verdict="PASS")
                   + leaf("one", 2200, "developer", "green", 1, 100) + leaf("one", 2310, "verifier", "green", 1, 20, verdict="PASS")
                   + conductor("one", 2340, "step-done") + conductor("two", 2400, "step-start")
                   + leaf("two", 2410, "developer", "red", 1, 90) + leaf("two", 2510, "verifier", "red", 1, 20, verdict="PASS")
                   + leaf("two", 2600, "developer", "green", 1, 100) + leaf("two", 2710, "verifier", "green", 1, 20, verdict="REJECT")
                   + leaf("two", 2740, "developer", "green", 2, 120, status="2", retries=1)
                   + leaf("two", 2870, "developer", "green", 2, 180, status="2", retries=2)
                   + leaf("two", 3060, "developer", "green", 2, 120, status="2", retries=1)
                   + leaf("two", 3190, "developer", "green", 2, 60) + leaf("two", 3260, "verifier", "green", 2, 20, verdict="REJECT"))
    assert cells(steps, "#### By step", COUNTS + ["retries"]) == {
        "one": ["4", "2", "0", "0", "0"], "two": ["9", "1", "2", "3", "4"]}

    def budgeted(step, ts, revises, transforms, stopped):
        events = conductor(step, ts, "step-start") + leaf(step, ts + 10, "developer", "red", 1, 90)
        events += leaf(step, ts + 110, "verifier", "red", 1, 20, verdict="PASS")
        for attempt in range(1, revises + 2):
            at = ts + 100 * attempt + 100
            events += leaf(step, at, "developer", "green", attempt, 60)
            events += leaf(step, at + 70, "verifier", "green", attempt, 20,
                           verdict="PASS" if attempt == revises + 1 else "REJECT")
            if attempt <= revises:
                events += conductor(step, at + 90, "revise", phase="green", attempt=str(attempt), budget="3")
        at = ts + 100 * revises + 300
        events += leaf(step, at, "developer", "refactor", 1, 150)
        events += conductor(step, at + 160, "refactor", phase="refactor", transforms=transforms, budget="5", stopped=stopped)
        events += leaf(step, at + 170, "verifier", "refactor", 1, 20, verdict="PASS")
        return events + conductor(step, at + 200, "step-done")

    budgets = report("budgets", budgeted("frugal", 4000, 1, "2", "nothing left to tidy")
                     + budgeted("spendthrift", 5000, 3, "5", "budget"))
    assert cells(budgets, "#### By step", ["revise", "refactor", "stopped"]) == {
        "frugal": ["1/3", "2/5", "nothing left to tidy"], "spendthrift": ["3/3", "5/5", "budget"]}

    def api(ms):
        return cost(9, "0.5", (1000, 2000, 3000, 4000), api_ms=ms)

    times = report("times", conductor("brisk", 7000, "step-start")
                   + leaf("brisk", 7010, "developer", "red", 1, 90, usage=api(70000))
                   + leaf("brisk", 7110, "verifier", "red", 1, 20, usage=api(15000), verdict="PASS")
                   + leaf("brisk", 7200, "developer", "green", 1, 100, usage=api(80000))
                   + leaf("brisk", 7310, "verifier", "green", 1, 20, usage=api(10000), verdict="PASS")
                   + conductor("brisk", 7400, "step-done") + conductor("slow", 8000, "step-start")
                   + leaf("slow", 8010, "developer", "red", 1, 80, usage=api(60000))
                   + leaf("slow", 8110, "verifier", "red", 1, 20, usage=api(10000), verdict="PASS")
                   + leaf("slow", 8200, "developer", "green", 1, 100, usage=api(85000))
                   + leaf("slow", 8310, "verifier", "green", 1, 20, usage=api(10000), verdict="REJECT")
                   + conductor("slow", 8340, "revise", phase="green", attempt="1", budget="3")
                   + leaf("slow", 8350, "developer", "green", 2, 70, status="2")
                   + leaf("slow", 8430, "developer", "green", 2, 60, usage=api(45000))
                   + leaf("slow", 8500, "verifier", "green", 2, 20, usage=api(10000), verdict="PASS")
                   + conductor("slow", 8600, "step-done") + conductor("slow", 8700, "done", pr="https://example.test/pr/999"))
    assert cells(times, "#### By phase", ["wall s", "API s"]) == {"red": ["210", "155"], "green": ["390", "240"]}
    assert cells(times, "#### By step", ["wall s", "API s"]) == {"brisk": ["400", "175"], "slow": ["600", "220"]}
    assert "Wall time for the issue: 1700 s," in times

    def priced(step, ts, red, verify_red, green, verify_green):
        return (conductor(step, ts, "step-start")
                + leaf(step, ts + 10, "developer", "red", 1, 90, usage=cost(*red))
                + leaf(step, ts + 110, "verifier", "red", 1, 20, usage=cost(*verify_red), verdict="PASS")
                + leaf(step, ts + 200, "developer", "green", 1, 100, usage=cost(*green))
                + leaf(step, ts + 310, "verifier", "green", 1, 20, usage=cost(*verify_green), verdict="PASS")
                + conductor(step, ts + 400, "step-done"))

    costs = report("costs", priced("cheap", 9000, (3, "0.10", (100, 200, 1000, 400)), (2, "0.05", (50, 30, 500, 100)),
                                   (7, "0.40", (300, 600, 4000, 900)), (4, "0.20", (120, 70, 900, 300)))
                   + priced("dear", 9500, (6, "0.25", (210, 340, 2200, 600)), (2, "0.05", (40, 60, 700, 200)),
                            (9, "0.55", (500, 800, 6000, 1500)), (3, "0.15", (90, 110, 1100, 400)))
                   + conductor("dear", 9910, "done", pr="https://example.test/pr/999"))
    assert cells(costs, "#### By phase", COSTS) == {
        "red": ["13", "400", "630", "4400", "1300", "0.45"], "green": ["23", "1010", "1580", "12000", "3100", "1.30"]}
    assert cells(costs, "#### By step", COSTS) == {
        "cheap": ["16", "570", "900", "6400", "1700", "0.75"], "dear": ["20", "840", "1310", "10000", "2700", "1.00"]}
    assert cells(costs, "#### Total", COSTS) == {"total": ["36", "1410", "2210", "16400", "4400", "1.75"]}
    assert ("Cost is every leaf of the run, and the conductor own spending is not in it: "
            "this log carries no usage record of the conductor own.\n") in costs

    counted = report("counted", conductor("one", 9000, "step-start")
                     + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
                     + conductor("one", 9110, "step-done")
                     + [dict(conductor("", 9200, "usage")[0], **cost(12, "0.90", (800, 400, 20000, 2500)))])
    assert ("Cost is every leaf of the run, and the conductor own closing accounting with them, "
            "which this log carries.\n") in counted

    def reworked(step, ts, red, verify_red, green):
        events = (conductor(step, ts, "step-start")
                  + leaf(step, ts + 10, "developer", "red", 1, red[0], usage=cost(3, red[1], (1, 1, 1, 1)))
                  + leaf(step, ts + 50, "verifier", "red", 1, verify_red[0], usage=cost(2, verify_red[1], (1, 1, 1, 1)),
                         verdict="PASS"))
        for attempt, (secs, dollars, verify_secs, verify_dollars, verdict) in enumerate(green, 1):
            at = ts + 100 * attempt
            events += leaf(step, at, "developer", "green", attempt, secs, usage=cost(5, dollars, (1, 1, 1, 1)))
            events += leaf(step, at + secs, "verifier", "green", attempt, verify_secs,
                           usage=cost(2, verify_dollars, (1, 1, 1, 1)), verdict=verdict)
            if verdict == "REJECT":
                events += conductor(step, at + secs + verify_secs, "revise", phase="green", attempt=str(attempt), budget="3")
        return events

    rework = report("rework", reworked("unrejected", 100, (90, "0.11"), (20, "0.07"), [(80, "0.22", 10, "0.13", "PASS")])
                    + conductor("unrejected", 400, "step-done")
                    + reworked("recovered", 500, (30, "0.03"), (10, "0.02"),
                               [(100, "0.40", 20, "0.10", "REJECT"), (60, "0.24", 20, "0.06", "PASS")])
                    + conductor("recovered", 900, "step-done") + conductor("recovered", 910, "done", pr="p"))
    assert cells(rework, "#### Rework and waste, by phase", LOST) == {
        "red": ["0", "0.00", "0", "0.00"], "green": ["120", "0.50", "0", "0.00"]}

    bail = report("bail", reworked("landed", 7000, (30, "0.03"), (10, "0.02"), [(40, "0.05", 10, "0.01", "PASS")])
                  + conductor("landed", 7200, "step-done")
                  + reworked("bailed", 7300, (100, "0.40"), (20, "0.10"),
                             [(60, "0.20", 20, "0.05", "REJECT"), (50, "0.10", 10, "0.05", "REJECT")])
                  + conductor("bailed", 7700, "bail", phase="green", cause="revise-budget", classification="process"))
    assert cells(bail, "#### Rework and waste, by phase", LOST) == {
        "red": ["0", "0.00", "120", "0.50"], "green": ["0", "0.00", "140", "0.40"]}


def test_main_reports_steps_done_of_planned_the_outcome_and_the_issue_wall_summed_over_a_resumed_run(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events, done, pending=()):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        (root / ".tdd" / "issue-108.md").write_text(
            "".join("- [x] %s\n" % step for step in done) + "".join("- [ ] %s\n" % step for step in pending))
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def ran(step, ts, gap=100):
        return conductor(step, ts, "step-start") + conductor(step, ts + gap, "step-done")

    resumed_wall = "Wall time for the issue: 270 s,"
    first_event_wall = "Wall time for the issue: 250 s,"

    system = report("system", ran("a", 11000) + conductor("b", 11200, "step-start")
                    + conductor("b", 11300, "bail", phase="green", cause="killed-stuck", classification="system"),
                    ["a"], ["b", "c"])
    assert "Steps done: 1 of 3 planned." in system
    assert "Outcome: the run bailed — killed-stuck, a system failure." in system

    process = report("process", ran("a", 12000) + ran("b", 12200) + conductor("c", 12400, "step-start")
                     + conductor("c", 12500, "bail", phase="green", cause="revise-exhausted", classification="process"),
                     ["a", "b"], ["c", "d"])
    assert "Steps done: 2 of 4 planned." in process
    assert "Outcome: the run bailed — revise-exhausted, a process failure." in process

    landed = report("landed", ran("a", 13000) + ran("b", 13200)
                    + conductor("b", 13400, "done", pr="https://github.com/ztrange/veri/pull/999"), ["a", "b"])
    assert "Steps done: 2 of 2 planned." in landed
    assert "Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/999." in landed
    assert "Wall time for the issue: 400 s," in landed

    unmarked = report("unmarked", leaf("a", 14000, "developer", "red", 1, 100)
                      + leaf("a", 14110, "verifier", "red", 1, 20, verdict="PASS"), [], ["a", "b"])
    assert "Steps done: unknown of 2 planned." in unmarked

    pinned = report("pinned", ran("a", 15000) + conductor("b", 15200, "step-start") + conductor("b", 15300, "pin", phase="pin"),
                    ["a", "b"])
    assert "Steps done: 2 of 2 planned." in pinned

    two_pins = report("two_pins", conductor("a", 16000, "step-start") + conductor("a", 16100, "pin", phase="pin")
                      + conductor("b", 16200, "step-start") + conductor("b", 16300, "pin", phase="pin") + ran("c", 16400),
                      ["a", "b", "c"])
    assert "Steps done: 3 of 3 planned." in two_pins

    unpinned = report("unpinned", ran("a", 17000) + ran("b", 17200) + conductor("c", 17400, "step-start")
                      + leaf("c", 17500, "developer", "red", 1, 10)[:1], ["a", "b"], ["c"])
    assert "Steps done: 2 of 3 planned." in unpinned

    rerun = report("rerun", conductor("a", 18200, "step-start")
                   + conductor("a", 18250, "bail", cause="poisoned-baseline", classification="system")
                   + conductor("a", 18300, "resume") + conductor("a", 18400, "step-done")
                   + conductor("a", 18520, "done", pr="https://github.com/ztrange/veri/pull/998"), ["a"])
    assert "Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/998." in rerun
    assert "bail" not in rerun.split("Outcome:")[1].split("\n")[0]
    assert resumed_wall in rerun

    single = report("single", ran("a", 19000, gap=150)
                    + conductor("a", 19250, "bail", phase="green", cause="killed-stuck", classification="system"), ["a"])
    assert first_event_wall in single
    assert "Outcome: the run bailed — killed-stuck, a system failure." in single

    accrued = report("accrued", conductor("a", 20000, "step-start")
                     + leaf("a", 20010, "developer", "red", 1, 100, usage=cost(3, "0.25", (100, 200, 300, 400)))
                     + leaf("a", 20120, "verifier", "red", 1, 20, usage=cost(2, "0.10", (10, 20, 30, 40)), verdict="REJECT")
                     + conductor("a", 20200, "bail", cause="poisoned-baseline", classification="system")
                     + conductor("a", 20300, "resume")
                     + leaf("a", 20310, "developer", "red", 2, 60, usage=cost(4, "0.40", (1000, 2000, 3000, 4000)))
                     + leaf("a", 20380, "verifier", "red", 2, 30, usage=cost(1, "0.05", (1, 2, 3, 4)), verdict="PASS")
                     + conductor("a", 20500, "step-done")
                     + conductor("a", 20600, "done", pr="https://github.com/ztrange/veri/pull/997"), ["a"])
    assert cells(accrued, "#### By phase", ["attempts", "PASS", "REJECT", "kills", "wall s"]) == {
        "red": ["4", "1", "1", "0", "210"]}
    assert cells(accrued, "#### By phase", ["turns", "input", "output", "cache read", "cache creation", "$"]) == {
        "red": ["10", "1111", "2222", "3333", "4444", "0.80"]}
    assert cells(accrued, "#### Total", ["turns", "input", "output", "cache read", "cache creation", "$"]) == {
        "total": ["10", "1111", "2222", "3333", "4444", "0.80"]}


def test_metrics_sh_run_in_a_working_directory_with_no_tdd_events_jsonl_exits_2_and_prints_nothing_on_stdout(tmp_path, run_cli, metrics):
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(metrics, ["108"], cwd=tmp_path)

    assert (code, out) == (2, "")


def test_main_prints_the_adjudications_counted_per_outcome_from_the_adjudicated_events(tmp_path, monkeypatch, capsys, metrics):
    adjudicated = [{"event": "adjudicated", "step": "1", "ts": 110 + i, "cause": "ci-timeout", "outcome": outcome, "reason": "r"}
                   for i, outcome in enumerate(["retry", "retry", "bail", "unparsed"])]
    write_log(tmp_path, [ONE_STEP[0], *adjudicated, ONE_STEP[1]])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    lines = [line for line in out.split("\n") if "djudication" in line]
    assert len(lines) == 1, out
    counts = dict(re.findall(r"(retry|bail|route|unparsed)\D{0,4}(\d+)", lines[0]))
    assert counts == {"retry": "2", "bail": "1", "route": "0", "unparsed": "1"}, lines[0]


def test_rendered_answers_code_report_and_stderr_text_without_printing(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)

    code, out, err = metrics.rendered("108")
    refused = metrics.rendered("")
    printed = render(metrics, capsys, ["108"])

    assert (code, err) == (0, "")
    assert out == printed and out.startswith("### 📊 Metrics — issue 108\n")
    assert refused == (2, "", "usage: metrics.sh <issue-number> [--json]\n")

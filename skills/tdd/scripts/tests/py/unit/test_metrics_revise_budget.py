"""In-process cases for veri/metrics.py: the revise cells and the budget cells of a step."""
import importlib
import re

import pytest
from metrics_support import (
    ONE_STEP,
    cells,
    conductor,
    leaf,
    no_records_on_origin,  # noqa: F401
    render,
    table,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_a_revise_mark_with_no_budget_prints_a_question_mark_for_it(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "launch", "step": "1", "phase": "red", "attempt": "1"},
                                    {"event": "launch", "step": "2", "phase": "red", "attempt": "1"},
                                    {"event": "revise", "step": "1", "phase": "green"},
                                    {"event": "revise", "step": "2", "phase": "red"},
                                    {"event": "revise", "step": "2", "phase": "green", "budget": "2"}])
    monkeypatch.chdir(tmp_path)

    steps = {row["step"]: row["revise"] for row in table(render(metrics, capsys), "#### By step")}

    assert steps == {"1": "1/?", "2": "red 1/?, green 1/2"}


def test_issue_934_a_step_of_cover_transform_and_diff_phases_prints_no_unknown_budget_cell(tmp_path, monkeypatch, capsys, metrics):
    events = conductor("1", 40000, "step-start")
    events += leaf("1", 40010, "developer", "cover", 1, 20) + leaf("1", 40040, "verifier", "cover", 1, 10, verdict="PASS")
    events += leaf("1", 40060, "developer", "transform", 1, 20) + leaf("1", 40090, "verifier", "transform", 1, 10, verdict="PASS")
    events += leaf("1", 40110, "developer", "diff", 1, 20) + leaf("1", 40140, "verifier", "diff", 1, 10, verdict="PASS")
    events += conductor("1", 40160, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    budgets = cells(render(metrics, capsys), "#### By step", ["revise", "refactor", "stopped"])["1"]

    assert budgets == ["n/a", "n/a", "n/a"]


@pytest.mark.parametrize("mark, column, expected", [
    (conductor("1", 40150, "revise", phase="transform", budget="3"), 0, "1/3"),
    (conductor("1", 40150, "refactor", phase="refactor", transforms="2", budget="4", stopped="budget-spent", **{"pass": "1"}), 1, "2/4"),
])
def test_issue_934_a_step_of_cover_transform_and_diff_phases_with_a_budget_mark_still_prints_it(tmp_path, monkeypatch, capsys, metrics, mark, column, expected):
    events = conductor("1", 40000, "step-start")
    events += leaf("1", 40010, "developer", "cover", 1, 20) + leaf("1", 40040, "verifier", "cover", 1, 10, verdict="PASS")
    events += leaf("1", 40060, "developer", "transform", 1, 20) + leaf("1", 40090, "verifier", "transform", 1, 10, verdict="PASS")
    events += leaf("1", 40110, "developer", "diff", 1, 20) + leaf("1", 40140, "verifier", "diff", 1, 10, verdict="PASS")
    events += mark + conductor("1", 40160, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    budgets = cells(render(metrics, capsys), "#### By step", ["revise", "refactor", "stopped"])["1"]

    assert budgets[column] == expected


def test_issue_934_a_step_of_red_green_and_refactor_phases_with_no_budget_mark_still_prints_unknown(tmp_path, monkeypatch, capsys, metrics):
    events = conductor("1", 40000, "step-start")
    events += leaf("1", 40010, "developer", "red", 1, 20) + leaf("1", 40040, "verifier", "red", 1, 10, verdict="PASS")
    events += leaf("1", 40060, "developer", "green", 1, 20) + leaf("1", 40090, "verifier", "green", 1, 10, verdict="PASS")
    events += leaf("1", 40110, "developer", "refactor", 1, 20) + leaf("1", 40140, "verifier", "refactor", 1, 10, verdict="PASS")
    events += conductor("1", 40160, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    budgets = cells(render(metrics, capsys), "#### By step", ["revise", "refactor", "stopped"])["1"]

    assert budgets == ["unknown", "unknown", "unknown"]


def test_main_renders_per_phase_revise_cells_the_by_step_kind_and_the_note_naming_turns_dollars_and_the_model_knobs(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def revise(step, ts, phase, attempt, budget):
        return conductor(step, ts, "revise", phase, attempt=str(attempt), budget=budget)

    def red_launch(step, ts):
        return leaf(step, ts, "developer", "red", 1, 5)[:1]

    def revise_cells(out):
        return cells(out, "#### By step", ["revise"])

    def entries(cell):
        return set(re.findall(r"([a-z]+) ([0-9]+)/([0-9?]+)", cell))

    phased = report("phased", conductor("p", 9000, "step-start") + red_launch("p", 9010)
                    + revise("p", 9100, "red", 1, "3") + revise("p", 9200, "red", 2, "3")
                    + revise("p", 9300, "refactor", 1, "3") + conductor("p", 9400, "step-done"))
    assert entries(revise_cells(phased)["p"][0]) == {("red", "2", "3"), ("refactor", "1", "3")}

    twice = report("twice", conductor("t", 9500, "step-start") + red_launch("t", 9510)
                   + revise("t", 9600, "red", 1, "2") + revise("t", 9700, "refactor", 1, "2")
                   + conductor("t", 9800, "step-done"))
    assert entries(revise_cells(twice)["t"][0]) == {("red", "1", "2"), ("refactor", "1", "2")}

    spent = report("spent", conductor("s", 9900, "step-start") + red_launch("s", 9910)
                   + revise("s", 9920, "red", 1, "2") + revise("s", 9930, "red", 2, "2")
                   + conductor("s", 9940, "step-done"))
    assert re.fullmatch(r"(red )?2/2", revise_cells(spent)["s"][0])

    unrevised = report("unrevised", conductor("u", 10000, "step-start") + red_launch("u", 10010)
                       + conductor("u", 10020, "step-done"))
    assert revise_cells(unrevised)["u"] == ["unknown"]

    def full_step(step, t):
        events = conductor(step, t, "step-start")
        for i, phase in enumerate(["red", "green", "refactor"]):
            events += leaf(step, t + 10 + 30 * i, "developer", phase, 1, 5)[:1]
            events += leaf(step, t + 20 + 30 * i, "verifier", phase, 1, 10, verdict="PASS")
        return events + conductor(step, t + 100, "step-done")

    def satisfied_red(step, t, rejects=0, launches=False):
        events = conductor(step, t, "step-start")
        for attempt in range(1, rejects + 1):
            if launches:
                events += leaf(step, t + 30 * attempt - 20, "developer", "red", attempt, 0)[:1]
                events += leaf(step, t + 30 * attempt - 10, "verifier", "red", attempt, 0)[:1]
            events += leaf(step, t + 30 * attempt, "verifier", "red", attempt, 0, verdict="REJECT")[-1:]
        if launches:
            events += leaf(step, t + 60, "verifier", "pin", 1, 0)[:1]
        events += leaf(step, t + 70, "verifier", "pin", 1, 0, verdict="PASS")[-1:]
        return events

    def kinds(out):
        return {step: cell for step, [cell] in cells(out, "#### By step", ["kind"]).items()}

    pinned = report("pinned", full_step("full", 18000) + satisfied_red("pinned", 18200)
                    + conductor("pinned", 18240, "pin", "pin"))
    assert kinds(pinned) == {"full": "full", "pinned": "pin"}

    satisfied = report("satisfied", full_step("full", 19000) + satisfied_red("satisfied", 19200))
    assert kinds(satisfied) == {"full": "full", "satisfied": "already-satisfied"}

    leafcount = report("leafcount", satisfied_red("many-pin", 20000, rejects=2, launches=True)
                       + conductor("many-pin", 20090, "pin", "pin")
                       + satisfied_red("many-sat", 20100, rejects=2, launches=True)
                       + conductor("two-leaf", 20200, "step-start")
                       + leaf("two-leaf", 20210, "developer", "green", 1, 5)[:1]
                       + leaf("two-leaf", 20220, "verifier", "green", 1, 10, verdict="PASS")
                       + conductor("two-leaf", 20240, "step-done"))
    assert kinds(leafcount) == {"many-pin": "pin", "many-sat": "already-satisfied", "two-leaf": "full"}

    all_full = report("all_full", full_step("first", 21000) + full_step("second", 21200))
    assert kinds(all_full) == {"first": "full", "second": "full"}

    lines = all_full.split("\n")
    at = lines.index("#### By step") + 1
    while not lines[at].startswith("|"):
        at += 1
    while lines[at].startswith("|"):
        at += 1
    note = next(line for line in lines[at:] if line.strip())
    assert not note.startswith("#")
    for word in ("turns", "dollars", "comparable", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER"):
        assert word in note


def test_a_step_rerouted_to_a_red_repair_with_no_revise_mark_reports_zero_revise_attempts_of_its_budget(tmp_path, monkeypatch, capsys, metrics):
    events = conductor("1", 41000, "step-start")
    events += leaf("1", 41010, "developer", "red", 1, 20) + leaf("1", 41040, "verifier", "red", 1, 10, verdict="PASS")
    events += leaf("1", 41060, "developer", "green", 1, 20)
    events += conductor("1", 41090, "reroute", phase="green", case="the case", kind="repair", budget="2")
    events += leaf("1", 41100, "developer", "red", 2, 20) + leaf("1", 41130, "verifier", "red", 2, 10, verdict="PASS")
    events += leaf("1", 41150, "developer", "green", 2, 20) + leaf("1", 41180, "verifier", "green", 2, 10, verdict="PASS")
    events += conductor("1", 41200, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    steps = {row["step"]: row["revise"] for row in table(render(metrics, capsys), "#### By step")}

    assert steps == {"1": "0/2"}

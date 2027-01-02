"""In-process cases for veri/metrics.py: the rework line."""
import importlib
import json

import pytest
from metrics_support import (
    ONE_STEP,
    cells,
    conductor,
    cost,
    leaf,
    no_records_on_origin,  # noqa: F401
    render,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_6644_a_run_with_no_conductor_cost_prints_one_rework_line_after_the_bail_and_switch_lines_and_before_caused_by(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(step, ts, actor, attempt, dollars, **verdict):
        return leaf(step, ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent("1", 100, "developer", 1, "0.40") + spent("1", 120, "verifier", 1, "0.10", verdict="REJECT")
              + spent("1", 140, "developer", 2, "0.20") + spent("1", 160, "verifier", 2, "0.05", verdict="PASS")
              + spent("2", 200, "developer", 1, "0.30")
              + [{"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200},
                 {"event": "vish-takeover", "mode": "fallback", "ts": 1790000300},
                 {"event": "caused-by", "caused_by": "7", "ts": 1790000400}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    at = lines.index("Lane: ready-for-agent")
    assert lines[at:at + 5] == ["Lane: ready-for-agent", "Bail: 1790000200 stuck", "Switch to vish: 1790000300 fallback",
                                "Rework: rejected=0.50 repairs=0.00 lost=0.30", "Caused by: #7"]
    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.30"]


@pytest.mark.parametrize("marks", [
    "⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧", "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧", "⟦branch-repair⟧",
    "⟦suite-repair⟧", "⟦fixture-repair⟧ ⟦added⟧"])
def test_6644_every_attempt_of_a_repair_step_passed_rejected_or_lost_is_in_repairs_and_in_no_other_key(
        tmp_path, monkeypatch, capsys, metrics, marks):
    def spent(step, ts, actor, attempt, dollars, **verdict):
        return leaf("%s %s ⟦criterion 1⟧" % (step, marks), ts, actor, "green", attempt, 10,
                    usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent("mend", 100, "developer", 1, "0.40") + spent("mend", 120, "verifier", 1, "0.10", verdict="REJECT")
              + spent("mend", 140, "developer", 2, "0.20") + spent("mend", 160, "verifier", 2, "0.05", verdict="PASS")
              + conductor("", 180, "conductor-start") + spent("mend again", 200, "developer", 1, "0.30")
              + [{"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200}])
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.00 repairs=1.05 lost=0.00"]


def test_6644_a_planned_fixture_repair_step_is_no_repair_step_so_its_rejected_attempt_is_in_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(ts, actor, attempt, dollars, **verdict):
        return leaf("mend ⟦fixture-repair⟧ ⟦criterion 1⟧", ts, actor, "green", attempt, 10,
                    usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent(100, "developer", 1, "0.40") + spent(120, "verifier", 1, "0.10", verdict="REJECT")
              + spent(140, "developer", 2, "0.20") + spent(160, "verifier", 2, "0.05", verdict="PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.00"]


@pytest.mark.parametrize("step", [
    "mend ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧", "mend the `⟦test-quality⟧` reader ⟦criterion 1⟧"],
    ids=["owed-refactor", "quoted test-quality"])
def test_6644_an_owed_refactor_step_or_one_only_quoting_a_repair_mark_is_no_repair_step_so_its_rejected_attempt_is_in_rejected(
        tmp_path, monkeypatch, capsys, metrics, step):
    def spent(ts, actor, attempt, dollars, **verdict):
        return leaf(step, ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent(100, "developer", 1, "0.40") + spent(120, "verifier", 1, "0.10", verdict="REJECT")
              + spent(140, "developer", 2, "0.20") + spent(160, "verifier", 2, "0.05", verdict="PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.00"]


def test_6644_a_rejected_plan_review_and_a_rejected_branch_review_name_no_step_and_are_in_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def reviewed(ts, phase, attempt, dollars, verdict):
        return leaf("", ts, "verifier", phase, attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, reviewed(100, "plan", 1, "0.40", "REJECT") + reviewed(120, "plan", 2, "0.05", "PASS")
              + ONE_STEP + reviewed(200, "branch", 1, "0.30", "REJECT") + reviewed(220, "branch", 2, "0.02", "PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.70 repairs=0.00 lost=0.00"]


def test_6644_of_two_plan_reviews_of_one_attempt_number_the_rejected_one_alone_is_in_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def reviewed(ts, dollars, verdict):
        return leaf("", ts, "verifier", "plan", 1, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, reviewed(100, "0.40", "REJECT") + reviewed(120, "0.05", "PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.40 repairs=0.00 lost=0.00"]


def test_6644_a_passed_plan_review_is_not_in_rejected_when_a_later_one_of_its_attempt_number_is_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def reviewed(ts, dollars, verdict):
        return leaf("", ts, "verifier", "plan", 1, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, reviewed(100, "0.40", "PASS") + reviewed(120, "0.05", "REJECT"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.05 repairs=0.00 lost=0.00"]


def test_6644_a_rejected_plan_review_naming_no_step_adds_nothing_to_the_plan_row_of_rework_and_waste_by_phase(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, leaf("", 100, "verifier", "plan", 1, 10, usage=cost(1, "0.40", (1, 1, 1, 1)), verdict="REJECT"))
    monkeypatch.chdir(tmp_path)

    rows = cells(render(metrics, capsys), "#### Rework and waste, by phase",
                 ["rework wall s", "rework $", "waste wall s", "waste $"])

    assert rows["plan"] == ["0", "0.00", "0", "0.00"]


def test_6644_leaves_that_cost_nothing_leave_the_conductor_no_share_of_rework_and_total_is_its_cost_alone(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, leaf("1", 100, "developer", "red", 1, 10, status="137")
              + conductor("", 200, "usage", **cost(12, "3.00", (800, 400, 20000, 2500))))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [line for line in out.split("\n") if line.startswith("Rework:")] == [
        "Rework: rejected=0.00 repairs=0.00 lost=0.00 conductor=0.00 total=3.00"]
    assert cells(out, "#### Total", ["$"]) == {"total": ["3.00"]}


def test_6644_the_conductor_in_rework_is_its_cost_times_the_leaves_share_of_rejected_repairs_and_lost(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(step, ts, actor, attempt, dollars, **verdict):
        return leaf(step, ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent("1", 100, "developer", 1, "0.40") + spent("1", 120, "verifier", 1, "0.10", verdict="REJECT")
              + spent("1", 140, "developer", 2, "0.20") + spent("1", 160, "verifier", 2, "0.05", verdict="PASS")
              + spent("mend ⟦branch-repair⟧", 200, "developer", 1, "0.60")
              + spent("mend ⟦branch-repair⟧", 220, "verifier", 1, "0.15", verdict="PASS")
              + spent("2", 300, "developer", 1, "0.30")
              + [{"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200}]
              + conductor("", 400, "usage", **cost(12, "3.60", (800, 400, 20000, 2500))))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == [
        "Rework: rejected=0.50 repairs=0.75 lost=0.30 conductor=3.10 total=5.40"]


def test_6644_one_unpriced_conductor_session_beside_a_priced_one_leaves_conductor_and_total_off_the_rework_line(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(ts, actor, attempt, dollars, verdict=None):
        return leaf("1", ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, spent(100, "developer", 1, "0.40") + spent(120, "verifier", 1, "0.10", "REJECT")
              + spent(140, "developer", 2, "0.20") + spent(160, "verifier", 2, "0.05", "PASS"))
    turn = {"type": "assistant", "message": {"model": "mystery-9", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.00"]

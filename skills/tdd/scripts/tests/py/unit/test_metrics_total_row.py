"""In-process cases for veri/metrics.py: what the total row's dollars hold of the conductor's spending."""
import importlib
import json
import re

import pytest
from metrics_support import (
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


def test_issue_2499_a_log_only_conductor_spend_is_in_the_total_row_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    sessions = [{"type": "system", "subtype": "init"}, {"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Total", ["$"]) == {"total": ["1.35"]}


def test_issue_2499_a_log_only_conductor_sentence_says_the_total_covers_it_and_the_total_row_equals_leaves_plus_the_figure(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    sessions = [{"type": "system", "subtype": "init"}, {"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    sentence = "Cost is every leaf of the run, and the conductor own spending.\n"
    figure = re.search(r"^Conductor own spending: \$(\d+\.\d\d) over", out, re.M).group(1)
    assert sentence in out
    assert cells(out, "#### Total", ["$"]) == {"total": ["%.2f" % (0.10 + float(figure))]}


def test_issue_2499_an_unpriced_log_only_conductor_session_is_not_claimed_by_the_total_and_the_report_says_the_total_excludes_it(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    turn = {"type": "assistant", "message": {"model": "mystery-9", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: unpriced" in out
    assert "Cost is every leaf of the run, and the conductor own spending.\n" not in out
    assert re.search(r"^.*total.*exclude.*conductor|^.*conductor.*exclude.*total", out, re.M | re.I)


def test_issue_2499_a_conductor_usage_event_sentence_says_the_cost_includes_its_closing_accounting_and_the_total_row_includes_its_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done")
              + [dict(conductor("", 9200, "usage")[0], **cost(12, "0.90", (800, 400, 20000, 2500)))])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert ("Cost is every leaf of the run, and the conductor own closing accounting with them, "
            "which this log carries.\n") in out
    assert cells(out, "#### Total", ["$"]) == {"total": ["1.00"]}


def test_issue_2499_a_run_with_no_conductor_usage_event_and_no_conductor_log_says_its_spending_is_not_in_the_cost_and_the_total_row_is_the_leaves_dollars_only(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert ("Cost is every leaf of the run, and the conductor own spending is not in it: "
            "this log carries no usage record of the conductor own.\n") in out
    assert "Conductor own spending:" not in out
    assert cells(out, "#### Total", ["$"]) == {"total": ["0.10"]}


def test_issue_2499_a_conductor_figure_from_a_session_without_a_result_record_is_marked_estimated_on_its_spending_line_and_in_the_total_rows_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    turn = {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 1_000_000, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert re.search(r"estimate", line, re.I)
    assert cells(out, "#### Total", ["$"])["total"][0] == "4.10 (estimate)"


def test_issue_2526_a_conductor_log_with_a_priced_and_an_unpriced_session_says_the_total_includes_the_priced_one_and_leaves_out_the_unpriced_one(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    turn = {"type": "assistant", "message": {"model": "mystery-9", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    sentence = next(line for line in out.split("\n") if line.startswith("Cost is every leaf of the run"))
    assert cells(out, "#### Total", ["$"])["total"][0].startswith("1.35")
    assert re.search(r"includ", sentence) and re.search(r"unpriced", sentence)
    assert not re.search(r"total row excludes the conductor own spending", sentence)

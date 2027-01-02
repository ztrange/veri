"""The conductor's turns and spend per kind of turn: the report's `Conductor by kind` table."""
import importlib

import pytest
from metrics_conductor_by_kind_support import (
    calling,
    no_records_on_origin,  # noqa: F401
)
from test_metrics import table
from test_metrics_conductor_by_phase import WINDOWS, conductor, markdown, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_6615_the_report_prints_an_estimated_conductor_by_kind_table_its_figures_those_of_the_json(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    by_kind = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        *reading, result(3.0, 1, 100), turn(2, 160, model="mystery-1"), result(None, 1, 50)])["by_kind"]
    out = markdown(metrics, capsys)

    heading = "#### Conductor by kind of turn (estimated)"
    assert heading in out.split("\n")
    rows = [list(row.values()) for row in table(out, heading)]
    assert sorted(rows) == sorted(
        [kind, str(entry["turns"]), str(entry["output_tokens"]),
         "unknown" if entry["cost_usd"] is None else "%.2f" % entry["cost_usd"]]
        for kind, entry in by_kind.items())
    assert {row[0]: row[3] == "unknown" for row in rows} == {"read": False, "other": True}


def test_6615_with_by_kind_null_the_report_prints_no_conductor_by_kind_table(tmp_path, monkeypatch, capsys, metrics):
    assert conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, None)["by_kind"] is None

    out = markdown(metrics, capsys)

    assert "#### By phase" in out
    assert "Conductor by kind of turn" not in out


def test_6615_a_log_that_was_read_but_holds_no_turn_prints_no_conductor_by_kind_table(
        tmp_path, monkeypatch, capsys, metrics):
    assert conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [result(0.0, 0, 0)])["by_kind"] == {}

    out = markdown(metrics, capsys)

    assert "#### By phase" in out
    assert "Conductor by kind of turn" not in out


def test_6615_the_conductor_by_kind_table_s_columns_are_headed_kind_turns_output_tokens_and_dollars(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    rows = table(markdown(metrics, capsys), "#### Conductor by kind of turn (estimated)")

    assert list(rows[0]) == ["kind", "turns", "output tokens", "$"]


def test_6615_the_conductor_by_kind_table_right_aligns_its_three_figure_columns(tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    lines = markdown(metrics, capsys).split("\n")
    delimiter = lines[lines.index("#### Conductor by kind of turn (estimated)") + 3]

    assert [cell.strip() for cell in delimiter.strip("|").split("|")] == ["---", "---:", "---:", "---:"]

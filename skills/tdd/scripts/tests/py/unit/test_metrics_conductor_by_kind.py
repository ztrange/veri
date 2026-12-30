"""The conductor's turns and spend per kind of turn: `conductor.by_kind` in the JSON metrics."""
import importlib

import pytest
from test_metrics_conductor_by_phase import WINDOWS, conductor, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


@pytest.fixture(autouse=True)
def no_records_on_origin(monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.run_ref"), "read", lambda issue, name, cwd, fetch=True: None)


def test_6615_with_no_conductor_log_beside_the_journal_by_kind_is_there_and_null(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, None)

    assert "by_kind" in shaped
    assert shaped["by_kind"] is None


def test_6615_a_turn_with_no_tool_call_is_the_only_kind_other_with_the_figures_by_phase_gives_it(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [turn(1, 150), result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}

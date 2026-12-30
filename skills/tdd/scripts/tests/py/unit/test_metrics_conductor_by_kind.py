"""The conductor's turns and spend per kind of turn: `conductor.by_kind` in the JSON metrics."""
import importlib

import pytest
from test_metrics_conductor_by_phase import WINDOWS, conductor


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

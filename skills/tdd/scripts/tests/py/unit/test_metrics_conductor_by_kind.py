"""The conductor's turns and spend per kind of turn: `conductor.by_kind` in the JSON metrics."""
import importlib
import pathlib
import re

import pytest
from metrics_conductor_by_kind_support import (
    answered,
    calling,
    failed,
    no_records_on_origin,  # noqa: F401
)
from test_metrics_conductor_by_phase import WINDOWS, conductor, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_6615_with_no_conductor_log_beside_the_journal_by_kind_is_there_and_null(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, None)

    assert "by_kind" in shaped
    assert shaped["by_kind"] is None


def test_6615_a_turn_with_no_tool_call_is_the_only_kind_other_with_the_figures_by_phase_gives_it(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [turn(1, 150), result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_turns_the_result_counts_but_no_record_shows_are_unseen_and_by_kind_sums_to_by_phase(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [turn(1), result(3.0, 3, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0},
                                 "unseen": {"turns": 2, "output_tokens": 0, "cost_usd": 0.0}}
    assert sum(entry["turns"] for entry in shaped["by_kind"].values()) == sum(
        entry["turns"] for entry in shaped["by_phase"].values())


def test_6615_a_kind_holding_a_turn_of_a_session_with_no_price_has_a_null_cost_usd_as_in_by_phase(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), result(3.0, 1, 100), turn(2, 160, model="mystery-1"), result(None, 1, 50)])

    assert shaped["by_kind"] == {"other": {"turns": 2, "output_tokens": 150, "cost_usd": None}}
    assert shaped["by_kind"]["other"] == shaped["by_phase"]["develop-green"]


def test_6615_the_kinds_the_by_kind_rows_of_published_md_name_are_the_kinds_the_code_gives(
        tmp_path, monkeypatch, capsys, metrics):
    checking = ("Bash", {"command": "cat /r/busy"})
    running = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"})
    records = [*calling(turn(1, 150), checking), failed("t0", 3), *calling(turn(2, 160), checking), answered("t0"),
               *calling(turn(3, 170), running), turn(4, 180), result(3.0, 5, 100)]
    published = (pathlib.Path(__file__).parents[4] / "PUBLISHED.md").read_text()
    rows = [line for line in published.splitlines() if line.startswith("| `conductor.by_kind")]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, records)

    fields = set(shaped["by_kind"]["other"])
    named = set(re.findall(r"`([a-z]+)`", "\n".join(rows))) - fields - {"cd", "echo"}
    assert named == set(shaped["by_kind"]) == {"wait", "next", "read", "other", "unseen"}

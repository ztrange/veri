"""In-process cases for veri/fused_step.py, the step helpers the fused stages share."""
import importlib
import json


def test_5154_a_gained_value_writes_a_record_refreshed_event_carrying_the_given_step(tmp_path):
    fused_step = importlib.import_module("veri.fused_step")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-refactor-half").write_text("count=1\n")
    step = "one thing works ⟦criterion 1⟧"

    here = fused_step.StageRun("step-close", str(tmp_path), "12", step)
    fused_step.gain(here, "refactor-half", "uncovered_spec", ["a flag"])

    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [e["step"] for e in events if e["event"] == "record-refreshed"] == [step]


def test_5331_a_refreshed_key_writes_a_record_refreshed_event_whose_new_is_the_rewritten_value(tmp_path):
    fused_step = importlib.import_module("veri.fused_step")
    (tmp_path / ".tdd").mkdir()
    record = tmp_path / ".tdd" / "issue-12-refactor-half"
    record.write_text("count=1\n")

    here = fused_step.StageRun("step-close", str(tmp_path), "12")
    fused_step.refresh(here, "refactor-half", {"count": "2"})

    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    refreshed = [e for e in events if e["event"] == "record-refreshed"]
    assert [e["new"] for e in refreshed] == ["2"]
    assert record.read_text() == "count=2\n"


def test_5331_a_gained_value_writes_a_record_refreshed_event_whose_new_is_exactly_the_added_value(tmp_path):
    fused_step = importlib.import_module("veri.fused_step")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-refactor-half").write_text("count=1\n")

    here = fused_step.StageRun("step-close", str(tmp_path), "12", "one thing works ⟦criterion 1⟧")
    fused_step.gain(here, "refactor-half", "uncovered_spec", ["a flag"])

    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    refreshed = [e for e in events if e["event"] == "record-refreshed"]
    assert [e["new"] for e in refreshed] == ["a flag"]

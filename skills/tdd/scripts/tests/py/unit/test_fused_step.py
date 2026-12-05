"""In-process cases for veri/fused_step.py, the step helpers the fused stages share."""
import importlib
import json


def test_5154_a_gained_value_writes_a_record_refreshed_event_carrying_the_given_step(tmp_path):
    fused_step = importlib.import_module("veri.fused_step")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-refactor-half").write_text("count=1\n")
    step = "one thing works ⟦criterion 1⟧"

    here = fused_step.StageRun("step-close", str(tmp_path), "12")
    fused_step.gain(here, "refactor-half", "uncovered_spec", ["a flag"], step)

    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [e["step"] for e in events if e["event"] == "record-refreshed"] == [step]

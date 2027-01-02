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


def test_5861_a_fused_loaded_under_one_fake_table_answers_from_the_table_installed_when_it_is_called(fake_processes):
    import importlib.util
    import os

    fake_processes.answers({"git": (0, "", "")})
    path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "veri", "fused.py")
    spec = importlib.util.spec_from_file_location("fused_5861_copy", path)
    own = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(own)

    second = fake_processes.answers({"stop-requested.sh": (3, "", "")})
    code, _, _ = own.call(own.script("stop-requested.sh"))

    assert code == 3
    assert [os.path.basename(c) for c in second.calls] == ["stop-requested.sh"]


def test_6794_a_stage_call_returns_what_the_call_returns_given_the_stage_name_ahead_of_its_arguments():
    named_stage = importlib.import_module("veri.named_stage")

    def joined(stage, first, second, *, last):
        return (stage, first, second, last)

    returned = named_stage.Stage("probe").at(joined, "one", "two", last="three")

    assert returned == ("probe", "one", "two", "three")


def test_6794_a_stage_rejection_calls_reject_with_the_step_run_the_stage_name_and_the_reason_in_that_order():
    named_stage = importlib.import_module("veri.named_stage")
    calls = []

    def reject(*args):
        calls.append(args)

    named_stage.Stage("probe").rejected(reject, "the step run", "the reason")

    assert calls == [("the step run", "probe", "the reason")]

"""In-process cases for veri/revise.py: which revise marks count toward the spent attempts (#4732, #5472, #5639)."""
import importlib
import json

from revise_support import STEP


def test_4732_a_step_split_of_the_step_with_no_step_added_after_it_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    split = {"event": "step-split", "anchor": STEP, "text": STEP, "added": "1"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), split)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_4732_a_step_split_that_replaced_a_different_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    other = "another step ⟦criterion 9⟧"
    split = {"event": "step-split", "anchor": other, "text": other, "added": "1"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), split)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_5472_revise_marks_recorded_before_an_add_ledger_step_insertion_of_the_same_step_do_not_count_toward_spent(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "add-ledger-step", "step": "- [ ] one thing works ⟦added⟧ ⟦criterion 1⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), dict(mark, attempt="3"), added)))

    assert module.spent(str(tmp_path), STEP, "green") == 0


def test_5472_an_add_ledger_step_insertion_of_a_different_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "add-ledger-step", "step": "- [ ] another step ⟦added⟧ ⟦criterion 9⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), dict(mark, attempt="3"), added)))

    assert module.spent(str(tmp_path), STEP, "green") == 3


def test_5472_a_conductor_step_added_anchor_mark_for_the_same_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "conductor", "step": "- [ ] one thing works ⟦added⟧ ⟦criterion 1⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), dict(mark, attempt="3"), added)))

    assert module.spent(str(tmp_path), STEP, "green") == 3


def test_5472_conductor_green_revise_marks_after_an_add_ledger_step_insertion_of_the_same_step_count_again_toward_spent(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "add-ledger-step", "step": "- [ ] one thing works ⟦added⟧ ⟦criterion 1⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), added, mark, dict(mark, attempt="2"))))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_5639_revise_marks_before_a_passing_replanned_event_naming_the_step_do_not_count_but_a_later_mark_does(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "events.jsonl"
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    replanned = {"event": "replanned", "verdict": "pass", "step": STEP}
    log.write_text("".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), replanned)))

    assert module.spent(str(tmp_path), STEP, "green") == 0

    with log.open("a") as f:
        f.write(json.dumps(dict(mark, attempt="1")) + "\n")
    assert module.spent(str(tmp_path), STEP, "green") == 1


def test_5639_a_replanned_event_naming_the_step_with_verdict_reject_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    replanned = {"event": "replanned", "verdict": "reject", "step": STEP}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), replanned)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_5639_a_passing_replanned_event_naming_another_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    replanned = {"event": "replanned", "verdict": "pass", "step": "another step ⟦criterion 9⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), replanned)))

    assert module.spent(str(tmp_path), STEP, "green") == 2

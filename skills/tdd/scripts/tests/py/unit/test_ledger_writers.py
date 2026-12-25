"""In-process cases for veri/ledger_writers.py, the ledger writers."""
import importlib

import pytest


def test_ledger_writers_tick_ticks_only_the_first_open_step_holding_the_matcher():
    writers = importlib.import_module("veri.ledger_writers")
    text = "- [x] two done\n  - [ ] two\r\n- [ ] two again\n\n"

    assert writers.ledger_tick(text, "two") == (True, "- [x] two done\n  - [x] two\r\n- [ ] two again\n\n")
    assert writers.ledger_tick(text, "done") == (False, text)


def test_ledger_writers_tick_appends_the_refactor_pending_mark_only_when_asked():
    writers = importlib.import_module("veri.ledger_writers")

    assert writers.ledger_tick("- [ ] a\n- [ ] b", "b", pending=True) == (True, "- [ ] a\n- [x] b ⟂ refactor pending")


def test_ledger_writers_tick_line_ticks_the_box_of_a_matched_step_line_and_keeps_the_rest():
    ledger = importlib.import_module("veri.ledger")
    writers = importlib.import_module("veri.ledger_writers")

    for line in ("- [ ] do it ⟂ red done", "  - [ ]", "- [ ] "):
        assert writers.tick_line(ledger.STEP_RE.fullmatch(line)) == line.replace("[ ]", "[x]", 1)


@pytest.mark.parametrize("owed, state", [(False, "done"), (True, "owed")])
def test_ledger_writers_mark_phase_marks_the_first_open_step_holding_the_matcher(owed, state):
    writers = importlib.import_module("veri.ledger_writers")
    step = "move it ⟦phases: expand, migrate⟧"
    text = f"- [x] {step}\n- [ ] {step}\n- [ ] {step}\n"

    assert writers.ledger_mark_phase(text, "move it", "expand", owed=owed) == (
        True, f"- [x] {step}\n- [ ] {step} ⟂ expand {state}\n- [ ] {step}\n")
    assert writers.ledger_mark_phase(text, "absent", "expand", owed=owed) == (False, text)


@pytest.mark.parametrize("phase, message", [
    ("contract-a", "step does not list phase 'contract-a'"),
    ("migrate", "phase 'migrate' is not the step's next phase"),
])
def test_ledger_writers_mark_phase_refuses_a_phase_the_step_does_not_list_or_owe_next(phase, message):
    writers = importlib.import_module("veri.ledger_writers")

    with pytest.raises(ValueError) as refused:
        writers.ledger_mark_phase("- [ ] move it ⟦phases: expand, migrate⟧\n", "move it", phase)

    assert str(refused.value) == message


def test_ledger_writers_mark_surround_short_marks_once_then_answers_none():
    writers = importlib.import_module("veri.ledger_writers")
    text = "- [ ] old code ⟦phases: surround, verify⟧\n"
    marked = "- [ ] old code ⟦phases: surround, verify⟧ ⟂ surround short\n"

    assert writers.ledger_mark_surround_short(text, "old code") == (True, marked)
    assert writers.ledger_mark_surround_short(marked, "old code") == (None, marked)
    assert writers.ledger_mark_surround_short(text, "absent") == (False, text)


def test_ledger_writers_mark_surround_short_refuses_a_step_whose_next_phase_is_not_surround():
    writers = importlib.import_module("veri.ledger_writers")

    with pytest.raises(ValueError) as refused:
        writers.ledger_mark_surround_short("- [ ] old code ⟦phases: seam, surround⟧\n", "old code")

    assert str(refused.value) == "phase 'surround' is not the step's next phase"


def test_ledger_writers_clear_pending_clears_only_the_first_ticked_line_holding_the_matcher():
    writers = importlib.import_module("veri.ledger_writers")
    text = (
        "- [ ] a cog ⟂ refactor pending\n"
        "- [x] a cog ⟂ refactor pending\n"
        "- [X] a cog ⟂ refactor pending\n"
    )

    assert writers.ledger_clear_pending(text, "a cog") == (
        True, "- [ ] a cog ⟂ refactor pending\n- [x] a cog\n- [X] a cog ⟂ refactor pending\n")
    assert writers.ledger_clear_pending(text, "a gear") == (False, text)

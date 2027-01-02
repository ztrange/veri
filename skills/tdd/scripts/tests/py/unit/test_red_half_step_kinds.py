"""In-process cases for the step kinds veri/red_half.py refuses, read from the ledger's marks (#4709)."""
import importlib

import pytest


@pytest.mark.parametrize("kind, mark", [("⟦diff-checked⟧", "⟦diff-checked⟧"), ("⟦go-red⟧", "⟦go-red⟧"),
                                        ("⟦phases:", "⟦phases: expand, migrate⟧"), ("⟦skill-edit⟧", "⟦skill-edit⟧"),
                                        ("⟦fixture-repair⟧", "⟦fixture-repair⟧")])
def test_4709_a_kind_mark_quoted_in_the_prose_is_no_kind_and_one_in_the_trailing_run_is(kind, mark):
    refused = importlib.import_module("veri.red_half").refused

    assert refused("appends a step carrying no `%s` mark ⟦criterion 1⟧" % mark) == []
    assert refused("does the thing %s ⟦criterion 1⟧" % mark) == [kind]


MIXED_LEDGER = ("# Plan for #12\n\n"
                "- [x] re-pin the moved case ⟦diff-checked⟧ ⟦criterion 1⟧\n"
                "- [ ] appends a repair step carrying `⟦branch-repair⟧` and no `⟦diff-checked⟧` ⟦criterion 1⟧\n"
                "- [ ] a plain step ⟦criterion 2⟧\n"
                "- [ ] edit the fixture ⟦diff-checked⟧ ⟦criterion 2⟧\n"
                "- [ ] names `⟦skill-edit⟧`, `⟦fixture-repair⟧` and `⟦phases: expand, migrate⟧` in passing ⟦criterion 3⟧\n"
                "- [ ] ⟦diff-checked⟧ edit the case of the pin on skills/x/test_a.py so its recorded mutation turns it red ⟦added⟧ ⟦criterion 3⟧\n"
                "- [ ] another plain step ⟦criterion 3⟧\n")


def test_4709_refused_and_ledger_steps_agree_on_every_steps_kind_in_a_ledger_mixing_quoted_and_trailing_marks():
    red_half, ledger = importlib.import_module("veri.red_half"), importlib.import_module("veri.ledger")

    for step in ledger.ledger_steps(MIXED_LEDGER):
        kinds = red_half.refused(step.text)
        assert ("⟦diff-checked⟧" in kinds) == (step.kind == "diff-checked"), step.text
        assert [kind for kind in kinds if kind not in ledger.trailing_markers(step.text)] == [], step.text


@pytest.mark.parametrize("step", ["⟦fixture-repair⟧ rebuild the fixture ⟦criterion 1⟧",
                                  "⟦phases: expand, migrate⟧ move the interface ⟦criterion 1⟧",
                                  "⟦go-red⟧ guard ⟦criterion 1⟧", "⟦diff-checked⟧ re-edit a case ⟦criterion 1⟧"])
def test_4709_a_step_that_only_starts_with_a_refused_mark_gets_no_kind(step):
    refused = importlib.import_module("veri.red_half").refused

    assert refused(step) == []


def test_4709_the_leading_skill_edit_form_still_gives_its_kind():
    red_half = importlib.import_module("veri.red_half")

    assert red_half.refused("⟦skill-edit⟧ edit `skills/tdd/SKILL.md` ⟦criterion 1⟧") == ["⟦skill-edit⟧"]

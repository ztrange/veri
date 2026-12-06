"""In-process cases for veri/skill_edit_trace.py, the trace-answer reading of a skill-edit step."""
import importlib


def test_an_id_first_traced_line_with_no_file_and_line_is_no_answer_naming_that_claim_unanswered_5086():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    misses = skill_edit_trace.trace_misses([("ON6", "x")], ["a"], "ON6 TRACED\nS1 NOT-CODE")

    assert misses == ([], ["ON6"], [])


def test_a_traced_line_whose_third_word_is_not_file_and_line_is_no_answer_naming_that_claim_unanswered_5086():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    misses = skill_edit_trace.trace_misses([("ON6", "x")], ["a"], "ON6 TRACED somewhere\nS1 NOT-CODE")

    assert misses == ([], ["ON6"], [])

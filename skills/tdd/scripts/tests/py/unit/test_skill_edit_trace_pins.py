"""Characterization cases for the claim lines veri/skill_edit_trace.py reads out of a trace answer."""
import importlib

import pytest


@pytest.mark.parametrize("line", [
    "TRACED S1 a:1",
    "TRACED   S1   a:1",
    "UNTRACED LY-189 no  code",
    "NOT-CODE S1a",
    "TRACED S1 TRACED",
], ids=["traced", "whitespace-runs-kept", "untraced", "not-code", "claim-word-third"])
def test_a_line_already_opening_with_its_claim_word_is_read_as_written_6632(line):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    answer = skill_edit_trace.trace_answer(line)

    assert answer == [(line, line)]
    assert skill_edit_trace.trace_lines(line) == [line]

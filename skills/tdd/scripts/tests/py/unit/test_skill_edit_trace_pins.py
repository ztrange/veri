"""Characterization cases for the claim lines veri/skill_edit_trace.py reads out of a trace answer."""
import importlib

import pytest


@pytest.mark.parametrize("line, read", [
    ("LY-189 TRACED a:1", "TRACED LY-189 a:1"),
    ("S1a NOT-CODE", "NOT-CODE S1a"),
    ("S1   UNTRACED   no  code", "UNTRACED S1 no code"),
    ("s1\tTRACED\ta:1", "TRACED s1 a:1"),
], ids=["hyphenated-id", "letter-after-the-digit", "whitespace-runs", "lower-case-id-and-tabs"])
def test_an_id_first_claim_line_is_read_with_its_claim_word_first_6632(line, read):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    answer = skill_edit_trace.trace_answer("  " + line + "  ")

    assert answer == [(line, read)]
    assert skill_edit_trace.trace_lines(line) == [read]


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


@pytest.mark.parametrize("line", [
    "1S TRACED a:1",
    "-S1 TRACED a:1",
    "S1- TRACED a:1",
    "S_1 TRACED x",
    "All TRACED claims cite HEAD.",
    "S1 traced a:1",
    "S1",
    "S1 is TRACED a:1",
], ids=["digit-first", "hyphen-first", "hyphen-last", "underscore", "prose", "lower-case-claim-word", "id-alone",
        "claim-word-third"])
def test_any_other_line_is_read_as_no_claim_line_6632(line):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    assert skill_edit_trace.trace_answer(line) == []
    assert skill_edit_trace.trace_lines(line) == []


@pytest.mark.parametrize("claim_id, text, misses", [
    ("LY-189", "LY-189 TRACED a:1", ([], [])),
    ("S1a", "S1a NOT-CODE", ([], [])),
    ("S1", "S1   UNTRACED   no  code", ([], [])),
    ("LY-189", "TRACED LY-189 a:1", ([], [])),
    ("LY-189", "LY-189 TRACED a:1\nNOT-CODE LY-189", (["LY-189"], [])),
    ("1S", "1S TRACED a:1", ([], ["1S"])),
    ("-S1", "-S1 TRACED a:1", ([], ["-S1"])),
    ("S1-", "S1- TRACED a:1", ([], ["S1-"])),
    ("S_1", "S_1 TRACED x", ([], ["S_1"])),
    ("All", "All TRACED claims cite HEAD.", ([], ["All"])),
    ("S1", "S1 traced a:1", ([], ["S1"])),
    ("S1", "S1", ([], ["S1"])),
])
def test_the_misses_of_a_one_claim_answer_6632(claim_id, text, misses):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    assert skill_edit_trace.trace_misses([(claim_id, "x")], [], text) == misses

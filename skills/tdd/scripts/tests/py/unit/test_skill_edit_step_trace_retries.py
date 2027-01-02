"""In-process cases for veri/skill_edit_step.py: what a trace retry is asked and settles."""
import pathlib

import pytest
from skill_edit_step_support import _fake_trace_leaf, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_a_retry_answering_only_the_claim_the_first_answer_left_without_a_line_settles_the_trace_6378(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["NOT-CODE VL110", "NOT-CODE VL111"]
    _fake_trace_leaf(monkeypatch, lambda prompt: answers.pop(0))
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")

    result = skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b")], []))

    assert (result, answers) == ((None, []), [])


def test_a_later_line_for_a_claim_an_earlier_answer_settled_is_ignored_when_the_retry_answers_every_claim_6378(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["NOT-CODE VL110", "UNTRACED VL110 no code paints it\nNOT-CODE VL111"]
    _fake_trace_leaf(monkeypatch, lambda prompt: answers.pop(0))
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")

    result = skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b")], []))

    assert result == (None, [])


def test_a_claim_the_first_answer_gave_two_verdicts_takes_the_line_of_a_retry_answering_only_that_claim_6378(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["NOT-CODE VL110\nTRACED VL111 a.py:1\nNOT-CODE VL111", "NOT-CODE VL111"]
    _fake_trace_leaf(monkeypatch, lambda prompt: answers.pop(0))
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")

    result = skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b")], []))

    assert result == (None, [])


def test_a_second_retry_asks_again_only_for_the_claims_no_earlier_answer_settled_6378(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["NOT-CODE VL110", "NOT-CODE VL111", "NOT-CODE VL112"]
    prompts = []

    def answer(prompt):
        prompts.append(pathlib.Path(prompt).read_text())
        return answers.pop(0)

    _fake_trace_leaf(monkeypatch, answer)
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "2")

    skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b"), ("VL112", "c")], []))

    closing = prompts[2].removeprefix(prompts[0])
    assert ("VL110" in closing, "VL111" in closing, "VL112" in closing) == (False, False, True), closing


def test_the_no_verdict_line_after_the_last_retry_names_only_the_claim_no_answer_gave_a_line_6378(tmp_path, skill_edit, monkeypatch, capsys):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["NOT-CODE VL110", "NOT-CODE VL111"]
    _fake_trace_leaf(monkeypatch, lambda prompt: answers.pop(0))
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")

    result = skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b"), ("VL112", "c")], []))

    err = capsys.readouterr().err
    assert result == (2, [])
    assert ("VL110" in err, "VL111" in err, "VL112" in err) == (False, False, True), err


def test_the_no_verdict_line_after_the_last_retry_names_only_the_open_claim_as_answered_with_two_verdicts_6378(tmp_path, skill_edit, monkeypatch, capsys):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["NOT-CODE VL110", "TRACED VL110 a.py:1\nNOT-CODE VL110\nTRACED VL111 a.py:1\nNOT-CODE VL111"]
    _fake_trace_leaf(monkeypatch, lambda prompt: answers.pop(0))
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")

    result = skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b")], []))

    err = capsys.readouterr().err
    assert result == (2, [])
    assert ("answered with two verdicts: VL111" in err, "VL110" in err) == (True, False), err


def test_an_untraced_row_the_first_answer_settled_is_named_after_a_retry_answering_only_the_other_claim_6378(tmp_path, skill_edit, monkeypatch, capsys):
    skill_edit_step = skill_edit(stubbed=False, trace=False).step
    answers = ["UNTRACED VL110 no code paints it", "NOT-CODE VL111"]
    _fake_trace_leaf(monkeypatch, lambda prompt: answers.pop(0))
    monkeypatch.setattr(skill_edit_step.event, "mark_at", lambda *a, **k: None)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")

    result = skill_edit_step.skill_edit_tracing.traced(skill_edit_step.skill_edit_tracing.TraceRequest("u", [("VL110", "a"), ("VL111", "b")], []))

    err = capsys.readouterr().err
    assert result == (1, [])
    assert "row-untraced" in err and "UNTRACED VL110 no code paints it" in err, err

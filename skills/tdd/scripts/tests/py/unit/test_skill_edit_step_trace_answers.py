"""In-process cases for veri/skill_edit_step.py: trace answers off the grammar and their relaunch."""
import importlib
import json
import re

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_with_one_no_verdict_retry_a_garbage_first_trace_answer_relaunches_the_trace_leaf_once_with_a_relaunch_event_and_a_parseable_second_answer_goes_on_to_the_grade_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    answers = ["no idea, sorry", "TRACED A2 skills/widget.py:12\nNOT-CODE S1"]
    launched = []

    def detach(line, **kw):
        launched.append(line)
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": answers.pop(0)}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    relaunches = [e for e in case.events if e[1] == "relaunch"]
    assert (code, len(launched), len(case.graded)) == (0, 2, 2), (code, out, err)
    assert [list(e[2]) for e in relaunches] == [["cause=no-verdict"]], case.events


def test_a_trace_answer_holding_a_bare_claim_word_line_relaunches_the_trace_leaf_once_and_a_parseable_second_answer_goes_on_5032(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    answers = ["TRACED A2 skills/widget.py:12\nTRACED", "TRACED A2 skills/widget.py:12\nNOT-CODE S1"]
    launched = []

    def detach(line, **kw):
        launched.append(line)
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": answers.pop(0)}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    relaunches = [e for e in case.events if e[1] == "relaunch"]
    assert (code, len(launched), len(case.graded)) == (0, 2, 2), (code, out, err)
    assert [list(e[2]) for e in relaunches] == [["cause=no-verdict"]], case.events


def test_a_trace_answer_holding_a_claim_three_times_relaunches_with_a_prompt_naming_it_once_as_answered_more_than_once_asking_for_exactly_one_line_and_a_once_each_second_answer_goes_on_5032(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    answers = ["TRACED A2 skills/widget.py:12\nTRACED S1 a.py:1\nNOT-CODE S1\nNOT-CODE S1",
               "TRACED A2 skills/widget.py:12\nNOT-CODE S1"]
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / ".tdd" / "verify-trace-rows.prompt").read_text())
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": answers.pop(0)}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    asked = "\n\nYour last answer gave claim S1 more than one line: answer it in exactly one line."
    relaunched = prompts[1] if len(prompts) > 1 else ""
    assert (code, len(prompts), relaunched) == (0, 2, prompts[0] + asked), (code, err, prompts)


def test_a_trace_answer_leaving_a_claim_out_and_answering_an_unknown_one_relaunches_with_a_prompt_naming_both_5032(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    answers = ["TRACED A2 skills/widget.py:12\nNOT-CODE S7",
               "TRACED A2 skills/widget.py:12\nNOT-CODE S1"]
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / ".tdd" / "verify-trace-rows.prompt").read_text())
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": answers.pop(0)}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    first = set(prompts[0].splitlines()) if prompts else set()
    added = [line for p in prompts[1:] for line in p.splitlines() if line not in first]
    named = [claim for claim in ("A2", "S1") if any(re.search(r"\b%s\b" % claim, line) for line in added)]
    assert (code, len(prompts), "S1" in named) == (0, 2, True), (code, err, added)


def test_when_the_retries_run_out_the_no_verdict_line_names_each_repeated_missing_and_unknown_claim_5032(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False,
             "result": "TRACED A2 skills/widget.py:12\nNOT-CODE A2\nNOT-CODE S7"}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    line = next((entry for entry in err.splitlines() if entry.startswith("skill-edit-step.sh: no-verdict:")), "")
    assert (code, [c for c in ("A2", "S1") if re.search(r"\b%s\b" % c, line)]) == (2, ["A2", "S1"]), (code, err)


def test_when_the_retries_run_out_on_a_claim_answered_three_times_the_no_verdict_line_names_it_once_and_no_empty_group_5032(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False,
             "result": "TRACED A2 skills/widget.py:12\nNOT-CODE A2\nNOT-CODE A2\nNOT-CODE S1"}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    line = next((entry for entry in err.splitlines() if entry.startswith("skill-edit-step.sh: no-verdict:")), "")
    ids = re.findall(r"\b(?:A\d+|S\d+)\b", line)
    assert (code, ids) == (2, ["A2"]), (code, err)


def test_a_trace_answer_that_leaves_a_claim_with_no_line_exits_2_naming_no_verdict_and_runs_no_grade_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False,
                        "result": "TRACED A2 skills/widget.py:12"}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "0"})

    assert (code, "no-verdict" in err, len(case.graded)) == (2, True, 1), (code, out, err)


def test_a_trace_answer_that_answers_one_claim_twice_exits_2_naming_no_verdict_not_a_row_untraced_bail_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False,
                        "result": "TRACED A2 skills/widget.py:12\nTRACED S1 skills/widget.py:13\n"
                                  "UNTRACED A2 no code rounds it"}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "0"})

    assert (code, "no-verdict" in err, "row-untraced" in err, len(case.graded)) == (2, True, False, 1), (code, out, err)


def test_an_empty_trace_answer_exits_2_naming_no_verdict_and_runs_no_grade_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text("")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "0"})

    assert (code, "no-verdict" in err, len(case.graded)) == (2, True, 1), (code, out, err)


@pytest.mark.parametrize("traced", ["TRACED A2", "TRACED A2 somewhere in the widget code", "UNTRACED A2"])
def test_a_traced_line_without_a_file_and_line_or_any_other_line_off_the_grammar_exits_2_naming_no_verdict_and_runs_no_grade_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes, traced):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False,
                        "result": traced + "\nNOT-CODE S1"}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "0"})

    assert (code, "no-verdict" in err, len(case.graded)) == (2, True, 1), (code, out, err)


def test_a_trace_answer_with_prose_lines_around_one_valid_line_per_claim_is_read_as_those_lines_and_goes_on_to_the_grade_5006(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    real = dict(vars(importlib.import_module("veri.skill_edit_step")))

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False,
                        "result": "Every claim is judged by the code below. No script makes that judgment.\n\n"
                                  "TRACED A2 skills/widget.py:12\nno idea, sorry\nNOT-CODE S1"}) + "\n")
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    for name, stub in list(vars(case.step).items()):
        if name in real and real[name] is not stub and callable(stub) and not getattr(stub, "__closure__", True):
            monkeypatch.setattr(case.step, name, real[name])
    fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                            "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "0"})

    assert (code, "no-verdict" in err, len(case.graded)) == (0, False, 2), (code, out, err)

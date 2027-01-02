"""In-process cases for veri/skill_edit_step.py: id-first trace answers."""
import json
import re

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_an_id_first_trace_answer_of_one_line_per_asked_claim_is_read_as_those_claims_answered_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False,
             "result": "A2 TRACED skills/widget.py:12\nS1 NOT-CODE"}) + "\n")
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

    assert (code, len(case.graded), "no-verdict" in err) == (0, 2, False), (code, out, err)


def test_an_id_first_trace_answer_whose_traced_line_has_no_file_and_line_is_no_answer_naming_that_claim_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False,
             "result": "A2 TRACED skills/widget.py:12\nS1 TRACED somewhere"}) + "\n")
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
    assert (code, bool(re.search(r"\bS1\b", line))) == (2, True), (code, err)


def _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, answers):
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / ".tdd" / "verify-trace-rows.prompt").read_text())
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False, "result": answers[min(len(prompts), len(answers)) - 1]})
            + "\n")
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
    return case, prompts


def test_an_unasked_id_on_two_claim_word_lines_is_never_named_as_a_claim_answered_more_than_once_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED A2 skills/widget.py:12\nNOT-CODE S1\nNOT-CODE fits the row\nNOT-CODE fits the other row"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    assert (code, len(prompts), len(case.graded), "no-verdict" in err) == (0, 1, 2, False), (code, out, err)
    assert not any("gave claim fits" in p for p in prompts), prompts
    assert not re.search(r"fits.*answered more than once|answered more than once.*fits", err), err


def test_an_id_first_answer_leaving_an_asked_claim_out_ends_the_step_no_verdict_exit_2_naming_that_claim_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "A2 TRACED skills/widget.py:12"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    line = next((entry for entry in err.splitlines() if entry.startswith("skill-edit-step.sh: no-verdict:")), "")
    assert (code, line) == (2, "skill-edit-step.sh: no-verdict: the verify-trace-rows leaf's answer is not one line per"
                               " claim; no line: S1"), (code, err)


def test_an_id_first_answer_giving_an_asked_claim_two_lines_ends_the_step_no_verdict_exit_2_naming_that_claim_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "A2 TRACED skills/widget.py:12\nS1 NOT-CODE\nS1 TRACED skills/widget.py:13"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    line = next((entry for entry in err.splitlines() if entry.startswith("skill-edit-step.sh: no-verdict:")), "")
    assert (code, bool(re.search(r"\bS1\b", line))) == (2, True), (code, err)


@pytest.mark.parametrize("prose", ["All TRACED claims cite HEAD.", "The NOT-CODE claims are prose."])
def test_a_prose_line_whose_second_word_is_a_claim_word_and_first_no_claim_id_is_ignored_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes, prose):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED A2 skills/widget.py:12\n" + prose + "\nNOT-CODE S1"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "0"})

    assert (code, len(prompts), "no-verdict" in err, len(case.graded)) == (0, 1, False, 2), (code, out, err)


def test_a_claim_word_line_naming_an_id_never_asked_beside_one_line_per_asked_claim_goes_on_with_no_relaunch_5594(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED lines cover this.\nTRACED A2 skills/widget.py:12\nNOT-CODE S1"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    assert (code, len(prompts), "no-verdict" in err) == (0, 1, False), (code, out, err)


def test_an_asked_claim_answered_by_two_lines_of_the_same_claim_word_is_read_once_with_no_relaunch_5594(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED A2 skills/widget.py:12\nNOT-CODE S1\nNOT-CODE S1"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    assert (code, len(prompts), "no-verdict" in err) == (0, 1, False), (code, out, err)


@pytest.mark.parametrize("pair", ["TRACED S1 f.py:1\nUNTRACED S1 junk", "S1 TRACED f.py:1\nS1 UNTRACED junk"])
def test_an_asked_claim_given_one_well_formed_and_one_malformed_line_is_named_answered_more_than_once_5066(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes, pair):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED A2 skills/widget.py:12\n" + pair])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    line = next((entry for entry in err.splitlines() if entry.startswith("skill-edit-step.sh: no-verdict:")), "")
    assert (code, bool(re.search(r"\bS1\b", line))) == (2, True), (code, err)


def test_an_asked_claim_answered_with_two_different_claim_words_exits_2_naming_it_answered_with_two_verdicts_5594(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED A2 skills/widget.py:12\nUNTRACED S1 no code\nNOT-CODE S1"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_NO_VERDICT_RETRIES": "1"})

    line = next((entry for entry in err.splitlines() if entry.startswith("skill-edit-step.sh: no-verdict:")), "")
    assert (code, len(prompts), "answered with two verdicts: S1" in line) == (2, 2, True), (code, len(prompts), err)


def test_an_asked_claim_answered_by_untraced_lines_is_read_once_from_its_first_well_formed_line_with_no_relaunch_5594(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case, prompts = _trace_cli_case_5066(tmp_path, monkeypatch, skill_edit, fake_processes, [
        "TRACED A2 skills/widget.py:12\nUNTRACED S1\nUNTRACED S1 no code paints it\nUNTRACED S1 no code paints it",
        "TRACED A2 skills/widget.py:12\nNOT-CODE S1"])

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"],
                             env={"VERI_NO_VERDICT_RETRIES": "0", "VERI_SKILL_EDIT_BUDGET": "3"})

    reasons = [a[2] for a in case.launched]
    assert (code, "no-verdict" in err, len(reasons)) == (0, False, 2), (code, out, err, reasons)
    assert reasons[1].count("UNTRACED S1 no code paints it") == 1, reasons

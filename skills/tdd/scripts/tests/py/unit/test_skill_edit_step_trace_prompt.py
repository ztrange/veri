"""In-process cases for veri/skill_edit_step.py: the trace prompt, its leaf and an untraced claim."""
import json
import pathlib
import re

import pytest
from skill_edit_step_support import UNIT_TEXT, _fake_trace_leaf, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_the_trace_prompt_carries_a_claim_line_for_each_row_apply_added_or_changed_and_none_for_a_row_it_left_unchanged_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / fake.argvs[-1][-1]).read_text())
        return 0, "", ""

    case = skill_edit(
        trace=False, listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n"
        "| A4 | The widget is light. | weight |\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2<reword> | The widget is square. | corners |\n"
        "| A3 | The widget is shiny. | gloss |\n",
        grade=(0, ""))
    fake = fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                                   "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["--added", "square A2, add A3", "issue.md", "unit.md"])

    claims = [line for p in prompts for line in p.splitlines() if line.startswith("CLAIM A")]
    assert claims == ["CLAIM A2 The widget is square.", "CLAIM A3 The widget is shiny."], (code, out, err, prompts)


def test_the_trace_prompt_carries_a_claim_line_for_each_sentence_the_units_diff_added_or_changed_and_none_for_one_it_left_unchanged_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / fake.argvs[-1][-1]).read_text())
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue. It has four legs.\n",
        grade=[(1, "A1: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It has three legs. It hums.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake = fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                                   "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"])

    claims = [line for p in prompts for line in p.splitlines() if line.startswith("CLAIM S")]
    assert claims == ["CLAIM S1 It has three legs.", "CLAIM S2 It hums."], (code, out, err, prompts)


def test_the_trace_prompt_carries_neither_the_step_text_nor_the_author_report(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / fake.argvs[-1][-1]).read_text())
        return 0, "", ""

    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue. It has three legs.\n")
        (tmp_path / ".tdd").mkdir(exist_ok=True)
        (tmp_path / ".tdd" / "author-skill-edit-1.log").write_text(
            json.dumps({"type": "result", "result": "AUTHOR-REPORT-QUOKKA: I made the widget three-legged."}) + "\n")
        print("AUTHOR-REPORT-QUOKKA: I made the widget three-legged.")
        return 0

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue. It has four legs.\n",
        grade=[(0, "")],
        author=author,
        guard=lambda unit, base, pins: [])
    fake = fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                                   "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["--change", "STEP-TEXT-ZEBRA give the widget three legs", "issue.md", "unit.md"])

    assert prompts and "CLAIM S1 It has three legs." in prompts[0], (code, out, err, prompts)
    assert not [p for p in prompts if "STEP-TEXT-ZEBRA" in p or "AUTHOR-REPORT-QUOKKA" in p], prompts


def test_the_trace_prompt_names_the_unit_the_step_edits_in_place_of_every_unit_placeholder_4980(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prompts = []

    def detach(line, **kw):
        prompts.append((tmp_path / fake.argvs[-1][-1]).read_text())
        return 0, "", ""

    case = skill_edit(
        trace=False, unit="The widget is painted a deep blue. It has four legs.\n",
        grade=[(1, "A1: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It has three legs.\n") and 0,
        guard=lambda unit, base, pins: [])
    fake = fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                                   "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"])

    assert prompts and [p.count("`unit.md`") for p in prompts] == [2] * len(prompts), (code, out, err, prompts)
    assert not [p for p in prompts if "{{UNIT}}" in p], prompts


@pytest.mark.parametrize("answer", [
    "TRACED A2 skills/widget.py:12\nTRACED S1 skills/widget.py:30",
    "TRACED A2 skills/widget.py:12\nNOT-CODE S1",
])
def test_a_trace_answer_of_traced_lines_for_every_claim_or_a_mix_with_not_code_goes_on_to_the_grade_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes, answer):

    def detach(line, **kw):
        (tmp_path / ".tdd" / "verify-trace-rows.log").write_text(
            json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": answer}) + "\n")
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

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"])

    assert (code, len(case.graded)) == (0, 2), (code, out, err)


def test_an_untraced_sentence_sends_the_step_back_to_the_author_with_that_line_among_its_reasons_spending_one_attempt_and_running_no_grade_on_it_4759(tmp_path, monkeypatch, skill_edit, run_cli):
    case = skill_edit(
        unit="The widget is painted a deep blue.\n",
        grade=[(1, "A1: FAIL - no\n"), (0, "")],
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    case.untraced = [{"S1": "no code makes the widget round"}, {}]

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "3"})

    reasons = [a[2] for a in case.launched]
    assert (code, len(case.launched), len(case.graded)) == (0, 2, 2), (code, out, err, reasons)
    assert "UNTRACED S1 no code makes the widget round" in reasons[1], reasons


def test_an_untraced_sentence_on_the_last_attempt_of_the_budget_launches_no_further_author_and_exits_1_with_the_units_files_restored_4759(tmp_path, monkeypatch, skill_edit, run_cli):
    case = skill_edit(
        unit="The widget is painted a deep blue.\n",
        author=lambda *a: (tmp_path / "unit.md").write_text(
            "The widget is painted a deep blue. It is round.\n") and 0,
        guard=lambda unit, base, pins: [])
    before = {name: (tmp_path / name).read_bytes() for name in ("unit.md", "REQUIREMENTS.md")}
    case.untraced = [{"S1": "no code makes the widget round"}]

    code, out, err = run_cli(case.step, ["issue.md", "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "2"})

    after = {name: (tmp_path / name).read_bytes() for name in before}
    assert (code, len(case.launched), len(case.graded)) == (1, 2, 1), (code, out, err)
    assert after == before


def test_an_untraced_row_after_the_author_exits_1_with_the_unit_its_rows_and_the_pin_file_the_author_edited_restored_4759(tmp_path, monkeypatch, skill_edit, run_cli):
    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue. It is round.\n")
        (tmp_path / "pin.md").write_text("pinned: The widget is painted a deep blue. It is round.\n")
        return 0

    case = skill_edit(
        unit="The widget is painted a deep blue.\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        author=author, guard=lambda unit, base, pins: [])
    (tmp_path / "pin.md").write_text("pinned: The widget is painted a deep blue.\n")
    before = {name: (tmp_path / name).read_bytes() for name in ("unit.md", "REQUIREMENTS.md", "pin.md")}
    case.untraced = [{"A2": "no code makes the widget blue"}]

    code, out, err = run_cli(case.step, ["issue.md", "unit.md", "pin.md"])

    after = {name: (tmp_path / name).read_bytes() for name in before}
    assert (code, "row-untraced" in err, len(case.launched)) == (1, True, 1), (code, out, err)
    assert after == before


def test_an_untraced_row_on_the_added_path_that_runs_no_author_exits_1_with_the_rows_apply_added_removed_4759(tmp_path, monkeypatch, skill_edit, run_cli):
    case = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=(0, ""))
    before = {name: (tmp_path / name).read_bytes() for name in ("unit.md", "REQUIREMENTS.md")}
    case.untraced = [{"A2": "no code makes the widget round"}]

    code, out, err = run_cli(case.step, ["--added", "add A2", "issue.md", "unit.md"])

    after = {name: (tmp_path / name).read_bytes() for name in before}
    assert (code, "row-untraced" in err, len(case.launched), len(case.graded)) == (1, True, 0, 0), (code, out, err)
    assert after == before


def test_the_verify_trace_rows_leaf_is_launched_as_detach_leaf_sh_supervise_sh_verify_trace_rows_run_leaf_sh_4759(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    launches = []

    def detach(line, **kw):
        launches.append([a.rsplit("/", 1)[-1] for a in map(str, fake.argvs[-1])])
        return 0, "", ""

    case = skill_edit(
        trace=False, listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        grade=(0, ""))
    fake = fake_processes.answers({"stop-requested.sh": (3, "", ""), "detach-leaf.sh": detach,
                                   "wait-leaf.sh": (0, "", "")})

    code, out, err = run_cli(case.step, ["--added", "add A2", "issue.md", "unit.md"])

    assert [argv[:4] for argv in launches] == [["detach-leaf.sh", "supervise.sh", "verify-trace-rows", "run-leaf.sh"]], (
        code, out, err, launches)


def test_the_trace_is_asked_no_sentence_of_a_moved_requirements_table_the_author_puts_back_6665(
        tmp_path, monkeypatch, skill_edit, run_cli):
    unit = tmp_path / "unit.md"
    table = ("## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n"
             "| A1 | The widget is blue. | because |\n")
    asked = []

    def author(*a):
        unit.write_text(unit.read_text().replace("deep blue", "bright blue") + "\n" + table)
        return 0

    def trace(prompt):
        claims = re.findall(r"^CLAIM (\S+) (.*)", pathlib.Path(prompt).read_text(), re.M)
        asked.extend(text for claim_id, text in claims if claim_id.startswith("S"))
        return "\n".join("TRACED %s skills/widget.py:1" % claim_id for claim_id, _ in claims)

    case = skill_edit(unit=UNIT_TEXT + "\n" + table, listing=None, grade=(0, ""), author=author,
                      guard=lambda unit, base, pins: [], trace=False)
    _fake_trace_leaf(monkeypatch, trace)

    code, out, err = run_cli(case.step, ["--change", "brighten the widget", str(tmp_path / "issue.md"), "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert (code, asked) == (0, ["The widget is painted a bright blue."]), (code, out, err)

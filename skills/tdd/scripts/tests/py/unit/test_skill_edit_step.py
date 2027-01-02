"""In-process cases for veri/skill_edit_step.py, the module skill-edit-step.sh is a shim over."""
import importlib

import pytest
from skill_edit_step_support import _git_ok, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_apply_adds_the_issue_rows_the_units_list_lacks_at_its_end_and_no_row_the_issue_does_not_state(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n\n"
        "## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B1 | Other. | o |\n",
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A3 | The widget is shiny. | gloss |\n\n"
        "### other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B2 | Not ours. | n |\n",
        stubbed=False).step
    (tmp_path / "other.md").write_text("Other unit.\n")
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    ids = [row.split("\t")[0] for row in requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "unit.md").splitlines()]
    assert ids == ["A1", "A2", "A3"], ids


def test_apply_rewords_a_row_the_list_already_holds_in_place_keeping_its_id_and_position(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n"
        "| A3 | The widget is shiny. | gloss |\n",
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | The widget is square. | corners |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| A")]
    assert rows == [
        "| A1 | The widget is blue. | because |",
        "| A2 | The widget is square. | corners |",
        "| A3 | The widget is shiny. | gloss |",
    ], rows


def test_apply_rewords_in_place_a_row_whose_id_cell_is_id_reword_writing_the_id_bare_3320(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n"
        "| A3 | The widget is shiny. | gloss |\n",
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2<reword> | The widget is square. | corners |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| A")]
    assert rows == [
        "| A1 | The widget is blue. | because |",
        "| A2 | The widget is square. | corners |",
        "| A3 | The widget is shiny. | gloss |",
    ], rows


def test_apply_drops_the_row_an_issue_marks_dropped_and_renumbers_no_other_row(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n"
        "| A3 | The widget is shiny. | gloss |\n",
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | (dropped) | no longer wanted |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| A")]
    assert rows == [
        "| A1 | The widget is blue. | because |",
        "| A3 | The widget is shiny. | gloss |",
    ], rows


def test_apply_run_a_second_time_after_dropping_a_row_appends_no_dropped_row_leaving_the_list_byte_identical_5099(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n"
        "| A3 | The widget is shiny. | gloss |\n",
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2<reword> | (dropped) | Moved. |\n",
        stubbed=False).step
    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")
    after_first = (tmp_path / "REQUIREMENTS.md").read_text()
    rows = [line for line in after_first.splitlines() if line.startswith("| A")]
    assert rows == ["| A1 | The widget is blue. | because |", "| A3 | The widget is shiny. | gloss |"], rows

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    assert (tmp_path / "REQUIREMENTS.md").read_text() == after_first


def test_apply_run_a_second_time_after_dropping_every_row_of_a_claimed_unit_leaves_the_list_byte_identical_5099(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | (dropped) | Moved. |\n"
        "| A2<reword> | (dropped) | Moved. |\n",
        stubbed=False).step
    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")
    after_first = (tmp_path / "REQUIREMENTS.md").read_text()
    assert "A1" not in after_first and "A2" not in after_first

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    assert (tmp_path / "REQUIREMENTS.md").read_text() == after_first


def test_apply_on_an_unclaimed_unit_writes_no_row_for_a_dropped_id_it_never_held_and_still_writes_the_other_rows_5099(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit="The widget is painted a deep blue.\n", listing=None,
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| Z9<reword> | (dropped) | Moved. |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("|")]
    assert rows[2:] == ["| A1 | The widget is blue. | because |"], rows


def test_apply_twice_on_an_unclaimed_unit_with_only_dropped_rows_it_never_held_leaves_the_list_byte_identical_5099(tmp_path, skill_edit):
    original = "## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B1 | Other. | o |\n"
    skill_edit_step = skill_edit(
        listing=original,
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| Z8<reword> | (dropped) | Moved. |\n"
        "| Z9 | (dropped) | Moved. |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")
    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    assert (tmp_path / "REQUIREMENTS.md").read_text() == original


def test_apply_creating_a_new_unit_writes_no_row_for_a_dropped_id_it_never_held_and_still_writes_the_other_rows_5099(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### unit.md (new)\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| Z9<reword> | (dropped) | Moved. |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("|")]
    assert rows[2:] == ["| A1 | The widget is blue. | because |"], rows


def test_apply_leaves_the_list_byte_for_byte_when_the_issue_has_no_requirements_section_or_none_for_the_unit(tmp_path, skill_edit):
    skill_edit_step = skill_edit(listing=None, issue=None, stubbed=False).step
    (tmp_path / "other.md").write_text("Other unit.\n")
    original = (
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n\n"
        "## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B1 | Other. | o |\n")
    bodies = [
        "## Problem\n\nNothing stated here.\n",
        "## Requirements\n\n### other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B2 | Not ours. | n |\n",
    ]
    for body in bodies:
        (tmp_path / "REQUIREMENTS.md").write_bytes(original.encode())
        (tmp_path / "issue.md").write_text(body)

        skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

        assert (tmp_path / "REQUIREMENTS.md").read_bytes() == original.encode(), body


def test_apply_creates_a_new_unit_empty_and_its_section_in_a_requirements_list_it_creates(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### unit.md (new)\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    assert (tmp_path / "unit.md").read_bytes() == b""
    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("|")]
    assert rows[2:] == [
        "| A1 | The widget is blue. | because |",
        "| A2 | The widget is round. | shape |",
    ], rows
    assert "## unit.md" in (tmp_path / "REQUIREMENTS.md").read_text().splitlines()


def test_apply_keeps_the_sections_of_an_existing_requirements_list_when_it_creates_a_new_unit(tmp_path, skill_edit):
    other = ("## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
             "| B1 | The gadget hums. | sound |\n")
    skill_edit_step = skill_edit(
        unit=None, listing=other,
        issue="## Requirements\n\n### unit.md (new)\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    text = (tmp_path / "REQUIREMENTS.md").read_text()
    assert text.startswith(other), text
    assert "## unit.md" in text.splitlines(), text
    assert "| A1 | The widget is blue. | because |" in text.splitlines(), text


def test_a_veri_skill_edit_budget_that_is_not_a_whole_number_of_at_least_one_exits_2_before_any_grading_or_launch_and_the_shim_header_names_it(tmp_path, skill_edit, run_cli):
    from conftest import SCRIPTS
    calls = []
    skill_edit_step = skill_edit(
        grade=lambda *a: calls.append("grade") or (1, "A1: FAIL - no\n"),
        author=lambda *a: calls.append("author") or 0,
        guard=lambda unit, base, pins: calls.append("guard") or [],
        run=lambda cmd, **kw: calls.append(" ".join(cmd[:2])) or _git_ok(cmd)).step

    codes = {}
    for budget in ["", "0", "-1", "two", "1.5"]:
        codes[budget] = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"],
                                env={"VERI_SKILL_EDIT_BUDGET": budget})[0]

    header = (SCRIPTS / "skill-edit-step.sh").read_text().split("exec ")[0]
    assert (codes, calls, "VERI_SKILL_EDIT_BUDGET" in header) \
        == ({b: 2 for b in ["", "0", "-1", "two", "1.5"]}, [], True), (codes, calls)


def test_a_guard_exit_2_exits_the_step_2_signing_nothing_and_committing_nothing(tmp_path, skill_edit, run_cli):
    def refuse_the_base(unit, base, pins):
        raise skill_edit_step.skill_edit_guard.Refusal("skill-edit-guard.sh: %s is not a commit" % base)

    case = skill_edit(grade=[(1, "A1: FAIL - no\n"), (0, "")], guard=refuse_the_base)
    skill_edit_step = case.step

    code = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])[0]

    gits = [c[:2] for c in case.commands]
    assert (code, [g for g in gits if g[1] in ("add", "commit")], (tmp_path / "GRADED").exists()) == (2, [], False), (code, gits)


def test_the_author_attempts_follow_veri_skill_edit_budget_alone_whatever_the_other_five_budgets_say(tmp_path, skill_edit, run_cli):
    case = skill_edit(guard=lambda unit, base, pins: [])
    others = {"REVISE_BUDGET": "7", "VERI_STUCK_RETRIES": "8", "VERI_NO_VERDICT_RETRIES": "9",
              "VERI_REFACTOR_BUDGET": "10", "VERI_STEP_GROWTH": "11"}

    code = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"],
                   env={**others, "VERI_SKILL_EDIT_BUDGET": "2"})[0]

    authors = case.launched
    assert (code, len(authors)) == (1, 2), (code, len(authors))

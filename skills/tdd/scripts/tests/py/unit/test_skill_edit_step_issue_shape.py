"""In-process cases for veri/skill_edit_step.py: the shape of an issue's requirements section."""
import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_an_issue_with_rows_under_a_unit_heading_outside_requirements_exits_2_naming_the_unit_leaving_list_unit_and_graded_unchanged_2856(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| PL3 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(
        listing=original,
        issue="## Requirements\n\n### other.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| OT1 | Other is prose. | because |\n\n"
        "## unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| PL4 | The widget is shiny. | gloss |\n",
        grade=(0, "")).step
    (tmp_path / "other.md").write_text("Other prose.\n")

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "unit.md" in err and "not under ## Requirements" in err,
            (tmp_path / "REQUIREMENTS.md").read_text(), (tmp_path / "unit.md").read_text(),
            (tmp_path / "GRADED").exists()) == (
        2, True, original, "The widget is painted a deep blue.\n", False), (code, err)


def test_an_issue_with_a_requirements_row_under_no_unit_heading_exits_2_naming_the_problem_leaving_list_unit_and_graded_unchanged_2856(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| PL3 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(
        listing=original,
        issue="## Requirements\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| PL4 | The widget is shiny. | gloss |\n",
        grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "under no ### unit heading" in err,
            (tmp_path / "REQUIREMENTS.md").read_text(), (tmp_path / "unit.md").read_text(),
            (tmp_path / "GRADED").exists()) == (
        2, True, original, "The widget is painted a deep blue.\n", False), (code, err)


def test_an_issue_with_a_requirements_section_but_no_heading_for_the_stepped_unit_exits_2_naming_the_unit_leaving_list_unit_and_graded_unchanged_2856(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| PL3 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(
        listing=original,
        issue="## Requirements\n\n### other.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| OT1 | Other is prose. | because |\n",
        grade=(0, "")).step
    (tmp_path / "other.md").write_text("Other prose.\n")

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "unit.md" in err,
            (tmp_path / "REQUIREMENTS.md").read_text(), (tmp_path / "unit.md").read_text(),
            (tmp_path / "GRADED").exists()) == (
        2, True, original, "The widget is painted a deep blue.\n", False), (code, err)


def test_a_well_formed_unit_heading_under_requirements_keeps_the_step_exiting_0_with_its_rows_applied_and_an_author_attempt_passed_2856(tmp_path, skill_edit, run_cli):
    case = skill_edit(
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | The widget is round. | because |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")], guard=lambda unit, base, pins: [])

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    launched = case.launched
    assert (code, len(launched), "A2" in (tmp_path / "REQUIREMENTS.md").read_text()) == (0, 1, True), (code, err, launched)


def test_a_change_only_step_on_an_issue_with_no_requirements_section_keeps_exiting_0_2856(tmp_path, skill_edit, run_cli):
    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
        return 0

    case = skill_edit(unit="The widget is painted a deep blue.\n- a merge is in flight;\n", grade=(0, ""),
                      author=author, guard=lambda unit, base, pins: [])

    code, out, err = run_cli(case.step, ["--change", "delete the bullet", str(tmp_path / "issue.md"), "unit.md"])

    launched = case.launched
    assert (code, len(launched)) == (0, 1), (code, err, launched)


def test_an_as_is_marker_under_a_unit_heading_changes_neither_the_rows_nor_the_unit_apply_reads_2462(tmp_path, skill_edit):
    skill_edit_step = skill_edit(unit=None, listing=None, issue=None, stubbed=False).step
    table =("| ID | Requirement | Why |\n|---|---|---|\n"
             "| A1 | The widget is blue. | because |\n"
             "| A2 | The widget is square. | corners |\n")
    plain = "## Requirements\n\n### unit.md\n\n" + table
    marked = ("## Requirements\n\n### unit.md\n\n"
              "As is: these rows describe the unit's current text.\n\n" + table)
    (tmp_path / "plain.md").write_text(plain)
    (tmp_path / "marked.md").write_text(marked)

    rows = ["| A1 | The widget is blue. | because |", "| A2 | The widget is square. | corners |"]
    assert skill_edit_step.unit_rows(str(tmp_path / "marked.md"), "unit.md") == rows
    assert skill_edit_step.unit_rows(str(tmp_path / "plain.md"), "unit.md") == rows

    expected = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| A1 | The widget is blue. | because |\n"
                "| A2 | The widget is square. | corners |\n",
                "The widget is painted a deep blue.\n")
    for name in ("plain.md", "marked.md"):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
        (tmp_path / "REQUIREMENTS.md").write_text(
            "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
        skill_edit_step.apply(str(tmp_path / name), "unit.md")
        assert ((tmp_path / "REQUIREMENTS.md").read_text(), (tmp_path / "unit.md").read_text()) == expected


def test_a_requirements_table_without_its_header_and_separator_exits_2_naming_the_unit_and_header_before_any_author_while_the_same_row_under_a_header_is_applied_3445(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| M9 | The widget is blue. | because |\n")
    case = skill_edit(listing=original, issue=None, grade=(0, ""))
    skill_edit_step, authors = case.step, case.launched

    (tmp_path / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| M9<reword> | new text | why |\n")
    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "unit.md" in err and "header" in err, authors,
            (tmp_path / "REQUIREMENTS.md").read_text()) == (2, True, [], original), (code, err)

    (tmp_path / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| M9<reword> | new text | why |\n")
    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code != 2, "| M9 | new text | why |" in (tmp_path / "REQUIREMENTS.md").read_text()) == (True, True), (code, err)


def test_a_requirements_table_with_the_header_line_but_a_missing_or_wrong_separator_exits_2_naming_the_unit_before_any_author_while_the_correct_separator_is_accepted_3445(tmp_path, skill_edit, run_cli):
    row = "| A2 | The widget is round. | because |\n"
    head = "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n"
    case = skill_edit(listing=None, issue=None, grade=(1, "A2: FAIL - no\n"), author=1,
                      guard=lambda unit, base, pins: [])
    skill_edit_step, launched = case.step, case.launched

    outcomes = {}
    for name, separator in (("short", "|--|--|\n"), ("none", ""), ("correct", "|---|---|---|\n")):
        launched.clear()
        (tmp_path / "issue.md").write_text(head + separator + row)
        code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])
        outcomes[name] = (code == 2 and "unit.md" in err, len(launched) > 0)

    assert outcomes == {"short": (True, False), "none": (True, False), "correct": (False, True)}, outcomes


def test_a_requirements_table_with_the_separator_line_but_a_wrong_header_line_exits_2_naming_the_unit_before_any_author_while_the_exact_header_is_accepted_3445(tmp_path, skill_edit, run_cli):
    row = "| A2 | The widget is round. | because |\n"
    case = skill_edit(listing=None, issue=None, grade=(1, "A2: FAIL - no\n"), author=1,
                      guard=lambda unit, base, pins: [])
    skill_edit_step, launched = case.step, case.launched

    outcomes = {}
    for name, header in (("wrong", "| A | B | C |\n"), ("exact", "| ID | Requirement | Why |\n")):
        launched.clear()
        (tmp_path / "issue.md").write_text(
            "## Requirements\n\n### unit.md\n\n" + header + "|---|---|---|\n" + row)
        code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])
        outcomes[name] = (code == 2 and "unit.md" in err, len(launched) > 0)

    assert outcomes == {"wrong": (True, False), "exact": (False, True)}, outcomes

"""In-process cases for veri/skill_edit_step.py: the number a prefix-next row is given."""
import importlib

import pytest
from skill_edit_step_support import UNIT_TEXT, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def _next_case_2262(skill_edit, list_rows, issue_rows, heading="unit.md"):
    """A unit, its list holding list_rows (None: no list), and an issue stating issue_rows under heading.

    A heading ending " (new)" names a unit that does not exist yet, so no unit.md is written.
    """
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    return skill_edit(
        unit=None if heading.endswith(" (new)") else UNIT_TEXT,
        listing=None if list_rows is None else "## unit.md\n\n" + table + "".join(r + "\n" for r in list_rows),
        issue="## Requirements\n\n### %s\n\n" % heading + table + "".join(r + "\n" for r in issue_rows),
        stubbed=False).step


def test_apply_gives_a_prefix_next_row_the_next_free_number_for_its_prefix_and_copies_a_numbered_row_as_is_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PL3 | The widget is blue. | because |",
         "| PL7 | The widget is round. | shape |",
         "| CY9 | The widget is old. | age |"],
        ["| PL<next> | The widget is shiny. | gloss |",
         "| CY12 | The widget is heavy. | weight |"])
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    ids = [row.split("\t")[0] for row in requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "unit.md").splitlines()]
    assert ids == ["PL3", "PL7", "CY9", "PL8", "CY12"], ids


def test_apply_numbers_a_prefix_next_row_above_the_highest_id_of_its_prefix_in_any_section_of_the_list_5151(tmp_path, skill_edit):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    skill_edit_step = skill_edit(
        unit=None,
        listing="## a.md\n\n" + table + "| EV182 | x | y |\n\n## a.md#H\n\n" + table + "| EV183 | p | q |\n",
        issue="## Requirements\n\n### a.md\n\n" + table + "| EV<next> | new | why |\n",
        stubbed=False).step
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "a.md")

    ids = [row.split("\t")[0] for row in requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "a.md").splitlines()]
    assert ids == ["EV182", "EV184"], ids


def test_apply_numbers_an_unclaimed_units_prefix_next_row_above_the_highest_id_of_its_prefix_in_another_section_5151(tmp_path, skill_edit):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    skill_edit_step = skill_edit(
        unit=None,
        listing="## a.md\n\n" + table + "| EV183 | x | y |\n",
        issue="## Requirements\n\n### b.md\n\n" + table + "| EV<next> | new | why |\n",
        stubbed=False).step
    (tmp_path / "b.md").write_text("Body.\n")
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "b.md")

    ids = [row.split("\t")[0] for row in requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "b.md").splitlines()]
    assert ids == ["EV184"], ids


def test_apply_numbers_two_next_rows_of_one_prefix_in_issue_order_as_max_plus_1_then_max_plus_2_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PL3 | The widget is blue. | because |",
         "| PL7 | The widget is round. | shape |"],
        ["| PL<next> | The widget is shiny. | gloss |",
         "| PL<next> | The widget is heavy. | weight |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PL")]
    assert [row.split(" | ")[0] for row in rows] == ["| PL3", "| PL7", "| PL8", "| PL9"], rows
    assert ["shiny" in rows[2], "heavy" in rows[3]] == [True, True], rows


def test_apply_numbers_a_prefix_next_row_1_when_the_list_holds_no_row_of_that_prefix_including_a_list_it_creates_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        None,
        ["| PL<next> | The widget is shiny. | gloss |"],
        heading="unit.md (new)")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("|")]
    assert rows[2:] == ["| PL1 | The widget is shiny. | gloss |"], rows


def test_apply_numbers_a_prefix_next_row_1_when_the_unit_exists_but_no_requirements_list_claims_it_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        None,
        ["| PL<next> | The widget is shiny. | gloss |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("|")]
    assert rows[2:] == ["| PL1 | The widget is shiny. | gloss |"], rows


def test_apply_numbers_a_prefix_next_row_past_the_max_over_the_lists_ids_and_the_issues_own_explicit_ids_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PL5 | The widget is blue. | because |"],
        ["| PL<next> | The widget is shiny. | gloss |",
         "| PL7 | The widget is heavy. | weight |"])
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    ids = [row.split("\t")[0] for row in requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "unit.md").splitlines()]
    assert ids == ["PL5", "PL8", "PL7"], ids


def test_apply_still_rewords_a_list_row_when_the_issue_states_its_explicit_id_beside_a_prefix_next_row_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PL5 | The widget is blue. | because |"],
        ["| PL<next> | The widget is shiny. | gloss |",
         "| PL5 | The widget is deep blue. | because |"])
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "unit.md").splitlines()
    assert rows == ["PL5\tThe widget is deep blue.", "PL6\tThe widget is shiny."], rows


def test_apply_writes_a_prefix_next_rows_other_cells_byte_for_byte_keeping_an_escaped_pipe_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PL5 | The widget is blue. | because |"],
        ["| PL<next> | The widget shows a\\|b. | gloss\\|shine |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PL")]
    assert rows == ["| PL5 | The widget is blue. | because |",
                    "| PL6 | The widget shows a\\|b. | gloss\\|shine |"], rows


def test_apply_numbers_a_prefix_next_row_past_the_issues_explicit_ids_when_the_unit_exists_but_no_requirements_list_claims_it_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        None,
        ["| PL<next> | The widget is shiny. | gloss |",
         "| PL1 | The widget is heavy. | weight |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PL")]
    assert rows == ["| PL2 | The widget is shiny. | gloss |",
                    "| PL1 | The widget is heavy. | weight |"], rows


def test_apply_numbers_a_prefix_next_row_past_the_issues_explicit_ids_in_a_list_it_creates_under_a_new_heading_2262(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        None,
        ["| PL<next> | The widget is shiny. | gloss |",
         "| PL1 | The widget is heavy. | weight |"],
        heading="unit.md (new)")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PL")]
    assert rows == ["| PL2 | The widget is shiny. | gloss |",
                    "| PL1 | The widget is heavy. | weight |"], rows


def test_apply_skips_an_explicit_new_id_row_whose_text_the_unit_already_holds_under_another_id_3589(tmp_path, skill_edit):
    held = (
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| PF60 | The widget is round. | shape |\n"
        "| PF61 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(listing=held, issue=(
        "## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| PF62 | The widget is blue. | because |\n"), stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    assert (tmp_path / "REQUIREMENTS.md").read_text() == held


def test_apply_run_twice_on_one_prefix_next_row_leaves_the_section_byte_identical_to_after_the_first_run_3589(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PF60 | The widget is round. | shape |"],
        ["| PF<next> | The widget is blue. | because |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")
    after_first = (tmp_path / "REQUIREMENTS.md").read_text()
    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    assert (tmp_path / "REQUIREMENTS.md").read_text() == after_first
    assert after_first.count("The widget is blue.") == 1, after_first


def test_apply_still_appends_a_prefix_next_row_whose_requirement_text_differs_from_every_held_row_under_the_next_free_id_3589(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PF60 | The widget is round. | shape |"],
        ["| PF<next> | The widget is blue. | because |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PF")]
    assert rows == ["| PF60 | The widget is round. | shape |", "| PF61 | The widget is blue. | because |"], rows


def test_apply_still_appends_a_prefix_next_row_whose_requirement_text_equals_a_held_row_but_whose_why_differs_under_the_next_free_id_3589(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PF60 | The widget is blue. | because |"],
        ["| PF<next> | The widget is blue. | for another reason |"])

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    rows = [line for line in (tmp_path / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PF")]
    assert rows == ["| PF60 | The widget is blue. | because |", "| PF61 | The widget is blue. | for another reason |"], rows


def test_apply_still_appends_a_prefix_next_row_whose_text_equals_a_row_held_only_in_another_units_section_under_the_next_free_id_3589(tmp_path, skill_edit):
    skill_edit_step = _next_case_2262(
        skill_edit,
        ["| PF60 | The widget is round. | shape |"],
        ["| PF<next> | The widget is blue. | because |"])
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    mine = (tmp_path / "REQUIREMENTS.md").read_text()
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## other.md\n\n" + table + "| OT1 | The widget is blue. | because |\n\n" + mine)

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md")

    section = (tmp_path / "REQUIREMENTS.md").read_text().split("## unit.md")[1]
    rows = [line for line in section.splitlines() if line.startswith("| PF")]
    assert rows == ["| PF60 | The widget is round. | shape |", "| PF61 | The widget is blue. | because |"], rows

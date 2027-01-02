"""In-process cases for veri/skill_edit_step.py: the row ids and cells an issue may state."""
import importlib

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_a_step_whose_issue_row_id_cell_is_id_reword_naming_a_listed_row_with_different_text_rewords_it_under_its_bare_id_and_exits_as_a_reword_does_3320(tmp_path, skill_edit, run_cli):
    case = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is red. | because |\n",
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1<reword> | The widget is blue. | because |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "reword A1", str(tmp_path / "issue.md"), "unit.md"])

    launched = case.launched
    listed = (tmp_path / "REQUIREMENTS.md").read_text()
    assert launched == [], launched
    assert "| A1 | The widget is blue. | because |" in listed and "The widget is red." not in listed, listed
    assert "<reword>" not in listed, listed
    assert code == 3, (code, out, err)


def test_a_step_whose_issue_row_x2_reword_states_the_full_text_the_section_holds_under_x1_exits_2_naming_both_ids_before_any_git_call_leaving_the_files_byte_identical_4682(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prose = "The widget is painted a deep blue.\n"
    listing = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
               "| X1 | The widget is blue. | because |\n| X2 | The widget is red. | since |\n")
    skill_edit_step = skill_edit(
        unit=prose, listing=listing,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| X2<reword> | The widget is blue. | because |\n",
        stubbed=False).step
    (tmp_path / "GRADED").write_text("")
    launched = []
    fake = fake_processes.answers({}, default=lambda line, **_: (0, "abc1234\n", ""))
    leaf = importlib.import_module("veri.leaf")
    monkeypatch.setattr(leaf, "launch", lambda *a, **k: launched.append(a))

    code, out, err = run_cli(skill_edit_step, ["--added", "reword X2", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "X2" in err and "X1" in err, fake.calls, launched) == (2, True, [], []), (code, err, fake.calls, launched)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing
    assert (tmp_path / "unit.md").read_text() == prose
    assert (tmp_path / "GRADED").read_text() == ""


def test_a_reword_row_differing_from_the_held_row_in_its_cells_is_not_refused_as_stating_the_held_full_text_when_both_hold_an_unescaped_pipe_in_a_code_span_4752(tmp_path, skill_edit, run_cli):
    listing = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| SC1 | offers `a|b` here. | old why |\n"
    case = skill_edit(
        listing=listing,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| SC1<reword> | offers `a|b` here. | new why |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "reword SC1", str(tmp_path / "issue.md"), "unit.md"])

    assert ("states the full text the unit already holds" in err) is False, (code, out, err)
    assert (code, "Requirement row SC1<reword> splits into 4 cells" in err) == (2, True), (code, out, err)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing


def test_an_issue_row_not_splitting_into_id_requirement_and_why_exits_2_naming_the_row_id_and_the_cell_count_4752(tmp_path, skill_edit, run_cli):
    listing = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is red. | because |\n"
    case = skill_edit(
        listing=listing,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| SC1 | offers `a|b` here. | why |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "add SC1", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "Requirement row SC1 splits into 4 cells" in err, "escape" in err) == (2, True, True), (code, out, err)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing


def test_an_issue_row_with_too_few_cells_exits_2_naming_the_row_id_and_the_cell_count_without_advising_an_escape_4752(tmp_path, skill_edit, run_cli):
    listing = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is red. | because |\n"
    case = skill_edit(
        listing=listing,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| SC1 | text |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "add SC1", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "Requirement row SC1 splits into 2 cells" in err, "escape" in err) == (2, True, False), (code, out, err)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing


def test_a_bare_row_id_new_to_the_unit_but_held_by_another_section_of_the_list_exits_2_before_authoring_naming_the_id_and_that_section_leaving_the_list_byte_identical_5151(tmp_path, skill_edit, run_cli):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    listing = "## a.md\n\n" + table + "| EV182 | x | y |\n\n## a.md#H\n\n" + table + "| EV183 | p | q |\n"
    case = skill_edit(
        unit=None, listing=listing,
        issue="## Requirements\n\n### a.md\n\n" + table + "| EV183 | new | why |\n",
        guard=lambda *a: [])
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "a.md"])

    assert (code, "EV183" in err and "a.md#H" in err, len(case.launched)) == (2, True, 0), (code, out, err)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing


def test_a_digits_reword_row_id_new_to_the_unit_but_held_by_another_section_of_the_list_exits_2_before_authoring_naming_the_id_leaving_the_list_byte_identical_5151(tmp_path, skill_edit, run_cli):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    listing = "## a.md\n\n" + table + "| EV182 | x | y |\n\n## a.md#H\n\n" + table + "| EV183 | p | q |\n"
    case = skill_edit(
        unit=None, listing=listing,
        issue="## Requirements\n\n### a.md\n\n" + table + "| EV183<reword> | new | why |\n",
        guard=lambda *a: [])
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "a.md"])

    assert (code, "EV183" in err, len(case.launched)) == (2, True, 0), (code, out, err)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing


def test_a_bare_row_the_unit_already_holds_under_another_id_is_neither_refused_nor_appended_again_though_another_section_now_holds_its_old_id_5151(tmp_path, skill_edit, run_cli):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    listing = ("## a.md\n\n" + table + "| EV182 | x | y |\n| EV184 | new | why |\n\n"
               "## a.md#H\n\n" + table + "| EV183 | p | q |\n")
    case = skill_edit(
        unit=None, listing=listing,
        issue="## Requirements\n\n### a.md\n\n" + table + "| EV183 | new | why |\n",
        grade=[(1, "EV184: FAIL - no\n"), (0, "PASS\n")], guard=lambda *a: [])
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "a.md"])

    assert (code, len(case.launched)) == (0, 1), (code, out, err)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing


def test_an_issue_row_whose_id_is_neither_prefix_digits_nor_prefix_next_exits_2_naming_the_id_and_leaves_the_list_byte_identical_2262(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| PL3 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(
        listing=original,
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| PLsoon | The widget is shiny. | gloss |\n",
        grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "PLsoon" in err, (tmp_path / "REQUIREMENTS.md").read_text()) == (2, True, original), (code, err)


def test_an_issue_whose_rows_for_one_unit_resolve_to_the_same_id_twice_exits_2_naming_the_id_and_leaves_the_list_byte_identical_2262(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| PL3 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(
        listing=original,
        issue="## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| PL7 | The widget is shiny. | gloss |\n"
        "| PL7 | The widget is heavy. | weight |\n",
        grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (tmp_path / "REQUIREMENTS.md").read_text() == original, (code, err)
    assert (code, "PL7" in err) == (2, True), (code, err)


@pytest.mark.parametrize("existing,incoming", [
    ("The widget is red.", "The widget is blue."),
    ("The widget is Red.", "The widget is red."),
    ("The widget is red.", "The widget is blu."),
], ids=["different-words", "case-only", "equal-length"])
def test_a_step_whose_issue_row_has_a_bare_id_the_list_holds_with_different_text_exits_2_naming_the_id_and_both_texts_leaving_the_list_byte_identical_3320(tmp_path, skill_edit, run_cli, existing, incoming):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                f"| A1 | {existing} | because |\n")
    case = skill_edit(listing=original, issue=(
        "## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1 | " + incoming + " | because |\n"),
        grade=[(1, "FAIL: unit says red\n"), (0, "")], guard=lambda *a: [])
    skill_edit_step, launched, commands = case.step, case.launched, case.commands

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    named = "A1" in err and existing in err and incoming in err
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert (code, named, len(launched), len(commits), (tmp_path / "REQUIREMENTS.md").read_text()) \
        == (2, True, 0, 0, original), (code, err)


def test_a_step_whose_issue_row_is_identical_to_the_listed_row_of_the_same_bare_id_refuses_nothing_and_leaves_the_list_byte_identical_3320(tmp_path, skill_edit, run_cli):
    original = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
                "| A1 | The widget is blue. | because |\n")
    skill_edit_step = skill_edit(listing=original, issue=(
        "## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"), grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "A1" in err, (tmp_path / "REQUIREMENTS.md").read_text()) == (3, False, original), (code, err)


def test_a_step_whose_issue_row_is_prefix_next_for_a_list_holding_rows_of_that_prefix_refuses_nothing_and_adds_the_row_under_the_next_free_number_3320(tmp_path, skill_edit, run_cli):
    skill_edit_step = skill_edit(listing=(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | shape |\n"), issue=(
        "## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A<next> | The widget is shiny. | gloss |\n"), grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    listed = (tmp_path / "REQUIREMENTS.md").read_text()
    assert (code != 2, "| A3 | The widget is shiny. | gloss |" in listed) == (True, True), (code, err, listed)


def test_a_step_whose_issue_row_is_a_letter_suffixed_id_reword_of_a_held_row_is_not_refused_as_a_malformed_id_4541(tmp_path, skill_edit, run_cli):
    case = skill_edit(listing=(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| QU6b | The widget is red. | because |\n"),
        issue=("## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
               "| ID | Requirement | Why |\n|---|---|---|\n| QU6b<reword> | The widget is blue. | because |\n"),
        grade=[(1, "QU6b: FAIL - not blue\n"), (0, "")], guard=lambda unit, base, pins: [])
    skill_edit_step, authors = case.step, case.launched

    code, out, err = run_cli(skill_edit_step, ["--added", "reword QU6b", str(tmp_path / "issue.md"), "unit.md"])

    assert code == 0, (code, out, err)
    assert "QU6b" not in err, (code, out, err)
    assert len(authors) == 1, (code, out, err, authors)


def test_a_row_whose_text_the_unit_holds_under_another_id_though_its_own_id_holds_other_text_is_not_refused_and_leaves_the_list_byte_identical_4588(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    listing = "## unit.md\n\n" + head + "| A10 | The widget is round. | shape |\n| A12 | The widget is blue. | because |\n"
    skill_edit_step = skill_edit(unit="The widget is painted a deep blue and is round.\n", listing=listing, issue=(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head + "| A10 | The widget is blue. | because |\n"),
        grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, (tmp_path / "REQUIREMENTS.md").read_text()) == (3, listing), (code, out, err)


def test_an_id_reword_row_whose_requirement_and_why_the_unit_holds_under_that_same_id_is_not_refused_and_leaves_the_list_byte_identical_4847(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    listing = "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n"
    skill_edit_step = skill_edit(listing=listing, issue=(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head
        + "| A1<reword> | The widget is blue. | because |\n"), grade=(0, "")).step

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, "already holds" in err, (tmp_path / "REQUIREMENTS.md").read_text()) \
        == (3, False, listing), (code, out, err)

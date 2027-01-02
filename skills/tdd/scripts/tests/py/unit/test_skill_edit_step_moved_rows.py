"""In-process cases for veri/skill_edit_step.py: rows moved between sections and rows dropped."""
import importlib

import pytest
from skill_edit_step_support import LISTING, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_apply_moves_a_row_another_section_holds_with_the_same_text_into_the_named_listed_unit_keeping_its_id_5973(tmp_path, skill_edit):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    skill_edit_step = skill_edit(
        unit=None,
        listing="## a.md\n\n" + table + "| EV182 | x | y |\n\n"
        "## a.md#H\n\n" + table + "| EV183 | p | q |\n| EV184 | r | s |\n",
        issue="## Requirements\n\n### a.md\n\n" + table + "| EV183 | p | q |\n",
        stubbed=False).step
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "a.md")

    held = {unit: requirements.claims(str(tmp_path / "REQUIREMENTS.md"), unit).splitlines()
            for unit in ("a.md", "a.md#H")}
    assert held == {"a.md": ["EV182\tx", "EV183\tp"], "a.md#H": ["EV184\tr"]}, held


def test_apply_leaves_another_sections_row_that_shares_its_id_with_the_issues_row_but_differs_in_why_5973(tmp_path, skill_edit):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    other = "\n" + table + "| EV183 | other | theirs |\n| EV184 | r | s |\n"
    skill_edit_step = skill_edit(
        unit=None,
        listing="## a.md\n\n" + table + "| EV182 | x | y |\n\n## a.md#H\n" + other,
        issue="## Requirements\n\n### a.md\n\n" + table + "| EV183 | p | q |\n| EV184 | r | changed |\n",
        stubbed=False).step
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "a.md")

    kept = (tmp_path / "REQUIREMENTS.md").read_text().split("## a.md#H\n")[1]
    assert kept.rstrip("\n") == other.rstrip("\n"), kept


@pytest.mark.parametrize("named", ["| EV182 | x | y |\n", ""], ids=["into_a_listed_unit", "into_an_unlisted_unit"])
def test_apply_removes_the_section_a_move_empties_from_the_list_5973(tmp_path, skill_edit, named):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    listing = "## b.md\n\n" + table + named if named else "## c.md\n\n" + table + "| EV181 | v | w |\n"
    skill_edit_step = skill_edit(
        unit=None,
        listing=listing + "\n## a.md\n\n" + table + "| EV183 | p | q |\n",
        issue="## Requirements\n\n### b.md\n\n" + table + "| EV183 | p | q |\n",
        stubbed=False).step
    (tmp_path / "a.md").write_text("Intro.\n")
    (tmp_path / "b.md").write_text("Intro.\n")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "b.md")

    listed = (tmp_path / "REQUIREMENTS.md").read_text()
    assert [line for line in listed.splitlines() if line == "## a.md"] == [], listed


@pytest.mark.parametrize("heading, unit_exists", [("b.md", True), ("b.md (new)", False)],
                         ids=["unit_file_exists", "unit_file_missing"])
def test_apply_moves_a_row_another_section_holds_into_a_named_unit_the_list_has_no_section_for_keeping_its_id_5973(tmp_path, skill_edit, heading, unit_exists):
    table = "| ID | Requirement | Why |\n|---|---|---|\n"
    skill_edit_step = skill_edit(
        unit=None,
        listing="## a.md\n\n" + table + "| EV183 | p | q |\n| EV184 | r | s |\n",
        issue="## Requirements\n\n### %s\n\n" % heading + table + "| EV183 | p | q |\n",
        stubbed=False).step
    (tmp_path / "a.md").write_text("Intro.\n")
    if unit_exists:
        (tmp_path / "b.md").write_text("Intro.\n")
    requirements = importlib.import_module("veri.requirements")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "b.md")

    held = {unit: requirements.claims(str(tmp_path / "REQUIREMENTS.md"), unit).splitlines()
            for unit in ("a.md", "b.md")}
    assert held == {"a.md": ["EV184\tr"], "b.md": ["EV183\tp"]}, held


def test_a_step_dropping_every_row_of_a_claimed_section_exits_0_committing_the_list_without_its_rows_and_leaving_no_graded_line_5984(tmp_path, skill_edit, run_cli):
    case = skill_edit(
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1<reword> | (dropped) | Gone. |\n")
    (tmp_path / "GRADED").write_text("unit.md sig 2026-01-01 id1 tpl\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    commits = [c for c in case.commands if c[:2] == ["git", "commit"]]
    graded = [ln for ln in (tmp_path / "GRADED").read_text().splitlines() if ln.startswith("unit.md ")]
    assert (code, len(commits), "A1" in (tmp_path / "REQUIREMENTS.md").read_text(), graded) == (0, 1, False, []), \
        (code, out, err, case.commands)


def test_a_step_dropping_only_some_rows_of_a_claimed_section_keeps_the_rest_listed_and_commits_with_its_graded_line_5984(tmp_path, skill_edit, run_cli):
    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is round.\n")
        return 0

    case = skill_edit(
        listing=LISTING + "| A2 | The widget is round. | shape |\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1<reword> | (dropped) | Gone. |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=author,
        guard=lambda *a: [])
    (tmp_path / "GRADED").write_text("unit.md sig 2026-01-01 id1 tpl\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    commits = [c for c in case.commands if c[:2] == ["git", "commit"]]
    listing = (tmp_path / "REQUIREMENTS.md").read_text()
    graded = [ln for ln in (tmp_path / "GRADED").read_text().splitlines() if ln.startswith("unit.md ")]
    assert (code, len(commits), "A1 |" in listing, "A2 |" in listing, len(graded)) == (0, 1, False, True, 1), \
        (code, out, err, case.commands, listing, graded)


def test_a_step_listing_only_dropped_rows_for_a_unit_file_that_does_not_exist_exits_3_leaving_the_tree_as_it_was_5984(tmp_path, skill_edit, run_cli):
    other = "## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B1 | The gadget is red. | because |\n"
    case = skill_edit(
        unit=None, listing=other,
        issue="## Requirements\n\n### unit.md (new)\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | (dropped) | Gone. |\n")
    (tmp_path / "GRADED").write_text("other.md sig 2026-01-01 id1 tpl\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    commits = [c for c in case.commands if c[:2] == ["git", "commit"]]
    assert (code, (tmp_path / "unit.md").exists(), (tmp_path / "REQUIREMENTS.md").read_text(),
            (tmp_path / "GRADED").read_text(), len(commits)) == \
        (3, False, other, "other.md sig 2026-01-01 id1 tpl\n", 0), (code, out, err, case.commands)


def test_a_step_moving_the_last_row_out_of_another_section_commits_a_graded_file_holding_no_line_for_the_emptied_section_5973(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    moved = "| B1 | The gadget is red. | because |\n"
    case = skill_edit(
        listing=LISTING + "\n## other.md\n\n" + head + moved,
        issue="## Requirements\n\n### unit.md\n\n" + head + moved,
        grade=(0, ""))
    kept = "unit.md sig 2026-01-01 id1 tpl\n"
    (tmp_path / "GRADED").write_text(kept + "other.md sig 2026-01-01 id2 tpl\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    commits = [c[5:] for c in case.commands if c[:2] == ["git", "commit"]]
    assert (["GRADED" in c for c in commits], (tmp_path / "GRADED").read_text()) == ([True], kept), \
        (code, out, err, case.commands)


def test_a_step_moving_one_row_out_of_another_section_that_keeps_rows_commits_a_graded_file_still_holding_that_sections_line_5973(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    moved = "| B1 | The gadget is red. | because |\n"
    case = skill_edit(
        listing=LISTING + "\n## other.md\n\n" + head + moved + "| B2 | The gadget is round. | shape |\n",
        issue="## Requirements\n\n### unit.md\n\n" + head + moved,
        grade=(0, ""))
    graded = "unit.md sig 2026-01-01 id1 tpl\nother.md sig 2026-01-01 id2 tpl\n"
    (tmp_path / "GRADED").write_text(graded)

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    commits = [c[5:] for c in case.commands if c[:2] == ["git", "commit"]]
    assert (["GRADED" in c for c in commits], (tmp_path / "GRADED").read_text()) == ([True], graded), \
        (code, out, err, case.commands)


def test_a_step_listing_a_held_row_as_dropped_with_no_reword_mark_exits_0_committing_the_list_without_that_row_5973(tmp_path, skill_edit, run_cli):
    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is round.\n")
        return 0

    case = skill_edit(
        listing=LISTING + "| A2 | The widget is round. | shape |\n",
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | (dropped) | Gone. |\n",
        grade=[(1, "A2: FAIL - no\n"), (0, "")],
        author=author,
        guard=lambda *a: [])

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    commits = [c for c in case.commands if c[:2] == ["git", "commit"]]
    listing = (tmp_path / "REQUIREMENTS.md").read_text()
    assert (code, len(commits), "A1 |" in listing, "A2 |" in listing) == (0, 1, False, True), \
        (code, out, err, case.commands, listing)

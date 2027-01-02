"""In-process cases for veri/requirements_preflight.py: a ledger's skill-edit step and its unit's heading."""
import importlib


def test_3567_a_ledger_skill_edit_step_whose_unit_has_no_issue_table_alone_exits_2_naming_that_unit(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is blue. | because |\n")
    covered = "- [ ] regrade `unit.md` against A1 ⟦skill-edit⟧ ⟦criterion 1⟧\n"
    ledger = tmp_path / "ledger.md"
    ledger.write_text(covered)
    assert run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)[::2] == (0, "")

    ledger.write_text(covered + "- [ ] regrade `missing/NOTES.md` ⟦skill-edit⟧ ⟦criterion 2⟧\n"
                      "- [ ] plain step touching `plain/ignored.md` ⟦criterion 3⟧\n")
    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 2 and "missing/NOTES.md" in err and "plain/ignored.md" not in err and "A1" not in err, (code, out, err)


def test_3567_a_ledger_line_with_the_skill_edit_marker_that_is_not_a_checkbox_is_ignored_by_the_unit_heading_check(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("Note: ⟦skill-edit⟧ steps cover `notes/PROSE.md` too.\n"
                      "  ⟦skill-edit⟧ indented mention of `notes/INDENT.md`\n"
                      "- [ ] regrade `missing/NOTES.md` ⟦skill-edit⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 2 and "missing/NOTES.md" in err and "notes/PROSE.md" not in err and "notes/INDENT.md" not in err, (code, out, err)


def test_3634_a_ledger_step_that_mentions_the_skill_edit_marker_only_in_its_prose_is_not_checked_for_a_unit_heading(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] `add-ledger-step.sh` records a step that mentions ⟦skill-edit⟧ in its wording ⟦criterion 1⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 0 and "## Requirements has no ### heading" not in err, (code, out, err)


def test_3634_a_ledger_step_carrying_the_skill_edit_marker_in_its_trailing_tag_run_whose_unit_has_no_heading_exits_2_naming_that_unit(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] `other.md` records a step that mentions ⟦skill-edit⟧ in its wording ⟦skill-edit⟧ ⟦criterion 2⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 2 and "## Requirements has no ### heading for unit: other.md" in err, (code, out, err)


def test_3686_a_ticked_skill_edit_step_whose_first_backticked_token_is_not_path_shaped_takes_the_later_path_shaped_one_as_its_unit(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text("## skills/tdd/SKILL.md\n\n" + head + "| A1 | The route is named. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### skills/tdd/SKILL.md\n\n" + head +
        "| A1 | The route is named. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] ⟦skill-edit⟧ SKILL.md (the `missing` route) `skills/tdd/SKILL.md`\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_3686_a_skill_edit_step_with_no_path_shaped_backticked_token_exits_2_naming_the_step(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### skills/tdd/SKILL.md\n\n" + head +
        "| A1 | The route is named. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] ⟦skill-edit⟧ route the `missing` case ⟦criterion 1⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 2 and "no path-shaped unit for skill-edit step: " in err and "route the `missing` case" in err, (code, out, err)


def test_5244_a_skill_edit_step_without_added_whose_unit_rows_are_held_exits_2_for_a_body_with_no_requirements_section(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## What happened\n\nThe suite went red: unit.md owes a grade.\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] fix the full-suite failure by editing `unit.md`: unit.md — prose-owed: owes a grade ⟦skill-edit⟧ ⟦criterion 1⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert (code, "## Requirements has no ### heading for unit: unit.md" in err) == (2, True), (code, out, err)


def test_5244_an_added_skill_edit_step_naming_a_unit_no_requirements_file_lists_exits_2_for_a_body_with_no_requirements_section(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    (tmp_path / "other.md").write_text("Other text.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## What happened\n\nThe suite went red: other.md owes a grade.\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] fix the full-suite failure by editing `other.md`: other.md — prose-owed: owes a grade ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 1⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert (code, "## Requirements has no ### heading for unit: other.md" in err) == (2, True), (code, out, err)


def test_5244_an_added_skill_edit_step_naming_a_unit_a_requirements_file_lists_exits_0_for_a_body_with_no_requirements_section(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## What happened\n\nThe suite went red: unit.md owes a grade.\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] fix the full-suite failure by editing `unit.md`: unit.md — prose-owed: owes a grade ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 1⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert (code, "has no ### heading" in err) == (0, False), (code, out, err)


def test_5244_an_added_skill_edit_step_whose_unit_only_ends_a_listed_unit_is_not_held_and_exits_2_for_a_body_with_no_requirements_section(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "unit.md").write_text("Unit text.\n")
    (tmp_path / "unit.md").write_text("Other text.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## docs/unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## What happened\n\nThe suite went red: unit.md owes a grade.\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] fix the full-suite failure by editing `unit.md`: unit.md — prose-owed: owes a grade ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 1⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert (code, "## Requirements has no ### heading for unit: unit.md" in err) == (2, True), (code, out, err)

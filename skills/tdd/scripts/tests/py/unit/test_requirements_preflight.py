"""In-process cases for veri/requirements_preflight.py, the module requirements-preflight.sh is a shim over."""
import importlib
import os
import re
import subprocess

import pytest

NO_CONTRADICTION = ('{"type":"result","subtype":"success","is_error":false,"result":'
                    '"No new row contradicts a held row.\\nCONTRADICTION: none"}\n')


@pytest.fixture
def grader_finds_no_contradiction(monkeypatch):
    """Swaps veri.leaf's launch for an in-process grader that leaves a reply ending `CONTRADICTION: none` in the
    `.tdd/<name>.log` stream log the launch name gives, where grade-prose.sh reads its grader's reply."""
    leaf = importlib.import_module("veri.leaf")

    def launch(name, prompt, *args, env=None):
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")


def test_3567_an_issue_whose_requirements_rows_are_all_new_identical_or_reword_marked_exits_0(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2<reword> | The widget is square. | corners |\n"
        "| A3 | The widget is shiny. | gloss |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_3567_an_issue_with_rows_clashing_across_tables_exits_2_naming_every_clashing_id(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    (tmp_path / "other.md").write_text("Other text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n\n"
        "## other.md\n\n" + head + "| B1 | The gadget is red. | because |\n"
        "| B2 | The gadget is small. | size |\n")

    def issue_with(a_row, b_row):
        path = tmp_path / "issue.md"
        path.write_text(
            "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head + a_row + "\n"
            "| A2 | The widget is round. | shape |\n\n### other.md\n\n" + head + b_row + "\n"
            "| B2<reword> | The gadget is large. | size |\n")
        return path

    clean = issue_with("| A1 | The widget is blue. | because |", "| B1 | The gadget is red. | because |")
    assert run_cli(requirements_preflight, [str(clean)], cwd=tmp_path)[::2] == (0, "")

    clashing = issue_with("| A1 | The widget is green. | because |", "| B1 | The gadget is blue. | because |")
    code, out, err = run_cli(requirements_preflight, [str(clashing)], cwd=tmp_path)

    assert code == 2 and "A1" in err and "B1" in err and "A2" not in err and "B2" not in err, (code, out, err)


def test_3567_a_unit_whose_heading_repeats_in_the_issue_names_each_clashing_id_once(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is green. | because |\n\n### unit.md\n\n" + head +
        "| A2 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert code == 2 and err.count("A1") == 1 and "A2" not in err, (code, out, err)


def test_3567_a_ledger_skill_edit_step_whose_unit_has_no_issue_table_is_named_with_the_clashing_ids_in_one_exit_2(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is green. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text(
        "- [ ] ⟦skill-edit⟧ regrade `unit.md` against A1\n"
        "- [ ] ⟦skill-edit⟧ regrade `missing/NOTES.md` against A1\n"
        "- [ ] plain step touching `plain/ignored.md`\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 2 and "A1" in err and "missing/NOTES.md" in err and "unit.md\n" not in err.replace("A1", "") and "plain/ignored.md" not in err, (code, out, err)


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


def test_3567_a_missing_unit_heading_prints_no_clash_line_while_a_real_clashing_id_does(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is green. | because |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] regrade `missing/NOTES.md` ⟦skill-edit⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    clash_lines = [line for line in err.splitlines() if line.startswith("Requirement row ID already held")]
    assert code == 2 and "missing/NOTES.md" in err and len(clash_lines) == 1 and clash_lines[0].endswith(": A1"), (code, out, err)


def test_3567_two_missing_skill_edit_units_and_two_clashing_ids_in_one_unit_are_all_named_in_one_exit_2(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is green. | because |\n"
        "| A2 | The widget is square. | shape |\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] regrade `missing/ONE.md` ⟦skill-edit⟧\n"
                      "- [ ] regrade `missing/TWO.md` ⟦skill-edit⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    assert code == 2 and all(n in err for n in ("missing/ONE.md", "missing/TWO.md", "A1", "A2")), (code, out, err)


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


def test_4588_a_row_whose_text_the_unit_holds_under_another_id_is_no_clash_though_its_own_id_holds_other_text(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| A10 | The widget is round. | shape |\n"
        "| A12 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"

    issue.write_text("## Requirements\n\n### unit.md\n\n" + head + "| A10 | The widget is blue. | because |\n")
    held = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    issue.write_text("## Requirements\n\n### unit.md\n\n" + head + "| A10 | The widget is green. | because |\n")
    unheld = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert held[::2] == (0, "") and unheld[0] == 2 and "A10" in unheld[2], (held, unheld)


def test_an_issue_row_that_does_not_split_into_id_requirement_and_why_exits_2_naming_the_row_4752(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| A1 | The widget is blue. | because |\n"
        "| SC1 | offers `a|b` here. | why |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert code == 2 and "SC1" in err, (code, out, err)


def test_malformed_rows_and_a_clashing_id_are_all_named_in_one_exit_2_4752(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("Unit text.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head +
        "| SC1 | offers `a|b` here. | why |\n"
        "| A1 | The widget is green. | because |\n"
        "| SC2 | offers `c|d` here. | why |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert code == 2 and "SC1" in err and "SC2" in err and "A1" in err, (code, out, err)


def test_4852_a_missing_numbered_path_whose_number_another_file_of_its_directory_takes_exits_2_naming_both_paths(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "0039-other.md").write_text("Another decision.\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Problem\n\nRecord the decision in `docs/adr/0039-new.md`.\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert code == 2 and "docs/adr/0039-new.md" in err and "docs/adr/0039-other.md" in err, (code, out, err)


def test_4852_the_taken_number_check_reports_a_taken_numbered_path_but_neither_a_free_number_nor_an_extensionless_path(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "0039-other.md").write_text("Another decision.\n")
    untaken = tmp_path / "untaken.md"
    untaken.write_text("## Problem\n\nWrite `docs/adr/0040-free.md` under `docs/adr/0039-bare`.\n")
    taken = tmp_path / "taken.md"
    taken.write_text("## Problem\n\nRecord the decision in `docs/adr/0039-new.md`.\n")

    untaken_code, untaken_out, untaken_err = run_cli(requirements_preflight, [str(untaken)], cwd=tmp_path)
    taken_code, taken_out, taken_err = run_cli(requirements_preflight, [str(taken)], cwd=tmp_path)

    assert (untaken_code, untaken_err) == (0, ""), (untaken_code, untaken_out, untaken_err)
    assert taken_code == 2 and "docs/adr/0039-new.md" in taken_err and "docs/adr/0039-other.md" in taken_err, (
        taken_code, taken_out, taken_err)


def test_4852_a_named_numbered_path_that_exists_beside_another_file_with_its_number_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "0039-new.md").write_text("The decision.\n")
    (tmp_path / "docs" / "adr" / "0039-other.md").write_text("Another decision.\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Problem\n\nAmend the decision in `docs/adr/0039-new.md`.\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_4852_an_acceptance_criterion_naming_a_graded_unit_with_no_requirements_heading_exits_2_naming_criterion_and_unit(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n")
    (tmp_path / "skills" / "vfile").mkdir(parents=True)
    (tmp_path / "skills" / "vfile" / "SKILL.md").write_text("Filing procedure.\n")
    (tmp_path / "skills" / "vfile" / "REQUIREMENTS.md").write_text(
        "## skills/vfile/SKILL.md\n\n" + head + "| F1 | The draft is filed. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Acceptance criteria\n\n- [ ] `CLAUDE.md` states the widget rule.\n\n"
        "## Requirements\n\n### skills/vfile/SKILL.md\n\n" + head + "| F1 | The draft is filed. | because |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert code == 2 and "states the widget rule" in err and "CLAUDE.md" in err, (code, out, err)


def test_4852_the_missing_heading_refusal_names_the_unit_beside_the_quoted_criterion_and_no_graded_unit_the_criterion_does_not_name(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "gadget.md").write_text("Gadget notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n\n"
        "## gadget.md\n\n" + head + "| G1 | The gadget is named. | because |\n")
    criterion = "`CLAUDE.md` states the widget rule."
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\nNo new rows.\n\n## Acceptance criteria\n\n- [ ] " + criterion + "\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    beside_the_quote = err.replace(criterion, "")
    assert (code, criterion in err, "CLAUDE.md" in beside_the_quote, "gadget.md" in err) == (2, True, True, False), (code, out, err)


def test_4852_an_acceptance_criterion_naming_a_graded_unit_whose_requirements_heading_the_body_holds_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    table = "| ID | Requirement | Why |\n|---|---|---|\n| C1 | The notes name the tiers. | because |\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## CLAUDE.md\n\n" + table)
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Acceptance criteria\n\n- [ ] `CLAUDE.md` states the widget rule.\n\n"
        "## Requirements\n\n### CLAUDE.md\n\n" + table)

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_4852_an_acceptance_criterion_naming_a_graded_unit_whose_only_requirements_heading_is_a_heading_unit_of_it_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    commands = head + "| K1 | The commands are listed. | because |\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n\n## Commands\n\nmake test\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n\n"
        "## CLAUDE.md#Commands\n\n" + commands)
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Acceptance criteria\n\n- [ ] `CLAUDE.md` states the widget rule.\n\n"
        "## Requirements\n\n### CLAUDE.md#Commands\n\n" + commands)

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_4852_an_acceptance_criterion_naming_a_heading_unit_whose_exact_requirements_heading_the_body_holds_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    commands = head + "| K1 | The commands are listed. | because |\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n\n## Commands\n\nmake test\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n\n"
        "## CLAUDE.md#Commands\n\n" + commands)
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Acceptance criteria\n\n- [ ] `CLAUDE.md#Commands` lists the widget command.\n\n"
        "## Requirements\n\n### CLAUDE.md#Commands\n\n" + commands)

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_4852_an_acceptance_criterion_holding_a_graded_unit_path_only_inside_a_longer_path_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\nNo new rows.\n\n"
        "## Acceptance criteria\n\n- [ ] `docs/CLAUDE.md` and `MY_CLAUDE.md` state the widget rule.\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, out, err) == (0, "", ""), (code, out, err)


def test_4852_a_graded_unit_path_named_only_outside_the_acceptance_criteria_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\n- [ ] `CLAUDE.md` misstates the widget rule.\n\n"
        "## Requirements\n\nNo new rows.\n\n## Acceptance criteria\n\n- [ ] The widget rule holds.\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), ("named only under Problem", code, out, err)


def test_4852_a_body_with_a_taken_number_an_unheaded_criterion_unit_and_a_skill_edit_unit_with_no_heading_exits_2_once_naming_all_three(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "0039-other.md").write_text("Another decision.\n")
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## CLAUDE.md\n\n" + head + "| C1 | The notes name the tiers. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Problem\n\nRecord the decision in `docs/adr/0039-new.md`.\n\n"
        "## Requirements\n\nNo new rows.\n\n## Acceptance criteria\n\n- [ ] `CLAUDE.md` states the widget rule.\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] `gadget.md` states the gadget rule ⟦skill-edit⟧ ⟦criterion 2⟧\n")

    code, out, err = run_cli(requirements_preflight, [str(issue), str(ledger)], cwd=tmp_path)

    named = ("docs/adr/0039-new.md: number taken by docs/adr/0039-other.md" in err,
             "## Requirements has no ### heading for unit: CLAUDE.md, named by criterion" in err,
             "## Requirements has no ### heading for unit: gadget.md" in err)
    assert (code, named) == (2, (True, True, True)), (code, out, err)


def test_4852_the_contradiction_grader_runs_on_the_model_grader_conf_names(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    grade_prose = importlib.import_module("veri.grade_prose")
    leaf = importlib.import_module("veri.leaf")
    handed = []

    def launch(name, prompt, *args, env=None):
        handed.append(env)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "claude-conf-grader-model"})
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path, env={"VERI_MODEL": "claude-haiku-5-5"})

    assert (code, [(env or {}).get("VERI_MODEL") for env in handed]) == (0, ["claude-conf-grader-model"]), (code, out, err)


def test_4852_a_held_row_the_issue_rewords_is_not_put_to_the_grader_while_the_other_held_rows_are(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    prompts = []

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            prompts.append(f.read())
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7<reword> | The widget is azure. | hue |\n"
        "| F9 | The widget is shiny. | gloss |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, [("The widget is blue." in p, "The widget is round." in p) for p in prompts]) == (0, [(False, True)]), (code, out, err)


def test_4852_the_contradiction_grader_gets_the_effort_and_python_grade_prose_hands_its_grader(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    grade_prose = importlib.import_module("veri.grade_prose")
    leaf = importlib.import_module("veri.leaf")
    handed = []

    def launch(name, prompt, *args, env=None):
        handed.append((args, (env or {}).get("PATH", "").startswith("/modern/bin:")))
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "claude-sonnet-5-5", "effort": "low"})
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "/modern/bin:")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, handed) == (0, [(("--effort", "low"), True)]), (code, out, err)


def test_4852_a_unit_adding_only_identical_or_reword_marked_rows_launches_no_grader_and_exits_0(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    launched = []
    monkeypatch.setattr(leaf, "launch", lambda name, prompt, *args, env=None: launched.append(name))
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8<reword> | The widget is square. | corners |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err, launched) == (0, "", []), (code, out, err, launched)


def test_4852_a_grader_contradiction_line_neither_none_nor_two_ids_exits_2_saying_the_grader_gave_no_answer(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")

    def launch(name, prompt, *args, env=None):
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION.replace("CONTRADICTION: none", "CONTRADICTION: maybe"))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is red. | colour |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, "grader gave no answer" in err) == (2, True), (code, out, err)


def test_4852_a_contradiction_in_each_of_two_units_exits_2_once_naming_both_units_new_rows_and_held_ids(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    answers = {"unit.md": "CONTRADICTION: F9 F7", "other.md": "CONTRADICTION: G4 G2"}

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            text = f.read()
        unit = next(u for u in answers if "unit " + u in text)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION.replace("CONTRADICTION: none", answers[unit]))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "other.md").write_text("The gadget is small.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| F7 | The widget is blue. | because |\n\n"
        "## other.md\n\n" + head + "| G2 | The gadget is small. | size |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n" + head + "| F9 | The widget is red. | colour |\n\n"
        "### other.md\n\n" + head + "| G4 | The gadget is large. | size |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    named = ("unit.md: new row F9 contradicts held row F7" in err, "other.md: new row G4 contradicts held row G2" in err)
    assert (code, named) == (2, (True, True)), (code, out, err)


def test_4852_an_acceptance_criterion_naming_a_graded_unit_in_a_body_with_no_requirements_section_exits_0(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "CLAUDE.md").write_text("Working notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## CLAUDE.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| C1 | The notes name the tiers. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Acceptance criteria\n\n- [ ] `CLAUDE.md` states the widget rule.\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_5089_a_criterion_naming_a_listed_unit_the_body_heads_as_new_exits_0_with_no_missing_heading_line(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    table = "| ID | Requirement | Why |\n|---|---|---|\n| G1 | The gadget is named. | because |\n"
    (tmp_path / "gadget.md").write_text("Gadget notes.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## gadget.md\n\n" + table)
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Acceptance criteria\n\n- [ ] `gadget.md` states the gadget rule.\n\n"
        "## Requirements\n\n### gadget.md (new)\n\n" + table)

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, "no ### heading for unit" in err) == (0, False), (code, out, err)


def test_5137_a_grader_reply_with_no_contradiction_line_is_retried_and_a_following_none_exits_0(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""), NO_CONTRADICTION]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(replies.pop(0))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction", "grade-contradiction"], 0), (code, out, err)


def test_5137_with_no_verdict_retries_0_a_first_reply_with_no_contradiction_line_exits_2_as_no_answer(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""), NO_CONTRADICTION]

    def launch(name, prompt, *args, env=None):
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(replies.pop(0))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], env={"VERI_NO_VERDICT_RETRIES": "0"}, cwd=tmp_path)

    assert (code, "unit.md: the contradiction grader gave no answer" in err) == (2, True), (code, out, err)


def test_5137_a_grader_that_never_replies_with_a_contradiction_line_is_launched_once_plus_the_retries_then_exits_2(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], env={"VERI_NO_VERDICT_RETRIES": "2"}, cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 3, 2), (code, out, err)


def test_5137_a_grader_leaf_exiting_non_zero_first_is_retried_and_a_following_none_exits_0(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [(NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""), 1), (NO_CONTRADICTION, 0)]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        reply, exit_code = replies.pop(0)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(reply)
        return subprocess.CompletedProcess([name, prompt, *args], exit_code)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 2, 0), (code, out, err)


def test_5137_a_grader_leaf_exiting_non_zero_with_a_contradiction_line_in_its_log_is_still_retried_and_exits_0(
        tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    exit_codes = [1, 0]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], exit_codes.pop(0))

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 2, 0), (code, out, err)


def test_5137_a_grader_reply_with_an_unreadable_contradiction_line_is_retried_and_a_following_none_exits_0(
        tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [NO_CONTRADICTION.replace("CONTRADICTION: none", "CONTRADICTION: maybe"), NO_CONTRADICTION]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(replies.pop(0))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 2, 0), (code, out, err)


def test_a_bare_row_id_new_to_the_unit_but_held_by_another_section_of_the_list_exits_2_naming_the_id_5151(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## a.md\n\n" + head + "| EV182 | x | y |\n\n## a.md#H\n\n" + head + "| EV183 | p | q |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\n### a.md\n\n" + head + "| EV183 | new | why |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, "EV183" in err) == (2, True), (code, out, err)


def test_a_bare_row_the_unit_holds_under_another_id_exits_0_though_its_old_id_is_held_by_another_section_5151(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## a.md\n\n" + head + "| EV182 | x | y |\n| EV184 | new | why |\n\n## a.md#H\n\n" + head + "| EV183 | p | q |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\n### a.md\n\n" + head + "| EV183 | new | why |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_a_digits_reword_row_id_new_to_the_unit_but_held_by_another_section_of_the_list_exits_2_naming_the_id_5151(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "a.md").write_text("Intro.\n\n## H\n\nBody.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## a.md\n\n" + head + "| EV182 | x | y |\n\n## a.md#H\n\n" + head + "| EV183 | p | q |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\n### a.md\n\n" + head + "| EV183<reword> | new | why |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, "EV183" in err) == (2, True), (code, out, err)


def test_the_contradiction_grader_prompt_says_it_has_no_tools_and_judges_from_the_given_rows_alone_5193(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    prompts = []

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            prompts.append(f.read())
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    prompt = prompts[0] if prompts else ""
    said = (re.search(r"\bno tools\b", prompt, re.I) is not None,
            re.search(r"\bjudge\b[^.]*\brows\b[^.]*\balone\b", prompt, re.I) is not None)
    assert (code, said) == (0, (True, True)), (code, out, err, prompt)


def test_a_grader_reply_that_is_a_tool_call_written_as_text_is_a_miss_on_every_launch_and_exits_2_as_no_answer_5193(
        tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    tool_call = ('{"type":"result","subtype":"success","is_error":false,"num_turns":1,'
                 '"result":"Bash({\\"command\\": \\"cat BAIL.md\\"})"}\n')
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(tool_call)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], env={"VERI_NO_VERDICT_RETRIES": "2"}, cwd=tmp_path)

    assert (launched, code, "unit.md: the contradiction grader gave no answer" in err) == (
        ["grade-contradiction"] * 3, 2, True), (code, out, err)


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


def test_a_row_another_unit_holds_listed_with_the_same_id_and_text_under_a_new_unit_exits_0_as_a_move_5973(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "a.md").write_text("Intro.\n")
    table = "| ID | Requirement | Why |\n|---|---|---|\n| RF1 | The loop repeats. | because |\n"
    (tmp_path / "REQUIREMENTS.md").write_text("## a.md\n\n" + table)
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\n### loop.md (new)\n\n" + table)

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)


def test_a_row_another_unit_holds_with_the_same_requirement_and_a_different_why_exits_2_naming_id_and_section_5973(tmp_path, run_cli):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "a.md").write_text("Intro.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text("## a.md\n\n" + head + "| RF1 | The loop repeats. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\n### loop.md (new)\n\n" + head + "| RF1 | The loop repeats. | another reason |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (
        2, "Requirement row ID new to the unit but already held by another section: RF1 (section: a.md)\n"), (code, out, err)


def test_a_held_row_listed_as_dropped_beside_a_new_row_puts_neither_it_nor_the_row_it_drops_to_the_grader_5973(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    prompts = []

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            prompts.append(f.read())
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | (dropped) | obsolete |\n"
        "| F9 | The widget is shiny. | gloss |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    held_and_new = ("(dropped)", "The widget is blue.", "The widget is round.", "The widget is shiny.")
    assert [tuple(text in p for text in held_and_new) for p in prompts] == [(False, False, True, True)], (code, out, err)


def test_a_held_row_listed_as_dropped_with_no_reword_exits_0_with_empty_stderr_5973(tmp_path, run_cli, grader_finds_no_contradiction):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| F7 | The widget is blue. | because |\n| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text("## Requirements\n\n### unit.md\n\n" + head + "| F7 | (dropped) | obsolete |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err) == (0, ""), (code, out, err)

"""In-process cases for veri/requirements_preflight.py, the module requirements-preflight.sh is a shim over: the rows an issue's tables clash on."""
import importlib
import os
import subprocess

import pytest
from requirements_preflight_support import NO_CONTRADICTION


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

"""In-process cases for veri/requirements_preflight.py: a taken numbered path and an acceptance criterion naming a graded unit."""
import importlib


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

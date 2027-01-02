"""add_ledger_step.py: skill-edit steps and their unit, replaces-case steps and kind marks."""
import importlib

import pytest
from add_ledger_step_support import (
    LEDGER,
    NOT_DURABLE,
    settled,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


UNQUOTED_REPLACES_STEP = (
    "tests/py/test_tick_ledger.py calls veri.tick_ledger.main(argv) for a ticked step, an unmatched matcher and `[]` "
    "and asserts return codes 0, 3 and 2 — every exit inside 0–3: replaces the tick-ledger.sh half of the foreign "
    "ledger-transform code case in skills/tdd/scripts/tests/tick-ledger.test.sh, the clear-refactor-pending.sh case "
    "staying with its assertion unmodified ⟦replaces-case⟧"
)


def test_main_refuses_a_replaces_case_step_with_unreadable_case_names_1538(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    code = add_ledger_step.main([str(ledger), "after", "b two", UNQUOTED_REPLACES_STEP])
    captured = capsys.readouterr()

    assert "tick-ledger.sh half of the foreign ledger-transform code case" in captured.out + captured.err
    assert (code, ledger.read_bytes()) == (1, LEDGER)


def test_main_reads_an_inserted_or_replaced_step_carrying_a_kind_mark_with_that_kind_1614(tmp_path, run_cli, add_ledger_step):
    from veri.ledger import ledger_steps

    for kind in ("full-suite", "human-owed", "diff-checked"):
        for where in ("after", "instead-of"):
            ledger = tmp_path / f"issue-42-{kind}-{where}.md"
            ledger.write_bytes(LEDGER)

            code, out, err = run_cli(
                add_ledger_step,
                [str(ledger), where, "b two", f"check it ⟦{kind}⟧"],
            )

            kinds = {record[6]: record[2] for record in ledger_steps(ledger.read_text())}
            added = [kinds[text] for text in kinds if text.startswith("check it")]
            assert (kind, where, code, added) == (kind, where, 0, [kind])


def test_main_refuses_a_replaces_case_step_with_an_unquoted_name_after_a_quoted_one_or_a_trailing_parenthetical_with_one_line_naming_it_1538(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    shapes = []
    for text in (
        "x: replaces 'a', b in t/x.test.sh ⟦replaces-case⟧",
        "x: replaces 'a' (from #12) in t/x.test.sh ⟦replaces-case⟧",
    ):
        ledger.write_bytes(LEDGER)
        code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])
        shapes.append((code, err.count("\n"), text in err, "Traceback" in err, ledger.read_bytes() == LEDGER))

    assert shapes == [(1, 1, True, False, True)] * 2


def test_main_refuses_a_replaces_case_step_mixing_quoted_and_unquoted_names_with_one_line_naming_it_1882(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    text = "x: replaces 'a', b, 'c' in t/x.test.sh ⟦replaces-case⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

    assert (code, err.count("\n"), text in err, ledger.read_bytes() == LEDGER) == (1, 1, True, True)


def test_main_refuses_an_added_skill_edit_step_whose_spec_requirements_restate_the_units_list_exactly_naming_the_unit_and_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    unit = "skills/foo/SKILL.md"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", f"⟦skill-edit⟧ regrade `{unit}` against A1"],
        cwd=tmp_path,
    )

    assert (code, out, unit in err, "row" in err, ledger.read_bytes()) == (2, "", True, True, LEDGER), err


def test_main_accepts_an_added_skill_edit_step_whose_spec_requirements_add_a_row_the_units_list_lacks_inserting_it_marked_added(tmp_path, run_cli, add_ledger_step):
    unit = "skills/foo/SKILL.md"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    step = f"⟦skill-edit⟧ regrade `{unit}` against A1"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)

    inserted = [line for line in ledger.read_text().splitlines() if f"regrade `{unit}`" in line]
    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None) == (0, 1, True), err


def test_main_accepts_an_added_skill_edit_step_whose_spec_requirements_reword_one_row_and_drop_another_inserting_it_marked_added(tmp_path, run_cli, add_ledger_step):
    unit = "skills/foo/SKILL.md"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is navy. | because |\n"
        "| A2 | (dropped) | shape |\n")
    step = f"⟦skill-edit⟧ regrade `{unit}` against A1"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)

    inserted = [line for line in ledger.read_text().splitlines() if f"regrade `{unit}`" in line]
    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None) == (0, 1, True), err


def test_4307_accepts_an_added_skill_edit_step_on_a_backticked_heading_unit_whose_unit_file_exists_inserting_it_marked_added(tmp_path, run_cli, add_ledger_step):
    heading = "Before the Red of a `⟦suite-repair⟧` step — is the suite still red?"
    unit = f"skills/foo/SKILL.md#{heading}"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / "skills/foo/SKILL.md").write_text(f"#### {heading}\n\nThe widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    step = f"⟦skill-edit⟧ regrade `{unit}` against A1"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)

    inserted = [line for line in ledger.read_text().splitlines() if f"regrade `{unit}`" in line]
    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None) == (0, 1, True), err


def test_2937_a_skill_edit_step_naming_no_backticked_unit_path_exits_2_with_one_stderr_line_naming_it_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### skills/vgroom/SKILL.md\n")

    try:
        code, out, err = run_cli(
            add_ledger_step,
            [str(ledger), "after", "b two", "⟦skill-edit⟧ regrade skills/vgroom/SKILL.md against A1"],
            cwd=tmp_path,
        )
    except TypeError as crash:
        pytest.fail(f"crashed with TypeError: {crash}")

    lines = err.splitlines()
    assert (code, out, len(lines), "backtick" in err, "TypeError" in err or "Traceback" in err, ledger.read_bytes()) == (2, "", 1, True, False, LEDGER), err


def test_3709_a_skill_edit_step_with_leading_whitespace_and_no_unit_is_refused_like_the_unspaced_one(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### skills/vgroom/SKILL.md\n")
    step = "⟦skill-edit⟧ regrade skills/vgroom/SKILL.md against A1"

    plain = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)
    spaced = run_cli(add_ledger_step, [str(ledger), "after", "b two", "  \t" + step], cwd=tmp_path)

    assert (plain[0], plain[1], "backtick" in plain[2]) == (2, "", True), plain
    assert (spaced[0], spaced[1], "backtick" in spaced[2], ledger.read_bytes()) == (2, "", True, LEDGER), spaced


def test_main_adds_a_step_that_only_mentions_the_skill_edit_mark_in_its_prose_as_a_plain_step_3544(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### .tdd/issue-1.md\n")
    text = "document the ⟦skill-edit⟧ marker in `.tdd/issue-1.md`"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ] " + text)]
    assert (code, settled(err), added) == (0, NOT_DURABLE, ["- [ ] " + text + " ⟦added⟧ ⟦criterion 2⟧"])


def test_main_refuses_a_trailing_skill_edit_step_whose_unit_file_is_missing_naming_the_unit_without_a_traceback_3544(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### .tdd/issue-1.md\n")
    text = "regrade `.tdd/issue-1.md` ⟦skill-edit⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    assert (code, ".tdd/issue-1.md" in err, "Traceback" in err or "FileNotFoundError" in err, ledger.read_bytes()) == (2, True, False, LEDGER), err


def test_main_refuses_a_skill_edit_step_whose_only_backticked_token_is_not_a_path_saying_no_unit_path_was_found_leaving_the_ledger_3564(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### skills/tdd/SCRIPTS.md\n")
    text = "⟦skill-edit⟧ regrade `parked` rows in skills/tdd/SCRIPTS.md"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    assert (code, out, "no unit path" in err, ledger.read_bytes()) == (2, "", True, LEDGER), err


def test_main_takes_a_bare_md_file_after_a_non_path_backticked_token_as_the_unit_naming_it_and_not_the_token_3564(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### README.md\n")
    text = "⟦skill-edit⟧ regrade `parked` rows in `README.md`"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    assert (code, "README.md: the unit file does not exist" in err, "no unit path" in err, "parked:" in err, ledger.read_bytes()) == (2, True, False, False, LEDGER), err


def test_main_takes_the_first_path_shaped_backticked_token_as_the_unit_skipping_an_earlier_non_path_one_3564(tmp_path, run_cli, add_ledger_step):
    unit = "skills/tdd/SCRIPTS.md"
    (tmp_path / "skills/tdd").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/tdd/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    text = f"⟦skill-edit⟧ regrade `parked` rows in `{unit}`"
    only_non_path = "⟦skill-edit⟧ regrade `parked` rows in the scripts doc"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)
    inserted = [line for line in ledger.read_text().splitlines() if f"`{unit}`" in line]
    refused, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", only_non_path], cwd=tmp_path)

    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None, refused) == (0, 1, True, 2), err


def test_main_refuses_a_restating_skill_edit_step_naming_the_path_shaped_unit_and_never_an_earlier_non_path_token_3564(tmp_path, run_cli, add_ledger_step):
    unit = "skills/tdd/SCRIPTS.md"
    (tmp_path / "skills/tdd").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    rows = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    (tmp_path / "skills/tdd/REQUIREMENTS.md").write_text(f"## {unit}\n\n{rows}")
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text(f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n{rows}")

    code, out, err = run_cli(
        add_ledger_step, [str(ledger), "after", "b two", f"⟦skill-edit⟧ regrade `parked` rows in `{unit}`"], cwd=tmp_path)

    assert (code, out, f"{unit}: the issue's Requirements restate" in err, "parked" in err, ledger.read_bytes()) == (2, "", True, False, LEDGER), err


def test_main_takes_a_slash_only_backticked_token_after_a_non_path_one_as_the_unit_naming_it_3564(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### scripts/foo.sh\n")

    code, out, err = run_cli(
        add_ledger_step, [str(ledger), "after", "b two", "⟦skill-edit⟧ regrade `parked` rows in `scripts/foo.sh`"], cwd=tmp_path)

    assert (code, out, "scripts/foo.sh: the unit file does not exist" in err, "parked" in err, "no unit path" in err, ledger.read_bytes()) == (2, "", True, False, False, LEDGER), err

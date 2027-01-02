"""In-process cases for veri/grade_prose.py: --signed and the units a branch signed."""
import importlib

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


SIG = " %s 2026-11-19 id prefix\n"


def test_4429_signed_units_decodes_a_heading_unit_and_finds_its_requirements_beside_the_file_named_before_the_hash(
        grade_prose):
    head = {"skills/tdd/GRADED": "skills/tdd/SKILL.md#Two%20words" + SIG % ("a" * 64)
            + "skills/tdd/SKILL.md#100%25%20a/b" + SIG % ("b" * 64)
            + "skills/tdd/SKILL.md#a%2520b" + SIG % ("c" * 64)}

    assert importlib.import_module("veri.graded_file").signed_units({}, head) == [
        ("skills/tdd/REQUIREMENTS.md", "skills/tdd/SKILL.md#Two words"),
        ("skills/tdd/REQUIREMENTS.md", "skills/tdd/SKILL.md#100% a/b"),
        ("skills/tdd/REQUIREMENTS.md", "skills/tdd/SKILL.md#a%20b")]


def test_4429_signed_units_lists_a_root_unit_beside_the_root_requirements_and_a_prompt_beside_its_own(grade_prose):
    head = {"GRADED": "README.md" + SIG % "c",
            "skills/tdd/GRADED": "skills/tdd/scripts/prompts/x.md" + SIG % "d"}

    assert importlib.import_module("veri.graded_file").signed_units({}, head) == [
        ("REQUIREMENTS.md", "README.md"), ("skills/tdd/scripts/prompts/REQUIREMENTS.md", "skills/tdd/scripts/prompts/x.md")]


def test_4429_signed_units_leaves_out_a_line_the_merge_base_holds_even_duplicated_but_lists_a_re_signed_one_once(
        grade_prose):
    main = "skills/tdd/SKILL.md#Kept%20heading" + SIG % "e"
    base = {"skills/tdd/GRADED": main + "skills/tdd/SKILL.md" + SIG % "f"}
    head = {"skills/tdd/GRADED": main + "skills/tdd/SKILL.md" + SIG % "g" + main + "skills/tdd/SKILL.md" + SIG % "g"}

    assert importlib.import_module("veri.graded_file").signed_units(base, head) == [("skills/tdd/REQUIREMENTS.md", "skills/tdd/SKILL.md")]


@pytest.mark.parametrize("argv", [["--signed"], ["--signed", "a", "b"]])
def test_4429_signed_without_exactly_one_base_exits_2_with_its_usage_starting_nothing(run_cli, grade_prose, fake_processes,
                                                                                      argv):
    fake = fake_processes.answers({})

    code, out, err = run_cli(grade_prose, argv)

    assert (code, out, "--signed <base>" in err, fake.argvs) == (2, "", True, []), err


def test_4429_signed_units_lists_no_unit_for_a_blank_line_in_a_graded_file(grade_prose):
    head = {"skills/tdd/GRADED": "\n" + "skills/tdd/SKILL.md" + SIG % "h" + "\n"}

    assert importlib.import_module("veri.graded_file").signed_units({}, head) == [("skills/tdd/REQUIREMENTS.md", "skills/tdd/SKILL.md")]


def test_5050_signed_leaves_out_a_unit_the_branch_signed_whose_graded_signature_is_current(
        tmp_path, monkeypatch, run_cli, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)
    graded = "unit.md" + SIG % "f361d178d1bf7ebb72a81b0081587b3f694b6e7676453da140311f85bba28073"
    (tmp_path / "GRADED").write_text(graded)
    monkeypatch.setattr(importlib.import_module("veri.graded_file"), "graded_at", lambda rev: {} if rev == "base" else {"GRADED": graded})

    code, out, err = run_cli(grade_prose, ["--signed", "base"], cwd=tmp_path)

    assert (code, out, (tmp_path / "GRADED").read_text()) == (0, "", graded), err


def test_5050_signed_still_lists_a_unit_the_branch_signed_whose_graded_signature_is_stale(
        tmp_path, monkeypatch, run_cli, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)
    graded = "unit.md" + SIG % ("0" * 64)
    (tmp_path / "GRADED").write_text(graded)
    monkeypatch.setattr(importlib.import_module("veri.graded_file"), "graded_at", lambda rev: {} if rev == "base" else {"GRADED": graded})

    code, out, err = run_cli(grade_prose, ["--signed", "base"], cwd=tmp_path)

    assert (code, out) == (0, "REQUIREMENTS.md\tunit.md\n"), err

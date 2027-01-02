"""In-process cases for veri/skill_edit_step.py: a unit that is a heading of a file."""
import importlib
import subprocess

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


HEADED_UNIT = "# Title\n\nIntro.\n\n## Part A\n\nThe widget is painted a deep blue.\n\n## Part B\n\nOther.\n"


def _heading_unit_case(skill_edit, tmp_path, monkeypatch, fake_processes, grades, edit=None, author_rc=0, seen=None):
    """A step on the heading unit `unit.md#Part A`: the list holds A1 under it, the issue adds A2. `grades` are the
    grader's exit codes in order; `edit` is what the author writes over unit.md."""
    leaf = importlib.import_module("veri.leaf")
    graded = []
    launched = []

    def grade(path, unit):
        graded.append(unit)
        (tmp_path / "GRADED").write_text("sig\n")
        return grades[len(graded) - 1], ""

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        if seen is not None:
            seen.append((tmp_path / "unit.md").read_text())
        (tmp_path / "unit.md").write_text(edit)
        return subprocess.CompletedProcess([name], author_rc, b"", None)

    skill_edit_step = skill_edit(unit=HEADED_UNIT, listing=(
        "## unit.md#Part A\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"),
        issue=("## Problem\n\nText.\n\n## Requirements\n\n### unit.md#Part A\n\n"
               "| ID | Requirement | Why |\n|---|---|---|\n| A2 | The widget is deep. | depth |\n"),
        grade=grade, author=None, run=None).step
    skill_edit_guard = skill_edit_step.skill_edit_guard
    monkeypatch.setattr(skill_edit_guard, "_git_lines", lambda *a: ["unit.md", "REQUIREMENTS.md", "GRADED"]
                        if a[0] == "diff" else [])
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(leaf, "launch", launch)
    fake = fake_processes.answers({"": lambda line, **kw: (0, "abc1234\n", "")})
    return skill_edit_step, fake, graded, launched


def test_a_step_on_a_heading_unit_applies_its_rows_under_its_heading_in_the_list_beside_its_file_and_creates_no_file_of_its_name_4210(tmp_path, monkeypatch, run_cli, fake_processes, skill_edit):
    skill_edit_step, fake, graded, launched = _heading_unit_case(skill_edit, tmp_path, monkeypatch, fake_processes, [0])

    code, out, err = run_cli(skill_edit_step, ["issue.md", "unit.md#Part A"])

    requirements = importlib.import_module("veri.requirements")
    ids = [r.split("\t")[0] for r in requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "unit.md#Part A").splitlines()]
    commits = [a for a in fake.argvs if a[:2] == ["git", "commit"]]
    assert (code, ids, graded, launched) == (3, ["A1", "A2"], ["unit.md#Part A"], []), (code, out, err)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["GRADED", "REQUIREMENTS.md", "issue.md", "unit.md"]
    assert len(commits) == 1 and "unit.md#Part A" not in commits[0], commits


def test_a_step_on_a_heading_unit_whose_author_edits_its_file_commits_the_file_not_a_path_of_the_units_name_4210(tmp_path, monkeypatch, run_cli, fake_processes, skill_edit):
    edited = HEADED_UNIT.replace("deep blue.", "deep, deep blue.")
    skill_edit_step, fake, graded, launched = _heading_unit_case(skill_edit, tmp_path, monkeypatch, fake_processes, [1, 0], edited)

    code, out, err = run_cli(skill_edit_step, ["issue.md", "unit.md#Part A"], env={"VERI_SKILL_EDIT_BUDGET": "1"})

    adds = [a for a in fake.argvs if a[:2] == ["git", "add"]]
    assert (code, launched, (tmp_path / "unit.md").read_text()) == (0, ["author-skill-edit-1"], edited), (code, out, err)
    assert len(adds) == 1 and "unit.md" in adds[0] and "unit.md#Part A" not in adds[0], adds


def test_an_added_step_on_a_heading_unit_graded_pass_with_a_stale_graded_line_refreshes_the_signature_and_exits_3_4210(tmp_path, monkeypatch, skill_edit, run_cli):
    grade_prose = importlib.import_module("veri.grade_prose")
    unit = "unit.md#Part A"

    def grade(path, unit):
        importlib.import_module("veri.graded_file").record_graded(unit, grade_prose.signature(path, unit, units=[unit]), "g2")
        return 0, ""

    case = skill_edit(unit=HEADED_UNIT, listing=(
        "## unit.md#Part A\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"),
        grade=grade, author=1)
    skill_edit_step, commands = case.step, case.commands
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "m"})
    importlib.import_module("veri.graded_file").record_graded(unit, grade_prose.signature("REQUIREMENTS.md", unit, units=[unit]), "g1")
    (tmp_path / "unit.md").write_text(HEADED_UNIT.replace("deep blue.", "deep, deep blue."))
    stale = (tmp_path / "GRADED").read_text()

    code, out, err = run_cli(skill_edit_step, ["--added", "refresh part A", "issue.md", unit])

    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert (code, len(commits)) == (3, 1), (code, out, err)
    assert (tmp_path / "GRADED").read_text() != stale


def test_a_heading_unit_whose_author_attempts_are_rejected_starts_each_from_its_file_as_it_was_and_leaves_it_so_4210(tmp_path, monkeypatch, run_cli, fake_processes, skill_edit):
    edited = HEADED_UNIT.replace("deep blue.", "pale green.")
    seen = []
    skill_edit_step, fake, graded, launched = _heading_unit_case(skill_edit, tmp_path, monkeypatch, fake_processes, [1, 1, 1], edited,
                                                                 seen=seen)

    code, out, err = run_cli(skill_edit_step, ["issue.md", "unit.md#Part A"], env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert (code, seen, (tmp_path / "unit.md").read_text()) == (1, [HEADED_UNIT, HEADED_UNIT], HEADED_UNIT), (code, out, err)


def test_a_heading_unit_whose_author_leaf_fails_after_editing_its_file_restores_the_file_and_exits_2_4210(tmp_path, monkeypatch, run_cli, fake_processes, skill_edit):
    edited = HEADED_UNIT.replace("deep blue.", "pale green.")
    skill_edit_step, fake, graded, launched = _heading_unit_case(skill_edit, tmp_path, monkeypatch, fake_processes, [1], edited,
                                                                 author_rc=1)

    code, out, err = run_cli(skill_edit_step, ["issue.md", "unit.md#Part A"], env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert (code, launched, (tmp_path / "unit.md").read_text()) == (2, ["author-skill-edit-1"], HEADED_UNIT), (code, out, err)


def test_a_change_step_on_a_heading_unit_whose_author_edits_its_file_counts_the_prose_as_changed_and_exits_0_4210(tmp_path, monkeypatch, run_cli, fake_processes, skill_edit):
    edited = HEADED_UNIT.replace("deep blue.", "deep, deep blue.")
    skill_edit_step, fake, graded, launched = _heading_unit_case(skill_edit, tmp_path, monkeypatch, fake_processes, [0, 0], edited)

    code, out, err = run_cli(skill_edit_step, ["--change", "say deep twice", "issue.md", "unit.md#Part A"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert (code, launched, (tmp_path / "unit.md").read_text()) == (0, ["author-skill-edit-1"], edited), (code, out, err)


def test_a_step_dropping_every_row_of_a_heading_unit_commits_the_list_without_its_section_and_leaving_no_graded_line_5992(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    before = "## other.md\n\n" + head + "| B1 | The gadget is red. | because |\n\n"
    emptied = "## unit.md#Part A\n\n" + head + "| A1 | The widget is blue. | because |\n\n"
    after = "## unit.md#Part B\n\n" + head + "| C1 | The widget is other. | because |\n"
    case = skill_edit(
        unit=HEADED_UNIT, listing=before + emptied + after,
        issue="## Requirements\n\n### unit.md#Part A\n\n" + head + "| A1<reword> | (dropped) | Gone. |\n")
    kept = "other.md sig 2026-01-01 id1 tpl\nunit.md#Part%20B sig 2026-01-01 id3 tpl\n"
    (tmp_path / "GRADED").write_text(kept + "unit.md#Part%20A sig 2026-01-01 id2 tpl\n")

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md#Part A"])

    adds = [sorted(c[2:]) for c in case.commands if c[:2] == ["git", "add"]]
    commits = [sorted(c[5:]) for c in case.commands if c[:2] == ["git", "commit"]]
    assert (code, adds, commits, (tmp_path / "REQUIREMENTS.md").read_text(), (tmp_path / "GRADED").read_text()) == \
        (0, [["GRADED", "REQUIREMENTS.md"]], [["GRADED", "REQUIREMENTS.md"]], before + after, kept), (code, out, err, case.commands)


def test_apply_dropping_only_some_rows_of_a_heading_unit_keeps_its_heading_and_table_header_with_the_rows_still_held_5992(tmp_path, skill_edit):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    before = "## other.md\n\n" + head + "| B1 | The gadget is red. | because |\n\n"
    dropped = "| A1 | The widget is blue. | because |\n"
    held = "| A2 | The widget is round. | shape |\n\n"
    after = "## unit.md#Part B\n\n" + head + "| C1 | The widget is other. | because |\n"
    skill_edit_step = skill_edit(
        unit=HEADED_UNIT, listing=before + "## unit.md#Part A\n\n" + head + dropped + held + after,
        issue="## Requirements\n\n### unit.md#Part A\n\n" + head + "| A1<reword> | (dropped) | Gone. |\n",
        stubbed=False).step

    skill_edit_step.apply(str(tmp_path / "issue.md"), "unit.md#Part A")

    assert (tmp_path / "REQUIREMENTS.md").read_text() == before + "## unit.md#Part A\n\n" + head + held + after


def test_prose_owed_exits_0_once_the_heading_is_deleted_after_a_step_dropped_every_row_of_its_unit_5992(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    case = skill_edit(
        unit=HEADED_UNIT, listing="## unit.md#Part A\n\n" + head + "| A1 | The widget is blue. | because |\n",
        issue="## Requirements\n\n### unit.md#Part A\n\n" + head + "| A1<reword> | (dropped) | Gone. |\n")
    dropped, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md#Part A"])
    assert dropped == 0, (out, err)
    (tmp_path / "unit.md").write_text("# Title\n\nIntro.\n\n## Part B\n\nOther.\n")

    code, out, err = run_cli(importlib.import_module("veri.prose_owed"), [str(tmp_path)])

    assert (code, out) == (0, ""), err

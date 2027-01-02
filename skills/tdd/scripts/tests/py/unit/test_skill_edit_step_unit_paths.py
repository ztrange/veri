"""In-process cases for veri/skill_edit_step.py: the requirements list and heading of a unit below the root."""
import os

import pytest
from skill_edit_step_support import UNIT_TEXT, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_apply_reads_no_rows_for_a_unit_below_the_root_under_a_heading_holding_only_its_basename_1959(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | The widget is round. | shape |\n",
        stubbed=False).step
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "SKILL.md").write_text("The widget is painted a deep blue.\n")
    original = (
        "## SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    (tmp_path / "sub" / "REQUIREMENTS.md").write_bytes(original.encode())

    skill_edit_step.apply(str(tmp_path / "issue.md"), "sub/SKILL.md")

    assert (tmp_path / "sub" / "REQUIREMENTS.md").read_bytes() == original.encode()


def test_apply_adds_the_rows_under_a_repo_relative_path_heading_to_the_list_beside_a_unit_below_the_root_1959(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### skills/vdev/SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | The widget is round. | shape |\n",
        stubbed=False).step
    (tmp_path / "skills" / "vdev").mkdir(parents=True)
    (tmp_path / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "skills" / "vdev" / "REQUIREMENTS.md").write_text(
        "## skills/vdev/SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "skills/vdev/SKILL.md")

    rows = [line for line in (tmp_path / "skills" / "vdev" / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| A")]
    assert rows == [
        "| A1 | The widget is blue. | because |",
        "| A2 | The widget is round. | shape |",
    ], rows


def test_apply_reads_no_rows_for_a_unit_under_a_heading_naming_a_different_units_repo_relative_path_1959(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### skills/other/SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | The widget is round. | shape |\n",
        stubbed=False).step
    (tmp_path / "skills" / "vdev").mkdir(parents=True)
    (tmp_path / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\n")
    original = (
        "## SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    (tmp_path / "skills" / "vdev" / "REQUIREMENTS.md").write_bytes(original.encode())

    skill_edit_step.apply(str(tmp_path / "issue.md"), "skills/vdev/SKILL.md")

    assert (tmp_path / "skills" / "vdev" / "REQUIREMENTS.md").read_bytes() == original.encode()


def test_apply_makes_the_issue_rows_the_new_list_beside_a_unit_with_no_requirements_list_1959(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### skills/vdev/SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n",
        stubbed=False).step
    (tmp_path / "skills" / "vdev").mkdir(parents=True)
    (tmp_path / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\n")

    skill_edit_step.apply(str(tmp_path / "issue.md"), "skills/vdev/SKILL.md")

    rows = [line for line in (tmp_path / "skills" / "vdev" / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| A")]
    assert rows == ["| A1 | The widget is blue. | because |"], rows


def test_apply_appends_the_issue_rows_as_a_new_section_beside_a_list_holding_only_another_units_section_1959(tmp_path, skill_edit):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### skills/vdev/SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n",
        stubbed=False).step
    (tmp_path / "skills" / "vdev").mkdir(parents=True)
    (tmp_path / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\n")
    other = ("## skills/other/SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
             "| B1 | The gadget is red. | colour |\n")
    listing = tmp_path / "skills" / "vdev" / "REQUIREMENTS.md"
    listing.write_text(other)

    skill_edit_step.apply(str(tmp_path / "issue.md"), "skills/vdev/SKILL.md")

    text = listing.read_text()
    assert text.startswith(other), text
    assert "## skills/vdev/SKILL.md" in text.splitlines(), text
    assert "| A1 | The widget is blue. | because |" in text.splitlines(), text


def test_apply_moves_a_units_own_table_into_a_list_holding_only_another_units_section_leaving_that_section_unchanged_1959(tmp_path, skill_edit):
    skill_edit_step = skill_edit(unit=None, listing=None, stubbed=False).step
    (tmp_path / "skills" / "vdev").mkdir(parents=True)
    unit = tmp_path / "skills" / "vdev" / "SKILL.md"
    unit.write_text(
        "Prose.\n\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    other = ("## skills/other/SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
             "| B1 | The gadget is red. | colour |\n")
    listing = tmp_path / "skills" / "vdev" / "REQUIREMENTS.md"
    listing.write_text(other)

    skill_edit_step.apply(str(tmp_path / "issue.md"), "skills/vdev/SKILL.md")

    text = listing.read_text()
    assert text.startswith(other), text
    assert "## skills/vdev/SKILL.md" in text.splitlines(), text
    assert "| A1 | The widget is blue. | because |" in text.splitlines(), text
    assert "## Requirements" not in unit.read_text().splitlines(), unit.read_text()


def test_apply_creating_a_new_unit_in_a_cloud_root_session_hands_every_directory_it_creates_to_uid_1000_issue_5983(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### .claude/skills/check/SKILL.md (new)\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n",
        stubbed=False).step
    chowned = []
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((os.path.abspath(target), uid, gid)))

    skill_edit_step.apply(str(tmp_path / "issue.md"), ".claude/skills/check/SKILL.md")

    created = [str(tmp_path / level) for level in (".claude", ".claude/skills", ".claude/skills/check")]
    assert [level for level in created if (level, 1000, 1000) not in chowned] == [], chowned


def test_apply_creating_a_new_unit_in_a_cloud_root_session_hands_the_unit_file_and_its_requirements_list_to_uid_1000_issue_5983(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### .claude/skills/check/SKILL.md (new)\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n",
        stubbed=False).step
    handed = []
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: handed.append(
        (os.path.abspath(target), uid, gid, os.path.exists(target))))

    skill_edit_step.apply(str(tmp_path / "issue.md"), ".claude/skills/check/SKILL.md")

    written = [str(tmp_path / ".claude/skills/check" / name) for name in ("SKILL.md", "REQUIREMENTS.md")]
    assert [path for path in written if (path, 1000, 1000, True) not in handed] == [], handed


def test_apply_on_an_existing_unit_in_a_cloud_root_session_hands_the_requirements_list_it_creates_to_uid_1000_issue_5983(tmp_path, skill_edit, monkeypatch):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### moved/SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n\n"
        "### written/SKILL.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| B1 | The gadget is red. | colour |\n",
        stubbed=False).step
    table = "\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    for name, text in (("moved", UNIT_TEXT + table), ("written", UNIT_TEXT)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "SKILL.md").write_text(text)
    handed = []
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: handed.append(
        (os.path.abspath(target), uid, gid)))

    for name in ("moved", "written"):
        skill_edit_step.apply(str(tmp_path / "issue.md"), name + "/SKILL.md")

    created = [str(tmp_path / name / "REQUIREMENTS.md") for name in ("moved", "written")]
    assert [path for path in created if (path, 1000, 1000) not in handed] == [], handed


@pytest.mark.parametrize("remote, euid", [("true", 1000), ("false", 0)])
def test_apply_creating_a_new_unit_outside_a_cloud_root_session_makes_its_directories_with_no_chown_issue_5983(
        tmp_path, skill_edit, monkeypatch, remote, euid):
    skill_edit_step = skill_edit(
        unit=None, listing=None,
        issue="## Requirements\n\n### .claude/skills/check/SKILL.md (new)\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n",
        stubbed=False).step
    chowned = []
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((os.path.abspath(target), uid, gid)))

    skill_edit_step.apply(str(tmp_path / "issue.md"), ".claude/skills/check/SKILL.md")

    assert ((tmp_path / ".claude/skills/check").is_dir(), chowned) == (True, [])

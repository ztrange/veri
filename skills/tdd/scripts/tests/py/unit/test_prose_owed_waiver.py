"""A unit a pending skill-edit step will regrade is waived, not owed."""
import pytest

import prose_owed


def test_4709_a_unit_named_on_an_unchecked_step_only_quoting_skill_edit_in_its_prose_stays_owed(
        tmp_path, fake_processes, run_cli):
    unit = "skills/vstop/SKILL.md"
    (tmp_path / "skills" / "vstop").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## " + unit + "\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(
        "- [ ] document the `\u27e6skill-edit\u27e7` mark in `" + unit + "` \u27e6criterion 1\u27e7\n")
    fake_processes.answers({"git symbolic-ref --short HEAD": (0, "tdd/7-some-slug\n", "")})

    code, out, err = run_cli(prose_owed, [str(tmp_path)])

    assert (code, out.split()) == (1, [unit]), (code, out, err)


@pytest.mark.parametrize("text", ["xREADME.md", "a-README.md", "README.mdx", "README.md/x", "README.md-x"])
def test_5244_names_path_does_not_name_a_path_glued_to_a_word_character_a_hyphen_or_a_slash(text):
    assert prose_owed.names_path(text, "README.md") is False


@pytest.mark.parametrize("text", ["README.md", "README.md#Head", "edit README.md.", "fix README.md, then"])
def test_5244_names_path_names_a_whole_path_alone_before_a_heading_or_before_trailing_punctuation(text):
    assert prose_owed.names_path(text, "README.md") is True

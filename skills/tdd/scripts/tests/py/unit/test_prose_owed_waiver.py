"""A unit a pending skill-edit step will regrade is waived, not owed."""
import pytest

import prose_owed


def test_4709_a_unit_named_on_an_unchecked_step_only_quoting_skill_edit_in_its_prose_stays_owed():
    unit = "skills/vstop/SKILL.md"
    ledger = "- [ ] document the `⟦skill-edit⟧` mark in `" + unit + "` ⟦criterion 1⟧\n"
    assert prose_owed.waive(ledger, [unit]) == ([unit], [])


@pytest.mark.parametrize("text", ["xREADME.md", "a-README.md", "README.mdx", "README.md/x", "README.md-x"])
def test_5244_names_path_does_not_name_a_path_glued_to_a_word_character_a_hyphen_or_a_slash(text):
    assert prose_owed.names_path(text, "README.md") is False


@pytest.mark.parametrize("text", ["README.md", "README.md#Head", "edit README.md.", "fix README.md, then"])
def test_5244_names_path_names_a_whole_path_alone_before_a_heading_or_before_trailing_punctuation(text):
    assert prose_owed.names_path(text, "README.md") is True

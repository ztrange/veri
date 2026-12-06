"""A unit a pending skill-edit step will regrade is waived, not owed."""
import pytest

import prose_owed


def test_2081_unit_named_on_an_unchecked_skill_edit_step_is_waived_and_no_longer_owed():
    step = "- [ ] ⟦skill-edit⟧ regrade `skills/vstop/SKILL.md` against X1 ⟦added⟧ ⟦criterion 1⟧"
    ledger = "- [x] an earlier step\n" + step + "\n"
    owed, waived = prose_owed.waive(ledger, ["skills/vstop/SKILL.md"])
    assert owed == []
    assert waived == [("skills/vstop/SKILL.md", step)]


def test_2081_unit_without_an_unchecked_skill_edit_step_naming_it_stays_owed():
    unit = "skills/vstop/SKILL.md"
    ledgers = [
        "- [x] an earlier step\n",
        "- [x] ⟦skill-edit⟧ regrade `" + unit + "` against X1\n",
        "- [ ] ⟦skill-edit⟧ regrade `skills/other/SKILL.md` against X1\n",
    ]
    for ledger in ledgers:
        assert prose_owed.waive(ledger, [unit]) == ([unit], [])


def test_2081_only_the_unit_a_pending_skill_edit_step_names_is_waived_and_another_stays_owed():
    u, v = "skills/vstop/SKILL.md", "skills/veri-go/SKILL.md"
    step = "- [ ] ⟦skill-edit⟧ regrade `" + u + "` against X1 ⟦added⟧ ⟦criterion 1⟧"
    owed, waived = prose_owed.waive(step + "\n", [u, v])
    assert owed == [v]
    assert waived == [(u, step)]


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

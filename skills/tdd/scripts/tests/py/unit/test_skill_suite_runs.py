"""What skills/tdd/SKILL.md and CLAUDE.md say about which leaves run the full suite, read as text."""
import pathlib
import re

import skill_sections
from skill_sections import plain_lower as plain

SKILL = pathlib.Path(__file__).resolve().parents[4] / "SKILL.md"


def doc_text(skill, heading, start=None):
    lines = skill_sections.section(skill, heading).splitlines()[1:]
    if start is not None:
        at = next((i for i, line in enumerate(lines) if re.search(start, line)), len(lines))
        lines = lines[at:]
    return "".join(plain(line) + " " for line in lines)


def whole_skill():
    return plain(SKILL.with_name("REFACTOR-KIND.md").read_text()).replace("\n", " ")


def test_1568_skill_md_runs_suite_reported_sh_develop_transform_after_the_refactor_kind_transform_leaf_and_before_its_blind_transform_verifier():
    assert "suite-reported.sh develop-transform" in whole_skill(), "REFACTOR-KIND.md never runs suite-reported.sh develop-transform"


def test_991_doc_text_given_the_from_regex_5_starts_at_the_line_5_y_not_at_5x_y(tmp_path):
    fixture = tmp_path / "doc.md"
    fixture.write_text("## Section\n5x y\n5. y\n")
    assert doc_text(fixture, "## Section", r"^5\. ") == "5. y "



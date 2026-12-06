"""PLAN-MARKS.md's paragraph on the guard-subject marker."""
import re

from conftest import SCRIPTS


def test_skill_md_guard_subject_paragraph_names_a_pytest_guard_suite_and_conftest_and_says_the_path_is_matched_exactly_1775():
    text = (SCRIPTS.parent / "PLAN-MARKS.md").read_text()
    paragraph = next(
        p
        for p in re.split(r"\n\s*\n", text)
        if "⟦guard-subject: <path>⟧" in p and "guard suite" in p
    )
    flat = " ".join(paragraph.split())
    repo = SCRIPTS.parent.parent.parent
    paths = re.findall(r"skills/tdd/scripts/tests/py/\w+\.py", flat)
    assert "skills/tdd/scripts/tests/py/conftest.py" in paths
    assert "skills/tdd/scripts/tests/py/test_no_tracked_artifacts.py" in paths
    for path in paths:
        assert (repo / path).is_file(), path

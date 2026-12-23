"""Cases for which suites still read the cost check's crossing branch, OVER-BUDGET.md, by its content."""
import pathlib

import pytest

import subsection_readers
from skill_sections import without_green

TESTS_PY = pathlib.Path(__file__).resolve().parent.parent
SKILL_MD = TESTS_PY.parents[2] / "SKILL.md"
OVER_BUDGET_MD = SKILL_MD.with_name("OVER-BUDGET.md")
HEADING = "#### The step's cost check"

MARKERS = (
    "The step's cost check", "cost check", "develop-over-budget", "step-over-budget",
    "over-budget-answer", "at=over-budget", "- **exit 3",
)

ALLOWED = {
    "test_skill_event_marks.py::test_the_exit_3_case_still_names_a_mark_planted_in_the_exit_3_branch_by_its_line":
        "plants a mark in a copy of the subsection and checks the guard names it",
    "unit/test_skill_green_split.py::test_1379_skill_md_s_every_add_ledger_step_sh_call_site_says_its_exit_2_bails_with_cause_step_add_refused":
        "carves the subsection out by its heading to read the other add-ledger-step call sites",
}


SPEC = subsection_readers.Subsection(
    HEADING, MARKERS, source_names=subsection_readers.SKILL_NAMES + r"|OVER_BUDGET(?:_MD)?", gate=("SKILL", "OVER_BUDGET"))


def _subsection_and_rest():
    return subsection_readers.flat(OVER_BUDGET_MD.read_text(encoding="utf-8")), subsection_readers.flat(
        without_green(SKILL_MD.read_text(encoding="utf-8")) + "\n" + SKILL_MD.with_name("GREEN.md").read_text(encoding="utf-8"))


@pytest.mark.tree_audit("every test file under skills/tdd/scripts/tests/py")
def test_every_remaining_case_reading_the_cost_check_subsection_by_its_content_is_on_the_mechanical_allow_list(tests_py_index):
    subsection, rest = _subsection_and_rest()
    stray = subsection_readers.stray_cases(tests_py_index, ALLOWED, SPEC, subsection, rest, TESTS_PY, __file__)
    assert stray == [], "cases read the cost-check subsection by content and are neither mechanical nor allow-listed:\n" + "\n".join(stray)
    lost = subsection_readers.lost_cases(tests_py_index, ALLOWED, SPEC, subsection, rest, TESTS_PY, __file__)
    assert lost == [], "allow-listed entries no longer read the cost-check subsection:\n" + "\n".join(lost)

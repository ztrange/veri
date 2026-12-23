"""Cases for which suites still read RED.md's `## Red — one failing test (developer leaf), then verify-red (blind)` subsection by its content."""
import pathlib

import pytest

import subsection_readers
from skill_sections import without_green, without_red

TESTS_PY = pathlib.Path(__file__).resolve().parent.parent
SKILL_MD = TESTS_PY.parents[2] / "SKILL.md"
RED_MD = SKILL_MD.with_name("RED.md")
PREFIX = "## Red"
HEADING = "## Red — one failing test (developer leaf), then verify-red (blind)"

MARKERS = (
    HEADING, "red-prediction.md", "red-divergence.sh", "develop-replaces-report", "unreplaced-cases.sh",
)

ALLOWED = {
    "unit/test_skill_green_split.py::test_1546_skill_md_never_runs_replaces_case_survivors_sh_at_any_place_it_names_it_as_a_run_before_the_last_place_it_runs_unreplaced_cases_sh":
        "document-wide; orders every survivors run after the last unreplaced-cases.sh run",
    "unit/test_skill_leaf_launch.py::test_blind_re_admits_the_pin_launch_with_one_to_five_test_ids_after_the_spec_file":
        "plants ids into the one pin launch line it finds, to run the leaf-launch guard on it; not Red's prose",
    "unit/test_skill_leaf_launch.py::test_blind_re_refuses_the_pin_launch_with_six_ids_free_text_or_a_rationale_file_after_the_spec_file":
        "plants ids into the one pin launch line it finds, to run the leaf-launch guard on it; not Red's prose",
}


SPEC = subsection_readers.Subsection(HEADING, MARKERS, PREFIX)


def _subsection_and_rest():
    red = RED_MD.read_text(encoding="utf-8")
    rest = without_green(without_red(SKILL_MD.read_text(encoding="utf-8"))) + "\n" + SKILL_MD.with_name("GREEN.md").read_text(encoding="utf-8")
    return subsection_readers.flat(red[red.index(HEADING):]), subsection_readers.flat(rest)


def _readers(entry, subsection, rest):
    return subsection_readers.readers(entry, subsection, rest, SPEC)


@pytest.mark.tree_audit("every test file under skills/tdd/scripts/tests/py")
def test_every_remaining_case_reading_the_red_subsection_by_its_content_is_on_the_mechanical_allow_list(tests_py_index):
    subsection, rest = _subsection_and_rest()
    stray = subsection_readers.stray_cases(tests_py_index, ALLOWED, SPEC, subsection, rest, TESTS_PY, __file__)
    assert stray == [], "cases read the Red subsection by content and are neither mechanical nor allow-listed:\n" + "\n".join(stray)
    lost = subsection_readers.lost_cases(tests_py_index, ALLOWED, SPEC, subsection, rest, TESTS_PY, __file__)
    assert lost == [], "allow-listed entries no longer read the Red subsection:\n" + "\n".join(lost)

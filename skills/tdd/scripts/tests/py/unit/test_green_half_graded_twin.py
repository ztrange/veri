"""In-process cases for veri/green_half.py: a graded twin step's grading before the tick (#5308)."""
import pytest
from green_half_support import make_green


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


def test_5308_a_graded_twin_step_whose_only_changed_unit_is_its_named_one_is_graded_then_ticked(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 1⟧"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, "skills/tdd/JOURNAL.md\n")})

    names = fake.names()
    graded = fake.call("grade-prose.sh") if "grade-prose.sh" in names else None
    assert code == 0
    assert graded is not None
    assert (graded[1][0].endswith("REQUIREMENTS.md"), graded[1][1:]) == (True, ("skills/tdd/JOURNAL.md",))
    assert names.index("graded-changed.sh") < names.index("grade-prose.sh") < names.index("tick-ledger.sh")
    assert "- [x] %s ⟂ refactor pending" % twin in (green.wt / ".tdd" / "issue-12.md").read_text()


def test_5308_a_graded_twin_step_naming_a_heading_unit_with_spaces_whose_only_changed_unit_it_is_is_graded_then_ticked(green):
    unit = "skills/tdd/SKILL.md#Green 3: the tick"
    twin = "pin the tick ⟦graded-twin: %s⟧ ⟦criterion 1⟧" % unit
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, unit + "\n")})

    names = fake.names()
    graded = fake.call("grade-prose.sh") if "grade-prose.sh" in names else None
    assert (code, graded[1][1:] if graded else None) == (0, (unit,))
    assert names.index("graded-changed.sh") < names.index("grade-prose.sh") < names.index("tick-ledger.sh")


def test_5308_a_graded_twin_step_whose_changed_units_include_another_still_stops_at_graded_changed_with_nothing_ticked(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 1⟧"
    printed = "skills/tdd/JOURNAL.md\nskills/tdd/SKILL.md\n"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, printed)})

    names = fake.names()
    assert (code, names[-1], "grade-prose.sh" in names, "tick-ledger.sh" in names) == (1, "graded-changed.sh", False, False)
    assert out.splitlines()[-1].startswith("stopped at 3 graded-changed.sh")


def test_5308_a_graded_twin_step_whose_graded_changed_exits_0_is_not_graded_and_ticks_and_commits_as_any_step(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=twin)

    names = fake.names()
    assert code == 0
    assert "grade-prose.sh" not in names
    assert names.index("graded-changed.sh") < names.index("tick-ledger.sh")
    assert fake.call("git", "commit")[1] == ("commit", "-m", "feat: pin the bail cause (#12)")
    assert "- [x] %s ⟂ refactor pending" % twin in (green.wt / ".tdd" / "issue-12.md").read_text()


def test_5308_a_graded_twin_step_whose_grade_prose_exits_2_stops_with_nothing_ticked_or_committed(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, "skills/tdd/JOURNAL.md\n"),
                                                     ("grade-prose.sh", None): (2, "")})

    names = fake.names()
    assert (code, names[-1], "tick-ledger.sh" in names, "commit" in [c[1][0] for c in fake.calls if c[0] == "git"]) == (
        2, "grade-prose.sh", False, False)
    assert out.splitlines()[-1].startswith("stopped at 3 grade-prose.sh")
    assert out.splitlines()[-1].endswith("exit 2")


def test_5308_a_graded_twin_step_whose_grade_prose_rejects_ticks_nothing_and_leaves_a_verify_green_reject(green):
    twin = "pin the bail cause ⟦graded-twin: skills/tdd/JOURNAL.md⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=twin, answers={("graded-changed.sh", None): (1, "skills/tdd/JOURNAL.md\n"),
                                                     ("grade-prose.sh", None): (1, "VERDICT: REJECT\nrow VL1 unmet\n")})

    names = fake.names()
    tdd = green.wt / ".tdd"
    exit_file = tdd / "verdict-green.exit"
    reason_file = tdd / "verify-green.reason"
    assert (code, "tick-ledger.sh" in names, "commit" in [c[1][0] for c in fake.calls if c[0] == "git"]) == (
        1, False, False)
    assert (exit_file.read_text().strip() if exit_file.exists() else None) == "1"
    assert "row VL1 unmet" in (reason_file.read_text() if reason_file.exists() else "")

"""In-process cases for veri/skill_edit_step.py: the blocks an author attempt may change."""
import importlib

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_an_author_attempt_rewriting_a_paragraph_holding_none_of_the_scope_spans_is_restored_and_the_step_exits_1_committing_nothing_5466(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n## Gadget\n\nThe gadget is painted a pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text("## Widget\n\nThe widget is painted a deep blue.\n\n## Gadget\n\nThe gadget is painted bright red.\n")
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "make the widget deep blue", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


def test_an_author_attempt_changing_only_the_list_item_block_holding_a_scope_span_on_a_table_line_goes_on_to_the_grade_and_exits_0_committing_the_unit_5466(tmp_path, skill_edit, run_cli):
    original = "Intro paragraph.\n\n- **Budgets**, never merged:\n\n  | Knob | Axis |\n  |---|---|\n  | `WIDGET` | color |\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("| color |", "| shade |"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "rename the axis", "--scope", "WIDGET", str(tmp_path / "issue.md"), "unit.md"])[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, len(case.graded) > 0, len(committed) > 0) == (0, True, True), (code, case.graded, committed)


def test_an_author_attempt_changing_only_the_second_line_of_a_paragraph_whose_first_line_holds_a_scope_span_goes_on_to_the_grade_and_exits_0_committing_the_unit_5466(tmp_path, skill_edit, run_cli):
    original = "The widget is painted a deep blue\nand the frame is painted pale green.\n\nThe gadget is left alone.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    seen = []
    case = skill_edit(unit=original, grade=lambda *a: seen.append(unit.read_text()) or (0, ""), author=author,
                      guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the frame", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"])[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, any("bright red" in text for text in seen), len(committed) > 0) == (0, True, True), (code, seen, committed)


def test_an_author_attempt_changing_the_line_under_a_heading_that_directly_follows_the_span_paragraph_is_restored_and_the_step_exits_1_committing_nothing_5466(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n## Frame\n\nThe frame is painted pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the frame", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


@pytest.mark.parametrize("first, second", [("- ", "- "), ("* ", "* "), ("1. ", "2. ")])
def test_an_author_attempt_rewriting_the_list_item_directly_after_the_span_item_is_restored_and_the_step_exits_1_committing_nothing_5466(tmp_path, skill_edit, run_cli, first, second):
    original = "## Widget\n\n%sThe widget is painted a deep blue.\n\n## Gadget\n\n%sThe gadget is painted pale green.\n" % (first, second)
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the widget", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


def test_the_second_author_attempt_receives_the_out_of_scope_fail_reason_naming_the_blocks_first_line_after_the_first_rewrote_an_unnamed_paragraph_5466(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n## Gadget\n\nThe gadget is painted pale green.\n"
    unit = tmp_path / "unit.md"
    reasons = []

    def author(name, path, said):
        reasons.append(said)
        if len(reasons) == 1:
            unit.write_text(original.replace("pale green", "bright red"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    run_cli(case.step, ["--change", "repaint the widget", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
            env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert len(reasons) == 2 and "FAIL: the edit changed text outside the step's scope: The gadget is painted pale green." in reasons[1], reasons


def test_an_author_attempt_removing_a_paragraph_holding_none_of_the_scope_spans_is_restored_and_the_step_exits_1_committing_nothing_5466(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n## Gadget\n\nThe gadget is painted a pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text("## Widget\n\nThe widget is painted a darker blue.\n")
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "darken the widget", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


def test_an_author_attempt_inserting_a_new_paragraph_leaving_every_block_outside_the_scope_as_it_was_is_not_refused_and_exits_0_5466(tmp_path, skill_edit, run_cli):
    original = "The widget is painted a deep blue.\n\nThe gadget is painted a pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text("The widget is painted a deep blue.\n\nA sprocket is painted grey.\n\nThe gadget is painted a pale green.\n")
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "add a sprocket", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert code == 0 and case.graded and committed, (code, case.graded, committed)


def test_a_scope_span_held_by_no_block_of_the_whole_file_unit_makes_the_scope_the_whole_unit_so_a_rewritten_paragraph_goes_to_the_grade_and_exits_0_5466(tmp_path, skill_edit, run_cli):
    original = "The widget is painted a deep blue.\n\nThe gadget is painted a pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the gadget", "--scope", "sprocket", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert code == 0 and case.graded and committed, (code, case.graded, committed)


def test_an_author_attempt_changing_a_line_of_the_file_outside_the_heading_units_own_text_without_scope_is_restored_and_the_step_exits_1_committing_nothing_5466(tmp_path, skill_edit, run_cli):
    original = "# Title\n\nIntro.\n\n## Part A\n\nThe widget is painted a deep blue.\n\n## Part B\n\nOther.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("Other.", "Rewritten."))
        return 0

    listing = "## unit.md#Part A\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    case = skill_edit(unit=original, listing=listing, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "make the widget deep blue", str(tmp_path / "issue.md"), "unit.md#Part A"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


def test_an_author_attempt_changing_only_lines_inside_the_heading_units_own_text_without_scope_goes_on_to_the_grade_and_exits_0_5466(tmp_path, skill_edit, run_cli):
    original = "# Title\n\nIntro.\n\n## Part A\n\nThe widget is painted a deep blue.\n\n## Part B\n\nOther.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("deep blue", "bright red"))
        return 0

    listing = "## unit.md#Part A\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    case = skill_edit(unit=original, listing=listing, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "make the widget red", str(tmp_path / "issue.md"), "unit.md#Part A"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert code == 0 and case.graded and committed, (code, case.graded, committed)


def test_an_author_attempt_changing_a_block_outside_the_heading_units_own_text_that_holds_the_scope_span_is_restored_and_the_step_exits_1_committing_nothing_5466(tmp_path, skill_edit, run_cli):
    original = "# Title\n\nIntro.\n\n## Part A\n\nThe widget is painted a deep blue.\n\n## Part B\n\nThe sprocket is round.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("round", "square"))
        return 0

    listing = "## unit.md#Part A\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    case = skill_edit(unit=original, listing=listing, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "make the sprocket square", "--scope", "sprocket", str(tmp_path / "issue.md"), "unit.md#Part A"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


def test_rewording_a_list_item_whose_indented_table_after_a_blank_line_holds_the_scope_span_goes_on_to_the_grade_and_exits_0_5466(tmp_path, skill_edit, run_cli):
    original = ("Intro paragraph.\n\n- **Thirteen budgets on thirteen axes, never merged**, one row each:\n\n"
                "  | Knob | Axis |\n  |---|---|\n  | `WIDGET` | color |\n\nClosing paragraph.\n")
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("Thirteen budgets on thirteen", "Fourteen budgets on fourteen"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "add a budget", "--scope", "WIDGET", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert code == 0 and case.graded and committed, (code, case.graded, committed)


def test_appending_a_new_paragraph_after_the_files_last_block_is_not_refused_and_exits_0_5466(tmp_path, skill_edit, run_cli):
    original = "The widget is painted a deep blue.\n\nThe gadget is painted a pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original + "\nA sprocket is painted grey.\n")
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "add a sprocket", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert code == 0 and case.graded and committed, (code, case.graded, committed)


def test_a_scope_span_held_only_outside_the_heading_units_own_text_makes_the_scope_the_whole_unit_so_an_in_section_edit_exits_0_5466(tmp_path, skill_edit, run_cli):
    original = ("# Title\n\nIntro.\n\n## Part A\n\nThe widget is painted a deep blue.\n\nThe gadget is painted pale green.\n\n"
                "## Part B\n\nThe sprocket is round.\n")
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    listing = "## unit.md#Part A\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    case = skill_edit(unit=original, listing=listing, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the gadget", "--scope", "sprocket", str(tmp_path / "issue.md"), "unit.md#Part A"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert code == 0 and case.graded and committed, (code, case.graded, committed)


def test_a_guard_refusal_after_an_out_of_scope_attempt_exits_2_with_the_guards_reason_not_the_scope_fail_5466(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n## Gadget\n\nThe gadget is painted pale green.\n"
    unit = tmp_path / "unit.md"
    calls = []

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    def guard(*a):
        calls.append(a)
        if len(calls) > 1:
            raise skill_edit_guard.Refusal("skill-edit-guard: the base cannot be read")
        return []

    skill_edit_guard = importlib.import_module("veri.skill_edit_guard")
    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=guard)

    code, _, err = run_cli(case.step, ["--change", "repaint the widget", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                           env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert (code, "the base cannot be read" in err, len(case.launched)) == (2, True, 1), (code, err, case.launched)


def test_a_stray_path_after_an_out_of_scope_attempt_sends_the_next_author_the_stray_path_not_the_scope_fail_5466(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n## Gadget\n\nThe gadget is painted pale green.\n"
    unit = tmp_path / "unit.md"
    reasons, calls = [], []

    def author(name, path, said):
        reasons.append(said)
        if len(reasons) == 1:
            unit.write_text(original.replace("pale green", "bright red"))
        return 0

    def guard(*a):
        calls.append(a)
        return ["stray.txt"] if len(calls) == 2 else []

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=guard)

    run_cli(case.step, ["--change", "repaint the widget", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
            env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert len(reasons) == 2 and reasons[1] == "stray.txt\n", reasons


def test_an_author_attempt_changing_a_paragraph_under_the_same_heading_as_a_scope_span_goes_on_to_the_grade_and_exits_0_committing_the_unit_5979(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\nThe frame is painted pale green.\n\n## Gadget\n\nThe gadget is left alone.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    seen = []
    case = skill_edit(unit=original, grade=lambda *a: seen.append(unit.read_text()) or (0, ""), author=author,
                      guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the frame", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, any("bright red" in text for text in seen), len(committed) > 0) == (0, True, True), (code, seen, committed)


def test_an_author_attempt_changing_a_paragraph_under_a_deeper_subheading_inside_the_scope_spans_section_goes_on_to_the_grade_and_exits_0_committing_the_unit_5979(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\nThe widget is painted a deep blue.\n\n### Frame\n\nThe frame is painted pale green.\n\n## Gadget\n\nThe gadget is left alone.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    seen = []
    case = skill_edit(unit=original, grade=lambda *a: seen.append(unit.read_text()) or (0, ""), author=author,
                      guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the frame", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, any("bright red" in text for text in seen), len(committed) > 0) == (0, True, True), (code, seen, committed)


def test_an_author_attempt_changing_a_paragraph_after_a_higher_level_heading_than_the_scope_spans_in_a_section_holding_no_span_is_restored_and_the_step_exits_1_committing_nothing_5979(tmp_path, skill_edit, run_cli):
    original = "## Widget\n\n### Body\n\nThe widget is painted a deep blue.\n\n## Frame\n\nThe frame is painted pale green.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    case = skill_edit(unit=original, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the frame", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, unit.read_text(), committed) == (1, original, []), (code, unit.read_text(), committed)


def test_a_scope_span_with_no_heading_above_it_in_the_unit_scopes_the_whole_unit_so_a_paragraph_changed_after_a_later_heading_goes_on_to_the_grade_and_exits_0_5979(tmp_path, skill_edit, run_cli):
    original = "The widget is painted a deep blue.\n\n## Frame\n\nThe frame is painted pale green.\n\n## Gadget\n\nThe gadget is left alone.\n"
    unit = tmp_path / "unit.md"

    def author(*a):
        unit.write_text(original.replace("pale green", "bright red"))
        return 0

    seen = []
    case = skill_edit(unit=original, grade=lambda *a: seen.append(unit.read_text()) or (0, ""), author=author,
                      guard=lambda unit, base, pins: [])

    code = run_cli(case.step, ["--change", "repaint the frame", "--scope", "widget", str(tmp_path / "issue.md"), "unit.md"],
                   env={"VERI_SKILL_EDIT_BUDGET": "1"})[0]

    committed = [c for c in case.commands if "commit" in c]
    assert (code, any("bright red" in text for text in seen), len(committed) > 0) == (0, True, True), (code, seen, committed)


def test_a_scoped_edit_of_a_unit_whose_own_requirements_table_the_step_moved_to_a_list_exits_0_6665(tmp_path, skill_edit, run_cli):
    unit = tmp_path / "unit.md"
    original = ("## Widget\n\nThe widget is painted a deep blue.\n\n## Requirements\n\n"
                "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")

    def author(*a):
        unit.write_text(unit.read_text().replace("deep blue", "bright blue"))
        return 0

    case = skill_edit(unit=original, listing=None, grade=(0, ""), author=author, guard=lambda unit, base, pins: [])

    code, out, err = run_cli(case.step, ["--change", "brighten the widget", "--scope", "deep blue",
                                         str(tmp_path / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert (code, unit.read_text()) == (0, "## Widget\n\nThe widget is painted a bright blue.\n"), (code, out, err)

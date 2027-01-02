"""In-process cases for the verify-row prompt skill-edit-step.sh writes for a corrected issue row."""
from skill_edit_reword_support import HEADER, REASON, ROW_TEXT, _launched_by_the_step


def test_a_row_answer_of_develop_row_launches_verify_row_with_old_text_new_text_and_issue_sections_6608(
        tmp_path, monkeypatch, run_cli):
    new_text = "The widget has round corners."
    sections = ("Widgets roll off the desk.", "Keep every widget on the desk.", "A widget stays where it is put.")
    body = ("## Problem\n\n%s\n\n## Goal\n\n%s\n\n## Acceptance criteria\n\n- [ ] %s\n\n" % sections
            + "## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "ROW A2 " + new_text,
                                      "verify-row": "REJECT the new text is not true of the code"})

    carried = [(command, [part in prompt for part in (ROW_TEXT, new_text, *sections)])
               for name, command, prompt in launched if name == "verify-row"]
    assert carried == [("run-leaf.sh", [True, True, True, True, True])]


def test_the_verify_row_prompt_holds_neither_the_trace_reason_nor_a_develop_row_word_outside_its_row_line_6608(
        tmp_path, monkeypatch, run_cli):
    outside = ("Quokka", "narwhal", "axolotl", "pangolin")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    answer = "%s %s\n\n%s %s\nROW A2 The widget has round corners." % outside

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": answer, "verify-row": "REJECT the new text is not true of the code"})

    leaked = [[part for part in (REASON, *outside) if part in prompt]
              for name, _, prompt in launched if name == "verify-row"]
    assert leaked == [[]]


def test_the_verify_row_prompt_holds_nothing_of_the_issue_body_outside_its_problem_goal_and_criteria_6608(
        tmp_path, monkeypatch, run_cli):
    outside = ("Quokka", "narwhal", "axolotl", "pangolin")
    body = ("%s\n\n## Problem\n\nWidgets roll.\n\n## Goal\n\nKeep them.\n\n## Acceptance criteria\n\n- [ ] They stay.\n\n"
            "## Blocked by\n\n%s\n\n## Requirements\n\n### unit.md\n\n" % outside[:2] + HEADER
            + "| A1 | The widget is blue. | %s |\n| A2 | %s | shape |\n\n## Notes\n\n%s\n" % (outside[2], ROW_TEXT, outside[3]))

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "ROW A2 The widget has round corners.",
                                      "verify-row": "REJECT the new text is not true of the code"})

    leaked = [[part for part in outside if part in prompt]
              for name, _, prompt in launched if name == "verify-row"]
    assert leaked == [[]]


def test_the_verify_row_prompt_holds_each_issue_section_heading_just_above_that_sections_text_6608(
        tmp_path, monkeypatch, run_cli):
    sections = [("## Problem", "Widgets roll off the desk."), ("## Goal", "Keep every widget on the desk."),
                ("## Acceptance criteria", "- [ ] A widget stays where it is put.")]
    body = ("".join("%s\n\n%s\n\n" % section for section in sections)
            + "## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "ROW A2 The widget has round corners.",
                                      "verify-row": "REJECT the new text is not true of the code"})

    below = []
    for name, _, prompt in launched:
        if name == "verify-row":
            lines = [line for line in prompt.split("\n") if line]
            below = [(heading, lines[lines.index(heading) + 1] if heading in lines else None)
                     for heading, _ in sections]
    assert below == sections

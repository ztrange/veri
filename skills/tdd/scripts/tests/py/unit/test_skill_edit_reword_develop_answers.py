"""In-process cases for the develop-row answers skill-edit-step.sh takes, relaunches or refuses."""
import pytest
from skill_edit_reword_support import HEADER, ROW_TEXT, _launched_by_the_step


def test_a_develop_row_answer_with_no_row_or_cannot_line_and_the_retries_spent_exits_2_naming_develop_row_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "The row reads fine to me."}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "develop-row" in line
                for line in err.split("\n"))
    assert (code, named) == (2, True), err


def test_a_develop_row_answer_with_no_row_or_cannot_line_is_relaunched_once_and_the_second_row_line_is_verified_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    events = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": ["The row reads fine to me.", "ROW A2 " + new_text],
         "verify-row": "REJECT the new text is not true of the code"}, events=events)

    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")],
            [fields for event, fields in events if event == "relaunch"],
            [new_text in prompt for name, _, prompt in launched if name == "verify-row"]) == (
        ["develop-row", "develop-row", "verify-row"], [["cause=no-verdict"]], [True])


def test_an_empty_no_verdict_retries_gives_develop_row_and_verify_row_the_default_one_relaunch_each_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": ["The row reads fine to me.", "ROW A2 The widget has round corners."],
         "verify-row": ["Looks right to me.", "REJECT the new text is not true of the code"]}, ran)

    code, _, err = ran
    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")], code) == (
        ["develop-row", "develop-row", "verify-row", "verify-row"], 1), err


def test_a_develop_row_answer_with_both_a_row_and_a_cannot_line_and_the_retries_spent_exits_2_naming_develop_row_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": "CANNOT A2 no true text keeps the ask\nROW A2 The widget has round corners."}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "develop-row" in line
                for line in err.split("\n"))
    assert ([name for name, _, _ in launched if name == "verify-row"], code, named) == ([], 2, True), err


@pytest.mark.parametrize("word", ["ROW", "CANNOT"])
def test_a_develop_row_answer_naming_another_id_and_the_retries_spent_exits_2_naming_develop_row_6608(
        tmp_path, monkeypatch, run_cli, word):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body, {"develop-row": word + " A1 The widget has round corners."}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "develop-row" in line
                for line in err.split("\n"))
    assert ([name for name, _, _ in launched if name == "verify-row"], code, named) == ([], 2, True), err


def test_a_develop_row_row_line_with_no_text_and_the_retries_spent_exits_2_naming_develop_row_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, {"develop-row": "ROW A2"}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "develop-row" in line
                for line in err.split("\n"))
    assert ([name for name, _, _ in launched if name == "verify-row"], code, named) == ([], 2, True), err


def test_a_develop_row_answer_with_two_differing_row_lines_and_the_retries_spent_exits_2_naming_develop_row_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": "ROW A2 The widget has round corners.\nROW A2 The widget has a round rim."}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "develop-row" in line
                for line in err.split("\n"))
    assert ([name for name, _, _ in launched if name == "verify-row"], code, named) == ([], 2, True), err


def test_a_develop_row_answer_that_repeats_an_identical_row_line_is_accepted_and_verified_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": "ROW A2 %s\nROW A2 %s" % (new_text, new_text),
         "verify-row": "REJECT the new text is not true of the code"}, ran)

    code, _, err = ran
    assert ([new_text in prompt for name, _, prompt in launched if name == "verify-row"], code) == ([True], 1), err


def test_a_develop_row_answer_with_a_row_line_for_another_id_beside_the_asked_one_is_accepted_and_verified_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    new_text, other_text = "The widget has round corners.", "The widget is painted navy."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": "ROW A1 %s\nROW A2 %s" % (other_text, new_text),
         "verify-row": "REJECT the new text is not true of the code"}, ran)

    code, _, err = ran
    assert ([(new_text in prompt, other_text in prompt) for name, _, prompt in launched if name == "verify-row"],
            code) == ([(True, False)], 1), err

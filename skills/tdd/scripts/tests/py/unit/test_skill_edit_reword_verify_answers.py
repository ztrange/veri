"""In-process cases for the verify-row answers skill-edit-step.sh takes, relaunches or refuses."""
import importlib
import json
import pathlib

import pytest
from skill_edit_reword_support import HEADER, ROW_TEXT, _launched_by_the_step


def test_a_reject_answer_of_verify_row_exits_1_with_the_row_untraced_and_reject_lines_and_no_github_write_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    processes = fake_processes.answers({}, default=(0, "", ""))
    reject = "REJECT the new text no longer asks for a round widget"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran, commands = [], []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": reject}, ran,
                          commands=commands)

    code, _, err = ran
    lines = err.split("\n")
    outward = [argv for argv in commands + processes.argvs
               if pathlib.Path(argv[0]).name not in ("git", "wait-leaf.sh")]
    assert (code, any(line.startswith("skill-edit-step.sh: row-untraced:") for line in lines), reject in lines,
            outward, (tmp_path / "issue-7-body").read_text()) == (1, True, True, [], body), err


def test_a_reject_answer_of_verify_row_also_prints_the_develop_row_answer_line_to_stderr_6608(
        tmp_path, monkeypatch, run_cli):
    proposed = "ROW A2 The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": proposed, "verify-row": "REJECT the new text is not true of the code"}, ran)

    code, _, err = ran
    assert (code, proposed in err.split("\n")) == (1, True), err


def test_a_reject_answer_of_verify_row_prints_the_reject_line_before_the_develop_row_line_on_stderr_6608(
        tmp_path, monkeypatch, run_cli):
    proposed = "ROW A2 The widget has round corners."
    reject = "REJECT the new text is not true of the code"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": proposed, "verify-row": reject}, ran)

    _, _, err = ran
    assert [line for line in err.split("\n") if line in (reject, proposed)] == [reject, proposed], err


def test_a_verify_row_answer_with_no_pass_or_reject_line_and_the_retries_spent_exits_2_naming_verify_row_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "The new text reads fine to me."}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "verify-row" in line
                for line in err.split("\n"))
    assert (code, named) == (2, True), err


def test_a_verify_row_answer_with_no_pass_or_reject_line_is_relaunched_once_and_the_second_verdict_is_taken_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    reject = "REJECT the new text no longer asks for a round widget"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran, events = [], []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": "ROW A2 The widget has round corners.",
         "verify-row": ["The new text reads fine to me.", reject]}, ran, events=events)

    code, _, err = ran
    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")],
            [fields for event, fields in events if event == "relaunch"],
            code, reject in err.split("\n")) == (
        ["develop-row", "verify-row", "verify-row"], [["cause=no-verdict"]], 1, True), err


@pytest.mark.parametrize("leaf, launches", [
    ("develop-row", ["develop-row", "develop-row", "develop-row", "verify-row"]),
    ("verify-row", ["develop-row", "verify-row", "verify-row", "verify-row"])])
def test_a_leaf_with_no_answer_twice_and_two_retries_is_launched_a_third_time_and_that_answer_is_taken_6608(
        tmp_path, monkeypatch, run_cli, leaf, launches):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "2")
    answers = {"develop-row": "ROW A2 The widget has round corners.",
               "verify-row": "REJECT the new text is not true of the code"}
    taken = answers[leaf]
    answers[leaf] = ["The row reads fine to me.", "The row reads fine to me.", taken]
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, answers, ran)

    code, _, err = ran
    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")],
            code, taken in err.split("\n")) == (launches, 1, True), err


def test_a_verify_row_answer_with_both_a_reject_and_a_pass_line_and_the_retries_spent_exits_2_and_writes_nothing_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    written = []

    def patch(line, **kwargs):
        written.append(line)
        return 0, "{}", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "REJECT the new text drops the ask\nPASS true of the code"}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "verify-row" in line
                for line in err.split("\n"))
    assert (code, named, len(written)) == (2, True, 0), err


def test_a_verify_row_answer_with_a_line_of_prose_after_its_pass_line_and_the_retries_spent_exits_2_and_writes_nothing_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    written = []

    def patch(line, **kwargs):
        written.append(line)
        return 0, "{}", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: written.append(text) or "https://github.test/c/1\n")
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code\nThat is my reading of it."}, ran)

    code, _, err = ran
    named = any(line.startswith("skill-edit-step.sh: no-verdict:") and "verify-row" in line
                for line in err.split("\n"))
    assert (code, named, written) == (2, True, []), err


def test_a_verify_row_answer_with_prose_before_its_final_pass_line_takes_the_verdict_from_that_line_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    answer = "I read the code at HEAD.\nI found no reason to REJECT it.\n\nPASS true of the code"
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "ROW A2 " + new_text, "verify-row": answer})

    assert ([name for name, _, _ in launched if name == "verify-row"], written) == (
        ["verify-row"], [body.replace(ROW_TEXT, new_text)])


def test_a_pass_answer_of_verify_row_prints_that_answer_line_to_stderr_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    passed = "PASS the corners are what the code rounds"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": passed}, ran)

    err = ran[2]
    assert passed in err.split("\n"), err

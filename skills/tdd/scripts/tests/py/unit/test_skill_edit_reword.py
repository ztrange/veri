"""In-process cases for the correction of an UNTRACED issue row by skill-edit-step.sh."""
import importlib
import json
import pathlib
import re
import subprocess
import types

import pytest
from skill_edit_reword_support import HEADER, REASON, ROW_TEXT, _launched_by_the_step


def test_an_untraced_row_of_an_issue_n_body_file_launches_develop_row_through_run_leaf_with_the_row_reason_and_unit_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n")
    (tmp_path / "issue-7-body").write_text("## Requirements\n\n### unit.md\n\n" + HEADER
                                           + "| A1 | The widget is blue. | because |\n"
                                           + "| A2 | %s | shape |\n" % ROW_TEXT)
    step = importlib.import_module("veri.skill_edit_step")
    fused = importlib.import_module("veri.fused")
    launched = []

    def launch(where, wt, name, command, *args, env, out, err, clear=()):
        prompt = pathlib.Path(args[0]).read_text()
        if name == "develop-row":
            launched.append((command, prompt))
            answer = "CANNOT A2 no true text keeps the ask"
        else:
            answer = "\n".join("UNTRACED %s %s" % (c, REASON) if c == "A2" else "TRACED %s skills/widget.py:1" % c
                               for c in re.findall(r"^CLAIM (\S+)", prompt, re.M))
        pathlib.Path(".tdd", name + ".log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False, "result": answer}) + "\n")

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", lambda *a, **k: (0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda *a: types.SimpleNamespace(code=0, out=""))
    monkeypatch.setattr(step.event, "append_at", lambda *a, **k: None)
    monkeypatch.setattr(step, "subprocess", types.SimpleNamespace(
        run=lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "abc1234\n", ""), PIPE=subprocess.PIPE))

    run_cli(step, ["--added", "add A2", "issue-7-body", "unit.md"])

    carried = [(command, [part in prompt for part in ("A2", ROW_TEXT, REASON, "unit.md")])
               for command, prompt in launched]
    assert carried == [("run-leaf.sh", [True, True, True, True])]


def test_a_cannot_answer_of_develop_row_launches_no_verify_row_and_exits_1_with_the_cannot_line_on_stderr_6608(
        tmp_path, monkeypatch, run_cli):
    cannot = "CANNOT A2 no true text keeps the ask"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, {"develop-row": cannot}, ran)

    code, _, err = ran
    lines = err.split("\n")
    assert ([name for name, _, _ in launched if name == "verify-row"], code,
            any(line.startswith("skill-edit-step.sh: row-untraced:") for line in lines),
            cannot in lines) == ([], 1, True, True), err


def test_a_cannot_line_of_develop_row_with_no_reason_is_taken_as_a_cannot_answer_and_exits_1_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, {"develop-row": "CANNOT A2"}, ran)

    code, _, err = ran
    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")], code,
            "CANNOT A2" in err.split("\n")) == (["develop-row"], 1, True), err


def test_an_untraced_row_the_journal_already_has_a_row_reworded_event_for_exits_1_and_launches_no_develop_row_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.test/acme/widgets.git\n')
    event = importlib.import_module("veri.skill_edit_step").event
    event.append_at(event.RunPlace(".", {"issue": "7"}), "row-reworded",
                    ["unit=unit.md", "id=A2", "old=The widget is a ball.", "new=" + ROW_TEXT])
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "CANNOT A2 no true text keeps the ask"}, ran, journal=True)

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: row-untraced:") and "already corrected" in line
               for line in err.split("\n"))
    assert ([name for name, _, _ in launched if name == "develop-row"], code, said) == ([], 1, True), err


@pytest.mark.parametrize("unit, row_id", [("unit.md", "A1"), ("other.md", "A2")],
                         ids=["another-row-of-the-unit", "same-id-of-another-unit"])
def test_a_row_reworded_event_for_another_row_or_unit_still_launches_develop_row_6608(
        tmp_path, monkeypatch, run_cli, unit, row_id):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.test/acme/widgets.git\n')
    event = importlib.import_module("veri.skill_edit_step").event
    event.append_at(event.RunPlace(".", {"issue": "7"}), "row-reworded",
                    ["unit=" + unit, "id=" + row_id, "old=The widget is a ball.", "new=The widget is a disc."])
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "CANNOT A2 no true text keeps the ask"}, journal=True)

    assert [name for name, _, _ in launched if name == "develop-row"] == ["develop-row"]


def test_the_answers_of_develop_row_and_verify_row_are_read_only_after_wait_leaf_sh_returns_for_each_6608(
        tmp_path, monkeypatch, run_cli):
    reject = "REJECT the new text no longer asks for a round widget"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": reject}, ran,
                          late=("develop-row", "verify-row"))

    code, _, err = ran
    assert (code, reject in err.split("\n")) == (1, True), err


def test_a_failed_correction_of_the_first_of_two_untraced_rows_launches_no_leaf_for_the_second_6608(
        tmp_path, monkeypatch, run_cli):
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | The widget is light. | mass |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(
        tmp_path, monkeypatch, run_cli, body,
        {"develop-row": ["CANNOT A2 no true text keeps the ask", "CANNOT A3 no true text keeps the ask"]},
        ran, untraced="A2 A3")

    code, _, err = ran
    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")], code) == (
        ["develop-row"], 1), err


def test_the_row_untraced_message_lists_every_untraced_row_line_6608(tmp_path, monkeypatch, run_cli):
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | The widget is light. | mass |\n" % ROW_TEXT)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "CANNOT A2 no true text keeps the ask"}, ran, untraced="A2 A3")

    code, _, err = ran
    listed = [line for line in err.split("\n") if line.startswith("UNTRACED ")]
    assert (code, listed) == (1, ["UNTRACED A2 " + REASON, "UNTRACED A3 " + REASON]), err


def test_a_step_with_no_untraced_row_to_correct_does_not_read_the_issue_body_from_github_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    processes = fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), "")},
                                       default=(0, "", ""))
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, {}, ran, untraced="")

    code, _, err = ran
    assert (code, [argv for argv in processes.argvs if pathlib.Path(argv[0]).name == "gh"]) == (3, []), err


@pytest.mark.parametrize("body_name", ["xissue-7-body", "issue-7-body.bak"])
def test_an_untraced_row_of_a_file_only_ending_or_starting_like_issue_n_body_launches_no_correction_leaf_and_exits_1_6608(
        tmp_path, monkeypatch, run_cli, body_name):
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    ran = []

    launched = _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                                     {"develop-row": "CANNOT A2 no true text keeps the ask"}, ran,
                                     body_name=body_name)

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: row-untraced:") for line in err.split("\n"))
    assert ([name for name, _, _ in launched if name in ("develop-row", "verify-row")], code, said) == ([], 1, True), err

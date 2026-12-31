"""In-process cases for the correction of an UNTRACED issue row by skill-edit-step.sh."""
import importlib
import json
import pathlib
import re
import subprocess
import types

import pytest

HEADER = "| ID | Requirement | Why |\n|---|---|---|\n"
ROW_TEXT = "The widget is round."
REASON = "no code makes the widget round"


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


def _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, answers, ran=None, events=None,
                          commands=None, untraced="A2", journal=False, late=(), body_name="issue-7-body"):
    """Runs the step on `body` with the leaves faked: each row `untraced` names is traced UNTRACED, every other claim TRACED, and a leaf
    named in `answers` answers that, a list one item per launch. Returns (leaf, command, prompt) per launch; `ran`
    takes the step's (code, out, err), `events` each (event, fields) the step appends, `commands` the argv of each call
    the step makes through its own subprocess or fused.call; with `journal` the step's events are written, not faked;
    a leaf named in `late` has its log written only by the wait-leaf.sh call naming it."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n")
    (tmp_path / body_name).write_text(body)
    step = importlib.import_module("veri.skill_edit_step")
    fused = importlib.import_module("veri.fused")
    launched, running = [], {}

    def launch(where, wt, name, command, *args, env, out, err, clear=()):
        prompt = pathlib.Path(args[0]).read_text()
        launched.append((name, command, prompt))
        given = answers.get(name)
        if isinstance(given, list):
            given = given.pop(0)
        answer = given or "\n".join(
            "UNTRACED %s %s" % (c, REASON) if c in untraced.split() else "TRACED %s skills/widget.py:1" % c
            for c in re.findall(r"^CLAIM (\S+)", prompt, re.M))
        running[name] = json.dumps(
            {"type": "result", "subtype": "success", "is_error": False, "result": answer}) + "\n"
        if name not in late:
            finish(name)

    def finish(name):
        pathlib.Path(".tdd", name + ".log").write_text(running.pop(name))

    monkeypatch.setattr(fused, "launch", launch)
    def called(cmd, answer):
        if pathlib.Path(str(cmd[0])).name == "wait-leaf.sh" and cmd[1] in running:
            finish(cmd[1])
        if commands is not None:
            commands.append([str(part) for part in cmd])
        return answer

    monkeypatch.setattr(fused, "call", lambda *a, **k: called(a, (0, "", "")))
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda *a: types.SimpleNamespace(code=0, out=""))
    if not journal:
        monkeypatch.setattr(step.event, "append_at", lambda place, event, fields=(), ts=None:
                            None if events is None else events.append((event, list(fields))))
    monkeypatch.setattr(step, "subprocess", types.SimpleNamespace(
        run=lambda cmd, **kw: called(cmd, subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")),
        PIPE=subprocess.PIPE))

    result = run_cli(step, ["--added", "add A2", body_name, "unit.md"])
    if ran is not None:
        ran.extend(result)
    return launched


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


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_a_pass_answer_of_verify_row_writes_the_github_body_read_again_with_only_the_row_cell_replaced_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, newline):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = newline.join(["## Problem", "", ROW_TEXT, "", "## Requirements", "", "### unit.md", "",
                         "| ID | Requirement | Why |", "|---|---|---|", "| A1 | The widget is blue. | because |",
                         "| A2 | %s |   shape   |" % ROW_TEXT])
    later = body + newline.join(["", "", "## Notes", "", "Added while the row was checked."])
    written = []

    def read(line, **kwargs):
        on_github = later if (tmp_path / ".tdd" / "verify-row.log").exists() else body
        return 0, json.dumps({"body": on_github}), ""

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_bytes())
        return 0, "{}", ""

    processes = fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": read,
                                        "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch},
                                       default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [later.replace("| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text).encode()]


@pytest.mark.parametrize("old, why, sibling, other", [
    (ROW_TEXT, ROW_TEXT, "The widget is small.", "The knob is round."),
    (ROW_TEXT, "shape", ROW_TEXT, "The knob is round."),
    (ROW_TEXT, "shape", "The widget is small.", ROW_TEXT),
    (r"The widget is round \| oval.", "shape", "The widget is small.", "The knob is round."),
], ids=["why_repeats_old_text", "sibling_row_holds_old_text", "other_unit_row_holds_old_text", "escaped_pipe"])
def test_a_pass_answer_of_verify_row_changes_only_that_rows_requirement_cell_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, old, why, sibling, other):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    target = "| A2 | %s | %s |" % (old, why)
    body = "\n".join(["## Requirements", "", "### unit.md", "", HEADER + "| A1 | The widget is blue. | because |",
                      target, "| A3 | %s | copy |" % sibling, "", "### other.md (new)", "",
                      HEADER + "| B1 | %s | knob |" % other])
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [body.replace(target, "| A2 | %s | %s |" % (new_text, why))]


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


@pytest.mark.parametrize("was, now", [
    ("| A2 |", "| A9 |"),
    (ROW_TEXT, "The widget is oval."),
    ("| shape |", "| outline |"),
    ("| A2 | %s | shape |\n" % ROW_TEXT, ""),
    ("| A2 | %s | shape |\n" % ROW_TEXT,
     "\n### other.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT),
], ids=["id_edited", "requirement_edited", "why_edited", "row_gone", "row_under_another_heading"])
def test_a_pass_answer_of_verify_row_on_a_row_github_no_longer_holds_writes_nothing_and_exits_1_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, was, now):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    written, ran = [], []

    def patch(line, **kwargs):
        written.append(line)
        return 0, "{}", ""

    fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body.replace(was, now)}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code"}, ran)

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: row-untraced:") and "GitHub" in line
               for line in err.split("\n"))
    assert (code, len(written), said) == (1, 0, True), err


@pytest.mark.parametrize("failing", ["read", "write"])
def test_no_answer_from_github_to_the_body_read_or_write_exits_2_with_a_no_verdict_line_and_keeps_the_copies_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, failing):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    no_answer = (1, "", "gh: Bad Gateway (HTTP 502)\n")
    answered = {"read": (0, json.dumps({"body": body}), ""), "write": (0, "{}", ""), failing: no_answer}
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": answered["read"],
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": answered["write"]},
                           default=(0, "", ""))
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code"}, ran)

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: no-verdict:") for line in err.split("\n"))
    assert (code, said, (tmp_path / "issue-7-body").read_text(), spec.read_text()) == (2, True, body, body), err


@pytest.mark.parametrize("rows, target, named", [
    (["| A<next> | The widget is small. | size |", "| A<next> | %s | shape |" % ROW_TEXT], 1, "A3"),
    (["| A1<reword> | %s | shape |" % ROW_TEXT], 0, "A1"),
], ids=["next", "reword"])
def test_a_pass_answer_of_verify_row_replaces_a_next_or_reword_row_and_keeps_its_id_cell_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, rows, target, named):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = "## Requirements\n\n### unit.md\n\n" + HEADER + "\n".join(rows) + "\n"
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW %s %s" % (named, new_text), "verify-row": "PASS true of the code"},
                          untraced=named)

    assert written == [body.replace(rows[target], rows[target].replace(ROW_TEXT, new_text))]


def test_a_pass_on_the_second_of_two_rows_with_the_same_requirement_text_replaces_the_row_with_the_untraced_id_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    target = "| A2 | %s | shape |" % ROW_TEXT
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A3 | %s | copy |\n" % ROW_TEXT + target + "\n")
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [body.replace(target, "| A2 | %s | shape |" % new_text)]


def test_a_pass_answer_of_verify_row_writes_a_pipe_of_the_new_text_escaped_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    target = "| A2 | %s | shape |" % ROW_TEXT
    body = "## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n" + target + "\n"
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget is round | oval.", "verify-row": "PASS true of the code"})

    assert written == [body.replace(target, r"| A2 | The widget is round \| oval. | shape |")]


def test_a_pass_answer_of_verify_row_replaces_only_the_row_cell_in_the_issue_body_file_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = "\r\n".join(["## Problem", "", ROW_TEXT, "", "## Requirements", "", "### unit.md", "",
                        "| ID | Requirement | Why |", "|---|---|---|", "| A1 | The widget is blue. | because |",
                        "| A2 | %s |   shape   |" % ROW_TEXT, ""])
    on_github = body + "\r\n## Notes\r\n\r\nOnly on GitHub.\r\n"
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": on_github}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert (tmp_path / "issue-7-body").read_bytes() == body.replace(
        "| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text).encode()


def test_a_pass_answer_of_verify_row_replaces_only_the_row_cell_in_the_captured_spec_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = "\r\n".join(["## Problem", "", ROW_TEXT, "", "## Requirements", "", "### unit.md", "",
                        "| ID | Requirement | Why |", "|---|---|---|", "| A1 | The widget is blue. | because |",
                        "| A2 | %s |   shape   |" % ROW_TEXT])
    captured = body + "\n\n## Bug\n\n- What happened\n"
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_bytes(captured.encode())
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert spec.read_bytes() == captured.replace("| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text).encode()


def test_a_pass_answer_of_verify_row_writes_a_row_reworded_event_with_unit_list_id_old_and_new_text_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A<next> | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"}, journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [(line.get("unit"), line.get("id"), line.get("old"), line.get("new"))
            for line in lines if line["event"] == "row-reworded"] == [("unit.md", "A2", ROW_TEXT, new_text)]


def test_a_pass_answer_of_verify_row_posts_a_row_reworded_comment_with_id_old_new_text_and_reason_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    reason = "the corners are what the code rounds"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    posted = []

    def comment_on_github(number, text):
        posted.append((str(number), text))
        return "https://github.test/c/1\n"

    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS " + reason}, journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert ([(number, [part in text for part in ("A2", ROW_TEXT, new_text, reason)]) for number, text in posted],
            [line.get("kind") for line in lines if line["event"] == "comment"]) == (
        [("7", [True, True, True, True])], ["row-reworded"])


def test_the_comment_posted_on_a_pass_starts_with_the_row_reworded_heading_line_read_as_veris_own_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    github = importlib.import_module("veri.comment").github
    posted = []

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    monkeypatch.setattr(github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": "PASS true of the code"})

    assert [(text.split("\n")[0], text.startswith(github.VERI_COMMENT_PREFIXES)) for text in posted] == [
        ("### ✏️ Row reworded — A2", True)]


def test_no_answer_from_github_to_the_row_reworded_comment_not_queued_exits_2_with_old_and_new_text_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    comment = importlib.import_module("veri.comment")

    def refused(number, text):
        raise comment.github.NoAnswer("")

    monkeypatch.setattr(comment.github, "gh_issue_comment", refused)
    monkeypatch.setattr(comment.github_queue, "down", lambda top: False)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"}, ran,
                          journal=True)

    code, _, err = ran
    said = [(ROW_TEXT in line, new_text in line) for line in err.split("\n")
            if line.startswith("skill-edit-step.sh: no-verdict:")]
    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert (code, said, [line["event"] for line in lines if line["event"] == "row-reworded"]) == (
        2, [(True, True)], ["row-reworded"]), err


def test_a_nonzero_return_from_posting_the_row_reworded_comment_exits_2_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    posted = []

    def appended(place, event, fields=(), ts=None):
        if event != "comment":
            return 0
        posted.append(dict(field.split("=", 1) for field in fields)["kind"])
        return 1

    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at", appended)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code"}, ran, journal=True)

    code, _, err = ran
    assert (code, posted) == (2, ["row-reworded"]), err


def test_two_untraced_rows_that_verify_row_both_passes_have_both_cells_replaced_in_the_issue_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    new_texts = ("The widget has round corners.", "The widget weighs a gram.")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    on_github = [body]

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        on_github.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": lambda line, **kw: (0, json.dumps({"body": on_github[-1]}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 " + new_texts[0], "ROW A3 " + new_texts[1]],
                           "verify-row": "PASS true of the code"}, untraced="A2 A3")

    assert on_github[-1] == body.replace(ROW_TEXT, new_texts[0]).replace(second_text, new_texts[1])


def test_each_issue_body_write_of_two_corrected_rows_holds_the_new_text_so_far_and_the_old_later_text_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    new_texts = ("The widget has round corners.", "The widget weighs a gram.")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7":
             lambda line, **kw: (0, json.dumps({"body": written[-1] if written else body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 " + new_texts[0], "ROW A3 " + new_texts[1]],
                           "verify-row": "PASS true of the code"}, untraced="A2 A3")

    first = body.replace(ROW_TEXT, new_texts[0])
    assert written == [first, first.replace(second_text, new_texts[1])]


def test_two_untraced_rows_where_only_the_first_can_be_corrected_exit_1_and_change_nothing_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    written, posted, events, ran = [], [], [], []

    def patch(line, **kwargs):
        written.append(line)
        return 0, "{}", ""

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 The widget has round corners.",
                                           "CANNOT A3 no true text keeps the ask"],
                           "verify-row": "PASS true of the code"}, ran, events=events, untraced="A2 A3")

    code, _, err = ran
    copies = [(tmp_path / "issue-7-body").read_text(), spec.read_text(), (tmp_path / "REQUIREMENTS.md").read_text()]
    assert (code, written, posted, [name for name, _ in events if name == "row-reworded"], copies) == (
        1, [], [], [], [body, body, "## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"]), err


def test_two_passed_rows_with_the_second_gone_from_github_exit_1_and_change_nothing_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    edited = body.replace(second_text, "The widget is heavy.")
    written, posted, events, ran = [], [], [], []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7":
             lambda line, **kw: (0, json.dumps({"body": written[-1] if written else edited}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 The widget has round corners.",
                                           "ROW A3 The widget weighs a gram."],
                           "verify-row": "PASS true of the code"}, ran, events=events, untraced="A2 A3")

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: row-untraced:") for line in err.split("\n"))
    copies = [(tmp_path / "issue-7-body").read_text(), spec.read_text(), (tmp_path / "REQUIREMENTS.md").read_text()]
    assert (code, said, written, posted, [name for name, _ in events if name == "row-reworded"], copies) == (
        1, True, [], [], [], [body, body, "## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"]), err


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


def test_a_pass_on_a_row_the_captured_spec_does_not_hold_as_read_still_records_event_comment_and_list_change_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    captured = body.replace(ROW_TEXT, "The widget is oval.")
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(captured)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    posted, ran = [], []

    def comment_on_github(number, text):
        posted.append(str(number))
        return "https://github.test/c/1\n"

    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"}, ran,
                          journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert ([line["event"] for line in lines if line["event"] == "row-reworded"], posted,
            "| A2 | %s | shape |" % new_text in (tmp_path / "REQUIREMENTS.md").read_text(),
            spec.read_text()) == (["row-reworded"], ["7"], True, captured), ran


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


def test_a_pass_on_a_row_under_a_new_unit_heading_replaces_that_row_on_github_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md (new)\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [body.replace(ROW_TEXT, new_text)]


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


def test_two_passed_rows_each_reach_the_body_file_spec_and_list_with_their_own_event_and_comment_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    second_text = "The widget is light."
    new_texts = ("The widget has round corners.", "The widget weighs a gram.")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    on_github, posted = [body], []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        on_github.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": lambda line, **kw: (0, json.dumps({"body": on_github[-1]}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 " + new_texts[0], "ROW A3 " + new_texts[1]],
                           "verify-row": "PASS true of the code"}, untraced="A2 A3", journal=True)

    corrected = body.replace(ROW_TEXT, new_texts[0]).replace(second_text, new_texts[1])
    listed = (tmp_path / "REQUIREMENTS.md").read_text()
    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    events = [(line.get("id"), line.get("old"), line.get("new")) for line in lines if line["event"] == "row-reworded"]
    rows = (("A2", ROW_TEXT, new_texts[0]), ("A3", second_text, new_texts[1]))
    assert ((tmp_path / "issue-7-body").read_text(), spec.read_text(),
            ["| %s | %s |" % (row_id, new) in listed for row_id, _, new in rows],
            events,
            [[row_id for row_id, old, new in rows if all(part in text for part in (row_id, old, new))]
             for text in posted]) == (corrected, corrected, [True, True], list(rows), [["A2"], ["A3"]])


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


def test_the_row_reworded_event_carries_issue_phase_step_and_actor_from_the_environment_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_PHASE", "green")
    monkeypatch.setenv("VERI_STEP", "3")
    monkeypatch.setenv("VERI_ACTOR", "developer")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": "PASS true of the code"},
                          journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [(line.get("issue"), line.get("phase"), line.get("step"), line.get("actor"))
            for line in lines if line["event"] == "row-reworded"] == [("7", "green", "3", "developer")]


@pytest.mark.parametrize("leaf", ["develop-row", "verify-row"])
def test_the_relaunch_event_of_a_row_leaf_with_no_answer_carries_issue_phase_step_and_actor_from_the_environment_6608(
        tmp_path, monkeypatch, run_cli, leaf):
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_PHASE", "green")
    monkeypatch.setenv("VERI_STEP", "3")
    monkeypatch.setenv("VERI_ACTOR", "developer")
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    (tmp_path / ".git").mkdir()
    answers = {"develop-row": "ROW A2 The widget has round corners.",
               "verify-row": "REJECT the new text is not true of the code"}
    answers[leaf] = ["The row reads fine to me.", answers[leaf]]
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, answers, journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [(line.get("issue"), line.get("phase"), line.get("step"), line.get("actor"))
            for line in lines if line["event"] == "relaunch"] == [("7", "green", "3", "developer")]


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


def test_record_appends_one_row_reworded_event_with_unit_id_old_and_new_text_and_returns_none_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    events = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: events.append((event, list(fields))) or 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    returned = importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    assert (returned, [fields for event, fields in events if event == "row-reworded"]) == (
        None, [["unit=unit.md", "id=A2", "old=" + ROW_TEXT, "new=" + new_text]])


def test_record_of_a_write_that_gets_no_answer_raises_it_and_appends_no_row_reworded_event_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({}, default=(0, "", ""))
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, text: "https://github.test/c/1\n")
    events = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: events.append(event) or 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new="The widget has round corners.",
                                       why="true of the code")

    def write():
        raise github.NoAnswer("")

    with pytest.raises(github.NoAnswer):
        importlib.import_module("veri.row_rewording").record(request, "7", correction, write)

    assert "row-reworded" not in events


def test_record_posts_one_row_reworded_comment_with_row_id_old_new_and_reason_to_the_issue_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    github = importlib.import_module("veri.github")
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, text: posted.append((number, text)) or "https://github.test/c/1\n")
    events = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: events.append((event, list(fields))) or 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    text = "### ✏️ Row reworded — A2\n\nOld: %s\n\nNew: %s\n\ntrue of the code\n" % (ROW_TEXT, new_text)
    assert (posted, [fields[0] for event, fields in events if event == "comment"]) == (
        [("7", github.published(text))], ["kind=row-reworded"])


def test_record_returns_2_with_one_no_verdict_line_naming_old_and_new_when_posting_answers_non_zero_6665(
        tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 1 if event == "comment" else 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    returned = importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    line = ("skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or queued; "
            "old: %s new: %s" % (ROW_TEXT, new_text))
    assert (returned, capsys.readouterr().err.splitlines()) == (2, [line])


def test_record_puts_the_new_text_in_the_corrected_rows_requirement_cell_of_the_units_list_and_no_other_line_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    listed = ("# Requirements\n\n## parts/unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
              + "| A2 | %s | shape |\n| A3 | The widget is small. | size |\n\n" % ROW_TEXT
              + "## parts/other.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "REQUIREMENTS.md").write_text(listed)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest(
        "parts/unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    assert (tmp_path / "parts" / "REQUIREMENTS.md").read_text() == listed.replace(
        "| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text, 1)


def test_record_returns_2_with_one_no_verdict_line_naming_old_and_new_when_posting_raises_no_answer_6665(
        tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    github = importlib.import_module("veri.github")

    def post(number, text):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", post)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "down", lambda top: False)
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    returned = importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    line = ("skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or queued; "
            "old: %s new: %s" % (ROW_TEXT, new_text))
    assert (returned, capsys.readouterr().err.splitlines()) == (2, [line])


def test_record_puts_the_row_id_and_new_text_pair_at_the_corrected_pairs_place_in_the_same_rows_list_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 0)
    rows = [("A1", "The widget is blue."), ("A2", ROW_TEXT), ("A3", "The widget is small.")]
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", rows, [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    assert (request.rows is rows, rows) == (
        True, [("A1", "The widget is blue."), ("A2", new_text), ("A3", "The widget is small.")])

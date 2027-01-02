"""In-process cases for veri/skill_edit_step.py: a row the trace corrected."""
import importlib
import json
import pathlib
import re

import pytest
from skill_edit_step_support import _fake_trace_leaf, _git_ok, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_a_corrected_row_on_the_added_path_that_runs_no_author_is_graded_and_committed_with_the_new_text_and_exits_3_6608(
        tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    head = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    body = "## Requirements\n\n### unit.md\n\n" + head + "| A2 | The widget is round. | shape |\n"
    committed = []

    def git(cmd, **kw):
        if cmd[:2] == ["git", "commit"]:
            committed.append((tmp_path / "REQUIREMENTS.md").read_text())
        return _git_ok(cmd, **kw)

    def leaf(prompt):
        name = pathlib.Path(prompt).stem
        if name == "develop-row":
            return "ROW A2 The widget has round corners."
        if name == "verify-row":
            return "PASS true of the code"
        claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
        return "\n".join("UNTRACED A2 no code makes the widget round" if c == "A2"
                         else "TRACED %s skills/widget.py:1" % c for c in claims)

    case = skill_edit(listing="## unit.md\n\n" + head, issue=None, grade=(0, ""), run=git, trace=False)
    (tmp_path / "issue-7-body").write_text(body)
    _fake_trace_leaf(monkeypatch, leaf)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    code, out, err = run_cli(case.step, ["--added", "add A2", "issue-7-body", "unit.md"])

    assert (code, len(case.graded), [text.split("\n")[5:6] for text in committed]) == (
        3, 1, [["| A2 | The widget has round corners. | shape |"]]), (code, out, err)


def test_a_corrected_row_after_an_author_attempt_is_graded_with_the_new_text_and_the_step_exits_0_6608(
        tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    head = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    body = "## Requirements\n\n### unit.md\n\n" + head + "| A2 | The widget is round. | shape |\n"
    graded = []

    def grade(*a):
        graded.append((tmp_path / "REQUIREMENTS.md").read_text().split("\n")[5])
        return (1, "A2: FAIL - no\n") if len(graded) == 1 else (0, "")

    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue. It has round corners.\n")
        return 0

    def leaf(prompt):
        name = pathlib.Path(prompt).stem
        if name == "develop-row":
            return "ROW A2 The widget has round corners."
        if name == "verify-row":
            return "PASS true of the code"
        claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
        return "\n".join("UNTRACED A2 no code makes the widget round" if c == "A2"
                         else "TRACED %s skills/widget.py:1" % c for c in claims)

    case = skill_edit(listing="## unit.md\n\n" + head, issue=None, grade=grade, author=author,
                      guard=lambda unit, base, pins: [], trace=False)
    (tmp_path / "issue-7-body").write_text(body)
    _fake_trace_leaf(monkeypatch, leaf)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    code, out, err = run_cli(case.step, ["issue-7-body", "unit.md"])

    assert (code, len(case.launched), graded) == (
        0, 1, ["| A2 | The widget is round. | shape |",
               "| A2 | The widget has round corners. | shape |"]), (code, out, err)


def test_an_untraced_sentence_beside_a_corrected_row_goes_back_to_the_author_with_its_line_6608(
        tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    head = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    body = "## Requirements\n\n### unit.md\n\n" + head + "| A2 | The widget is round. | shape |\n"
    sentence_line = "UNTRACED S1 no code paints the widget deep blue"
    traces = []

    def author(*a):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue. It has round corners.\n")
        return 0

    def leaf(prompt):
        name = pathlib.Path(prompt).stem
        if name == "develop-row":
            return "ROW A2 The widget has round corners."
        if name == "verify-row":
            return "PASS true of the code"
        claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
        traces.append(claims)
        said = {"A2": "UNTRACED A2 no code makes the widget round", "S1": sentence_line} if len(traces) == 1 else {}
        return "\n".join(said.get(c, "TRACED %s skills/widget.py:1" % c) for c in claims)

    case = skill_edit(listing="## unit.md\n\n" + head, issue=None, grade=[(1, "A2: FAIL - no\n"), (0, "")],
                      author=author, guard=lambda unit, base, pins: [], trace=False)
    (tmp_path / "issue-7-body").write_text(body)
    _fake_trace_leaf(monkeypatch, leaf)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    code, out, err = run_cli(case.step, ["issue-7-body", "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "3"})

    reasons = [a[2] for a in case.launched]
    assert (code, len(case.launched), len(case.graded)) == (0, 2, 2), (code, out, err, reasons)
    assert sentence_line in reasons[1], reasons


def test_the_author_attempt_after_a_corrected_row_and_a_rejected_grade_keeps_the_new_text_6608(
        tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    old, new = "The widget is round.", "The widget has round corners."
    head = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    body = "## Requirements\n\n### unit.md\n\n" + head + "| A2 | %s | shape |\n" % old
    listed, prompts, claimed = [], [], []

    def author(*a):
        listed.append((tmp_path / "REQUIREMENTS.md").read_text())
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue. Attempt %d.\n" % len(listed))
        return 0

    def leaf(prompt):
        name = pathlib.Path(prompt).stem
        if name == "develop-row":
            return "ROW A2 " + new
        if name == "verify-row":
            return "PASS true of the code"
        claims = dict(re.findall(r"^CLAIM (\S+) (.*)$", pathlib.Path(prompt).read_text(), re.M))
        claimed.append(claims["A2"])
        return "\n".join("UNTRACED A2 no code makes the widget round" if c == "A2" and len(claimed) == 1
                         else "TRACED %s skills/widget.py:1" % c for c in claims)

    case = skill_edit(listing="## unit.md\n\n" + head, issue=None,
                      grade=[(1, "A2: FAIL - no\n"), (1, "A2: FAIL - still no\n"), (0, "")],
                      author=author, guard=lambda unit, base, pins: [], trace=False)
    leaf_launch = importlib.import_module("veri.leaf").launch

    def launch(name, prompt, *args, env=None):
        prompts.append(pathlib.Path(prompt).read_text())
        return leaf_launch(name, prompt, *args, env=env)

    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch)
    (tmp_path / "issue-7-body").write_text(body)
    _fake_trace_leaf(monkeypatch, leaf)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    code, out, err = run_cli(case.step, ["issue-7-body", "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "3"})

    assert (code, len(prompts)) == (0, 2), (code, out, err)
    assert (new in listed[1], old in listed[1], new in prompts[1], old in prompts[1], claimed[1:]) == (
        True, False, True, False, [new]), (listed[1], prompts[1], claimed)


def test_an_author_attempt_leaving_the_prose_and_rows_unchanged_fails_when_its_trace_or_an_earlier_one_corrected_a_row_6608(
        tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    head = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    body = "## Requirements\n\n### unit.md\n\n" + head + "| A2 | The widget is round. | shape |\n"
    traces = []

    def leaf(prompt):
        name = pathlib.Path(prompt).stem
        if name == "develop-row":
            return "ROW A2 The widget has round corners."
        if name == "verify-row":
            return "PASS true of the code"
        claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
        traces.append(claims)
        return "\n".join("UNTRACED A2 no code makes the widget round" if c == "A2" and len(traces) == 1
                         else "TRACED %s skills/widget.py:1" % c for c in claims)

    case = skill_edit(listing="## unit.md\n\n" + head, issue=None, grade=(0, ""),
                      guard=lambda unit, base, pins: [], trace=False)
    (tmp_path / "issue-7-body").write_text(body)
    _fake_trace_leaf(monkeypatch, leaf)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    code, out, err = run_cli(case.step, ["--change", "round the widget", "issue-7-body", "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "2"})

    failed = "FAIL: the author left the prose and the rows unchanged"
    commits = [c for c in case.commands if c[:2] == ["git", "commit"]]
    assert (code, len(case.launched), len(commits)) == (1, 2, 0), (code, out, err)
    assert (failed in case.launched[1][2], failed in out) == (True, True), (case.launched, out)

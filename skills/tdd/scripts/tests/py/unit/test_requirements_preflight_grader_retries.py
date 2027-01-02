"""In-process cases for veri/requirements_preflight.py: a contradiction grader with no verdict is launched again."""
import importlib
import os
import subprocess

from requirements_preflight_support import NO_CONTRADICTION


def test_5137_a_grader_reply_with_no_contradiction_line_is_retried_and_a_following_none_exits_0(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""), NO_CONTRADICTION]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(replies.pop(0))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction", "grade-contradiction"], 0), (code, out, err)


def test_5137_with_no_verdict_retries_0_a_first_reply_with_no_contradiction_line_exits_2_as_no_answer(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""), NO_CONTRADICTION]

    def launch(name, prompt, *args, env=None):
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(replies.pop(0))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], env={"VERI_NO_VERDICT_RETRIES": "0"}, cwd=tmp_path)

    assert (code, "unit.md: the contradiction grader gave no answer" in err) == (2, True), (code, out, err)


def test_5137_a_grader_that_never_replies_with_a_contradiction_line_is_launched_once_plus_the_retries_then_exits_2(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], env={"VERI_NO_VERDICT_RETRIES": "2"}, cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 3, 2), (code, out, err)


def test_5137_a_grader_leaf_exiting_non_zero_first_is_retried_and_a_following_none_exits_0(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [(NO_CONTRADICTION.replace("\\nCONTRADICTION: none", ""), 1), (NO_CONTRADICTION, 0)]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        reply, exit_code = replies.pop(0)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(reply)
        return subprocess.CompletedProcess([name, prompt, *args], exit_code)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 2, 0), (code, out, err)


def test_5137_a_grader_leaf_exiting_non_zero_with_a_contradiction_line_in_its_log_is_still_retried_and_exits_0(
        tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    exit_codes = [1, 0]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], exit_codes.pop(0))

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 2, 0), (code, out, err)


def test_5137_a_grader_reply_with_an_unreadable_contradiction_line_is_retried_and_a_following_none_exits_0(
        tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    replies = [NO_CONTRADICTION.replace("CONTRADICTION: none", "CONTRADICTION: maybe"), NO_CONTRADICTION]
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(replies.pop(0))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (launched, code) == (["grade-contradiction"] * 2, 0), (code, out, err)

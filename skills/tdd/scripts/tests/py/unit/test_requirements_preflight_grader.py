"""In-process cases for veri/requirements_preflight.py: what the contradiction grader is given and what its answer does."""
import importlib
import os
import re
import subprocess

from requirements_preflight_support import NO_CONTRADICTION


def test_4852_the_contradiction_grader_runs_on_the_model_grader_conf_names(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    grade_prose = importlib.import_module("veri.grade_prose")
    leaf = importlib.import_module("veri.leaf")
    handed = []

    def launch(name, prompt, *args, env=None):
        handed.append(env)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "claude-conf-grader-model"})
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path, env={"VERI_MODEL": "claude-haiku-5-5"})

    assert (code, [(env or {}).get("VERI_MODEL") for env in handed]) == (0, ["claude-conf-grader-model"]), (code, out, err)


def test_4852_a_held_row_the_issue_rewords_is_not_put_to_the_grader_while_the_other_held_rows_are(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    prompts = []

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            prompts.append(f.read())
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7<reword> | The widget is azure. | hue |\n"
        "| F9 | The widget is shiny. | gloss |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, [("The widget is blue." in p, "The widget is round." in p) for p in prompts]) == (0, [(False, True)]), (code, out, err)


def test_4852_the_contradiction_grader_gets_the_effort_and_python_grade_prose_hands_its_grader(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    grade_prose = importlib.import_module("veri.grade_prose")
    leaf = importlib.import_module("veri.leaf")
    handed = []

    def launch(name, prompt, *args, env=None):
        handed.append((args, (env or {}).get("PATH", "").startswith("/modern/bin:")))
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "claude-sonnet-5-5", "effort": "low"})
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "/modern/bin:")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is round. | shape |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, handed) == (0, [(("--effort", "low"), True)]), (code, out, err)


def test_4852_a_unit_adding_only_identical_or_reword_marked_rows_launches_no_grader_and_exits_0(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    launched = []
    monkeypatch.setattr(leaf, "launch", lambda name, prompt, *args, env=None: launched.append(name))
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8<reword> | The widget is square. | corners |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, err, launched) == (0, "", []), (code, out, err, launched)


def test_4852_a_grader_contradiction_line_neither_none_nor_two_ids_exits_2_saying_the_grader_gave_no_answer(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")

    def launch(name, prompt, *args, env=None):
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION.replace("CONTRADICTION: none", "CONTRADICTION: maybe"))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is red. | colour |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    assert (code, "grader gave no answer" in err) == (2, True), (code, out, err)


def test_4852_a_contradiction_in_each_of_two_units_exits_2_once_naming_both_units_new_rows_and_held_ids(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    answers = {"unit.md": "CONTRADICTION: F9 F7", "other.md": "CONTRADICTION: G4 G2"}

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            text = f.read()
        unit = next(u for u in answers if "unit " + u in text)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION.replace("CONTRADICTION: none", answers[unit]))
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "other.md").write_text("The gadget is small.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n" + head + "| F7 | The widget is blue. | because |\n\n"
        "## other.md\n\n" + head + "| G2 | The gadget is small. | size |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n" + head + "| F9 | The widget is red. | colour |\n\n"
        "### other.md\n\n" + head + "| G4 | The gadget is large. | size |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    named = ("unit.md: new row F9 contradicts held row F7" in err, "other.md: new row G4 contradicts held row G2" in err)
    assert (code, named) == (2, (True, True)), (code, out, err)


def test_the_contradiction_grader_prompt_says_it_has_no_tools_and_judges_from_the_given_rows_alone_5193(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    prompts = []

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            prompts.append(f.read())
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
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

    prompt = prompts[0] if prompts else ""
    said = (re.search(r"\bno tools\b", prompt, re.I) is not None,
            re.search(r"\bjudge\b[^.]*\brows\b[^.]*\balone\b", prompt, re.I) is not None)
    assert (code, said) == (0, (True, True)), (code, out, err, prompt)


def test_a_grader_reply_that_is_a_tool_call_written_as_text_is_a_miss_on_every_launch_and_exits_2_as_no_answer_5193(
        tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    tool_call = ('{"type":"result","subtype":"success","is_error":false,"num_turns":1,'
                 '"result":"Bash({\\"command\\": \\"cat BAIL.md\\"})"}\n')
    launched = []

    def launch(name, prompt, *args, env=None):
        launched.append(name)
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(tool_call)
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

    assert (launched, code, "unit.md: the contradiction grader gave no answer" in err) == (
        ["grade-contradiction"] * 3, 2, True), (code, out, err)


def test_a_held_row_listed_as_dropped_beside_a_new_row_puts_neither_it_nor_the_row_it_drops_to_the_grader_5973(tmp_path, run_cli, monkeypatch):
    requirements_preflight = importlib.import_module("veri.requirements_preflight")
    leaf = importlib.import_module("veri.leaf")
    prompts = []

    def launch(name, prompt, *args, env=None):
        with open(prompt, encoding="utf-8") as f:
            prompts.append(f.read())
        os.makedirs(".tdd", exist_ok=True)
        with open(os.path.join(".tdd", name + ".log"), "w", encoding="utf-8") as log:
            log.write(NO_CONTRADICTION)
        return subprocess.CompletedProcess([name, prompt, *args], 0)

    monkeypatch.setattr(leaf, "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | The widget is blue. | because |\n"
        "| F8 | The widget is round. | shape |\n")
    issue = tmp_path / "issue.md"
    issue.write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| F7 | (dropped) | obsolete |\n"
        "| F9 | The widget is shiny. | gloss |\n")

    code, out, err = run_cli(requirements_preflight, [str(issue)], cwd=tmp_path)

    held_and_new = ("(dropped)", "The widget is blue.", "The widget is round.", "The widget is shiny.")
    assert [tuple(text in p for text in held_and_new) for p in prompts] == [(False, False, True, True)], (code, out, err)

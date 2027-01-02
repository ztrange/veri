"""In-process cases for veri/skill_edit_step.py: a step given a change to make."""
import importlib
import json
import subprocess
import types

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


BULLET_UNIT = "The widget is painted a deep blue.\n- a merge is in flight;\n"


def test_a_change_step_on_a_unit_already_graded_pass_launches_an_author_whose_prompt_names_the_change_and_commits_the_unit_list_and_graded_when_the_unit_grades_pass_after_it_2340(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=(0, ""), author=None, run=None,
                                 guard=lambda unit, base, pins: []).step
    change = "delete the bullet - a merge is in flight;"
    prompts = []
    commands = []

    def run(line, **kw):
        cmd = fake.argvs[-1]
        commands.append(cmd)
        if cmd[0].endswith("supervise.sh"):
            prompts.append(open(cmd[3]).read())
            (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
        return 0, "abc1234\n", ""

    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, ["--change", change, str(tmp_path / "issue.md"), "unit.md"])

    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert code == 0 and len(prompts) == 1 and change in prompts[0], (code, err, prompts)
    assert len(commits) == 1 and all(any(n in p for p in commits[0]) for n in ("REQUIREMENTS.md", "GRADED", "unit.md")), commands


def test_a_run_given_no_change_whose_unit_grades_fail_sends_its_author_a_prompt_without_a_change_to_make_line_2340(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    skill_edit_step = skill_edit(grade=[(1, "A1: FAIL - no\n"), (0, "")], author=None, run=None,
                                 guard=lambda unit, base, pins: []).step
    prompts = []

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0].endswith("supervise.sh"):
            prompts.append(open(cmd[3]).read())
        return 0, "abc1234\n", ""

    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert code == 0 and len(prompts) == 1 and "Change to make:" not in prompts[0], (code, err, prompts)


def test_a_change_step_whose_every_author_attempt_leaves_the_prose_unchanged_spends_the_whole_budget_commits_nothing_and_exits_1_2340(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=(0, ""), author=None, run=None,
                                 guard=lambda unit, base, pins: []).step
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    authors = []
    commits = []

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0].endswith("supervise.sh"):
            authors.append(cmd)
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return 0, "abc1234\n", ""

    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               str(tmp_path / "issue.md"), "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "2"})

    after = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert (code, len(authors), len(commits), after) == (1, 2, 0, before), (code, err)


def test_an_added_step_given_a_change_on_a_unit_graded_pass_before_any_author_ran_launches_its_author_and_commits_instead_of_exiting_2_2340(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=(0, ""), author=None, run=None,
                                 guard=lambda unit, base, pins: []).step
    authors = []
    commits = []

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0].endswith("supervise.sh"):
            authors.append(cmd)
            (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return 0, "abc1234\n", ""

    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "--added", "drop the stale bullet",
                                               str(tmp_path / "issue.md"), "unit.md"])

    assert (code, len(authors), len(commits)) == (0, 1, 1), (code, err, authors, commits)


def test_a_run_given_no_change_on_a_unit_graded_pass_launches_no_author_commits_only_the_list_and_graded_and_exits_3_2340(tmp_path, skill_edit, run_cli):
    case = skill_edit(unit=BULLET_UNIT, grade=(0, ""))

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    adds = [c[2:] for c in commands if c[:2] == ["git", "add"]]
    assert launched == [] and code == 3, (code, out, err, launched)
    assert len(adds) == 1 and sorted(adds[0]) == sorted(["REQUIREMENTS.md", "GRADED"]), adds
    committed = [sorted(c[c.index("-m") + 2:]) for c in commands if c[:2] == ["git", "commit"]]
    assert committed == [["GRADED", "REQUIREMENTS.md"]], commands


def test_a_change_step_on_a_unit_already_graded_pass_grades_the_authors_edit_though_the_up_front_passs_own_graded_write_is_uncommitted_2490(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    original = BULLET_UNIT
    edited = "The widget is painted a deep blue.\n"
    skill_edit_step = skill_edit(unit=original, stubbed=False).step
    leaf = importlib.import_module("veri.leaf")
    grade_prose = importlib.import_module("veri.grade_prose")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / ".tdd").mkdir()
    graded_texts = []

    def launch(name, prompt, *args, env=None):
        if name == "grade-prose":
            graded_texts.append((tmp_path / "unit.md").read_text())
            (tmp_path / ".tdd" / "grade-prose.log").write_text(
                '{"type":"result","subtype":"success","is_error":false,"result":'
                '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')
        else:
            (tmp_path / "unit.md").write_text(edited)
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[:2] == ["git", "ls-files"]:
            return 0, "".join(p.name + "\n" for p in sorted(tmp_path.iterdir())
                              if p.name not in (".tdd", "skills")), ""
        if cmd[:2] == ["git", "diff"]:
            return 0, "", ""
        return 0, "abc1234\n", ""

    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})
    monkeypatch.setattr(leaf, "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "issue.md", "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    gradings = [e for e in events if e.get("event") == "grading"]
    assert graded_texts == [original, edited], (code, out, err, graded_texts)
    assert (code, (tmp_path / "unit.md").read_text()) == (0, edited), (code, out, err)
    assert [(e.get("unit"), e.get("verdict")) for e in gradings] == [("unit.md", "PASS")] * 2, (events, err)
    assert gradings[-1]["id"] in (tmp_path / "GRADED").read_text(), (gradings, err)


def test_a_change_step_on_a_unit_already_graded_pass_whose_author_writes_a_stray_path_has_it_flagged_and_restored_and_grades_no_attempt_2490(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    original = BULLET_UNIT
    edited = "The widget is painted a deep blue.\n"
    grades = []

    def grade(path, unit):
        grades.append((tmp_path / unit).read_text())
        (tmp_path / "GRADED").write_text("sig\n")
        return 0, ""

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0].endswith("supervise.sh"):
            (tmp_path / "unit.md").write_text(edited)
            (tmp_path / "stray.txt").write_text("stray\n")
        return 0, "abc1234\n", ""

    skill_edit_step = skill_edit(unit=original, grade=grade, author=None, run=None).step
    skill_edit_guard = skill_edit_step.skill_edit_guard
    monkeypatch.setattr(skill_edit_guard, "_git_lines", lambda *a: sorted(
        p.name for p in tmp_path.iterdir()) if a[0] == "ls-files" else [])
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "issue.md", "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert grades == [original], (code, out, err, grades)
    assert (code, (tmp_path / "stray.txt").exists(), (tmp_path / "unit.md").read_text()) == (1, False, original), (code, out, err)


def test_a_change_step_on_a_unit_already_graded_pass_ends_in_one_commit_of_exactly_the_unit_its_list_its_graded_and_the_pins_2490(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    edited = "The widget is painted a deep blue.\n"
    commands = []

    def grade(path, unit):
        (tmp_path / "GRADED").write_text("sig\n")
        return 0, ""

    def run(line, **kw):
        cmd = fake.argvs[-1]
        commands.append(cmd)
        if cmd[0].endswith("supervise.sh"):
            (tmp_path / "unit.md").write_text(edited)
            (tmp_path / "pin.md").write_text("pin, edited\n")
        return 0, "abc1234\n", ""

    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=grade, author=None, run=None).step
    skill_edit_guard = skill_edit_step.skill_edit_guard
    (tmp_path / "pin.md").write_text("pin\n")
    monkeypatch.setattr(skill_edit_guard, "_git_lines", lambda *a: sorted(
        p.name for p in tmp_path.iterdir()) if a[0] == "ls-files" else [])
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "issue.md", "unit.md", "pin.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert code == 0, (code, out, err)
    assert len(commits) == 1, commits
    assert sorted(commits[0][5:]) == sorted(["unit.md", "REQUIREMENTS.md", "GRADED", "pin.md"]), commits


def test_an_added_flag_before_a_change_flag_applies_both_as_the_change_first_order_does_never_reading_the_literal_change_as_the_issue_body_2472(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=(0, ""), author=None, run=None,
                                 guard=lambda unit, base, pins: []).step
    authors = []
    commits = []

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0].endswith("supervise.sh"):
            authors.append(cmd)
            (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return 0, "abc1234\n", ""

    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, ["--added", "drop the stale bullet",
                                               "--change", "delete the bullet - a merge is in flight;",
                                               str(tmp_path / "issue.md"), "unit.md"])

    assert (code, len(authors), len(commits)) == (0, 1, 1), (code, err, authors, commits)


def test_the_usage_refusal_for_a_bad_argument_list_names_the_change_flag_beside_the_added_flag_2472(run_cli):
    skill_edit_step = importlib.import_module("veri.skill_edit_step")

    code, out, err = run_cli(skill_edit_step, ["only-one-file"])

    assert (code, "--change" in err, "--added" in err) == (2, True, True), (code, err)


def test_a_change_step_whose_author_edits_only_a_pin_file_leaves_the_unit_byte_identical_fails_the_attempt_as_prose_unchanged_and_commits_nothing_2473(tmp_path, monkeypatch, skill_edit, run_cli):
    commits = []

    def launch(name, prompt, *args, env=None):
        (tmp_path / "pin.md").write_text("pin, edited\n")
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(cmd, **kw):
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=(0, ""), author=None, run=run,
                                 guard=lambda unit, base, pins: []).step
    (tmp_path / "pin.md").write_text("pin\n")
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "issue.md", "unit.md", "pin.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert (code, "FAIL: the author left the prose and the rows unchanged" in out, commits) == (1, True, []), (code, out, err)


def test_a_change_step_whose_author_edits_the_unit_and_leaves_every_pin_file_untouched_still_succeeds_and_commits_2473(tmp_path, monkeypatch, skill_edit, run_cli):
    commits = []

    def launch(name, prompt, *args, env=None):
        (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(cmd, **kw):
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

    skill_edit_step = skill_edit(unit=BULLET_UNIT, grade=(0, ""), author=None, run=run,
                                 guard=lambda unit, base, pins: []).step
    (tmp_path / "pin.md").write_text("pin\n")
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "issue.md", "unit.md", "pin.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert (code, len(commits)) == (0, 1), (code, out, err)


def test_the_author_leaf_is_launched_through_veri_leaf_launch_as_author_skill_edit_1_with_bypass_permissions_and_its_edit_is_graded_2498(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    original = BULLET_UNIT
    edited = "The widget is painted a deep blue.\n"
    graded_texts = []
    launched = []

    def grade(path, unit):
        graded_texts.append((tmp_path / unit).read_text())
        (tmp_path / "GRADED").write_text("sig\n")
        return 0, ""

    def launch(name, prompt, *args, env=None):
        launched.append((name, args))
        (tmp_path / "unit.md").write_text(edited)
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(line, **kw):
        return 0, "abc1234\n", ""

    skill_edit_step = skill_edit(unit=original, grade=grade, author=None, run=None).step
    skill_edit_guard = skill_edit_step.skill_edit_guard
    leaf = importlib.import_module("veri.leaf")
    monkeypatch.setattr(skill_edit_guard, "_git_lines", lambda *a: sorted(
        p.name for p in tmp_path.iterdir()) if a[0] == "ls-files" else [])
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake_processes.answers({"": run})
    monkeypatch.setattr(leaf, "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--change", "delete the bullet - a merge is in flight;",
                                               "issue.md", "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    assert [n for n, _ in launched] == ["author-skill-edit-1"], (code, out, err, launched)
    assert launched[0][1][-2:] == ("--permission-mode", "bypassPermissions"), launched
    assert graded_texts == [original, edited], (code, out, err, graded_texts)
    assert (code, (tmp_path / "unit.md").read_text()) == (0, edited), (code, out, err)


def test_the_author_prompt_carries_the_untrusted_text_paragraph_of_leaf_safety_before_the_requirements_3959(tmp_path, monkeypatch, skill_edit, run_cli):
    import re

    from conftest import SCRIPTS
    skill_edit_step = skill_edit(author=None, guard=lambda unit, base, pins: []).step
    prompts = []

    def launch(name, prompt, *args, env=None):
        prompts.append(open(prompt).read())
        return types.SimpleNamespace(returncode=0)

    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch)
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")

    def flat(text):
        return re.sub(r"\s+", " ", text).strip()

    paragraph = flat((SCRIPTS / "prompts" / "_leaf-safety.md").read_text().split("\n\n")[2])
    run_cli(skill_edit_step, ["issue.md", "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "1"})
    prompt = flat(prompts[0]) if len(prompts) == 1 else ""

    assert (paragraph.startswith("{{INCLUDE:"), -1 < prompt.find(paragraph) < prompt.find("A1: The widget is blue.")) \
        == (False, True), prompt


def test_a_change_step_whose_author_drops_a_requirements_row_and_leaves_the_prose_byte_identical_grades_the_attempt_and_commits_after_one_author_4689(tmp_path, monkeypatch, skill_edit, run_cli):
    commits = []
    authors = []

    def launch(name, prompt, *args, env=None):
        authors.append(name)
        (tmp_path / "REQUIREMENTS.md").write_text(
            "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(cmd, **kw):
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

    skill_edit_step = skill_edit(listing=(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is blue. | duplicate |\n"),
        grade=(0, ""), author=None, run=run, guard=lambda unit, base, pins: []).step
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--change", "drop row A2 as a duplicate of A1",
                                               "issue.md", "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "3"})

    assert (code, len(authors), len(commits)) == (0, 1, 1), (code, out, err, authors, commits)


def test_a_change_step_whose_author_rewrites_requirements_rows_and_is_graded_fail_starts_its_next_attempt_on_the_rows_it_began_with_and_exits_1_4689(tmp_path, monkeypatch, skill_edit, run_cli):
    rows = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
            "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | shape |\n")
    commits = []
    seen = []

    def launch(name, prompt, *args, env=None):
        seen.append((tmp_path / "REQUIREMENTS.md").read_text())
        (tmp_path / "REQUIREMENTS.md").write_text(
            "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(cmd, **kw):
        if cmd[:2] == ["git", "commit"]:
            commits.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

    skill_edit_step = skill_edit(listing=rows, grade=(1, "FAIL: rows\n"), author=None, run=run,
                                 guard=lambda unit, base, pins: []).step
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--change", "drop row A2", "issue.md", "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert (code, seen, (tmp_path / "REQUIREMENTS.md").read_text(), commits) == (1, [rows, rows], rows, []), (code, out, err)

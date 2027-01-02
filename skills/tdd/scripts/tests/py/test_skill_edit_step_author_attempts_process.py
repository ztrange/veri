"""Cases for the skill-edit step against a real git repository: the author's attempts, their leaves and their budget."""
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import git, new_repo
from skill_edit_step_process_support import LIST, STEP, STUB_AUTHOR_TOUCHES_GRADED
from stub_script import write_stub


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author that touches GRADED")
def test_an_attempt_that_grades_pass_but_whose_author_touched_graded_is_rejected_spending_the_attempt_and_commits_nothing(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    write_stub(claude, STUB_AUTHOR_TOUCHES_GRADED)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo), "VERI_SKILL_EDIT_BUDGET": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    committed = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", "HEAD"],
                               capture_output=True, text=True).stdout.split()
    assert [ran.returncode, git(repo, "rev-list", "--count", "HEAD"), "GRADED" in committed] \
        == [1, "1", False], (ran.stdout, ran.stderr[-700:])


@pytest.mark.process("a real git repository under an in-process skill-edit step with a stub grader and a stub author")
def test_a_rejected_author_attempts_edits_to_the_unit_are_reset_before_the_next_attempt_1959(tmp_path, monkeypatch, run_cli):
    import importlib
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / "unit.md").write_text("The widget is painted a deep blue.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text("## Problem\n\nText.\n")
    monkeypatch.chdir(repo)
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "t")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "t@t")
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    monkeypatch.setattr(skill_edit_step.skill_edit_tracing, "_trace", lambda *a, **k: [], raising=False)
    seen = []

    def author(unit, path, reasons):
        seen.append((repo / unit).read_text())
        with open(repo / unit, "a") as f:
            f.write("A rejected attempt's edit.\n")
        return 0

    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "_author", author)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert seen == ["The widget is painted a deep blue.\n"] * 2, seen


@pytest.mark.process("a real git repository under an in-process skill-edit step with a stub grader and a recorded supervise launch")
def test_each_author_attempts_leaf_is_named_author_skill_edit_k_for_its_attempt_number_1959(tmp_path, monkeypatch, run_cli):
    import importlib
    import types
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / "unit.md").write_text("The widget is painted a deep blue.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text("## Problem\n\nText.\n")
    monkeypatch.chdir(repo)
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "t")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "t@t")
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    monkeypatch.setattr(skill_edit_step.skill_edit_tracing, "_trace", lambda *a, **k: [], raising=False)
    real_run = subprocess.run
    names = []

    def run(argv, *args, **kwargs):
        if str(argv[0]).endswith("supervise.sh"):
            names.append(argv[1])
            return types.SimpleNamespace(returncode=0)
        return real_run(argv, *args, **kwargs)

    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\n"))
    monkeypatch.setattr(skill_edit_step.subprocess, "run", run)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert names == ["author-skill-edit-1", "author-skill-edit-2"], names


def test_an_author_leaf_is_launched_with_permission_mode_bypass_permissions_2041(tmp_path, monkeypatch):
    import importlib
    skill_edit_attempts = importlib.import_module("veri.skill_edit_attempts")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(LIST % "crimson")
    launched = []
    monkeypatch.setattr(skill_edit_attempts.grader_leaf, "modern_python_dir", lambda: "")
    monkeypatch.setattr(skill_edit_attempts.leaf, "launch",
                        lambda name, prompt, *args, env=None: launched.append(list(args))
                        or subprocess.CompletedProcess([name], 0))

    skill_edit_attempts._author("unit.md", "REQUIREMENTS.md", "A1: FAIL - prose never says crimson\n")

    assert len(launched) == 1, launched
    pairs = [launched[0][i:i + 2] for i in range(len(launched[0]) - 1)]
    assert ["--permission-mode", "bypassPermissions"] in pairs, launched


@pytest.mark.process("a real git repository under an in-process skill-edit step with a faked grader and a faked author launch")
def test_a_grader_that_keeps_rejecting_relaunches_the_author_three_times_by_default_then_exits_1_naming_every_failing_id_in_process_2479(tmp_path, monkeypatch, run_cli):
    import importlib
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt hums.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    monkeypatch.chdir(repo)
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "t")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "t@t")
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    monkeypatch.setattr(skill_edit_step.skill_edit_tracing, "_trace", lambda *a, **k: [], raising=False)
    launches = []

    def author(unit, path, reasons):
        launches.append(unit)
        return 0

    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\nA2: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "_author", author)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    code, out, err = run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"])

    assert [code, len(launches), "A1" in out, "A2" in out] == [1, 3, True, True], (out, err)


@pytest.mark.process("a real git repository under an in-process skill-edit step with a faked grader and a faked author launch")
def test_a_grader_that_keeps_rejecting_relaunches_the_author_exactly_veri_skill_edit_budget_times_in_process_2479(tmp_path, monkeypatch, run_cli):
    import importlib
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt hums.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    monkeypatch.chdir(repo)
    monkeypatch.setenv("VERI_SKILL_EDIT_BUDGET", "2")
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "t")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "t@t")
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    monkeypatch.setattr(skill_edit_step.skill_edit_tracing, "_trace", lambda *a, **k: [], raising=False)
    launches = []

    def author(unit, path, reasons):
        launches.append(unit)
        return 0

    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\nA2: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "_author", author)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    code, out, err = run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"])

    assert [code, len(launches), "A1" in out, "A2" in out] == [1, 2, True, True], (out, err)


@pytest.mark.process("a real git repository under an in-process skill-edit step with a faked grader and a faked author launch")
def test_a_relaunched_author_prompt_carries_the_fail_reasons_of_the_latest_grading_not_the_first_in_process_2479(tmp_path, monkeypatch, run_cli):
    import importlib
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt hums.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    monkeypatch.chdir(repo)
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "t")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "t@t")
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    monkeypatch.setattr(skill_edit_step.skill_edit_tracing, "_trace", lambda *a, **k: [], raising=False)
    gradings = []
    seen = []

    def grade(*a):
        gradings.append(1)
        return 1, "A1: FAIL - grading-%d\n" % len(gradings)

    def author(unit, path, reasons):
        seen.append(reasons)
        return 0

    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", grade)
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "_author", author)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    code, out, err = run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"])

    assert [code, len(seen) >= 2 and "grading-2" in seen[1], len(seen) >= 2 and "grading-1" in seen[1]] \
        == [1, True, False], (code, seen, err)

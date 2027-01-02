"""Cases for skill-edit-step.sh run for real: a new empty unit goes to the author first, an existing one to the grader (2072)."""
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import git, new_repo
from skill_edit_step_process_support import LIST, ROWS, STEP, STUB_ROLE_LOG, STUB_WRITES_UNIT, run_on_a_new_skill


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude recording every call by role")
def test_a_new_empty_unit_launches_the_author_before_any_grader_call_2072(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "README.md").write_text("hello\n")
    (repo / "issue.md").write_text("## Requirements\n\n### skills/new-skill/SKILL.md (new)\n\n" + ROWS)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: base")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_ROLE_LOG)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/new-skill/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert calls[:1] == ["author"], (calls, ran.returncode, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude whose author writes the new unit")
def test_a_new_empty_unit_the_author_then_writes_exits_zero_and_is_committed_2072(tmp_path):
    repo, cap, ran = run_on_a_new_skill(tmp_path, STUB_WRITES_UNIT)

    committed = subprocess.run(["git", "show", "HEAD:skills/new-skill/SKILL.md"], cwd=repo, capture_output=True,
                               text=True).stdout
    assert [ran.returncode, committed] == [0, "The new skill is described.\n"], (ran.returncode, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude recording every call by role")
def test_a_non_empty_existing_unit_is_graded_first_and_a_grader_that_passes_every_row_launches_no_author_exiting_3_2072(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is blue.\nIt stays silent.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is a deep blue. | shade |\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_ROLE_LOG)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert [ran.returncode, calls] == [3, ["grader"]], (ran.returncode, calls, ran.stderr[-700:])

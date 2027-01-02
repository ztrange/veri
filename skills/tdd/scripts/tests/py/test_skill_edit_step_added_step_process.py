"""Cases for skill-edit-step.sh --added run for real against a real git repository and a stub claude."""
import json
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV, SCRIPTS
from repo_builder import git, new_repo
from skill_edit_step_process_support import GRADER, LIST, STEP, STUB_MODEL


@pytest.mark.process("skill-edit-step.sh --added run against a real git repository with a stub grader")
def test_an_added_step_refused_with_exit_2_leaves_git_status_porcelain_empty_2236(tmp_path):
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
        "| A1 | The widget is blue. | shade |\n")
    git(repo, "add", "issue.md")
    git(repo, "commit", "-q", "-m", "issue")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    signed = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)
    assert signed.returncode in (0, 3), (signed.stdout, signed.stderr)
    assert "GRADED" in git(repo, "ls-files"), git(repo, "ls-files")

    ran = subprocess.run([str(STEP), "--added", "reword the widget", "issue.md", "unit.md"], cwd=repo,
                         capture_output=True, text=True, env=env)

    assert [ran.returncode, git(repo, "status", "--porcelain")] == [2, ""], (ran.stdout, ran.stderr)


@pytest.mark.process("skill-edit-step.sh --added run against a real git repository with a stub grader")
def test_an_added_step_on_a_unit_whose_own_table_has_no_rows_refused_with_exit_2_leaves_git_status_porcelain_empty_2236(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text(
        "The widget is painted a deep blue.\n\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n")
    (repo / "issue.md").write_text("## Requirements\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "--added", "reword the widget", "issue.md", "unit.md"], cwd=repo,
                         capture_output=True, text=True, env=env)

    assert [ran.returncode, git(repo, "status", "--porcelain")] == [2, ""], (ran.stdout, ran.stderr)


@pytest.mark.process("suite-red-resume.sh insert then skill-edit-step.sh --added run against a real git repository with a stub grader and a stub author")
def test_the_skill_edit_step_insert_appends_for_a_graded_pinned_red_amends_the_list_regrades_and_commits_exiting_0_3009(tmp_path):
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
    (repo / ".tdd").mkdir()
    ledger = repo / ".tdd" / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    git(repo, "add", "-f", ".tdd/issue-7.md")
    git(repo, "commit", "-q", "-m", "plan: scope #7 into 1 steps (#7)")
    (repo / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    (tmp_path / "red").write_text("test_prd_015_prose_signed.py — FAIL unit.md synopsis\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_MODEL)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}
    base = git(repo, "rev-list", "--count", "HEAD")

    inserted = subprocess.run([str(SCRIPTS / "suite-red-resume.sh"), "insert", str(ledger), str(tmp_path / "red")], cwd=repo,
                              capture_output=True, text=True, env=env)
    steps = [line[6:] for line in ledger.read_text().splitlines() if line.startswith("- [ ]") and "⟦skill-edit⟧" in line]
    ran = subprocess.run([str(STEP), "--added", steps[0] if steps else "", "issue.md", "unit.md"], cwd=repo,
                         capture_output=True, text=True, env=env)

    assert [inserted.returncode, len(steps), ran.returncode, int(git(repo, "rev-list", "--count", "HEAD")) - int(base),
            sorted(git(repo, "show", "--name-only", "--format=", "HEAD").splitlines()),
            "crimson" in (repo / "REQUIREMENTS.md").read_text()] \
        == [0, 1, 0, 1, ["GRADED", "REQUIREMENTS.md", "unit.md"], True], (inserted.stderr, ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh --added run against real git repositories with a stub grader")
def test_an_added_step_on_a_pass_unit_signs_it_when_graded_has_only_another_units_line_or_no_file_exiting_3_3310(tmp_path):
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    seen = {}
    for name, graded in (("other_line", "other.md 0123456789ab 2020-01-01 g1 t1\n"), ("no_file", None)):
        repo = tmp_path / name
        repo.mkdir()
        new_repo(repo)
        (repo / ".gitignore").write_text(".tdd/\n")
        (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
        (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
        (repo / "issue.md").write_text(
            "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
            "| A1 | The widget is blue. | shade |\n")
        if graded is not None:
            (repo / "GRADED").write_text(graded)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "feat: unit")
        ran = subprocess.run([str(STEP), "--added", "sign the widget", "issue.md", "unit.md"], cwd=repo,
                             capture_output=True, text=True, env=env)
        signed = (repo / "GRADED").read_text() if (repo / "GRADED").exists() else ""
        seen[name] = [ran.returncode, any(line.startswith("unit.md ") for line in signed.splitlines()),
                      git(repo, "status", "--porcelain")]

    assert seen == {"other_line": [3, True, ""], "no_file": [3, True, ""]}, seen

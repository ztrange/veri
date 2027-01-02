"""Cases for skill-edit-step.sh run for real: the unit's requirements table and its REQUIREMENTS.md section (1959)."""
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import git, new_repo
from skill_edit_step_process_support import GRADER, ROWS, STEP


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_a_unit_holding_its_own_requirements_table_with_no_list_beside_it_has_the_table_moved_into_a_new_requirements_md_in_the_same_commit_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "vdev").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    unit = repo / "skills" / "vdev" / "SKILL.md"
    unit.write_text("The widget is blue.\nIt stays silent.\n\n## Requirements\n\n" + ROWS)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text("## Problem\n\nnothing about requirements\n")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/vdev/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    beside = repo / "skills" / "vdev" / "REQUIREMENTS.md"
    moved = beside.read_text() if beside.exists() else ""
    committed = git(repo, "show", "--name-only", "--format=", "HEAD").splitlines()
    assert [ROWS in moved, "## Requirements" in unit.read_text(),
            "skills/vdev/REQUIREMENTS.md" in committed and "skills/vdev/SKILL.md" in committed] \
        == [True, False, True], (ran.returncode, ran.stdout, ran.stderr[-700:], moved, committed)


@pytest.mark.process("skill-edit-step.sh run against a real git repository")
def test_a_requirements_heading_naming_no_existing_unit_and_not_marked_new_exits_2_naming_the_heading_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "vdev").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "skills" / "vdev" / "SKILL.md").write_text("The widget is blue.\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text("## Requirements\n\n### skills/missing/SKILL.md\n\n" + ROWS)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/vdev/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    assert [ran.returncode, "skills/missing/SKILL.md" in ran.stderr] == [2, True], (ran.returncode, ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_a_unit_with_no_requirements_list_against_an_issue_with_no_requirements_section_exits_3_leaving_the_unit_unchanged_and_creating_no_requirements_md_1959(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is painted a deep blue.\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text("## Problem\n\nnothing about requirements\n")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    assert [ran.returncode, "Traceback" in ran.stderr, (repo / "unit.md").read_text(),
            (repo / "REQUIREMENTS.md").exists()] \
        == [3, False, "The widget is painted a deep blue.\n", False], (ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_an_issue_rewording_one_row_of_a_unit_below_the_root_with_its_path_section_leaves_one_row_per_id_reworded_in_place_and_no_basename_section_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "vdev").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    beside = repo / "skills" / "vdev" / "REQUIREMENTS.md"
    beside.write_text("## skills/vdev/SKILL.md\n\n" + ROWS)
    (repo / "issue.md").write_text(
        "## Requirements\n\n### skills/vdev/SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is a deep blue. | shade |\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/vdev/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    text = beside.read_text()
    rows = [line for line in text.splitlines() if line.startswith("| A")]
    assert [ran.returncode, rows, "## SKILL.md" in text.splitlines(), git(repo, "status", "--porcelain")] \
        == [3, ["| A1 | The widget is a deep blue. | shade |", "| A2 | The widget never hums. | quiet |"], False, ""], \
        (ran.stdout, ran.stderr[-700:], text)


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_a_new_unit_from_a_path_new_heading_gets_a_requirements_md_section_headed_by_its_repo_relative_path_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "new-skill").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "README.md").write_text("hello\n")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### skills/new-skill/SKILL.md (new)\n\n" + ROWS)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: base")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/new-skill/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    beside = repo / "skills" / "new-skill" / "REQUIREMENTS.md"
    headings = [line for line in beside.read_text().splitlines() if line.startswith("## ")] if beside.exists() else []
    assert headings == ["## skills/new-skill/SKILL.md"], (ran.returncode, ran.stdout, ran.stderr[-700:], headings)


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_a_new_unit_from_a_path_new_heading_is_graded_and_signed_exiting_0_or_3_with_a_clean_tree_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "new-skill").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "README.md").write_text("hello\n")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### skills/new-skill/SKILL.md (new)\n\n" + ROWS)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: base")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/new-skill/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    graded = repo / "skills" / "new-skill" / "GRADED"
    lines = graded.read_text().splitlines() if graded.exists() else []
    assert [ran.returncode in (0, 3), any("skills/new-skill/SKILL.md" in line for line in lines),
            git(repo, "status", "--porcelain")] == [True, True, ""], \
        (ran.returncode, ran.stdout, ran.stderr[-700:], lines)


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_a_unit_with_no_table_beside_a_requirements_md_holding_only_another_units_section_against_an_issue_stating_no_rows_exits_3_launching_no_grader_leaving_the_tree_clean_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "vdev").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\n")
    beside = repo / "skills" / "vdev" / "REQUIREMENTS.md"
    original = "## skills/other/SKILL.md\n\n" + ROWS
    beside.write_text(original)
    (repo / "issue.md").write_text("## Problem\n\nnothing about requirements\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    launched = tmp_path / "launched"
    claude = tmp_path / "claude"
    claude.write_text(GRADER + "echo run >> '%s'\n" % launched)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/vdev/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    assert [ran.returncode, launched.exists(), beside.read_text(), (beside.parent / "GRADED").exists(),
            git(repo, "status", "--porcelain")] == [3, False, original, False, ""], \
        (ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_a_path_new_heading_for_a_unit_in_a_directory_that_does_not_exist_yet_is_not_refused_and_creates_the_unit_1959(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "README.md").write_text("hello\n")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### skills/new-skill/SKILL.md (new)\n\n" + ROWS)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: base")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/new-skill/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    assert [ran.returncode in (0, 3), (repo / "skills" / "new-skill" / "SKILL.md").exists()] == [True, True], \
        (ran.returncode, ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_an_issue_rewording_and_adding_rows_edits_only_the_path_section_leaving_a_following_basename_section_byte_identical_1959(tmp_path):
    repo = tmp_path / "repo"
    (repo / "skills" / "vdev").mkdir(parents=True)
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "skills" / "vdev" / "SKILL.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    beside = repo / "skills" / "vdev" / "REQUIREMENTS.md"
    basename_section = "## SKILL.md\n\n" + ROWS
    beside.write_text("## skills/vdev/SKILL.md\n\n" + ROWS + "\n" + basename_section)
    (repo / "issue.md").write_text(
        "## Requirements\n\n### skills/vdev/SKILL.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is a deep blue. | shade |\n| A3 | The widget never rattles. | steady |\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    claude = tmp_path / "claude"
    claude.write_text(GRADER.replace("A2: PASS - ok\\n", "A2: PASS - ok\\nA3: PASS - ok\\n")
                        .replace('"is_error":false,', '"is_error":false,"duration_ms":1,"duration_api_ms":1,"num_turns":1,"total_cost_usd":0,"usage":{"input_tokens":1,"output_tokens":1,"cache_read_input_tokens":0,"cache_creation_input_tokens":0},'))
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "skills/vdev/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)

    text = beside.read_text()
    path_part, _, basename_part = text.partition("## SKILL.md\n")
    assert [ran.returncode, [line for line in path_part.splitlines() if line.startswith("| A")], "## SKILL.md\n" + basename_part] \
        == [3, ["| A1 | The widget is a deep blue. | shade |", "| A2 | The widget never hums. | quiet |",
                "| A3 | The widget never rattles. | steady |"], basename_section], (ran.stdout, ran.stderr[-700:], text)

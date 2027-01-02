"""Cases for skill-edit-step.sh run for real: a named pin file is committed with the unit and keeps matching it (2232)."""
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import git, new_repo
from skill_edit_step_process_support import LIST, STEP, STUB_AUTHOR_EDITS_PROSE

STUB_AUTHOR_EDITS_PROSE_AND_PIN = STUB_AUTHOR_EDITS_PROSE.replace(
    "  reply='edited' ;;", "  echo pinned-crimson > \"$VERI_TEST_REPO/pin.txt\"\n  reply='edited' ;;")


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author that edits the prose and a pin file")
def test_an_attempt_that_edits_the_unit_and_a_named_pin_file_commits_the_pin_file_with_the_unit_list_and_graded_in_one_commit_exiting_0_2232(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    (repo / "pin.txt").write_text("pinned-blue\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_AUTHOR_EDITS_PROSE_AND_PIN)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md", "pin.txt"], cwd=repo, capture_output=True, text=True, env=env)

    assert [ran.returncode, git(repo, "rev-list", "--count", "HEAD"),
            sorted(git(repo, "show", "--name-only", "--format=", "HEAD").splitlines())] \
        == [0, "2", ["GRADED", "REQUIREMENTS.md", "pin.txt", "unit.md"]], (ran.stdout, ran.stderr[-700:])


STUB_AUTHOR_EDITS_PROSE_AND_REPINS = STUB_AUTHOR_EDITS_PROSE.replace(
    "  reply='edited' ;;", "  cksum < \"$VERI_TEST_REPO/unit.md\" > \"$VERI_TEST_REPO/pin.txt\"\n  reply='edited' ;;")


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author that edits the prose and re-pins its checksum")
def test_a_step_that_changes_a_checksum_pinned_unit_sentence_leaves_the_pin_matching_at_the_base_and_every_commit_it_makes_2232(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    (repo / "pin.txt").write_text(subprocess.run(["cksum"], input=(repo / "unit.md").read_text(), capture_output=True, text=True).stdout)
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_AUTHOR_EDITS_PROSE_AND_REPINS)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md", "pin.txt"], cwd=repo, capture_output=True, text=True, env=env)

    def pin_holds(commit):
        unit = subprocess.run(["git", "-C", str(repo), "show", commit + ":unit.md"], capture_output=True, text=True).stdout
        pin = subprocess.run(["git", "-C", str(repo), "show", commit + ":pin.txt"], capture_output=True, text=True).stdout
        return subprocess.run(["cksum"], input=unit, capture_output=True, text=True).stdout == pin

    commits = git(repo, "rev-list", base + "..HEAD").splitlines()
    assert [ran.returncode, len(commits), [pin_holds(c) for c in [base, *commits]]] == [0, 1, [True, True]], \
        (ran.stdout, ran.stderr[-700:])

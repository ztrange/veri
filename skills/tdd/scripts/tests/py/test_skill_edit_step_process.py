"""Cases for skill-edit-step.sh that start the real entry point against a real git repository and a stub claude."""
import json
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV, SCRIPTS
from repo_builder import git, new_repo
from skill_edit_step_process_support import (
    GRADER,
    LIST,
    ROWS_SH,
    STEP,
    STUB_AUTHOR_EDITS_PROSE,
    STUB_MODEL,
    TRACE_SH,
)

OWED = SCRIPTS / "prose-owed.sh"


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader")
def test_changed_ids_that_already_pass_launch_no_author_and_commit_the_list_and_graded_line_exiting_3(tmp_path):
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
        "| A1<reword> | The widget is a deep blue. | shade |\n")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)
    owed = subprocess.run([str(OWED), "."], cwd=repo, capture_output=True, text=True, env=env)

    log = repo / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    others = [e for e in events if e.get("event") != "grading"]
    assert [ran.returncode, git(repo, "rev-list", "--count", "HEAD"),
            sorted(git(repo, "show", "--name-only", "--format=", "HEAD").splitlines()),
            owed.stdout, [e.get("event") for e in others if "author" in json.dumps(e)]] \
        == [3, "2", ["GRADED", "REQUIREMENTS.md"], "", ["skill-edit-no-author"]], (ran.stdout, ran.stderr, events)


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author")
def test_a_failing_changed_id_launches_an_author_leaf_under_the_author_role_whose_prompt_has_the_unit_requirements_and_fail_reasons_but_no_why_cell(tmp_path):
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
        "| A1<reword> | The widget is crimson. | secret-why-cell |\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_MODEL)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    log = repo / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    launches = [e for e in events if e.get("event") == "launch" and e.get("actor") == "author"]
    author = cap / "author.txt"
    prompt = author.read_text() if author.exists() else ""
    assert len(launches) == 1, (ran.returncode, ran.stderr[-700:])
    for wanted in ["It stays silent.", "A1", "The widget is crimson.", "A2", "The widget never hums.",
                   "prose never says crimson"]:
        assert wanted in prompt, (wanted, prompt)
    for secret in ["secret-why-cell", "quiet", "because"]:
        assert secret not in prompt, (secret, prompt)


STUB_UNCHANGED_FAILS = """#!/bin/sh
""" + TRACE_SH + ROWS_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
answer_trace
case "$prompt" in
*"You grade a piece of prose"*)
  n=$(cat "$VERI_TEST_CAP/grades" 2>/dev/null || echo 0)
  case "$prompt" in *"A2: "*) echo $((n + 1)) > "$VERI_TEST_CAP/grades"; echo "$n" > "$VERI_TEST_CAP/cur" ;; *) n=$(cat "$VERI_TEST_CAP/cur") ;; esac
  if [ "$n" -lt 3 ]; then
    reply_rows A2 'prose never says silent'
  else
    reply_rows '' ''
  fi ;;
*)
  git rev-list --count HEAD > "$VERI_TEST_CAP/commits-at-author"
  [ -n "$VERI_TEST_REPO" ] && echo "It stays silent." >> "$VERI_TEST_REPO/unit.md"
  reply='edited' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author")
def test_changed_ids_that_pass_with_an_unchanged_id_failing_make_no_commit_before_the_author_and_do_not_exit_3(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt hums.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is a deep blue. | shade |\n")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_UNCHANGED_FAILS)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    at_author = cap / "commits-at-author"
    log = repo / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    launches = [e for e in events if e.get("event") == "launch" and e.get("actor") == "author"]
    assert [ran.returncode != 3, len(launches), at_author.read_text().strip() if at_author.exists() else None] \
        == [True, 1, "1"], (ran.returncode, ran.stderr[-700:])


STUB_ALWAYS_REJECT = """#!/bin/sh
""" + TRACE_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
answer_trace
case "$prompt" in
*"You grade a piece of prose"*)
  reply='BEGIN GRADES\\nA1: FAIL - prose never says crimson\\nA2: FAIL - prose still hums\\nVERDICT: REJECT\\nEND GRADES' ;;
*)
  reply='edited' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


STUB_UNPARSEABLE = """#!/bin/sh
""" + TRACE_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
answer_trace
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"no verdict here"}'
"""


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader that gives no verdict")
def test_a_grader_that_gives_no_parseable_verdict_exits_2(tmp_path):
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
        "| A1<reword> | The widget is a deep blue. | shade |\n")
    claude = tmp_path / "claude"
    claude.write_text(STUB_UNPARSEABLE)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    log = repo / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [ran.returncode, git(repo, "rev-list", "--count", "HEAD"),
            [e.get("event") for e in events if e.get("event") == "skill-edit-no-author"],
            "skill-edit-step.sh:" in ran.stderr, "grade-prose.sh: no verdict obtained" in ran.stderr] \
        == [2, "1", [], False, True], (ran.stdout, ran.stderr[-700:])


STUB_AUTHOR_KILLED = """#!/bin/sh
""" + TRACE_SH + ROWS_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
answer_trace
case "$prompt" in
*"You grade a piece of prose"*)
  n=$(cat "$VERI_TEST_CAP/grades" 2>/dev/null || echo 0)
  case "$prompt" in *"A2: "*) echo $((n + 1)) > "$VERI_TEST_CAP/grades"; echo "$n" > "$VERI_TEST_CAP/cur" ;; *) n=$(cat "$VERI_TEST_CAP/cur") ;; esac
  if [ "$n" = 0 ]; then
    reply_rows A1 'prose never says crimson'
  else
    reply_rows '' ''
  fi ;;
*)
  exit 2 ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author that exits 2")
def test_an_author_leaf_whose_supervisor_exits_2_exits_2_without_grading_again_or_relaunching(tmp_path):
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
    claude.write_text(STUB_AUTHOR_KILLED)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_STUCK_RETRIES": "0", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    log = repo / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    launches = [e for e in events if e.get("event") == "launch" and e.get("actor") == "author"]
    assert [ran.returncode, len(launches), (cap / "grades").read_text().strip(),
            git(repo, "rev-list", "--count", "HEAD")] == [2, 1, "1", "1"], (ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a stub author that edits the prose")
def test_an_attempt_that_grades_pass_and_passes_the_guard_commits_list_prose_and_graded_in_one_commit_exiting_0_leaving_nothing_owed(tmp_path):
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
    claude.write_text(STUB_AUTHOR_EDITS_PROSE)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo),
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)
    owed = subprocess.run([str(OWED), "."], cwd=repo, capture_output=True, text=True, env=env)

    assert [ran.returncode, git(repo, "rev-list", "--count", "HEAD"),
            sorted(git(repo, "show", "--name-only", "--format=", "HEAD").splitlines()), owed.stdout] \
        == [0, "2", ["GRADED", "REQUIREMENTS.md", "unit.md"], ""], (ran.stdout, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub grader and a bad VERI_SKILL_EDIT_BUDGET")
def test_a_bad_veri_skill_edit_budget_exits_2_from_validating_it_when_every_other_call_before_launching_succeeds(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is painted a deep blue.\nIt hums.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "issue.md").write_text(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1<reword> | The widget is crimson. | shade |\n")
    claude = tmp_path / "claude"
    claude.write_text(STUB_ALWAYS_REJECT)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_SKILL_EDIT_BUDGET": "many",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    log = repo / ".tdd" / "events.jsonl"
    launched = log.exists() and log.read_text().strip() != ""
    assert [ran.returncode, launched, "VERI_SKILL_EDIT_BUDGET" in ran.stderr] == [2, False, True], (ran.stdout, ran.stderr[-700:])


BUILD = SCRIPTS / "build-verify-prompt.sh"


@pytest.mark.process("skill-edit-step.sh then build-verify-prompt.sh run against a real git repository with a stub grader")
def test_a_unit_whose_prose_and_requirements_are_already_present_exits_3_and_the_diff_prompt_built_afterwards_names_it_as_already_present_3404(tmp_path):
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
        "| A1<reword> | The widget is a deep blue. | shade |\n")
    claude = tmp_path / "claude"
    claude.write_text(GRADER)
    claude.chmod(0o755)
    spec = tmp_path / "spec.md"
    spec.write_text("spec\n")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_ISSUE": "3404",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)
    built = subprocess.run([str(BUILD), "--step", "s", "--fast-cmd", "make unit", "--branch-base", git(repo, "rev-parse", "HEAD"), "diff",
                            str(spec), "4567def"],
                           cwd=repo, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)

    prompt = " ".join(built.stdout.split())
    assert (ran.returncode, built.returncode, "unit.md" in prompt, "already present" in prompt) \
        == (3, 0, True, True), (ran.stderr, built.stderr)

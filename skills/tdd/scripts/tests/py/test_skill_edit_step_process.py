"""Cases for skill-edit-step.sh that start the real entry point against a real git repository and a stub claude."""
import json
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV, SCRIPTS
from repo_builder import new_repo

STEP = SCRIPTS / "skill-edit-step.sh"
OWED = SCRIPTS / "prose-owed.sh"
TRACE_SH = r"""
answer_trace() {
  case "$prompt" in *"TRACED <id>"*) ;; *) return 0 ;; esac
  reply=$(printf '%s\n' "$prompt" | sed -n 's/^CLAIM \([^ ]*\).*/NOT-CODE \1/p' | awk '{ printf "%s%s", sep, $0; sep = "\\n" }')
  printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
  exit 0
}
"""
GRADER = """#!/bin/sh
""" + TRACE_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
answer_trace
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}'
"""
LIST = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is %s. | because |\n| A2 | The widget never hums. | quiet |\n")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=veri", "-c", "user.email=veri@example.test", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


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


ROWS_SH = r"""
reply_rows() {
  body=""; verdict=PASS
  for id in $(printf '%s\n' "$prompt" | sed -n '/^Requirements:$/,$ s/^\([A-Z][0-9]*\): .*/\1/p'); do
    if [ "$id" = "$1" ]; then body="$body\\n$id: FAIL - $2"; verdict=REJECT; else body="$body\\n$id: PASS - ok"; fi
  done
  reply="BEGIN GRADES$body\\nVERDICT: $verdict\\nEND GRADES"
}
"""

STUB_MODEL = """#!/bin/sh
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
  printf '%s' "$prompt" > "$VERI_TEST_CAP/author.txt"
  [ -n "$VERI_TEST_REPO" ] && echo "The widget is crimson." >> "$VERI_TEST_REPO/unit.md"
  reply='edited' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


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


STUB_AUTHOR_TOUCHES_GRADED = """#!/bin/sh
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
  echo tampered > "$VERI_TEST_REPO/GRADED"
  reply='edited' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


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
    claude.write_text(STUB_AUTHOR_TOUCHES_GRADED)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_REPO": str(repo), "VERI_SKILL_EDIT_BUDGET": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    committed = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", "HEAD"],
                               capture_output=True, text=True).stdout.split()
    assert [ran.returncode, git(repo, "rev-list", "--count", "HEAD"), "GRADED" in committed] \
        == [1, "1", False], (ran.stdout, ran.stderr[-700:])


STUB_AUTHOR_EDITS_PROSE = STUB_AUTHOR_TOUCHES_GRADED.replace(
    'echo tampered > "$VERI_TEST_REPO/GRADED"', 'echo "The widget is crimson." >> "$VERI_TEST_REPO/unit.md"')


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


ROWS = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n| A2 | The widget never hums. | quiet |\n"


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

    monkeypatch.setattr(skill_edit_step, "_grade", lambda *a: (1, "A1: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\n"))
    monkeypatch.setattr(skill_edit_step, "_author", author)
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

    monkeypatch.setattr(skill_edit_step, "_grade", lambda *a: (1, "A1: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\n"))
    monkeypatch.setattr(skill_edit_step.subprocess, "run", run)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert names == ["author-skill-edit-1", "author-skill-edit-2"], names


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


def test_an_author_leaf_is_launched_with_permission_mode_bypass_permissions_2041(tmp_path, monkeypatch):
    import importlib
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\nIt stays silent.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(LIST % "crimson")
    launched = []
    monkeypatch.setattr(skill_edit_step.grader_leaf, "modern_python_dir", lambda: "")
    monkeypatch.setattr(skill_edit_step.leaf, "launch",
                        lambda name, prompt, *args, env=None: launched.append(list(args))
                        or subprocess.CompletedProcess([name], 0))

    skill_edit_step._author("unit.md", "REQUIREMENTS.md", "A1: FAIL - prose never says crimson\n")

    assert len(launched) == 1, launched
    pairs = [launched[0][i:i + 2] for i in range(len(launched[0]) - 1)]
    assert ["--permission-mode", "bypassPermissions"] in pairs, launched


STUB_ROLE_LOG = """#!/bin/sh
""" + TRACE_SH + ROWS_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
answer_trace
case "$prompt" in
*"You grade a piece of prose"*)
  echo grader >> "$VERI_TEST_CAP/roles"
  reply_rows '' '' ;;
*)
  echo author >> "$VERI_TEST_CAP/roles"
  reply='edited' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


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


STUB_WRITES_UNIT = STUB_ROLE_LOG.replace(
    "  reply='edited' ;;",
    "  echo 'The new skill is described.' >skills/new-skill/SKILL.md\n  reply='edited' ;;")


def run_on_a_new_skill(tmp_path, stub, extra_env=None):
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
    claude.write_text(stub)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", **(extra_env or {})}

    ran = subprocess.run([str(STEP), "issue.md", "skills/new-skill/SKILL.md"], cwd=repo, capture_output=True,
                         text=True, env=env)
    return repo, cap, ran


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

    monkeypatch.setattr(skill_edit_step, "_grade", lambda *a: (1, "A1: FAIL - no\nA2: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\nA2: FAIL - no\n"))
    monkeypatch.setattr(skill_edit_step, "_author", author)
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

    monkeypatch.setattr(skill_edit_step, "_grade", lambda *a: (1, "A1: FAIL - no\nA2: FAIL - no\n"))
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", lambda *a: (1, "A1: FAIL - no\nA2: FAIL - no\n"))
    monkeypatch.setattr(skill_edit_step, "_author", author)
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

    monkeypatch.setattr(skill_edit_step, "_grade", grade)
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "grade", grade)
    monkeypatch.setattr(skill_edit_step, "_author", author)
    monkeypatch.setattr(importlib.import_module("veri.skill_edit_attempts"), "_author", author)
    monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", lambda unit, base, pins: [])

    code, out, err = run_cli(skill_edit_step, [str(repo / "issue.md"), "unit.md"])

    assert [code, len(seen) >= 2 and "grading-2" in seen[1], len(seen) >= 2 and "grading-1" in seen[1]] \
        == [1, True, False], (code, seen, err)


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


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude recording the author, trace and grader calls")
def test_the_trace_prompt_reaches_the_stub_after_the_author_prompt_and_before_the_grader_prompt_4759(tmp_path):
    stub = STUB_WRITES_UNIT.replace(
        "\nanswer_trace\n",
        '\ncase "$prompt" in *"TRACED <id>"*) echo trace >> "$VERI_TEST_CAP/roles" ;; esac\nanswer_trace\n')
    repo, cap, ran = run_on_a_new_skill(tmp_path, stub)

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert [calls[:3], calls.count("trace"), (repo / ".tdd" / "verify-trace-rows.log").exists(), ran.returncode] \
        == [["author", "trace", "grader"], 1, True, 0], (calls, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh --added run against a real git repository with a stub claude recording the trace, author and grader calls")
def test_an_added_step_that_runs_no_author_sends_the_trace_prompt_to_the_stub_before_the_grader_prompt_4759(tmp_path):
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
    claude.write_text(STUB_ROLE_LOG.replace(
        "\nanswer_trace\n",
        '\ncase "$prompt" in *"TRACED <id>"*) echo trace >> "$VERI_TEST_CAP/roles" ;; esac\nanswer_trace\n'))
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "--added", "reword the widget", "issue.md", "unit.md"], cwd=repo,
                         capture_output=True, text=True, env=env)

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert [calls, ran.returncode] == [["trace", "grader"], 3], (calls, ran.stderr[-700:])


STUB_FAILS_THEN_AUTHOR = """#!/bin/sh
""" + TRACE_SH + ROWS_SH + """case "$2" in --*|"") prompt=$(cat) ;; *) prompt=$2 ;; esac
case "$prompt" in *"TRACED <id>"*) echo trace >> "$VERI_TEST_CAP/roles" ;; esac
answer_trace
case "$prompt" in
*"You grade a piece of prose"*)
  echo grader >> "$VERI_TEST_CAP/roles"
  if [ "$VERI_TEST_FAILS" = 1 ] && [ ! -e "$VERI_TEST_CAP/authored" ]; then reply_rows A1 'prose never says deep blue'; else reply_rows '' ''; fi ;;
*)
  echo author >> "$VERI_TEST_CAP/roles"
  echo 'The widget is a deep blue.' >> unit.md
  : > "$VERI_TEST_CAP/authored"
  reply='edited' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"'"$reply"'"}'
"""


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude recording the trace, author and grader calls")
@pytest.mark.parametrize("flags, fails", [(["--added", "reword the widget", "--change", "say deep blue"], "0"), ([], "1")],
                         ids=["added_with_change", "first_grade_fails"])
def test_a_run_that_goes_to_the_author_sends_no_trace_prompt_to_the_stub_before_the_author_prompt_4759(tmp_path, flags, fails):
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
    claude.write_text(STUB_FAILS_THEN_AUTHOR)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "VERI_TEST_FAILS": fails, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), *flags, "issue.md", "unit.md"], cwd=repo, capture_output=True, text=True, env=env)

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    before_author = calls[:calls.index("author")] if "author" in calls else None
    assert [before_author is not None, "trace" in (before_author or [])] == [True, False], (calls, ran.returncode, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude whose trace leaf answers garbage")
def test_a_garbage_trace_answer_exits_2_naming_no_verdict_and_runs_no_grade(tmp_path):
    stub = STUB_WRITES_UNIT.replace(
        "\nanswer_trace\n",
        '\ncase "$prompt" in *"TRACED <id>"*) echo trace >> "$VERI_TEST_CAP/roles"\n'
        "  printf '%s\\n''{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"no idea, sorry\"}'\n"
        "  exit 0 ;; esac\n")
    repo, cap, ran = run_on_a_new_skill(tmp_path, stub, {"VERI_NO_VERDICT_RETRIES": "0"})

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert [ran.returncode, "no-verdict" in ran.stderr, calls] == [2, True, ["author", "trace"]], \
        (calls, ran.stderr[-700:])


def trace_answering(sed_script):
    """A stub's trace branch: it logs `trace` and answers each `CLAIM` line through `sed_script`."""
    return ('\ncase "$prompt" in *"TRACED <id>"*) echo trace >> "$VERI_TEST_CAP/roles"\n'
            "  reply=$(printf '%s\\n' \"$prompt\" | sed -n '" + sed_script + "'"
            " | awk '{ printf \"%s%s\", sep, $0; sep = \"\\\\n\" }')\n"
            "  printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"'\"$reply\"'\"}'\n"
            "  exit 0 ;; esac\n")


UNTRACED_ROWS = trace_answering(r"s/^CLAIM \(S[0-9]*\) .*/NOT-CODE \1/p; s/^CLAIM \([^ ]*\) .*/UNTRACED \1 no code names it/p")


def run_added_with_no_author(tmp_path, stub, extra_env=None):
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
    claude.write_text(stub)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_TEST_CAP": str(cap), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", **(extra_env or {})}

    ran = subprocess.run([str(STEP), "--added", "reword the widget", "issue.md", "unit.md"], cwd=repo,
                         capture_output=True, text=True, env=env)
    return repo, cap, ran


@pytest.mark.process("skill-edit-step.sh run against a real git repository with a stub claude whose trace leaf answers UNTRACED for every row")
@pytest.mark.parametrize("path, run, stub, wanted", [
    ("author", run_on_a_new_skill, STUB_WRITES_UNIT, ["author", "trace"]),
    ("added_no_author", run_added_with_no_author, STUB_ROLE_LOG, ["trace"]),
], ids=["author", "added_no_author"])
def test_an_untraced_row_exits_1_with_a_row_untraced_bail(tmp_path, path, run, stub, wanted):
    repo, cap, ran = run(tmp_path, stub.replace("\nanswer_trace\n", UNTRACED_ROWS), {"VERI_EVENT_STRICT": "1"})

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    events = repo / ".tdd" / "events.jsonl"
    bails = [json.loads(line) for line in (events.read_text().splitlines() if events.exists() else [])
             if json.loads(line).get("event") == "bail"]
    assert [ran.returncode, calls, "skill-edit-step.sh: row-untraced:" in ran.stderr, bails] == [1, wanted, True, []], \
        (path, calls, ran.stderr[-700:])


@pytest.mark.process("skill-edit-step.sh --added run against a real git repository with a stub claude whose trace leaf answers garbage")
def test_a_garbage_trace_answer_on_the_added_path_that_runs_no_author_exits_2_naming_no_verdict_and_runs_no_grade(tmp_path):
    repo, cap, ran = run_added_with_no_author(
        tmp_path, STUB_ROLE_LOG.replace("\nanswer_trace\n", trace_answering(r"s/^CLAIM .*/no idea, sorry/p")),
        {"VERI_NO_VERDICT_RETRIES": "0"})

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert [ran.returncode, "no-verdict" in ran.stderr, calls] == [2, True, ["trace"]], (calls, ran.stderr[-700:])



@pytest.mark.process("skill-edit-step.sh --added run against a real git repository with a stub claude whose trace leaf logs its launch")
def test_an_added_step_whose_rows_changed_only_by_id_and_no_sentence_launches_no_trace_leaf_and_goes_to_the_grade_4913(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    new_repo(repo)
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "unit.md").write_text("The widget is blue.\nIt stays silent.\n")
    (repo / "REQUIREMENTS.md").write_text(LIST % "blue")
    (repo / "issue.md").write_text("## What happened\n\nThe widget rows were renumbered.\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: unit")
    (repo / "REQUIREMENTS.md").write_text((LIST % "blue").replace("| A1 |", "| A3 |").replace("| A2 |", "| A4 |"))
    git(repo, "commit", "-q", "-am", "fix: renumber the widget rows")
    cap = tmp_path / "cap"
    cap.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(STUB_ROLE_LOG.replace("\nanswer_trace\n", trace_answering(r"1s/.*/There is nothing to trace./p")))
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_CAP": str(cap), "VERI_NO_VERDICT_RETRIES": "0",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    ran = subprocess.run([str(STEP), "--added", "regrade the renumbered widget rows", "issue.md", "unit.md"], cwd=repo,
                         capture_output=True, text=True, env=env)

    roles = cap / "roles"
    calls = roles.read_text().split() if roles.exists() else []
    assert [calls, ran.returncode] == [["grader"], 3], (calls, ran.stderr[-700:])

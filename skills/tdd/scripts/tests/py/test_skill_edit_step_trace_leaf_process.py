"""Cases for skill-edit-step.sh run for real: when the trace leaf is launched and what its answer does (4759, 4913)."""
import json
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import git, new_repo
from skill_edit_step_process_support import (
    LIST,
    ROWS_SH,
    STEP,
    STUB_ROLE_LOG,
    STUB_WRITES_UNIT,
    TRACE_SH,
    run_on_a_new_skill,
)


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

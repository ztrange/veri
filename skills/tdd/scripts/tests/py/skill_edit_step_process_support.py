"""The stub claude scripts, the requirement lists and the entry point the skill-edit-step.sh process cases share."""
import os
import subprocess

from conftest import INTERPRETER_VENV, SCRIPTS
from repo_builder import git, new_repo

STEP = SCRIPTS / "skill-edit-step.sh"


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


STUB_AUTHOR_EDITS_PROSE = STUB_AUTHOR_TOUCHES_GRADED.replace(
    'echo tampered > "$VERI_TEST_REPO/GRADED"', 'echo "The widget is crimson." >> "$VERI_TEST_REPO/unit.md"')


ROWS = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n| A2 | The widget never hums. | quiet |\n"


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

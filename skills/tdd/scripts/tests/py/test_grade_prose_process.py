"""Cases for grade-prose.sh that start a real process: a stub claude written in the case, and a real git repository."""
import os
import re
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from grade_prose_process_support import PROSE, REQUIREMENTS, SCRIPTS, STUB


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_first_grade_fail_row_that_reads_pass_in_either_regrade_is_not_printed_and_only_the_row_failing_both_times_is(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
cat > /dev/null
echo call >> "$VERI_TEST_STUB_CALLS"
n=$(wc -l < "$VERI_TEST_STUB_CALLS" | tr -d ' ')
a1="A1: PASS - ok"; v=REJECT
if [ "$n" != 2 ]; then a1="A1: FAIL - flaky-teal"; fi
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\n'"$a1"'\\nA2: FAIL - hums-quokka\\nVERDICT: REJECT\\nEND GRADES"}'
""")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"), "VERI_TEST_STUB_CALLS": str(tmp_path / "calls.txt")})

    assert [done.returncode, "A2" in done.stdout, "hums-quokka" in done.stdout, "A1" in done.stdout,
            "flaky-teal" in done.stdout] == [1, True, True, False, False], (done.returncode, done.stdout, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_when_every_first_grade_fail_row_reads_pass_in_a_regrade_the_unit_passes_with_no_failing_row_and_an_empty_failing_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
cat > /dev/null
echo call >> "$VERI_TEST_STUB_CALLS"
n=$(wc -l < "$VERI_TEST_STUB_CALLS" | tr -d ' ')
case $n in
1) body='A1: FAIL - flaky-teal\\nA2: PASS - ok\\nVERDICT: REJECT' ;;
2) body='A1: PASS - ok\\nVERDICT: PASS' ;;
*) body='A1: FAIL - flaky-teal\\nVERDICT: REJECT' ;;
esac
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\n'"$body"'\\nEND GRADES"}'
""")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"), "VERI_TEST_STUB_CALLS": str(tmp_path / "calls.txt")})

    events = tmp_path / ".tdd" / "events.jsonl"
    graded = [line for line in (events.read_text().splitlines() if events.exists() else []) if "grading" in line]
    assert [done.returncode, "A1" in done.stdout, "flaky-teal" in done.stdout, len(graded),
            '"verdict": "PASS"' in graded[0] if graded else None, '"failing": ""' in graded[0] if graded else None] == [
        0, False, False, 1, True, True], (done.returncode, done.stdout, done.stderr, graded)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_malformed_grade_word_on_every_launch_is_named_after_retries_plus_one_launches_without_a_follow_up_2215(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("A2: PASS - ok", "A2: PASSABLE - ok")
                      .replace("#!/bin/sh\n", "#!/bin/sh\necho call >> \"$VERI_TEST_STUB_CALLS\"\n", 1))
    claude.chmod(0o755)
    calls = tmp_path / "calls.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"), "VERI_TEST_STUB_CALLS": str(calls)})

    made = len(calls.read_text().splitlines()) if calls.exists() else 0
    assert (done.returncode, made, "PASSABLE" in done.stderr) == (2, 2, True), (done.returncode, made, done.stderr)


@pytest.mark.process("grade-prose.sh launching a hanging stub claude through supervise.sh")
def test_a_grader_leaf_the_supervisor_kills_makes_grade_prose_exit_2_and_name_the_defect_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("#!/bin/sh\nexec sleep 30\n")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=25,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_HEARTBEAT": "1", "VERI_TIMEOUT": "2",
                               "VERI_STUCK_RETRIES": "0"})

    assert (done.returncode, "no verdict obtained" in done.stderr) == (2, True), (done.returncode, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude that answers with a usage-limit reply through supervise.sh")
def test_a_usage_limit_reply_from_the_grader_leaf_makes_grade_prose_exit_2_say_no_verdict_was_obtained_and_append_no_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("#!/bin/sh\ncat > /dev/null\n"
                      "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":true,"
                      "\"result\":\"Claude usage limit reached. Your limit will reset at 5pm.\"}'\n")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=25,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_HEARTBEAT": "1", "VERI_TIMEOUT": "2",
                               "VERI_STUCK_RETRIES": "0"})

    events = tmp_path / ".tdd" / "events.jsonl"
    graded = [line for line in (events.read_text().splitlines() if events.exists() else []) if "guide/unit.md" in line]
    assert (done.returncode, "no verdict obtained" in done.stderr, graded) == (2, True, []), \
        (done.returncode, done.stderr, graded)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_graded_run_exits_0_and_prints_no_leaf_role_line_on_stderr_1887(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("#!/bin/sh\ncat > /dev/null\n"
                      "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,"
                      "\"result\":\"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES\","
                      "\"duration_ms\":10,\"duration_api_ms\":8,\"num_turns\":1,\"total_cost_usd\":0.01,"
                      "\"usage\":{\"input_tokens\":1,\"output_tokens\":2,"
                      "\"cache_read_input_tokens\":3,\"cache_creation_input_tokens\":4}}'\n")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude)})

    assert (done.returncode, "leaf-role" in done.stderr) == (0, False), (done.returncode, done.stderr)


def spy_on_grade_prose(tmp_path):
    """A `$S` whose grade-prose.sh appends its argv to calls.txt, then runs the real one; returns (S dir, the calls file)."""
    spy = tmp_path / "spy-scripts"
    spy.mkdir()
    calls = tmp_path / "calls.txt"
    wrapper = spy / "grade-prose.sh"
    wrapper.write_text('#!/bin/sh\nprintf \'%s\\n\' "$*" >> "$VERI_TEST_SPY_CALLS"\nexec "$VERI_TEST_REAL_SCRIPTS/grade-prose.sh" "$@"\n')
    wrapper.chmod(0o755)
    return spy, calls


def convert_calls(calls):
    return [c for c in (calls.read_text().splitlines() if calls.exists() else []) if c == "--convert"]


@pytest.mark.process("the SKILL.md regrade block run in a git repo with a stub claude through supervise.sh")
def test_2037_the_draft_pr_regrade_block_run_as_written_on_a_branch_that_signed_one_unit_exits_0(tmp_path):
    skill = (SCRIPTS.parents[2] / "skills" / "tdd" / "DRAFT-PR.md").read_text()
    draft = skill[skill.index("each unit the run signed whose signature is not current"):]
    block = re.search(r"```\n(.*?)```", draft, re.S).group(1).replace("<default>", "main")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def git(*argv):
        subprocess.run(["git", *argv], cwd=tmp_path, env=env, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git("checkout", "-q", "-b", "work")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "guide" / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md", 1))
    (tmp_path / "guide" / "GRADED").write_text("guide/unit.md 0 2026-01-01 id\n")
    git("add", ".")
    git("commit", "-q", "-m", "sign one unit")
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)

    spy, calls = spy_on_grade_prose(tmp_path)
    ran = subprocess.run(["bash", "-c", block], cwd=tmp_path, capture_output=True, text=True,
                         env={**env, "S": str(spy), "VERI_TEST_REAL_SCRIPTS": str(SCRIPTS), "VERI_TEST_SPY_CALLS": str(calls),
                              "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})

    record = tmp_path / "record.txt"
    graded = re.findall(r"^Unit: (\S+)$", record.read_text(), re.M) if record.exists() else []
    assert (ran.returncode, graded, convert_calls(calls)) == (0, ["guide/unit.md"], ["--convert"]), ran.stdout + ran.stderr


REJECT_THEN_PASS_STUB = """#!/bin/sh
{ printf '%s\\n' "$@"; cat; } > "$VERI_TEST_STUB_DIR/in.$$"
sed -n '/^Requirements:$/,$ p' "$VERI_TEST_STUB_DIR/in.$$" | grep -q '^A2: ' && grep '^Unit: ' "$VERI_TEST_STUB_DIR/in.$$" >> "$VERI_TEST_STUB_DIR/graded.txt"
unit=$(sed -n 's/^Unit: //p' "$VERI_TEST_STUB_DIR/in.$$")
body=""; verdict=PASS
for id in $(sed -n '/^Requirements:$/,$ s/^\\([A-Z][0-9]*\\): .*/\\1/p' "$VERI_TEST_STUB_DIR/in.$$"); do
  if [ "$unit" = "$(head -1 "$VERI_TEST_STUB_DIR/graded.txt" | sed 's/^Unit: //')" ] && [ "$id" = A1 ]; then
    body="$body\\n$id: FAIL - no"; verdict=REJECT
  else
    body="$body\\n$id: PASS - ok"
  fi
done
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES'"$body"'\\nVERDICT: '"$verdict"'\\nEND GRADES"}'
"""


@pytest.mark.process("the SKILL.md regrade block run in a git repo with a stub claude through supervise.sh")
def test_2037_the_draft_pr_regrade_block_run_as_written_on_two_signed_units_with_the_first_rejected_exits_non_zero_after_grading_both(tmp_path):
    skill = (SCRIPTS.parents[2] / "skills" / "tdd" / "DRAFT-PR.md").read_text()
    draft = skill[skill.index("each unit the run signed whose signature is not current"):]
    block = re.search(r"```\n(.*?)```", draft, re.S).group(1).replace("<default>", "main")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def git(*argv):
        subprocess.run(["git", *argv], cwd=tmp_path, env=env, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git("checkout", "-q", "-b", "work")
    for directory, name in (("alpha", "one.md"), ("beta", "two.md")):
        (tmp_path / directory).mkdir()
        unit = f"{directory}/{name}"
        (tmp_path / unit).write_text(PROSE)
        (tmp_path / directory / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("guide/unit.md", unit))
        (tmp_path / directory / "GRADED").write_text(f"{unit} 0 2026-01-01 id\n")
    git("add", ".")
    git("commit", "-q", "-m", "sign two units")
    stub_dir = tmp_path / "stub"
    stub_dir.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(REJECT_THEN_PASS_STUB)
    claude.chmod(0o755)

    spy, calls = spy_on_grade_prose(tmp_path)
    ran = subprocess.run(["bash", "-c", block], cwd=tmp_path, capture_output=True, text=True,
                         env={**env, "S": str(spy), "VERI_TEST_REAL_SCRIPTS": str(SCRIPTS), "VERI_TEST_SPY_CALLS": str(calls),
                              "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_DIR": str(stub_dir)})

    graded_file = stub_dir / "graded.txt"
    graded = re.findall(r"^Unit: (\S+)$", graded_file.read_text(), re.M) if graded_file.exists() else []
    assert (ran.returncode != 0, sorted(graded), convert_calls(calls)) == (
        True, ["alpha/one.md", "beta/two.md"], ["--convert"]), (ran.returncode, graded, ran.stdout + ran.stderr)


PER_UNIT_STUB = """#!/bin/sh
{ printf '%s\\n' "$@"; cat; } > "$VERI_TEST_STUB_DIR/in.$$"
unit=$(sed -n 's/^Unit: //p' "$VERI_TEST_STUB_DIR/in.$$")
case "$unit" in alpha/*) answer=$VERI_TEST_ANSWER_ALPHA ;; *) answer=$VERI_TEST_ANSWER_BETA ;; esac
case "$answer" in
  2) printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"no grades here"}' ;;
  1) body=""; verdict=PASS
     for id in $(sed -n '/^Requirements:$/,$ s/^\\([A-Z][0-9]*\\): .*/\\1/p' "$VERI_TEST_STUB_DIR/in.$$"); do
       if [ "$id" = A1 ]; then body="$body\\n$id: FAIL - no"; verdict=REJECT; else body="$body\\n$id: PASS - ok"; fi
     done
     printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES'"$body"'\\nVERDICT: '"$verdict"'\\nEND GRADES"}' ;;
  *) printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}' ;;
esac
"""


@pytest.mark.parametrize("answers, expected", [("2,1", 2), ("1,2", 2), ("1,0", 1), ("0,0", 0)])
@pytest.mark.process("the SKILL.md regrade block run in a git repo with a stub claude through supervise.sh")
def test_2089_the_draft_pr_regrade_block_run_as_written_exits_with_the_highest_code_any_units_grading_returned(
        tmp_path, answers, expected):
    skill = (SCRIPTS.parents[2] / "skills" / "tdd" / "DRAFT-PR.md").read_text()
    draft = skill[skill.index("each unit the run signed whose signature is not current"):]
    block = re.search(r"```\n(.*?)```", draft, re.S).group(1).replace("<default>", "main")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def git(*argv):
        subprocess.run(["git", *argv], cwd=tmp_path, env=env, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git("checkout", "-q", "-b", "work")
    for directory, name in (("alpha", "one.md"), ("beta", "two.md")):
        (tmp_path / directory).mkdir()
        unit = f"{directory}/{name}"
        (tmp_path / unit).write_text(PROSE)
        (tmp_path / directory / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("guide/unit.md", unit))
        (tmp_path / directory / "GRADED").write_text(f"{unit} 0 2026-01-01 id\n")
    git("add", ".")
    git("commit", "-q", "-m", "sign two units")
    stub_dir = tmp_path / "stub"
    stub_dir.mkdir()
    claude = tmp_path / "claude"
    claude.write_text(PER_UNIT_STUB)
    claude.chmod(0o755)
    first, second = answers.split(",")

    spy, calls = spy_on_grade_prose(tmp_path)
    ran = subprocess.run(["bash", "-c", block], cwd=tmp_path, capture_output=True, text=True,
                         env={**env, "S": str(spy), "VERI_TEST_REAL_SCRIPTS": str(SCRIPTS), "VERI_TEST_SPY_CALLS": str(calls),
                              "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_DIR": str(stub_dir),
                              "VERI_TEST_ANSWER_ALPHA": first, "VERI_TEST_ANSWER_BETA": second})

    assert (ran.returncode, convert_calls(calls)) == (expected, ["--convert"]), (
        answers, ran.returncode, ran.stdout + ran.stderr)


@pytest.mark.parametrize("regrade", [
    "exit 1",
    """printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"I could not grade these rows."}'""",
], ids=["leaf-exits-non-zero", "reply-has-no-grades-block"])
@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_2338_a_regrade_that_returns_no_verdict_makes_grade_prose_exit_2_with_no_stdout_and_no_event(tmp_path, regrade):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
cat > /dev/null
echo call >> "$VERI_TEST_STUB_CALLS"
n=$(wc -l < "$VERI_TEST_STUB_CALLS" | tr -d ' ')
if [ "$n" != 1 ]; then
""" + regrade + """
  exit 0
fi
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nA2: FAIL - hums-quokka\\nVERDICT: REJECT\\nEND GRADES"}'
""")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=25,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"),
                               "VERI_TEST_STUB_CALLS": str(tmp_path / "calls.txt"), "VERI_STUCK_RETRIES": "0"})

    events = tmp_path / ".tdd" / "events.jsonl"
    graded = [line for line in (events.read_text().splitlines() if events.exists() else []) if "grading" in line]
    assert (done.returncode, "no verdict obtained" in done.stderr, done.stdout, graded) == (2, True, "", []), \
        (done.returncode, done.stdout, done.stderr, graded)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_2338_a_regrade_block_that_leaves_out_an_asked_fail_row_makes_grade_prose_exit_2_with_no_stdout_and_no_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
cat > /dev/null
echo call >> "$VERI_TEST_STUB_CALLS"
n=$(wc -l < "$VERI_TEST_STUB_CALLS" | tr -d ' ')
if [ "$n" != 1 ]; then
  printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}'
  exit 0
fi
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nA2: FAIL - hums-quokka\\nVERDICT: REJECT\\nEND GRADES"}'
""")
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=25,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"),
                               "VERI_TEST_STUB_CALLS": str(tmp_path / "calls.txt"), "VERI_STUCK_RETRIES": "0"})

    events = tmp_path / ".tdd" / "events.jsonl"
    graded = [line for line in (events.read_text().splitlines() if events.exists() else []) if "grading" in line]
    assert (done.returncode, "no verdict obtained" in done.stderr, done.stdout, graded) == (2, True, "", []), \
        (done.returncode, done.stdout, done.stderr, graded)


@pytest.mark.process("grade-prose.sh --signed reading a real git repository's GRADED files at HEAD and its merge base")
def test_4429_signed_prints_each_unit_the_branch_signed_decoded_beside_its_requirements_and_exits_2_on_an_unreadable_base(
        tmp_path):
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def git(*argv):
        return subprocess.run(["git", *argv], cwd=tmp_path, env=env, check=True, capture_output=True, text=True).stdout

    kept = "skills/tdd/SKILL.md#Kept%20heading " + "e" * 64 + " 2026-11-19 id prefix\n"
    (tmp_path / "skills" / "tdd").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "GRADED").write_text(kept)
    git("init", "-q", "-b", "main")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "skills" / "tdd" / "GRADED").write_text(
        kept + "skills/tdd/SKILL.md#Two%20words " + "a" * 64 + " 2026-11-19 id prefix\n" + kept)
    (tmp_path / "GRADED").write_text("README.md %s 2026-11-19 id prefix\n" % ("c" * 64))
    git("add", ".")
    git("commit", "-q", "-m", "branch")

    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--signed", base], cwd=tmp_path, env=env,
                            capture_output=True, text=True, stdin=subprocess.DEVNULL)
    bad = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--signed", "0" * 40], cwd=tmp_path, env=env,
                         capture_output=True, text=True, stdin=subprocess.DEVNULL)

    assert (signed.returncode, signed.stdout) == (
        0, "REQUIREMENTS.md\tREADME.md\nskills/tdd/REQUIREMENTS.md\tskills/tdd/SKILL.md#Two words\n"), signed.stderr
    assert (bad.returncode, bad.stdout, "0" * 40 in bad.stderr) == (2, "", True), bad.stderr

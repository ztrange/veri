"""Cases for grade-prose.sh that start a real process: the launcher and a stub claude."""
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from conftest import INTERPRETER_VENV

SCRIPTS = Path(__file__).resolve().parents[2]
STUB = """#!/bin/sh
{ printf '%s\\n' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}'
"""
REQUIREMENTS = """## guide/unit.md

| ID | Requirement | Why |
|---|---|---|
| A1 | The widget is blue. | because |
| A2 | The widget never hums. | because |
"""
PROSE = "The widget is painted a deep blue.\nIt stays silent.\n"


def rows_stub(fails):
    """A grader that answers exactly the rows its prompt asks about: FAIL with its reason for each id in fails, PASS for the rest."""
    arms = "".join('    %s) body="$body\\n$id: FAIL - %s"; verdict=REJECT ;;\n' % (i, r) for i, r in fails.items())
    return """#!/bin/sh
{ printf '%s\\n' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"
body=""; verdict=PASS
for id in $(sed -n '/^Requirements:$/,$ s/^\\([A-Z][0-9]*\\): .*/\\1/p' "$VERI_TEST_STUB_RECORD"); do
  case "$id" in
""" + arms + """    *) body="$body\\n$id: PASS - ok" ;;
  esac
done
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES'"$body"'\\nVERDICT: '"$verdict"'\\nEND GRADES"}'
"""


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_whole_file_unit_sends_the_stub_claude_the_unit_text_and_every_requirement_id_and_text(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert [PROSE in received, "A1" in received, "The widget is blue." in received,
            "A2" in received, "The widget never hums." in received] == [True] * 5, received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_prompt_sent_to_the_stub_claude_contains_no_text_from_any_why_cell(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("| because |", "| zebra-rationale-%s |", 1)
                                              .replace("| because |", "| quokka-rationale |") % "one")
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["The widget never hums." in received, "zebra-rationale" in received, "quokka-rationale" in received] \
        == [True, False, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh, in a git repo with history")
def test_a_unit_graded_in_a_repo_with_history_gets_a_prompt_carrying_no_diff_and_no_commit_message(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text("The widget was painted green-old-wording.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    for argv in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "quokka-commit-message"]):
        subprocess.run(["git", *argv], cwd=tmp_path, env=env, check=True, capture_output=True)
    (tmp_path / "guide" / "unit.md").write_text(PROSE)

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={**env, "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert [PROSE in received, "quokka-commit-message" in received, "green-old-wording" in received,
            "diff --git" in received] == [True, False, False, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_section_unit_sends_only_that_sections_text_from_its_heading_to_the_next_heading_of_the_same_level(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(
        "# Title\nintro-line-zebra\n## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n"
        "## Sound\nsound-line-quokka\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md#Colour"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md#Colour"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n" in received,
            "intro-line-zebra" in received, "sound-line-quokka" in received] == [True, False, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_section_units_text_ends_at_the_next_heading_of_higher_level_as_well_as_the_same_level(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(
        "# Title\n## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n"
        "# Appendix\nappendix-line-zebra\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md#Colour"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md#Colour"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n" in received,
            "appendix-line-zebra" in received] == [True, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_line_starting_with_hash_inside_a_fenced_code_block_never_starts_or_ends_a_section(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(
        "## Colour\nThe widget is painted a deep blue.\n```sh\n# comment-line-zebra\npaint --blue\n```\n"
        "It stays silent.\n## Sound\nsound-line-quokka\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md#Colour"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md#Colour"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["# comment-line-zebra\npaint --blue\n```\nIt stays silent.\n" in received,
            "sound-line-quokka" in received] == [True, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_grader_leaf_is_launched_under_a_leaf_role_distinct_from_every_develop_revise_and_verify_role(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    launches = [json.loads(line) for line in events.read_text().splitlines() if '"event": "launch"' in line] \
        if events.exists() else []
    assert [launch["actor"] for launch in launches] == ["grader"], launches


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_stub_claude_receives_model_from_grader_conf_and_veri_model_and_verifier_model_do_not_change_it(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"
    conf = SCRIPTS.parents[0] / "grader.conf"
    lines = [line.strip() for line in conf.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")] \
        if conf.exists() else []
    committed = lines[0].split("=", 1)[-1].strip().strip("'\"") if lines else ""

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record),
                                             "VERI_MODEL": "env-model-zebra", "VERI_MODEL_VERIFIER": "env-model-quokka"})

    args = (record.read_text() if record.exists() else "").splitlines()
    given = args[args.index("--model") + 1] if "--model" in args else None
    assert committed and given == committed, (given, committed)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_command_the_stub_claude_receives_carries_the_same_tool_limits_a_verify_leafs_does(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    args = (record.read_text() if record.exists() else "").splitlines()
    settings = json.loads(args[args.index("--settings") + 1]) if "--settings" in args else None
    assert ["--disable-slash-commands" in args, "--strict-mcp-config" in args,
            args[args.index("--mcp-config") + 1] if "--mcp-config" in args else None,
            settings and settings["autoMemoryEnabled"]] == [True, True, '{"mcpServers": {}}', False], args


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reply_whose_final_grades_block_has_every_id_line_pass_and_verdict_pass_makes_grade_prose_exit_0(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    assert done.returncode == 0, (done.returncode, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reply_whose_final_grades_block_has_a_fail_line_and_verdict_reject_makes_grade_prose_exit_1_and_print_the_failing_id_with_its_reason(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(rows_stub({"A2": "the widget hums quokka-loudly"}))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    assert [done.returncode, "A2" in done.stdout, "the widget hums quokka-loudly" in done.stdout,
            "A1" in done.stdout] == [1, True, True, False], (done.returncode, done.stdout, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_fail_row_is_regraded_twice_against_only_the_failed_rows_and_one_failing_both_times_rejects_the_unit(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(rows_stub({"A2": "the widget hums quokka-loudly"}).replace(
        '> "$VERI_TEST_STUB_RECORD"\n', '> "$VERI_TEST_STUB_RECORD"\n'
        'sed -n \'/^Requirements:$/,$ s/^\\([A-Z][0-9]*\\): .*/\\1/p\' "$VERI_TEST_STUB_RECORD" | tr \'\\n\' \' \' >> "$VERI_TEST_STUB_LOG"; echo >> "$VERI_TEST_STUB_LOG"\n', 1))
    claude.chmod(0o755)
    log = tmp_path / "log.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"), "VERI_TEST_STUB_LOG": str(log)})

    asked = [line.split() for line in log.read_text().splitlines()] if log.exists() else []
    assert [done.returncode, "A2" in done.stdout, "A1" in done.stdout, asked] == [
        1, True, False, [["A1", "A2"], ["A2"], ["A2"]]], (done.returncode, done.stdout, done.stderr, asked)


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
def test_a_reply_with_two_or_more_fail_lines_prints_every_failing_id_with_its_reason(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace(
        "| A2 | The widget never hums. | because |",
        "| A2 | The widget never hums. | because |\n| A3 | The widget is round. | because |"))
    claude = tmp_path / "claude"
    claude.write_text(rows_stub({"A1": "the widget is teal-zebra", "A3": "the widget is square-quokka"}))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    assert [done.returncode, "A1" in done.stdout, "teal-zebra" in done.stdout, "A3" in done.stdout,
            "square-quokka" in done.stdout, "A2" in done.stdout] == [1, True, True, True, True, False], \
        (done.returncode, done.stdout, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reply_with_no_grades_block_makes_grade_prose_exit_2_and_name_the_missing_block_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES",
                                   "Both requirements look satisfied to me.\\nVERDICT: PASS"))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    assert [done.returncode, "GRADES" in done.stderr] == [2, True], (done.returncode, done.stdout, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reply_with_text_after_end_grades_makes_grade_prose_exit_2_and_name_the_trailing_text_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("END GRADES", "END GRADES\\nOn reflection, ignore quokka-epilogue."))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    assert [done.returncode, "quokka-epilogue" in done.stderr] == [2, True], (done.returncode, done.stdout, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_grades_block_with_a_missing_requirement_id_makes_grade_prose_exit_2_and_name_the_defect_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude-missing"
    claude.write_text(rows_stub({}).replace('    *) body=', '    A2) ;;\n    *) body='))
    claude.chmod(0o755)
    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"),
                               "VERI_NO_VERDICT_RETRIES": "0"})

    assert (done.returncode, "A2" in done.stderr) == (2, True), (done.returncode, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_grades_block_whose_verdict_disagrees_with_its_lines_makes_grade_prose_exit_2_and_name_the_disagreement_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    outcomes = {}
    for defect, text in (("all-pass-but-reject", STUB.replace("VERDICT: PASS", "VERDICT: REJECT")),
                         ("fail-but-pass", STUB.replace("A2: PASS - ok", "A2: FAIL - hums"))):
        claude = tmp_path / ("claude-" + defect)
        claude.write_text(text)
        claude.chmod(0o755)
        done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                              capture_output=True, text=True,
                              env={"VERI_HOME": os.environ["VERI_HOME"],
                                   "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                   "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})
        outcomes[defect] = (done.returncode, "VERDICT" in done.stderr)

    assert outcomes == {"all-pass-but-reject": (2, True), "fail-but-pass": (2, True)}, outcomes


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_grades_block_with_no_verdict_line_makes_grade_prose_exit_2_and_name_the_missing_verdict_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("\\nVERDICT: PASS", ""))
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})

    assert (done.returncode, "VERDICT" in done.stderr) == (2, True), (done.returncode, done.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_grades_line_whose_grade_word_is_other_than_exactly_pass_or_fail_makes_grade_prose_exit_2_and_name_the_defect_on_stderr(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("A2: PASS - ok", "A2: PASSABLE - ok"))
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})

    assert (done.returncode, "PASSABLE" in done.stderr) == (2, True), (done.returncode, done.stderr)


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


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reply_holding_two_grades_blocks_is_graded_on_the_final_one_only(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    final = "BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"
    first = "BEGIN GRADES\\nA1: FAIL - quokka-first-thought\\nA2: PASS - ok\\nVERDICT: REJECT\\nEND GRADES"
    claude.write_text(STUB.replace(final, first + "\\nOn reflection I was wrong.\\n" + final))
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})

    assert (done.returncode, "quokka-first-thought" in done.stdout) == (0, False), \
        (done.returncode, done.stdout, done.stderr)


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


@pytest.mark.process("grade-prose.sh launching a claude that cannot start through supervise.sh")
def test_a_grader_leaf_that_fails_to_launch_makes_grade_prose_exit_2_say_no_verdict_was_obtained_and_append_no_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=25,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(tmp_path / "no-such-claude"), "VERI_HEARTBEAT": "1",
                               "VERI_TIMEOUT": "2", "VERI_STUCK_RETRIES": "0"})

    events = tmp_path / ".tdd" / "events.jsonl"
    graded = [line for line in (events.read_text().splitlines() if events.exists() else []) if "guide/unit.md" in line]
    assert (done.returncode, "no verdict obtained" in done.stderr, graded) == (2, True, []), \
        (done.returncode, done.stderr, graded)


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
def test_every_grading_appends_one_event_to_events_jsonl_carrying_the_unit_the_verdict_and_the_failing_ids(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(rows_stub({"A2": "the widget hums"}))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    graded = [line for line in lines if "guide/unit.md" in line and "REJECT" in line and "A2" in line and "A1" not in line]
    assert len(graded) == 1, lines


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_every_grading_event_records_that_gradings_cost_in_dollars_read_from_the_grader_leafs_own_result(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace('"is_error":false,', '"is_error":false,"total_cost_usd":0.04271,'))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    graded = [line for line in lines if "guide/unit.md" in line and "0.04271" in line]
    assert len(graded) == 1, lines


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_a_grader_leaf_that_prints_an_all_pass_block_and_then_exits_1_makes_grade_prose_exit_2_with_no_stdout_and_no_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB + "exit 1\n")
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    graded = [line for line in lines if "guide/unit.md" in line and '"verdict": "PASS"' in line]
    assert (done.returncode, done.stdout, graded) == (2, "", []), (done.stderr, lines)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_a_grader_leaf_whose_reply_carries_a_429_error_alongside_an_all_pass_block_makes_grade_prose_exit_2_with_no_stdout_and_no_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace(
        "printf '%s\\n' '{\"type\":\"result\"",
        "printf '%s\\n' '{\"type\":\"assistant\",\"error\":\"rate_limit\",\"message\":{\"content\":"
        "[{\"type\":\"text\",\"text\":\"API Error: 429 rate_limit_error\"}]}}'\n"
        "printf '%s\\n' '{\"type\":\"result\"", 1) + "exit 1\n")
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    graded = [line for line in lines if "guide/unit.md" in line and '"verdict": "PASS"' in line]
    log = (tmp_path / ".tdd" / "grade-prose.log").read_text()
    assert ("API Error: 429" in log, "A2: PASS" in log) == (True, True), log
    assert (done.returncode, done.stdout, graded) == (2, "", []), (done.stderr, lines)


@pytest.mark.process("grade-prose.sh launching a real supervise.sh that refuses")
def test_1874_a_launch_supervise_refuses_with_a_stale_all_pass_log_on_disk_makes_grade_prose_exit_2_with_no_stdout_and_no_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record), "VERI_HEARTBEAT": "abc"})

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    graded = [line for line in lines if "guide/unit.md" in line and '"verdict": "PASS"' in line]
    assert (done.returncode, done.stdout, graded) == (2, "", []), (done.stderr, lines)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_a_reply_in_the_poc_shape_with_the_verdict_line_inside_the_grades_block_exits_0_when_all_pass_and_1_printing_the_failing_line_on_a_fail(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    inside = STUB.replace("\\nEND GRADES\\nVERDICT: PASS", "\\nVERDICT: PASS\\nEND GRADES")
    shapes = {"all-pass": inside,
              "one-fail": rows_stub({"A2": "the widget hums quokka-loudly"})}
    outcomes = {}
    for name, stub in shapes.items():
        claude = tmp_path / ("claude-" + name)
        claude.write_text(stub)
        claude.chmod(0o755)
        done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                              capture_output=True, text=True,
                              env={"VERI_HOME": os.environ["VERI_HOME"],
                                   "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                   "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})
        outcomes[name] = (done.returncode, "the widget hums quokka-loudly" in done.stdout)

    assert outcomes == {"all-pass": (0, False), "one-fail": (1, True)}, outcomes


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_a_reply_with_verdict_lines_after_end_grades_makes_grade_prose_exit_2_and_append_no_grading_event(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("END GRADES", "END GRADES\\nVERDICT: REJECT\\nVERDICT: PASS"))
    claude.chmod(0o755)

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")})

    events = tmp_path / ".tdd" / "events.jsonl"
    graded = [line for line in (events.read_text().splitlines() if events.exists() else []) if '"grading"' in line]
    assert (done.returncode, graded) == (2, []), (done.returncode, done.stdout, done.stderr, graded)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_the_grader_leaf_is_launched_with_no_tools_the_stub_claude_receives_tools_with_an_empty_value(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    argv = (record.read_text() if record.exists() else "").split("\n")
    following = argv[argv.index("--tools") + 1] if "--tools" in argv else None
    assert following == "", ("--tools" in argv, following, argv[:30])


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_the_stub_claude_receives_grader_conf_model_when_veri_model_grader_is_set_in_the_environment(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"
    conf = SCRIPTS.parents[0] / "grader.conf"
    lines = [line.strip() for line in conf.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")] \
        if conf.exists() else []
    committed = lines[0].split("=", 1)[-1].strip().strip("'\"") if lines else ""

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record),
                                             "VERI_MODEL_GRADER": "env-model-narwhal"})

    args = (record.read_text() if record.exists() else "").splitlines()
    given = args[args.index("--model") + 1] if "--model" in args else None
    assert committed and given == committed, (given, committed)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_full_pass_writes_one_graded_line_carrying_the_unit_its_signature_the_date_and_the_grading_events_id(tmp_path, monkeypatch):
    from veri import grade_prose

    (tmp_path / "skills" / "guide").mkdir(parents=True)
    (tmp_path / "skills" / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/unit.md"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "skills/guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    gradings = [json.loads(line) for line in (events.read_text().splitlines() if events.exists() else [])
                if '"grading"' in line]
    graded = tmp_path / "skills" / "guide" / "GRADED"
    lines = graded.read_text().splitlines() if graded.exists() else []
    fields = lines[0].split() if len(lines) == 1 else []
    has_fields = len(fields) >= 4
    monkeypatch.chdir(tmp_path)
    expected = grade_prose.signature("REQUIREMENTS.md", "skills/guide/unit.md")
    assert [len(gradings), has_fields and fields[0], has_fields and fields[1] == expected,
            has_fields and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields[2])),
            has_fields and fields[3] == gradings[0].get("id", "") != ""] \
        == [1, "skills/guide/unit.md", True, True, True], lines


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_pass_replaces_any_earlier_graded_line_for_the_same_unit_and_leaves_other_units_lines_as_they_were(tmp_path):
    (tmp_path / "skills" / "guide").mkdir(parents=True)
    (tmp_path / "skills" / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/unit.md"))
    other = "skills/guide/other.md " + "b" * 64 + " 2026-01-02 deadbeef"
    old = "skills/guide/unit.md " + "a" * 64 + " 2026-01-01 cafef00d"
    graded = tmp_path / "skills" / "guide" / "GRADED"
    graded.write_text(other + "\n" + old + "\n")
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "skills/guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    lines = graded.read_text().splitlines()
    mine = [line for line in lines if line.startswith("skills/guide/unit.md ")]
    assert [lines.count(other), len(mine), old in lines, len(lines)] == [1, 1, False, 2], lines


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reject_and_an_exit_2_leave_graded_byte_identical(tmp_path):
    (tmp_path / "skills" / "guide").mkdir(parents=True)
    (tmp_path / "skills" / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/unit.md"))
    graded = tmp_path / "skills" / "guide" / "GRADED"
    before = "skills/guide/other.md " + "b" * 64 + " 2026-01-02 deadbeef\nskills/guide/unit.md " + "a" * 64 + " 2026-01-01 cafef00d\n"
    graded.write_text(before)
    record = tmp_path / "record.txt"
    replies = {"reject": rows_stub({"A2": "hums"}),
               "no verdict": STUB.replace("BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES", "looks fine")}
    seen = {}
    for name, body in replies.items():
        claude = tmp_path / "claude"
        claude.write_text(body)
        claude.chmod(0o755)
        done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "skills/guide/unit.md"], cwd=tmp_path,
                              capture_output=True, text=True,
                              env={"VERI_HOME": os.environ["VERI_HOME"],
                                   "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                   "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})
        seen[name] = (done.returncode, graded.read_text() == before)

    assert seen == {"reject": (1, True), "no verdict": (2, True)}, seen


@pytest.mark.process("grade-prose.sh --owed launching a stub claude through supervise.sh")
def test_grade_prose_owed_grades_exactly_the_non_orphan_units_prose_owed_prints_and_no_others(tmp_path):
    skill = tmp_path / "skills" / "guide"
    skill.mkdir(parents=True)
    for name in ("one", "two"):
        (skill / (name + ".md")).write_text(PROSE)
    (skill / "GRADED").write_text("skills/guide/gone.md %s 2026-01-01 abc\n" % ("0" * 64))
    (tmp_path / "REQUIREMENTS.md").write_text(
        REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/one.md") + "\n"
        + REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/two.md"))
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace('{ printf \'%s\\n\' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"',
                                   '{ printf \'%s\\n\' "$@"; cat; } >> "$VERI_TEST_STUB_RECORD"'))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--owed"], cwd=tmp_path, capture_output=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert re.findall(r"^Unit: (\S+)$", received, re.M) == ["skills/guide/one.md", "skills/guide/two.md"], received


@pytest.mark.process("grade-prose.sh --owed launching a stub claude through supervise.sh")
def test_grade_prose_owed_grades_the_owed_unit_and_neither_the_unit_whose_signature_is_current_nor_the_orphan_1725(
        tmp_path, monkeypatch):
    from veri import grade_prose

    skill = tmp_path / "skills" / "guide"
    skill.mkdir(parents=True)
    for name in ("owed", "current"):
        (skill / (name + ".md")).write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(
        REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/owed.md") + "\n"
        + REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/current.md"))
    monkeypatch.chdir(tmp_path)
    current = grade_prose.signature("REQUIREMENTS.md", "skills/guide/current.md")
    (skill / "GRADED").write_text("skills/guide/current.md %s 2026-01-01 g1\nskills/guide/gone.md %s 2026-01-01 g2\n"
                                  % (current, current))
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace('{ printf \'%s\\n\' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"',
                                   '{ printf \'%s\\n\' "$@"; cat; } >> "$VERI_TEST_STUB_RECORD"'))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    ran = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--owed"], cwd=tmp_path, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                              "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert (ran.returncode, re.findall(r"^Unit: (\S+)$", received, re.M)) == (0, ["skills/guide/owed.md"]), ran.stderr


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


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_2338_a_grade_with_no_fail_row_launches_the_grader_exactly_once_and_exits_0(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace("\n", "\nprintf x >> \"$VERI_TEST_STUB_LAUNCHES\"\n", 1))
    claude.chmod(0o755)
    launches = tmp_path / "launches.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt"),
                               "VERI_TEST_STUB_LAUNCHES": str(launches)})

    assert (done.returncode, len(launches.read_text()) if launches.exists() else 0) == (0, 1), done.stdout + done.stderr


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


@pytest.mark.process("grade-prose.sh launching a stub claude, then the tree's own prose-owed.sh")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_a_unit_graded_on_a_tree_carrying_its_own_signature_formula_is_still_owed_nothing_by_that_trees_prose_owed(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    # prompts/ stays out: copied without its REQUIREMENTS.md, each prompt file would print `(no rows)` (#4384).
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md", "prompts"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}

    graded = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    assert (graded.returncode, owed.returncode, owed.stdout.split()) == (0, 0, []), \
        (graded.returncode, graded.stderr, owed.returncode, owed.stdout, owed.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude against a tree whose own signature raises")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_a_passing_grade_whose_tree_formula_cannot_be_obtained_writes_no_line_and_names_the_disagreement(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    raise RuntimeError(\"tree-formula-broken\")"))
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}

    graded = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)

    named = ("signature-formula-disagreement" in graded.stderr, "guide/unit.md" in graded.stderr,
             re.search(r"\b[0-9a-f]{64}\b", graded.stderr) is not None)
    assert (graded.returncode, graded.stdout, named, (tmp_path / "guide" / "GRADED").exists()) == (2, "", (True, True, True), False), \
        (graded.returncode, graded.stdout, graded.stderr)


@pytest.mark.process("grade-prose.sh --convert against a tree whose own signature raises")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_on_a_tree_whose_signature_raises_exits_2_naming_the_disagreement_and_the_unit_and_leaves_graded_byte_identical(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    raise RuntimeError(\"tree-formula-broken\")"))
    before = (tmp_path / "guide" / "GRADED").read_bytes()

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)

    named = ("signature-formula-disagreement" in converted.stderr, "guide/unit.md" in converted.stderr)
    assert (converted.returncode, named, (tmp_path / "guide" / "GRADED").read_bytes()) == (2, (True, True), before), \
        (converted.returncode, converted.stdout, converted.stderr)


@pytest.mark.process("grade-prose.sh --convert against a tree whose own signature formula differs")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_resigns_the_listed_unit_under_the_trees_formula_and_leaves_a_same_signed_unlisted_units_line_byte_identical(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "guide" / "other.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    graded_file = tmp_path / "guide" / "GRADED"
    listed_line = graded_file.read_text().splitlines()[0]
    unlisted_line = listed_line.replace("guide/unit.md", "guide/other.md", 1)
    graded_file.write_text(listed_line + "\n" + unlisted_line + "\n")
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    lines = graded_file.read_text().splitlines()
    assert (converted.returncode, "guide/unit.md" in owed.stdout.split(), lines[1:], lines[0] != listed_line) == (0, False, [unlisted_line], True), \
        (converted.returncode, converted.stderr, owed.stdout, lines)


@pytest.mark.process("grade-prose.sh --convert against a tree whose own grade_prose.py differs only by a comment")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_4336_convert_leaves_the_graded_file_of_a_unit_both_formulas_sign_alike_untouched_bytes_and_mtime(tmp_path):
    import os
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    module = tree_scripts / "veri" / "grade_prose.py"
    module.write_text(module.read_text() + "\n# the same formula, in a file whose content differs\n")
    graded_file = tmp_path / "guide" / "GRADED"
    os.utime(graded_file, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))
    before = (graded_file.read_bytes(), graded_file.stat().st_mtime_ns)

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)

    after = (graded_file.read_bytes(), graded_file.stat().st_mtime_ns)
    assert (converted.returncode, after == before) == (0, True), (converted.returncode, converted.stderr, before, after)


@pytest.mark.process("grade-prose.sh --convert against a listed unit whose GRADED line is stale under both formulas")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_leaves_a_listed_units_stale_graded_line_byte_identical_and_the_unit_owed(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    graded_file = tmp_path / "guide" / "GRADED"
    fields = graded_file.read_text().splitlines()[0].split(" ")
    fields[1] = "0" * len(fields[1])
    graded_file.write_text(" ".join(fields) + "\n")
    before = graded_file.read_bytes()
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    assert (converted.returncode, graded_file.read_bytes(), "guide/unit.md" in owed.stdout.split()) == (0, before, True), \
        (converted.returncode, converted.stderr, owed.stdout, graded_file.read_text())


@pytest.mark.process("grade-prose.sh --convert in a tree with no root REQUIREMENTS.md")
def test_2483_convert_in_a_tree_with_no_root_requirements_md_exits_0_with_nothing_on_stderr(tmp_path):
    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25,
                               env={"VERI_HOME": os.environ["VERI_HOME"],
                                    "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path),
                                    "VERI_VENV": INTERPRETER_VENV})

    assert (converted.returncode, converted.stderr) == (0, ""), (converted.returncode, converted.stderr)


@pytest.mark.process("grade-prose.sh --convert against a tree listing units only in a per-directory REQUIREMENTS.md")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_resigns_a_unit_listed_only_in_a_per_directory_requirements_md_with_no_root_list(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "guide" / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "guide/REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    graded_file = tmp_path / "guide" / "GRADED"
    before = graded_file.read_text()
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    assert (converted.returncode, graded_file.read_text() != before, "guide/unit.md" in owed.stdout.split()) == (0, True, False), \
        (converted.returncode, converted.stderr, owed.stdout, graded_file.read_text())


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_pass_on_a_root_unit_listed_in_the_root_requirements_writes_its_signature_into_the_root_graded(tmp_path, monkeypatch):
    from veri import grade_prose

    (tmp_path / "CLAUDE.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## CLAUDE.md"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "./REQUIREMENTS.md", "CLAUDE.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    graded = tmp_path / "GRADED"
    lines = graded.read_text().splitlines() if graded.exists() else []
    fields = lines[0].split() if len(lines) == 1 else []
    monkeypatch.chdir(tmp_path)
    expected = grade_prose.signature("./REQUIREMENTS.md", "CLAUDE.md")
    assert [done.returncode, len(fields) >= 4 and fields[0], len(fields) >= 4 and fields[1] == expected] \
        == [0, "CLAUDE.md", True], (done.stderr, lines)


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

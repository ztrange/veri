"""Cases for grade-prose.sh that start a real process: how the grader's reply is read into a verdict."""
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from grade_prose_process_support import PROSE, REQUIREMENTS, SCRIPTS, STUB, rows_stub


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

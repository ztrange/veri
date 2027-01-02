"""Cases for grade-prose.sh that start a real process: a grader leaf that fails, and the event a grading appends."""
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from grade_prose_process_support import PROSE, REQUIREMENTS, SCRIPTS, STUB, rows_stub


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

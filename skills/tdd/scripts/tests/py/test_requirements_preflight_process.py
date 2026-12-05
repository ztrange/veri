"""Process cases for veri/requirements_preflight.py, the module requirements-preflight.sh is a shim over."""
import json
import os
import shlex
import subprocess

import pytest

from conftest import INTERPRETER_VENV, SCRIPTS
from stub_script import write_stub


@pytest.mark.process("requirements-preflight.sh run as a script, running a body's measured command for real")
def test_4852_a_measured_line_whose_command_prints_another_value_exits_2_naming_the_line_and_both_values(tmp_path):
    line = "Measured: `printf 46` prints `44`"
    (tmp_path / "issue.md").write_text("## Problem\n\n" + line + "\n")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path)

    assert ran.returncode == 2, (ran.returncode, ran.stdout, ran.stderr)
    assert line in ran.stderr, ran.stderr
    beyond_the_line = ran.stderr.replace(line, "")
    assert "44" in beyond_the_line and "46" in beyond_the_line, ran.stderr


@pytest.mark.process("requirements-preflight.sh run as a script, running a body's measured command for real")
def test_4852_a_measured_line_whose_command_prints_the_value_and_a_trailing_newline_exits_0(tmp_path):
    line = r"Measured: `printf '44\n'` prints `44`"
    (tmp_path / "issue.md").write_text("## Problem\n\n" + line + "\n")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path)

    assert ran.returncode == 0, (ran.returncode, ran.stdout, ran.stderr)


def grader_stub(tmp_path, reply, status=0):
    """A stub claude that answers reply as its result record and exits status, recording its argv and prompt in
    record.txt."""
    claude = write_stub(tmp_path / "claude", "{ printf '%s\\n' \"$@\"; cat; } > \"$VERI_TEST_STUB_RECORD\"\n"
                      "printf '%s\\n' " + shlex.quote(json.dumps(
                          {"type": "result", "subtype": "success", "is_error": False, "result": reply}))
                          + "\nexit %d\n" % status)
    return {"VERI_HOME": os.environ["VERI_HOME"],
            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
            "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}


HELD = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F7 | The widget is blue. | because |\n"
ADDING_F9 = "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| F9 | The widget is red. | colour |\n"


@pytest.mark.process("requirements-preflight.sh launching a stub claude grader through supervise.sh")
def test_4852_a_grader_naming_a_new_row_contradicting_a_held_row_exits_2_naming_the_new_row_and_the_held_id(tmp_path):
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(HELD)
    (tmp_path / "issue.md").write_text(ADDING_F9)
    env = grader_stub(tmp_path, "F9 makes the widget red where F7 holds it blue.\nCONTRADICTION: F9 F7")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path, env=env)

    assert (ran.returncode, "F9" in ran.stderr, "F7" in ran.stderr) == (2, True, True), (ran.returncode, ran.stdout, ran.stderr)


@pytest.mark.process("requirements-preflight.sh launching a stub claude grader through supervise.sh")
def test_4852_a_grader_answering_no_contradiction_exits_0(tmp_path):
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(HELD)
    (tmp_path / "issue.md").write_text(ADDING_F9)
    env = grader_stub(tmp_path, "F9 and F7 can both hold.\nCONTRADICTION: none")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path, env=env)

    assert (ran.returncode, (tmp_path / "record.txt").exists()) == (0, True), (ran.returncode, ran.stdout, ran.stderr)


@pytest.mark.process("requirements-preflight.sh launching a stub claude grader through supervise.sh")
def test_4852_a_grader_whose_leaf_exits_non_zero_exits_2_saying_the_grader_gave_no_answer(tmp_path):
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(HELD)
    (tmp_path / "issue.md").write_text(ADDING_F9)
    env = grader_stub(tmp_path, "CONTRADICTION: none", status=1)

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path, env=env)

    assert (ran.returncode, "grader gave no answer" in ran.stderr) == (2, True), (ran.returncode, ran.stdout, ran.stderr)


@pytest.mark.process("requirements-preflight.sh launching a stub claude grader through supervise.sh")
def test_4852_a_grader_reply_with_no_contradiction_line_exits_2_saying_the_grader_gave_no_answer(tmp_path):
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(HELD)
    (tmp_path / "issue.md").write_text(ADDING_F9)
    env = grader_stub(tmp_path, "F9 and F7 look compatible to me.")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path, env=env)

    assert (ran.returncode, "grader gave no answer" in ran.stderr) == (2, True), (ran.returncode, ran.stdout, ran.stderr)


@pytest.mark.process("requirements-preflight.sh launching a stub claude grader and running a measured command for real")
def test_4852_a_contradiction_and_a_measured_mismatch_exit_2_once_naming_both(tmp_path):
    line = "Measured: `printf 46` prints `44`"
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(HELD)
    (tmp_path / "issue.md").write_text("## Problem\n\n" + line + "\n\n" + ADDING_F9)
    env = grader_stub(tmp_path, "F9 makes the widget red where F7 holds it blue.\nCONTRADICTION: F9 F7")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path, env=env)

    beyond_the_line = ran.stderr.replace(line, "")
    named = ("new row F9 contradicts held row F7" in ran.stderr, line in ran.stderr,
             "44" in beyond_the_line and "46" in beyond_the_line)
    assert (ran.returncode, named) == (2, (True, True, True)), (ran.returncode, ran.stdout, ran.stderr)


@pytest.mark.process("requirements-preflight.sh launching a stub claude grader through supervise.sh")
def test_4852_the_contradiction_grader_launches_under_a_leaf_name_leaf_role_knows(tmp_path):
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(HELD)
    (tmp_path / "issue.md").write_text(ADDING_F9)
    env = grader_stub(tmp_path, "F9 and F7 can both hold.\nCONTRADICTION: none")

    ran = subprocess.run([str(SCRIPTS / "requirements-preflight.sh"), "issue.md"], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, cwd=tmp_path, env=env)

    assert (ran.returncode, "leaf-role:" in ran.stderr) == (0, False), (ran.returncode, ran.stdout, ran.stderr)

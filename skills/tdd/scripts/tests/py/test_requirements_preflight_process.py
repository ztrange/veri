"""Process cases for veri/requirements_preflight.py, the module requirements-preflight.sh is a shim over."""
import subprocess

import pytest

from conftest import SCRIPTS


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

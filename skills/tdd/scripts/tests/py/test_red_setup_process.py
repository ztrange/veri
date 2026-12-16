"""red-setup.sh's entry point: the shim runs veri/red_setup.py, a real Red report's SETUP: line is recorded through the
real event journal, and worst reads that journal back into the owed file. The module's logic is tested in-process, in
tests/py/unit/test_red_setup.py."""
import subprocess

import pytest

from conftest import SCRIPTS

SETUP = str(SCRIPTS / "red-setup.sh")
LEDGER = ("# Plan for #7 — frob\n\n"
          "- [ ] zorblat frobs a nitz ⟦criterion 1⟧\n"
          "- [ ] zorblat refuses an empty nitz ⟦criterion 2⟧\n")


def run(*argv, cwd, stdin=""):
    ran = subprocess.run([SETUP, *argv], cwd=cwd, input=stdin, capture_output=True, text=True)
    return ran.returncode, ran.stdout, ran.stderr


@pytest.mark.process("red-setup.sh run as a script with no argument")
def test_the_shim_exits_2_with_its_usage_when_given_no_argument(tmp_path):
    code, out, err = run(cwd=tmp_path)

    assert (code, out, err.startswith("usage: red-setup.sh record")) == (2, "", True)

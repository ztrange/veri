"""Cases for run-affordable.sh that start the real entry point."""
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("run-affordable.sh refusing a bad argument as a real process")
def test_run_affordable_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "run-affordable.sh"), "abc"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ran.returncode == 2
    assert ran.stdout == ""
    assert "run-affordable.sh: <steps-remaining> is not a whole number: 'abc'" in ran.stderr

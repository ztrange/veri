"""Cases for parallel-conductors.sh that start the real entry point."""
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("parallel-conductors.sh refusing an unknown flag as a real process")
def test_parallel_conductors_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "parallel-conductors.sh"), "--bogus"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ran.returncode == 2
    assert ran.stdout == ""
    assert "usage: parallel-conductors.sh [--continue-on-bail]" in ran.stderr

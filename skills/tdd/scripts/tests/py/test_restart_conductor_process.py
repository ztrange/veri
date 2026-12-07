"""Cases for restart-conductor.sh that start the real entry point."""
import os
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("restart-conductor.sh refusing a bad growth knob as a real process")
def test_restart_conductor_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "restart-conductor.sh"), "5"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         env={**os.environ, "VERI_RESET_GROWTH_CONDUCTOR": "bogus"})

    assert ran.returncode == 2
    assert ran.stdout == ""
    assert "VERI_RESET_GROWTH_CONDUCTOR must be a whole number >= 1, got 'bogus'" in ran.stderr

"""Cases for leaf-timeout.sh that start the real entry point."""
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("leaf-timeout.sh refusing a bad argument as a real process")
def test_leaf_timeout_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "leaf-timeout.sh"), "abc"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ran.returncode == 2
    assert ran.stdout == ""
    assert "<baseline-seconds> must be a whole number >= 0: abc" in ran.stderr

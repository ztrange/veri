"""Cases for seam-settle.sh that start the real entry point."""
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("seam-settle.sh refusing an unknown stage as a real process")
def test_seam_settle_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "seam-settle.sh"), "5", "bogus"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ran.returncode == 2
    assert ran.stdout == ""
    assert "seam-settle.sh: unknown stage bogus" in ran.stderr

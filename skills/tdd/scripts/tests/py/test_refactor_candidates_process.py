"""Cases for refactor-candidates.sh that start the real entry point."""
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("refactor-candidates.sh given a missing owed file as a real process")
def test_refactor_candidates_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "refactor-candidates.sh"), "7", str(tmp_path / "no-owed-file")], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout, ran.stderr) == (3, "", "")

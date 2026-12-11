"""test-ceiling.sh's entry point (#5387): the shim runs veri/ceiling.py and passes --forget's exit code through. The
module's logic is tested in-process, in tests/py/unit/test_ceiling.py."""
import os
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("test-ceiling.sh's /bin/sh shim exec'd on the interpreter with --forget")
def test_the_shim_with_forget_removes_the_load_file_keeps_the_ceiling_record_and_exits_0(tmp_path):
    load = tmp_path / "load"
    load.write_text("4\n1763539200\n")
    record = tmp_path / "ceiling-record"
    record.write_text("6\n")
    env = {**os.environ, "VERI_TEST_LOAD_FILE": str(load), "VERI_TEST_CEILING_FILE": str(record)}

    ran = subprocess.run([str(SCRIPTS / "test-ceiling.sh"), "--forget"], cwd=tmp_path, env=env,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (ran.returncode, ran.stdout, ran.stderr, load.exists(), record.read_text()) == (0, "", "", False, "6\n")

"""Cases that run break-check.sh on real python runs."""
import json
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS


@pytest.mark.process("break-check.sh on real python runs of a two-function module in tmp_path, with bytecode writing on")
def test_6558_of_two_equal_sized_breaks_run_in_one_second_only_the_caught_one_is_reported_caught(tmp_path):
    (tmp_path / "calc.py").write_text("def one():\n    return 1\n\ndef two():\n    return 2\n")
    (tmp_path / "check.py").write_text(
        "import os\nimport sys\n\nos.utime('calc.py', (1_000_000_000, 1_000_000_000))\n"
        "sys.dont_write_bytecode = False\nimport calc\n\nassert calc.one() == 1\n")
    rows = [
        {"name": "one", "file": "calc.py", "old": "return 1", "new": "return 30"},
        {"name": "two", "file": "calc.py", "old": "return 2", "new": "return 40"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    ambient = ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")
    env = {name: value for name, value in os.environ.items() if name not in ambient}

    ran = subprocess.run([str(SCRIPTS / "break-check.sh"), "breaks.jsonl", "--", sys.executable, "check.py"],
                         cwd=tmp_path, env=env, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (1, "one: caught\ntwo: unpinned\n"), ran.stderr

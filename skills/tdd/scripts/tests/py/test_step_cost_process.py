"""Cases for step-cost.sh that start the real entry point."""
import json
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.mark.process("step-cost.sh run as a real process, reading a worktree's .tdd/events.jsonl")
def test_step_cost_sh_hands_its_arguments_to_main(tmp_path):
    (tmp_path / ".tdd").mkdir()
    event = {"event": "usage", "step": "the step", "total_cost_usd": 1.234}
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(event) + "\n")

    ran = subprocess.run([str(SCRIPTS / "step-cost.sh"), "the step"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (0, "1.23\n"), ran.stderr

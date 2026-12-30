"""veri.launch_evidence, called directly: what the run's journal shows of a step's red leaf."""
import json

import pytest
from veri import launch_evidence


def records(*lines):
    def write(path):
        path.write_text("".join(json.dumps(line) + "\n" for line in lines))
    return write


@pytest.mark.parametrize("journal", [
    lambda path: None,
    lambda path: path.mkdir(),
    records({"event": "verdict", "phase": "red", "step": "1", "verdict": "REJECT"}),
    records({"event": "launch", "phase": "red", "step": "2"}),
    records({"event": "launch", "phase": "pin", "step": "1"}),
    records({"event": "launch", "phase": "green", "step": "1"}),
], ids=["no-log", "unreadable-log", "verdict-alone", "other-step", "pin-launch-alone", "green-launch"])
def test_red_unpassed_is_false_when_the_log_shows_no_red_launch_of_the_step(tmp_path, monkeypatch, journal):
    (tmp_path / ".tdd").mkdir()
    journal(tmp_path / ".tdd" / "events.jsonl")
    monkeypatch.chdir(tmp_path)

    assert launch_evidence.red_unpassed("1") is False

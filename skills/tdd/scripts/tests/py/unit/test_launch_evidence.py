"""veri.launch_evidence, called directly: what the run's journal shows of a step's red leaf."""
import json

import pytest
from veri import launch_evidence


def records(*lines):
    def write(path):
        path.write_text("".join((line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines))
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


LAUNCH = {"event": "launch", "phase": "red", "step": "1"}


@pytest.mark.parametrize("journal", [
    records(LAUNCH),
    records({**LAUNCH, "step": 1}),
    records("not json", LAUNCH),
    records(LAUNCH, {"event": "verdict", "phase": "red", "step": "1", "verdict": "REJECT"}),
    records(LAUNCH, {"event": "launch", "phase": "pin", "step": "1"}),
    records(LAUNCH, {"event": "verdict", "phase": "red", "step": "2", "verdict": "PASS"}),
    records(LAUNCH, {"event": "verdict", "phase": "green", "step": "1", "verdict": "PASS"}),
], ids=["launch-alone", "numeric-step", "non-json-line", "reject-after", "pin-launch-after", "other-step-pass",
        "green-pass"])
def test_red_unpassed_is_true_when_no_red_or_pin_pass_follows_the_red_launch(tmp_path, monkeypatch, journal):
    (tmp_path / ".tdd").mkdir()
    journal(tmp_path / ".tdd" / "events.jsonl")
    monkeypatch.chdir(tmp_path)

    assert launch_evidence.red_unpassed("1") is True

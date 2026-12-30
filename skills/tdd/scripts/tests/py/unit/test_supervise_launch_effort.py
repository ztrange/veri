"""The `launch` event records a verifier's effort (PRD 024.8): an `effort` key only when VERI_EFFORT_VERIFIER is set."""
import json

import pytest
from veri import event_table, launch_gates, supervise


@pytest.mark.parametrize("name, effort, expected_effort", [
    ("verify-refactor", None, None),
    ("verify-refactor", "", None),
    ("verify-refactor", "low", "low"),
    ("develop-refactor", "low", None),
])
def test_4013_a_verifier_launch_event_carries_effort_only_when_veri_effort_verifier_is_set(
        name, effort, expected_effort, monkeypatch, tmp_path, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "p.prompt").write_text("go\n")
    fake_processes.answers({"sh -c": (0, "", ""), "git": (0, "", "")}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "HERE", str(tmp_path))
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    monkeypatch.delenv("VERI_EFFORT_VERIFIER", raising=False)
    if effort is not None:
        monkeypatch.setenv("VERI_EFFORT_VERIFIER", effort)

    run_cli(supervise, [name, "/s/run-leaf.sh", ".tdd/p.prompt"], cwd=tmp_path)

    lines = (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()
    launches = [e for e in map(json.loads, lines) if e["event"] == "launch"]
    assert len(launches) == 1
    fields = launches[0]
    assert (fields["name"], fields["cmd"], fields.get("effort")) == (name, "/s/run-leaf.sh .tdd/p.prompt", expected_effort)
    assert all(event_table.valid("launch", key, str(fields[key])) for key in ("name", "cmd", "model", "effort") if key in fields)

"""veri.snapshot_drift, called directly: whether the skill snapshot a run's leaves launch from has changed."""
import importlib

import pytest
from veri import pinned_scripts, run_pins, tree_digest


@pytest.mark.parametrize("name, issue, edited, unpinned", [
    (pinned_scripts.SNAPSHOT_PREFIX + "x", "7", False, None),
    (pinned_scripts.SNAPSHOT_PREFIX + "x", "", True, None),
    (pinned_scripts.SNAPSHOT_PREFIX + "x", "7", True, "1"),
    ("skill", "7", True, None),
], ids=["unchanged", "no-issue", "unpinned", "not-a-snapshot"])
def test_drift_answers_none_for_a_run_that_needs_no_refusal(tmp_path, monkeypatch, name, issue, edited, unpinned):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)
    if unpinned:
        monkeypatch.setenv("VERI_SKILL_UNPINNED", unpinned)
    scripts = tmp_path / name / "scripts"
    scripts.mkdir(parents=True)
    (scripts / "leaf.sh").write_text("recorded\n")
    digest = tree_digest.digest_text(tree_digest.snapshot_digest(str(tmp_path / name)))
    run_pins.write_snapshot_digest(str(tmp_path), "7", digest)
    if edited:
        (scripts / "leaf.sh").write_text("edited\n")

    snapshot_drift = importlib.import_module("veri.snapshot_drift")

    assert snapshot_drift.drift(issue, str(scripts)) is None

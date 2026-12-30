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


@pytest.mark.parametrize("edited, removed, first, linked", [
    (("scripts/leaf.sh", "scripts/other.sh"), None, "scripts/leaf.sh", False),
    (("scripts/added.sh",), None, "scripts/added.sh", False),
    ((), pinned_scripts.SNAPSHOT_MARKER, pinned_scripts.SNAPSHOT_MARKER, False),
    (("scripts/leaf.sh",), None, "scripts/leaf.sh", True),
], ids=["edited", "added", "marker-removed", "edited-from-a-linked-worktree"])
def test_drift_names_the_first_entry_that_differs_from_the_main_trees_digest(tmp_path, monkeypatch, edited, removed,
                                                                            first, linked):
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    (main / ".tdd").mkdir()
    cwd = main
    if linked:
        gitdir = main / ".git" / "worktrees" / "wt"
        gitdir.mkdir(parents=True)
        (gitdir / "commondir").write_text("../..\n")
        cwd = tmp_path / "wt"
        (cwd / ".tdd").mkdir(parents=True)
        (cwd / ".git").write_text(f"gitdir: {gitdir}\n")
    monkeypatch.chdir(cwd)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)
    snapshot = tmp_path / (pinned_scripts.SNAPSHOT_PREFIX + "x")
    (snapshot / "scripts").mkdir(parents=True)
    for entry in (pinned_scripts.SNAPSHOT_MARKER, "scripts/leaf.sh", "scripts/other.sh"):
        (snapshot / entry).write_text("recorded\n")
    digest = tree_digest.digest_text(tree_digest.snapshot_digest(str(snapshot)))
    run_pins.write_snapshot_digest(str(main), "7", digest)
    for entry in edited:
        (snapshot / entry).write_text("edited\n")
    if removed:
        (snapshot / removed).unlink()

    snapshot_drift = importlib.import_module("veri.snapshot_drift")

    answer = snapshot_drift.drift("7", str(snapshot / "scripts"))

    assert answer == f"the skill snapshot {snapshot / first} changed since extraction"


@pytest.mark.parametrize("linked", [False, True], ids=["from-the-main-tree", "from-a-linked-worktree"])
def test_drift_names_the_main_trees_digest_file_when_the_run_recorded_none(tmp_path, monkeypatch, linked):
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    (main / ".tdd").mkdir()
    snapshot = tmp_path / (pinned_scripts.SNAPSHOT_PREFIX + "x")
    (snapshot / "scripts").mkdir(parents=True)
    (snapshot / "scripts" / "leaf.sh").write_text("recorded\n")
    cwd = main
    if linked:
        gitdir = main / ".git" / "worktrees" / "wt"
        gitdir.mkdir(parents=True)
        (gitdir / "commondir").write_text("../..\n")
        cwd = tmp_path / "wt"
        (cwd / ".tdd").mkdir(parents=True)
        (cwd / ".git").write_text(f"gitdir: {gitdir}\n")
        digest = tree_digest.digest_text(tree_digest.snapshot_digest(str(snapshot)))
        run_pins.write_snapshot_digest(str(cwd), "7", digest)
    monkeypatch.chdir(cwd)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)

    snapshot_drift = importlib.import_module("veri.snapshot_drift")

    answer = snapshot_drift.drift("7", str(snapshot / "scripts"))

    assert answer == f"the skill snapshot {snapshot} has no recorded digest {main / '.tdd' / 'issue-7-snapshot-digest'}"

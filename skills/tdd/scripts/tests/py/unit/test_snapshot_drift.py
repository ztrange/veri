"""veri.snapshot_drift, called directly: whether the skill snapshot a run's leaves launch from has changed."""
import importlib
import json
import os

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


def test_drift_still_checks_a_run_whose_unpinned_is_not_exactly_1(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SKILL_UNPINNED", "0")
    snapshot = tmp_path / (pinned_scripts.SNAPSHOT_PREFIX + "x")
    (snapshot / "scripts").mkdir(parents=True)
    (snapshot / "scripts" / "leaf.sh").write_text("recorded\n")
    digest = tree_digest.digest_text(tree_digest.snapshot_digest(str(snapshot)))
    run_pins.write_snapshot_digest(str(tmp_path), "7", digest)
    (snapshot / "scripts" / "leaf.sh").write_text("edited\n")

    snapshot_drift = importlib.import_module("veri.snapshot_drift")

    answer = snapshot_drift.drift("7", str(snapshot / "scripts"))

    assert answer == f"the skill snapshot {snapshot / 'scripts/leaf.sh'} changed since extraction"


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


TOO_DEEP = "[" * 100_000


def too_deep_text():
    with pytest.raises(RecursionError) as raised:
        json.loads(TOO_DEEP)
    return str(raised.value)


@pytest.mark.parametrize("plant, error_text", [
    (lambda digest, scripts: digest.write_bytes(b"\xff"),
     lambda digest, scripts: "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"),
    (lambda digest, scripts: digest.write_text("{}\n"),
     lambda digest, scripts: "not a snapshot digest"),
    (lambda digest, scripts: digest.write_text(TOO_DEEP),
     lambda digest, scripts: too_deep_text()),
    (lambda digest, scripts: digest.mkdir(),
     lambda digest, scripts: f"[Errno 21] Is a directory: '{digest}'"),
    (lambda digest, scripts: (digest.write_text("[]\n"), os.mkfifo(scripts / "pipe")),
     lambda digest, scripts: f"[Errno 22] neither a file, a directory nor a symlink: '{scripts / 'pipe'}'"),
], ids=["digest-not-utf-8", "digest-no-digest", "digest-nested-too-deep", "digest-a-directory", "snapshot-holds-a-fifo"])
def test_drift_says_why_the_snapshot_could_not_be_checked(tmp_path, monkeypatch, plant, error_text):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)
    snapshot = tmp_path / (pinned_scripts.SNAPSHOT_PREFIX + "x")
    scripts = snapshot / "scripts"
    scripts.mkdir(parents=True)
    digest = tmp_path / ".tdd" / "issue-7-snapshot-digest"
    plant(digest, scripts)

    snapshot_drift = importlib.import_module("veri.snapshot_drift")

    answer = snapshot_drift.drift("7", str(scripts))

    assert answer.startswith(f"the skill snapshot {snapshot} could not be checked: ")
    assert answer.endswith(error_text(digest, scripts))


@pytest.mark.parametrize("dot_git, error_text", [
    (lambda gone: f"gitdir: {gone}\n".encode(),
     lambda gone: f"its main working tree cannot be found, no {gone / 'commondir'}"),
    (lambda gone: b"\xff",
     lambda gone: "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"),
], ids=["gitdir-does-not-exist", "dot-git-not-utf-8"])
def test_drift_says_why_when_the_main_tree_cannot_be_found(tmp_path, monkeypatch, dot_git, error_text):
    gone = tmp_path / "gone"
    linked = tmp_path / "wt"
    linked.mkdir()
    (linked / ".git").write_bytes(dot_git(gone))
    monkeypatch.chdir(linked)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)
    snapshot = tmp_path / (pinned_scripts.SNAPSHOT_PREFIX + "x")

    snapshot_drift = importlib.import_module("veri.snapshot_drift")

    answer = snapshot_drift.drift("7", str(snapshot / "scripts"))

    assert answer.startswith(f"the skill snapshot {snapshot} could not be checked: ")
    assert answer.endswith(error_text(gone))

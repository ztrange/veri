"""Pins of what launch_gates.launch_plan answers for a leaf run from a `veri-snapshot-*` directory."""
import os

import pytest
from veri import launch_gates, run_pins, tree_digest

HEAD = "git -C"
NAME = "develop-red"
ROLE = "VERI_ACTOR=developer VERI_PHASE=red VERI_ATTEMPT=1"


def extracted(snapshot):
    """A small skill copy at <snapshot>: a marker, a script and a directory."""
    (snapshot / "scripts" / "veri").mkdir(parents=True)
    (snapshot / ".veri-snapshot").write_text("marker\n")
    (snapshot / "scripts" / "run.sh").write_text("echo one\n")
    return snapshot


def record(root, snapshot):
    run_pins.write_snapshot_digest(str(root), "7", tree_digest.digest_text(tree_digest.snapshot_digest(str(snapshot))))


def run_from(snapshot, monkeypatch):
    monkeypatch.setattr(launch_gates, "HERE", str(snapshot / "scripts"))


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    tree = tmp_path / "tree"
    (tree / ".git").mkdir(parents=True)
    (tree / ".tdd").mkdir()
    monkeypatch.chdir(tree)
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setenv("VERI_ISSUE", "7")
    fake_processes.answers({HEAD: (0, "abc\n", "")})
    return tree


@pytest.fixture
def snapshot(tmp_path, monkeypatch):
    copy = extracted(tmp_path / "veri-snapshot-x")
    run_from(copy, monkeypatch)
    return copy


def linked_worktree(main, linked, monkeypatch, commondir=True):
    """<linked> as a linked worktree of <main>: its `.git` a file naming a gitdir with a `commondir`."""
    gitdir = main / ".git" / "worktrees" / "w"
    gitdir.mkdir(parents=True)
    if commondir:
        (gitdir / "commondir").write_text("../..\n")
    (linked / ".tdd").mkdir(parents=True)
    (linked / ".git").write_text(f"gitdir: {gitdir}\n")
    monkeypatch.chdir(linked)


def assert_launches(root):
    plan = launch_gates.launch_plan([NAME, "true"])

    assert isinstance(plan, launch_gates.Launch), plan.lines
    assert (plan.name, plan.cmd, plan.exitfile) == (NAME, ["true"], f".tdd/{NAME}.exit")
    assert not (root / ".tdd" / f"{NAME}.exit").exists() and not (root / ".tdd" / "events.jsonl").exists()


def refused_reason(root):
    """The reason of the refusal launch_plan answers, its whole shape asserted."""
    refusal = launch_gates.launch_plan([NAME, "true"])

    assert isinstance(refusal, launch_gates.Refusal), refusal
    prefix = f"supervise: refusing to launch {NAME}: "
    assert len(refusal.lines) == 1 and refusal.lines[0].startswith(prefix), refusal.lines
    reason = refusal.lines[0].removeprefix(prefix)
    role, env, fields = refusal.journal
    assert (refusal.code, refusal.exit_file) == (2, f".tdd/{NAME}.exit")
    assert (role, env["VERI_SKILL_COMMIT"]) == (ROLE, "abc")
    assert fields == ("launch-refused", f"name={NAME}", f"reason={reason}")
    assert not (root / ".tdd" / f"{NAME}.exit").exists() and not (root / ".tdd" / "events.jsonl").exists()
    return reason


def changed(path):
    return f"the skill snapshot {path} changed since extraction"


def unrecorded(snapshot, main):
    return f"the skill snapshot {snapshot} has no recorded digest {main / '.tdd' / 'issue-7-snapshot-digest'}"


def unchecked(snapshot):
    return f"the skill snapshot {snapshot} could not be checked: "


@pytest.mark.parametrize("entry, change", [
    ("scripts/run.sh", lambda path: path.write_text("echo two\n")),
    ("scripts/run.sh", lambda path: path.chmod(0o755)),
    ("scripts/new.sh", lambda path: path.write_text("new\n")),
    ("scripts/veri/more", lambda path: path.mkdir()),
    ("scripts/run.sh", lambda path: path.unlink()),
    (".veri-snapshot", lambda path: path.unlink()),
], ids=["edited", "made-executable", "file-added", "directory-added", "removed", "marker-removed"])
def test_an_entry_changed_since_the_recorded_digest_refuses_naming_it(work_tree, snapshot, entry, change):
    record(work_tree, snapshot)

    change(snapshot / entry)

    assert refused_reason(work_tree) == changed(snapshot / entry)


def test_of_several_changed_entries_the_first_by_path_is_named(work_tree, snapshot):
    record(work_tree, snapshot)

    (snapshot / "scripts" / "z").write_text("z\n")
    (snapshot / "scripts" / "a").write_text("a\n")

    assert refused_reason(work_tree) == changed(snapshot / "scripts" / "a")


def test_an_unchanged_skill_copy_launches(work_tree, snapshot):
    record(work_tree, snapshot)

    assert_launches(work_tree)


def test_no_recorded_digest_refuses_naming_where_it_was_looked_for(work_tree, snapshot):
    assert refused_reason(work_tree) == unrecorded(snapshot, work_tree)


@pytest.mark.parametrize("text, why", [
    ("", "Expecting value: line 1 column 1 (char 0)"),
    ("not json\n", "Expecting value: line 1 column 1 (char 0)"),
    ('{"a": "b"}\n', "not a snapshot digest"),
    ('[["a", 1]]\n', "not a snapshot digest"),
], ids=["empty", "not-json", "not-a-list", "not-strings"])
def test_a_digest_that_cannot_be_parsed_refuses_as_unchecked(work_tree, snapshot, text, why):
    run_pins.write_snapshot_digest(str(work_tree), "7", text)

    assert refused_reason(work_tree) == unchecked(snapshot) + why


def test_a_digest_nested_past_the_recursion_limit_refuses_as_unchecked(work_tree, snapshot):
    run_pins.write_snapshot_digest(str(work_tree), "7", "[" * 200_000)

    assert refused_reason(work_tree).startswith(unchecked(snapshot) + "maximum recursion depth exceeded")


def test_a_digest_that_cannot_be_read_refuses_as_unchecked(work_tree, snapshot):
    digest = work_tree / ".tdd" / "issue-7-snapshot-digest"
    digest.mkdir()

    assert refused_reason(work_tree) == unchecked(snapshot) + f"[Errno 21] Is a directory: '{digest}'"


def test_an_entry_that_cannot_be_read_refuses_as_unchecked(work_tree, snapshot):
    record(work_tree, snapshot)
    pipe = snapshot / "scripts" / "pipe"

    os.mkfifo(pipe)

    assert refused_reason(work_tree) == (
        unchecked(snapshot) + f"[Errno 22] neither a file, a directory nor a symlink: '{pipe}'")


def test_a_linked_worktree_launches_on_the_digest_recorded_in_the_main_tree(
        work_tree, snapshot, tmp_path, monkeypatch):
    record(work_tree, snapshot)
    linked = tmp_path / "linked"

    linked_worktree(work_tree, linked, monkeypatch)

    assert_launches(linked)


def test_a_linked_worktree_does_not_take_a_digest_from_its_own_tdd_directory(
        work_tree, snapshot, tmp_path, monkeypatch):
    linked = tmp_path / "linked"
    linked_worktree(work_tree, linked, monkeypatch)

    record(linked, snapshot)

    assert refused_reason(linked) == unrecorded(snapshot, work_tree)


def test_a_linked_worktree_whose_main_tree_cannot_be_found_refuses_as_unchecked(
        work_tree, snapshot, tmp_path, monkeypatch):
    linked = tmp_path / "linked"
    linked_worktree(work_tree, linked, monkeypatch, commondir=False)

    commondir = work_tree / ".git" / "worktrees" / "w" / "commondir"
    assert refused_reason(linked) == unchecked(snapshot) + f"[Errno 2] No such file or directory: '{commondir}'"


@pytest.mark.parametrize("name, value", [("VERI_ISSUE", None), ("VERI_ISSUE", ""), ("VERI_SKILL_UNPINNED", "1")],
                         ids=["no-issue", "empty-issue", "unpinned"])
def test_an_edited_skill_copy_launches_when_the_run_is_not_checked(work_tree, snapshot, monkeypatch, name, value):
    record(work_tree, snapshot)
    (snapshot / "scripts" / "run.sh").write_text("echo two\n")

    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    assert_launches(work_tree)


def test_an_unpinned_setting_other_than_1_is_still_checked(work_tree, snapshot, monkeypatch):
    record(work_tree, snapshot)
    (snapshot / "scripts" / "run.sh").write_text("echo two\n")

    monkeypatch.setenv("VERI_SKILL_UNPINNED", "0")

    assert refused_reason(work_tree) == changed(snapshot / "scripts" / "run.sh")


@pytest.mark.parametrize("directory", ["checkout", "old-veri-snapshot-x", "veri-snapshot"])
def test_an_edited_skill_copy_in_a_directory_of_another_name_launches(work_tree, tmp_path, monkeypatch, directory):
    copy = extracted(tmp_path / directory)
    run_from(copy, monkeypatch)
    record(work_tree, copy)

    (copy / "scripts" / "run.sh").write_text("echo two\n")

    assert_launches(work_tree)

"""run_conductor.main's skill snapshot on disk: read-only while the run executes it, removed at exit (#3963)."""
import importlib
import json
import os
import subprocess
import types

import pytest

import pinned_scripts
from test_run_conductor_process import (
    fake_pin,
    fake_snapshot,
    past_the_guards,
    scratch_tmpdir,
)

COMMIT = "1" * 40
SKILL = {"SKILL.md": "# skill\n", "scripts/status.sh": "echo status\n"}


def fake_registered_worktree(monkeypatch):
    """git's `rev-parse --show-toplevel` in a run worktree answers that worktree's real path."""
    conductor_common = importlib.import_module("veri.conductor_common")
    faked = conductor_common.git

    def git(base, *args, **kwargs):
        if args == ("rev-parse", "--show-toplevel"):
            return subprocess.CompletedProcess(args, 0, os.path.realpath(base) + "\n", "")
        return faked(base, *args, **kwargs)
    monkeypatch.setattr(conductor_common, "git", git)


def launched(tmp_path, monkeypatch, capfdbinary, probe, issue="4242", files=SKILL, registered=False):
    """run_conductor.main(<issue>) with git and tar faked, the launch replaced by <probe>(snapshot); answers
    (exit code, names left in the scratch TMPDIR)."""
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch = tmp_path / "tmp" if (tmp_path / "tmp").is_dir() else scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    calls = fake_pin(monkeypatch, COMMIT, {COMMIT + "^{commit}"})
    fake_snapshot(monkeypatch, calls, 0, 0, files=files)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    if registered:
        fake_registered_worktree(monkeypatch)
    monkeypatch.setattr(conductor_launch, "launch", lambda snapshot, *_, **__: probe(snapshot) or 0)
    code = run_conductor.main([issue])
    capfdbinary.readouterr()
    return code, sorted(os.listdir(scratch))


def test_main_removes_a_snapshot_whose_files_and_directories_are_read_only_at_exit_leaving_nothing_of_it_3963(
        tmp_path, monkeypatch, capfdbinary):
    assert launched(tmp_path, monkeypatch, capfdbinary, pinned_scripts.make_read_only) == (0, [])


def test_main_replaces_a_read_only_pinned_scripts_copy_the_last_launch_left_on_the_next_launch_3963(
        tmp_path, monkeypatch, capfdbinary):
    kept = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "pinned-scripts"
    first = launched(tmp_path, monkeypatch, capfdbinary, lambda snapshot: None, registered=True)
    pinned_scripts.make_read_only(str(kept))

    second = launched(tmp_path, monkeypatch, capfdbinary, lambda snapshot: None,
                      registered=True, files={"SKILL.md": "# skill\n", "scripts/status.sh": "echo second\n"})

    assert (first, second, (kept / "status.sh").read_text(), (kept / ".gitignore").read_text()) == (
        (0, []), (0, []), "echo second\n", "*\n")


@pytest.mark.skipif(os.geteuid() == 0, reason="uid 0 writes through missing write bits")
def test_main_makes_a_write_into_a_file_of_the_fresh_snapshot_fail_with_a_permission_error_3963(
        tmp_path, monkeypatch, capfdbinary):
    tried = []

    def write_into(snapshot):
        try:
            with open(os.path.join(snapshot, "scripts", "status.sh"), "a") as script:
                script.write("echo stray\n")
            tried.append("written")
        except OSError as error:
            tried.append(type(error).__name__)

    assert (launched(tmp_path, monkeypatch, capfdbinary, write_into), tried) == ((0, []), ["PermissionError"])


def test_main_writes_the_digest_of_the_extracted_snapshot_to_the_main_trees_issue_snapshot_digest_file_3964(
        tmp_path, monkeypatch, capfdbinary):
    expected = [
        ["SKILL.md", "9f3e90986d4afe4339ef1a289d85724cb514fa37e2944f20f92d4b930badd9e3"],
        ["scripts", "directory"],
        ["scripts/status.sh", "4a85525c2371e34e24cfa9b50c74af733d19351c5325e0d15f057988b83c5071"]]

    assert launched(tmp_path, monkeypatch, capfdbinary, lambda snapshot: None) == (0, [])
    written = (tmp_path / ".tdd" / "issue-4242-snapshot-digest").read_text()
    entries = json.loads(written)
    assert written.endswith("\n")
    assert [entry[0] for entry in entries if entry[0] == ".veri-snapshot"] == [".veri-snapshot"]
    assert [entry for entry in entries if entry[0] != ".veri-snapshot"] == expected


def test_main_on_a_snapshot_a_leaf_edited_says_so_logs_snapshot_changed_and_exits_2_removing_the_snapshot_3964(
        tmp_path, monkeypatch, capfdbinary):
    run_conductor = importlib.import_module("veri.run_conductor")
    errors = []
    real = run_conductor.main

    def main_keeping_stderr(argv):
        code = real(argv)
        errors.append(capfdbinary.readouterr().err)
        return code
    monkeypatch.setattr(run_conductor, "main", main_keeping_stderr)

    def edit(snapshot):
        script = os.path.join(snapshot, "scripts", "status.sh")
        os.chmod(script, os.stat(script).st_mode | 0o200)
        with open(script, "a") as handle:
            handle.write("echo edited\n")

    answer = launched(tmp_path, monkeypatch, capfdbinary, edit)
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    assert (answer, errors, [(e["event"], e.get("path")) for e in events]) == (
        (2, []), [b"run-conductor: the skill snapshot changed during the run\n"],
        [("snapshot-changed", "scripts/status.sh")])


def exit_of(tmp_path, monkeypatch, capfdbinary, probe):
    """(launched answer, stderr of main, [(event, path)] of the run's event log) for a launch whose leaf is <probe>."""
    run_conductor = importlib.import_module("veri.run_conductor")
    errors, real = [], run_conductor.main

    def main_keeping_stderr(argv):
        code = real(argv)
        errors.append(capfdbinary.readouterr().err)
        return code
    monkeypatch.setattr(run_conductor, "main", main_keeping_stderr)
    answer = launched(tmp_path, monkeypatch, capfdbinary, probe)
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return answer, errors, [(e["event"], e.get("path")) for e in events]


def digest_file(tmp_path):
    return tmp_path / ".tdd" / "issue-4242-snapshot-digest"


def test_main_at_exit_catches_an_edited_snapshot_whose_digest_file_a_leaf_rewrote_to_match_3964(
        tmp_path, monkeypatch, capfdbinary):
    def edit_and_relabel(snapshot):
        script = os.path.join(snapshot, "scripts", "status.sh")
        os.chmod(script, os.stat(script).st_mode | 0o200)
        with open(script, "a") as handle:
            handle.write("echo edited\n")
        digest_file(tmp_path).write_text(pinned_scripts.digest_text(pinned_scripts.snapshot_digest(snapshot)))

    assert exit_of(tmp_path, monkeypatch, capfdbinary, edit_and_relabel) == (
        (2, []), [b"run-conductor: the skill snapshot changed during the run\n"],
        [("snapshot-changed", "scripts/status.sh")])


def test_main_at_exit_reports_a_digest_file_a_leaf_rewrote_naming_the_digest_file_3964(
        tmp_path, monkeypatch, capfdbinary):
    def relabel(snapshot):
        digest_file(tmp_path).write_text("0 SKILL.md\n")

    assert exit_of(tmp_path, monkeypatch, capfdbinary, relabel) == (
        (2, []), [b"run-conductor: the skill snapshot changed during the run\n"],
        [("snapshot-changed", str(digest_file(tmp_path)))])


def test_main_removes_the_snapshot_even_when_keeping_its_scripts_fails_on_a_fifo_a_leaf_left_3964(
        tmp_path, monkeypatch, capfdbinary):
    def leave_a_fifo(snapshot):
        scripts = os.path.join(snapshot, "scripts")
        os.chmod(scripts, os.stat(scripts).st_mode | 0o200)
        os.mkfifo(os.path.join(scripts, "pipe"))

    with pytest.raises(OSError):
        launched(tmp_path, monkeypatch, capfdbinary, leave_a_fifo, registered=True)
    assert os.listdir(tmp_path / "tmp") == []


def test_snapshot_change_fails_closed_naming_the_snapshot_itself_when_the_snapshot_cannot_be_read_5221(
        tmp_path, monkeypatch):
    skill_pin = importlib.import_module("veri.skill_pin")

    def unreadable(extracted, snapshot):
        raise PermissionError("snapshot unreadable")
    monkeypatch.setattr(skill_pin.pinned_scripts, "first_change", unreadable)
    monkeypatch.setattr(importlib.import_module("tree_digest"), "first_change", unreadable)

    assert skill_pin.snapshot_change(str(tmp_path / "snap"), "5221", []) == "."


def test_main_hands_the_snapshot_directory_it_creates_to_uid_1000_as_root_in_a_cloud_session_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    chowned, handed = [], []
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((str(target), uid, gid)))

    answer = launched(tmp_path, monkeypatch, capfdbinary,
                      lambda snapshot: handed.append((snapshot, 1000, 1000) in chowned))

    assert (answer, handed) == ((0, []), [True])


@pytest.mark.parametrize("remote, euid", [("true", 1000), ("false", 0)])
def test_main_creates_the_snapshot_directory_with_no_chown_outside_a_cloud_root_session_issue_5983(
        tmp_path, monkeypatch, capfdbinary, remote, euid):
    chowned, created = [], []
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((str(target), uid, gid)))

    answer = launched(tmp_path, monkeypatch, capfdbinary,
                      lambda snapshot: created.append(os.path.isdir(snapshot)))

    assert (answer, created, chowned) == ((0, []), [True], [])


def beyond_uid_1000(home, venv, chowned):
    """The paths, relative to <home>, that uid 1000 cannot use to run <venv>, every entry counting as root's until
    a recorded chown hands it over: a directory above <venv> needs search, one in it read and search, a file read,
    and execute too when its owner has it."""
    def granted(path):
        owner, group = 0, 0
        for target, uid, gid in chowned:
            if target == str(path):
                owner, group = (owner if uid == -1 else uid), (group if gid == -1 else gid)
        shift = 6 if owner == 1000 else 3 if group == 1000 else 0
        return (path.stat().st_mode >> shift) & 7

    needed = {path: 1 for path in [home, *venv.parents] if path.is_relative_to(home)}
    for path in [venv, *venv.rglob("*")]:
        needed[path] = 5 if path.is_dir() else 4 | (path.stat().st_mode >> 6 & 1)
    return sorted(str(path.relative_to(home)) for path, bits in needed.items() if granted(path) & bits != bits)


def test_main_makes_the_venv_readable_and_searchable_by_uid_1000_before_the_launch_as_root_in_a_cloud_session_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    venv = home / ".veri-tools" / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = /usr/bin\n")
    (venv / "bin" / "python3").write_text("")
    for path in [home, home / ".veri-tools", venv, venv / "bin", venv / "bin" / "python3"]:
        path.chmod(0o700)
    (venv / "pyvenv.cfg").chmod(0o600)
    chowned, unreachable = [], []
    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((str(target), uid, gid)))

    answer = launched(tmp_path, monkeypatch, capfdbinary,
                      lambda snapshot: unreachable.append(beyond_uid_1000(home, venv, chowned)))

    assert (answer, unreachable) == ((0, []), [[]])


def test_main_on_the_unpinned_path_makes_the_venv_readable_and_searchable_by_uid_1000_before_the_launch_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    venv = home / ".veri-tools" / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = /usr/bin\n")
    (venv / "bin" / "python3").write_text("")
    for path in [home, home / ".veri-tools", venv, venv / "bin", venv / "bin" / "python3"]:
        path.chmod(0o700)
    (venv / "pyvenv.cfg").chmod(0o600)
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    fake_pin(monkeypatch, COMMIT, set())
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    conductor_common = importlib.import_module("veri.conductor_common")
    faked = conductor_common.git

    def git_with_no_commit(base, *args, **kwargs):
        if args[:1] == ("rev-parse",) and args[-1] == "HEAD":
            return subprocess.CompletedProcess(args, 128, "", "")
        return faked(base, *args, **kwargs)
    monkeypatch.setattr(conductor_common, "git", git_with_no_commit)
    chowned, launches = [], []
    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((str(target), uid, gid)))
    def launch(base, issue, commit, **exports):
        launches.append((exports.get("VERI_SKILL_UNPINNED"), beyond_uid_1000(home, venv, chowned)))
        return 0
    monkeypatch.setattr(conductor_launch, "launch", launch)

    code = run_conductor.main(["4242"])

    assert (code, launches) == (0, [("1", [])])


def test_main_opens_the_targets_a_symlinked_venv_and_its_interpreter_link_to_for_uid_1000_before_the_launch_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    venv, real = home / ".veri-tools" / "venv", home / "store" / "venv"
    interpreter = home / ".local" / "python" / "bin" / "python3.14"
    for directory in [venv.parent, real / "bin", interpreter.parent]:
        directory.mkdir(parents=True)
    interpreter.write_text("")
    (real / "pyvenv.cfg").write_text("")
    venv.symlink_to(real)
    (real / "bin" / "python").symlink_to(interpreter)
    (real / "bin" / "python3").symlink_to("python")
    for path in [home, *home.rglob("*")]:
        if not path.is_symlink():
            path.chmod(0o700 if path.is_dir() or path == interpreter else 0o600)
    chowned, unreachable = {}, []

    def identity(path, follow=True):
        status = os.stat(path, follow_symlinks=follow)
        return status.st_dev, status.st_ino

    def chown(target, uid, gid, **kw):
        chowned.setdefault(identity(target, kw.get("follow_symlinks", True)), []).append((uid, gid))

    def lacks(path, bits):
        owned = chowned.get(identity(path), [])
        shift = 6 if any(uid == 1000 for uid, _ in owned) else 3 if any(gid == 1000 for _, gid in owned) else 0
        return (path.stat().st_mode >> shift) & bits != bits

    def probe(snapshot):
        needed = {home: 1, venv.parent: 1, real.parent: 1, real: 5, real / "bin": 5, real / "pyvenv.cfg": 4,
                  interpreter: 5, **{path: 1 for path in interpreter.parents if path.is_relative_to(home)}}
        unreachable.append(sorted(str(path.relative_to(home)) for path, bits in needed.items() if lacks(path, bits)))

    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)

    answer = launched(tmp_path, monkeypatch, capfdbinary, probe)

    assert (answer, unreachable) == ((0, []), [[]])


def test_main_makes_every_directory_above_each_intermediate_link_of_the_venv_and_interpreter_chains_searchable_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    venv, hop, real = home / ".veri-tools" / "venv", home / "hops" / "venvs" / "venv", home / "store" / "venv"
    interpreter = home / ".local" / "python" / "bin" / "python3.14"
    alternative = home / "alternatives" / "bin" / "python3"
    for directory in [venv.parent, hop.parent, real / "bin", interpreter.parent, alternative.parent]:
        directory.mkdir(parents=True)
    interpreter.write_text("")
    venv.symlink_to(hop)
    hop.symlink_to(real)
    alternative.symlink_to(interpreter)
    (real / "bin" / "python3").symlink_to(alternative)
    for path in [home, *home.rglob("*")]:
        if not path.is_symlink():
            path.chmod(0o700)
    chowned, unsearchable = {}, []

    def identity(path, follow=True):
        status = os.stat(path, follow_symlinks=follow)
        return status.st_dev, status.st_ino

    def chown(target, uid, gid, **kw):
        chowned.setdefault(identity(target, kw.get("follow_symlinks", True)), []).append((uid, gid))

    def searchable(path):
        owned = chowned.get(identity(path), [])
        shift = 6 if any(uid == 1000 for uid, _ in owned) else 3 if any(gid == 1000 for _, gid in owned) else 0
        return (path.stat().st_mode >> shift) & 1

    def probe(snapshot):
        above = {path for link in [hop, alternative] for path in link.parents if path.is_relative_to(home)}
        unsearchable.append(sorted(str(path.relative_to(home)) for path in above if not searchable(path)))

    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)

    answer = launched(tmp_path, monkeypatch, capfdbinary, probe)

    assert (answer, unsearchable) == ((0, []), [[]])


def test_main_makes_every_directory_crossed_through_a_linked_directory_component_of_the_venv_and_interpreter_searchable_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    tools, tools_hop, store = home / ".veri-tools", home / "hops" / "tools", home / "store" / "tools"
    python, python_hop, install = home / ".local" / "python", home / "alternatives" / "python", home / "installs" / "python"
    for directory in [store / "venv" / "bin", install / "bin", python.parent, tools_hop.parent, python_hop.parent]:
        directory.mkdir(parents=True)
    (install / "bin" / "python3.14").write_text("")
    tools.symlink_to(tools_hop)
    tools_hop.symlink_to(store)
    python.symlink_to(python_hop)
    python_hop.symlink_to(install)
    (store / "venv" / "bin" / "python3").symlink_to(python / "bin" / "python3.14")
    for path in [home, *home.rglob("*")]:
        if not path.is_symlink():
            path.chmod(0o700)
    chowned, unsearchable = {}, []

    def identity(path, follow=True):
        status = os.stat(path, follow_symlinks=follow)
        return status.st_dev, status.st_ino

    def chown(target, uid, gid, **kw):
        chowned.setdefault(identity(target, kw.get("follow_symlinks", True)), []).append((uid, gid))

    def searchable(path):
        owned = chowned.get(identity(path), [])
        shift = 6 if any(uid == 1000 for uid, _ in owned) else 3 if any(gid == 1000 for _, gid in owned) else 0
        return (path.stat().st_mode >> shift) & 1

    def probe(snapshot):
        crossed = [home, tools.parent, tools_hop.parent, store.parent, store, store / "venv", store / "venv" / "bin",
                   python.parent, python_hop.parent, install.parent, install, install / "bin"]
        unsearchable.append(sorted({str(path.relative_to(home)) for path in crossed if not searchable(path)}))

    monkeypatch.setenv("VERI_VENV", str(tools / "venv"))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)

    answer = launched(tmp_path, monkeypatch, capfdbinary, probe)

    assert (answer, unsearchable) == ((0, []), [[]])


def test_main_opens_only_the_closed_entries_of_the_standard_library_and_shared_libraries_of_an_outside_interpreter_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    venv, install = home / ".veri-tools" / "venv", home / ".local" / "python"
    library, interpreter = install / "lib" / "python3.14", install / "bin" / "python3.14"
    for directory in [venv / "bin", interpreter.parent, library / "encodings", library / "lib-dynload", library / "json"]:
        directory.mkdir(parents=True)
    closed = [library / "os.py", library / "encodings" / "utf_8.py", library / "lib-dynload" / "_ssl.so",
              install / "lib" / "libpython3.14.so.1.0"]
    readable = [library / "json", library / "json" / "decoder.py", library / "abc.py",
                install / "lib" / "libcrypto.so.3"]
    for path in [interpreter, *closed, *readable[1:]]:
        path.write_text("")
    (venv / "pyvenv.cfg").write_text(f"home = {interpreter.parent}\n")
    (venv / "bin" / "python3").symlink_to(interpreter)
    for path in [home, *home.rglob("*")]:
        if not path.is_symlink():
            path.chmod(0o700 if path.is_dir() or path == interpreter else 0o600)
    for path in readable:
        path.chmod(0o755 if path.is_dir() else 0o644)
    real_stat, real_lstat = os.stat, os.lstat

    def as_root_owned(stat_function):
        def answer(*args, **kwargs):
            status = stat_function(*args, **kwargs)
            fields = {name: getattr(status, name) for name in dir(status) if name.startswith("st_")}
            return types.SimpleNamespace(**{**fields, "st_uid": 0, "st_gid": 0})
        return answer

    def identity(path, follow=True):
        status = real_stat(path, follow_symlinks=follow)
        return status.st_dev, status.st_ino

    chowned, unreadable, changed = {}, [], []

    def chown(target, uid, gid, **kw):
        chowned.setdefault(identity(target, kw.get("follow_symlinks", True)), []).append((uid, gid))

    def lacks(path, bits):
        owned = chowned.get(identity(path), [])
        shift = 6 if any(uid == 1000 for uid, _ in owned) else 3 if any(gid == 1000 for _, gid in owned) else 0
        return (real_stat(path).st_mode >> shift) & bits != bits

    modes = {path: real_stat(path).st_mode for path in readable}

    def probe(snapshot):
        needed = {path: 4 for path in closed}
        needed.update({path: 5 for path in [install / "lib", library, library / "encodings", library / "lib-dynload"]})
        unreadable.append(sorted(str(path.relative_to(install)) for path, bits in needed.items() if lacks(path, bits)))
        changed.append(sorted(str(path.relative_to(install)) for path in readable
                              if identity(path) in chowned or real_stat(path).st_mode != modes[path]))

    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setattr(os, "stat", as_root_owned(real_stat))
    monkeypatch.setattr(os, "lstat", as_root_owned(real_lstat))

    answer = launched(tmp_path, monkeypatch, capfdbinary, probe)

    assert (answer, unreadable, changed) == ((0, []), [[]], [[]])


def test_main_opens_the_closed_standard_library_and_shared_libraries_an_outside_interpreter_keeps_under_lib64_issue_5983(
        tmp_path, monkeypatch, capfdbinary):
    home = tmp_path / "root"
    venv, install = home / ".veri-tools" / "venv", home / ".local" / "python"
    library, interpreter = install / "lib64" / "python3.14", install / "bin" / "python3.14"
    for directory in [venv / "bin", interpreter.parent, library / "lib-dynload"]:
        directory.mkdir(parents=True)
    closed = [library / "os.py", library / "lib-dynload" / "_ssl.so", install / "lib64" / "libpython3.14.so.1.0"]
    for path in [interpreter, *closed]:
        path.write_text("")
    (venv / "pyvenv.cfg").write_text(f"home = {interpreter.parent}\n")
    (venv / "bin" / "python3").symlink_to(interpreter)
    for path in [home, *home.rglob("*")]:
        if not path.is_symlink():
            path.chmod(0o700 if path.is_dir() or path == interpreter else 0o600)
    chowned, unreadable = {}, []

    def identity(path, follow=True):
        status = os.stat(path, follow_symlinks=follow)
        return status.st_dev, status.st_ino

    def chown(target, uid, gid, **kw):
        chowned.setdefault(identity(target, kw.get("follow_symlinks", True)), []).append((uid, gid))

    def lacks(path, bits):
        owned = chowned.get(identity(path), [])
        shift = 6 if any(uid == 1000 for uid, _ in owned) else 3 if any(gid == 1000 for _, gid in owned) else 0
        return (path.stat().st_mode >> shift) & bits != bits

    def probe(snapshot):
        needed = {path: 4 for path in closed}
        needed.update({path: 5 for path in [install / "lib64", library, library / "lib-dynload"]})
        unreadable.append(sorted(str(path.relative_to(install)) for path, bits in needed.items() if lacks(path, bits)))

    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)

    answer = launched(tmp_path, monkeypatch, capfdbinary, probe)

    assert (answer, unreadable) == ((0, []), [[]])


@pytest.mark.parametrize("remote, euid", [("true", 1000), ("false", 0)])
def test_main_changes_neither_owner_nor_mode_of_a_closed_venv_outside_a_cloud_root_session_issue_5983(
        tmp_path, monkeypatch, capfdbinary, remote, euid):
    home = tmp_path / "root"
    venv = home / ".veri-tools" / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = /usr/bin\n")
    (venv / "bin" / "python3").write_text("")
    entries = [home, *home.rglob("*")]
    for path in entries:
        path.chmod(0o700 if path.is_dir() else 0o600)

    def modes():
        return {str(path.relative_to(tmp_path)): path.stat().st_mode & 0o7777 for path in entries}

    before, chowned, during = modes(), [], []
    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kw: chowned.append((str(target), uid, gid)))

    answer = launched(tmp_path, monkeypatch, capfdbinary, lambda snapshot: during.append(modes()))

    assert (answer, chowned, during, modes()) == ((0, []), [], [before], before)

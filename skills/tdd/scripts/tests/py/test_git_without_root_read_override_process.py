"""The git that test_verify_process.py's git_without_root_read_override puts on PATH, started for real."""
import os
import shlex
import shutil
import subprocess

import pytest

from stub_script import write_stub
from test_verify_process import git_without_root_read_override


def unsearchable_to_a_stub_setpriv(tmp_path, monkeypatch, shim_dir):
    stub = tmp_path / "stub-bin" / "setpriv"
    stub.parent.mkdir()
    write_stub(stub, 'chmod a-x %s\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n'
               % shlex.quote(str(shim_dir)))
    monkeypatch.setenv("PATH", "%s%s%s" % (stub.parent, os.pathsep, os.environ["PATH"]))
    monkeypatch.setattr(os, "getuid", lambda: 0)


def under_a_directory_of_uid_1000(tmp_path, monkeypatch, shim_dir):
    os.chown(shim_dir.parent, 1000, 1000)
    shim_dir.parent.chmod(0o700)


@pytest.mark.process("a real git started through setpriv, or a stub of it, past a shim directory it cannot search")
@pytest.mark.parametrize("arrange", [
    unsearchable_to_a_stub_setpriv,
    pytest.param(under_a_directory_of_uid_1000,
                 marks=pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown and drop capabilities")),
])
def test_the_git_without_root_read_override_starts_when_it_cannot_search_the_git_shim_directory_issue_6051(
        arrange, tmp_path, monkeypatch):
    shim_dir = tmp_path / "locked" / "git-shim"
    shim_dir.mkdir(parents=True)
    (shim_dir / "git").symlink_to(os.path.realpath(shutil.which("git")))
    monkeypatch.setenv("PATH", "%s%s%s" % (shim_dir, os.pathsep, os.environ["PATH"]))
    arrange(tmp_path, monkeypatch, shim_dir)
    git_without_root_read_override(tmp_path, monkeypatch)

    try:
        started = subprocess.run(["git", "--version"], capture_output=True, text=True)
    finally:
        if shim_dir.parent.stat().st_uid == os.geteuid():
            shim_dir.chmod(0o755)

    assert (started.returncode, started.stdout[:12]) == (0, "git version "), started.stderr


def through_a_recording_stub_setpriv(tmp_path, monkeypatch, shim_dir):
    stub = tmp_path / "stub-bin" / "setpriv"
    stub.parent.mkdir()
    record = tmp_path / "setpriv-args"
    write_stub(stub, 'echo "$1" > %s\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n'
               % shlex.quote(str(record)))
    monkeypatch.setenv("PATH", "%s%s%s" % (stub.parent, os.pathsep, os.environ["PATH"]))
    monkeypatch.setattr(os, "getuid", lambda: 0)
    return record


@pytest.mark.process("a real git, started through setpriv or a stub of it, reading a mode-000 file")
@pytest.mark.parametrize("arrange", [
    pytest.param(through_a_recording_stub_setpriv,
                 marks=pytest.mark.skipif(os.geteuid() == 0, reason="a stub setpriv drops no capability of uid 0")),
    pytest.param(under_a_directory_of_uid_1000,
                 marks=pytest.mark.skipif(os.geteuid() != 0, reason="only uid 0 can chown and drop capabilities")),
])
def test_the_git_without_root_read_override_cannot_read_a_mode_000_file_issue_6051(arrange, tmp_path, monkeypatch):
    shim_dir = tmp_path / "locked" / "git-shim"
    shim_dir.mkdir(parents=True)
    (shim_dir / "git").symlink_to(os.path.realpath(shutil.which("git")))
    monkeypatch.setenv("PATH", "%s%s%s" % (shim_dir, os.pathsep, os.environ["PATH"]))
    record = arrange(tmp_path, monkeypatch, shim_dir)
    git_without_root_read_override(tmp_path, monkeypatch)
    unreadable = tmp_path / "unreadable"
    unreadable.write_text("only the read override opens this\n")
    subprocess.run(["chmod", "000", str(unreadable)], check=True)

    read = subprocess.run(["git", "hash-object", "--", str(unreadable)], cwd=tmp_path, capture_output=True, text=True)

    if record:
        assert record.read_text() == "--bounding-set=-dac_override,-dac_read_search\n"
    assert (read.returncode != 0, read.stdout, "Permission denied" in read.stderr) == (True, "", True), read.stderr

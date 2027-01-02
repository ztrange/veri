"""Cases for the tree and HEAD a killed-stuck verdict's retry starts from."""
import importlib
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from supervise_process_support import work_tree_hashes_to_tree  # noqa: F401

MUTATING_VERDICT_STUB = """#!/bin/sh
if [ ! -e %(hung)s ]; then
  cp app.py app.py.orig
  echo 'VALUE = 2' >app.py
  git -c user.name=t -c user.email=t@t commit -qm mutant app.py
  touch %(hung)s
  exec sleep 60
fi
cat app.py >%(seen)s/content
ls app.py* >%(seen)s/files
git rev-parse HEAD >%(seen)s/head
"""


@pytest.mark.process("supervise.sh and git run for real: a verdict command commits a mutant, leaves its .orig, is killed at its timeout and is retried")
@pytest.mark.timeout(60)
@pytest.mark.parametrize("name", ["verdict-branch", "verify-branch"])
def test_the_retry_of_a_killed_stuck_verdict_starts_from_the_first_attempts_tree_and_head_6272(tmp_path, name):
    work, seen, hung = tmp_path / "work", tmp_path / "seen", tmp_path / "hung"
    work.mkdir()
    seen.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    (work / "app.py").write_text("VALUE = 1\n")
    (work / ".gitignore").write_text(".tdd/\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True, text=True).stdout
    stub = tmp_path / "verdict"
    stub.write_text(MUTATING_VERDICT_STUB % {"hung": hung, "seen": seen})
    stub.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(f"#!/bin/sh\ntest -e {hung} && echo 1000 || echo 0\n")
    clock.chmod(0o755)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), name, str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "60", "VERI_HEARTBEAT": "600",
                              "VERI_AWAKE_CLOCK": str(clock), "VERI_ISSUE": "6272", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode, "retry 1/1 after killed-stuck" in ran.stderr,
            *((seen / name).read_text() for name in ("content", "files", "head"))) == (
        0, True, "VALUE = 1\n", "app.py\n", head), ran.stderr


UNREADABLE_LEAVING_VERDICT_STUB = """#!/bin/sh
if [ ! -e %(hung)s ]; then
  cp app.py app.py.orig
  chmod 000 app.py.orig
  echo 'VALUE = 2' >app.py
  touch %(hung)s
  exec sleep 60
fi
cat app.py >%(seen)s/content
ls app.py* >%(seen)s/files
"""


@pytest.mark.process("supervise.sh and git run for real: a verdict command edits a file, leaves an unreadable .orig, is killed at its timeout and is retried")
@pytest.mark.timeout(60)
def test_the_retry_of_a_killed_stuck_verdict_that_left_an_unreadable_file_starts_from_the_first_attempts_tree_6272(
        tmp_path, monkeypatch):
    importlib.import_module("test_verify_process").git_without_root_read_override(tmp_path, monkeypatch)
    work, seen, hung = tmp_path / "work", tmp_path / "seen", tmp_path / "hung"
    work.mkdir()
    seen.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    (work / "app.py").write_text("VALUE = 1\n")
    (work / ".gitignore").write_text(".tdd/\n")
    subprocess.run(["git", "add", "."], cwd=work, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base"],
                   cwd=work, check=True)
    stub = tmp_path / "verdict"
    stub.write_text(UNREADABLE_LEAVING_VERDICT_STUB % {"hung": hung, "seen": seen})
    stub.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(f"#!/bin/sh\ntest -e {hung} && echo 1000 || echo 0\n")
    clock.chmod(0o755)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-branch", str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.environ["PATH"], "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "60", "VERI_HEARTBEAT": "600",
                              "VERI_AWAKE_CLOCK": str(clock), "VERI_ISSUE": "6272", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode, "retry 1/1 after killed-stuck" in ran.stderr,
            *((seen / name).read_text() for name in ("content", "files"))) == (
        0, True, "VALUE = 1\n", "app.py\n"), ran.stderr


HEAD_LOCKING_VERDICT_STUB = """#!/bin/sh
if [ ! -e %(hung)s ]; then
  echo 'VALUE = 2' >app.py
  git -c user.name=t -c user.email=t@t commit -qm mutant app.py
  touch .git/refs/heads/main.lock
  touch %(hung)s
  exec sleep 60
fi
touch %(again)s
"""


@pytest.mark.process("supervise.sh and git run for real: a verdict command commits a mutant, locks its branch ref and is killed at its timeout")
@pytest.mark.timeout(60)
def test_a_killed_stuck_verdict_whose_moved_head_cannot_be_put_back_is_not_retried_and_exits_2_6272(tmp_path):
    work, hung, again = tmp_path / "work", tmp_path / "hung", tmp_path / "again"
    work.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=work, check=True)
    (work / "app.py").write_text("VALUE = 1\n")
    (work / ".gitignore").write_text(".tdd/\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    stub = tmp_path / "verdict"
    stub.write_text(HEAD_LOCKING_VERDICT_STUB % {"hung": hung, "again": again})
    stub.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(f"#!/bin/sh\ntest -e {hung} && echo 1000 || echo 0\n")
    clock.chmod(0o755)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-branch", str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "60", "VERI_HEARTBEAT": "600",
                              "VERI_AWAKE_CLOCK": str(clock), "VERI_ISSUE": "6272", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})
    head_lines = [line for line in ran.stderr.splitlines()
                  if line.startswith("supervise[verdict-branch]:") and "HEAD" in line]
    exit_file = work / ".tdd" / "verdict-branch.exit"

    assert (again.exists(), ran.returncode, exit_file.read_text(), len(head_lines)) == (
        False, 2, "2\n", 1), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a verdict command edits a tracked file, writes an untracked one and ends by itself")
@pytest.mark.timeout(60)
def test_a_verdict_that_ends_by_itself_leaves_the_tree_as_it_left_it_6272(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    (work / "app.py").write_text("VALUE = 1\n")
    (work / ".gitignore").write_text(".tdd/\n")
    subprocess.run(["git", "add", "."], cwd=work, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base"],
                   cwd=work, check=True)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-branch",
                          "sh", "-c", "echo 'VALUE = 2' >app.py; echo note >notes.txt"],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_ISSUE": "6272", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    left = [(work / name).read_text() if (work / name).exists() else None for name in ("app.py", "notes.txt")]
    assert (ran.returncode, left) == (0, ["VALUE = 2\n", "note\n"]), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a verdict command commits a mutant, leaves its .orig and is killed at its timeout with no retry left")
@pytest.mark.timeout(60)
def test_the_last_killed_stuck_attempt_of_a_verdict_leaves_the_first_attempts_tree_and_head_6272(tmp_path):
    work, hung = tmp_path / "work", tmp_path / "hung"
    work.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    (work / "app.py").write_text("VALUE = 1\n")
    (work / ".gitignore").write_text(".tdd/\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True, text=True).stdout
    stub = tmp_path / "verdict"
    stub.write_text(MUTATING_VERDICT_STUB % {"hung": hung, "seen": tmp_path})
    stub.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(f"#!/bin/sh\ntest -e {hung} && echo 1000 || echo 0\n")
    clock.chmod(0o755)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-branch", str(stub)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "60", "VERI_HEARTBEAT": "600",
                              "VERI_AWAKE_CLOCK": str(clock), "VERI_ISSUE": "6272", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    left = (ran.returncode, (work / "app.py").read_text(), sorted(p.name for p in work.glob("app.py*")),
            subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True, text=True).stdout)
    assert left == (2, "VALUE = 1\n", ["app.py"], head), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a develop-green command edits a tracked file, writes an untracked one and is killed at its timeout with no retry left")
@pytest.mark.timeout(60)
def test_the_last_killed_stuck_attempt_of_another_leaf_leaves_the_tree_as_it_left_it_6272(tmp_path):
    work, hung = tmp_path / "work", tmp_path / "hung"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    (work / "app.py").write_text("VALUE = 1\n")
    (work / ".gitignore").write_text(".tdd/\n")
    subprocess.run(["git", "add", "."], cwd=work, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base"],
                   cwd=work, check=True)
    clock = tmp_path / "awake-clock"
    clock.write_text(f"#!/bin/sh\ntest -e {hung} && echo 1000 || echo 0\n")
    clock.chmod(0o755)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-green", "sh", "-c",
                          'echo "VALUE = 2" >app.py; echo note >notes.txt; touch "$1"; exec sleep 60', "sh", str(hung)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "60", "VERI_HEARTBEAT": "600",
                              "VERI_AWAKE_CLOCK": str(clock), "VERI_ISSUE": "6272", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    left = [(work / name).read_text() if (work / name).exists() else None for name in ("app.py", "notes.txt")]
    assert (ran.returncode, "killed-stuck — hard timeout 60s exceeded" in ran.stderr, left) == (
        2, True, ["VALUE = 2\n", "note\n"]), ran.stderr

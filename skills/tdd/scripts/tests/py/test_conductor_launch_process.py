"""The conductor launcher as its own process: what its exit waits for."""
import os
import pathlib
import subprocess
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]

CONDUCTOR = """
import importlib, json, os, pathlib, sys, threading

scripts, blocked_on = sys.argv[1:]
sys.path[:0] = [scripts + "/veri", scripts]
import conductor_launch as launching
import entry

launching.prepare_environment = lambda env, issue: None
launching.tunables.claude_bin = lambda: "claude"
launching.run_mirror.state_labels = lambda event, issue: None
launching.TURN_WAIT_SECONDS = 0.05


def block():
    pathlib.Path("blocked").touch()
    threading.Event().wait(2)
    pathlib.Path("unblocked").touch()


append_once = launching.journal_files.append_once


def append_once_that_can_block(path, data):
    if blocked_on == "write" and b'"conductor-turn"' in data:
        block()
    append_once(path, data)


launching.journal_files.append_once = append_once_that_can_block
importlib.import_module("run_records").push = lambda top, issue: block() if blocked_on == "publish" else None


def claude_that_exits_3(issue, relaying, recorded_write, **streams):
    message = {"id": "msg_1", "model": "claude-opus-5-5", "content": [], "usage": {"input_tokens": 100000, "output_tokens": 10000}}
    os.write(1, json.dumps({"type": "assistant", "session_id": "4d1a", "message": message}).encode() + b"\\n")
    return 3


launching.launch_claude = claude_that_exits_3
entry.run(lambda argv: launching.conduct(b"the prompt", "4242", {}), [])
"""


@pytest.mark.process("the interpreter's exit")
@pytest.mark.parametrize("blocked_on", ["write", "publish"])
def test_6604_the_conductor_process_exits_with_the_conductors_code_while_a_turn_line_is_still_blocked(
        tmp_path, blocked_on):
    git_dir = tmp_path / ".tdd" / "wt" / "4242" / ".git"
    git_dir.mkdir(parents=True)
    (git_dir.parent / ".tdd").mkdir()
    (git_dir / "HEAD").write_text("ref: refs/heads/tdd/4242-slug\n")
    (tmp_path / ".git").mkdir()
    for config in (git_dir / "config", tmp_path / ".git" / "config"):
        config.write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    env = {**os.environ, "VERI_HOME": str(tmp_path / "home"), "VERI_RUN_RECORDS_INTERVAL": "60"}

    ran = subprocess.run([sys.executable, "-c", CONDUCTOR, str(SCRIPTS), blocked_on], cwd=tmp_path, env=env,
                         capture_output=True, timeout=30)

    assert (ran.returncode, (tmp_path / "blocked").exists(), (tmp_path / "unblocked").exists()) == (3, True, False)

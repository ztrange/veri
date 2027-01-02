"""Helpers the in-process cases for veri/supervise.py share."""
import importlib
import os

import pytest
from veri import launch_gates, leaf_watch

import process_fakes

SET_BY_CLEAN_ENV = set()


REAL_WORK_TREE_HASH = importlib.import_module("frozen_record").work_tree_hash


@pytest.fixture(autouse=True)
def work_tree_hashes_to_tree(monkeypatch):
    """A directory that is no git repository hashes to "tree"; a repository, as it really does."""
    for name in ("frozen_record", "tests_frozen_check_earlier"):
        monkeypatch.setattr(importlib.import_module(name), "work_tree_hash",
                            lambda: REAL_WORK_TREE_HASH() if os.path.isdir(".git") else "tree")


def clean_env(monkeypatch, **env):
    """No VERI_* variable but the ones given."""
    for key in list(os.environ):
        if key in SET_BY_CLEAN_ENV:
            monkeypatch.delenv(key)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
        SET_BY_CLEAN_ENV.add(key)


def leaf_launched(monkeypatch, fake_processes, table, on_launch=lambda: None):
    """Installs `table` on fake_processes with the leaf's launch (`sh -c ...`) answered as a child that never ends by
    itself, its `wait` returning 0; `on_launch()` runs as the leaf starts."""
    def launch(line, **_):
        on_launch()
        return process_fakes.HANGS

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    return fake_processes.answers({**table, "sh -c": launch}, default=(0, "", ""))


def marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, marker_text, on_kill=lambda: None,
                   started=None, rewrite=False, log_text=None):
    """`supervise.sh develop-red` under a 600 s hard timeout, 30 s per poll, over a leaf that writes `marker_text` (none
    when None) to its lock-wait marker at launch and finishes 630 s in, so only a lock wait read as live lets it finish:
    (exit code, stderr's last line). Pid 4343 answers `kill 0` (after `on_kill` runs) and its start time reads as
    `started`, or cannot be read when `started` is None. With `rewrite`, the marker's second read is followed by
    another marker naming pid 0 renamed over it."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="0")
    marker = tmp_path / "wait"
    clock = {"t": 1000}

    def launched():
        if marker_text is not None:
            marker.write_text(marker_text)
        if log_text is not None:
            (tmp_path / ".tdd" / "develop-red.log").write_text(log_text)

    leaf_launched(monkeypatch, fake_processes, {}, launched)

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 1630:
            (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    def kill(pid, sig):
        if sig == 0 and pid == 4343:
            on_kill()
        elif sig == 0:
            raise ProcessLookupError(pid)

    real_open, opened = open, []

    def open_then_rewrite(file, *args, **kwargs):
        handle = real_open(file, *args, **kwargs)
        opened.append(str(file)) if str(file) == str(marker) else None
        if rewrite and opened == [str(marker)] * 2:
            (tmp_path / "next").write_text("0\n")
            os.replace(tmp_path / "next", marker)
        return handle

    pid_file = importlib.import_module("veri.pid_file")
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr("builtins.open", open_then_rewrite)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda field, pid: started if (field, int(pid)) == ("lstart", 4343) else None)
    monkeypatch.setattr(pid_file, "caller_start", lambda pid: started if int(pid) == 4343 else None)
    code, _, err = run_cli(supervise, ["develop-red", "true"], env={"PYTEST_LEG_LOCK_WAIT_MARKER": str(marker)},
                           cwd=tmp_path)
    return code, err.splitlines()[-1]


HARD_TIMEOUT = (2, "supervise[develop-red]: killed-stuck — hard timeout 600s exceeded")


def a_launch(supervise, tmp_path, **fields):
    """A Launch of the leaf `exp-leaf` with every file under `tmp_path`; `fields` replace any of them."""
    return launch_gates.Launch(**{
        "name": "exp-leaf", "cmd": ["leaf", "--flag", "a b"], "role": "", "model": "",
        "leaf_env": {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")},
        "log": str(tmp_path / "leaf.log"), "rcfile": str(tmp_path / "leaf.rc"),
        "exitfile": str(tmp_path / "leaf.exit"), "ownerfile": str(tmp_path / "leaf.owner"), "retries": "0",
        "watch": leaf_watch.Watch(False, "100", "180", "1", 0.0), **fields})

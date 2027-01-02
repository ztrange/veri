"""In-process cases for veri/supervise.py: the VERI_LEAF_DEADLINE each attempt's leaf gets."""
import importlib
import os

import pytest
from supervise_unit_support import (
    clean_env,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import launch_gates, leaf_watch

import process_fakes


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


@pytest.mark.parametrize(("name", "outer", "deadlines"), [
    ("develop-red", None, ["1600", "2200"]),
    ("develop-red", "9999", ["1600", "2200"]),
    ("develop-red", "", ["1600", "2200"]),
    ("develop-red", "soon", ["1600", "2200"]),
    ("verify-final", None, ["1600", "2800"]),
], ids=["unset", "later", "empty", "soon", "verifier-unset"])
def test_each_attempts_leaf_gets_in_veri_leaf_deadline_the_awake_second_its_own_hard_timeout_ends_it_6584(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, name, outer, deadlines):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    monkeypatch.delenv("VERI_LEAF_DEADLINE", raising=False)
    if outer is not None:
        monkeypatch.setenv("VERI_LEAF_DEADLINE", outer)
    clock, given = {"t": 1000}, []

    def launch(line, env=None, **_):
        given.append(env.get("VERI_LEAF_DEADLINE"))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, [name, "true"], cwd=tmp_path)

    assert (code, given) == (2, deadlines)


@pytest.mark.parametrize(("outer", "deadlines"), [
    ("1300", ["1300", "1300"]),
    ("1900", ["1600", "1900"]),
], ids=["earlier-than-both", "between"])
def test_each_attempts_leaf_gets_the_supervisors_own_earlier_veri_leaf_deadline_6584(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, outer, deadlines):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    monkeypatch.setenv("VERI_LEAF_DEADLINE", outer)
    clock, given = {"t": 1000}, []

    def launch(line, env=None, **_):
        given.append(env.get("VERI_LEAF_DEADLINE"))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert (code, given) == (2, deadlines)


def test_a_supervisors_own_veri_leaf_deadline_of_zero_is_the_earlier_time_each_attempts_leaf_gets_6584(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    monkeypatch.setenv("VERI_LEAF_DEADLINE", "0")
    clock, given = {"t": 1000}, []

    def launch(line, env=None, **_):
        given.append(env.get("VERI_LEAF_DEADLINE"))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert (code, given) == (2, ["0", "0"])

"""In-process cases for veri/supervise.py: the limit a killed leaf's retry runs under."""
import importlib
import os
import signal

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


def test_a_developer_leaf_killed_at_the_hard_timeout_is_retried_under_the_original_limit_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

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
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert (code, [limit for limit, _ in limits], lived) == (2, ["600", "600"], [600, 600])


@pytest.mark.parametrize("name", ["verdict-final", "verify-final"])
def test_a_verifier_killed_at_the_hard_timeout_is_retried_under_twice_the_original_limit_and_never_four_times_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, name):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="2")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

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
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, [name, "true"], cwd=tmp_path)

    assert (code, [limit for limit, _ in limits], lived) == (2, ["600", "1200", "1200"], [600, 1200, 1200])


def test_a_killed_stuck_verdict_on_a_tree_that_cannot_be_snapshotted_is_still_retried_records_exit_2_and_restores_nothing_6272(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "app.py").write_text("first\n")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.delenv("VERI_STEP", raising=False)
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    clock, attempts = {"t": 1000}, []

    def launch(line, **_):
        attempts.append(line)
        (tmp_path / "app.py").write_text("mutant\n")
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 600

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise.leaf_tree_guard, "snapshot",
                        lambda: supervise.leaf_tree_guard.Unreadable("Permission denied"))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, ["verdict-final", "true"], cwd=tmp_path)

    assert (code, len(attempts), (tmp_path / ".tdd" / "verdict-final.exit").read_text(),
            (tmp_path / "app.py").read_text()) == (2, 2, "2\n", "mutant\n")


@pytest.mark.parametrize("heartbeat, tool_idle", [("100", "100000"), ("100000", "100")], ids=["silence", "idle"])
def test_a_verifier_leaf_killed_for_silence_or_idleness_is_retried_under_the_original_limit_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, heartbeat, tool_idle):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT=heartbeat, VERI_TOOL_IDLE=tool_idle,
              VERI_STUCK_RETRIES="1")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

    def pause(_poll):
        clock["t"] += 30

    def progress(*_):
        return clock["t"] if len(limits) > 1 else 0

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch, "mtime_of", progress)
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", progress)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, ["verify-final", "true"], cwd=tmp_path)

    assert (code, [limit for limit, _ in limits], lived) == (2, ["600", "600"], [120, 600])


def test_a_verifier_leafs_second_retry_after_a_hard_timeout_then_a_silence_kill_is_under_the_original_limit_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="2")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

    def pause(_poll):
        clock["t"] += 30

    def progress(*_):
        return 0 if len(limits) == 2 else clock["t"]

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch, "mtime_of", progress)
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", progress)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, ["verify-final", "true"], cwd=tmp_path)

    assert (code, len(limits), lived, limits[-1][0]) == (2, 3, [600, 120, 600], "600")


@pytest.mark.parametrize("source, limit", [("environment", 600), ("pin", 600), ("default", 900)],
                         ids=["environment", "pin", "default"])
def test_a_verifier_needing_one_and_a_half_limits_returns_its_verdict_on_a_retry_holding_twice_the_limit_from_each_source_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, source, limit):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.delenv("VERI_STEP", raising=False)
    clean_env(monkeypatch, VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000", VERI_STUCK_RETRIES="1")
    if source == "environment":
        monkeypatch.setenv("VERI_TIMEOUT", str(limit))
    if source == "pin":
        monkeypatch.setenv("VERI_ISSUE", "6244")
        (tmp_path / ".tdd" / "issue-6244-timeout").write_text(f"{limit}\n")
    clock, attempts, needed = {"t": 1000}, [], limit * 3 // 2

    def launch(line, env=None, **_):
        attempts.append((env.get("VERI_TIMEOUT"), clock["t"]))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30
        held, started = attempts[-1]
        inner_limit = int(held or limit)
        lived, finished = clock["t"] - started, inner_limit >= needed
        if (finished and lived >= needed) or lived > inner_limit and not finished:
            (tmp_path / ".tdd" / "verdict-final.log").write_text("VERDICT: PASS\n" if finished else "")
            (tmp_path / ".tdd" / "verdict-final.rc").write_text("0\n" if finished else "2\n")

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(launch_gates, "answered",
                        lambda *args: str(tmp_path) if args[-1] == "--show-toplevel" else None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, out, _ = run_cli(supervise, ["verdict-final", "true"], cwd=tmp_path)

    assert (code, out, [held for held, _ in attempts][1:]) == (0, "VERDICT: PASS\n", [str(2 * limit)])

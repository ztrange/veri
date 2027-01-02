"""In-process cases for veri/supervise.py: the descendants signalled when a leaf is killed."""
import importlib
import os

import pytest
from supervise_unit_support import (
    clean_env,
    leaf_launched,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import launch_gates, leaf_watch


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


STARTED = "Mon Dec  7 10:00:00 2026"


def killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes, tree=(), starts=(), alive=None,
                     dies_on=None, refuses=(), during_pause=None):
    """`supervise.sh develop-red` under a 600 s hard timeout over a leaf (pid 4242) that never ends: the signals sent,
    in order, as (call, pid, signal). `ps` answers `tree` (pid/ppid rows) and `starts` (pid/ppid/pgid/lstart rows);
    a pid in `dies_on` leaves `alive` when it gets that signal; a pid in `refuses` raises PermissionError.
    `during_pause(handlers)` runs at the second poll with the handlers installed for signals."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="0")
    leaf_launched(monkeypatch, fake_processes, {
        "ps -A -o pid=,ppid=,pgid=,lstart=": (0, "".join(f"{row}\n" for row in starts), ""),
        "ps -A -o pid=,ppid=": (0, "".join(f"{row}\n" for row in tree), ""),
    })
    clock, sent, handlers, alive, dies_on = {"t": 1000}, [], {}, alive or {}, dies_on or {}

    def pause(_poll):
        clock["t"] += 30
        if during_pause and clock["t"] == 1060:
            during_pause(handlers)

    def kill(pid, sig):
        if sig == 0:
            raise ProcessLookupError(pid)
        if pid in refuses:
            raise PermissionError(1, "Operation not permitted")
        sent.append(("kill", pid, sig))
        if dies_on.get(pid) == sig:
            alive.pop(pid)

    def leave(code):
        raise SystemExit(code)

    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(importlib.import_module("process_tree"), "same_start", lambda started, pid: alive.get(pid) == started)
    monkeypatch.setattr(supervise.signal, "signal", lambda sig, handler: handlers.__setitem__(sig, handler))
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda pid, sig: sent.append(("killpg", pid, sig)))
    monkeypatch.setattr(os, "_exit", leave)
    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)
    return code, sent


TERM, KILL = 15, 9


@pytest.mark.parametrize("refuses, signalled", [
    ((), [11, 12]),
    ((11,), [12]),
], ids=["all-signalled", "one-refuses"])
def test_a_killed_stuck_leaf_has_every_descendant_by_ancestry_and_never_an_unrelated_pid_signalled_before_its_group_even_when_one_refuses_5408(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, refuses, signalled):
    tree = ["4242     1", "  11  4242", "  12    11", "  13     1", "  14    13"]

    code, sent = killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes, tree=tree,
                                  refuses=refuses)

    def one_round(sig):
        return [("kill", pid, sig) for pid in signalled] + [("killpg", 4242, sig)]

    assert (code, sent) == (2, one_round(TERM) + one_round(KILL))


@pytest.mark.parametrize("alive, dies_on, signalled", [
    ({21: STARTED, 22: "Tue Dec  8 09:00:00 2026"}, {21: TERM}, [("kill", 21, TERM)]),
    ({41: STARTED, 42: STARTED}, {42: TERM, 41: KILL},
     [("kill", 41, TERM), ("kill", 42, TERM), ("kill", 41, KILL)]),
], ids=["recycled-pid-spared", "sigkill-for-a-survivor"])
def test_a_killed_stuck_leaf_ends_the_descendants_it_saw_outside_its_group_by_sigterm_then_sigkill_never_a_recycled_pid_5408(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, alive, dies_on, signalled):
    starts = [f" {pid} 4242 9999 {STARTED}" for pid in alive]

    code, sent = killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes, starts=starts,
                                  alive=dict(alive), dies_on=dies_on)

    assert (code, sent) == (2, [("killpg", 4242, TERM), ("killpg", 4242, KILL)] + signalled)


def test_a_signal_to_the_supervisor_kills_the_leaf_tree_then_ends_the_descendants_it_saw_5408(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def signal_supervisor(handlers):
        handlers[supervise.signal.SIGTERM](supervise.signal.SIGTERM, None)

    code, sent = killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes,
                                  starts=[f" 31 4242 9999 {STARTED}"], alive={31: STARTED}, dies_on={31: TERM},
                                  during_pause=signal_supervisor)

    assert (code, sent) == (2, [("killpg", 4242, TERM), ("killpg", 4242, KILL), ("kill", 31, TERM)])

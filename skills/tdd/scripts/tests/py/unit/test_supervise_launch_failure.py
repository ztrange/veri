"""A signal reaching the supervisor while a leaf launches is held until the leaf exists; one after a launch that
failed is not (#3771, #4303)."""
import importlib
import os
import subprocess

import pytest
from veri import leaf_watch, supervise


def test_signals_arriving_during_launch_are_held_then_kill_the_leaf_and_exit_2(tmp_path, monkeypatch, fake_processes):
    import signal

    monkeypatch.chdir(tmp_path)
    for key in [k for k in os.environ if k.startswith("VERI_")]:
        monkeypatch.delenv(key)
    monkeypatch.setenv("VERI_TIMEOUT", "900")
    monkeypatch.setattr(importlib.import_module("process_tree"), "captured", lambda *args: subprocess.CompletedProcess(list(args), 128, "", ""))
    killed = trapped_exits(monkeypatch)
    killed_during_launch = []

    def launching(_line, **_kwargs):
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        signal.getsignal(signal.SIGHUP)(signal.SIGHUP, None)
        killed_during_launch.extend(killed)
        return 0, "", ""

    launched = fake_processes.answers({"": launching, "ps": (0, "", ""), "pgrep": (0, "", "")})
    saved = {sig: signal.getsignal(sig) for sig in supervise.TRAPPED}
    try:
        with pytest.raises(Exited) as raised:
            supervise.main(["develop-x", "true"])
    finally:
        for sig, handler in saved.items():
            signal.signal(sig, handler)

    assert killed_during_launch == []
    assert len(launched.popens) == 1
    assert killed and {group for group, _sig in killed} == {launched.popens[0].pid}
    assert killed[0] == (launched.popens[0].pid, signal.SIGTERM)
    assert raised.value.args == (2,)
    assert (tmp_path / ".tdd" / "develop-x.exit").read_text().strip() == "2"


class Exited(BaseException):
    pass


def trapped_exits(monkeypatch):
    """The trap's group kills recorded and its os._exit raised as Exited, with the wall and awake clocks frozen."""
    monkeypatch.setattr(supervise, "now", lambda: "1000")
    monkeypatch.setattr(leaf_watch, "now", lambda: "1000")
    monkeypatch.setattr(supervise, "awake_seconds", lambda: 1000.0)
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: 1000.0)
    killed = []
    monkeypatch.setattr(supervise.os, "killpg", lambda group, sig: killed.append((group, sig)))

    def fake_exit(code):
        raise Exited(code)

    monkeypatch.setattr(supervise.os, "_exit", fake_exit)
    return killed


def a_launch(supervise, tmp_path):
    return supervise.Launch(name="exp-leaf", cmd=["true"], role="", model="",
                            leaf_env={"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")},
                            log=str(tmp_path / "log"), rcfile=str(tmp_path / "rc"), exitfile=str(tmp_path / "exit"),
                            ownerfile="", retries="", watch=supervise.Watch(False, "1000", "180", "1", 0.0))


def test_a_signal_after_a_failed_launch_exits_2_at_once_killing_nothing(tmp_path, monkeypatch, fake_processes):
    import signal

    killed = trapped_exits(monkeypatch)
    fake_processes.answers({"": FileNotFoundError("no sh")})
    exitfile = tmp_path / "exit"
    holder = supervise.LeafHolder()
    launch = a_launch(supervise, tmp_path)
    trap_launch = launch._replace(watch=launch.watch._replace(kill_poll=1))
    saved = {sig: signal.getsignal(sig) for sig in supervise.TRAPPED}
    try:
        supervise.trap(holder, trap_launch, set())
        with pytest.raises(FileNotFoundError):
            supervise.attempt_once(holder, launch, None)
        with pytest.raises(Exited) as raised:
            signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
    finally:
        for sig, handler in saved.items():
            signal.signal(sig, handler)

    assert (killed, raised.value.args, exitfile.read_text().strip()) == ([], (2,), "2")


def test_start_leaf_raising_leaves_the_holder_neither_launching_nor_holding_the_signal_that_arrived(
        tmp_path, monkeypatch, fake_processes):
    import signal

    trapped_exits(monkeypatch)

    def failing(_line, **_kwargs):
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        raise FileNotFoundError("no sh")

    fake_processes.answers({"": failing})
    holder = supervise.LeafHolder()
    launch = a_launch(supervise, tmp_path)
    saved = {sig: signal.getsignal(sig) for sig in supervise.TRAPPED}
    try:
        supervise.trap(holder, launch, set())
        with pytest.raises(FileNotFoundError):
            supervise.start_leaf(holder, launch, None)
    finally:
        for sig, handler in saved.items():
            signal.signal(sig, handler)

    assert (holder.launching, holder.held) == (False, None)


def test_start_leaf_given_a_holder_with_the_last_attempts_descendants_leaves_none_of_them(tmp_path, fake_processes):
    fake_processes.answers({"": (0, "", "")})
    holder = supervise.LeafHolder()
    holder.seen = {31: "started"}

    supervise.start_leaf(holder, a_launch(supervise, tmp_path), None)

    assert holder.seen == {}


def test_a_signal_during_a_retrys_launch_is_held_then_kills_only_the_new_leaf(tmp_path, monkeypatch, fake_processes):
    import signal

    killed = trapped_exits(monkeypatch)
    launches = []

    def launching(_line, **_kwargs):
        launches.append(list(killed))
        if len(launches) == 2:
            signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
            launches.append(list(killed))
        return 0, "", ""

    launched = fake_processes.answers({"": launching, "ps": (0, "", ""), "pgrep": (0, "", "")})
    exitfile = tmp_path / "exit"
    holder = supervise.LeafHolder()
    launch = a_launch(supervise, tmp_path)
    trap_launch = launch._replace(watch=launch.watch._replace(kill_poll=1))
    saved = {sig: signal.getsignal(sig) for sig in supervise.TRAPPED}
    try:
        supervise.trap(holder, trap_launch, set())
        first = supervise.attempt_once(holder, launch, None)
        with pytest.raises(Exited) as raised:
            supervise.attempt_once(holder, launch, None)
    finally:
        for sig, handler in saved.items():
            signal.signal(sig, handler)

    assert (first[0], launches, len(launched.popens)) == ("killed-external", [[], [], []], 2)
    assert killed and {group for group, _sig in killed} == {launched.popens[1].pid}
    assert killed[0][1] == signal.SIGTERM
    assert (raised.value.args, exitfile.read_text().strip()) == ((2,), "2")

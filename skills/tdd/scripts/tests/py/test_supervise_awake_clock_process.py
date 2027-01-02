"""Cases for supervise.sh counting awake time, not suspended time."""
import importlib
import os
import subprocess

import pytest
from veri import leaf_watch

from stub_script import write_stub
from supervise_process_support import (
    AwakeLeaf,
    Runaway,
    StubLeaf,
    as_asked,
    clean_env,
    install_awake_fakes,
    patch_clocks,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_cli_does_not_read_a_suspend_as_silence_or_runtime_a_3s_suspend_against_a_2s_heartbeat_with_the_awake_clock_set_or_unset_a_3s_suspend_past_a_2s_timeout_and_an_hour_against_the_defaults_each_ending_in_the_leafs_own_exit_3(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def sleep_through(awake_clock, heartbeat, timeout, suspended):
        work = tmp_path / f"asleep-{len(list(tmp_path.iterdir()))}"
        (work / ".tdd").mkdir(parents=True)
        clean_env(monkeypatch, VERI_STUCK_RETRIES="0", VERI_HEARTBEAT=str(heartbeat), VERI_TIMEOUT=str(timeout),
                  **({"VERI_AWAKE_CLOCK": "/fake/awake-clock"} if awake_clock else {}))
        clock = {"wall": 1000, "awake": 5000, "sleeps": 0}
        kills = []

        leaf = AwakeLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 50:
                raise AssertionError("never ended")
            clock["wall"] += 1 + (suspended if clock["sleeps"] == 1 else 0)
            clock["awake"] += 1
            if clock["sleeps"] == 2:
                (work / ".tdd" / "suspended.log").write_text("leaf: awake again\n")
                (work / ".tdd" / "suspended.rc").write_text("3\n")
                leaf.returncode = 3

        def stop(_pid, sig):
            if sig:
                kills.append(sig)
                leaf.returncode = -sig

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

        def answer(args):
            args = [str(a) for a in args]
            if args[:1] == ["/fake/awake-clock"]:
                return f"{clock['awake']}\n"
            if args[:1] == ["git"]:
                return "0123456789abcdef0123456789abcdef01234567\n"
            return ""

        install_awake_fakes(monkeypatch, clock, leaf, sleep, stop, answer)
        code, out, _ = run_cli(supervise, ["suspended", "leaf"], cwd=work)
        rc = work / ".tdd" / "suspended.rc"
        return (code, out, kills, rc.read_text() if rc.exists() else None)

    woke = (1, "leaf: awake again\n", [], "3\n")
    assert [sleep_through(True, 2, 30, 3), sleep_through(False, 2, 30, 3), sleep_through(True, 30, 2, 3),
            sleep_through(True, 180, 900, 3600)] == [woke, woke, woke, woke]


def test_cli_counts_awake_time_a_leaf_silent_1s_then_3s_against_a_2s_heartbeat_and_a_noisy_one_past_a_4s_timeout_with_or_without_load_stretching_the_wall_clock_3s_survives_the_first_and_is_killed_exit_2(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def run_until_killed(name, silent, heartbeat, timeout, load):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        clean_env(monkeypatch, VERI_STUCK_RETRIES="0", VERI_HEARTBEAT=str(heartbeat), VERI_TIMEOUT=str(timeout))
        clock = {"wall": 1000, "awake": 5000, "sleeps": 0, "killed_at": None}

        leaf = AwakeLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 50:
                raise AssertionError("never ended")
            clock["wall"] += 1 + (3 if load and clock["sleeps"] == 2 else 0)
            clock["awake"] += 1

        def stop(_pid, sig):
            if sig:
                if clock["killed_at"] is None:
                    clock["killed_at"] = clock["sleeps"]
                leaf.returncode = -sig

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000" if silent else str(clock["wall"]))

        def answer(args):
            args = [str(a) for a in args]
            if args[:1] == ["git"]:
                return "0123456789abcdef0123456789abcdef01234567\n"
            return ""

        install_awake_fakes(monkeypatch, clock, leaf, sleep, stop, answer)
        code, _, err = run_cli(supervise, [name, "leaf"], cwd=work)
        return code, clock["killed_at"], [line for line in err.splitlines() if "killed-stuck" in line or "no heartbeat" in line
                                          or "hard timeout" in line]

    assert [run_until_killed("silent", True, 2, 30, False), run_until_killed("runaway", False, 30, 4, False),
            run_until_killed("loaded", False, 30, 4, True)] == [
        (2, 3, ["supervise[silent]: killed-stuck — no heartbeat for 3s (window 2s)"]),
        (2, 4, ["supervise[runaway]: killed-stuck — hard timeout 4s exceeded"]),
        (2, 4, ["supervise[loaded]: killed-stuck — hard timeout 4s exceeded"]),
    ]


def test_run_cli_reports_a_leaf_awake_2s_and_suspended_100s_as_exit_status_0_with_the_awake_seconds_as_secs_not_the_wall_seconds_neither_killed_nor_reported_early_across_the_suspended_polls(
        monkeypatch, tmp_path, supervise, run_cli, events):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    work = tmp_path / "slept"
    (work / ".tdd").mkdir(parents=True)
    clean_env(monkeypatch)
    events.refuse_event_sh()
    clock = {"wall": 1000, "awake": 5000, "sleeps": 0}
    suspended_polls, kills = [], []

    leaf = StubLeaf()

    def sleep(_):
        clock["sleeps"] += 1
        if clock["sleeps"] > 50:
            raise AssertionError("the supervisor never saw the leaf finish")
        if clock["sleeps"] == 1:
            clock["wall"] += 2
            clock["awake"] += 2
        elif clock["sleeps"] == 2:
            clock["wall"] += 100
        if clock["sleeps"] >= 2:
            suspended_polls.append(clock["sleeps"])
        if clock["sleeps"] == 4:
            (work / ".tdd" / "develop-red.rc").write_text("0\n")
            leaf.returncode = 0

    patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

    def answer(args):
        args = [str(a) for a in args]
        if "--show-toplevel" in args:
            return f"{work}\n"
        if args[:1] == ["git"]:
            return "0123456789abcdef0123456789abcdef01234567\n"
        return ""

    def run(args, *_, **kwargs):
        out = as_asked(answer(args), kwargs)
        return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

    def popen(args, *_, **kwargs):
        if list(args[:2]) == ["/bin/sh", "-c"]:
            return leaf
        raise AssertionError(f"unexpected Popen: {args}")

    monkeypatch.setattr(time, "sleep", sleep)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: clock["awake"] + 0.5)
    monkeypatch.setattr(os, "killpg", lambda pgid, sig: kills.append(sig))
    monkeypatch.setattr(os, "kill", lambda pid, sig: kills.append(sig))
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: as_asked(answer(args), k))
    monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, *a, **k).returncode)
    monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, *a, **k).returncode)
    monkeypatch.setattr(subprocess, "Popen", popen)

    code, _, err = run_cli(supervise, ["develop-red", "leaf-slept-through"], cwd=work,
                           env={"VERI_ISSUE": "486", "VERI_STEP": "1", "VERI_HEARTBEAT": "30",
                                "VERI_TIMEOUT": "30", "VERI_STUCK_RETRIES": "0"})

    exits = [r for r in events.records(work) if r["event"] == "exit"]
    assert (code, kills, [r["status"] for r in exits], [r["secs"] for r in exits],
            len(suspended_polls) >= 2, "killed-stuck" in err) == (0, [], ["0"], ["2"], True, False)


def test_main_still_kills_a_4s_quiet_leaf_by_a_1s_hard_timeout_and_by_a_1s_heartbeat_when_time_monotonic_restarts_per_process(
        monkeypatch, tmp_path, run_cli, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(time, "monotonic", lambda: 0.0)

    def watch(window):
        clean_env(monkeypatch)
        clock = {"wall": 1000, "awake": 5000, "sleeps": 0}

        leaf = StubLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 2000:
                raise Runaway()
            clock["wall"] += 1
            clock["awake"] += 1
            if clock["sleeps"] == 4:
                leaf.returncode = 0

        def killpg(pgid, sig):
            if pgid == leaf.pid and sig:
                leaf.returncode = -sig

        def kill(pid, sig):
            if pid < 0:
                return killpg(-pid, sig)
            if pid == leaf.pid and sig:
                leaf.returncode = -sig

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

        def answer(args):
            args = [str(a) for a in args]
            if args[:3] == ["git", "rev-parse", "--show-toplevel"]:
                return 0, f"{tmp_path}\n"
            if args[:1] == ["git"]:
                return 0, "0123456789abcdef0123456789abcdef01234567\n"
            return 0, ""

        def run(args, *_, **kwargs):
            code, out = answer(args)
            out = as_asked(out, kwargs)
            if code and kwargs.get("check"):
                raise subprocess.CalledProcessError(code, args, out)
            return subprocess.CompletedProcess(args, code, out, "" if isinstance(out, str) else b"")

        def check_output(args, *_, **kwargs):
            code, out = answer(args)
            if code:
                raise subprocess.CalledProcessError(code, args)
            return as_asked(out, kwargs)

        def popen(args, *_, **kwargs):
            if list(args[:2]) == ["/bin/sh", "-c"]:
                return leaf
            raise AssertionError(f"unexpected Popen: {args}")

        monkeypatch.setattr(time, "sleep", sleep)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: clock["awake"] + 0.5)
        monkeypatch.setattr(os, "killpg", killpg)
        monkeypatch.setattr(os, "kill", kill)
        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", check_output)
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, *a, **k).returncode)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, *a, check=True, **k).returncode)
        monkeypatch.setattr(subprocess, "Popen", popen)
        try:
            code, _, err = run_cli(supervise, ["develop-red", "leaf-quiet"], cwd=tmp_path,
                                   env={"VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.02",
                                        "VERI_KILL_POLL": "0.01", **window})
        except Runaway:
            return "<never ended>", []
        return code, [line for line in err.splitlines() if line.startswith("supervise[")][-1:]

    timeout = watch({"VERI_HEARTBEAT": "999", "VERI_TIMEOUT": "1"})
    heartbeat = watch({"VERI_HEARTBEAT": "1", "VERI_TIMEOUT": "999"})

    assert (timeout[0], "hard timeout" in "".join(timeout[1]),
            heartbeat[0], "no heartbeat" in "".join(heartbeat[1])) == (2, True, 2, True), (timeout, heartbeat)


@pytest.mark.process("a real clock script run as the awake and the wall clock seam command, writing to its own stderr")
def test_6584_the_stderr_of_an_awake_or_wall_clock_seam_command_is_discarded(tmp_path, monkeypatch, capfd):
    clock = tmp_path / "clock"
    write_stub(clock, "echo clock-noise >&2\necho 42\n")
    monkeypatch.setenv("VERI_AWAKE_CLOCK", str(clock))
    monkeypatch.setenv("VERI_WALL_CLOCK", str(clock))
    supervise = importlib.import_module("veri.supervise")

    readings = (supervise.awake_seconds(), leaf_watch.now())

    assert (readings, capfd.readouterr().err) == ((42, "42"), "")

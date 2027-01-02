"""Cases for supervise.sh's hard timeout and where it is settled from."""
import importlib
import os
import subprocess

import pytest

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


def test_main_fires_the_hard_timeout_on_the_awake_clock_slides_the_heartbeat_by_a_suspend_and_settles_the_timeout_from_veri_timeout_the_issue_file_or_900(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    uptime_raw = getattr(time, "CLOCK_UPTIME_RAW", time.CLOCK_MONOTONIC)

    def watch(env, step, jump=None, rc_after=None, settled=None, uptime=True):
        work = tmp_path / f"w{len(list(tmp_path.iterdir()))}"
        (work / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_STUCK_RETRIES="0", **env)
        if settled is not None:
            (work / ".tdd" / "issue-7-timeout").write_text(settled)
        if not uptime:
            monkeypatch.delattr(time, "CLOCK_UPTIME_RAW", raising=False)
        clock = {"wall": 1000, "awake": 5000, "sleeps": 0}
        clocks, awake_runs, kills = [], [], []

        leaf = StubLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 2000:
                raise Runaway()
            clock["wall"] += step + (jump if clock["sleeps"] == 3 and jump else 0)
            clock["awake"] += step
            if clock["sleeps"] == rc_after:
                (work / ".tdd" / "develop-red.rc").write_text("0\n")
                leaf.returncode = 0

        def clock_gettime(clk):
            clocks.append(clk)
            return clock["awake"] + 0.5

        monkeypatch.setattr(time, "sleep", sleep)
        monkeypatch.setattr(time, "clock_gettime", clock_gettime)

        def killpg(pgid, sig):
            kills.append((clock["wall"] - 1000, clock["awake"] - 5000, sig))
            if pgid == leaf.pid and sig:
                leaf.returncode = -sig

        def kill(pid, sig):
            if pid < 0:
                return killpg(-pid, sig)
            if pid == leaf.pid and sig:
                kills.append((clock["wall"] - 1000, clock["awake"] - 5000, sig))
                leaf.returncode = -sig

        monkeypatch.setattr(os, "killpg", killpg)
        monkeypatch.setattr(os, "kill", kill)

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

        def answer(args):
            args = [str(a) for a in args]
            if args[:1] == ["/fake/awake-clock"]:
                awake_runs.append(args)
                return 0, f"{clock['awake']}\n\n"
            if "--show-toplevel" in args:
                return 0, f"{work}\n"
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

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", check_output)
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, *a, **k).returncode)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, *a, check=True, **k).returncode)
        monkeypatch.setattr(subprocess, "Popen", popen)

        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Runaway:
            code = "<never ended>"
        except Exception as e:
            code = f"<raised {type(e).__name__}>"
        _, err = capsysbinary.readouterr()
        exitfile = work / ".tdd" / "develop-red.exit"
        return {"code": code, "kills": kills[:1], "sleeps": clock["sleeps"], "clocks": set(clocks),
                "awake_runs": len(awake_runs), "err": err.splitlines(),
                "status": [line.decode() for line in err.splitlines() if line.startswith(b"supervise[")][-1:],
                "exit": exitfile.read_bytes() if exitfile.exists() else None}

    quiet = {"VERI_HEARTBEAT": "100000"}
    term = signal.SIGTERM
    fired = [watch({**quiet, "VERI_TIMEOUT": "10"}, 1),
             watch({**quiet, "VERI_TIMEOUT": "10", "VERI_AWAKE_CLOCK": ""}, 1, uptime=False),
             watch({**quiet, "VERI_TIMEOUT": "10", "VERI_AWAKE_CLOCK": "/fake/awake-clock"}, 1),
             watch({**quiet, "VERI_TIMEOUT": "010"}, 1),
             watch({**quiet, "VERI_ISSUE": "7"}, 1, settled="010\n"),
             watch({**quiet, "VERI_ISSUE": "7"}, 100),
             watch({**quiet, "VERI_TIMEOUT": "11", "VERI_ISSUE": "7"}, 1, settled="3\n")]
    assert [(r["code"], r["kills"], r["status"], r["exit"]) for r in fired] == [
        (2, [(10, 10, term)], ["supervise[develop-red]: killed-stuck — hard timeout 10s exceeded"], b"2\n"),
        (2, [(10, 10, term)], ["supervise[develop-red]: killed-stuck — hard timeout 10s exceeded"], b"2\n"),
        (2, [(10, 10, term)], ["supervise[develop-red]: killed-stuck — hard timeout 10s exceeded"], b"2\n"),
        (2, [(10, 10, term)], ["supervise[develop-red]: killed-stuck — hard timeout 010s exceeded"], b"2\n"),
        (2, [(10, 10, term)], ["supervise[develop-red]: killed-stuck — hard timeout 010s exceeded"], b"2\n"),
        (2, [(900, 900, term)], ["supervise[develop-red]: killed-stuck — hard timeout 900s exceeded"], b"2\n"),
        (2, [(11, 11, term)], ["supervise[develop-red]: killed-stuck — hard timeout 11s exceeded"], b"2\n")]
    assert [(r["clocks"], r["awake_runs"] > 0) for r in fired[:3]] == [
        ({uptime_raw}, False), ({time.CLOCK_MONOTONIC}, False), (set(), True)]

    suspended = watch({"VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "100000"}, 1, jump=100)
    assert (suspended["code"], suspended["kills"], suspended["status"]) == (
        2, [(106, 6, term)], ["supervise[develop-red]: killed-stuck — no heartbeat for 6s (window 5s)"])

    broken = {value: watch({**quiet, "VERI_TIMEOUT": value}, 100, rc_after=3) for value in ("1.5",)}
    assert {value: (r["code"], r["kills"], r["status"], len([line for line in r["err"] if value.encode() in line]))
            for value, r in broken.items()} == {
        "1.5": (2, [], [], 1)}

    word = watch({**quiet, "VERI_TIMEOUT": "abc"}, 100)
    assert (word["code"], word["sleeps"], word["kills"], word["exit"]) == (2, 0, [], None)


def test_cli_settles_the_hard_timeout_from_veri_timeout_else_the_issue_file_from_the_worktree_root_else_900_a_leaf_busy_10s_is_killed_at_3s_or_5s_or_finishes_exit_0_954(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def busy_ten(name, issue, explicit, subdir=None, record="3\n"):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"issue-{'954' if issue else ''}-timeout").write_text(record)
        (work / "src" / "deep").mkdir(parents=True)
        env = {"VERI_STUCK_RETRIES": "0", "VERI_HEARTBEAT": "30"}
        env.update({"VERI_ISSUE": "954"} if issue else {})
        env.update({"VERI_TIMEOUT": "5"} if explicit else {})
        clean_env(monkeypatch)
        clock = {"wall": 1000, "awake": 5000, "sleeps": 0}
        leaf = AwakeLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 50:
                raise AssertionError("never ended")
            clock["wall"] += 1
            clock["awake"] += 1
            if clock["sleeps"] == 10:
                (work / ".tdd" / "busy.log").write_text("leaf: finished on its own\n")
                (work / ".tdd" / "busy.rc").write_text("0\n")
                leaf.returncode = 0

        def stop(_pid, sig):
            if sig:
                leaf.returncode = -sig

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: str(clock["wall"]))

        def answer(args):
            args = [str(a) for a in args]
            if "--show-toplevel" in args:
                return f"{work}\n"
            if args[:1] == ["git"]:
                return "0123456789abcdef0123456789abcdef01234567\n"
            return ""

        install_awake_fakes(monkeypatch, clock, leaf, sleep, stop, answer)
        code, _, err = run_cli(supervise, ["busy", "leaf"], env=env, cwd=work / (subdir or ""))
        return code, [line for line in err.splitlines() if "hard timeout" in line]

    assert [busy_ten("settled", True, False), busy_ten("unissued", False, False),
            busy_ten("subdir", True, False, subdir="src/deep"), busy_ten("explicit", True, True)] == [
        (2, ["supervise[busy]: killed-stuck — hard timeout 3s exceeded"]),
        (0, []),
        (2, ["supervise[busy]: killed-stuck — hard timeout 3s exceeded"]),
        (2, ["supervise[busy]: killed-stuck — hard timeout 5s exceeded"]),
    ]

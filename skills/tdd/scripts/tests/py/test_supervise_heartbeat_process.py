"""Cases for supervise.sh's heartbeat: a silent leaf is killed, a slow one is not."""
import importlib
import os
import pathlib
import subprocess

import pytest

from supervise_process_support import (
    REAL_LEAF_ENV,
    Runaway,
    StubLeaf,
    as_asked,
    clean_env,
    fake_clocked_leaf,
    patch_clocks,
    prepare_real_leaf,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_with_veri_heartbeat_unset_kills_a_silent_leaf_at_181s_of_silence_not_180s_sending_term_to_its_group_and_its_default_is_the_one_the_header_and_skill_md_state(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import re
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.chdir(tmp_path)
    clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_STUCK_RETRIES="0")
    here = pathlib.Path(supervise.__file__).resolve().parents[1]
    header = (here / "supervise.sh").read_text()
    skill = (here.parents[0] / "SCRIPTS.md").read_text()
    stated = [re.search(r"VERI_HEARTBEAT silence window secs \(default ([0-9]+)", header),
              re.search(r"`VERI_HEARTBEAT` \(silence window s,\s+default ([0-9]+)", skill)]
    stated = [int(m.group(1)) if m else None for m in stated]

    clock = {"wall": 1000, "sleeps": 0}

    def sleep(_):
        clock["sleeps"] += 1
        if clock["sleeps"] > 2000:
            raise Runaway()
        clock["wall"] += 1

    monkeypatch.setattr(time, "sleep", sleep)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

    leaf = StubLeaf()
    kills = []

    def killpg(pgid, sig):
        kills.append((clock["wall"], "group", pgid, sig))
        if pgid == leaf.pid:
            leaf.returncode = -sig

    def kill(pid, sig):
        if pid < 0:
            return killpg(-pid, sig)
        kills.append((clock["wall"], "pid", pid, sig))
        if pid == leaf.pid and sig:
            leaf.returncode = -sig

    monkeypatch.setattr(os, "killpg", killpg)
    monkeypatch.setattr(os, "kill", kill)

    patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

    def answer(args):
        args = [str(a) for a in args]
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

    launched = []

    def popen(args, *_, **kwargs):
        if list(args[:2]) == ["/bin/sh", "-c"]:
            launched.append(kwargs.get("process_group"))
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
    _, err = capsysbinary.readouterr()
    exitfile = tmp_path / ".tdd" / "develop-red.exit"

    assert (stated, code, launched, kills[:1],
            [line for line in err.splitlines() if line.startswith(b"supervise[")][-1:],
            exitfile.read_bytes() if exitfile.exists() else None) == (
        [180, 180], 2, [0], [(1181, "group", 4242, signal.SIGTERM)],
        ["supervise[develop-red]: killed-stuck — no heartbeat for 181s (window 180s)".encode()],
        b"2\n")


def test_main_reads_the_wall_clock_through_now_and_a_logs_mtime_through_mtime_of_and_takes_veri_heartbeat_as_bash_arithmetic(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def watch(name, heartbeat, mtime, step, rc_after=None):
        work = tmp_path / f"w{len(list(tmp_path.iterdir()))}"
        work.mkdir()
        monkeypatch.chdir(work)
        env = {"VERI_TIMEOUT": "100000", "VERI_STUCK_RETRIES": "0"}
        if heartbeat is not None:
            env["VERI_HEARTBEAT"] = heartbeat
        clean_env(monkeypatch, **env)
        clock = {"wall": 1000, "sleeps": 0}
        calls, kills = [], []

        leaf = StubLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 2000:
                raise Runaway()
            clock["wall"] += step
            if clock["sleeps"] == rc_after:
                (work / ".tdd" / f"{name}.rc").write_text("0\n")
                leaf.returncode = 0

        monkeypatch.setattr(time, "sleep", sleep)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

        def killpg(pgid, sig):
            kills.append((clock["wall"], "group", pgid, sig))
            if pgid == leaf.pid and sig:
                leaf.returncode = -sig

        def kill(pid, sig):
            if pid < 0:
                return killpg(-pid, sig)
            kills.append((clock["wall"], "pid", pid, sig))
            if pid == leaf.pid and sig:
                leaf.returncode = -sig

        monkeypatch.setattr(os, "killpg", killpg)
        monkeypatch.setattr(os, "kill", kill)

        def mtime_of(path):
            calls.append(path)
            return mtime(clock["wall"])

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), mtime_of)

        def answer(args):
            args = [str(a) for a in args]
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
            code = supervise.main([name, "leaf-hang"])
        except Runaway:
            code = "<never ended>"
        except Exception as e:
            code = f"<raised {type(e).__name__}>"
        _, err = capsysbinary.readouterr()
        exitfile = work / ".tdd" / f"{name}.exit"
        return {"code": code, "calls": calls, "kills": kills[:1], "sleeps": clock["sleeps"],
                "status": [line.decode() for line in err.splitlines() if line.startswith(b"supervise[")][-1:],
                "err": err.splitlines(),
                "exit": exitfile.read_bytes() if exitfile.exists() else None}

    term = signal.SIGTERM

    missing = watch("develop-red", "5", lambda w: str(w), 10, rc_after=4)
    changed = watch("develop-red", "5", lambda w: str(min(w, 1020)), 1)
    verdict = watch("verdict-red", "5", lambda w: "1000", 10, rc_after=3)
    octal = watch("develop-red", "010", lambda w: "1000", 1)
    assert [(r["code"], r["kills"], r["status"]) for r in (missing, changed, verdict, octal)] + [
        verdict["calls"]] == [
        (0, [], ["supervise[develop-red]: success"]),
        (2, [(1026, "group", 4242, term)], ["supervise[develop-red]: killed-stuck — no heartbeat for 6s (window 5s)"]),
        (0, [], ["supervise[verdict-red]: success"]),
        (2, [(1011, "group", 4242, term)], ["supervise[develop-red]: killed-stuck — no heartbeat for 11s (window 010s)"]),
        []]

    broken = {value: watch("develop-red", value, lambda w: "1000", 100, rc_after=3)
              for value in ("1.5",)}
    assert {value: (r["code"], r["kills"], r["status"], len([line for line in r["err"] if value.encode() in line]))
            for value, r in broken.items()} == {
        "1.5": (2, [], [], 1)}

    word = watch("develop-red", "abc", lambda w: "1000", 100)
    assert (word["code"], word["sleeps"], word["kills"], word["exit"]) == (2, 0, [], None)


def test_cli_does_not_read_a_logs_real_lag_nor_a_verdict_wrappers_silence_as_a_hung_leaf_60s_of_lag_with_1s_of_progress_against_a_5s_window_and_6s_of_inner_progress_against_a_2s_window_exit_0(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    lagging = tmp_path / "reallag"
    lagging.mkdir()
    fake_clocked_leaf(monkeypatch, lagging, "reallag", silent=False, ends_at=1010, lag=60)
    lag_code, _, lag_err = run_cli(supervise, ["reallag", "leaf"], cwd=lagging,
                                   env={"VERI_STUCK_RETRIES": "0", "VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "30"})
    wrapped = tmp_path / "quiet-wrapper"
    (wrapped / ".tdd").mkdir(parents=True)
    reason = "The test pins the criterion as observable behavior.\n"
    (wrapped / ".tdd" / "verify-red.reason").write_text(reason)
    (wrapped / ".tdd" / "verdict-red.exit").write_text("0\n")
    fake_clocked_leaf(monkeypatch, wrapped, "verdict-red", silent=True, ends_at=1006)
    wrap_code, _, wrap_err = run_cli(supervise, ["verdict-red", "leaf"], cwd=wrapped,
                                     env={"VERI_STUCK_RETRIES": "0", "VERI_HEARTBEAT": "2", "VERI_TIMEOUT": "30"})
    assert [
        (lag_code, lag_err.splitlines()[-1:], (lagging / ".tdd" / "reallag.exit").read_text()),
        (wrap_code, wrap_err.splitlines()[-1:], (wrapped / ".tdd" / "verdict-red.exit").read_text(),
         (wrapped / ".tdd" / "verify-red.reason").read_text()),
    ] == [
        (0, ["supervise[reallag]: success"], "0\n"),
        (0, ["supervise[verdict-red]: success"], "0\n", reason),
    ]


def test_cli_reports_a_leafs_outcome_through_run_cli_success_and_failure_with_its_output_a_slow_but_alive_leaf_surviving_the_heartbeat_and_the_exit_record_of_0_1_and_2(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)

    def real_leaf(name, script):
        work = prepare_real_leaf(monkeypatch, tmp_path, name)
        code, out, err = run_cli(supervise, [name, "sh", "-c", script], cwd=work, env=REAL_LEAF_ENV)
        return code, out, err.splitlines()[-1:], (work / ".tdd" / f"{name}.exit").read_bytes()

    def clocked_leaf(name, silent, ends_at):
        work = tmp_path / name
        work.mkdir()
        fake_clocked_leaf(monkeypatch, work, name, silent, ends_at)
        code, _, err = run_cli(supervise, [name, "leaf"], cwd=work,
                               env={"VERI_STUCK_RETRIES": "0", "VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "5000"})
        return code, err.splitlines()[-1:], (work / ".tdd" / f"{name}.exit").read_bytes()

    assert [
        real_leaf("ok", "echo 'leaf: did the work'; exit 0"),
        real_leaf("fail", "echo 'leaf: blew up'; exit 3"),
        clocked_leaf("develop-slow", silent=False, ends_at=1030),
        clocked_leaf("develop-hang", silent=True, ends_at=10 ** 9),
    ] == [
        (0, "leaf: did the work\n", [b"supervise[ok]: success".decode()], b"0\n"),
        (1, "leaf: blew up\n", [b"supervise[fail]: failure".decode()], b"1\n"),
        (0, [b"supervise[develop-slow]: success".decode()], b"0\n"),
        (2, [b"supervise[develop-hang]: killed-stuck \xe2\x80\x94 no heartbeat for 6s (window 5s)".decode()], b"2\n"),
    ]


def test_cli_kills_a_hung_or_runaway_leaf_stuck_on_the_default_180s_or_an_explicit_window_once_under_an_ambient_veri_stuck_retries_leaving_no_usage_event_and_exiting_and_recording_2(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch, VERI_STUCK_RETRIES="3")
    launches = []

    def killed_leaf(name, silent, **env):
        work = tmp_path / name
        work.mkdir()
        fake_clocked_leaf(monkeypatch, work, name, silent, 10 ** 9, launches)
        monkeypatch.delenv("VERI_HEARTBEAT", raising=False)
        code, _, err = run_cli(supervise, [name, "leaf"], cwd=work, env={"VERI_STUCK_RETRIES": "0", **env})
        events = work / ".tdd" / "events.jsonl"
        usage = [line for line in (events.read_text().splitlines() if events.exists() else [])
                 if json.loads(line).get("event") == "usage"]
        lines = err.splitlines()
        return (code, [line for line in lines if line.startswith(f"supervise[{name}]")],
                [line for line in lines if "retry" in line], launches.count(name), usage,
                (work / ".tdd" / f"{name}.exit").read_bytes())

    hung = killed_leaf("hung", True, VERI_HEARTBEAT="5", VERI_TIMEOUT="5000")
    runaway = killed_leaf("runaway", False, VERI_HEARTBEAT="5000", VERI_TIMEOUT="7")
    unset = killed_leaf("unset", True, VERI_TIMEOUT="5000")
    assert [hung, runaway, unset] == [
        (2, ["supervise[hung]: killed-stuck — no heartbeat for 6s (window 5s)"], [], 1, [], b"2\n"),
        (2, ["supervise[runaway]: killed-stuck — hard timeout 7s exceeded"], [], 1, [], b"2\n"),
        (2, ["supervise[unset]: killed-stuck — no heartbeat for 181s (window 180s)"], [], 1, [], b"2\n"),
    ]

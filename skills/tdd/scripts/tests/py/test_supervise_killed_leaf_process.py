"""Cases for how supervise.sh kills a leaf and what it reports for one it killed."""
import importlib
import os
import pathlib
import subprocess

import pytest

from supervise_process_support import (
    Runaway,
    StubLeaf,
    alive,
    as_asked,
    clean_env,
    fake_clocked_leaf,
    patch_clocks,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_kills_the_leaf_by_term_to_its_group_else_its_pid_then_five_reaping_polls_of_veri_kill_poll_then_kill_and_its_rounds_sleep_veri_poll_an_invalid_one_polling_without_pause(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def kill_once(env, group_raises=False, dies_on_term=False):
        work = tmp_path / f"k{len(list(tmp_path.iterdir()))}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_STUCK_RETRIES="0", VERI_HEARTBEAT="3",
                  VERI_KILL_POLL="0.25", **env)
        clock = {"wall": 1000, "dates": 0}
        events = []

        leaf = StubLeaf(on_poll=lambda: events.append(("poll",)))

        def signalled(how, target, sig):
            events.append((how, target, sig))
            if how == "group" and group_raises:
                raise ProcessLookupError(3, "No such process")
            if sig == signal.SIGKILL or (sig == signal.SIGTERM and dies_on_term):
                leaf.returncode = -sig

        def killpg(pgid, sig):
            signalled("group", pgid, sig)

        def kill(pid, sig):
            if pid < 0:
                return signalled("group", -pid, sig)
            signalled("pid", pid, sig)

        monkeypatch.setattr(os, "killpg", killpg)
        monkeypatch.setattr(os, "kill", kill)
        monkeypatch.setattr(time, "sleep", lambda secs: events.append(("sleep", float(secs))))
        monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

        def wall():
            clock["dates"] += 1
            if clock["dates"] > 2000:
                raise Runaway()
            clock["wall"] += 1
            return str(clock["wall"])

        patch_clocks(monkeypatch, wall, lambda _log: "1000")

        def answer(args):
            args = [str(a) for a in args]
            if args[:1] == ["git"]:
                return 0, "0123456789abcdef0123456789abcdef01234567\n"
            return 0, ""

        def run(args, *_, **kwargs):
            code, out = answer(args)
            out = as_asked(out, kwargs)
            return subprocess.CompletedProcess(args, code, out, "" if isinstance(out, str) else b"")

        def popen(args, *_, **kwargs):
            if list(args[:2]) == ["/bin/sh", "-c"]:
                return leaf
            raise AssertionError(f"unexpected Popen: {args}")

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: as_asked(answer(args)[1], k))
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, *a, **k).returncode)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, *a, **k).returncode)
        monkeypatch.setattr(subprocess, "Popen", popen)

        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Runaway:
            code = "<never ended>"
        except Exception as error:
            code = repr(error)
        _, err = capsysbinary.readouterr()
        first = next((i for i, e in enumerate(events) if e[0] in ("group", "pid")), len(events))
        return {
            "code": code,
            "kill": events[first:],
            "round sleeps": sorted({e[1] for e in events[:first] if e[0] == "sleep"}),
            "rounds slept": sum(1 for e in events[:first] if e[0] == "sleep"),
            "invalid lines": sum(1 for line in err.splitlines() if b"abc" in line),
            "zero signals": [e for e in events if e[0] in ("group", "pid") and e[2] == 0],
        }

    grace = [("poll",), ("sleep", 0.25)] * 5
    term, kill = signal.SIGTERM, signal.SIGKILL
    stubborn = kill_once({})
    no_group = kill_once({}, group_raises=True)
    obliging = kill_once({"VERI_POLL": "0.5"}, dies_on_term=True)
    invalid = kill_once({"VERI_POLL": "abc"})

    assert [(r["code"], r["kill"], r["round sleeps"], r["zero signals"])
            for r in (stubborn, no_group, obliging)] == [
        (2, [("group", 4242, term), *grace, ("group", 4242, kill)], [1.0], []),
        (2, [("group", 4242, term), ("pid", 4242, term), *grace, ("group", 4242, kill), ("pid", 4242, kill)],
         [1.0], []),
        (2, [("group", 4242, term), ("poll",)], [0.5], []),
    ]
    assert stubborn["rounds slept"] > 0
    assert (invalid["code"], invalid["kill"], invalid["round sleeps"], invalid["invalid lines"]) == (
        2, [("group", 4242, term), *grace, ("group", 4242, kill)], [], stubborn["rounds slept"])


def test_main_ignores_a_kill_whose_group_and_pid_signals_both_raise_and_still_ends_killed_stuck_writing_2_to_its_exit_file(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.chdir(tmp_path)
    clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_STUCK_RETRIES="0", VERI_HEARTBEAT="3",
              VERI_KILL_POLL="0.25")
    clock = {"wall": 1000, "dates": 0}

    def gone(*_):
        raise ProcessLookupError(3, "No such process")

    monkeypatch.setattr(os, "killpg", gone)
    monkeypatch.setattr(os, "kill", gone)
    monkeypatch.setattr(time, "sleep", lambda secs: None)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

    def wall():
        clock["dates"] += 1
        if clock["dates"] > 2000:
            raise Runaway()
        clock["wall"] += 1
        return str(clock["wall"])

    patch_clocks(monkeypatch, wall, lambda _log: "1000")

    def answer(args):
        args = [str(a) for a in args]
        if args[:1] == ["git"]:
            return "0123456789abcdef0123456789abcdef01234567\n"
        return ""

    def run(args, *_, **kwargs):
        out = as_asked(answer(args), kwargs)
        return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

    def popen(args, *_, **kwargs):
        if list(args[:2]) == ["/bin/sh", "-c"]:
            return StubLeaf()
        raise AssertionError(f"unexpected Popen: {args}")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: as_asked(answer(args), k))
    monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: 0)
    monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: 0)
    monkeypatch.setattr(subprocess, "Popen", popen)

    try:
        code = supervise.main(["develop-red", "leaf-hang"])
    except Runaway:
        code = "<never ended>"
    except Exception as error:
        code = repr(error)
    _, err = capsysbinary.readouterr()
    exitfile = tmp_path / ".tdd" / "develop-red.exit"

    assert (code, exitfile.read_bytes() if exitfile.exists() else None, b"Traceback" in err) == (2, b"2\n", False)


def test_main_reports_a_killed_leaf_whose_log_ends_in_a_result_record_with_the_leafs_own_outcome_appending_its_result_text_and_otherwise_stays_killed_stuck(
        monkeypatch, tmp_path, capfdbinary, supervise):
    import re
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def killed(label, log_text, **env):
        work = tmp_path / label
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_HEARTBEAT="3", VERI_KILL_POLL="0.25", **env)
        clock = {"wall": 1000, "dates": 0}
        launched, ran = [], []

        leaf = StubLeaf()

        def signalled(*_):
            leaf.returncode = -signal.SIGTERM

        monkeypatch.setattr(os, "killpg", signalled)
        monkeypatch.setattr(os, "kill", signalled)
        monkeypatch.setattr(time, "sleep", lambda secs: None)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

        def wall():
            clock["dates"] += 1
            if clock["dates"] > 2000:
                raise Runaway()
            clock["wall"] += 1
            return str(clock["wall"])

        patch_clocks(monkeypatch, wall, lambda _log: "1000")

        def answer(args):
            args = [str(a) for a in args]
            ran.append(args)
            if args[:1] == ["git"]:
                return "0123456789abcdef0123456789abcdef01234567\n"
            return ""

        def run(args, *_, **kwargs):
            out = as_asked(answer(args), kwargs)
            return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

        def popen(args, *_, **kwargs):
            if list(args[:2]) == ["/bin/sh", "-c"]:
                launched.append(list(args))
                pathlib.Path(args[4]).write_bytes(log_text)
                return leaf
            raise AssertionError(f"unexpected Popen: {args}")

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: as_asked(answer(args), k))
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args).returncode)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args).returncode)
        monkeypatch.setattr(subprocess, "Popen", popen)

        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Runaway:
            code = "<never ended>"
        except Exception as error:
            code = repr(error)
        out, err = capfdbinary.readouterr()
        log = work / ".tdd" / "develop-red.log"
        return {"code": code, "err": re.sub(r"Traceback \(most recent call last\):\n(?:  .*\n)+(\w+: .*\n)", r"harvest: \1",
                                           err.decode(errors="replace")),
                "appended": log.read_bytes()[len(log_text):] if log.exists() else None,
                "stdout is log": log.exists() and out == log.read_bytes(),
                "launches": len(launched),
                "preserved": [a for a in ran if "update-ref" in a]}

    cause = "no heartbeat for 4s (window 3s)"

    def recovered(outcome):
        return (f"supervise[develop-red]: killed after the leaf had already written its result ({cause})"
                f" — reporting the leaf's own {outcome}\nharvest-usage.sh: the closing result record in .tdd/develop-red.log carries no usage — no usage event appended for develop-red\nsupervise[develop-red]: {outcome}\n")

    stuck = ("harvest-usage.sh: no closing result record in .tdd/develop-red.log \u2014 no usage event appended"
             f" for develop-red\nsupervise[develop-red]: killed-stuck \u2014 {cause}\n")
    undecodable_stuck = ("harvest-usage.sh: .tdd/develop-red.log is not valid UTF-8 \u2014 no usage event appended"
                         f" for develop-red\nsupervise[develop-red]: killed-stuck \u2014 {cause}\n")
    may_retry_and_preserve = {"VERI_STUCK_RETRIES": "1", "VERI_ISSUE": "1073", "VERI_STEP": "24"}
    erred = killed("erred", b'chatter\n{"type":"result","is_error":true,"result":"boom"}\n',
                   **may_retry_and_preserve)
    done = killed("done", b'{"type":"result","is_error":true,"result":"early"}\n'
                          b'{"type":"result","is_error":0,"result":"VERDICT: PASS"}\n', **may_retry_and_preserve)
    no_record = killed("none", b'{"type":"assistant"}\nstill going\n', VERI_STUCK_RETRIES="0")
    undecodable = killed("undecodable", b'\xff\xfe\n{"type":"result","is_error":false,"result":"x"}\n',
                         VERI_STUCK_RETRIES="0")
    unextractable = killed("unextractable", b'{"type":"result","is_error":false,"result":5}\n',
                           **may_retry_and_preserve)

    assert [(r["code"], r["err"], r["appended"], r["stdout is log"], r["launches"], r["preserved"])
            for r in (erred, done, no_record, undecodable, unextractable)] == [
        (1, recovered("failure"), b"\nboom\n", True, 1, []),
        (0, recovered("success"), b"\nVERDICT: PASS\n", True, 1, []),
        (2, stuck, b"", True, 1, []),
        (2, undecodable_stuck, b"", True, 1, []),
        (0, recovered("success"), b"", True, 1, []),
    ]


def test_main_keeps_a_killed_leaf_whose_log_cannot_be_opened_killed_stuck_writing_2_to_its_exit_file_and_never_raising(
        monkeypatch, tmp_path, capfdbinary, supervise):
    import re
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.chdir(tmp_path)
    clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_STUCK_RETRIES="0", VERI_HEARTBEAT="3",
              VERI_KILL_POLL="0.25")
    clock = {"wall": 1000, "dates": 0}

    leaf = StubLeaf()

    def signalled(*_):
        leaf.returncode = -signal.SIGTERM

    monkeypatch.setattr(os, "killpg", signalled)
    monkeypatch.setattr(os, "kill", signalled)
    monkeypatch.setattr(time, "sleep", lambda secs: None)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

    def wall():
        clock["dates"] += 1
        if clock["dates"] > 2000:
            raise Runaway()
        clock["wall"] += 1
        return str(clock["wall"])

    patch_clocks(monkeypatch, wall, lambda _log: "1000")

    def answer(args):
        args = [str(a) for a in args]
        if args[:1] == ["git"]:
            return "0123456789abcdef0123456789abcdef01234567\n"
        return ""

    def run(args, *_, **kwargs):
        out = as_asked(answer(args), kwargs)
        return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

    def popen(args, *_, **kwargs):
        if list(args[:2]) == ["/bin/sh", "-c"]:
            log = pathlib.Path(args[4])
            log.unlink()
            log.mkdir()
            return leaf
        raise AssertionError(f"unexpected Popen: {args}")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: as_asked(answer(args), k))
    monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: 0)
    monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: 0)
    monkeypatch.setattr(subprocess, "Popen", popen)

    try:
        code = supervise.main(["develop-red", "leaf-hang"])
    except Runaway:
        code = "<never ended>"
    except Exception as error:
        code = repr(error)
    _, err = capfdbinary.readouterr()
    exitfile = tmp_path / ".tdd" / "develop-red.exit"

    err = re.sub(r"Traceback \(most recent call last\):\n(?:  .*\n)+(\w+: .*\n)", r"harvest: \1", err.decode(errors="replace"))

    assert (code, exitfile.read_bytes() if exitfile.exists() else None, err) == (
        2, b"2\n",
        "supervise[develop-red]: [Errno 21] Is a directory: '.tdd/develop-red.log'\n"
        "harvest-usage.sh: .tdd/develop-red.log is a directory \u2014 no usage event appended for develop-red\n"
        "supervise[develop-red]: killed-stuck \u2014 no heartbeat for 4s (window 3s)\n"
        "supervise[develop-red]: [Errno 21] Is a directory: '.tdd/develop-red.log'\n")


@pytest.mark.process("a real leaf tree and a supervisor with TERM ignored, killed by supervise.py's TERM then KILL to the process group (#1199)")
def test_cli_leaves_no_process_of_a_killed_leafs_group_alive_when_the_supervisor_ignores_term_or_the_leader_dies_on_term_while_the_rest_ignore_it_for_silence_or_hard_timeout(
        monkeypatch, tmp_path, supervise, run_cli):
    import re
    import signal
    import time
    real_signal = signal.signal
    clean_env(monkeypatch)
    unkilled = {}

    def settle(pid):
        for _ in range(30):
            if not alive(pid):
                return False
            time.sleep(0.1)
        os.kill(pid, signal.SIGKILL)
        return True

    def run(name, script, pids, **env):
        work = tmp_path / name
        work.mkdir()
        clock = tmp_path / f"{name}-awake-clock"
        recorded = " && ".join(f"[ -s {work / file} ]" for file in pids)
        ticks = tmp_path / f"{name}-awake-ticks"
        clock.write_text(f"#!/bin/sh\nif {recorded}; then n=$(( $(cat {ticks} 2>/dev/null || echo 0) + 5 )); "
                         f"echo $n > {ticks}; echo $n; else echo 0; fi\n")
        clock.chmod(0o755)
        code, _, err = run_cli(supervise, ["develop-red", "sh", "-c", script], cwd=work,
                               env={"VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
                                    "VERI_AWAKE_CLOCK": str(clock), **env})
        left = {}
        for file in pids:
            text = (work / file).read_text().strip() if (work / file).exists() else ""
            left[file] = settle(int(text)) if text else "never recorded"
        why = re.search(r"killed-stuck — (no heartbeat|hard timeout)", err)
        if code != 2 or "killed-stuck" not in err:
            unkilled[name] = err
        return code, (work / ".tdd" / "develop-red.exit").read_bytes(), why and why.group(1), left

    ignoring_child = "(trap '' TERM; exec sleep 60) & echo $! > child-pid; sleep 5"
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    real_signal(signal.SIGTERM, signal.SIG_IGN)
    try:
        ignored = run("term-ignored", "echo $$ > leaf-pid; exec sleep 5", ["leaf-pid"], VERI_HEARTBEAT="1", VERI_TIMEOUT="60")
    finally:
        real_signal(signal.SIGTERM, signal.SIG_DFL)
    answers = [
        ignored,
        run("silence", f"echo $$ > leaf-pid; {ignoring_child}", ["leaf-pid", "child-pid"], VERI_HEARTBEAT="1", VERI_TIMEOUT="60"),
        run("timeout", f"echo $$ > leaf-pid; {ignoring_child}", ["leaf-pid", "child-pid"], VERI_HEARTBEAT="60", VERI_TIMEOUT="1"),
    ]
    assert answers == [
        (2, b"2\n", "no heartbeat", {"leaf-pid": False}),
        (2, b"2\n", "no heartbeat", {"leaf-pid": False, "child-pid": False}),
        (2, b"2\n", "hard timeout", {"leaf-pid": False, "child-pid": False}),
    ], "".join(f"\n{name} supervise stderr:\n{err}" for name, err in unkilled.items())


def test_cli_recovers_a_killed_leaf_from_a_terminal_result_record_in_its_log_with_the_leafs_own_outcome_launched_once_its_stdout_ending_in_the_result_text_and_stays_killed_stuck_without_one(
        monkeypatch, tmp_path, supervise, run_cli):
    import re
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    launches = []

    def killed_leaf(name, log_text, retries):
        work = tmp_path / name
        work.mkdir()
        fake_clocked_leaf(monkeypatch, work, name, True, 10 ** 9)
        hanging = subprocess.Popen

        def popen(args, *a, **kwargs):
            launches.append(name)
            pathlib.Path(args[4]).write_bytes(log_text)
            return hanging(args, *a, **kwargs)

        monkeypatch.setattr(subprocess, "Popen", popen)
        env = {"VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "5000"}
        if retries is not None:
            env["VERI_STUCK_RETRIES"] = retries
        code, out, err = run_cli(supervise, [name, "leaf"], cwd=work, env=env)
        return code, out, err.splitlines()[-1:], launches.count(name), (work / ".tdd" / f"{name}.rc").exists()

    verdict = (b'{"type":"assistant","message":{"content":[]}}\n'
               b'{"type":"result","subtype":"success","is_error":false,'
               b'"result":"VERDICT: PASS\\nREASON: the new case fails on the eight checks"}\n')
    failed = b'{"type":"result","subtype":"error_during_execution","is_error":true,"result":"the suite did not finish"}\n'
    unfinished = b'{"type":"system","subtype":"init"}\n{"type":"assistant","message":{"content":[]}}\n'

    ok = killed_leaf("verify-ok", verdict, None)
    erred = killed_leaf("verify-err", failed, None)
    none = killed_leaf("verify-none", unfinished, "0")
    assert [ok[0], ok[2], ok[3], ok[4]] == [0, ["supervise[verify-ok]: success"], 1, False]
    assert [erred[0], erred[2], erred[3], erred[4]] == [1, ["supervise[verify-err]: failure"], 1, False]
    assert none[:1] == (2,) and none[2] == [
        "supervise[verify-none]: killed-stuck — no heartbeat for 6s (window 5s)"]
    assert ok[1].endswith("\nVERDICT: PASS\nREASON: the new case fails on the eight checks\n")
    assert erred[1].endswith("\nthe suite did not finish\n")
    head = []
    for line in (pathlib.Path(supervise.__file__).parents[1] / "supervise.sh").read_text().splitlines()[1:]:
        if not line.startswith("#"):
            break
        head.append(re.sub(r"^# ?", "", line))
    text = " ".join(head)
    assert re.search(r"(finish|complete)[a-z]* .{0,120}before .{0,80}(rc file|rcfile|\.rc)", text)
    assert re.search(r"kill.{0,160}not proof", text)

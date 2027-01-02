"""Cases for how supervise.sh reads its numeric settings and refuses one that is not a number."""
import importlib
import os
import subprocess

import pytest

from supervise_process_support import (
    Launched,
    Runaway,
    StubLeaf,
    as_asked,
    clean_env,
    fake_git_only,
    patch_clocks,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_refuses_a_settled_timeout_not_a_whole_number_of_seconds_and_a_kill_poll_not_a_non_negative_number_starting_nothing_but_git_and_creating_no_tdd(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    argv = ["develop-red", "true"]

    def settled(root, content):
        (root / ".tdd").mkdir(parents=True)
        (root / ".tdd" / "issue-954-timeout").write_text(content)

    for n, (content, shown) in enumerate((("", ""), ("0\n\n", "0"), ("00", "00"))):
        for env in ({"VERI_ISSUE": "954"}, {"VERI_ISSUE": "954", "VERI_TIMEOUT": ""}):
            top = tmp_path / f"top-{n}-{len(env)}"
            work = top / "sub"
            work.mkdir(parents=True)
            settled(top, content)
            monkeypatch.chdir(work)
            clean_env(monkeypatch, **env)
            calls = fake_git_only(monkeypatch, top)
            code = supervise.main(argv)
            out, err = capsysbinary.readouterr()
            assert (code, out, err, sorted(os.listdir(work)), all(c[0] == "git" for c in calls)) == (
                2, b"",
                f"supervise: {top}/.tdd/issue-954-timeout must hold a whole number of seconds >= 1: '{shown}'\n".encode(),
                [], True), (content, env)

            bare = tmp_path / f"bare-{n}-{len(env)}"
            settled(bare, content)
            monkeypatch.chdir(bare)
            calls = fake_git_only(monkeypatch, None)
            code = supervise.main(argv)
            out, err = capsysbinary.readouterr()
            assert (code, out, err, sorted(os.listdir(bare)), os.listdir(bare / ".tdd"),
                    all(c[0] == "git" for c in calls)) == (
                2, b"",
                f"supervise: .tdd/issue-954-timeout must hold a whole number of seconds >= 1: '{shown}'\n".encode(),
                [".tdd"], ["issue-954-timeout"], True), (content, env)

    for value in ("abc", "-1", "1.", ".5"):
        work = tmp_path / f"poll-{value}"
        settled(work, "abc")
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_ISSUE="", VERI_KILL_POLL=value)
        calls = fake_git_only(monkeypatch, work)
        code = supervise.main(argv)
        out, err = capsysbinary.readouterr()
        assert (code, out, err, os.listdir(work / ".tdd"), all(c[0] == "git" for c in calls)) == (
            2, b"", f"supervise: VERI_KILL_POLL must be a non-negative number: {value}\n".encode(),
            ["issue-954-timeout"], True), value

    work = tmp_path / "poll-empty"
    work.mkdir()
    monkeypatch.chdir(work)
    clean_env(monkeypatch, VERI_KILL_POLL="")
    fake_git_only(monkeypatch, work)
    with pytest.raises(Launched):
        supervise.main(argv)
    assert b"VERI_KILL_POLL" not in capsysbinary.readouterr().err


def test_main_reads_a_veri_heartbeat_with_leading_zeros_as_decimal_010_a_10s_window_and_08_an_8s_window_that_fires_1198(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def silent_leaf(heartbeat):
        work = tmp_path / heartbeat
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="100000", VERI_STUCK_RETRIES="0", VERI_HEARTBEAT=heartbeat)
        clock = {"wall": 1000, "sleeps": 0}
        kills = []

        leaf = StubLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 2000:
                raise Runaway()
            clock["wall"] += 1

        monkeypatch.setattr(time, "sleep", sleep)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

        def killpg(pgid, sig):
            kills.append((clock["wall"] - 1000, sig))
            if pgid == leaf.pid and sig:
                leaf.returncode = -sig

        def kill(pid, sig):
            if pid < 0:
                return killpg(-pid, sig)
            if pid == leaf.pid and sig:
                kills.append((clock["wall"] - 1000, sig))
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
        capsysbinary.readouterr()
        return code, kills[:1]

    assert {value: silent_leaf(value) for value in ("010", "08")} == {
        "010": (2, [(11, signal.SIGTERM)]),
        "08": (2, [(9, signal.SIGTERM)])}


def test_main_reads_a_veri_timeout_with_leading_zeros_as_decimal_010_a_10s_cap_and_08_an_8s_cap_that_fires_1198(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def capped_leaf(timeout):
        work = tmp_path / timeout
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_HEARTBEAT="100000", VERI_STUCK_RETRIES="0", VERI_TIMEOUT=timeout)
        clock = {"wall": 1000, "awake": 5000, "sleeps": 0}
        kills = []

        leaf = StubLeaf()

        def sleep(_):
            clock["sleeps"] += 1
            if clock["sleeps"] > 2000:
                raise Runaway()
            clock["wall"] += 1
            clock["awake"] += 1

        monkeypatch.setattr(time, "sleep", sleep)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: clock["awake"] + 0.5)

        def killpg(pgid, sig):
            kills.append((clock["awake"] - 5000, sig))
            if pgid == leaf.pid and sig:
                leaf.returncode = -sig

        def kill(pid, sig):
            if pid < 0:
                return killpg(-pid, sig)
            if pid == leaf.pid and sig:
                kills.append((clock["awake"] - 5000, sig))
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
        capsysbinary.readouterr()
        return code, kills[:1]

    assert {value: capped_leaf(value) for value in ("010", "08")} == {
        "010": (2, [(10, signal.SIGTERM)]),
        "08": (2, [(8, signal.SIGTERM)])}


def test_main_reads_veri_stuck_retries_with_leading_zeros_as_decimal_08_eight_retries_then_killed_stuck_1198(
        monkeypatch, tmp_path, capsysbinary, supervise, events):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.chdir(tmp_path)
    clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_HEARTBEAT="3", VERI_KILL_POLL="0.25",
              VERI_STUCK_RETRIES="08")
    clock = {"wall": 1000, "dates": 0}
    leaves = []

    def signalled(*_):
        leaves[-1].returncode = -signal.SIGTERM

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

    def run(args, *_, **kwargs):
        words = [str(a) for a in args]
        out = ""
        if words[:1] == ["git"]:
            out = "0123456789abcdef0123456789abcdef01234567\n"
        out = as_asked(out, kwargs) if kwargs.get("stdout") == subprocess.PIPE else None
        return subprocess.CompletedProcess(args, 0, out, None)

    def popen(args, *_, **kwargs):
        if list(args[:2]) != ["/bin/sh", "-c"]:
            raise AssertionError(f"unexpected Popen: {args}")
        leaves.append(StubLeaf())
        return leaves[-1]

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: run(args, **k).stdout)
    monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, **k).returncode)
    monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, **k).returncode)
    monkeypatch.setattr(subprocess, "Popen", popen)
    events.refuse_event_sh()

    try:
        code = supervise.main(["develop-red", "leaf-hang"])
    except Runaway:
        code = "<never ended>"
    capsysbinary.readouterr()

    assert (code, len(leaves), len([r for r in events.records() if r["event"] == "retry"])) == (2, 9, 8)


def test_main_refuses_a_veri_heartbeat_not_a_non_negative_decimal_integer_with_exit_2_naming_it_starting_nothing_but_git_1198(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    answers = {}
    for n, value in enumerate(("abc", "1.5", "-1")):
        work = tmp_path / f"heartbeat-{n}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_HEARTBEAT=value)
        calls = fake_git_only(monkeypatch, work)
        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Launched:
            code = "<launched>"
        out, err = capsysbinary.readouterr()
        answers[value] = (code, out, err, all(c[0] == "git" for c in calls))

    assert answers == {
        value: (2, b"", f"supervise: VERI_HEARTBEAT is not a number: '{value}'\n".encode(), True)
        for value in ("abc", "1.5", "-1")
    }


def test_main_refuses_a_veri_timeout_not_a_non_negative_decimal_integer_with_exit_2_naming_it_starting_nothing_but_git_1198(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    answers = {}
    for n, value in enumerate(("abc", "1.5", "-1")):
        work = tmp_path / f"timeout-{n}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT=value)
        calls = fake_git_only(monkeypatch, work)
        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Launched:
            code = "<launched>"
        out, err = capsysbinary.readouterr()
        answers[value] = (code, out, err, all(c[0] == "git" for c in calls))

    assert answers == {
        value: (2, b"", f"supervise: VERI_TIMEOUT is not a number: '{value}'\n".encode(), True)
        for value in ("abc", "1.5", "-1")
    }


def test_main_refuses_a_settled_timeout_not_a_non_negative_decimal_integer_with_exit_2_naming_its_path_starting_nothing_but_git_1198(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    answers = {}
    for n, value in enumerate(("abc", "1.5")):
        work = tmp_path / f"settled-{n}"
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / "issue-1198-timeout").write_text(f"{value}\n")
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_ISSUE="1198")
        calls = fake_git_only(monkeypatch, work)
        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Launched:
            code = "<launched>"
        out, err = capsysbinary.readouterr()
        answers[value] = (code, out, err, all(c[0] == "git" for c in calls))

    assert answers == {
        value: (2, b"",
                f"supervise: {tmp_path}/settled-{n}/.tdd/issue-1198-timeout is not a number: '{value}'\n".encode(),
                True)
        for n, value in enumerate(("abc", "1.5"))
    }


def test_main_refuses_a_veri_stuck_retries_not_a_non_negative_decimal_integer_with_exit_2_naming_it_starting_nothing_but_git_1198(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    answers = {}
    for n, value in enumerate(("abc", "1.5", "-1")):
        work = tmp_path / f"retries-{n}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_STUCK_RETRIES=value)
        calls = fake_git_only(monkeypatch, work)
        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Launched:
            code = "<launched>"
        out, err = capsysbinary.readouterr()
        answers[value] = (code, out, err, all(c[0] == "git" for c in calls))

    assert answers == {
        value: (2, b"", f"supervise: VERI_STUCK_RETRIES is not a number: '{value}'\n".encode(), True)
        for value in ("abc", "1.5", "-1")
    }


def test_main_refuses_a_veri_tool_idle_not_a_non_negative_decimal_integer_with_exit_2_naming_it_starting_nothing_but_git_2566(
        monkeypatch, tmp_path, capsysbinary, supervise):
    answers = {}
    for n, value in enumerate(("abc", "1.5", "-1")):
        work = tmp_path / f"idle-{n}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TOOL_IDLE=value)
        calls = fake_git_only(monkeypatch, work)
        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Launched:
            code = "<launched>"
        out, err = capsysbinary.readouterr()
        answers[value] = (code, out, err, all(c[0] == "git" for c in calls))

    assert answers == {
        value: (2, b"", f"supervise: VERI_TOOL_IDLE is not a number: '{value}'\n".encode(), True)
        for value in ("abc", "1.5", "-1")
    }

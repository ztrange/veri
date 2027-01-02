"""Cases for supervise.sh that start a real process."""
import importlib
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS, supervised
from leaf_waits import leaf_left, leaf_started
from supervise_process_support import (
    LIVE_LEAF_WINDOW,
    Runaway,
    StubLeaf,
    alive,
    as_asked,
    checked_step,
    clean_env,
    committed_head,
    patch_clocks,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.mark.process("supervise.sh run for real, supervising a real leaf that echoes its arguments and exits 1")
def test_supervise_sh_forwards_its_arguments_to_the_leaf_and_the_leafs_exit_code_as_its_own(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c", 'echo "$1"; exit 1', "sh", "forwarded"],
                         cwd=tmp_path, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode, ran.stdout) == (1, "forwarded\n"), ran.stderr


@pytest.mark.process("supervise.sh and git run for real, from a subdirectory of a throwaway repo")
def test_supervise_sh_run_from_a_subdirectory_writes_its_run_state_under_the_repo_root_1895(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    sub = tmp_path / "skills"
    sub.mkdir()

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c", "exit 0"],
                         cwd=sub, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "PYTHONDONTWRITEBYTECODE": "1"})

    assert ran.returncode == 0, ran.stderr
    assert (sorted(p.name for p in (tmp_path / ".tdd").glob("develop-red.*")), (sub / ".tdd").exists()) == (
        ["develop-red.exit", "develop-red.log", "develop-red.pid", "develop-red.rc"], False)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def checked_head(work, **step):
    """checked_step at work's own HEAD, work already a git repository with a commit."""
    head = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
    return checked_step(work, head.stdout.strip(), **step)


class NoHandler(BaseException):
    """Raised by the fake signal delivery when main installed no handler for the signal sent."""


def test_main_restores_sigint_then_traps_term_int_and_hup_after_the_stale_exit_goes_unless_ignored_at_start_and_the_trap_kills_the_last_leaf_writes_2_and_exits_2_silently(
        monkeypatch, tmp_path, capsysbinary, supervise, events):
    import re
    import signal
    import time
    term, sigint, hup = signal.SIGTERM, signal.SIGINT, signal.SIGHUP

    def supervised(label, start, sent, deliver_at):
        work = tmp_path / label
        tdd = work / ".tdd"
        tdd.mkdir(parents=True)
        exitfile = tdd / "develop-red.exit"
        exitfile.write_text("1\n")
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_STUCK_RETRIES="1", VERI_HEARTBEAT="3",
                  VERI_KILL_POLL="0.25")
        dispositions = dict(start)
        installs = []

        def install(sig, handler):
            installs.append((sig, handler, exitfile.exists()))
            previous, dispositions[sig] = dispositions.get(sig, signal.SIG_DFL), handler
            return previous

        monkeypatch.setattr(signal, "signal", install)
        monkeypatch.setattr(signal, "getsignal", lambda sig: dispositions.get(sig, signal.SIG_DFL))

        def exit_now(code):
            raise SystemExit(code)

        monkeypatch.setattr(os, "_exit", exit_now)
        clock = {"wall": 1000, "dates": 0}
        signals = []
        leaves = []

        def signalled(how, target, sig):
            signals.append((how, target, sig))
            for leaf in leaves:
                if leaf.pid == target and sig in (term, signal.SIGKILL):
                    leaf.returncode = -sig

        monkeypatch.setattr(os, "killpg", lambda pgid, sig: signalled("group", pgid, sig))
        monkeypatch.setattr(os, "kill", lambda pid, sig: signalled("group", -pid, sig) if pid < 0
                            else signalled("pid", pid, sig))

        def deliver():
            handler = dispositions.get(sent, signal.SIG_DFL)
            signals.append(("delivered", sent))
            if not callable(handler) or handler is signal.default_int_handler:
                raise NoHandler(sent)
            handler(sent, None)

        def sleep(_):
            if deliver_at == "second leaf" and len(leaves) == 2:
                deliver()

        monkeypatch.setattr(time, "sleep", sleep)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

        def wall():
            if deliver_at == "first date":
                deliver()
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
            if list(args[:2]) != ["/bin/sh", "-c"]:
                raise AssertionError(f"unexpected Popen: {args}")
            leaf = StubLeaf(4242 + len(leaves))
            leaves.append(leaf)
            if len(leaves) == 2:
                exitfile.write_text("0\n")
            return leaf

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: as_asked(answer(args), k))
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: 0)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: 0)
        monkeypatch.setattr(subprocess, "Popen", popen)
        events.refuse_event_sh()

        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except SystemExit as exited:
            code = ("exited", exited.code)
        except NoHandler as missing:
            code = ("no handler", missing.args[0])
        except Runaway:
            code = "<never ended>"
        out, err = capsysbinary.readouterr()
        delivered = next((i for i, e in enumerate(signals) if e[0] == "delivered"), len(signals))
        trapped = [(sig, present) for sig, handler, present in installs
                   if callable(handler) and handler is not signal.default_int_handler]
        return {
            "code": code,
            "first install": installs[0][::2] if installs else None,
            "defaults set": [(sig, present) for sig, handler, present in installs if handler is signal.SIG_DFL],
            "trapped": sorted(trapped),
            "one handler": len({handler for _, handler, _ in installs if callable(handler)}) <= 1,
            "kills after delivery": signals[delivered + 1:],
            "exit file": exitfile.read_text() if exitfile.exists() else None,
            "stdout": out,
            "status lines": [line for line in err.splitlines()
                             if re.match(rb"supervise\[develop-red\]: (success|failure|killed-stuck)", line)],
            "events": [r["event"] for r in events.records(work)],
            "harvest diagnostics": [line for line in err.splitlines() if line.startswith(b"harvest-usage.sh:")],
        }

    default = {sigint: signal.default_int_handler, term: signal.SIG_DFL, hup: signal.SIG_DFL}
    ignoring = {sigint: signal.SIG_IGN, term: signal.SIG_DFL, hup: signal.SIG_IGN}
    answers = {
        "term mid second leaf": supervised("term", default, term, "second leaf"),
        "hup before any leaf": supervised("hup", default, hup, "first date"),
        "int mid second leaf": supervised("int", default, sigint, "second leaf"),
        "term with int and hup ignored": supervised("ignored", ignoring, term, "first date"),
    }

    silent = {"stdout": b"", "status lines": [], "harvest diagnostics": []}
    trapped_all = [(hup, False), (sigint, False), (term, False)]
    assert answers == {
        "term mid second leaf": {
            "code": ("exited", 2), "first install": (sigint, True),
            "defaults set": [(sigint, True)], "trapped": trapped_all, "one handler": True,
            "kills after delivery": [("group", 4243, term)], "exit file": "2\n", "events": ["launch", "retry"],
            **silent},
        "hup before any leaf": {
            "code": ("exited", 2), "first install": (sigint, True),
            "defaults set": [(sigint, True)], "trapped": trapped_all, "one handler": True,
            "kills after delivery": [], "exit file": "2\n", "events": ["launch"], **silent},
        "int mid second leaf": {
            "code": ("exited", 2), "first install": (sigint, True),
            "defaults set": [(sigint, True)], "trapped": trapped_all, "one handler": True,
            "kills after delivery": [("group", 4243, term)], "exit file": "2\n", "events": ["launch", "retry"],
            **silent},
        "term with int and hup ignored": {
            "code": ("exited", 2), "first install": (term, False),
            "defaults set": [], "trapped": [(term, False)], "one handler": True,
            "kills after delivery": [], "exit file": "2\n", "events": ["launch"], **silent},
    }


def test_main_hands_the_leaf_its_dispositions_through_a_preexec_survives_a_closed_stdout_and_names_each_failing_tdd_write_then_goes_on_to_its_exit(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import errno
    import pathlib
    import re
    import signal
    import time
    term, sigint, hup, pipe, xfsz = signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGPIPE, signal.SIGXFSZ
    monkeypatch.setattr(time, "sleep", lambda *_: None)

    def supervised(label, name, start, prepare=lambda work: None, stdout=None):
        work = tmp_path / label
        tdd = work / ".tdd"
        tdd.mkdir(parents=True)
        prepare(work)
        monkeypatch.chdir(work)
        clean_env(monkeypatch)
        dispositions = dict(start)

        def install(sig, handler):
            previous, dispositions[sig] = dispositions.get(sig, signal.SIG_DFL), handler
            return previous

        monkeypatch.setattr(signal, "signal", install)
        monkeypatch.setattr(signal, "getsignal", lambda sig: dispositions.get(sig, signal.SIG_DFL))
        handed = []

        def popen(args, *_, **kwargs):
            if list(args[:2]) != ["/bin/sh", "-c"]:
                raise AssertionError(f"unexpected Popen: {args}")
            parent = dict(dispositions)
            preexec = kwargs.get("preexec_fn")
            if preexec is None:
                child = "no preexec"
            else:
                preexec()
                child = {sig: dispositions.get(sig) for sig in (pipe, xfsz, term, sigint, hup)}
            dispositions.clear()
            dispositions.update(parent)
            handed.append((kwargs.get("restore_signals", "absent"), kwargs.get("process_group"), child))
            rc = pathlib.Path(f".tdd/{name}.rc")
            if rc.is_dir():
                rc.rmdir()
            rc.write_text("0\n")
            log = pathlib.Path(f".tdd/{name}.log")
            if log.is_file():
                log.write_bytes(b"leaf out\n")
            return StubLeaf(4242, returncode=0)

        patch_clocks(monkeypatch, lambda: "1000", lambda _log: "1000")

        def run(args, *_, **kwargs):
            args = [str(a) for a in args]
            out = "0123456789abcdef0123456789abcdef01234567\n" if args[:1] == ["git"] else ""
            out = as_asked(out, kwargs)
            return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: run(args, *a, **k).stdout)
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: 0)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: 0)
        monkeypatch.setattr(subprocess, "Popen", popen)
        if stdout is not None:
            monkeypatch.setattr(sys, "stdout", stdout)
        try:
            code = supervise.main([name, "leaf"])
        except Exception as error:
            code = ("raised", type(error).__name__)
        finally:
            monkeypatch.undo()
            monkeypatch.setattr(time, "sleep", lambda *_: None)
        _, err = capsysbinary.readouterr()
        exitfile = tdd / f"{name}.exit"
        return code, err, exitfile.read_text() if exitfile.is_file() else None, handed

    started = {sigint: signal.default_int_handler, term: signal.SIG_DFL, hup: signal.SIG_DFL,
               pipe: signal.SIG_IGN, xfsz: signal.SIG_IGN}
    detached = {**started, sigint: signal.SIG_IGN, hup: signal.SIG_IGN}

    class Closed:
        """A stdout whose reader has gone: every write and flush is a broken pipe."""

        def write(self, *_):
            raise BrokenPipeError(errno.EPIPE, "Broken pipe")

        flush = write

        @property
        def buffer(self):
            return self

    probe = tmp_path / "probe"
    probe.mkdir()
    try:
        open(probe, "w")
    except OSError as error:
        not_writable = error.strerror
    try:
        os.remove(probe)
    except OSError as error:
        not_removable = error.strerror

    def unmakeable(work):
        for path in ("develop-red.log", "develop-red.rc", "develop-red.pid", "leaf.owner"):
            (work / ".tdd" / path).mkdir()

        def refuse_tdd(path, *_, **__):
            if os.path.basename(os.fspath(path)) == ".tdd":
                raise PermissionError(errno.EACCES, "Permission denied", os.fspath(path))
            return None

        monkeypatch.setattr(os, "makedirs", refuse_tdd)
        monkeypatch.setattr(os, "mkdir", refuse_tdd)
        monkeypatch.setattr(pathlib.Path, "mkdir", lambda self, *a, **k: refuse_tdd(self))

    preexec_plain = supervised("plain", "verdict-red", started)
    preexec_detached = supervised("detached", "verdict-red", detached)
    closed = supervised("closed", "verdict-red", started, stdout=Closed())
    failing = supervised("failing", "develop-red", started, prepare=unmakeable)

    def named(path, strerror):
        pattern = rb"supervise\[develop-red\]: could not \S.* " + re.escape(path.encode()) + b": " + \
            re.escape(strerror.encode())
        return any(re.fullmatch(pattern, line) for line in failing[1].splitlines())

    answers = {
        "plain": (preexec_plain[0], preexec_plain[2], preexec_plain[3]),
        "detached": (preexec_detached[0], preexec_detached[2], preexec_detached[3]),
        "closed stdout": closed[:3],
        "failing writes": (failing[0], failing[2], {
            ".tdd": named(".tdd", "Permission denied"),
            ".tdd/develop-red.log": named(".tdd/develop-red.log", not_writable),
            ".tdd/develop-red.rc": named(".tdd/develop-red.rc", not_removable),
            ".tdd/develop-red.pid": named(".tdd/develop-red.pid", not_writable),
            ".tdd/leaf.owner": named(".tdd/leaf.owner", not_writable),
        }),
    }

    assert answers == {
        "plain": (0, "0\n", [(False, 0, {pipe: signal.SIG_DFL, xfsz: signal.SIG_IGN, term: signal.SIG_DFL,
                                          sigint: signal.SIG_DFL, hup: signal.SIG_DFL})]),
        "detached": (0, "0\n", [(False, 0, {pipe: signal.SIG_DFL, xfsz: signal.SIG_IGN, term: signal.SIG_DFL,
                                             sigint: signal.SIG_IGN, hup: signal.SIG_IGN})]),
        "closed stdout": (0, b"supervise[verdict-red]: success\n", "0\n"),
        "failing writes": (0, "0\n", {".tdd": True, ".tdd/develop-red.log": True, ".tdd/develop-red.rc": True,
                                      ".tdd/develop-red.pid": True, ".tdd/leaf.owner": True}),
    }


@pytest.mark.process("a real TERM, INT and HUP delivered to the supervising process, a real leaf, and wait-leaf.sh run against a live supervisor.sh")
@pytest.mark.timeout(300)
def test_cli_on_term_int_or_hup_writes_2_exits_2_and_leaves_no_leaf_while_an_ignored_int_lets_the_leaf_finish_with_its_own_0_and_wait_leaf_against_a_live_supervisor_exits_3_silently(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    import threading
    import time
    clean_env(monkeypatch)
    sigs = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
    saved = {sig: signal.getsignal(sig) for sig in sigs}
    window = LIVE_LEAF_WINDOW
    held = "echo $$ > leaf-pid; exec sleep 60"

    def exit_now(code):
        raise SystemExit(code)

    monkeypatch.setattr(os, "_exit", exit_now)

    def leaf_pid(work):
        def read_pid():
            text = (work / "leaf-pid").read_text() if (work / "leaf-pid").exists() else ""
            return int(text) if text.strip() else None

        return leaf_started(read_pid, time.sleep, time.monotonic)

    def sent(work, sig, then=None):
        def deliver():
            leaf_pid(work)
            os.kill(os.getpid(), sig)
            if then:
                time.sleep(0.2)
                then()

        threading.Thread(target=deliver, daemon=True).start()

    def killed_by(label, sig):
        work = tmp_path / label
        work.mkdir()
        sent(work, sig)
        code, _, _ = run_cli(supervise, ["develop-red", "sh", "-c", held], cwd=work, env=window)
        pid = int((work / "leaf-pid").read_text())
        left = leaf_left(pid, alive, time.sleep, time.monotonic)
        if left:
            os.kill(pid, signal.SIGKILL)
        return code, (work / ".tdd" / "develop-red.exit").read_text(), left

    def ignored_int():
        work = tmp_path / "ignored-int"
        work.mkdir()
        release = work / "release"
        os.mkfifo(release)

        def let_go():
            fd = os.open(release, os.O_RDWR | os.O_NONBLOCK)
            os.write(fd, b"go\n")
            os.close(fd)

        signal.signal(signal.SIGINT, signal.SIG_IGN)
        sent(work, signal.SIGINT, then=let_go)
        code, _, _ = run_cli(supervise, ["develop-red", "sh", "-c",
                                         "echo $$ > leaf-pid; read _ < release; echo leaf-released"],
                             cwd=work, env=window)
        return code, (work / ".tdd" / "develop-red.exit").read_text(), "leaf-released" in (
            work / ".tdd" / "develop-red.log").read_text()

    def waited_on_live():
        work = tmp_path / "wait-live"
        work.mkdir()
        with supervised([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c", held], cwd=work,
                        env={**os.environ, **window}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as sup:
            pid = None
            try:
                pid = leaf_pid(work)
                waited = subprocess.run([str(SCRIPTS / "wait-leaf.sh"), "develop-red", "0"], cwd=work,
                                        env={**os.environ, "VERI_POLL": "0.02"}, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.PIPE, text=True)
            finally:
                sup.send_signal(signal.SIGTERM)
                sup.wait()
                if pid and alive(pid):
                    os.kill(pid, signal.SIGKILL)
        return waited.returncode, waited.stderr

    try:
        answers = [killed_by(f"signal-{sig.name}", sig) for sig in sigs]
        for sig in sigs:
            signal.signal(sig, saved[sig])
        answers.append(ignored_int())
        answers.append(waited_on_live())
    finally:
        for sig in sigs:
            signal.signal(sig, saved[sig])

    assert answers == [(2, "2\n", False), (2, "2\n", False), (2, "2\n", False), (0, "0\n", True), (3, "")]


@pytest.mark.process("a real git scratch repository that checked_head marks as check-earlier passed")
def test_checked_head_leaves_a_file_the_developer_adds_visible_to_git_status_2230(tmp_path):
    committed_head(tmp_path)
    checked_head(tmp_path)
    (tmp_path / "added.txt").write_text("the developer added this\n")

    status = subprocess.run(["git", "-C", str(tmp_path), "status", "--porcelain"], check=True, capture_output=True, text=True)

    assert "added.txt" in status.stdout

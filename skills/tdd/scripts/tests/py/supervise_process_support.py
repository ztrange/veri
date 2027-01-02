"""Helpers the supervise.sh process cases share: the clean environment, the fakes and the stub leaves."""
import importlib
import os
import subprocess

import pytest
from veri import launch_gates, leaf_watch

from pass_marker import write_pass_marker

LIVE_LEAF_WINDOW = {"VERI_STUCK_RETRIES": "0", "VERI_HEARTBEAT": "30", "VERI_TIMEOUT": "60", "VERI_POLL": "0.02",
                    "VERI_KILL_POLL": "0.01"}


def alive(pid):
    """A pid that answers signal 0 but ps reports as a zombie was killed, only not yet reaped by a late PID 1 (#5489)."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return state != "" and not state.startswith("Z")


SET_BY_CLEAN_ENV = set()


REAL_WORK_TREE_HASH = importlib.import_module("frozen_record").work_tree_hash


@pytest.fixture(autouse=True)
def work_tree_hashes_to_tree(monkeypatch):
    """A directory that is no git repository hashes to "tree"; a repository, as it really does."""
    for name in ("frozen_record", "tests_frozen_check_earlier"):
        monkeypatch.setattr(importlib.import_module(name), "work_tree_hash",
                            lambda: REAL_WORK_TREE_HASH() if os.path.isdir(".git") else "tree")


def clean_env(monkeypatch, **env):
    """No VERI_* variable but the ones given."""
    for key in list(os.environ):
        if key in SET_BY_CLEAN_ENV:
            monkeypatch.delenv(key)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
        SET_BY_CLEAN_ENV.add(key)


def patch_clocks(monkeypatch, wall, mtime):
    """The wall clock and a log's mtime of leaf_watch, answered in-process: `wall()` and `mtime(path)` return the text each reads."""
    monkeypatch.setattr(leaf_watch, "now", wall)
    monkeypatch.setattr(leaf_watch, "mtime_of", mtime)


def as_asked(out, kwargs):
    """out as the str or bytes the subprocess call's kwargs ask for."""
    if kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding"):
        return out
    return out.encode()


class Launched(BaseException):
    """Raised by the fake process boundary when main starts anything but git."""


def fake_git_only(monkeypatch, toplevel):
    """Every subprocess entry point: git answers rev-parse (failing when toplevel is None), anything else is a launch."""
    calls = []

    def answer(args, kwargs):
        calls.append(list(args))
        if list(args[:2]) == ["ps", "-o"] and "lstart=" in args:
            return 0, as_asked("Thu Nov 11 09:00:00 2026\n", kwargs)
        if not args or args[0] != "git":
            raise Launched(args)
        if "--show-toplevel" in args:
            code, out = (128, "") if toplevel is None else (0, f"{toplevel}\n")
        else:
            code, out = 0, "0123456789abcdef0123456789abcdef01234567\n"
        return code, as_asked(out, kwargs)

    def run(args, *_, **kwargs):
        code, out = answer(args, kwargs)
        if code and kwargs.get("check"):
            raise subprocess.CalledProcessError(code, args, out, "")
        return subprocess.CompletedProcess(args, code, out, "" if isinstance(out, str) else b"")

    def check_output(args, *_, **kwargs):
        code, out = answer(args, kwargs)
        if code:
            raise subprocess.CalledProcessError(code, args, out)
        return out

    def popen(args, *_, **kwargs):
        answer(args, kwargs)
        raise Launched(args)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", check_output)
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, *a, **k).returncode)
    monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, *a, check=True, **k).returncode)
    return calls


def checked_step(work, head="0123456789abcdef0123456789abcdef01234567", issue="2206", step=1):
    """Ledger step number step of issue with a current check-earlier pass marker at head; the environment naming it."""
    boxes = ["first step", *(f"step {n}" for n in range(2, step + 1))]
    (work / ".tdd").mkdir(parents=True, exist_ok=True)
    (work / ".tdd" / f"issue-{issue}.md").write_text(f"# Plan for #{issue}\n\n" + "".join(f"- [ ] {b}\n" for b in boxes))
    tree = "tree"
    if (work / ".git").exists():
        here = os.getcwd()
        os.chdir(work)
        try:
            tree = REAL_WORK_TREE_HASH()
        finally:
            os.chdir(here)
    write_pass_marker(work, boxes[-1], head, tree)
    return {"VERI_ISSUE": issue, "VERI_STEP": str(step)}


def committed_head(work):
    """work as a git repository with one commit; its HEAD."""
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    git = ["git", "-C", str(work)]
    env = {**os.environ, **identity}
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True, env=env)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "initial"], check=True, env=env)
    return subprocess.run([*git, "rev-parse", "HEAD"], check=True, env=env, capture_output=True, text=True).stdout.strip()


def fake_leaf_launch(monkeypatch):
    """The wall clock, a log's mtime and git answered in-process; a Popen of a /bin/sh -c wrapper runs that wrapper for real, to its end."""
    real_popen = subprocess.Popen
    launches = []
    patch_clocks(monkeypatch, lambda: "1000", lambda _log: "1000")

    def answer(args, kwargs):
        args = list(args)
        if args[:1] == ["git"]:
            out = "0123456789abcdef0123456789abcdef01234567\n"
        elif args[:2] == ["ps", "-o"] and "lstart=" in args:
            out = "Thu Nov 11 09:00:00 2026\n"
        else:
            out = ""
        return as_asked(out, kwargs)

    def run(args, *_, **kwargs):
        out = answer(args, kwargs)
        return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

    def popen(args, *a, **kwargs):
        launches.append((list(args), dict(kwargs)))
        if list(args[:2]) != ["/bin/sh", "-c"]:
            return real_popen(["true"])
        leaf = real_popen(args, *a, **kwargs)
        leaf.wait()
        return leaf

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: answer(args, k))
    monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: 0)
    monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: 0)
    monkeypatch.setattr(subprocess, "Popen", popen)
    return launches


class StubLeaf:
    args = []

    def __init__(self, pid=4242, returncode=None, on_poll=None):
        self.pid = pid
        self.returncode = returncode
        self.on_poll = on_poll

    def poll(self):
        if self.on_poll:
            self.on_poll()
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode


class Runaway(BaseException):
    """Raised by the fake sleep when main keeps polling a leaf it should long since have killed."""


def fake_clocked_leaf(monkeypatch, work, name, silent, ends_at, launches=None, lag=0):
    clock = {"wall": 1000, "awake": 5000}

    def sleep(_):
        clock["wall"] += 1
        clock["awake"] += 1
        if clock["wall"] > 5000:
            raise AssertionError("never ended")
        if clock["wall"] >= ends_at:
            (work / ".tdd" / f"{name}.rc").write_text("0\n")

    def ended():
        if leaf.returncode is None and clock["wall"] >= ends_at:
            leaf.returncode = 0

    leaf = StubLeaf(on_poll=ended)

    def stop(_pid, sig):
        if sig:
            leaf.returncode = -sig

    patch_clocks(monkeypatch, lambda: str(clock["wall"]),
                 lambda _log: "1000" if silent else str(clock["wall"] - (lag if clock["wall"] > 1002 else 0)))

    def answer(args):
        args = [str(a) for a in args]
        if args[:1] == ["git"]:
            return "0123456789abcdef0123456789abcdef01234567\n"
        return ""

    def popen(args, *_, **k):
        if launches is not None:
            launches.append(name)
        return leaf

    install_awake_fakes(monkeypatch, clock, leaf, sleep, stop, answer)
    monkeypatch.setattr(subprocess, "Popen", popen)


class AwakeLeaf:
    pid = 4242
    returncode = None
    args = []

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode


def install_awake_fakes(monkeypatch, clock, leaf, sleep, stop, answer, popen=None):
    import time
    real_run, real_check_output = subprocess.run, subprocess.check_output
    real_call, real_check_call = subprocess.call, subprocess.check_call
    monkeypatch.setattr(time, "sleep", sleep)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["awake"]))
    monkeypatch.setattr(os, "killpg", stop)
    monkeypatch.setattr(os, "kill", stop)

    def run(args, *a, **k):
        out = answer(args)
        if out is None:
            return real_run(args, *a, **k)
        return subprocess.CompletedProcess(args, 0, as_asked(out, k), as_asked("", k))

    def check_output(args, *a, **k):
        out = answer(args)
        return real_check_output(args, *a, **k) if out is None else as_asked(out, k)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", check_output)
    def call(args, *a, **k):
        return real_call(args, *a, **k) if answer(args) is None else 0

    def check_call(args, *a, **k):
        return real_check_call(args, *a, **k) if answer(args) is None else 0

    monkeypatch.setattr(subprocess, "call", call)
    monkeypatch.setattr(subprocess, "check_call", check_call)
    monkeypatch.setattr(subprocess, "Popen", popen or (lambda *a, **k: leaf))


REAL_LEAF_ENV = {"VERI_STUCK_RETRIES": "0", "VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "10"}


def prepare_real_leaf(monkeypatch, tmp_path, name):
    import time
    work = tmp_path / name
    work.mkdir()
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    fake_leaf_launch(monkeypatch)
    return work


def spy_leaf_start(monkeypatch, tmp_path, supervise):
    """git answers in-process; the leaf's start is a spy that records itself and reports a clean exit."""
    fake_git_only(monkeypatch, tmp_path)
    started = []

    def attempt_once(*_):
        started.append(True)
        return "success", "", "0", 0

    monkeypatch.setattr(supervise, "attempt_once", attempt_once)
    return started


def a_develop_red_launch(supervise, env, watch):
    return launch_gates.Launch(name="develop-red", cmd=["leaf"], role="", model="", leaf_env=env,
                            log=".tdd/develop-red.log", rcfile=".tdd/develop-red.rc", exitfile="", ownerfile="",
                            retries="", watch=watch)

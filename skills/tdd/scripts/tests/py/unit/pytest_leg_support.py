"""What the files split from test_pytest_leg.py share: the launcher's env, the fake start times and the registry helpers."""
import importlib
import os
import sys

import pytest


def leg_env(**extra):
    """The env a case hands the launcher to pass its three importable checks, plus the case's own variables."""
    return {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", **extra}


def without_selection(args):
    return importlib.import_module("pytest_leg").split_marks(args)[0]


SELF_STARTED = "Wed Nov 18 08:00:00 2026"


PARENT_STARTED = "Wed Nov 18 07:00:00 2026"


def make_started(fake_processes):
    """Answers `ps -o lstart= -p <pid>` with this process's and its parent's start times, plus `more` ({pid: text});
    any other process, a ps for a pid not in the table included, exits 1 with no output, as ps does for an unknown pid.
    Returns the setter, so a case adds pids (and other answers, `extra`) after the fixture installed the defaults."""
    def answer(more=None, extra=None):
        table = {os.getpid(): SELF_STARTED, os.getppid(): PARENT_STARTED, **(more or {})}
        answers = {"ps -o lstart= -p %d" % pid: (0, text + "\n", "") for pid, text in table.items()}
        return fake_processes.answers({**answers, **(extra or {})}, default=(1, "", ""), exact=True)
    answer()
    return answer


def registered(path, count, started_text=None):
    """Writes a registry entry as a live leg does: its worker count, then its pid's start time."""
    pid = int(path.name)
    started_text = started_text or {os.getpid(): SELF_STARTED, os.getppid(): PARENT_STARTED}[pid]
    path.write_text("%d\n%s\n" % (count, started_text))


def measured(n):
    """Writes a ceiling record of <n> where the hermetic fixture points VERI_TEST_CEILING_FILE, so the leg's budget is
    <n> and it prints no fallback line."""
    with open(os.environ["VERI_TEST_CEILING_FILE"], "w") as f:
        f.write("%d\n2026-11-18\n" % n)


def _mirror_of(prefix, folder):
    return prefix / str(folder).lstrip("/")


def in_process_leg(pytest_leg, monkeypatch, spy):
    for name, value in leg_env(VERI_PYTEST_WORKERS="1", PYTEST_PLUGINS="").items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("PYTEST_LEG_FULL_LOCK_HOLDER", raising=False)
    monkeypatch.delenv("PYTEST_LEG_LOCK_WAIT_MARKER", raising=False)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(pytest, "main", spy)


def marker_holds_the_clocks(marker):
    """Whether `Clocks.lock_wait`, reading <marker>, takes 100 s off a 100 s hard timeout."""
    import leaf_watch
    watch = leaf_watch.Watch(False, "100", "180", "1", 0.0)
    clocks = leaf_watch.Clocks(os.devnull, str(marker), watch, leaf_watch.Start("1000", 1000))
    clocks.lock_wait(1100, 1100)
    return clocks.stuck_reason(1100, 1100, os.getpid()) == ""


def on_16_cores(monkeypatch):
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 16, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(16)), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)


class NeverFreed(Exception):
    """Raised by a poll a case caps, so a leg that would wait forever fails the case instead of hanging it."""


def polls(seen, limit=3, also=lambda: None):
    def sleep(seconds):
        seen.append(seconds)
        also()
        if len(seen) >= limit:
            raise NeverFreed("still waiting after %d polls" % len(seen))
    return sleep


def handed_workers(handed):
    def spy(args):
        handed.append(args[args.index("-n") + 1] if "-n" in args else "1")
        return pytest.ExitCode.OK
    return spy


def on_cores(monkeypatch, n, platform="linux"):
    """Fakes a machine of <n> cores (affinity and cpu_count alike) on <platform>, outside any xdist worker."""
    monkeypatch.setattr(os, "cpu_count", lambda: n)
    monkeypatch.setattr(os, "process_cpu_count", lambda: n, raising=False)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(n)), raising=False)
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)


def workers_handed(calls):
    """The -n value of the first pytest pass the spy saw, "1" when it ran serially."""
    first = calls[0]
    return first[first.index("-n") + 1] if "-n" in first else "1"

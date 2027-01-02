"""Fixtures the restart_conductor test files share."""
import importlib
import signal

import pytest


@pytest.fixture(autouse=True)
def recorded_signal_handlers(monkeypatch):
    """main() installs SIGTERM/SIGHUP/SIGINT handlers; record them so none outlives a case in the worker."""
    handlers = {}
    monkeypatch.setattr(signal, "signal", lambda signum, handler: handlers.__setitem__(signum, handler))
    return handlers


@pytest.fixture(autouse=True)
def no_run_conductor_processes(monkeypatch):
    """The `ps` listing of run_conductor.py processes, empty unless a case lists its own: an unreadable or missing pid
    file makes the watch read that listing, and the fast tier runs no `ps`."""
    monkeypatch.setattr(importlib.import_module("pid_file"), "conductors", lambda: [])


@pytest.fixture(autouse=True)
def growth_knob(monkeypatch):
    monkeypatch.setenv("VERI_RESET_GROWTH_CONDUCTOR", "30000")

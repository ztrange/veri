"""The fixtures the cases of veri/watch_runs.py share."""
import pytest


def make_real_conductor_processes(monkeypatch, watch_runs):
    """No case reads this machine's process table: a live run_conductor.py of the same issue
    number, from any repository, would keep a run alive forever (#2832). A case that drives
    the real parser over a stubbed ps takes the function back from this fixture."""
    real = watch_runs.pid_file.conductor_processes
    monkeypatch.setattr(watch_runs.pid_file, "conductor_processes", lambda: [])
    real_starting = watch_runs.pid_file.starting_runs

    def no_starting_runs(main_tree):
        return []

    no_starting_runs.real = real_starting
    monkeypatch.setattr(watch_runs.pid_file, "starting_runs", no_starting_runs)
    return real


@pytest.fixture(autouse=True)
def real_conductor_processes(monkeypatch, watch_runs):
    return make_real_conductor_processes(monkeypatch, watch_runs)

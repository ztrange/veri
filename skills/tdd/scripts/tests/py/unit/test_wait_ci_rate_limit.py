"""In-process cases for veri/wait_ci.py: waiting for a rate limit's reset inside the deadline and the slice."""
import importlib

import pytest
from wait_ci_support import COMMITS, FULL_SHA, PR, PULL, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_waits_until_the_rate_limit_reset_before_the_deadline_then_reads_again_and_exits_0_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    reads, slept = [], []

    def limited_once(line):
        if line == f"{COMMITS}/status":
            reads.append(line)
            if len(reads) == 1:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, "1000\n", ""
            if line.startswith("sleep "):
                slept.append(float(line.split()[1]))
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1500)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, limited_once)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(reads), sum(slept) >= 500) == (0, 2, True)


def test_main_exits_2_without_sleeping_when_the_rate_limit_reset_falls_past_the_deadline_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    slept = []

    def always_limited(line):
        if line == f"{COMMITS}/status":
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, "6000\n", ""
            if line.startswith("sleep "):
                slept.append(float(line.split()[1]))
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 9601)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, always_limited)
    code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, sum(slept) < 500, "rate limit" in err and "9601" in err and "6000" in err) == (2, True, True)


def test_main_records_the_deadline_before_waiting_for_a_rate_limit_reset_and_exits_2_when_it_falls_at_or_past_it_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, (mark, now, reset, refusals) in enumerate([(None, 1000, 1500, 1), ("6000\n", 6000, 9700, None)]):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        if mark:
            (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text(mark)
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        reads, slept = [], []
        def limited(line, reads=reads, refusals=refusals):
            if line == f"{COMMITS}/status":
                reads.append(line)
                if refusals is None or len(reads) <= refusals:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        def clocked(inner, now=now):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{now}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)
        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, reset=reset, **__: reset)
        monkeypatch.setattr(veri.github.time, "sleep", slept.append)
        served(clocked, bodies, limited)
        code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        recorded = (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text().strip()
        observed.append((code, len(reads), sum(slept) >= 500, recorded, "rate limit" in err and str(reset) in err))
    assert observed == [(0, 2, True, "1600", False), (2, 1, False, "6000", True)]


def test_main_waits_for_the_rate_limit_reset_of_the_check_runs_read_and_of_the_pr_head_read_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, refused_line in enumerate([f"{COMMITS}/check-runs?page=1", PULL]):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        reads, slept = [], []
        def limited_once(line, reads=reads, refused_line=refused_line):
            if line == refused_line:
                reads.append(line)
                if len(reads) == 1:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        def clocked(inner):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, "1000\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)
        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1500)
        monkeypatch.setattr(veri.github.time, "sleep", slept.append)
        served(clocked, bodies, limited_once)
        code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, len(reads), sum(slept) >= 500))
    assert observed == [(0, 2, True), (0, 2, True)]


def test_main_takes_the_backoff_retry_without_a_traceback_when_the_rate_limit_reset_is_unknown_issue_3746(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    reads, slept = [], []
    def limited_once(line):
        if line == f"{COMMITS}/status":
            reads.append(line)
            if len(reads) == 1:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, "1000\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)
    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: None)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, limited_once)
    code, _, err = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    assert (code, len(reads), "Traceback" in err, slept) == (0, 2, False, [])


def test_main_caps_a_rate_limit_sleep_at_the_time_left_until_the_slice_end_when_the_clock_has_advanced_issue_3758(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    observed = []
    # call starts at 1000 with a 540 s slice (ends 1540); the refusal lands at <refused_at>
    for case, (refused_at, reset, left) in enumerate(((1100, 1590, 440), (1600, 1650, 0))):
        work = tmp_path / f"work{case}"
        (work / ".tdd").mkdir(parents=True)
        clock, reads, slept = {"now": 1000}, [], []

        def limited_once(line, reads=reads, clock=clock, refused_at=refused_at):
            if line == f"{COMMITS}/status":
                reads.append(line)
                if len(reads) == 1:
                    clock["now"] = refused_at
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def clocked(inner, clock=clock):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, reset=reset, **__: reset)
        monkeypatch.setattr(veri.github.time, "sleep", slept.append)
        served(clocked, bodies, limited_once)
        code, _, _ = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, slept, left))

    assert observed == [(3, [440], 440), (3, [0], 0)]


def test_main_caps_the_rate_limit_sleep_of_the_pr_head_read_at_the_time_left_until_the_slice_end_and_exits_3_issue_3758(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, reads, slept = {"now": 1000}, [], []

    def limited_once(line):
        if line == PULL:
            reads.append(line)
            if len(reads) == 1:
                clock["now"] = 1100
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1590)
    monkeypatch.setattr(veri.github.time, "sleep", slept.append)
    served(clocked, bodies, limited_once)
    code, _, _ = run_cli(wait_ci, [PR, "540", "600"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, slept, len(reads)) == (3, [440], 1)

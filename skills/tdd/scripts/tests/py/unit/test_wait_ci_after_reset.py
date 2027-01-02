"""In-process cases for veri/wait_ci.py: reads still refused after the rate limit reset waited for."""
import importlib

import pytest
from wait_ci_support import COMMITS, FULL_SHA, PR, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_asks_a_minute_apart_after_the_waited_for_reset_whatever_reset_is_then_stated_and_exits_0_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for later in (7200, 10800):
        work = tmp_path / str(later)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 6000}, []

        def limited_past_the_reset(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                if clock["now"] < 7440:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, later=later):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{7200 if clock['now'] < 7200 else later}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_past_the_reset)
        code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        apart = all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False))
        observed.append((code, apart, asked[-1] <= 7500))

    assert observed == [(0, True, True)] * 2


def test_main_exits_2_naming_the_reset_and_the_deadline_when_reads_are_still_refused_five_minutes_after_the_reset_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, slices in enumerate((("7200",), ("1400", "7200"))):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
        mark.write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 5900}, []

        def always_limited(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{7200 if clock['now'] < 7200 else 10800}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, always_limited)
        codes = []
        for span in slices:
            code, _, err = run_cli(wait_ci, [PR, span, "6000", FULL_SHA],
                                   env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
            codes.append(code)
        deadline = mark.read_text().strip()
        observed.append((codes, "7200" in err and deadline in err, 7500 <= asked[-1] <= 7560))

    assert observed == [([2], True, True), ([3, 2], True, True)]


def test_main_asks_a_minute_apart_until_five_minutes_after_a_reset_already_past_at_the_first_refusal_after_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for reset, answered_from, last_from, last_to in ((6000, 6200, 6200, 6260), (6001, 9999, 6301, 6361)):
        work = tmp_path / str(reset)
        (work / ".tdd").mkdir(parents=True)
        mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
        mark.write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 6030}, []

        def limited_until(line, clock=clock, asked=asked, answered_from=answered_from):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                if clock["now"] < answered_from:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, reset=reset):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{reset}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_until)
        code, _, err = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        apart = all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False))
        named = code != 2 or str(reset) in err and mark.read_text().strip() in err
        observed.append((code, apart, last_from <= asked[-1] <= last_to, named))

    assert observed == [(0, True, True, True), (2, True, True, True)]


def test_main_keeps_the_reset_already_past_at_the_first_refusal_after_the_deadline_when_a_later_one_is_then_stated_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for later in (10800, 7200):
        work = tmp_path / str(later)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 6030}, []

        def always_limited(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, later=later):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{6001 if clock['now'] == 6030 else later}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, always_limited)
        code, _, err = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        apart = all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False))
        observed.append((code, apart, 6301 <= asked[-1] <= 6361, "6001" in err and "6000" in err))

    assert observed == [(2, True, True, True)] * 2


def test_main_fresh_window_drops_the_waited_for_reset_so_the_next_wait_asks_again_a_minute_after_a_refusal_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, asked, stated = {"now": 6030}, [], {"reset": 7200, "answered_from": 99999}

    def limited_until(line):
        if line == f"{COMMITS}/status":
            asked.append(clock["now"])
            if clock["now"] < stated["answered_from"]:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, f"{stated['reset']}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, bodies, limited_until)
    env = {"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}
    earlier, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA], env=env, cwd=work)
    run_cli(wait_ci, ["--fresh-window", FULL_SHA], cwd=work)
    clock["now"], stated["reset"], stated["answered_from"] = 7600, 10800, 10800
    asked.clear()
    code, _, _ = run_cli(wait_ci, [PR, "7200", "600", FULL_SHA], env=env, cwd=work)

    deadline = (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text().strip()

    assert (earlier, code, asked, deadline) == (2, 0, [*range(7600, 8201, 60), 10800], "11400")

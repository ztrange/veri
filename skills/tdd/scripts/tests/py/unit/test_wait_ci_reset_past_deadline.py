"""In-process cases for veri/wait_ci.py: a rate limit reset at or past the deadline, asked again a minute apart."""
import importlib

import pytest
from wait_ci_support import COMMITS, FULL_SHA, PR, PULL, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_asks_again_a_minute_apart_until_a_read_is_answered_when_the_reset_falls_at_or_past_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for n, reset in enumerate((1600, 1601)):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": 1000}, []

        def limited_three_times(line, clock=clock, asked=asked):
            if line == f"{COMMITS}/status":
                asked.append(clock["now"])
                if len(asked) <= 3:
                    return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, reset=reset, **__: reset)
        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_three_times)
        code, _, _ = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        recorded = (work / ".tdd" / f"ci-deadline-{FULL_SHA}").read_text().strip()
        observed.append((code, len(asked), all(b - a >= 60 for a, b in zip(asked, asked[1:], strict=False)), recorded))

    assert observed == [(0, 4, True, "1600")] * 2


def test_main_cuts_its_minute_sleep_at_the_slice_end_and_exits_3_with_no_further_read_when_the_reset_is_past_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, asked, waited = {"now": 1000}, [], []

    def always_limited(line):
        if line == f"{COMMITS}/status":
            asked.append(clock["now"])
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

    def slept(seconds):
        clock["now"] += int(float(seconds))
        waited.append(int(float(seconds)))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github, "rate_limit_reset", lambda *_, **__: 1900)
    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, bodies, always_limited)
    code, _, _ = run_cli(wait_ci, [PR, "100", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, asked, waited) == (3, [1000, 1060], [60, 40])


def test_main_makes_no_gh_call_until_a_reset_at_most_an_hour_away_then_reports_the_checks_when_refused_at_the_deadline_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    rate_limit = "gh api rate_limit --jq .resources.core.reset"
    observed = []
    for conclusion in ("success", "failure"):
        work = tmp_path / conclusion
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", conclusion)]], [], "success")
        clock, refused, early = {"now": 6000}, [], []

        def limited_until_the_reset(line, clock=clock, refused=refused):
            if line == f"{COMMITS}/status" and clock["now"] < 9600:
                refused.append(line)
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, refused=refused, early=early):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line.startswith("gh ") and refused and clock["now"] < 9600:
                    if (line, clock["now"]) != (rate_limit, 6000):
                        early.append((line, clock["now"]))
                if line == rate_limit:
                    return 0, "9600\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_until_the_reset)
        code, out, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                               env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
        observed.append((code, "gates" in out, early))

    assert observed == [(0, False, []), (1, True, [])]


def test_main_makes_no_gh_call_before_the_time_an_earlier_call_cut_at_its_slice_end_was_waiting_for_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    observed = []
    for deadline, start, reset, until, slices in ((1600, 1000, 1900, 1060, (30, 20, 540)),
                                                  (6000, 6000, 9600, 9600, (100, 100, 7200))):
        work = tmp_path / str(until)
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text(f"{deadline}\n")
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
        bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
        clock, asked = {"now": start}, []

        def limited_until(line, clock=clock, until=until):
            if line == f"{COMMITS}/status" and clock["now"] < until:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, asked=asked, reset=reset):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line.startswith("gh "):
                    asked.append(clock["now"])
                if line.startswith("gh run list "):
                    return 0, "[]", ""
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{reset}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, bodies, limited_until)
        codes, early = [], set()
        for call, span in enumerate(slices):
            asked.clear()
            code, _, _ = run_cli(wait_ci, [PR, str(span), "", FULL_SHA],
                                 env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
            codes.append(code)
            if call:
                early.update(at for at in asked if at < until)
        observed.append((codes, sorted(early)))

    assert observed == [([3, 3, 0], []), ([3, 3, 0], [])]


def test_main_with_no_head_sha_makes_no_gh_call_before_the_time_an_earlier_call_for_that_pr_was_waiting_for_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    other_sha = "f" * 40
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    other = {line.replace(FULL_SHA, other_sha).replace("pulls/1", "pulls/2"): body.replace(FULL_SHA, other_sha)
             for line, body in done.items()}
    observed = []
    for n, (refused_read, reset, until, slices) in enumerate((
            (f"{COMMITS}/status", 1900, 1060, (30, 20, 540)),
            (PULL, 1900, 1060, (30, 20, 540)),
            (f"{COMMITS}/status", 4000, 4000, (700, 100, 7200)),
            (PULL, 4000, 4000, (700, 100, 7200)))):
        work = tmp_path / str(n)
        (work / ".tdd").mkdir(parents=True)
        clock, asked = {"now": 1000}, []

        def limited_until(line, clock=clock, refused_read=refused_read, until=until):
            if line == refused_read and clock["now"] < until:
                return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")

        def slept(seconds, clock=clock):
            clock["now"] += int(float(seconds))

        def clocked(inner, clock=clock, slept=slept, asked=asked, reset=reset):
            def spy(line, **kwargs):
                if line == "date +%s":
                    return 0, f"{clock['now']}\n", ""
                if line.startswith("sleep "):
                    slept(line.split()[1])
                if line.startswith("gh "):
                    asked.append(clock["now"])
                if line == "gh api rate_limit --jq .resources.core.reset":
                    return 0, f"{reset}\n", ""
                return inner(line, **kwargs)
            fake_processes(spy)

        def call(pr, span, work=work, asked=asked):
            asked.clear()
            code, _, _ = run_cli(wait_ci, [pr, str(span), "600"],
                                 env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
            return code, list(asked)

        monkeypatch.setattr(veri.github.time, "sleep", slept)
        served(clocked, {**done, **other}, limited_until)
        first, _ = call(PR, slices[0])
        other_code, other_asked = call("https://github.com/o/r/pull/2", 540)
        second, second_asked = call(PR, slices[1])
        third, third_asked = call(PR, slices[2])
        observed.append(([first, second, third], (other_code, other_asked[:1]), sorted(set(second_asked)), third_asked[:1]))

    assert observed == [([3, 3, 0], (0, [1030]), [], [1060])] * 2 + [([3, 3, 0], (0, [1700]), [], [4000])] * 2

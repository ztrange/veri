"""In-process cases for veri/wait_ci.py: the deadline moved later by the time reads were refused."""
import importlib

import pytest
from wait_ci_support import COMMITS, FULL_SHA, PR, PULL, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_moves_the_deadline_later_by_the_refused_time_on_reaching_a_reset_past_it_and_waits_for_pending_checks_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5700}

    def limited_then_pending(line):
        if line == f"{COMMITS}/status" and clock["now"] < 7200:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7300 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_then_pending)
    codes = [run_cli(wait_ci, [PR, span, "6000", FULL_SHA],
                     env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)[0]
             for span in ("200", "7200")]

    assert (codes, mark.read_text().strip()) == ([3, 0], "7500")


def test_main_moves_the_deadline_later_by_the_refused_time_and_waits_for_pending_checks_when_the_reset_falls_just_past_it_before_the_next_minute_read_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5950}

    def limited_until_the_reset_then_pending(line):
        if line == f"{COMMITS}/status" and clock["now"] < 6005:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 6030 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "6005\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_until_the_reset_then_pending)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "5", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, mark.read_text().strip()) == (0, "6055")


def test_main_moves_the_deadline_later_by_the_whole_refused_time_when_reads_stay_refused_after_the_reset_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5700}

    def limited_past_the_reset_then_pending(line):
        if line == f"{COMMITS}/status" and clock["now"] < 7320:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7560 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_past_the_reset_then_pending)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, mark.read_text().strip()) == (0, "7620")


def test_main_goes_on_by_the_moved_deadline_when_the_same_call_polled_pending_checks_under_the_old_one_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / f"ci-deadline-{FULL_SHA}").write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock = {"now": 5700}

    def pending_then_limited_then_pending(line):
        if line == f"{COMMITS}/status" and 5760 <= clock["now"] < 7200:
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7300 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, pending_then_limited_then_pending)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, clock["now"] >= 7300) == (0, True)


def test_main_moves_the_deadline_later_only_by_the_time_since_the_first_new_refusal_after_an_answered_read_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    mark.write_text("6000\n")
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    pending = sha_bodies([[check_run("gates", FULL_SHA, "in_progress", None)]], [], "success")
    done = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, refused = {"now": 5000}, []

    def limited_twice_with_pending_between(line):
        if line == f"{COMMITS}/status" and (clock["now"] < 5100 or 5700 <= clock["now"] < 7200):
            refused.append(clock["now"])
            return (1, "", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        if "/check-runs?" in line:
            return (0, (pending if clock["now"] < 7300 else done)[line], "")

    def slept(seconds):
        clock["now"] += int(float(seconds))

    def clocked(inner):
        def spy(line, **kwargs):
            if line == "date +%s":
                return 0, f"{clock['now']}\n", ""
            if line.startswith("sleep "):
                slept(line.split()[1])
            if line == "gh api rate_limit --jq .resources.core.reset":
                return 0, "7200\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, done, limited_twice_with_pending_between)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "6000", FULL_SHA],
                         env={"VERI_POLL": "60", "VERI_CI_CEILING": "7200"}, cwd=work)

    assert (code, refused[:3], mark.read_text().strip()) == (0, [5000, 5060, 5720], "7480")


def test_main_waits_past_the_deadline_and_leaves_no_empty_keyed_mark_when_the_pr_head_read_is_refused_with_no_sha_given_issue_6239(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    clock, asked = {"now": 1000}, []

    def limited_until_the_reset(line):
        if line == PULL:
            asked.append(clock["now"])
            if clock["now"] < 1900:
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
                return 0, "1900\n", ""
            return inner(line, **kwargs)
        fake_processes(spy)

    monkeypatch.setattr(veri.github.time, "sleep", slept)
    served(clocked, bodies, limited_until_the_reset)
    code, _, _ = run_cli(wait_ci, [PR, "7200", "600"],
                         env={"VERI_POLL": "0", "VERI_CI_CEILING": "7200"}, cwd=work)
    unkeyed = sorted(mark.name for mark in (work / ".tdd").glob("ci-*-"))

    assert (code, asked[-1], unkeyed) == (0, 1900, [])

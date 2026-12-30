"""Pins of `leaf_owner.still_alive_owner` and `owner_ended`, driven through `launch_gates.launch_plan`."""
import os
import time
import types

import pytest
from veri import launch_gates

NAME = "develop-red"
OTHER = "revise-red"
STARTED = "Wed Dec 30 10:00:00 2026"
ALIVE = "supervise: refusing to launch {}: leaf {} (pid {}) is still alive in this worktree"


@pytest.fixture
def world(tmp_path, monkeypatch, fake_processes):
    top = tmp_path / "wt"
    (top / ".git").mkdir(parents=True)
    (top / ".tdd").mkdir()
    monkeypatch.chdir(top)
    for var in ("VERI_ISSUE", "VERI_STEP"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setattr(launch_gates, "HERE", str(top))
    fake = fake_processes.answers({"git -C": (0, "abc\n", ""), "ps -o": (0, STARTED + "\n", "")})
    w = types.SimpleNamespace(top=top, tdd=top / ".tdd", fake=fake, probes=[], sleeps=[], answers=10_000,
                              error=ProcessLookupError, after_sleep={})
    now_ms = [0]

    def kill(pid, sig):
        w.probes.append((pid, sig))
        if len(w.probes) > w.answers:
            raise w.error(pid)

    def sleep(seconds):
        w.sleeps.append(seconds)
        now_ms[0] += round(seconds * 1000)
        w.after_sleep.get(len(w.sleeps), lambda: None)()
        assert len(w.sleeps) < 1000

    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(time, "monotonic", lambda: now_ms[0] / 1000)
    monkeypatch.setattr(time, "sleep", sleep)
    return w


def owner(w, text):
    (w.tdd / "leaf.owner").write_text(text)


def plan():
    return launch_gates.launch_plan([NAME, "true"])


def launches():
    return isinstance(plan(), launch_gates.Launch)


def refused():
    answer = plan()
    assert isinstance(answer, launch_gates.Refusal)
    return answer.lines, answer.exit_file, answer.journal


def refusal_of_other(name=OTHER, pid="4242"):
    return (ALIVE.format(NAME, name, pid),), ".tdd/%s.exit" % NAME, None


def refusal_of_same_name(pid="4242"):
    return (ALIVE.format(NAME, NAME, pid),), None, None


@pytest.mark.parametrize("text, name, pid, probed", [
    ("4242 %s\n" % OTHER, OTHER, "4242", 4242),
    ("0042 %s\n" % OTHER, OTHER, "0042", 42),
    ("4242\n", "?", "4242", 4242),
])
def test_a_live_owner_of_another_name_is_refused_at_once(world, text, name, pid, probed):
    owner(world, text)

    assert refused() == refusal_of_other(name, pid)
    assert world.probes == [(probed, 0)]
    assert world.sleeps == []


@pytest.mark.parametrize("name", [NAME, OTHER])
def test_an_exit_file_in_the_work_trees_tdd_ends_the_owner_without_probing_or_waiting(world, name):
    owner(world, "4242 %s\n" % name)
    (world.tdd / ("%s.exit" % name)).write_text("0\n")

    assert launches()
    assert world.probes == []
    assert world.sleeps == []


def test_from_a_subdirectory_the_exit_file_is_looked_for_at_the_top_it_changes_to(world, monkeypatch):
    sub = world.top / "sub"
    (sub / ".tdd").mkdir(parents=True)
    owner(world, "4242 %s\n" % OTHER)
    (sub / ".tdd" / ("%s.exit" % OTHER)).write_text("0\n")
    monkeypatch.chdir(sub)

    assert refused() == refusal_of_other()

    (world.tdd / ("%s.exit" % OTHER)).write_text("0\n")
    monkeypatch.chdir(sub)
    assert launches()


def test_outside_any_work_tree_the_exit_file_is_looked_for_under_the_current_directory(world):
    (world.top / ".git").rmdir()
    owner(world, "4242 %s\n" % OTHER)

    assert refused() == refusal_of_other()

    (world.tdd / ("%s.exit" % OTHER)).write_text("0\n")
    assert launches()


@pytest.mark.parametrize("text", ["", "0 %s\n" % OTHER, "-1 %s\n" % OTHER, "12x %s\n" % OTHER])
def test_an_owner_file_without_a_positive_pid_launches_without_probing(world, text):
    owner(world, text)

    assert launches()
    assert world.probes == []


@pytest.mark.parametrize("error", [ProcessLookupError, PermissionError])
@pytest.mark.parametrize("name", [NAME, OTHER])
def test_an_owner_the_probe_raises_for_launches_without_waiting(world, name, error):
    owner(world, "4242 %s\n" % name)
    world.answers, world.error = 0, error

    assert launches()
    assert world.probes == [(4242, 0)]
    assert world.sleeps == []


def test_a_live_owner_under_its_recorded_start_time_is_refused(world):
    owner(world, "4242 %s\n%s\n" % (OTHER, STARTED))

    assert refused() == refusal_of_other()
    assert world.fake.calls.count("ps -o lstart= -p 4242") == 1


@pytest.mark.parametrize("name", [NAME, OTHER])
def test_a_live_pid_under_another_start_time_launches_without_waiting(world, name):
    owner(world, "4242 %s\nTue Dec 29 09:00:00 2026\n" % name)

    assert launches()
    assert world.sleeps == []


def test_a_same_name_owner_is_asked_every_tenth_of_a_second_until_it_ends(world):
    owner(world, "4242 %s\n" % NAME)
    world.answers = 3

    assert launches()
    assert world.probes == [(4242, 0)] * 4
    assert world.sleeps == [0.1] * 3


def test_a_same_name_owner_that_ends_at_thirty_seconds_is_launched_over(world):
    owner(world, "4242 %s\n" % NAME)
    world.answers = 300

    assert launches()
    assert len(world.probes) == 301
    assert world.sleeps == [0.1] * 300


def test_a_same_name_owner_still_there_at_thirty_seconds_is_refused(world):
    owner(world, "4242 %s\n" % NAME)
    world.answers = 301

    assert refused() == refusal_of_same_name()
    assert len(world.probes) == 301
    assert world.sleeps == [0.1] * 300


def test_an_exit_file_appearing_during_the_wait_ends_it(world):
    owner(world, "4242 %s\n" % NAME)
    world.after_sleep[2] = lambda: (world.tdd / ("%s.exit" % NAME)).write_text("0\n")

    assert launches()
    assert world.probes == [(4242, 0)] * 2
    assert world.sleeps == [0.1] * 2


def test_another_name_taking_over_during_the_wait_is_refused_at_that_ask(world):
    owner(world, "4242 %s\n" % NAME)
    world.after_sleep[2] = lambda: owner(world, "5151 %s\n" % OTHER)

    assert refused() == refusal_of_other(OTHER, "5151")
    assert world.sleeps == [0.1] * 2

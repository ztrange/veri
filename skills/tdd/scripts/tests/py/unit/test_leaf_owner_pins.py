"""Pins of `leaf_owner.still_alive_owner` and `owner_ended`, driven through `fused.launch`."""
import importlib
import os
import subprocess
import time
import types

import pytest

NAME = "verify-trace-rows"
STARTED = "Wed Dec 30 10:00:00 2026"


@pytest.fixture
def world(tmp_path, monkeypatch):
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(elsewhere)
    w = types.SimpleNamespace(tdd=wt / ".tdd", elsewhere=elsewhere / ".tdd", calls=[], probes=[], sleeps=[], ps=[],
                              answers=10_000, error=ProcessLookupError, ps_answer=(0, STARTED + "\n"))
    now_ms = [0]
    real_kill = os.kill

    def fake_call(name, *args, **kw):
        w.calls.append(os.path.basename(name))
        return (3, "", "") if name.endswith("stop-requested.sh") else (0, "", "")

    def kill(pid, sig):
        w.probes.append((pid, sig))
        if pid >= 2 ** 63:
            real_kill(pid, sig)
        if len(w.probes) > w.answers:
            raise w.error(pid)

    def sleep(seconds):
        w.sleeps.append(seconds)
        now_ms[0] += round(seconds * 1000)
        assert len(w.sleeps) < 1000

    def run(argv, **kw):
        assert argv[0] == "ps"
        w.ps.append((argv, kw["env"]["LC_ALL"], kw["env"]["TZ"]))
        if isinstance(w.ps_answer, type):
            raise w.ps_answer()
        return subprocess.CompletedProcess(argv, *w.ps_answer)

    monkeypatch.setattr(fused, "call", fake_call)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(time, "monotonic", lambda: now_ms[0] / 1000)
    monkeypatch.setattr(time, "sleep", sleep)

    def launch(name=NAME):
        fused.launch("1", str(wt), name, "build-verify-prompt.sh", env={}, out="o", err="e")

    def refusal(name=NAME):
        with pytest.raises(fused.Stop) as stop:
            launch(name)
        assert "detach-leaf.sh" not in w.calls
        return stop.value.code, stop.value.what

    w.launch, w.refusal = launch, refusal
    return w


def owner(w, text):
    (w.tdd / "leaf.owner").write_text(text)


def refused_as(name, pid):
    return 2, "leaf %s (pid %s) is still alive in this worktree" % (name, pid)


def launched(w):
    w.launch()
    return w.calls[-1] == "detach-leaf.sh"


def test_no_owner_file_launches_without_probing(world):
    assert launched(world)
    assert world.probes == []


def test_an_owner_file_that_cannot_be_opened_launches(world):
    (world.tdd / "leaf.owner").mkdir()

    assert launched(world)
    assert world.probes == []


def test_an_owner_file_that_is_not_text_raises_a_decode_error(world):
    (world.tdd / "leaf.owner").write_bytes(b"\xff\xfe 1\n")

    with pytest.raises(UnicodeDecodeError):
        world.launch()


@pytest.mark.parametrize("text, name, pid, probed", [
    ("4242 %s\n" % NAME, NAME, "4242", 4242),
    ("4242 develop-red\n", "develop-red", "4242", 4242),
    ("  4242   develop red  \n", "develop red", "4242", 4242),
    ("0042 develop-red\n", "develop-red", "0042", 42),
    ("4242\n", "?", "4242", 4242),
    ("1 develop-red", "develop-red", "1", 1),
])
def test_a_live_owner_is_refused_by_name_and_pid(world, text, name, pid, probed):
    owner(world, text)

    assert world.refusal() == refused_as(name, pid)
    assert world.probes == [(probed, 0)]
    assert world.ps == []
    assert world.sleeps == []


@pytest.mark.parametrize("text", ["", "\n", "0 develop-red\n", "00 develop-red\n", "-1 develop-red\n",
                                  "+5 develop-red\n", "12x develop-red\n", "develop-red\n", "\n4242 develop-red\n"])
def test_a_first_line_without_a_positive_pid_launches_without_probing(world, text):
    owner(world, text)

    assert launched(world)
    assert world.probes == []


@pytest.mark.parametrize("error", [ProcessLookupError, PermissionError, OSError])
def test_a_pid_the_probe_raises_an_os_error_for_launches(world, error):
    owner(world, "4242 develop-red\n")
    world.answers, world.error = 0, error

    assert launched(world)
    assert world.probes == [(4242, 0)]


def test_a_pid_too_large_for_the_probe_raises_overflow(world):
    owner(world, "99999999999999999999 develop-red\n")

    with pytest.raises(OverflowError):
        world.launch()


def test_an_exit_file_under_the_worktree_ends_another_names_owner_without_probing(world):
    owner(world, "4242 develop-red\n")
    (world.tdd / "develop-red.exit").write_text("0\n")

    assert launched(world)
    assert world.probes == []


def test_an_exit_file_under_the_current_directory_only_leaves_the_owner_alive(world):
    owner(world, "4242 develop-red\n")
    (world.elsewhere / "develop-red.exit").write_text("0\n")

    assert world.refusal() == refused_as("develop-red", "4242")


def test_an_owner_with_no_name_is_ended_by_a_file_named_dot_exit(world):
    owner(world, "4242\n")
    (world.tdd / ".exit").write_text("0\n")

    assert launched(world)
    assert world.probes == []


@pytest.mark.parametrize("line2", [STARTED, "  %s  " % STARTED])
def test_a_live_owner_under_its_recorded_start_time_is_refused(world, line2):
    owner(world, "0042 develop-red\n%s\n" % line2)

    assert world.refusal() == refused_as("develop-red", "0042")
    assert world.ps == [(["ps", "-o", "lstart=", "-p", "42"], "C", "UTC")]


def test_a_live_pid_under_another_start_time_launches(world):
    owner(world, "4242 develop-red\nTue Dec 29 09:00:00 2026\n")

    assert launched(world)
    assert len(world.ps) == 1


@pytest.mark.parametrize("answer", [(1, ""), (1, "another time\n"), (0, ""), FileNotFoundError, PermissionError])
def test_a_start_time_ps_cannot_give_leaves_the_owner_alive(world, answer):
    owner(world, "4242 develop-red\nTue Dec 29 09:00:00 2026\n")
    world.ps_answer = answer

    assert world.refusal() == refused_as("develop-red", "4242")


def test_a_blank_second_line_asks_ps_nothing(world):
    owner(world, "4242 develop-red\n   \n%s\n" % STARTED)

    assert world.refusal() == refused_as("develop-red", "4242")
    assert world.ps == []


def finished_same_name_owner(w, answers):
    owner(w, "4242 %s\n" % NAME)
    (w.tdd / ("%s.exit" % NAME)).write_text("0\n")
    w.answers = answers


def test_a_same_name_owner_already_gone_launches_without_sleeping(world):
    finished_same_name_owner(world, 0)

    assert launched(world)
    assert world.probes == [(4242, 0)]
    assert world.sleeps == []


def test_a_same_name_owner_is_asked_every_tenth_of_a_second_until_it_ends(world):
    finished_same_name_owner(world, 3)

    assert launched(world)
    assert world.probes == [(4242, 0)] * 4
    assert world.sleeps == [0.1] * 3


def test_a_same_name_owner_that_ends_at_thirty_seconds_is_launched_over(world):
    finished_same_name_owner(world, 300)

    assert launched(world)
    assert len(world.probes) == 301
    assert world.sleeps == [0.1] * 300


def test_a_same_name_owner_still_there_at_thirty_seconds_is_refused(world):
    finished_same_name_owner(world, 301)

    assert world.refusal() == refused_as(NAME, "4242")
    assert len(world.probes) == 301
    assert world.sleeps == [0.1] * 300
    assert (world.tdd / ("%s.exit" % NAME)).exists()

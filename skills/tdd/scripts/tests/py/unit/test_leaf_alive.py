"""`leaf_alive.live_leaf`: the leaf an owner file names while it is alive, with `ps` and the pid probe faked."""
import importlib
import os
import time

import pytest

STARTED = "Wed Dec 30 10:00:00 2026"


def test_6635_live_leaf_answers_the_pid_as_written_and_the_rest_of_the_line_as_the_name_of_a_live_owner(
        tmp_path, monkeypatch, fake_processes):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("0042   verify  trace rows  \n%s\n" % STARTED)
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"ps -o lstart= -p 42": (0, STARTED + "\n", "")})

    def kill(pid, sig):
        if (pid, sig) != (42, 0):
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)

    assert leaf_alive.live_leaf(str(ownerfile)) == ("0042", "verify  trace rows")


def test_6635_live_leaf_answers_an_empty_name_for_a_live_pid_alone_on_one_line_with_no_start_time(
        tmp_path, monkeypatch, fake_processes):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242\n")
    monkeypatch.chdir(tmp_path)

    def kill(pid, sig):
        if (pid, sig) != (4242, 0):
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)

    assert leaf_alive.live_leaf(str(ownerfile)) == ("4242", "")


@pytest.mark.parametrize("in_its_place", [None, os.mkdir], ids=["no such file", "a directory"])
def test_6635_live_leaf_answers_none_when_the_owner_file_cannot_be_opened(tmp_path, in_its_place):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    if in_its_place:
        in_its_place(ownerfile)

    assert leaf_alive.live_leaf(str(ownerfile)) is None


@pytest.mark.parametrize("text", ["", "0\n", "-5\n", "+5\n", "1_0\n", "abc\n", "1\u0661\n"],
                         ids=["empty file", "0", "-5", "+5", "1_0", "abc", "non-ASCII digit"])
def test_6635_live_leaf_answers_none_when_the_first_field_is_not_a_positive_decimal_number(
        tmp_path, monkeypatch, text):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text(text)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    assert leaf_alive.live_leaf(str(ownerfile)) is None, text


@pytest.mark.parametrize("error", [ProcessLookupError, PermissionError])
def test_6635_live_leaf_answers_none_when_the_pid_probe_raises_an_oserror(tmp_path, monkeypatch, error):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242 verify\n")
    monkeypatch.chdir(tmp_path)

    def kill(pid, sig):
        if (pid, sig) == (4242, 0):
            raise error(pid)

    monkeypatch.setattr(os, "kill", kill)

    assert leaf_alive.live_leaf(str(ownerfile)) is None


def test_6635_live_leaf_answers_none_when_the_start_time_on_line_2_differs_from_the_one_ps_gives_for_the_live_pid(
        tmp_path, monkeypatch, fake_processes):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242 verify\n%s\n" % STARTED)
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"ps -o lstart= -p 4242": (0, "Wed Dec 30 11:30:00 2026\n", "")})
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    assert leaf_alive.live_leaf(str(ownerfile)) is None


@pytest.mark.parametrize("ps_answer", [(1, "", ""), (0, "", ""), FileNotFoundError],
                         ids=["ps exits non-zero", "ps prints nothing", "no ps"])
def test_6635_live_leaf_still_answers_a_live_owner_with_a_start_time_on_line_2_when_ps_gives_none_for_its_pid(
        tmp_path, monkeypatch, fake_processes, ps_answer):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242 verify\n%s\n" % STARTED)
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"ps -o lstart= -p 4242": ps_answer})
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    assert leaf_alive.live_leaf(str(ownerfile)) == ("4242", "verify")


def test_6635_live_leaf_given_no_root_answers_none_when_the_owners_exit_file_exists_under_the_current_directory(
        tmp_path, monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242 verify\n")
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    (cwd / ".tdd" / "verify.exit").write_text("0\n")
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    assert leaf_alive.live_leaf(str(ownerfile)) is None


def test_6635_live_leaf_looks_for_the_owners_exit_file_under_the_given_root_and_not_under_the_current_directory(
        tmp_path, monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242 verify\n")
    root, cwd = tmp_path / "root", tmp_path / "cwd"
    (root / ".tdd").mkdir(parents=True)
    (cwd / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    (cwd / ".tdd" / "verify.exit").write_text("0\n")
    assert leaf_alive.live_leaf(str(ownerfile), str(root)) == ("4242", "verify")

    (cwd / ".tdd" / "verify.exit").rename(root / ".tdd" / "verify.exit")
    assert leaf_alive.live_leaf(str(ownerfile), str(root)) is None


def test_6635_ends_in_time_answers_true_at_the_first_false_ask_having_asked_at_once_and_then_every_tenth_of_a_second(
        monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    now_ms = [0]
    monkeypatch.setattr(time, "monotonic", lambda: now_ms[0] / 1000)
    monkeypatch.setattr(time, "sleep", lambda seconds: now_ms.__setitem__(0, now_ms[0] + round(seconds * 1000)))
    answers = iter([True, True, True, False])
    asked_at_ms = []

    def alive():
        asked_at_ms.append(now_ms[0])
        return next(answers)

    assert leaf_alive.ends_in_time(alive) is True
    assert asked_at_ms == [0, 100, 200, 300]


def test_6635_ends_in_time_answers_false_at_the_first_ask_30_seconds_or_more_after_the_start_and_asks_no_more(
        monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    now_ms = [0]
    asked_at_ms = []

    def sleep(seconds):
        now_ms[0] += round(seconds * 1000)
        if now_ms[0] > 60_000:
            pytest.fail("still waiting %d ms after the start" % now_ms[0])

    def alive():
        asked_at_ms.append(now_ms[0])
        return True

    monkeypatch.setattr(time, "monotonic", lambda: now_ms[0] / 1000)
    monkeypatch.setattr(time, "sleep", sleep)

    assert leaf_alive.ends_in_time(alive) is False
    assert asked_at_ms == list(range(0, 30_001, 100))
    assert leaf_alive.OWNER_EXIT_WAIT == 30.0


def test_6635_live_leaf_raises_unicodedecodeerror_for_an_owner_file_that_is_not_utf_8(tmp_path, monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_bytes(b"4242 verify\xff\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    with pytest.raises(UnicodeDecodeError):
        leaf_alive.live_leaf(str(ownerfile))


def test_6635_live_leaf_raises_overflowerror_for_a_pid_too_large_for_os_kill(tmp_path, monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("99999999999999999999 verify\n")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(OverflowError):
        leaf_alive.live_leaf(str(ownerfile))


def test_6635_live_leaf_answers_none_for_an_owner_with_no_name_when_the_file_named_only_dot_exit_exists(
        tmp_path, monkeypatch):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / ".exit").write_text("0\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    assert leaf_alive.live_leaf(str(ownerfile)) is None


def test_6635_live_leaf_answers_a_live_owner_whose_start_time_on_line_2_has_whitespace_around_the_one_ps_gives(
        tmp_path, monkeypatch, fake_processes):
    leaf_alive = importlib.import_module("veri.leaf_alive")
    ownerfile = tmp_path / "leaf.owner"
    ownerfile.write_text("4242 verify\n \t%s \t\n" % STARTED)
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"ps -o lstart= -p 4242": (0, STARTED + "\n", "")})
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)

    assert leaf_alive.live_leaf(str(ownerfile)) == ("4242", "verify")

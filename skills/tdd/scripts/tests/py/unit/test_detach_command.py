"""In-process cases for veri/detach_command.py, the module detach-command.sh is a shim over."""
import calendar
import importlib
import os
import signal
import subprocess
import time

import pytest

USAGE = "usage: detach-command.sh start <name> <cmd> [args…] | wait <name> [max-seconds] [--total <seconds>]\n"
STARTED = "Thu Nov 11 09:00:00 2026"


def fake_start_time(monkeypatch):
    """Answer pid_file's ps lstart read with STARTED for any pid."""
    for name in ("pid_file", "veri.pid_file"):
        monkeypatch.setattr(importlib.import_module(name), "ps_field", lambda field, pid: STARTED, raising=True)


@pytest.fixture
def detach_command():
    return importlib.import_module("veri.detach_command")


def test_main_refuses_bad_arguments_starts_once_writing_the_pid_and_waits_with_0_to_3(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    fake = fake_processes.answers({"sh ": (0, "", "")})
    fake_start_time(monkeypatch)
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    for argv in ([], ["start", "x"], ["bogus", "x"]):
        code = detach_command.main(argv)
        assert (argv, code, capsys.readouterr(), fake.calls) == (argv, 2, ("", USAGE), [])

    code = detach_command.main(["start", "x", "true"])
    assert (code, capsys.readouterr(), len(fake.calls)) == (0, ("", ""), 1)
    assert (tmp_path / ".tdd" / "x.pid").read_text() == "4242\n" + STARTED + "\n"

    (tmp_path / ".tdd" / "x.pid").unlink()
    (tmp_path / ".tdd" / "x.exit").write_text("7\n")
    code = detach_command.main(["wait", "x"])
    assert (code, capsys.readouterr().out) == (1, "7\n")

    (tmp_path / ".tdd" / "x.exit").unlink()
    code = detach_command.main(["wait", "x"])
    assert code == 2

    (tmp_path / ".tdd" / "x.pid").write_text("4242\n")
    monkeypatch.setattr(os, "kill", lambda pid, signum: None)
    code = detach_command.main(["wait", "x", "0"])
    assert code == 3


def test_start_removes_a_stale_exit_truncates_out_overwrites_pid_in_place_and_prints_nothing(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    at_launch = []

    def launch(line, **kwargs):
        at_launch.append(((tdd / "x.exit").exists(), (tdd / "x.out").read_text()))
        return (0, "", "")

    fake_processes.answers({"sh ": launch})
    fake_start_time(monkeypatch)

    (tdd / "x.exit").write_text("7\n")
    (tdd / "x.out").write_text("old output\n")
    (tdd / "x.pid").write_text("99999999\n")
    inodes = ((tdd / "x.out").stat().st_ino, (tdd / "x.pid").stat().st_ino)

    code = detach_command.main(["start", "x", "true"])
    assert (code, capsys.readouterr()) == (0, ("", ""))
    assert at_launch == [(False, "")]
    assert ((tdd / "x.out").stat().st_ino, (tdd / "x.pid").stat().st_ino) == inodes
    assert ((tdd / "x.pid").read_text(), (tdd / "x.exit").exists()) == ("4242\n" + STARTED + "\n", False)

    code = detach_command.main(["start", "x", "true"])
    assert (code, capsys.readouterr(), at_launch[1:]) == (0, ("", ""), [(False, "")])


def test_start_launches_the_exit_recording_wrapper_through_detach_with_dev_null_in_and_out_for_both_streams(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    launches = []

    def launch(line, stdin, stdout, stderr, **kwargs):
        null = stdin == subprocess.DEVNULL or (
            hasattr(stdin, "fileno") and os.fstat(stdin.fileno()).st_rdev == os.stat(os.devnull).st_rdev)
        for stream, text in ((stdout, b"out "), (stderr, b"err")):
            if hasattr(stream, "fileno"):
                os.write(stream.fileno(), text)
        launches.append((fake.argvs[-1], null))
        return (0, "", "")

    fake = fake_processes.answers({"sh ": launch})
    fake_start_time(monkeypatch)

    code = detach_command.main(["start", "x", "printf", "%s", "a b"])
    wrapper = '"$@"; rc=$?; echo "$rc" > "$0.tmp"; mv "$0.tmp" "$0"'
    assert launches == [(["sh", "-c", wrapper, ".tdd/x.exit", "printf", "%s", "a b"], True)]
    assert ((tdd / "x.out").read_text(), code, capsys.readouterr()) == ("out err", 0, ("", ""))


def test_start_with_no_tdd_directory_raises_naming_the_out_file_launching_nothing_and_creating_no_file(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({})

    with pytest.raises(FileNotFoundError) as raised:
        detach_command.main(["start", "x", "true"])
    assert (raised.value.filename, fake.calls, list(tmp_path.iterdir())) == (".tdd/x.out", [], [])


def test_main_refuses_start_alone_and_an_empty_mode_like_no_arguments_touching_nothing(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    for name, text in (("x.exit", "7\n"), ("x.out", "old\n"), ("x.pid", "99\n"), (".exit", "5\n")):
        (tdd / name).write_text(text)
    before = {path.name: (path.read_text(), path.stat().st_mtime_ns) for path in tdd.iterdir()}
    fake = fake_processes.answers({})

    for argv in ([], ["start"], ["", "x"]):
        code = detach_command.main(argv)
        assert (argv, code, capsys.readouterr(), fake.calls) == (argv, 2, ("", USAGE), [])
    after = {path.name: (path.read_text(), path.stat().st_mtime_ns) for path in tdd.iterdir()}
    assert (after, sorted(p.name for p in tmp_path.iterdir())) == (before, [".tdd"])


def test_wait_refuses_a_max_seconds_not_all_ascii_digits_before_reading_any_file_but_not_an_empty_one(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.exit").write_text("0\n")
    (tdd / "x.pid").write_text("4242\n")
    kills = []
    monkeypatch.setattr(os, "kill", lambda pid, signum: kills.append(pid))
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    for max_seconds in ("abc", "1.5", "10+5", "-1", " 5"):
        code = detach_command.main(["wait", "x", max_seconds])
        assert (max_seconds, code, capsys.readouterr(), kills) == (max_seconds, 2, ("", USAGE), [])

    code = detach_command.main(["wait", "x", ""])
    assert (code != 2, capsys.readouterr().err) == (True, "")


def test_wait_answers_a_recorded_code_over_a_dead_pid_and_rechecks_the_exit_file_after_a_dead_pid(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    (tdd / "x.exit").write_text("5\n")

    def dead(pid, signum):
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", dead)
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr()) == (1, ("5\n", ""))

    (tdd / "x.exit").unlink()

    def records_then_dies(pid, signum):
        (tdd / "x.exit").write_text("4\n")
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", records_then_dies)
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr()) == (1, ("4\n", ""))


def test_wait_answers_a_recorded_code_over_a_dead_pid_before_probing_the_pid(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    (tdd / "x.exit").write_text("6\n")
    kills = []

    def dead(pid, signum):
        kills.append((pid, signum))
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", dead)
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr(), kills) == (1, ("6\n", ""), [])


def test_wait_reads_the_exit_file_as_test_f_and_cat_do_stripping_trailing_newlines_and_following_a_symlink(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")

    def dead(pid, signum):
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", dead)
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    (tdd / "x.exit").write_text(" 7 \n\n")
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr()) == (1, (" 7 \n", ""))

    (tdd / "x.exit").write_text("0\n\n")
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr()) == (0, ("", ""))

    (tdd / "x.exit").unlink()
    (tmp_path / "recorded").write_text("3\n")
    (tdd / "x.exit").symlink_to(tmp_path / "recorded")
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr()) == (1, ("3\n", ""))

    (tdd / "x.exit").unlink()
    (tdd / "x.exit").mkdir()
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr()) == (2, ("", ""))


def test_wait_reads_a_missing_empty_unparsable_esrch_or_eperm_pid_file_as_dead_answering_2_silently(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    def alive(pid, signum):
        return None

    def esrch(pid, signum):
        raise ProcessLookupError

    def eperm(pid, signum):
        raise PermissionError

    for label, pid_text, kill in (("missing", None, alive), ("empty", "", alive),
                                  ("abc", "abc\n", alive), ("1_2", "1_2\n", alive),
                                  ("ESRCH", "4242\n", esrch), ("EPERM", "4242\n", eperm)):
        if pid_text is not None:
            (tdd / "x.pid").write_text(pid_text)
        monkeypatch.setattr(os, "kill", kill)
        code = detach_command.main(["wait", "x", "0"])
        assert (label, code, capsys.readouterr(), (tdd / "x.exit").exists()) == (
            label, 2, ("", ""), False)

    kills = []
    (tdd / "x.pid").write_text("-4242\n")
    monkeypatch.setattr(os, "kill", lambda pid, signum: kills.append((pid, signum)))
    code = detach_command.main(["wait", "x", "0"])
    assert (code, capsys.readouterr(), kills) == (3, ("", ""), [(-4242, 0)])


def test_wait_parses_the_pid_file_as_bash_kill_does_blanks_a_plus_and_leading_zeros_passing_0_and_negatives_on(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    for pid_text, pid in ((" +007 \t\n", 7), ("\t 0 \n", 0), (" -0012\n", -12)):
        kills = []
        (tdd / "x.pid").write_text(pid_text)
        monkeypatch.setattr(os, "kill", lambda pid, signum, kills=kills: kills.append((pid, signum)))
        code = detach_command.main(["wait", "x", "0"])
        assert (pid_text, code, capsys.readouterr(), kills) == (pid_text, 3, ("", ""), [(pid, 0)])


def test_wait_takes_an_absent_or_empty_max_as_590_makes_one_round_for_0_and_ignores_arguments_past_max(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.delenv("VERI_POLL", raising=False)
    now = [1000.0]
    sleeps, kills = [], []

    def fake_sleep(seconds):
        sleeps.append(float(seconds))
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(os, "kill", lambda pid, signum: kills.append((pid, signum)))

    for label, rest, rounds in (("absent", [], 591), ("empty", [""], 591), ("0", ["0"], 1),
                                ("past max", ["2", "junk", "-x"], 3)):
        sleeps.clear()
        kills.clear()
        code = detach_command.main(["wait", "x", *rest])
        assert (label, code, capsys.readouterr(), len(kills), sleeps) == (
            label, 3, ("", ""), rounds, [1.0] * (rounds - 1))


def test_wait_counts_whole_wall_clock_seconds_as_bash_seconds_does_so_10_9_to_11_0_is_1(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.delenv("VERI_POLL", raising=False)
    clock = iter([10.9, 11.0, 12.0, 13.0])
    sleeps, kills = [], []
    monkeypatch.setattr(time, "time", lambda: next(clock))
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(float(seconds)))
    monkeypatch.setattr(os, "kill", lambda pid, signum: kills.append((pid, signum)))

    code = detach_command.main(["wait", "x", "1"])
    assert (code, capsys.readouterr(), kills, sleeps) == (3, ("", ""), [(4242, 0)], [])


def test_wait_reads_a_leading_zero_max_as_bash_octal_so_010_is_8_and_08_09_never_time_out_writing_stderr_each_round(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    monkeypatch.delenv("VERI_POLL", raising=False)
    now = [1000.0]
    sleeps, kills = [], []

    def fake_sleep(seconds):
        sleeps.append(float(seconds))
        now[0] += float(seconds)

    def alive_until_100th(pid, signum):
        kills.append(pid)
        if len(kills) > 100:
            raise ProcessLookupError
        if len(kills) == 100:
            (tdd / "x.exit").write_text("0\n")

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(os, "kill", alive_until_100th)

    for max_seconds, code_wanted, rounds, err_lines in (("010", 3, 9, 0), ("08", 0, 100, 100),
                                                        ("09", 0, 100, 100)):
        (tdd / "x.pid").write_text("4242\n")
        (tdd / "x.exit").unlink(missing_ok=True)
        sleeps.clear()
        kills.clear()
        code = detach_command.main(["wait", "x", max_seconds])
        out, err = capsys.readouterr()
        lines = err.splitlines()
        assert (max_seconds, code, out, len(lines), all(lines), len(kills), sleeps) == (
            max_seconds, code_wanted, "", err_lines, True, rounds, [1.0] * (rounds if code_wanted == 0 else rounds - 1))


def test_wait_sleeps_veri_poll_seconds_between_rounds_1_when_unset_or_empty_and_0_05_or_0_as_given(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    now = [1000.0]
    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(float(seconds))
        now[0] += 1

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(os, "kill", lambda pid, signum: None)

    for poll, slept in ((None, 1.0), ("", 1.0), ("0.05", 0.05), ("0", 0.0)):
        if poll is None:
            monkeypatch.delenv("VERI_POLL", raising=False)
        else:
            monkeypatch.setenv("VERI_POLL", poll)
        sleeps.clear()
        code = detach_command.main(["wait", "x", "2"])
        assert (poll, code, capsys.readouterr(), sleeps) == (poll, 3, ("", ""), [slept, slept])


def test_wait_sleeps_a_leading_dot_veri_poll_as_sleep_reads_it_with_nothing_on_stderr(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    now = [1000.0]
    sleeps = []

    def fake_time():
        now[0] += 1
        return now[0]

    monkeypatch.setattr(time, "time", fake_time)
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(float(seconds)))
    monkeypatch.setattr(os, "kill", lambda pid, signum: None)
    monkeypatch.setenv("VERI_POLL", ".5")

    code = detach_command.main(["wait", "x", "2"])
    assert (code, capsys.readouterr(), sleeps) == (3, ("", ""), [0.5])


def test_wait_pauses_1_second_for_an_unset_or_empty_veri_poll_and_0_or_0_05_as_given_between_rounds_with_nothing_on_stderr_1155(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    sleeps = []
    kills = []

    def fake_sleep(seconds):
        sleeps.append(float(seconds))
        if len(sleeps) == 2:
            (tdd / "x.exit").write_text("0\n")

    monkeypatch.setattr(time, "time", lambda: 1000.0)
    monkeypatch.setattr(time, "sleep", fake_sleep)

    def alive_for_100_probes(pid, signum):
        kills.append(pid)
        if len(kills) > 100:
            raise ProcessLookupError

    monkeypatch.setattr(os, "kill", alive_for_100_probes)

    for poll, paused in ((None, 1.0), ("", 1.0), ("0", 0.0), ("0.05", 0.05)):
        if poll is None:
            monkeypatch.delenv("VERI_POLL", raising=False)
        else:
            monkeypatch.setenv("VERI_POLL", poll)
        (tdd / "x.exit").unlink(missing_ok=True)
        sleeps.clear()
        kills.clear()
        code = detach_command.main(["wait", "x", "60"])
        assert (poll, code, capsys.readouterr(), sleeps) == (poll, 0, ("", ""), [paused, paused])


@pytest.fixture
def run(tmp_path, run_cli, detach_command):
    (tmp_path / ".tdd").mkdir()

    def call(*argv):
        return run_cli(detach_command, list(argv), env={"VERI_POLL": "0.05"}, cwd=tmp_path)

    return call


def test_start_returns_at_once_wait_gives_the_recorded_code_3_while_running_and_2_for_a_death(
        tmp_path, monkeypatch, run, fake_processes):
    tdd = tmp_path / ".tdd"
    fake_processes.answers({"sh ": (0, "", "")})
    fake_start_time(monkeypatch)
    alive = [True]

    def kill(pid, signum):
        if not alive[0]:
            raise ProcessLookupError

    monkeypatch.setattr(os, "kill", kill)

    assert run("start", "ran", "blocker") == (0, "", "")
    assert run("wait", "ran", "0") == (3, "", "")
    (tdd / "ran.exit").write_text("7\n")
    assert run("wait", "ran", "30")[0] == 1

    assert run("start", "died", "killer") == (0, "", "")
    alive[0] = False
    assert run("wait", "died", "30") == (2, "", "")


def test_wait_exits_1_printing_the_recorded_code_for_a_command_that_finished_non_zero(
        tmp_path, run):
    (tmp_path / ".tdd" / "red.exit").write_text("2\n")

    assert run("wait", "red", "30") == (1, "2\n", "")


def test_wait_refuses_a_max_seconds_that_is_a_word_with_exit_2_and_the_usage_line_while_the_command_runs(
        tmp_path, monkeypatch, run):
    (tmp_path / ".tdd" / "word.pid").write_text("4242\n")
    monkeypatch.setattr(os, "kill", lambda pid, signum: None)

    assert run("wait", "word", "abc") == (2, "", USAGE)


def test_wait_refuses_a_max_seconds_that_is_a_word_with_exit_2_and_the_usage_line_when_the_exit_file_already_holds_0(
        tmp_path, run):
    (tmp_path / ".tdd" / "fin.exit").write_text("0\n")

    assert run("wait", "fin", "abc") == (2, "", USAGE)


def _refused_poll(poll, tmp_path, monkeypatch, run_cli, detach_command):
    (tmp_path / ".tdd").mkdir(exist_ok=True)
    (tmp_path / ".tdd" / "poll.pid").write_text(f"{os.getpid()}\n")
    (tmp_path / ".tdd" / "poll.exit").unlink(missing_ok=True)
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    code, out, err = run_cli(detach_command, ["wait", "poll", "1"], env={"VERI_POLL": poll}, cwd=tmp_path)
    return (poll, code, out, err.count("\n"), "VERI_POLL" in err, poll in err, sleeps)


def test_wait_refuses_a_veri_poll_of_abc_or_minus_1_with_exit_2_and_one_stderr_line_naming_it_before_any_round(
        tmp_path, monkeypatch, run_cli, detach_command):
    for poll in ("abc", "-1"):
        assert _refused_poll(poll, tmp_path, monkeypatch, run_cli, detach_command) == (poll, 2, "", 1, True, True, [])


def test_wait_refuses_a_veri_poll_that_sleep_accepted_1e_1_0_1s_1m_with_exit_2_and_one_stderr_line_naming_it_before_any_round(
        tmp_path, monkeypatch, run_cli, detach_command):
    for poll in ("1e-1", "0.1s", "1m"):
        assert _refused_poll(poll, tmp_path, monkeypatch, run_cli, detach_command) == (poll, 2, "", 1, True, True, [])


def test_a_mode_other_than_start_or_wait_exits_2_with_exactly_the_usage_line_on_stderr_and_nothing_on_stdout(
        tmp_path, run_cli, detach_command):
    (tmp_path / ".tdd").mkdir()

    assert run_cli(detach_command, ["bogus", "x"], cwd=tmp_path) == (2, "", USAGE)


def test_wait_alone_on_a_red_command_whose_output_names_no_test_file_exits_1_with_the_code_2912(
        tmp_path, run):
    (tmp_path / ".tdd" / "red.exit").write_text("2\n")
    (tmp_path / ".tdd" / "red.out").write_text("FAILED: something broke\n")

    assert run("wait", "red", "--alone", "make test TESTS={}") == (1, "2\n", "")


def test_start_passes_a_trailing_alone_and_its_value_to_the_command_unchanged_2955(
        tmp_path, monkeypatch, run, detach_command, fake_processes):
    fake = fake_processes.answers({"sh ": (0, "", "")})
    fake_start_time(monkeypatch)

    code = run("start", "x", "sh", "-c", 'printf %s "$*"', "_", "--alone", "x")[0]

    assert (code, [args[4:] for args in fake.argvs]) == (
        0, [["sh", "-c", 'printf %s "$*"', "_", "--alone", "x"]])


def test_wait_returns_2_within_one_poll_when_stop_holds_now_and_keeps_waiting_otherwise_3375(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.setenv("VERI_POLL", "1")
    monkeypatch.setattr(os, "kill", lambda pid, signum: None)
    now = [1000.0]
    slept = []

    def fake_sleep(seconds):
        slept.append(float(seconds))
        now[0] += float(seconds)

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    for mode in ("at-ledger", "at-leaf"):
        (tdd / "stop").write_text(mode + "\n")
        slept.clear()
        code = detach_command.main(["wait", "x", "5"])
        assert (mode, code, sum(slept) >= 5) == (mode, 3, True)

    (tdd / "stop").write_text("now\n")
    slept.clear()
    code = detach_command.main(["wait", "x", "100"])
    assert (code, sum(slept) <= 1, capsys.readouterr().err) == (2, True, "")


def test_wait_reads_the_pid_from_line_1_of_a_pid_file_whose_line_2_holds_a_start_time(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\nThu Nov 11 09:00:00 2026\n")
    kills = []
    monkeypatch.setattr(os, "kill", lambda pid, signum: kills.append((pid, signum)))
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    code = detach_command.main(["wait", "x", "0"])

    assert (code, capsys.readouterr(), kills) == (3, ("", ""), [(4242, 0)])


def test_wait_total_stops_the_process_group_of_a_command_still_running_past_the_bound_and_exits_2_naming_it_4264(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.setenv("VERI_POLL", "1")
    monkeypatch.setenv("VERI_STOP_KILL_GRACE", "0")
    group = {"alive": True, "signals": []}

    def kill(pid, signum):
        if not group["alive"]:
            raise ProcessLookupError

    def killpg(pgid, signum):
        if not group["alive"]:
            raise ProcessLookupError
        group["signals"].append((pgid, signum))
        group["alive"] = False

    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", killpg)
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    code = detach_command.main(["wait", "x", "--total", "1"])
    err = capsys.readouterr().err

    assert (code, group["signals"], group["alive"], err, 1001 <= now[0] < 1590) == (
        2, [(4242, signal.SIGTERM)], False,
        "detach-command.sh: still running past --total 1 seconds; stopped its process group\n", True)


def test_wait_total_counts_from_the_start_the_pid_file_records_so_a_wait_called_past_the_bound_exits_2_at_once_4264(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\nWed Nov 11 09:00:00 2026\n")
    fake_processes.answers({"ps ": (0, "Wed Nov 11 09:00:00 2026\n", "")})
    monkeypatch.setenv("VERI_POLL", "1")
    monkeypatch.setenv("VERI_STOP_KILL_GRACE", "0")
    group = {"alive": True, "signals": []}

    def kill(pid, signum):
        if not group["alive"]:
            raise ProcessLookupError

    def killpg(pgid, signum):
        if not group["alive"]:
            raise ProcessLookupError
        group["signals"].append((pgid, signum))
        group["alive"] = False

    now = [calendar.timegm((2026, 11, 11, 9, 0, 10, 0, 0, 0))]
    slept = []

    def fake_sleep(seconds):
        slept.append(float(seconds))
        now[0] += float(seconds)

    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", killpg)
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    code = detach_command.main(["wait", "x", "--total", "5"])
    err = capsys.readouterr().err

    assert (code, group["signals"], sum(slept), err.count("\n"), "--total 5" in err) == (
        2, [(4242, signal.SIGTERM)], 0, 1, True)


def test_wait_refuses_a_total_that_is_not_a_whole_number_with_the_usage_line_and_exit_2_4264(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.exit").write_text("0\n")

    for argv in (*(["wait", "x", "--total", total] for total in ("abc", "1.5", "-1", " 5", "")),
                 ["wait", "x", "--total"], ["wait", "x", "30", "--total"]):
        code = detach_command.main(argv)
        assert (argv, code, capsys.readouterr()) == (argv, 2, ("", USAGE))


def test_wait_total_signals_no_process_group_when_the_live_pid_started_at_another_time_than_recorded_and_exits_2_4264(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\nWed Nov 11 09:00:00 2026\n")
    monkeypatch.setenv("VERI_POLL", "1")
    monkeypatch.setenv("VERI_STOP_KILL_GRACE", "0")
    fake_processes.answers({"ps ": (0, "Thu Nov 12 10:00:00 2026\n", "")})
    signals = []
    now = [calendar.timegm((2026, 11, 11, 9, 0, 10, 0, 0, 0))]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(os, "kill", lambda pid, signum: None)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: signals.append((pgid, signum)))
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    code = detach_command.main(["wait", "x", "--total", "5"])

    assert (code, signals) == (2, [])


def test_wait_total_sends_kill_only_after_the_grace_when_the_group_outlives_term_4264(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.setenv("VERI_POLL", "1")
    monkeypatch.setenv("VERI_STOP_KILL_GRACE", "3")
    group = {"alive": True}
    seen = []

    def kill(pid, signum):
        if not group["alive"]:
            raise ProcessLookupError

    def killpg(pgid, signum):
        seen.append(("killpg", pgid, signum))
        group["alive"] = group["alive"] and signum != signal.SIGKILL

    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)
        seen.append(("sleep", float(seconds)))

    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", killpg)
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    code = detach_command.main(["wait", "x", "--total", "1"])

    assert (code, seen[-3:], group["alive"]) == (
        2, [("killpg", 4242, signal.SIGTERM), ("sleep", 3.0), ("killpg", 4242, signal.SIGKILL)], False)


def test_wait_total_stops_a_command_whose_elapsed_time_equals_the_bound_without_sleeping_4264(
        tmp_path, monkeypatch, capsys, detach_command, fake_processes):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\nWed Nov 11 09:00:00 2026\n")
    fake_processes.answers({"ps ": (0, "Wed Nov 11 09:00:00 2026\n", "")})
    monkeypatch.setenv("VERI_POLL", "1")
    monkeypatch.setenv("VERI_STOP_KILL_GRACE", "0")
    signals, slept = [], []
    now = [calendar.timegm((2026, 11, 11, 9, 0, 5, 0, 0, 0))]

    def fake_sleep(seconds):
        slept.append(float(seconds))
        now[0] += float(seconds)

    monkeypatch.setattr(os, "kill", lambda pid, signum: None)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: signals.append(signum))
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    code = detach_command.main(["wait", "x", "--total", "5"])

    assert (code, signals[:1], sum(slept)) == (2, [signal.SIGTERM], 0)


def test_wait_total_whose_pid_file_vanishes_after_the_liveness_check_exits_2_signalling_nothing_4264(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    pid_file = tdd / "x.pid"
    pid_file.write_text("4242\nWed Nov 11 09:00:00 2026\n")
    monkeypatch.setenv("VERI_POLL", "1")
    signals = []

    def kill(pid, signum):
        if not pid_file.exists():
            raise ProcessLookupError
        pid_file.unlink()

    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: signals.append(signum))
    monkeypatch.setattr(time, "time", lambda: 1000.0)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    code = detach_command.main(["wait", "x", "--total", "5"])

    assert (code, signals, capsys.readouterr()) == (2, [], ("", ""))


def test_start_passes_a_total_and_its_value_to_the_command_unchanged_4264(
        tmp_path, monkeypatch, run, detach_command, fake_processes):
    fake = fake_processes.answers({"sh ": (0, "", "")})
    fake_start_time(monkeypatch)

    code = run("start", "x", "sleep", "--total", "5")[0]

    assert (code, [args[4:] for args in fake.argvs]) == (0, [["sleep", "--total", "5"]])


def test_a_command_living_2_5_run_alive_intervals_leaves_exactly_two_run_alive_events_while_wait_runs_5985(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "10")
    monkeypatch.setenv("VERI_ISSUE", "42")
    monkeypatch.setenv("VERI_POLL", "1")
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    def alive_until_25_seconds_pass(pid, signum):
        if now[0] >= 1025:
            (tdd / "x.exit").write_text("0\n")

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(os, "kill", alive_until_25_seconds_pass)

    code = detach_command.main(["wait", "x", "100000"])

    events = tdd / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    alive = [line for line in lines if '"event":"run-alive"' in line.replace(" ", "")]
    assert (code, len(alive), all('"x"' in line and '"42"' in line for line in alive)) == (0, 2, True)


def test_a_run_alive_interval_of_0_writes_no_run_alive_event_however_long_wait_runs_its_command_5985(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "x.pid").write_text("4242\n")
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "0")
    monkeypatch.setenv("VERI_ISSUE", "42")
    monkeypatch.setenv("VERI_POLL", "1")
    now = [1000.0]

    def fake_sleep(seconds):
        now[0] += float(seconds)

    def alive_until_25_seconds_pass(pid, signum):
        if now[0] >= 1025:
            (tdd / "x.exit").write_text("0\n")

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(os, "kill", alive_until_25_seconds_pass)

    code = detach_command.main(["wait", "x", "100000"])

    events = tdd / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    alive = [line for line in lines if '"event":"run-alive"' in line.replace(" ", "")]
    assert (code, len(alive)) == (0, 0)


def test_6717_what_stops_an_unattended_command_at_600_seconds_writes_no_run_alive_event(
        tmp_path, monkeypatch, capsys, detach_command):
    monkeypatch.chdir(tmp_path)
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    fake_start_time(monkeypatch)
    for name, value in (("VERI_DETACH_LIMIT", "600"), ("VERI_RUN_ALIVE_INTERVAL", "10"), ("VERI_ISSUE", "42"),
                        ("VERI_STOP_KILL_GRACE", "0")):
        monkeypatch.setenv(name, value)
    started = calendar.timegm(time.strptime(STARTED, "%a %b %d %H:%M:%S %Y"))
    now, spawned, signals = [started], [], []

    def spawn(argv, *stdio):
        spawned.append(argv)
        return 4242

    def fake_sleep(seconds):
        now[0] += float(seconds)

    monkeypatch.setattr(detach_command.detach, "start", spawn)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: signals.append((signum, now[0] - started)))
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)

    assert detach_command.main(["start", "x", "true"]) == 0
    (_, stopper) = spawned
    code = detach_command.main(stopper[2:])

    events = tdd / "events.jsonl"
    journal = events.read_text() if events.exists() else ""
    assert (code, signals[0], journal.count("run-alive")) == (0, (signal.SIGTERM, 600), 0)

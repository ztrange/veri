import importlib
import io
import os
import sys

import pytest


def test_6679_outlast_leaf_says_it_waited_looking_for_the_exit_file_under_the_worktree_from_the_first_ask(
        monkeypatch, capsys, tmp_path):
    run_step = importlib.import_module("veri.run_step")
    wt, cwd = tmp_path / "wt", tmp_path / "cwd"
    (wt / ".tdd").mkdir(parents=True)
    (cwd / ".tdd").mkdir(parents=True)
    (cwd / ".tdd" / "verify-green.exit").write_text("0\n")
    (wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % os.getpid())
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(run_step, "SLEEP", lambda _: (wt / ".tdd" / "verify-green.exit").write_text("0\n"))

    run_step.outlast_leaf(str(wt))

    assert capsys.readouterr().out == "waited for leaf verify-green (pid %d)\n" % os.getpid()


@pytest.mark.parametrize("pid, exits", [(999999999, []), (os.getpid(), ["verify-green.exit"])],
                         ids=["dead-pid", "exit-file-there"])
def test_6679_outlast_leaf_with_no_live_leaf_prints_nothing_and_never_sleeps(monkeypatch, capsys, tmp_path, pid, exits):
    run_step = importlib.import_module("veri.run_step")
    wt, cwd = tmp_path / "wt", tmp_path / "cwd"
    (wt / ".tdd").mkdir(parents=True)
    cwd.mkdir()
    (wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % pid)
    for name in exits:
        (wt / ".tdd" / name).write_text("0\n")
    slept = []
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(run_step, "SLEEP", slept.append)

    run_step.outlast_leaf(str(wt))

    assert (capsys.readouterr().out, slept) == ("", [])


def test_6679_outlast_leaf_sleeps_a_second_time_for_an_owner_its_later_ask_under_the_worktree_finds_alive(
        monkeypatch, capsys, tmp_path):
    run_step = importlib.import_module("veri.run_step")
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    (cwd / ".tdd" / "verify-green.exit").write_text("0\n")
    monkeypatch.chdir(cwd)

    def wait_with_exit_appearing_in_sleep(exit_at):
        wt = tmp_path / ("wt%d" % exit_at)
        (wt / ".tdd").mkdir(parents=True)
        (wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % os.getpid())
        printed_before_each_sleep = []

        def sleep(_):
            printed_before_each_sleep.append(capsys.readouterr().out)
            if len(printed_before_each_sleep) == exit_at:
                (wt / ".tdd" / "verify-green.exit").write_text("0\n")

        monkeypatch.setattr(run_step, "SLEEP", sleep)

        run_step.outlast_leaf(str(wt))

        return printed_before_each_sleep, capsys.readouterr().out

    seen = {exit_at: wait_with_exit_appearing_in_sleep(exit_at) for exit_at in (2, 1)}
    line = "waited for leaf verify-green (pid %d)\n" % os.getpid()
    assert seen == {2: (["", ""], line), 1: ([""], line)}


def test_6679_outlast_leaf_keeps_asking_until_an_owner_alive_over_three_polls_is_gone_after_the_fourth(
        monkeypatch, capsys, tmp_path):
    run_step = importlib.import_module("veri.run_step")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % os.getpid())
    slept, printed_before_each_sleep = [], []

    def sleep(seconds):
        slept.append(seconds)
        printed_before_each_sleep.append(capsys.readouterr().out)
        if len(slept) == 4:
            (wt / ".tdd" / "verify-green.exit").write_text("0\n")
        if len(slept) == 5:
            pytest.fail("a fifth SLEEP: the owner was gone after the fourth")

    monkeypatch.setattr(run_step, "SLEEP", sleep)

    run_step.outlast_leaf(str(wt))

    assert (slept, printed_before_each_sleep, capsys.readouterr().out) == (
        [run_step.LEAF_POLL] * 4, [""] * 4, "waited for leaf verify-green (pid %d)\n" % os.getpid())


def test_6679_outlast_leaf_names_an_owner_that_gives_a_pid_and_no_name_with_a_question_mark(
        monkeypatch, capsys, tmp_path):
    run_step = importlib.import_module("veri.run_step")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "leaf.owner").write_text("%d\n" % os.getpid())
    monkeypatch.setattr(run_step, "SLEEP", lambda _: (wt / ".tdd" / ".exit").write_text("0\n"))

    run_step.outlast_leaf(str(wt))

    assert capsys.readouterr().out == "waited for leaf ? (pid %d)\n" % os.getpid()


def test_6679_outlast_leaf_has_flushed_its_line_to_the_bytes_under_stdout_when_it_returns(monkeypatch, tmp_path):
    run_step = importlib.import_module("veri.run_step")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % os.getpid())
    monkeypatch.setattr(run_step, "SLEEP", lambda _: (wt / ".tdd" / "verify-green.exit").write_text("0\n"))
    under = io.BytesIO()
    stdout = io.TextIOWrapper(under, encoding="utf-8", newline="\n")
    monkeypatch.setattr(sys, "stdout", stdout)

    run_step.outlast_leaf(str(wt))

    assert under.getvalue() == b"waited for leaf verify-green (pid %d)\n" % os.getpid()

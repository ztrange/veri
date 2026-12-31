import importlib
import os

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

"""dispatch_live.occupants: the run worktree's occupancy check, through a fake lsof runner (#5027). It fails closed:
anything but a clean answer from lsof is None, never "no occupants"."""
import importlib
import os
import subprocess

import pytest


class _LsofTimedOut(subprocess.TimeoutExpired):
    """The timeout lsof's runner raises; a test double, so the fast tier starts no process."""


@pytest.fixture
def dispatch_live():
    return importlib.import_module("veri.dispatch_live")


def _lsof(returncode=0, stdout="", stderr="", raises=None):
    def run(argv, **kwargs):
        if raises is not None:
            raise raises
        return subprocess.CompletedProcess(argv, returncode, stdout, stderr)
    return run


@pytest.mark.parametrize("run", [
    _lsof(1, stderr="lsof: status error on /x: No such file or directory\n"),
    _lsof(2),
    _lsof(raises=_LsofTimedOut(["lsof"], 30)),
    _lsof(raises=FileNotFoundError("lsof")),
], ids=["exit-1-with-stderr", "exit-2", "timeout", "lsof-missing"])
def test_5027_occupants_is_none_when_lsof_gives_no_clean_answer(dispatch_live, tmp_path, run):
    assert dispatch_live.occupants(str(tmp_path), run=run) is None


@pytest.mark.parametrize("name, run", [
    ("", _lsof(0, stdout="%d\n" % os.getpid())),
    ("", _lsof(1)),
    ("absent", _lsof(1, stderr="lsof: status error on absent: No such file or directory\n")),
], ids=["only-dispatchs-own-pid", "exit-1-silent", "no-worktree"])
def test_5027_occupants_is_empty_when_only_dispatch_itself_or_nothing_is_inside(dispatch_live, tmp_path, name, run):
    assert dispatch_live.occupants(str(tmp_path / name), run=run) == []

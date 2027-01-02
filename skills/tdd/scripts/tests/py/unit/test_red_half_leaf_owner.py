"""In-process cases for veri/red_half.py's develop-red launch when another leaf owns the worktree (#5044)."""
import importlib
import os

import pytest
from red_half_support import Fake, make_red


@pytest.fixture
def red(monkeypatch, run_cli, tmp_path):
    """The shared red runner (red_half_support.make_red) for this file's cases."""
    return make_red(monkeypatch, run_cli, tmp_path)


class Detaching(Fake):
    """A Fake whose detach-leaf.sh goes through the real fused.run_script, so a launch's `> <out>` is opened as it
    would be, the leaf writing <said> on its stdout and exiting 0 (#5044)."""

    def __init__(self, real, said, answers=None):
        super().__init__(answers)
        self.real, self.said = real, said

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) != "detach-leaf.sh":
            return super().__call__(name, *args, cwd=cwd, env=env, **kw)
        self.calls.append(("detach-leaf.sh", args, cwd, env, kw))
        import subprocess

        def leaf(argv, stdout=None, **_):
            stdout.write(self.said)
            return subprocess.CompletedProcess(argv, 0, None, None)
        return self.real(name, *args, cwd=cwd, env=env, run=leaf, **kw)


EARLIER_RED = "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_earlier\nAGAINST_UNMODIFIED: FAILS\n"


def _owned(red, pid, said=""):
    (red.wt / ".tdd" / "develop-red.out").write_text(EARLIER_RED)
    (red.wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % pid)
    return Detaching(importlib.import_module("veri.fused").run_script, said,
                     answers={("wait-leaf.sh", "develop-red"): (2, "")})


def test_5044_a_develop_red_launch_refused_because_another_live_leaf_owns_the_worktree_keeps_develop_red_out(red):
    fake = _owned(red, os.getpid())

    code, out, err, fake = red(fake=fake)

    assert code == 2, out
    assert (red.wt / ".tdd" / "develop-red.out").read_text() == EARLIER_RED


DEAD_PID = 2 ** 22 + 1  # above macOS's and Linux's default pid_max: no process answers `kill 0` on it


def test_5044_a_develop_red_launch_whose_leaf_owner_names_a_dead_pid_still_writes_develop_red_out(red):
    fake = _owned(red, DEAD_PID, said="the new leaf's report\n")

    code, out, err, fake = red(fake=fake)

    assert (red.wt / ".tdd" / "develop-red.out").read_text() == "the new leaf's report\n", out


def test_5044_a_develop_red_launch_refused_because_another_live_leaf_owns_the_worktree_keeps_the_step_start(red):
    earlier = b"step=an earlier attempt\nsha=1234567\n"
    (red.wt / ".tdd" / "issue-12-step-start").write_bytes(earlier)
    fake = _owned(red, os.getpid())

    code, out, err, fake = red(fake=fake)

    assert code == 2, out
    assert (red.wt / ".tdd" / "issue-12-step-start").read_bytes() == earlier

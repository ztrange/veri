"""In-process cases for veri/supervise.py: the wall clock and its VERI_WALL_CLOCK seam."""
import importlib
import os

import pytest
from supervise_unit_support import (
    clean_env,
    leaf_launched,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import launch_gates, leaf_watch


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_now_with_veri_wall_clock_set_runs_that_command_split_on_spaces_and_returns_its_stdout_through_bin_sh_when_it_is_not_executable_4129(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    import errno
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    fake = leaf_launched(monkeypatch, fake_processes, {
        "plain --at": OSError(errno.ENOEXEC, "Exec format error"),
        "sh plain --at": [(0, "1000\n", "")] + [(0, "1500\n", "")] * 20,
        "awake": [(0, "0\n", "")] * 2 + [(0, "500\n", "")] * 20,
    })
    clean_env(monkeypatch, VERI_TIMEOUT="100000", VERI_HEARTBEAT="100", VERI_TOOL_IDLE="100000", VERI_STUCK_RETRIES="0",
              VERI_WALL_CLOCK="plain --at", VERI_AWAKE_CLOCK="awake")

    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)

    assert code == 2
    assert "no heartbeat for 500s (window 100s)" in err, err
    assert "plain --at" in fake.calls and "sh plain --at" in fake.calls


def test_now_with_veri_wall_clock_unset_or_empty_returns_int_time_time_as_text_4129(monkeypatch, supervise, fake_processes):
    import time
    fake_processes.answers({"date": (0, "5\n", "")})
    monkeypatch.setattr(time, "time", lambda: 1700000000.9)

    monkeypatch.delenv("VERI_WALL_CLOCK", raising=False)
    unset = leaf_watch.now()
    monkeypatch.setenv("VERI_WALL_CLOCK", "")
    empty = leaf_watch.now()

    assert (unset, empty) == ("1700000000", "1700000000")


def test_6584_every_trailing_newline_is_stripped_from_a_clock_seam_commands_stdout(monkeypatch, supervise, fake_processes):
    fake_processes.answers({"wall": (0, "1500\n\n\n", "")})
    monkeypatch.setenv("VERI_WALL_CLOCK", "wall")

    assert leaf_watch.now() == "1500"

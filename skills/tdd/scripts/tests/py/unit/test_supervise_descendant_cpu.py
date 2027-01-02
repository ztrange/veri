"""In-process cases for veri/supervise.py: the CPU a leaf's descendants gain, read from ps."""
import importlib
import os
import subprocess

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


def ps_answering(monkeypatch, supervise, rows):
    def captured(*args):
        assert args[0] == "ps", args
        return subprocess.CompletedProcess(list(args), 0, "".join(f"{row}\n" for row in rows), "")
    monkeypatch.setattr(importlib.import_module("process_tree"), "captured", captured)


def watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at):
    """Runs `supervise.sh develop-green` over a leaf that ends 2000 s in, 30 s per poll, under VERI_TOOL_IDLE=600, `ps`
    answering `rows_at(clock)` for the CPU read; the leaf's tree is pid 4242. Returns (exit code, stderr)."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clock = {"t": 1000}
    leaf_launched(monkeypatch, fake_processes, {
        "ps -A -o pid=,ppid=,time=,comm=": lambda line, **_: (0, "".join(f"{row}\n" for row in rows_at(clock["t"])), ""),
    })
    clean_env(monkeypatch, VERI_TIMEOUT="100000", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="600")
    rcfile = tmp_path / ".tdd" / "develop-green.rc"

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 3000:
            rcfile.write_text("0\n")

    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)
    return code, err


def test_a_leaf_whose_descendants_gain_cpu_only_in_claude_itself_or_outside_its_tree_is_killed_stuck_for_no_descendant_cpu_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(t):
        return ["    1     0   9:59:59.00 /sbin/launchd",
                " 4242     1   0:00.10 /bin/sh",
                f" 4243  4242  {t}:00.00 /Users/someone/.local/bin/claude",
                " 4244  4243   0:01.50 /bin/bash",
                " 4245  4244   0:00.40 sleep",
                f" 5000     1  {t}:00.00 node"]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert code == 2
    assert "no descendant CPU for 600s (VERI_TOOL_IDLE window 600s)" in err, err


def test_a_leaf_whose_descendants_gain_cpu_read_as_ps_d_hh_mm_ss_mm_ss_and_hh_mm_ss_is_not_killed_stuck_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(t):
        return [" 4242     1   0:00.00 /bin/sh",
                f" 4244  4242   {max(t, 2320)}-02:03:04 /bin/bash",
                f" 4245  4244   {min(max(t, 1660), 2320)}:00:00 make",
                f" 4246  4244   {min(t, 1660)}:30.50 python3"]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert (code, "killed-stuck" in err) == (0, False), err


def test_a_ps_row_of_fewer_than_four_fields_is_skipped_and_the_idle_leaf_is_still_killed_stuck_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(_t):
        return [" 4242     1   0:00.00 /bin/sh",
                " 4244  4242   0:01.50 /bin/bash",
                " 4245  4244   0:00.40",
                ""]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert code == 2
    assert "no descendant CPU" in err and "Traceback" not in err, err


def test_tree_cpu_seconds_skips_a_ps_row_of_fewer_than_four_fields_and_still_counts_the_other_descendants_6130(
        monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   0:00.00 claude",
                                          " 200   100   0:01.00 sh",
                                          " 300   100   0:09.00",
                                          "",
                                          " 400   200   5:00.00 node"])

    assert leaf_watch.tree_cpu_seconds(100) == 301.0


def test_tree_cpu_seconds_leaves_out_a_descendant_claudes_own_cpu_and_counts_its_childrens_6130(
        monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   0:00.00 sh",
                                          " 200   100   5:00.00 /Users/someone/.local/bin/claude",
                                          " 300   200   0:01.00 node"])

    assert leaf_watch.tree_cpu_seconds(100) == 1.0


def test_tree_cpu_seconds_leaves_out_the_roots_own_cpu_when_the_root_is_not_a_claude_6130(monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   5:00.00 node",
                                          " 200   100   0:01.00 sh"])

    assert leaf_watch.tree_cpu_seconds(100) == 1.0


def test_tree_cpu_seconds_gives_none_for_a_root_with_no_descendant_6130(monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   5:00.00 sh",
                                          " 200     1   0:01.00 node"])

    assert leaf_watch.tree_cpu_seconds(100) is None


def test_tree_cpu_seconds_counts_a_descendant_ps_lists_before_its_parent_and_the_processes_under_it_6130(
        monkeypatch, supervise):
    reproduction = [" 90 200 00:05:00 node",
                    " 100 1 00:00:01 claude",
                    " 200 100 00:00:01 sh"]
    answers = []
    for rows in (reproduction, [" 80 90 00:01:00 esbuild", *reproduction]):
        ps_answering(monkeypatch, supervise, rows)
        answers.append(leaf_watch.tree_cpu_seconds(100))

    assert answers == [301.0, 361.0]

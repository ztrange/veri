"""dispatch_live.occupants over the real lsof (#5027), only ever on a tiny tmp_path directory: never a run worktree."""
import importlib
import subprocess

import pytest


@pytest.fixture
def dispatch_live():
    return importlib.import_module("veri.dispatch_live")


@pytest.mark.process("lsof started for real over an empty tmp_path directory")
def test_5027_real_lsof_over_an_empty_directory_reads_as_free(dispatch_live, tmp_path):
    empty = tmp_path / "wt"
    empty.mkdir()

    assert dispatch_live.occupants(str(empty)) == []


@pytest.mark.process("lsof started for real over a tmp_path directory a blocked cat holds as its cwd")
def test_5027_real_lsof_names_a_process_whose_working_directory_is_inside(dispatch_live, monkeypatch, tmp_path):
    dispatch = importlib.import_module("veri.dispatch")
    held = tmp_path / "wt"
    held.mkdir()
    child = subprocess.Popen(["cat"], cwd=held, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    monkeypatch.setattr(dispatch, "run_dir", lambda issue: str(held))
    try:
        found = dispatch_live.World().occupants("12")
    finally:
        child.stdin.close()
        child.wait(timeout=10)

    assert found == [f"{child.pid} cat"]


@pytest.mark.process("lsof started for real over a tmp_path worktree with an unopened file, a blocked cat as its cwd")
def test_5407_real_lsof_over_a_worktree_with_an_unopened_file_still_names_the_holder_in_the_skip_line(
        monkeypatch, tmp_path):
    dispatch = importlib.import_module("veri.dispatch")
    held = tmp_path / "wt"
    held.mkdir()
    (held / "unopened").write_text("")
    child = subprocess.Popen(["cat"], cwd=held, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    monkeypatch.setattr(dispatch, "run_dir", lambda issue: str(held))
    said = []
    world = importlib.import_module("veri.dispatch_live").World()
    monkeypatch.setattr(world, "say", said.append)
    try:
        dispatch._unoccupied("12", set(), world)
    finally:
        child.stdin.close()
        child.wait(timeout=10)

    assert said == [f"skip 12 occupied by pid {child.pid} cat\n"]

"""In-process cases for what tests/leg/pytest_leg.py removes: dead runs' folders, its scratch directory and bytecode cache trees."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import _mirror_of


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


def test_2184_at_start_a_leg_removes_a_veri_pytest_folder_in_its_tmpdir_whose_recorded_pid_no_longer_answers_kill_0_whatever_its_age(pytest_leg, run_cli, monkeypatch, tmp_path):
    import os
    import tempfile

    dead = next(pid for pid in range(99999, 1000, -1) if not _answers_kill_0(pid))
    stale = tmp_path / "veri-pytest-deadleg"
    stale.mkdir()
    (stale / "pid").write_text("%d\n" % dead)
    (stale / "leftover").write_text("x")
    os.utime(stale, (1, 1))
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    present = []

    def spy(args):
        present.append(stale.exists())
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    assert run_cli(pytest_leg, [], env=env)[0] == 0
    assert present and present[0] is False


def _answers_kill_0(pid):
    import os

    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def test_2184_at_start_a_leg_keeps_a_veri_pytest_folder_in_its_tmpdir_whose_recorded_pid_answers_kill_0_whatever_its_age(pytest_leg, run_cli, monkeypatch, tmp_path):
    import os
    import tempfile

    kept = tmp_path / "veri-pytest-liveleg"
    kept.mkdir()
    (kept / "pid").write_text("%d\n" % os.getpid())
    (kept / "leftover").write_text("x")
    os.utime(kept, (1, 1))
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    present = []

    def spy(args):
        present.append((kept / "leftover").exists())
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    assert run_cli(pytest_leg, [], env=env)[0] == 0
    assert present and present[0] is True
    assert (kept / "leftover").exists()


def test_2184_at_start_a_leg_keeps_a_veri_pytest_folder_in_its_tmpdir_with_no_recorded_pid_and_one_whose_record_is_not_a_pid(pytest_leg, run_cli, monkeypatch, tmp_path):
    import tempfile

    unrecorded = tmp_path / "veri-pytest-norecord"
    unrecorded.mkdir()
    (unrecorded / "leftover").write_text("x")
    garbled = tmp_path / "veri-pytest-garbled"
    garbled.mkdir()
    (garbled / "pid").write_text("not-a-pid\n")
    (garbled / "leftover").write_text("x")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    present = []

    def spy(args):
        present.append([(unrecorded / "leftover").exists(), (garbled / "leftover").exists()])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    assert run_cli(pytest_leg, [], env=env)[0] == 0
    assert present and present[0] == [True, True]
    assert (unrecorded / "leftover").exists()
    assert (garbled / "leftover").exists()


def test_2184_at_start_a_leg_keeps_a_dead_pid_folder_not_named_veri_pytest_in_its_tmpdir_and_a_veri_pytest_one_outside_it(pytest_leg, run_cli, monkeypatch, tmp_path):
    import tempfile

    dead = next(pid for pid in range(99999, 1000, -1) if not _answers_kill_0(pid))
    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    other = tmpdir / "other-deadleg"
    outside = elsewhere / "veri-pytest-deadleg"
    for folder in (other, outside):
        folder.mkdir()
        (folder / "pid").write_text("%d\n" % dead)
        (folder / "leftover").write_text("x")
    monkeypatch.setattr(tempfile, "tempdir", str(tmpdir))
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    present = []

    def spy(args):
        present.append([(other / "leftover").exists(), (outside / "leftover").exists()])
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    assert run_cli(pytest_leg, [], env=env)[0] == 0
    assert present and present[0] == [True, True]
    assert (other / "leftover").exists()
    assert (outside / "leftover").exists()


def _leg_over_scratch_cache(pytest_leg, run_cli, monkeypatch, tmp_path, during, before=lambda prefix, tmpdir: None):
    import tempfile

    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmpdir))
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setattr(sys, "pycache_prefix", str(prefix))
    before(prefix, tmpdir)

    def spy(args):
        base = next(arg for arg in args if arg.startswith("--basetemp="))[len("--basetemp="):]
        during(prefix, os.path.dirname(base))
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1", "VERI_PYTEST_WORKERS": "1"}
    code, _, err = run_cli(pytest_leg, [], env=env)
    assert (code, err) == (0, "")
    return tmpdir, prefix


def test_after_a_run_the_bytecode_cache_holds_no_directory_tree_for_a_source_that_lived_under_the_runs_own_scratch_directory_and_leaves_another_tree_alone(pytest_leg, run_cli, monkeypatch, tmp_path):
    seen = {}

    def during(prefix, run):
        own = _mirror_of(prefix, run) / "base" / "test_case0"
        own.mkdir(parents=True, exist_ok=True)
        (own / "scratch_module.cpython-312.pyc").write_bytes(b"x")
        neighbour = _mirror_of(prefix, os.path.dirname(run)) / "veri-pytest-neighbour" / "base"
        neighbour.mkdir(parents=True, exist_ok=True)
        (neighbour / "scratch_module.cpython-312.pyc").write_bytes(b"x")
        seen.update(own=_mirror_of(prefix, run), neighbour=neighbour)

    _leg_over_scratch_cache(pytest_leg, run_cli, monkeypatch, tmp_path, during)

    assert not seen["own"].exists()
    assert (seen["neighbour"] / "scratch_module.cpython-312.pyc").exists()


def test_a_run_leaves_a_tree_reached_through_a_symlink_inside_the_bytecode_prefix_alone_when_it_resolves_outside_the_prefix(pytest_leg, run_cli, monkeypatch, tmp_path):
    outside = tmp_path / "outside"
    kept = []

    def during(prefix, run):
        top = str(run).lstrip("/").split("/")[0]
        if not (prefix / top).exists():
            os.symlink(outside, prefix / top)
        behind = outside / str(run).lstrip("/").partition("/")[2]
        behind.mkdir(parents=True, exist_ok=True)
        (behind / "keep.pyc").write_bytes(b"x")
        kept.append(behind / "keep.pyc")

    _leg_over_scratch_cache(pytest_leg, run_cli, monkeypatch, tmp_path, during)

    assert kept and all(path.exists() for path in kept)


def test_the_sweep_of_a_dead_run_removes_its_bytecode_cache_tree_too_and_keeps_a_live_runs_and_one_with_no_run_folder(pytest_leg, run_cli, monkeypatch, tmp_path):
    dead = next(pid for pid in range(99999, 1000, -1) if not _answers_kill_0(pid))
    trees = {}

    def before(prefix, tmpdir):
        for name, pid in (("veri-pytest-deadleg", dead), ("veri-pytest-liveleg", os.getpid()), ("veri-pytest-orphan", None)):
            folder = tmpdir / name
            if pid is not None:
                folder.mkdir()
                (folder / "pid").write_text("%d\n" % pid)
            trees[name] = _mirror_of(prefix, folder) / "base"
            trees[name].mkdir(parents=True)
            (trees[name] / "scratch_module.cpython-312.pyc").write_bytes(b"x")

    present = []

    def during(prefix, run):
        present.append({name: tree.exists() for name, tree in trees.items()})

    _leg_over_scratch_cache(pytest_leg, run_cli, monkeypatch, tmp_path, during, before)

    assert present[0] == {"veri-pytest-deadleg": False, "veri-pytest-liveleg": True, "veri-pytest-orphan": True}


def test_after_a_run_its_scratch_directory_is_gone_with_every_case_directory_and_file_in_it(pytest_leg, run_cli, monkeypatch, tmp_path):
    runs = []

    def during(prefix, run):
        for number in range(40):
            nested = os.path.join(run, "base", "test_case%d_x" % number, "repo", "objects")
            os.makedirs(nested, exist_ok=True)
            with open(os.path.join(nested, "file"), "w") as f:
                f.write("x")
        with open(os.path.join(run, "base", "loose-file"), "w") as f:
            f.write("x")
        runs.append(run)

    _leg_over_scratch_cache(pytest_leg, run_cli, monkeypatch, tmp_path, during)

    assert runs and not any(os.path.exists(run) for run in runs)


def test_after_a_run_a_symlink_a_case_left_in_its_scratch_directory_is_removed_and_what_it_points_at_is_not(pytest_leg, run_cli, monkeypatch, tmp_path):
    outside = tmp_path / "outside"
    (outside / "inner").mkdir(parents=True)
    (outside / "inner" / "keep").write_text("x")
    runs = []

    def during(prefix, run):
        if not runs:
            os.symlink(outside, os.path.join(run, "base", "link-to-a-directory"))
            os.symlink(outside / "inner" / "keep", os.path.join(run, "base", "link-to-a-file"))
        runs.append(run)

    _leg_over_scratch_cache(pytest_leg, run_cli, monkeypatch, tmp_path, during)

    assert not os.path.exists(runs[0])
    assert (outside / "inner" / "keep").read_text() == "x"

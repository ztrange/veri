"""In-process cases for tests/leg/pytest_leg.py leaving its run directory in place under VERI_KEEP_RUN_DIR."""
import importlib
import os
import sys

import pytest
from pytest_leg_support import _mirror_of, in_process_leg


@pytest.fixture
def pytest_leg():
    return importlib.import_module("pytest_leg")


def test_4855_with_keep_run_dir_unset_leaving_run_directory_removes_it_and_a_file_planted_under_its_base(pytest_leg, monkeypatch, tmp_path):
    import tempfile
    monkeypatch.delenv("VERI_PYTEST_KEEP_RUN_DIR", raising=False)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(sys, "pycache_prefix", None)

    with pytest_leg.run_directory() as run:
        planted = os.path.join(run, "base", "case0", "left.txt")
        os.makedirs(os.path.dirname(planted))
        with open(planted, "w") as f:
            f.write("x")

    assert (run.startswith(str(tmp_path)), os.path.exists(planted), os.path.exists(run)) == (True, False, False)


def test_4855_with_keep_run_dir_1_leaving_run_directory_leaves_it_and_a_file_planted_under_its_base(pytest_leg, monkeypatch, tmp_path):
    import tempfile
    monkeypatch.setenv("VERI_PYTEST_KEEP_RUN_DIR", "1")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(sys, "pycache_prefix", None)

    with pytest_leg.run_directory() as run:
        planted = os.path.join(run, "base", "case0", "left.txt")
        os.makedirs(os.path.dirname(planted))
        with open(planted, "w") as f:
            f.write("x")

    assert (run.startswith(str(tmp_path)), os.path.exists(planted), os.path.exists(run)) == (True, True, True)


def test_4855_with_keep_run_dir_set_to_anything_but_1_leaving_run_directory_still_removes_it(pytest_leg, monkeypatch, tmp_path):
    import tempfile
    monkeypatch.setenv("VERI_PYTEST_KEEP_RUN_DIR", "yes")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(sys, "pycache_prefix", None)

    with pytest_leg.run_directory() as run:
        planted = os.path.join(run, "base", "case0", "left.txt")
        os.makedirs(os.path.dirname(planted))
        with open(planted, "w") as f:
            f.write("x")

    assert (run.startswith(str(tmp_path)), os.path.exists(planted), os.path.exists(run)) == (True, False, False)


def test_4855_with_keep_run_dir_1_leaving_run_directory_still_removes_its_bytecode_mirror(pytest_leg, monkeypatch, tmp_path):
    import tempfile
    prefix = tmp_path / "pycache"
    prefix.mkdir()
    (tmp_path / "runs").mkdir()
    monkeypatch.setenv("VERI_PYTEST_KEEP_RUN_DIR", "1")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "runs"))
    monkeypatch.setattr(sys, "pycache_prefix", str(prefix))

    with pytest_leg.run_directory() as run:
        mirror = os.path.join(str(prefix), run.lstrip(os.sep))
        os.makedirs(mirror)

    assert os.path.exists(mirror) is False


def test_4855_with_keep_run_dir_1_the_leg_leaves_its_run_directory_in_place_after_main_returns(pytest_leg, run_cli, monkeypatch, tmp_path):
    import tempfile

    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setattr(sys, "pycache_prefix", None)
    planted = []

    def spy(args):
        base = next(arg for arg in args if arg.startswith("--basetemp="))[len("--basetemp="):]
        path = os.path.join(base, "case0", "left.txt")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("x")
        planted.append(path)
        return pytest.ExitCode.OK

    monkeypatch.setattr(pytest, "main", spy)
    env = {"VERI_PYTEST_IMPORTABLE": "1", "VERI_PYTEST_TIMEOUT_IMPORTABLE": "1", "VERI_PYTEST_XDIST_IMPORTABLE": "1",
           "VERI_PYTEST_WORKERS": "1", "VERI_PYTEST_KEEP_RUN_DIR": "1"}
    code = run_cli(pytest_leg, [], env=env)[0]

    run = os.path.dirname(os.path.dirname(os.path.dirname(planted[0])))
    assert (code, run.startswith(str(tmp_path)), os.path.exists(planted[0]), os.path.isdir(run)) == (0, True, True, True)


def test_4855_with_keep_run_dir_1_main_still_releases_the_full_run_lock_and_removes_the_scratch_mirror(pytest_leg, monkeypatch, tmp_path):
    import tempfile

    (tmp_path / "runs").mkdir()
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    mirrors = []

    def spy(args):
        run = os.path.dirname(next(arg for arg in args if arg.startswith("--basetemp="))[len("--basetemp="):])
        mirror = _mirror_of(prefix, run)
        (mirror / "base").mkdir(parents=True, exist_ok=True)
        (mirror / "base" / "scratch_module.cpython-312.pyc").write_bytes(b"x")
        mirrors.append(mirror)
        return pytest.ExitCode.OK

    in_process_leg(pytest_leg, monkeypatch, spy)
    monkeypatch.setenv("VERI_PYTEST_KEEP_RUN_DIR", "1")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "runs"))
    monkeypatch.setattr(sys, "pycache_prefix", str(prefix))

    assert pytest_leg.main(["some/dir"]) == 0
    assert mirrors and [mirror.exists() for mirror in mirrors] == [False] * len(mirrors)
    assert "pid" not in open(importlib.import_module("veri.full_run_lock").path()).read()

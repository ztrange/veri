"""`restore --step` cases for veri/tests_frozen.py that run git in a real repository under tmp_path."""
import importlib
import subprocess
from pathlib import Path

import pytest

from repo_builder import git, new_repo

STEP = "step one adds a case"
OWN = "tests/test_own.py"
OLD = "tests/test_old.py"
KEPT = "def test_own():\n    assert lib() == 2\n"
SHIM = Path(__file__).resolve().parents[2] / "tests-frozen.sh"


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def red(tmp_path, monkeypatch):
    """A repository whose HEAD holds lib.py and OLD, with Red's untracked OWN on disk."""
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "t")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "t@t")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "lib.py").write_text("one\n")
    (tmp_path / OLD).write_text("def test_old():\n    assert True\n")
    new_repo(tmp_path)
    git(tmp_path, "add", "lib.py", OLD)
    git(tmp_path, "commit", "-q", "-m", "base")
    (tmp_path / OWN).write_text(KEPT)
    return tmp_path


@pytest.mark.process("a real git repository under tmp_path, its work tree restored and checked")
def test_restore_step_returns_a_changed_recorded_test_to_its_kept_content_leaves_production_and_check_passes_4898(
        red, run_cli, tests_frozen):
    assert run_cli(tests_frozen, ["record", "--step", STEP, OWN], cwd=red)[0] == 0
    (red / "lib.py").write_text("two\n")
    (red / OWN).write_text("def test_own():\n    assert lib() in (1, 2)\n")

    code, _, err = run_cli(tests_frozen, ["restore", "--step", STEP], cwd=red)

    assert (code, err) == (0, "")
    assert ((red / OWN).read_text(), (red / "lib.py").read_text()) == (KEPT, "two\n")
    assert run_cli(tests_frozen, ["check", "--step", STEP], cwd=red)[0] == 0


@pytest.mark.process("a real git repository under tmp_path, its work tree restored twice")
def test_restore_step_removes_an_untracked_test_outside_the_record_then_exits_0_with_nothing_to_restore_4898(
        red, run_cli, tests_frozen):
    assert run_cli(tests_frozen, ["record", "--step", STEP, OWN], cwd=red)[0] == 0
    (red / "tests" / "test_extra.py").write_text("def test_extra():\n    pass\n")

    first = run_cli(tests_frozen, ["restore", "--step", STEP], cwd=red)
    gone = not (red / "tests" / "test_extra.py").exists()
    second = run_cli(tests_frozen, ["restore", "--step", STEP], cwd=red)

    assert (first[0], first[2], gone, second[0], second[2]) == (0, "", True, 0, "")
    assert ((red / OWN).read_text(), (red / OLD).read_text()) == (KEPT, "def test_old():\n    assert True\n")


@pytest.mark.process("a real git repository under tmp_path, a changed recorded test whose write is refused")
def test_restore_step_exits_2_naming_the_error_when_a_changed_recorded_test_cannot_be_written_4898(
        red, run_cli, tests_frozen, monkeypatch):
    assert run_cli(tests_frozen, ["record", "--step", STEP, OWN], cwd=red)[0] == 0
    (red / OWN).write_text("def test_own():\n    pass\n")

    def refuse_writes(name, mode="r", *args, **kwargs):
        if "w" in mode:
            raise PermissionError(13, "Permission denied", name)
        return open(name, mode, *args, **kwargs)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "open", refuse_writes, raising=False)

    code, _, err = run_cli(tests_frozen, ["restore", "--step", STEP], cwd=red)

    assert (code, OWN in err) == (2, True)


@pytest.mark.process("the tests-frozen.sh shim over a real git repository with no record for the step")
def test_the_shims_restore_step_exits_2_saying_why_and_touching_nothing_when_the_step_has_no_record_4898(red):
    ran = subprocess.run([str(SHIM), "restore", "--step", STEP], cwd=red, capture_output=True, text=True, timeout=20)

    assert (ran.returncode, ran.stdout, ran.stderr != "", (red / OWN).read_text()) == (2, "", True, KEPT)

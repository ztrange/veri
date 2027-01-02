"""In-process cases for veri/affected_suites.py: a changed file no rule places."""
import importlib

import pytest
from affected_suites_support import _install, _touch, fake_git


@pytest.fixture
def affected():
    return importlib.import_module("veri.affected_suites")


def test_main_exits_3_naming_a_file_no_rule_handles_and_never_widens_to_every_suite_4333(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["docs/notes.md"]))
    monkeypatch.chdir(tmp_path)
    tests = tmp_path / "skills/tdd/scripts/tests"
    (tests / "py/unit").mkdir(parents=True)
    _touch(tests / "py/unit/test_other.py")
    _touch(tests / "py/test_top.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        3, "", "affected-suites: no rule places docs/notes.md; no test file covers them, so the full suite at the PR runs them\n")


def test_main_lists_the_pyflakes_gate_case_for_a_changed_py_file_no_rule_places(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["projects/other/serve.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py\n",
        "affected-suites: no rule places projects/other/serve.py; no test file covers them, so the full suite at the PR runs them\n")


def test_main_lists_the_pyflakes_gate_case_for_a_changed_py_file_git_quotes_for_its_non_ascii_name(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    quoted = '"projects/other/caf\\303\\251.py"'  # git quotes a non-ASCII path, closing quote last (#4746)
    _install(fake_processes, fake_git([quoted]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py\n",
        "affected-suites: no rule places %s; no test file covers them, so the full suite at the PR runs them\n" % quoted)


def test_main_leaves_out_the_pyflakes_gate_case_for_a_changed_file_whose_name_ends_in_py_without_the_dot(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["projects/other/happy"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        3, "", "affected-suites: no rule places projects/other/happy; no test file covers them, so the full suite at the PR runs them\n")


def test_main_treats_a_file_under_a_projects_directory_like_any_file_no_rule_places_and_prints_none_of_its_tests(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["projects/other/serve.py"]))
    monkeypatch.chdir(tmp_path)
    tests = tmp_path / "skills/tdd/scripts/tests"
    (tests / "py/unit").mkdir(parents=True)
    _touch(tests / "py/unit/test_other.py")
    _touch(tests / "py/test_top.py")
    project = tmp_path / "projects/other/tests"
    project.mkdir(parents=True)
    _touch(project / "test_serve_get_root.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        3, "", "affected-suites: no rule places projects/other/serve.py; no test file covers them, so the full suite at the PR runs them\n")

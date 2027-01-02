"""In-process cases for veri/affected_suites.py: a changed file's own test file, the pyflakes gate case and the audits beside it."""
import importlib

import pytest
from affected_suites_support import _install, _touch, fake_git


@pytest.fixture
def affected():
    return importlib.import_module("veri.affected_suites")


def test_main_maps_a_touched_module_to_its_pytest_file_in_the_fast_tier(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/foo.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_foo.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_foo.py\n", "")


def test_main_also_lists_the_pyflakes_gate_case_for_a_changed_veri_module(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/foo.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_foo.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py\n"
        "skills/tdd/scripts/tests/py/unit/test_foo.py\n",
        "")


def test_4986_main_lists_the_index_names_audit_for_a_changed_veri_module(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/foo.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_foo.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py\n"
        "skills/tdd/scripts/tests/py/unit/test_foo.py\n"
        "skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py\n",
        "")


def test_4986_main_lists_the_index_names_audit_for_a_changed_veri_readme(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/README.md"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py\n", "")


def test_4986_main_lists_nothing_for_a_changed_veri_readme_when_the_tree_lacks_the_index_names_audit(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/README.md"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_main_selects_a_changed_pytest_file_in_the_fast_tier_as_itself(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/unit/test_bar.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_bar.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_bar.py\n", "")


def test_main_also_lists_the_pyflakes_gate_case_for_a_changed_unit_test_file(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/unit/test_bar.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_bar.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py\n"
        "skills/tdd/scripts/tests/py/unit/test_bar.py\n",
        "")


def test_main_leaves_out_the_pyflakes_gate_case_for_a_range_changing_only_a_markdown_file(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["README.md"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    (tmp_path / "skills/tdd/scripts/tests/py/unit/test_readme.py").write_text('README = ROOT / "README.md"\n')
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_readme.py\n", "")


def test_main_leaves_out_the_pyflakes_gate_case_for_a_range_changing_only_a_shim(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/foo-bar.sh"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/veri").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/veri/foo_bar.py")
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_foo_bar.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_foo_bar.py\n", "")


def test_4986_main_leaves_out_the_index_names_audit_for_a_range_changing_only_a_shim(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/foo-bar.sh"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/veri").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/veri/foo_bar.py")
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_foo_bar.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_foo_bar.py\n", "")


def test_4986_main_leaves_out_the_index_names_audit_for_a_range_changing_only_a_unit_test_file(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/unit/test_bar.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_bar.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py\n"
        "skills/tdd/scripts/tests/py/unit/test_bar.py\n",
        "")


def test_4986_main_lists_the_local_stub_audit_for_a_changed_process_test_file(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/test_bar_process.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_bar_process.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/test_bar_process.py\n"
        "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py\n",
        "")


def test_4986_main_lists_the_local_stub_audit_for_a_changed_unit_test_file(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/unit/test_bar.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_bar.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/unit/test_bar.py\n"
        "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py\n",
        "")


def test_4986_main_lists_the_local_stub_audit_for_a_changed_top_level_test_file(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/test_bar.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_bar.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/test_bar.py\n"
        "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py\n",
        "")


def test_4986_main_leaves_out_the_local_stub_audit_when_the_tree_has_none(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/tests/py/test_bar_process.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_bar_process.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/test_bar_process.py\n", "")


def test_4986_main_leaves_out_the_local_stub_audit_for_a_range_changing_only_a_veri_module(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/foo.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py/unit").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_foo.py")
    _touch(tmp_path / "skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/unit/test_foo.py\n", "")


def test_main_leaves_out_the_pyflakes_gate_case_for_a_foreign_trees_range_changing_a_py_file(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    gate = "skills/tdd/scripts/tests/py/test_ruff_tree_audit_process.py"
    tracked = ["src/foo.py", "tests/test_foo.py", gate]

    def answer(line, **kwargs):  # the base commit has no skills/tdd/scripts/tests/py: a foreign tree (#4263)
        args = fake.argvs[-1]
        if list(args[:2]) == ["git", "rev-parse"]:
            return 0, "abc\n", ""
        if list(args[:3]) == ["git", "cat-file", "-t"]:
            return 128, b"", b"fatal: not a valid object name\n"
        if list(args[:3]) == ["git", "diff", "--name-only"]:
            return 0, "src/foo.py\n", ""
        if list(args[:2]) == ["git", "ls-files"]:
            return 0, "".join(f + "\0" for f in tracked), ""
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"git": answer})
    monkeypatch.chdir(tmp_path)
    for name, text in {"src/foo.py": "x = 1\n", "tests/test_foo.py": "import foo\n", gate: ""}.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (0, "tests/test_foo.py\n", "")


def test_main_maps_a_readme_edit_to_the_suite_files_naming_it_and_not_a_directory_named_like_one(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["README.md"]))
    monkeypatch.chdir(tmp_path)
    tests = tmp_path / "skills/tdd/scripts/tests"
    (tests / "py/unit").mkdir(parents=True)
    (tests / "py/unit/test_skill_conductor_launch.py").write_text('README = ROOT / "README.md"\n')
    (tests / "py/unit/test_skill_commit.py").write_text('README = parents[6] / "README.md"\n')
    (tests / "py/unit/test_other.py").write_text('text = open("CONTRIBUTING.md").read()\n')
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0,
        "skills/tdd/scripts/tests/py/unit/test_skill_commit.py\n"
        "skills/tdd/scripts/tests/py/unit/test_skill_conductor_launch.py\n",
        "")

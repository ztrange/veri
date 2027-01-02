"""In-process `check-earlier` cases for veri/tests_frozen.py: a case in a guard subject, and a path that only ends with one."""
import importlib

import pytest


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


GUARD = "tests/test_guard.py"


GUARD_ELSEWHERE = "projects/x/tests/test_guard.py"


def test_check_earlier_exits_1_naming_a_changed_case_in_a_file_whose_path_only_ends_with_a_guard_subject_3443(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests").mkdir()
    (tmp_path / "projects/x/tests").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    for name in (GUARD, GUARD_ELSEWHERE):
        (tmp_path / name).write_text("def test_existing_3443():\n    assert 1 == 1\n")
    repo = fed_commits()
    repo.add("tests", "projects")
    repo.commit("base")
    earlier = "step one ⟦guard-subject: %s⟧" % GUARD
    current = "step two edits the case again"
    for name in (GUARD, GUARD_ELSEWHERE):
        (tmp_path / name).write_text("def test_existing_3443():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, GUARD, GUARD_ELSEWHERE], cwd=tmp_path)
    repo.add("tests", "projects")
    repo.commit("step one")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    for name in (GUARD, GUARD_ELSEWHERE):
        (tmp_path / name).write_text("def test_existing_3443():\n    assert 1 == 3\n")
    repo.add("tests", "projects")
    repo.commit("step two")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert code == 1
    assert "test_existing_3443" in out and earlier in out


RED = "tests/test_red.py"


GUARD_BAK = "projects/x/tests/test_guard.py.bak"


def test_check_earlier_exits_0_for_a_later_step_changing_a_non_red_case_in_an_earlier_steps_guard_subject_and_1_naming_its_red_case_3443(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / RED).write_text("def test_older_red():\n    assert True\n")
    (tmp_path / GUARD).write_text("def test_guarded():\n    assert True, 'a'\n")
    repo = fed_commits()
    repo.add("tests")
    repo.commit("base")
    earlier, current = "step one ⟦guard-subject: %s⟧" % GUARD, "step two"
    (tmp_path / RED).write_text(
        "def test_older_red():\n    assert True\n\n\ndef test_pinned_3443():\n    assert 1 == 2\n")
    (tmp_path / GUARD).write_text("def test_guarded():\n    assert True, 'b'\n")
    run_cli(tests_frozen, ["record", "--step", earlier, RED], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / GUARD).write_text("def test_guarded():\n    assert True, 'c'\n")
    argv = ["check-earlier", str(ledger), "--step", current]

    guard_changed = run_cli(tests_frozen, argv, cwd=tmp_path)
    (tmp_path / RED).write_text(
        "def test_older_red():\n    assert True\n\n\ndef test_pinned_3443():\n    assert True\n")
    red_changed = run_cli(tests_frozen, argv, cwd=tmp_path)

    assert [guard_changed[:2], red_changed[:2]] == [
        (0, ""), (1, "test_pinned_3443 (%s)\n" % earlier)]


def test_check_earlier_exempts_a_guard_subjects_non_red_case_but_not_a_non_subject_whose_path_it_ends_with_3485(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests").mkdir()
    (tmp_path / "projects/x/tests").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / GUARD_ELSEWHERE).write_text("def test_subject_case():\n    assert True, 'a'\n")
    (tmp_path / GUARD).write_text("def test_other_case():\n    assert True, 'a'\n")
    (tmp_path / GUARD_BAK).write_text("def test_bak_case():\n    assert True, 'a'\n")
    repo = fed_commits()
    repo.add("tests", "projects")
    repo.commit("base")
    earlier, current = "step one ⟦guard-subject: %s⟧" % GUARD_ELSEWHERE, "step two"
    (tmp_path / GUARD_ELSEWHERE).write_text(
        "def test_subject_case():\n    assert True, 'b'\n\n\ndef test_red_3485():\n    assert 1 == 2\n")
    (tmp_path / GUARD).write_text("def test_other_case():\n    assert True, 'b'\n")
    (tmp_path / GUARD_BAK).write_text("def test_bak_case():\n    assert True, 'b'\n")
    run_cli(tests_frozen, ["record", "--step", earlier, GUARD_ELSEWHERE, GUARD_BAK], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    argv = ["check-earlier", str(ledger), "--step", current]
    (tmp_path / GUARD_ELSEWHERE).write_text(
        "def test_subject_case():\n    assert True, 'c'\n\n\ndef test_red_3485():\n    assert 1 == 2\n")

    subject_changed = run_cli(tests_frozen, argv, cwd=tmp_path)
    (tmp_path / GUARD).write_text("def test_other_case():\n    assert True, 'c'\n")
    other_changed = run_cli(tests_frozen, argv, cwd=tmp_path)

    (tmp_path / GUARD).write_text("def test_other_case():\n    assert True, 'b'\n")
    (tmp_path / GUARD_BAK).write_text("def test_bak_case():\n    assert True, 'c'\n")
    prefixed_changed = run_cli(tests_frozen, argv, cwd=tmp_path)

    recorded_changed = run_cli(tests_frozen, ["check", "--step", earlier], cwd=tmp_path)

    assert [subject_changed[:2], other_changed[:2], prefixed_changed[:2],
            "projects/x/tests/test_guard.py.bak" in recorded_changed[1].splitlines()] == [
        (0, ""), (1, "test_other_case (%s)\n" % earlier), (1, "test_bak_case (%s)\n" % earlier), True]

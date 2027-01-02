"""In-process `check-earlier` cases for veri/tests_frozen.py: a case whose test file was moved with `git mv`."""
import importlib

import pytest
from tests_frozen_check_earlier_support import OLDER, SUITE


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


MOVED_SUITE = "tests/unit/test_suite.py"


MOVED_RENAMED = "tests/unit/test_suite_moved.py"


MOVING = "tests/test_moved.py"


MOVED = "tests/unit/test_moved.py"


GONE = "tests/test_gone.py"


OLDER_TESTS = "tests/test_older.py"


def _moving_based(root, fed_commits):
    """root holding tests/unit/ and .tdd/, the suite holding OLDER committed as "base"; returns the fed_commits log."""
    (root / "tests/unit").mkdir(parents=True)
    (root / ".tdd").mkdir()
    (root / SUITE).write_text(OLDER)
    repo = fed_commits(root=root)
    repo.add("tests")
    repo.commit("base")
    return repo


def test_check_earlier_exits_1_naming_a_case_whose_test_file_was_git_mv_ed_with_its_assertion_changed_in_the_move_3284(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _moving_based(tmp_path, fed_commits)
    earlier, current = "step one adds a case", "step two adds another"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_3284():\n    assert 1 == 1\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.mv(SUITE, MOVED_SUITE)
    (tmp_path / MOVED_SUITE).write_text(OLDER + "\n\ndef test_pinned_3284():\n    assert 1 == 2\n")
    repo.add("tests")
    repo.commit("move")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_pinned_3284 (%s)\n" % earlier)


def test_check_earlier_exits_0_for_a_case_whose_test_file_was_git_mv_ed_with_its_body_identical_3284(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _moving_based(tmp_path, fed_commits)
    earlier, current = "step one adds a case", "step two adds another"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_3284():\n    assert 1 == 1\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.mv(SUITE, MOVED_SUITE)
    repo.add("tests")
    repo.commit("move")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_matches_a_moved_file_only_to_a_visible_copy_holding_the_case_3284(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests/unit").mkdir(parents=True)
    (tmp_path / ".hidden").mkdir()
    (tmp_path / ".tdd").mkdir()
    moved = "def test_moved_3284():\n    assert 1 == 1\n"
    gone = "def test_gone_3284():\n    assert 2 == 2\n"
    (tmp_path / OLDER_TESTS).write_text(OLDER)
    repo = fed_commits()
    repo.add("tests")
    repo.commit("base")
    earlier, current = "step one adds two cases", "step two adds another"
    (tmp_path / MOVING).write_text(moved)
    (tmp_path / GONE).write_text(gone)
    run_cli(tests_frozen, ["record", "--step", earlier, MOVING, GONE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("freeze")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.mv(MOVING, MOVED)
    (tmp_path / GONE).unlink()
    repo.add(GONE)
    repo.commit("move and delete")
    (tmp_path / "test_moved.py").write_text("def test_unrelated():\n    assert True\n")
    (tmp_path / ".hidden/test_gone.py").write_text(gone)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_gone_3284 (%s)\n" % earlier)


def test_check_earlier_exits_0_for_a_case_whose_test_file_was_git_mv_ed_to_a_different_basename_3284(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _moving_based(tmp_path, fed_commits)
    earlier, current = "step one adds a case", "step two adds another"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_3284():\n    assert 1 == 1\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.mv(SUITE, MOVED_RENAMED)
    repo.add("tests")
    repo.commit("move")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_0_for_a_moved_case_whose_only_change_is_its_parents_root_lookup_3284(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _moving_based(tmp_path, fed_commits)
    earlier, current = "step one adds a case", "step two adds another"
    case = "def test_roots_3284():\n    root = Path(__file__).parents[4]\n    assert root.name\n"
    (tmp_path / SUITE).write_text(OLDER + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.mv(SUITE, MOVED_SUITE)
    (tmp_path / MOVED_SUITE).write_text(OLDER + "\n\n" + case.replace("parents[4]", "parents[5]"))
    repo.add("tests")
    repo.commit("move")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_1_naming_a_case_weakened_in_its_still_existing_recorded_file_while_a_sibling_holds_its_original_body_4601(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _moving_based(tmp_path, fed_commits)
    earlier, current = "step one adds a case", "step two adds another"
    original = OLDER + "\n\ndef test_q_4601():\n    assert 1 == 1\n"
    (tmp_path / SUITE).write_text(original)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_q_4601():\n    assert True\n")
    (tmp_path / MOVED).write_text(original)
    repo.add("tests")
    repo.commit("weaken the case and copy its original")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_q_4601 (%s)\n" % earlier)

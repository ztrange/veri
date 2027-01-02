"""In-process cases for veri/tests_frozen.py: the records and cases check-earlier leaves out, and those it still flags."""
import hashlib

import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


def test_check_earlier_except_the_current_steps_own_case_still_exits_1_naming_an_earlier_steps_case_the_repair_changed_2596(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    original = ("def test_earlier_case():\n    assert 1 + 1 == 2\n\n\n"
                "def test_current_case():\n    assert 2 - 1 == 1\n")
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    earlier, later = "the earlier step", "the current step"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)[0]
    suite.write_text(original.replace("1 + 1 == 2", "1 + 1 == 3").replace("2 - 1 == 1", "2 - 1 == 0"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later, "--except", "test_current_case"],
                     cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "test_earlier_case (%s)\n" % earlier))


def test_check_earlier_ignores_the_record_of_an_unchecked_step_and_still_flags_the_same_record_once_ticked_2563(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    original = "def test_bailed_case():\n    assert 1 + 1 == 2\n"
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    first, bailed, current = "step A", "step B", "step C"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (first, bailed, current))
    recorded = run_cli(tests_frozen, ["record", "--step", bailed, "test_suite.py"], cwd=tmp_path)[0]
    suite.write_text(original.replace("1 + 1 == 2", "1 + 1 == 3"))
    ticked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (first, bailed, current))

    unchecked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, ticked, unchecked) == (0, (1, "test_bailed_case (%s)\n" % bailed), (0, ""))


def test_check_earlier_still_flags_the_record_of_a_step_ticked_green_with_its_refactor_pending_2563(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    original = "def test_pending_case():\n    assert 1 + 1 == 2\n"
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    first, pending, current = "step A", "step B", "step C"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (first, pending, current))
    recorded = run_cli(tests_frozen, ["record", "--step", pending + " ⟂ refactor pending", "test_suite.py"],
                       cwd=tmp_path)[0]
    suite.write_text(original.replace("1 + 1 == 2", "1 + 1 == 3"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "test_pending_case (%s ⟂ refactor pending)\n" % pending))


def test_check_earlier_skips_a_recorded_case_in_no_revision_of_its_file_naming_it_with_its_step_and_record_2637(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    suite.write_text("def test_ghost():\n    assert 1 + 1 == 2\n")
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.case_identity, "renamed_to", lambda *args: None)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name: ["0" * 40])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "1" * 40)
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, later = "the earlier step B", "the later step C"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)[0]
    suite.write_text("def test_other():\n    assert 2 - 1 == 1\n")
    record = ".tdd/tests-frozen-%s.record" % hashlib.sha256(earlier.encode()).hexdigest()[:16]

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (recorded, code, out) == (0, 0, "")
    assert [phrase in err for phrase in ("test_ghost", earlier, record, "no revision of this branch", "skipped")] == [
        True] * 5


def test_check_earlier_still_flags_a_recorded_case_a_reachable_revision_held_and_the_tree_lost_2637(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    suite.write_text("def test_real():\n    assert 1 + 1 == 2\n")
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {"test_real": "def test_real():\n    pass\n"})
    monkeypatch.setattr(tests_frozen.case_identity, "renamed_to", lambda *args: None)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name: ["0" * 40])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "1" * 40)
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, later = "the earlier step B", "the later step C"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)[0]
    suite.write_text("def test_other():\n    assert 2 - 1 == 1\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (recorded, code, out) == (0, 1, "test_real (%s)\n" % earlier)


def test_check_earlier_reports_the_changed_case_alone_on_stdout_and_names_the_ghost_beside_it_as_skipped_2637(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    suite.write_text("def test_ghost():\n    assert 1 + 1 == 2\n\n\ndef test_changed():\n    assert 2 - 1 == 1\n")
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.case_identity, "renamed_to", lambda *args: None)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name: ["0" * 40])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "1" * 40)
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, later = "the earlier step B", "the later step C"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)[0]
    suite.write_text("def test_changed():\n    assert 2 - 1 == 0\n")

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (recorded, code, out) == (0, 1, "test_changed (%s)\n" % earlier)
    assert "test_ghost" in err and "skipped" in err


def test_check_earlier_refuses_a_case_whose_test_file_is_deleted_with_no_counterpart_at_any_path_naming_it_3284(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_suite.py"
    suite.write_text("def test_real():\n    assert 1 + 1 == 2\n")
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {"test_real": "def test_real():\n    pass\n"})
    monkeypatch.setattr(tests_frozen.case_identity, "renamed_to", lambda *args: None)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name: ["0" * 40])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "1" * 40)
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, later = "the earlier step B", "the later step C"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)[0]
    suite.unlink()

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (recorded, code, out) == (0, 1, "test_real (%s)\n" % earlier)

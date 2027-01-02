"""In-process cases for veri/tests_frozen.py: two cases of one file sharing a name."""
import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


def test_check_earlier_exits_0_for_a_python_def_case_sharing_its_name_with_another_unchanged_since_head_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch, fake_processes):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_dup.py"
    suite.write_text("def test_dup():\n    assert 1 + 1 == 2\n\n\ndef test_dup():\n    assert 2 + 2 == 4\n")
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)

    fake_processes.answers({"git show": lambda line, **kwargs: (0, suite.read_bytes(), b"")})
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_dup.py"], cwd=tmp_path)[0]

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_earlier_exits_0_for_a_js_call_form_case_sharing_its_name_under_two_describes_unchanged_since_head_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch, fake_processes):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "dup.test.ts"
    suite.write_text(
        'describe("a", () => {\n  it("dup", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n\n'
        'describe("b", () => {\n  it("dup", () => {\n    expect(2 + 2).toBe(4);\n  });\n});\n')
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)

    fake_processes.answers({"git show": lambda line, **kwargs: (0, suite.read_bytes(), b"")})
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "dup.test.ts"], cwd=tmp_path)[0]

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_step_exits_0_for_a_fixture_repair_step_of_a_file_with_two_python_def_cases_sharing_a_name_after_an_edit_outside_both_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_dup.py"
    original = "def test_dup():\n    assert 1 + 1 == 2\n\n\ndef test_dup():\n    assert 2 + 2 == 4\n"
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "head_cases_all", lambda name: [])
    step = "the case passes: repairs the fixture 'db' in test_dup.py, reproduced by a case in test_dup.py ⟦fixture-repair⟧"
    recorded = run_cli(tests_frozen, ["record", "--step", step, "test_dup.py"], cwd=tmp_path)[0]
    suite.write_text("import os\n\n\n" + original)

    answer = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_step_exits_0_for_a_fixture_repair_step_of_a_file_with_two_js_call_form_cases_sharing_a_name_after_an_edit_outside_both_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "dup.test.ts"
    original = (
        'describe("a", () => {\n  it("dup", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n\n'
        'describe("b", () => {\n  it("dup", () => {\n    expect(2 + 2).toBe(4);\n  });\n});\n')
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "head_cases_all", lambda name: [])
    step = "the case passes: repairs the fixture 'db' in dup.test.ts, reproduced by a case in dup.test.ts ⟦fixture-repair⟧"
    recorded = run_cli(tests_frozen, ["record", "--step", step, "dup.test.ts"], cwd=tmp_path)[0]
    suite.write_text("import { expect } from 'vitest';\n\n" + original)

    answer = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_record_step_writes_only_the_edited_twin_of_two_python_def_cases_sharing_a_name_and_leaves_the_untouched_one_out_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch, fake_processes):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_dup.py"
    at_head = "def test_dup():\n    assert 1 + 1 == 2\n\n\ndef test_dup():\n    assert 2 + 2 == 4\n"
    suite.write_text(at_head.replace("2 + 2 == 4", "3 + 3 == 6"))
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])

    fake_processes.answers({"git show": lambda line, **kwargs: (0, at_head.encode(), b"")})
    step = "step A"
    recorded = run_cli(tests_frozen, ["record", "--step", step, "test_dup.py"], cwd=tmp_path)
    record = run_cli(tests_frozen, ["path", step], cwd=tmp_path)[1].strip()

    assert recorded[:2] == (0, "")
    written = (tmp_path / record).read_text().splitlines()
    digests = [line.split("\t")[2] for line in written if line.startswith("body: ")]

    assert digests == [tests_frozen.body_digest("def test_dup():\n    assert 3 + 3 == 6")]


def test_check_earlier_flags_an_edit_inside_the_first_of_two_python_def_cases_sharing_a_name_both_added_since_head_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_dup.py"
    original = "def test_dup():\n    assert 1 + 1 == 2\n\n\ndef test_dup():\n    assert 2 + 2 == 4\n"
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "head_cases_all", lambda name: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_dup.py"], cwd=tmp_path)[0]
    suite.write_text(original.replace("1 + 1 == 2", "1 + 2 == 3"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "test_dup (%s)\n" % earlier))


def test_check_earlier_flags_an_edit_inside_the_second_of_two_python_def_cases_sharing_a_name_both_added_since_head_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_dup.py"
    original = "def test_dup():\n    assert 1 + 1 == 2\n\n\ndef test_dup():\n    assert 2 + 2 == 4\n"
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "head_cases_all", lambda name: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "test_dup.py"], cwd=tmp_path)[0]
    suite.write_text(original.replace("2 + 2 == 4", "2 + 3 == 5"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "test_dup (%s)\n" % earlier))


def _twins_added_since_head(tmp_path, tests_frozen, monkeypatch, name, original):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / name
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "head_cases_all", lambda name: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] step A\n- [ ] step B\n")
    return suite, ledger


_PY_TWINS = "def test_dup():\n    assert 1 + 1 == 2\n\n\ndef test_dup():\n    assert 2 + 2 == 4\n"


_JS_TWINS = ('describe("a", () => {\n  it("dup", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n\n'
             'describe("b", () => {\n  it("dup", () => {\n    expect(2 + 2).toBe(4);\n  });\n});\n')


def test_check_earlier_exits_0_for_two_python_def_cases_sharing_a_name_both_added_since_head_and_left_unchanged_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite, ledger = _twins_added_since_head(tmp_path, tests_frozen, monkeypatch, "test_dup.py", _PY_TWINS)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "test_dup.py"], cwd=tmp_path)[0]

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_earlier_exits_0_for_two_js_call_form_cases_sharing_a_name_under_two_describes_both_added_since_head_and_left_unchanged_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite, ledger = _twins_added_since_head(tmp_path, tests_frozen, monkeypatch, "dup.test.ts", _JS_TWINS)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "dup.test.ts"], cwd=tmp_path)[0]

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_earlier_flags_an_edit_inside_the_first_of_two_js_call_form_cases_sharing_a_name_both_added_since_head_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite, ledger = _twins_added_since_head(tmp_path, tests_frozen, monkeypatch, "dup.test.ts", _JS_TWINS)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "dup.test.ts"], cwd=tmp_path)[0]
    suite.write_text(_JS_TWINS.replace("expect(1 + 1).toBe(2)", "expect(1 + 2).toBe(3)"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "dup (step A)\n"))


def test_check_earlier_flags_an_edit_inside_the_second_of_two_js_call_form_cases_sharing_a_name_both_added_since_head_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite, ledger = _twins_added_since_head(tmp_path, tests_frozen, monkeypatch, "dup.test.ts", _JS_TWINS)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "dup.test.ts"], cwd=tmp_path)[0]
    suite.write_text(_JS_TWINS.replace("expect(2 + 2).toBe(4)", "expect(2 + 3).toBe(5)"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "dup (step A)\n"))


def _twins_one_edited_since_head(tmp_path, tests_frozen, monkeypatch, fake_processes, edited_first):
    """A step records only the twin it edited (one digest) out of two same-named twins that head holds."""
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_dup.py"
    at_head = _PY_TWINS
    suite.write_text(at_head.replace("1 + 1 == 2", "1 + 2 == 3") if edited_first
                     else at_head.replace("2 + 2 == 4", "3 + 3 == 6"))
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    fake_processes.answers({"git show": (0, at_head.encode(), b"")})
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] step A\n- [ ] step B\n")
    return suite, ledger


def test_check_earlier_exits_0_when_a_step_recorded_only_the_first_of_two_same_named_twins_and_both_are_unchanged_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch, fake_processes):
    suite, ledger = _twins_one_edited_since_head(tmp_path, tests_frozen, monkeypatch, fake_processes, edited_first=True)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "test_dup.py"], cwd=tmp_path)[0]
    path = run_cli(tests_frozen, ["path", "step A"], cwd=tmp_path)[1].strip()
    digests = [line for line in (tmp_path / path).read_text().splitlines() if line.startswith("body: ")]

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, len(digests), answer) == (0, 1, (0, ""))


def test_check_earlier_exits_0_when_a_step_recorded_only_the_second_of_two_same_named_twins_and_both_are_unchanged_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch, fake_processes):
    suite, ledger = _twins_one_edited_since_head(tmp_path, tests_frozen, monkeypatch, fake_processes, edited_first=False)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "test_dup.py"], cwd=tmp_path)[0]
    path = run_cli(tests_frozen, ["path", "step A"], cwd=tmp_path)[1].strip()
    digests = [line for line in (tmp_path / path).read_text().splitlines() if line.startswith("body: ")]

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, len(digests), answer) == (0, 1, (0, ""))


def test_check_earlier_flags_a_recorded_twin_removed_while_the_other_same_named_twin_is_unchanged_2543(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite, ledger = _twins_added_since_head(tmp_path, tests_frozen, monkeypatch, "test_dup.py", _PY_TWINS)
    recorded = run_cli(tests_frozen, ["record", "--step", "step A", "test_dup.py"], cwd=tmp_path)[0]
    suite.write_text("def test_dup():\n    assert 2 + 2 == 4\n")

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step B"], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "test_dup (step A)\n"))

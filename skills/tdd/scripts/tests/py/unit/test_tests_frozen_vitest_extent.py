"""In-process cases for veri/tests_frozen.py: cases of a .ts suite, and a case's digested extent when cases are added around it."""
import hashlib

import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


def test_check_on_a_ts_file_flags_an_edit_inside_a_recorded_it_body_and_not_one_outside_every_case_2426(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "a.test.ts"
    original = (
        'import { it, test } from "vitest";\n'
        'it("adds two numbers", () => {\n  expect(1 + 1).toBe(2);\n});\n'
        'test("subtracts", () => {\n  expect(2 - 1).toBe(1);\n});\n')
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    step = "the case passes: repairs the fixture 'db' in a.test.ts, reproduced by a case in a.test.ts ⟦fixture-repair⟧"
    recorded = run_cli(tests_frozen, ["record", "--step", step, "a.test.ts"], cwd=tmp_path)[0]

    suite.write_text(original.replace('"vitest"', '"vitest/globals"'))
    outside = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)[:2]
    suite.write_text(original.replace("toBe(2)", "toBe(3)"))
    inside = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)[:2]

    assert (recorded, outside, inside) == (0, (0, ""), (1, "a.test.ts\n"))


def test_check_earlier_except_a_vitest_case_by_title_leaves_it_unreported_while_an_unexcepted_one_still_is_2426(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "a.test.ts"
    original = (
        'import { it, test } from "vitest";\n'
        'it("adds two numbers", () => {\n  expect(1 + 1).toBe(2);\n});\n'
        'test("subtracts", () => {\n  expect(2 - 1).toBe(1);\n});\n')
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.case_history, "has_rev", lambda rev: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    earlier, later = "the earlier step", "the later step"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "a.test.ts"], cwd=tmp_path)[0]
    suite.write_text(original.replace("toBe(2)", "toBe(3)").replace("toBe(1)", "toBe(0)"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later, "--except", "adds two numbers"],
                     cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "subtracts (%s)\n" % earlier))


def test_differing_tests_counts_a_spec_ts_and_a_ts_file_under_tests_dir_as_test_files_and_not_a_plain_ts_or_d_ts_2426(
        tmp_path, tests_frozen, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    listings = {"diff": b"src/app.spec.ts\0src/app.ts\0", "ls-files": b"src/__tests__/sum.ts\0src/types.d.ts\0"}

    fake_processes.answers({"git ": lambda line, **_: (0, listings[line.split()[1]], b"")})

    assert tests_frozen.differing_tests() == ["src/app.spec.ts", "src/__tests__/sum.ts"]


def test_check_earlier_leaves_a_vitest_it_case_unchanged_when_a_second_case_is_appended_after_it_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    original = 'describe("sum", () => {\n  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n'
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "sum.test.ts"], cwd=tmp_path)[0]
    suite.write_text(original.replace(
        "  });\n});\n", '  });\n\n  it("subtracts", () => {\n    expect(3 - 1).toBe(2);\n  });\n});\n'))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_earlier_leaves_a_vitest_it_case_last_in_its_describe_unchanged_when_a_case_is_inserted_into_either_describe_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    original = (
        'describe("sum", () => {\n  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n\n'
        'describe("diff", () => {\n  it("subtracts", () => {\n    expect(3 - 1).toBe(2);\n  });\n});\n')
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "sum.test.ts"], cwd=tmp_path)[0]
    new_case = '  it("multiplies", () => {\n    expect(2 * 2).toBe(4);\n  });\n'

    suite.write_text(original.replace("  });\n});\n\ndescribe", "  });\n\n" + new_case + "});\n\ndescribe"))
    into_first = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]
    suite.write_text(original[:-len("});\n")] + "\n" + new_case + "});\n")
    into_second = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, into_first, into_second) == (0, (0, ""), (0, ""))


def test_check_earlier_leaves_a_vitest_it_case_last_before_a_finish_trailer_unchanged_when_a_case_is_appended_after_it_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    original = 'describe("sum", () => {\n  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\nfinish\n'
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "sum.test.ts"], cwd=tmp_path)[0]
    suite.write_text(original.replace(
        "  });\n});\n", '  });\n\n  it("subtracts", () => {\n    expect(3 - 1).toBe(2);\n  });\n});\n'))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_step_exits_0_for_a_vitest_it_case_after_a_case_is_appended_to_the_file_that_recorded_it_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    original = 'describe("sum", () => {\n  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n'
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    step = "the case passes: repairs the fixture 'db' in sum.test.ts, reproduced by a case in sum.test.ts ⟦fixture-repair⟧"
    recorded = run_cli(tests_frozen, ["record", "--step", step, "sum.test.ts"], cwd=tmp_path)[0]
    suite.write_text(original.replace(
        "  });\n});\n", '  });\n\n  it("subtracts", () => {\n    expect(3 - 1).toBe(2);\n  });\n});\n'))

    answer = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (0, ""))


def test_check_earlier_flags_an_edit_inside_a_recorded_vitest_it_case_naming_it_with_cases_appended_around_it_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    original = 'describe("sum", () => {\n  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n'
    suite.write_text(original)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "sum.test.ts"], cwd=tmp_path)[0]
    edited = original.replace("toBe(2)", "toBe(3)")
    suite.write_text(edited.replace(
        "  });\n});\n", '  });\n\n  it("subtracts", () => {\n    expect(3 - 1).toBe(2);\n  });\n});\n'))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "adds (%s)\n" % earlier))


def test_record_digests_a_python_def_case_over_its_ast_span_decorators_included_whatever_follows_it_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_sum.py"
    adds = '@pytest.mark.slow\ndef test_adds():\n    assert 1 + 1 == 2\n'
    suite.write_text('import pytest\n\n\n%s\n\ndef test_subtracts():\n    assert 3 - 1 == 2\n' % adds)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    step = "step A"

    recorded = run_cli(tests_frozen, ["record", "--step", step, "test_sum.py"], cwd=tmp_path)[0]

    record = (tmp_path / tests_frozen.record_path(step)).read_text()
    digest = hashlib.sha256(adds.rstrip().encode()).hexdigest()
    assert (recorded, "body: test_sum.py\ttest_adds\t%s\n" % digest in record) == (0, True)


def test_check_earlier_exits_0_for_a_format_2_record_of_a_vitest_it_case_digested_over_the_old_extent_against_the_unchanged_file_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    adds = '  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n'
    suite.write_text('describe("sum", () => {\n%s});\n' % adds)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    old_extent = (adds + "});\n").strip().rstrip()
    record = tmp_path / tests_frozen.record_path(earlier)
    record.write_text("deadbeef  sum.test.ts\nformat: 2\ncase: adds\nbody: sum.test.ts\tadds\t%s\n"
                      % hashlib.sha256(old_extent.encode()).hexdigest())

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert answer == (0, "")


def test_check_earlier_exits_0_for_a_format_2_record_of_a_vitest_it_case_followed_by_a_second_case_digested_over_the_old_extent_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    adds = '  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n\n'
    subtracts = '  it("subtracts", () => {\n    expect(3 - 1).toBe(2);\n  });\n});\n'
    suite.write_text('describe("sum", () => {\n%s%s' % (adds, subtracts))
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    record = tmp_path / tests_frozen.record_path(earlier)
    record.write_text("deadbeef  sum.test.ts\nformat: 2\ncase: adds\nbody: sum.test.ts\tadds\t%s\n"
                      % hashlib.sha256(adds.strip().encode()).hexdigest())

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert answer == (0, "")


def test_check_earlier_flags_an_edit_inside_a_vitest_it_case_of_a_format_2_record_digested_over_the_old_extent_naming_it_2591(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum.test.ts"
    adds = '  it("adds", () => {\n    expect(1 + 1).toBe(2);\n  });\n'
    suite.write_text('describe("sum", () => {\n%s});\n' % adds.replace("toBe(2)", "toBe(3)"))
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(tests_frozen.tests_frozen_check_earlier, "write_pass_marker", lambda step, tree: None)
    earlier, current = "step A", "step B"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    old_extent = (adds + "});\n").strip()
    record = tmp_path / tests_frozen.record_path(earlier)
    record.write_text("deadbeef  sum.test.ts\nformat: 2\ncase: adds\nbody: sum.test.ts\tadds\t%s\n"
                      % hashlib.sha256(old_extent.encode()).hexdigest())

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert answer == (1, "adds (%s)\n" % earlier)

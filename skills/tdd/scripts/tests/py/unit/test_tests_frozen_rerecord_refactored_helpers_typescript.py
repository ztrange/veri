"""In-process rerecord-refactored cases on a TypeScript or jest case's helper, on a history committed through fed_commits (PRD 017.12)."""
import importlib

import pytest
from tests_frozen_rerecord_refactored_helpers_support import PLAN_LEDGER, STEPS, _plan_repo, _refactored, _skip_lines


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


TS_SUITE = "suite.test.ts"


TS_NAMES = ("one", "two", "three")


TS_INLINE = "".join("it('%s', () => {\n  const x = 1;\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n});\n\n" % n
                    for n in TS_NAMES)


def _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, refactored):
    """Three TS cases recorded as `inline`, refactored to `refactored`; returns (rerecord code, its stderr,
    check-earlier's (code, stdout))."""
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, TS_SUITE, inline, refactored)
    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]
    return code, err, checked


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_three_typescript_cases_sharing_a_function_helper_the_refactor_introduced_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    shared = "".join("it('%s', () => {\n  const x = 1;\n  sharedBase();\n});\n\n" % n for n in TS_NAMES)
    helper = "function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n}\n"

    code, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, TS_INLINE,
                                        shared + helper)

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_three_typescript_cases_sharing_a_function_helper_named_test_helper_the_refactor_introduced_2931(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    shared = "".join("it('%s', () => {\n  const x = 1;\n  testHelper();\n});\n\n" % n for n in TS_NAMES)
    helper = "function testHelper() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n}\n"

    code, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, TS_INLINE,
                                        shared + helper)

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_three_typescript_cases_sharing_an_arrow_function_helper_the_refactor_introduced_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    shared = "".join("it('%s', () => {\n  const x = 1;\n  sharedBase();\n});\n\n" % n for n in TS_NAMES)
    helper = "const sharedBase = () => {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n};\n"

    code, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, TS_INLINE,
                                        shared + helper)

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_then_check_earlier_exits_1_naming_the_cases_when_the_refactor_adds_an_assertion_line_to_the_shared_typescript_helper_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = "".join("it('%s', () => {\n  const x = 1;\n  expect(x).toBe(%d);\n});\n\n" % (n, i)
                     for i, n in enumerate(TS_NAMES, 1))
    shared = "".join("it('%s', () => {\n  const x = 1;\n  sharedBase();\n});\n\n" % n for n in TS_NAMES)
    helper = "function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n  expect(x).toBe(4);\n}\n"

    _, err, (checked, _) = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline,
                                          shared + helper)

    skipped = [line for line in err.splitlines() if line.startswith("skipped: suite.test.ts ")]
    assert (bool(skipped), checked) == (True, 1)


def _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper, shared=None):
    """Three TS cases with inline expects, refactored into `shared` + `helper`; returns (skipped lines, check-earlier code)."""
    shared = shared or "".join("it('%s', () => {\n  const x = 1;\n  sharedBase();\n});\n\n" % n for n in TS_NAMES)
    _, err, (checked, _) = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, TS_INLINE,
                                          shared + helper)
    return [line.split(" (")[0] for line in err.splitlines() if line.startswith("skipped: ")], checked


@pytest.mark.parametrize("opener", ["let sharedBase = () => {", "return sharedBase = () => {"])
def test_rerecord_refactored_does_not_take_a_let_or_return_line_for_a_typescript_helper_definition_and_check_earlier_exits_1_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, opener):
    helper = opener + "\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n};\n"

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (len(skipped), checked) == (3, 1)


def test_rerecord_refactored_does_not_count_the_assertions_of_a_function_following_the_shared_typescript_helper_as_the_helpers_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = ("function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n}\n"
              "function unrelated() {\n  expect(x).toBe(9);\n}\n")

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (skipped, checked) == ([], 0)


def test_rerecord_refactored_skips_every_case_and_check_earlier_exits_1_when_the_refactor_deletes_an_assertion_from_the_shared_typescript_helper_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = "function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n}\n"

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (len(skipped), checked) == (3, 1)


def test_rerecord_refactored_skips_only_the_case_whose_helper_call_line_the_refactor_deleted_and_check_earlier_exits_1_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = "function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n}\n"
    shared = "".join("it('%s', () => {\n  const x = 1;\n%s});\n\n" % (n, "  sharedBase();\n" if n != "two" else "")
                     for n in ("one", "two", "three"))

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper, shared)

    assert (skipped, checked) == (["skipped: suite.test.ts two"], 1)


def test_rerecord_refactored_does_not_let_a_non_arrow_const_before_the_shared_typescript_arrow_helper_swallow_it_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = ("const y = 2;\n"
              "const sharedBase = () => {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n};\n")

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (skipped, checked) == ([], 0)


def test_rerecord_refactored_does_not_count_the_assertions_of_a_non_arrow_const_following_the_shared_typescript_helper_as_the_helpers_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = ("const sharedBase = () => {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n};\n"
              "const unrelated = 3;\nexpect(x).toBe(9);\n")

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (skipped, checked) == ([], 0)


def test_rerecord_refactored_does_not_take_a_non_arrow_const_the_cases_call_for_a_typescript_helper_definition_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = ("function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n}\n"
              "const other = wrap(() => {\n  expect(x).toBe(9);\n});\n")
    shared = "".join("it('%s', () => {\n  const x = 1;\n  sharedBase();\n  other();\n});\n\n" % n
                     for n in ("one", "two", "three"))

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper, shared)

    assert (skipped, checked) == ([], 0)


@pytest.mark.parametrize("opener", ["const sharedBase = async () => {", "const sharedBase = x => {"])
def test_rerecord_refactored_takes_an_async_or_single_parameter_typescript_arrow_const_for_the_shared_helper_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, opener):
    helper = opener + "\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n};\n"

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (skipped, checked) == ([], 0)


@pytest.mark.parametrize("word", ["constants", "functional"])
def test_rerecord_refactored_does_not_end_the_shared_typescript_helper_at_a_column_0_line_merely_starting_with_a_keyword_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, word):
    helper = ("const sharedBase = () => {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n%s\n  expect(x).toBe(3);\n};\n" % word)

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (skipped, checked) == ([], 0)


def test_rerecord_refactored_does_not_take_a_typescript_arrow_const_the_cases_do_not_call_for_their_helper_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    helper = ("function sharedBase() {\n  expect(x).toBe(1);\n  expect(x).toBe(2);\n  expect(x).toBe(3);\n}\n"
              "const other = () => {\n  expect(x).toBe(9);\n};\n")

    skipped, checked = _ts_shared_move(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, helper)

    assert (skipped, checked) == ([], 0)


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_a_jest_case_whose_expect_lines_the_refactor_moved_into_a_top_level_assert_helper_5268(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = "test('x', () => {\n  const r = run();\n  expect(r.a).toBe(1);\n  expect(r.b).toBe(2);\n});\n"
    extracted = ("test('x', () => {\n  const r = run();\n  assertAB(r);\n});\n\n"
                 "function assertAB(r) {\n  expect(r.a).toBe(1);\n  expect(r.b).toBe(2);\n}\n")

    code, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, extracted)

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_skips_a_jest_case_whose_refactor_moved_its_expect_lines_into_a_top_level_assert_helper_but_deleted_one_and_check_earlier_exits_1_5268(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = "test('x', () => {\n  const r = run();\n  expect(r.a).toBe(1);\n  expect(r.b).toBe(2);\n});\n"
    extracted = ("test('x', () => {\n  const r = run();\n  assertAB(r);\n});\n\n"
                 "function assertAB(r) {\n  expect(r.a).toBe(1);\n}\n")

    _, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, extracted)

    assert (_skip_lines(err, TS_SUITE + " x"), checked[0]) == (1, 1)


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_a_jest_case_whose_expect_lines_the_refactor_moved_into_a_typed_arrow_const_helper_5268(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = "test('x', () => {\n  const r = run();\n  expect(r.a).toBe(1);\n  expect(r.b).toBe(2);\n});\n"
    extracted = ("test('x', () => {\n  const r = run();\n  checkAB(r);\n});\n\n"
                 "const checkAB = (r: R): void => {\n  expect(r.a).toBe(1);\n  expect(r.b).toBe(2);\n};\n")

    code, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, extracted)

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_skips_a_jest_case_whose_refactor_moved_its_expect_lines_into_a_typed_arrow_const_helper_but_deleted_one_and_check_earlier_exits_1_5268(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = "test('x', () => {\n  const r = run();\n  expect(r.a).toBe(1);\n  expect(r.b).toBe(2);\n});\n"
    extracted = ("test('x', () => {\n  const r = run();\n  checkAB(r);\n});\n\n"
                 "const checkAB = (r: R): void => {\n  expect(r.a).toBe(1);\n};\n")

    _, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, extracted)

    assert (_skip_lines(err, TS_SUITE + " x"), checked[0]) == (1, 1)


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_a_jest_case_whose_expect_lines_the_refactor_moved_into_a_function_helper_inside_a_describe_callback_5268(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = ("describe('s', () => {\n  test('x', () => {\n    const r = run();\n"
              "    expect(r.a).toBe(1);\n    expect(r.b).toBe(2);\n  });\n});\n")
    extracted = ("describe('s', () => {\n  function checkAB(r) {\n    expect(r.a).toBe(1);\n"
                 "    expect(r.b).toBe(2);\n  }\n\n  test('x', () => {\n    const r = run();\n"
                 "    checkAB(r);\n  });\n});\n")

    code, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, extracted)

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_skips_a_jest_case_whose_refactor_moved_its_expect_lines_into_a_function_helper_inside_a_describe_callback_but_deleted_one_and_check_earlier_exits_1_5268(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    inline = ("describe('s', () => {\n  test('x', () => {\n    const r = run();\n"
              "    expect(r.a).toBe(1);\n    expect(r.b).toBe(2);\n  });\n});\n")
    extracted = ("describe('s', () => {\n  function checkAB(r) {\n    expect(r.a).toBe(1);\n"
                 "  }\n\n  test('x', () => {\n    const r = run();\n    checkAB(r);\n  });\n});\n")

    _, err, checked = _ts_rerecorded(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, inline, extracted)

    assert (_skip_lines(err, TS_SUITE + " x"), checked[0]) == (1, 1)

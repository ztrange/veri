"""In-process cases for veri/tests_frozen.py: where the cases verb cuts a JavaScript or a Go case, and its title."""
import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


@pytest.mark.parametrize("quote", ['"', "'"])
def test_cases_records_a_js_title_holding_an_escaped_quote_of_its_own_kind_whole_and_unescaped_2765(
        tests_frozen, quote):
    title = "a \\%sb\\%s c" % (quote, quote)
    text = "it(%s%s%s, () => {\n  expect(1).toBe(1);\n});\n" % (quote, title, quote)

    assert [name for name, _ in tests_frozen.cut_cases(text)] == ["a %sb%s c" % (quote, quote)]


def test_cases_records_two_js_titles_differing_only_after_an_escaped_quote_as_two_cases_2765(tests_frozen):
    text = ('it("shows \\"¿Ya contrataste?", () => {\n  expect(1).toBe(1);\n});\n\n'
            'it("shows \\"Validando", () => {\n  expect(2).toBe(2);\n});\n')

    assert [name for name, _ in tests_frozen.cut_cases(text)] == ['shows "¿Ya contrataste?', 'shows "Validando']


def test_cases_records_a_js_backtick_title_without_interpolation_2765(tests_frozen):
    text = "it(`shows the login page`, () => {\n  expect(1).toBe(1);\n});\n"

    assert [name for name, _ in tests_frozen.cut_cases(text)] == ["shows the login page"]


def test_cases_records_a_js_backtick_title_holding_an_interpolation_whole_as_written_2765(tests_frozen):
    text = "it(`shows ${name} on the login page`, () => {\n  expect(1).toBe(1);\n});\n"

    assert [name for name, _ in tests_frozen.cut_cases(text)] == ["shows ${name} on the login page"]


def test_cases_records_a_go_test_function_as_a_case_named_for_it_2799(tests_frozen):
    text = 'package x\n\nfunc TestX(t *testing.T) {\n\tif 1+1 != 2 {\n\t\tt.Fatal("no")\n\t}\n}\n'

    assert [name for name, _ in tests_frozen.cut_cases(text)] == ["TestX"]


def test_cases_ends_a_go_case_at_its_first_column_0_closing_brace_with_a_helper_after_the_last_case_2863(tests_frozen):
    case = 'func TestX(t *testing.T) {\n\tif 1+1 != 2 {\n\t\tt.Fatal("no")\n\t}\n\thelper(t)\n}'
    text = 'package x\n\n%s\n\nfunc helper(t *testing.T) {\n\tt.Fatal("a")\n}\n' % case

    assert tests_frozen.cut_cases(text) == [("TestX", case)]


def test_cases_leaves_a_go_function_not_named_test_out_of_the_cases_2799(tests_frozen):
    text = 'package x\n\nfunc helper(t *testing.T) {\n}\n\nfunc TestX(t *testing.T) {\n}\n'

    assert [name for name, _ in tests_frozen.cut_cases(text)] == ["TestX"]


def test_check_earlier_flags_an_edit_inside_a_recorded_go_test_function_naming_it_2799(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "sum_test.go"
    original = 'package x\n\nfunc TestX(t *testing.T) {\n\tif 1+1 != 2 {\n\t\tt.Fatal("no")\n\t}\n}\n'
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
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "sum_test.go"], cwd=tmp_path)[0]
    suite.write_text(original.replace("1+1 != 2", "1+1 != 3"))

    answer = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2]

    assert (recorded, answer) == (0, (1, "TestX (%s)\n" % earlier))


def test_cases_cuts_a_vitest_case_holding_an_unbalanced_paren_literal_at_its_own_closing_call_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("reports unmarked", () => {\n'
        "    const source = 'it.each([1, 2])(\"checks %s\", (value) => {';\n"
        "    expect(source).toBeTruthy();\n"
        "  });\n"
        "  const between = 1;\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["reports unmarked"]

    assert body.endswith("  })") and "between" not in body and "second" not in body


def test_cases_cuts_a_vitest_case_holding_a_double_quoted_unbalanced_paren_literal_at_its_own_closing_call_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("holds a double quote", () => {\n'
        '    const source = "checks (value";\n'
        "    expect(source).toBeTruthy();\n"
        "  });\n"
        "  const between = 1;\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["holds a double quote"]

    assert body.endswith("  })") and "between" not in body and "second" not in body


def test_cases_cuts_a_vitest_case_holding_a_template_quoted_unbalanced_paren_literal_at_its_own_closing_call_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("holds a template quote", () => {\n'
        "    const source = `checks (value`;\n"
        "    expect(source).toBeTruthy();\n"
        "  });\n"
        "  const between = 1;\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["holds a template quote"]

    assert body.endswith("  })") and "between" not in body and "second" not in body


def test_cases_cuts_a_vitest_case_holding_an_escaped_quote_then_an_unbalanced_paren_literal_at_its_own_closing_call_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("holds an escaped quote", () => {\n'
        '    const source = "say \\"hi (";\n'
        "    expect(source).toBeTruthy();\n"
        "  });\n"
        "  const between = 1;\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["holds an escaped quote"]

    assert body.endswith("  })") and "between" not in body and "second" not in body


def test_cases_cuts_a_vitest_case_holding_a_line_comment_with_an_unbalanced_paren_at_its_own_closing_call_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("holds a line comment", () => {\n'
        "    // checks (value\n"
        "    expect(1).toBe(1);\n"
        "  });\n"
        "  const between = 1;\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["holds a line comment"]

    assert body.endswith("  })") and "between" not in body and "second" not in body


def test_cases_cuts_a_vitest_case_holding_a_block_comment_with_an_unbalanced_paren_at_its_own_closing_call_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("holds a block comment", () => {\n'
        "    /* checks (value */\n"
        "    expect(1).toBe(1);\n"
        "  });\n"
        "  const between = 1;\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["holds a block comment"]

    assert body.endswith("  })") and "between" not in body and "second" not in body


def test_cases_cuts_a_vitest_case_holding_a_regex_literal_with_a_quote_at_its_own_closing_call_2970(tests_frozen):
    text = (
        "it('a', () => { expect(esc(\"it's\").replace(/'/g, '')).toBe('its'); });\n"
        "it('b', () => { expect(1).toBe(1); });\n"
    )

    cases = dict(tests_frozen.cut_cases(text))

    assert cases["a"].endswith("toBe('its'); })") and "it('b'" not in cases["a"] and "b" in cases


def test_cases_cuts_a_vitest_case_holding_an_arrow_returned_regex_literal_with_a_quote_like_the_plain_count_2970(tests_frozen):
    text = (
        "it('a', () => { expect([1].some(x => /'/.test(x))).toBe(true); });\n"
        "it('b', () => { expect(1).toBe(1); });\n"
    )

    cases = dict(tests_frozen.cut_cases(text))

    assert cases["a"].endswith("toBe(true); })") and "it('b'" not in cases["a"] and "b" in cases


def test_cases_cuts_a_vitest_case_with_a_returned_regex_literal_with_a_quote_like_the_plain_count_2970(tests_frozen):
    text = (
        "it('a', () => {\n  const has = (s) => {\n    return /'/.test(s);\n  };\n  expect(has(\"'\")).toBe(true);\n});\n"
        "it('b', () => { expect(1).toBe(1); });\n"
    )

    cases = dict(tests_frozen.cut_cases(text))

    assert cases["a"].endswith("toBe(true);\n})") and "it('b'" not in cases["a"] and "b" in cases


def test_cases_falls_back_to_the_plain_paren_count_when_the_literal_aware_scan_finds_no_close_2970(tests_frozen):
    text = "it('a', () => { const re = /'/; expect(re.test(\"'\")).toBe(true); });\n"

    body = dict(tests_frozen.cut_cases(text))["a"]

    assert body == text.rstrip()[:-1]


def test_cases_skips_a_paren_in_a_block_comment_inside_a_case_2970(tests_frozen):
    text = (
        "it('a', () => { /* ( */ expect(1).toBe(1); });\n"
        "it('b', () => { expect(1).toBe(1); });\n"
    )

    cases = dict(tests_frozen.cut_cases(text))

    assert cases["a"].endswith("toBe(1); })") and "it('b'" not in cases["a"]


def test_cases_ends_a_string_only_at_its_own_quote_kind_2970(tests_frozen):
    text = (
        "it('a', () => { expect(\"it's (\").toBe(1); });\n"
        "it('b', () => { expect(1).toBe(1); });\n"
    )

    cases = dict(tests_frozen.cut_cases(text))

    assert cases["a"].endswith("toBe(1); })") and "it('b'" not in cases["a"]


def test_cases_closes_a_call_on_the_paren_right_after_a_block_comment_2970(tests_frozen):
    text = "describe('d', () => {\n  it('a', () => expect(1).toBe(1) /* c */)\n});\n"

    cases = dict(tests_frozen.cut_cases(text))

    assert cases["a"].endswith("/* c */)")


def test_cases_gives_a_balanced_vitest_case_with_no_paren_in_a_literal_or_comment_the_same_body_as_before_2970(tests_frozen):
    text = (
        'describe("names", () => {\n'
        '  it("balanced", () => {\n'
        "    expect(add(1, 2)).toBe(3);\n"
        "  });\n"
        '  it("second", () => {\n'
        "    expect(2).toBe(2);\n"
        "  });\n"
        "});\n"
    )

    body = dict(tests_frozen.cut_cases(text))["balanced"]

    assert body.endswith("expect(add(1, 2)).toBe(3);\n  })") and "second" not in body

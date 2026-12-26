"""In-process cases for veri/case_reader.py."""
import importlib

import pytest


def test_strip_param_suffix_strips_a_trailing_bracket_and_leaves_a_plain_name_unchanged():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.strip_param_suffix("test_x[a-b]") == "test_x"
    assert case_reader.strip_param_suffix("test_x") == "test_x"


def test_file_defines_with_classes_answers_for_the_class_chain_and_only_its_own_methods(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    source = tmp_path / "test_x.py"
    source.write_text("class TestK:\n    def test_b(self):\n        pass\n\n    class TestInner:\n"
                      "        def test_c(self):\n            pass\n\n\ndef test_a():\n    pass\n")
    broken = tmp_path / "test_broken.py"
    broken.write_text("class TestK:\n    def test_b(self:\n")

    answers = {args: case_reader.file_defines(str(source), args[1], args[0]) for args in (
        (("TestK",), "test_b"), (("TestK",), "test_a"), (("TestNope",), "test_a"),
        (("TestK", "TestInner"), "test_c"), (("TestInner",), "test_c"))}
    assert answers == {
        (("TestK",), "test_b"): True, (("TestK",), "test_a"): False, (("TestNope",), "test_a"): False,
        (("TestK", "TestInner"), "test_c"): True, (("TestInner",), "test_c"): False}
    assert case_reader.file_defines(str(broken), "test_b", ("TestK",)) is False


def test_cut_cases_4050_reads_no_name_line_as_a_case():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.cut_cases('name="a bash case"\n') == []


def test_cut_cases_cuts_a_case_holding_a_regex_literal_with_a_paren_at_its_own_closing_call_4294():
    case_reader = importlib.import_module("veri.case_reader")
    text = ("it('b', () => {\n  const r = /\\(/;\n  expect(r.test('(')).toBe(true);\n});\n"
            "it('c', () => {\n  expect(1).toBe(1);\n});\n")

    cases = case_reader.cut_cases(text)

    assert cases == [("b", "it('b', () => {\n  const r = /\\(/;\n  expect(r.test('(')).toBe(true);\n})"),
                     ("c", "it('c', () => {\n  expect(1).toBe(1);\n})")]


@pytest.mark.parametrize("division", ["a / b", "f(x) / 2", "arr[0] / 2", "a$ / 2"])
def test_cut_cases_still_cuts_a_case_holding_a_division_and_a_line_comment_as_before_4294(division):
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('d', () => {\n  const q = %s;\n  // ) closes nothing\n  expect(q).toBe(q);\n})" % division
    second = "it('e', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("d", first), ("e", second)]


def test_cut_cases_returns_every_case_when_one_returns_a_quote_bearing_regex_before_a_string_holding_a_brace_4294():
    case_reader = importlib.import_module("veri.case_reader")
    first = ("it('f', () => {\n  const pick = () => { return /'/; };\n  expect(pick().test('a}')).toBe(false);\n"
             "  expect('}}').toBe('}}');\n})")
    divides = "it('d', () => {\n  const q = unreturn / 2;\n  // ) closes nothing\n  expect(q).toBe(q);\n})"
    second = "it('g', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + divides + ";\n" + second + ";\n")

    assert cases == [("f", first), ("d", divides), ("g", second)]


def test_cut_cases_reads_an_escaped_slash_inside_a_regex_literal_as_part_of_it_4294():
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('h', () => {\n  const r = /\\/(/;\n  expect(r.test('/(')).toBe(true);\n})"
    second = "it('i', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("h", first), ("i", second)]


def test_cut_cases_reads_a_slash_inside_a_regex_character_class_as_part_of_it_4294():
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('j', () => {\n  const r = /[/(]/;\n  expect(r.test('(')).toBe(true);\n})"
    second = "it('k', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("j", first), ("k", second)]


def test_cut_cases_reads_a_slash_with_no_closing_slash_on_its_line_as_a_division_4294():
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('l', () => {\n  let n = 1;\n  const q = n++ / 2;\n  // ) closes nothing\n  expect(q).toBe(0.5);\n})"
    second = "it('m', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("l", first), ("m", second)]


@pytest.mark.parametrize("division", [
    "f(a / 2) / 2", "f(4 / 2) / 2", "f(a_ / 2) / 2", "f(a$ / 2) / 2", "f((a) / 2) / 2", "f(a[0] / 2) / 2",
    "f(unreturn / 2) / 2", "(n++ / 2)"])
def test_cut_cases_reads_each_slash_of_a_line_holding_two_after_an_operand_as_a_division_4294(division):
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('n', () => {\n  const q = %s;\n  // ) closes nothing\n  expect(q).toBe(q);\n})" % division
    second = "it('o', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("n", first), ("o", second)]


@pytest.mark.parametrize("keyword", [
    "return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do", "else", "yield",
    "await"])
def test_cut_cases_reads_a_slash_after_a_keyword_no_expression_ends_in_as_a_regex_holding_a_quote_and_a_paren_5426(
        keyword):
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('w', () => {\n  const f = () => { %s /')/; };\n  expect(f).toBeDefined();\n})" % keyword
    second = "it('x', () => {\n  expect(')').toBe(')');\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("w", first), ("x", second)]


@pytest.mark.parametrize("operand", ["x.return", "x.throw", "return_", "$throw", "typeof1", "of$", "_in", "awaited"])
def test_cut_cases_reads_a_slash_after_a_name_spelling_or_holding_a_keyword_as_a_division_5426(operand):
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('y', () => {\n  const q = f(%s / 2) / 2;\n  // ) closes nothing\n  expect(q).toBe(q);\n})" % operand
    second = "it('z', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("y", first), ("z", second)]


@pytest.mark.parametrize("operand", ["a!", "a_!", "a$!", "f(x)!", "arr[0]!", "a!!"])
def test_cut_cases_reads_a_slash_after_a_non_null_assertion_inside_a_describe_as_a_division(operand):
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('r', () => {\n  const q = f((%s / 24) * 100) / 100;\n  expect(q).toBe(q);\n})" % operand
    second = "it('s', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases("describe('v', () => {\n" + first + ";\n" + second + ";\n});\n")

    assert cases == [("r", first), ("s", second)]


@pytest.mark.parametrize("negation", ["f(!/')/.test(x))", "(a && !/')/.test(x))", "(() => { return !/')/.test(x); })",
                                      "(() => { return!/')/.test(x); })", "(() => { if (a) !/')/.test(x); })"])
def test_cut_cases_reads_a_slash_after_a_negation_as_a_regex_holding_a_quote_and_a_paren(negation):
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('t', () => {\n  const q = %s;\n  expect(q).toBeDefined();\n})" % negation
    second = "it('u', () => {\n  expect(')').toBe(')');\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("t", first), ("u", second)]


def test_cut_cases_ends_a_regex_character_class_at_its_closing_bracket_4294():
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('r', () => {\n  const r = /[(/]/;\n  expect(r.test('(')).toBe(true);\n})"
    second = "it('s', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("r", first), ("s", second)]


def test_cut_cases_reads_the_paren_right_after_a_regex_literal_as_code_4294():
    case_reader = importlib.import_module("veri.case_reader")
    first = "it('t', () => {\n  expect('(').toMatch(/\\(/);\n})"
    second = "it('u', () => {\n  expect(1).toBe(1);\n})"

    cases = case_reader.cut_cases(first + ";\n" + second + ";\n")

    assert cases == [("t", first), ("u", second)]


def test_cut_cases_resumes_the_scan_after_a_regex_literals_closing_slash_4294():
    case_reader = importlib.import_module("veri.case_reader")
    case = "it('v', () => {\n  const r = /\\(/.test(x) + '/';\n  expect('(').toBe(true);\n})"

    cases = case_reader.cut_cases(case + ";\n")

    assert cases == [("v", case)]


def test_file_defines_4305_accepts_a_definition_and_a_whole_title_and_rejects_a_cut_name_and_an_undefined_name(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "test_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    (tmp_path / "foo_test.go").write_text("func TestFoo(t *testing.T) {}\n")
    (tmp_path / "foo.test.ts").write_text("it('rejects an empty name with a clear message', () => {});\n")

    answers = {(file, case): case_reader.file_defines(str(tmp_path / file), case) for file, case in (
        ("test_ledger.py", "test_main_returns_zero"), ("foo_test.go", "TestFoo"),
        ("foo.test.ts", "rejects an empty name with a clear message"), ("foo.test.ts", "rejects an empty n…"),
        ("foo.test.ts", "accepts a name"), ("test_ledger.py", "test_main_returns_one"))}

    assert answers == {("test_ledger.py", "test_main_returns_zero"): True, ("foo_test.go", "TestFoo"): True,
                       ("foo.test.ts", "rejects an empty name with a clear message"): True,
                       ("foo.test.ts", "rejects an empty n…"): False, ("foo.test.ts", "accepts a name"): False,
                       ("test_ledger.py", "test_main_returns_one"): False}


@pytest.mark.parametrize("any_title", [False, True])
def test_file_defines_4305_ignores_js_looking_text_in_a_python_or_go_test_file(tmp_path, any_title):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "test_ledger.py").write_text("x = \"it('foo', () => {})\"\n")
    (tmp_path / "foo_test.go").write_text("var x = `it('foo', () => {})`\n")

    answers = [case_reader.file_defines(str(tmp_path / file), "foo", any_title=any_title)
               for file in ("test_ledger.py", "foo_test.go")]

    assert answers == [False, False]


def test_is_test_path_reads_the_pytest_leg_as_production_only_where_the_veri_test_tree_exists_4262(tmp_path, monkeypatch):
    case_reader = importlib.import_module("veri.case_reader")
    leg = "skills/tdd/scripts/tests/leg/pytest_leg.py"
    monkeypatch.chdir(tmp_path)

    outside = (case_reader.is_test_path("tests/leg/helper.py"), case_reader.is_test_path(leg))
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    inside = (case_reader.is_test_path("tests/leg/helper.py"), case_reader.is_test_path(leg))

    assert outside == (True, True)
    assert inside == (True, False)


def test_is_test_path_reads_a_test_named_veri_module_as_production_in_the_veri_tree_4846(tmp_path, monkeypatch):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    modules = ("skills/tdd/scripts/veri/test_budget.py", "skills/tdd/scripts/veri/budget_test.py")

    answers = {path: case_reader.is_test_path(path) for name in modules for path in (name, name.encode())}

    assert answers == {path: False for path in answers}


def test_is_test_path_still_reads_a_test_named_veri_module_as_a_test_in_a_foreign_tree_4846(tmp_path, monkeypatch):
    case_reader = importlib.import_module("veri.case_reader")
    monkeypatch.chdir(tmp_path)

    assert case_reader.is_test_path("skills/tdd/scripts/veri/test_budget.py") is True


def test_is_test_path_still_reads_a_veri_unit_test_file_as_a_test_in_the_veri_tree_4846(tmp_path, monkeypatch):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)

    assert case_reader.is_test_path("skills/tdd/scripts/tests/py/unit/test_x.py") is True


def test_is_test_path_reads_a_path_under_each_test_folder_name_as_a_test_file_6442():
    case_reader = importlib.import_module("veri.case_reader")
    names = ("site/test/load-format.mjs", "scripts/backend_tests/harness.py", "e2e/core/group-quote.ts",
             "web/__tests__/render.js", "tests/helper.py")

    answers = {path: case_reader.is_test_path(path) for name in names for path in (name, name.encode())}

    assert answers == {path: True for path in answers}


def test_is_test_path_reads_a_path_under_no_test_folder_name_as_no_test_file_6442():
    case_reader = importlib.import_module("veri.case_reader")
    names = ("src/testing/client.py", "contest/score.py", "latest/index.ts")

    answers = {path: case_reader.is_test_path(path) for name in names for path in (name, name.encode())}

    assert answers == {path: False for path in answers}


def test_file_defines_5224_finds_a_js_title_between_a_string_holding_a_comment_opener_and_one_holding_a_closer(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "foo.spec.ts").write_text(
        "page.route('https://x/**', handler);\n"
        "test('title between strings', () => {});\n"
        "page.route('**/y', handler);\n")

    assert case_reader.file_defines(str(tmp_path / "foo.spec.ts"), "title between strings") is True


def test_file_defines_5224_finds_a_js_title_between_double_quoted_or_template_strings_holding_a_comment_opener_and_closer(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "dq.spec.ts").write_text(
        'page.route("https://x/**", handler);\n'
        "test('title between double quotes', () => {});\n"
        'page.route("**/y", handler);\n')
    (tmp_path / "bt.spec.ts").write_text(
        "page.route(`https://x/**`, handler);\n"
        "test('title between backticks', () => {});\n"
        "page.route(`**/y`, handler);\n")

    assert [
        case_reader.file_defines(str(tmp_path / "dq.spec.ts"), "title between double quotes"),
        case_reader.file_defines(str(tmp_path / "bt.spec.ts"), "title between backticks"),
    ] == [True, True]


def test_file_defines_5224_still_misses_a_js_title_inside_a_real_block_comment(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "bc.spec.ts").write_text(
        "page.route('https://x/**', handler);\n"
        "/*\n"
        "test('commented out title', () => {});\n"
        "*/\n"
        "page.route('**/y', handler);\n")

    assert case_reader.file_defines(str(tmp_path / "bc.spec.ts"), "commented out title") is False


def test_file_defines_5224_still_misses_a_commented_out_js_title_after_a_lone_apostrophe_in_a_line_comment(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "lc.spec.ts").write_text(
        "// it's a note\n"
        "/*\n"
        "test('T', () => {});\n"
        "*/\n"
        "const s = 'x';\n")

    assert case_reader.file_defines(str(tmp_path / "lc.spec.ts"), "T") is False


def test_file_defines_5224_still_misses_a_commented_out_js_title_after_a_lone_apostrophe_in_a_regex_literal(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "rx.spec.ts").write_text(
        "const quote = /'/;\n"
        "/*\n"
        "test('T', () => {});\n"
        "*/\n"
        "const s = 'x';\n")

    assert case_reader.file_defines(str(tmp_path / "rx.spec.ts"), "T") is False


def test_file_defines_5224_finds_a_js_title_between_two_block_comments(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "two.spec.ts").write_text(
        "/* first */\n"
        "test('between comments', () => {});\n"
        "/* second */\n")

    assert case_reader.file_defines(str(tmp_path / "two.spec.ts"), "between comments") is True


def test_file_defines_5224_finds_a_js_title_after_a_comment_opener_inside_a_line_comment(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "lcopen.spec.ts").write_text(
        "// see /* here\n"
        "test('after line comment', () => {});\n"
        "/* later */\n")

    assert case_reader.file_defines(str(tmp_path / "lcopen.spec.ts"), "after line comment") is True


def test_file_defines_5224_finds_a_js_title_after_a_string_of_each_quote_kind_escaping_its_own_quote_around_a_comment_opener(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    tail = "test('E', () => {});\n"
    sources = {
        "dq": 'const a = "\\"/*\\"";\n' + tail + 'const b = "*/";\n',
        "sq": "const a = '\\'/*\\'';\n" + tail + "const b = '*/';\n",
        "bt": "const a = `\\`/*\\``;\n" + tail + "const b = `*/`;\n",
    }
    for kind, source in sources.items():
        (tmp_path / (kind + ".spec.ts")).write_text(source)

    assert {kind: case_reader.file_defines(str(tmp_path / (kind + ".spec.ts")), "E") for kind in sources} == {
        "dq": True, "sq": True, "bt": True}


def test_file_defines_5224_still_misses_a_commented_out_js_title_after_a_lone_double_quote_in_a_regex_literal(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "rxdq.spec.ts").write_text(
        'const quote = /"/;\n'
        "/*\n"
        "test('T', () => {});\n"
        "*/\n"
        'const s = "x";\n')

    assert case_reader.file_defines(str(tmp_path / "rxdq.spec.ts"), "T") is False


def test_live_titles_5381_resolves_a_case_named_unescaped_against_a_single_quoted_title_holding_an_escaped_quote():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles(
        "records one demerit against that transfer's previous owner",
        "it('records one demerit against that transfer\\'s previous owner', () => {});") == [
            "records one demerit against that transfer\\'s previous owner"]


def test_live_titles_5381_resolves_a_case_named_unescaped_against_a_double_quoted_title_holding_an_escaped_quote():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles('says "hi" twice', 'it("says \\"hi\\" twice", () => {});') == [
        "says \\\"hi\\\" twice"]


def test_live_titles_5381_resolves_a_case_named_unescaped_against_a_backtick_quoted_title_holding_an_escaped_backtick():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles("uses `x` here", "it(`uses \\`x\\` here`, () => {});") == [
        "uses \\`x\\` here"]


def test_live_titles_5425_resolves_a_case_named_as_the_source_spells_an_escaped_apostrophe():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles("list\\'s x", "it('list\\'s x', () => {});") == [
        "list\\'s x"]


def test_live_titles_5425_resolves_a_case_named_as_the_source_spells_an_escaped_backslash():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles("a\\\\b", "it('a\\\\b', () => {});") == ["a\\\\b"]


@pytest.mark.parametrize("case, title", [("\\d matches", "d matches"), ("a\\b", "ab"), ("it\\s x", "its x")])
def test_live_titles_5425_does_not_resolve_a_case_with_a_backslash_before_a_plain_letter_to_the_title_without_it(case, title):
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles(case, "it('%s', () => {});" % title) == []


def test_live_titles_5425_returns_only_the_title_that_keeps_its_backslash_when_a_title_without_it_comes_first():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles(
        "\\d matches", "it('d matches', () => {});\nit('\\\\d matches', () => {});") == ["\\\\d matches"]


@pytest.mark.parametrize("source, case", [
    ("it('splits on \\n lines', () => {});", "splits on \\n lines"),
    ("it('matches \\d digits', () => {});", "matches \\d digits")])
def test_file_defines_5425_finds_a_js_case_named_as_the_source_spells_a_backslash_before_a_plain_letter(
        tmp_path, source, case):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "x.test.ts").write_text(source)

    assert case_reader.file_defines(str(tmp_path / "x.test.ts"), case) is True


def test_file_defines_5425_finds_a_js_case_named_by_its_title_whose_source_escapes_two_backslashes(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "x.test.ts").write_text("it('joins a\\\\\\\\b paths', () => {});")

    assert case_reader.file_defines(str(tmp_path / "x.test.ts"), "joins a\\\\b paths") is True


def test_file_defines_5425_finds_a_js_case_named_unescaped_against_a_template_title_escaping_a_backtick(tmp_path):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "x.test.ts").write_text("it(`uses \\`x\\` here`, () => {});")

    assert case_reader.file_defines(str(tmp_path / "x.test.ts"), "uses `x` here") is True


@pytest.mark.parametrize("source, case", [
    ("it(\"list's x\", () => {});", "list\\'s x"),
    ("it(\"a\\\\\\'s x\", () => {});", "a\\\\'s x")])
def test_file_defines_5425_refuses_a_js_case_named_by_neither_its_source_spelling_nor_that_spelling_unescaped(
        tmp_path, source, case):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "x.test.ts").write_text(source)

    assert case_reader.file_defines(str(tmp_path / "x.test.ts"), case) is False


def test_live_titles_5425_returns_no_title_whose_source_spelling_unescapes_to_another_name():
    case_reader = importlib.import_module("veri.case_reader")

    assert case_reader.live_titles(
        "matches \\d in the list\\'s x", "it('matches \\\\d in the list\\'s x', () => {});") == []


@pytest.mark.parametrize("source, case", [
    ("it('joins a\\\\b and the list\\'s x', () => {});", "joins a\\b and the list's x"),
    ("it('matches \\d in a\\\\b paths', () => {});", "matches \\d in a\\b paths")])
def test_file_defines_5425_finds_a_js_case_named_by_its_source_spelling_unescaped_where_it_mixes_escapes(
        tmp_path, source, case):
    case_reader = importlib.import_module("veri.case_reader")
    (tmp_path / "x.test.ts").write_text(source)

    assert case_reader.file_defines(str(tmp_path / "x.test.ts"), case) is True


@pytest.mark.parametrize("trap, later", [
    ('s := "a ` b"', "_ = `x`"),
    ("r := '`'", "_ = `x`"),
    ("// a ` here", "_ = `x`"),
    ("// it's here", "_ = 'y'"),
    ('s := "a /* b"', "/* c */"),
    ("s := `C:\\`", "_ = `x`"),
], ids=["backquote-in-string", "backquote-rune", "backquote-in-line-comment", "apostrophe-in-line-comment",
        "block-comment-opener-in-string", "raw-string-ending-in-backslash"])
def test_cut_cases_6402_returns_every_go_case_after_a_character_that_only_looks_like_a_delimiter(trap, later):
    case_reader = importlib.import_module("veri.case_reader")
    first = "func TestFirst(t *testing.T) {\n\t%s\n}" % trap
    second = "func TestSecond(t *testing.T) {\n\t%s\n}" % later

    cases = case_reader.cut_cases("package p\n\n%s\n\n%s\n" % (first, second))

    assert cases == [("TestFirst", first), ("TestSecond", second)]


def test_cut_cases_6402_reads_no_go_case_inside_a_backquoted_string_and_keeps_the_real_case_whole():
    case_reader = importlib.import_module("veri.case_reader")
    real = ("func TestReal(t *testing.T) {\n"
            "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
            "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
            "\t_, _ = a, b\n"
            "}")

    cases = case_reader.cut_cases('package p\n\nimport "testing"\n\n%s\n' % real)

    assert cases == [("TestReal", real)]


def test_cut_cases_6402_returns_the_test_cases_of_a_python_source_that_does_not_parse():
    case_reader = importlib.import_module("veri.case_reader")
    first = "def test_first():\n    assert 1 == 1"
    second = "def test_second():\n    assert 2 == 2"

    cases = case_reader.cut_cases("def helper(:\n    pass\n\n\n%s\n\n\n%s\n" % (first, second))

    assert cases == [("test_first", first), ("test_second", second)]


def test_cut_cases_6402_reads_no_go_case_inside_a_block_comment():
    case_reader = importlib.import_module("veri.case_reader")
    first = "func TestFirst(t *testing.T) {\n}"
    second = "func TestSecond(t *testing.T) {\n}"

    cases = case_reader.cut_cases(
        "package p\n\n%s\n\n/*\nfunc TestOld(t *testing.T) {\n}\n*/\n\n%s\n" % (first, second))

    assert cases == [("TestFirst", first), ("TestSecond", second)]


def test_cut_cases_6402_ends_a_go_case_at_its_own_brace_past_a_column_0_brace_in_a_backquoted_string():
    case_reader = importlib.import_module("veri.case_reader")
    real = ("func TestReal(t *testing.T) {\n"
            "\ta := `package q\n\nfunc f() {\n}\n`\n"
            "\tif a == \"\" {\n\t\tt.Fatal(\"empty\")\n\t}\n"
            "}")

    cases = case_reader.cut_cases('package p\n\nimport "testing"\n\n%s\n' % real)

    assert cases == [("TestReal", real)]


def test_cut_cases_6402_reads_no_python_case_inside_a_triple_quoted_string_and_keeps_the_real_case_whole():
    case_reader = importlib.import_module("veri.case_reader")
    real = ('def test_real():\n'
            '    source = """\n'
            'def test_fake():\n'
            '    pass\n'
            '"""\n'
            '    assert source')

    cases = case_reader.cut_cases(real + "\n")

    assert cases == [("test_real", real)]


def test_cut_cases_6402_reads_no_python_case_in_a_source_that_defines_no_function_and_still_cuts_a_js_one():
    case_reader = importlib.import_module("veri.case_reader")

    in_string = case_reader.cut_cases('S = """\ndef test_fake():\n    pass\n"""\n')
    js = case_reader.cut_cases("test('adds', check)\n")

    assert (in_string, js) == ([], [("adds", "test('adds', check)")])


def test_pytest_ids_returns_no_ids_for_a_source_that_does_not_parse():
    case_reader = importlib.import_module("veri.case_reader")

    ids = case_reader.pytest_ids("def test_real():\n    pass\n\n\ndef test_broken(:\n    pass\n")

    assert ids == []


def test_pytest_ids_leaves_out_a_function_whose_name_does_not_start_with_test():
    case_reader = importlib.import_module("veri.case_reader")

    ids = case_reader.pytest_ids("def helper():\n    pass\n\n\ndef test_real():\n    pass\n\n\n"
                                 "class TestComponent:\n    def build(self):\n        pass\n\n"
                                 "    def test_reads(self):\n        pass\n")

    assert ids == ["test_real", "TestComponent::test_reads"]

"""In-process cases for veri/wrong_test_route.py: a JS or TS case named by its title."""
import importlib
import shlex

import pytest
from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_1957_routes_a_wrong_test_naming_in_backticks_an_it_title_in_a_foo_test_ts_file_to_a_red_over_that_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "src"
    suite.mkdir()
    sibling = "rejects an empty name"
    (suite / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "src/foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % sibling)


@pytest.mark.parametrize("filename", [
    "foo.test.js", "foo.test.jsx", "foo.test.tsx", "foo.test.mjs", "foo.test.cjs",
    "foo.spec.js", "foo.spec.jsx", "foo.spec.ts", "foo.spec.tsx", "foo.spec.mjs", "foo.spec.cjs"])
def test_main_1957_routes_a_wrong_test_naming_an_it_title_to_a_red_when_the_file_is_a_test_or_spec_file_over_each_js_ts_extension(
        run_cli, tmp_path, filename):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "src"
    suite.mkdir()
    sibling = "rejects an empty name"
    (suite / filename).write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "src/%s::foo accepts a name" % filename], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % sibling)


def test_main_1957_routes_a_wrong_test_naming_an_it_title_to_a_red_when_the_file_is_a_js_or_ts_file_under_a_tests_directory_without_test_or_spec_in_its_name(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "src" / "__tests__"
    suite.mkdir(parents=True)
    sibling = "rejects an empty name"
    (suite / "foo.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "src/__tests__/foo.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % sibling)


def test_main_1957_prints_revise_when_the_named_it_title_is_found_only_in_dts_files_since_a_dts_file_is_never_a_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "src" / "__tests__"
    suite.mkdir(parents=True)
    sibling = "rejects an empty name"
    (tmp_path / "src" / "foo.test.d.ts").write_text("it('%s', () => {});\n" % sibling)
    (suite / "types.d.ts").write_text("it('%s', () => {});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "src/foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_1957_prints_revise_when_the_named_it_title_is_found_only_in_non_test_source_files_such_as_config_ts_and_src_testing_config_js(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    testing = tmp_path / "src" / "testing"
    testing.mkdir(parents=True)
    sibling = "rejects an empty name"
    (tmp_path / "config.ts").write_text("it('%s', () => {});\n" % sibling)
    (testing / "config.js").write_text("it('%s', () => {});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "src/foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_1957_routes_a_wrong_test_naming_the_title_of_a_double_quoted_test_call_in_a_js_ts_test_file_to_a_red_over_that_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        'describe("foo", () => {\n'
        '  test("accepts a name", () => {});\n'
        '  test("%s", () => {});\n'
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % sibling)


@pytest.mark.parametrize("call", ["it.only", "it.skip", "test.only", "test.skip"])
def test_main_1957_routes_a_wrong_test_naming_the_title_of_an_only_or_skip_form_of_it_or_test_to_a_red_over_that_title(
        run_cli, tmp_path, call):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  %s('%s', () => {});\n"
        "});\n" % (call, sibling))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % sibling)


@pytest.mark.parametrize("head", ["it.each([1, 2])", "test.each([[1, 2]])", "it.each`\n  a | b\n  ${1} | ${2}\n`"])
def test_main_1957_routes_a_wrong_test_naming_the_title_of_the_call_after_an_each_head_to_a_red_over_that_title(
        run_cli, tmp_path, head):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  %s('%s', () => {});\n"
        "});\n" % (head, sibling))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % sibling)


def test_main_1957_prints_revise_when_the_named_it_title_is_found_only_in_a_call_commented_out_with_slashes(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  // it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_1957_routes_a_wrong_test_naming_the_title_of_a_live_call_after_a_string_containing_slashes(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  const u = \"http://a\"; it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, "red %s\n" % sibling, "")


def test_main_1957_prints_revise_when_the_named_it_title_is_found_only_in_a_call_inside_a_block_comment(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  /*\n"
        "  it('%s', () => {});\n"
        "  */\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_1957_routes_a_wrong_test_naming_in_double_quotes_the_title_of_a_js_ts_case_to_a_red_over_that_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "%s" contradicts the criterion\n' % sibling + 'CONTRADICTS: "%s"\n' % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, "red %s\n" % sibling, "")


def test_main_1957_routes_a_wrong_test_naming_in_curly_quotes_the_title_of_a_js_ts_case_to_a_red_over_that_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: “%s” contradicts the criterion\n" % sibling + "CONTRADICTS: “%s”\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, "red %s\n" % sibling, "")


def test_main_1957_routes_a_wrong_test_name_ending_in_either_ellipsis_form_to_a_red_over_the_one_title_it_is_a_prefix_of(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name with a clear message"
    results = []
    for directory, ellipsis in (("unicode", "…"), ("dots", "...")):
        repo = tmp_path / directory
        repo.mkdir()
        (repo / "foo.test.ts").write_text(
            "describe('foo', () => {\n"
            "  it('accepts a name', () => {});\n"
            "  it('%s', () => {});\n"
            "});\n" % sibling)
        report = repo / "green-report.txt"
        report.write_text(
            "SUITE: make test\n"
            "WRONG_TEST: `rejects an empty name%s` contradicts the criterion\n" % ellipsis + "CONTRADICTS: `rejects an empty name%s`\n" % ellipsis)
        code, stdout, stderr = run_cli(
            wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=repo)
        results.append((code, bare_route(stdout), stderr))

    assert results == [(0, "red %s\n" % sibling, "")] * 2


def test_main_1957_prints_revise_when_the_wrong_test_name_is_the_title_tail_of_the_step_own_describe_title_test_id(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `accepts a name` contradicts the criterion\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_1957_routes_a_wrong_test_name_that_is_the_exact_title_of_a_sibling_js_ts_case_to_that_sibling_even_when_it_is_also_one_word_of_the_own_id(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `name` contradicts the criterion\n" + "CONTRADICTS: `name`\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, "red name\n", "")


def test_main_5425_prints_red_for_the_title_that_keeps_its_backslash_when_a_title_without_it_comes_first(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "a.test.js").write_text(
        "it('d matches', () => {});\nit('\\\\d matches', () => {});\nit('own new case', () => {});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "backslash title superseded")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: \\d matches\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "a.test.js::own new case"], cwd=tmp_path)

    case = "a.test.js::\\\\d matches"
    assert (code, stdout) in [(0, "red %s\n" % case), (0, "red %s\n" % shlex.quote(case))]


def test_main_5471_prints_supersede_for_two_describe_then_separator_then_title_lines_whose_describe_has_several_words(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "store.test.ts").write_text(
        "describe('store reader', () => {\n"
        "  it('reads every item', () => {});\n"
        "  it('reads one item', () => {});\n"
        "  it('own new case', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "store reads by query, several-word describes superseded")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "SUPERSEDED: store reader › reads every item\n"
        "SUPERSEDED: store reader › reads one item\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "store.test.ts::own new case"], cwd=tmp_path)

    assert (code, shlex.split(stdout)) == (
        0, ["supersede", "store.test.ts::reads every item", "store.test.ts::reads one item"])


def test_main_5471_prints_red_for_a_nested_describe_separator_then_double_quoted_title_line(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "store.test.ts").write_text(
        "describe('store reader', () => {\n"
        "  describe('with a filter', () => {\n"
        "    it('reads every item', () => {});\n"
        "  });\n"
        "  it('own new case', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "store reads by query, a nested-describe superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nSUPERSEDED: store reader › with a filter › "reads every item"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "store.test.ts::own new case"], cwd=tmp_path)

    assert (code, stdout) == (0, "red 'store.test.ts::reads every item'\n")


def test_main_5631_prints_red_for_a_nested_describe_greater_than_separated_title_line(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "store.test.ts").write_text(
        "describe('store reader', () => {\n"
        "  describe('with a filter', () => {\n"
        "    it('reads every item', () => {});\n"
        "  });\n"
        "  it('own new case', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "store reads by query, a greater-than path superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: store reader > with a filter > reads every item\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "store.test.ts::own new case"], cwd=tmp_path)

    case = "store.test.ts::reads every item"
    assert (code, stdout) in [(0, "red %s\n" % case), (0, "red %s\n" % shlex.quote(case))]


def test_main_5631_still_exits_2_for_a_describe_greater_than_title_line_whose_title_is_defined_in_two_files(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    for name in ("store.test.ts", "cart.test.ts"):
        (tmp_path / name).write_text(
            "describe('store reader', () => {\n"
            "  it('reads every item', () => {});\n"
            "  it('own new case', () => {});\n"
            "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "store reads by query, a title defined in two files")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: store reader > reads every item\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "store.test.ts::own new case"], cwd=tmp_path)

    assert (code, stdout) == (2, "")

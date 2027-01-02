"""In-process cases for veri/wrong_test_route.py: a title cut short with an ellipsis, and ids printed as one shell word."""
import importlib
import shlex

import pytest
from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_1957_prints_repair_listing_the_js_ts_case_a_quoted_superseded_line_names_by_its_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "  it('accepts a long name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    step = "foo accepts names, a quoted superseded title"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: accepts a long name\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "accepts a long name" contradicts the criterion\n'
        'SUPERSEDED: "rejects an empty name" asserts the old behaviour\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    kind, _, ids = stdout.partition(" ")
    assert (code, kind, shlex.split(ids)) == (
        0, "repair", ["accepts a long name", "rejects an empty name"])


def test_main_5630_prints_each_repair_id_with_spaces_in_its_title_as_one_shell_quoted_word(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "  it('accepts a long name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    step = "foo accepts names, a repair whose ids hold spaces"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: accepts a long name\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "accepts a long name" contradicts the criterion\n'
        'SUPERSEDED: "rejects an empty name" asserts the old behaviour\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    words = shlex.split(stdout)
    assert (code, words[:1], [w.rpartition("::")[2] for w in words[1:]]) == (
        0, ["repair"], ["accepts a long name", "rejects an empty name"])


def test_main_1957_prints_red_over_the_full_title_when_a_superseded_line_names_a_js_ts_case_by_a_cut_name_ending_in_an_ellipsis(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a cut superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nSUPERSEDED: "rejects an empty n…"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_1957_prints_revise_when_a_wrong_test_cut_name_ending_in_an_ellipsis_expands_to_the_step_own_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: "accepts a n…" contradicts the criterion\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_revise_when_a_wrong_test_bare_ellipsis_expands_to_the_step_own_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: "…" contradicts the criterion\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_revise_when_a_wrong_test_cut_name_is_a_prefix_of_more_than_one_js_ts_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "  it('rejects an empty list', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: "rejects an empty…" contradicts the criterion\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_routes_a_wrong_test_naming_the_title_of_a_live_it_call_on_a_line_below_a_slash_comment_to_a_red_over_that_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    sibling = "rejects an empty name"
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  // the next case is live\n"
        "  it('%s', () => {});\n"
        "});\n" % sibling)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` contradicts the criterion\n" % sibling + "CONTRADICTS: `%s`\n" % sibling)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, "red %s\n" % sibling, "")


def test_main_1957_prints_revise_when_the_named_title_is_found_only_in_an_emit_call_of_a_js_ts_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  emit('rejects an empty name');\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `rejects an empty name` contradicts the criterion\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_revise_when_the_named_title_is_found_only_in_a_markdown_file_under_a_tests_directory(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "__tests__").mkdir()
    (tmp_path / "__tests__" / "notes.md").write_text(
        "describe('foo', () => {\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `rejects an empty name` contradicts the criterion\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_revise_when_the_named_title_is_the_tail_of_an_own_id_written_describe_gt_title(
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
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo > accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


@pytest.mark.parametrize("indent", [" ", "  ", "   "])
def test_main_1957_prints_revise_when_a_missing_test_line_is_indented_by_one_to_three_spaces_since_it_is_prose(
        indent, run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "a space-indented missing test is not a route line")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\n%sMISSING_TEST: the router ignores quoted lines\n" % indent)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_red_over_the_whole_title_when_a_cut_name_expands_to_a_double_quoted_title_holding_a_single_quote(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it(\"doesn't crash on null\", () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `doesn…` contradicts the criterion\n" + "CONTRADICTS: `doesn…`\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, "red doesn't crash on null\n", "")


def test_main_1957_prints_red_over_the_whole_title_when_a_cut_name_expands_to_a_single_quoted_title_holding_double_quotes(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('says \"hi\" loudly', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `says…` contradicts the criterion\n" + "CONTRADICTS: `says…`\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout), stderr) == (0, 'red says "hi" loudly\n', "")


def test_main_1957_prints_revise_when_a_lone_superseded_cut_name_expands_to_the_step_own_case_and_the_wrong_test_line_names_no_case_that_routes(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a superseded cut own case")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "a case nobody defines" contradicts the criterion\n'
        'SUPERSEDED: "accepts a n…"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_revise_when_a_superseded_cut_name_on_the_repair_path_expands_to_the_step_own_case(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    step = "foo accepts names, a repair with a cut own superseded"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: accepts a name\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "accepts a name" contradicts the criterion\n'
        'SUPERSEDED: "accepts a n…"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1957_prints_repair_without_a_duplicate_when_a_superseded_cut_name_expands_to_the_recorded_repair_case(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    step = "foo accepts names, a repair with a cut recorded superseded"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: rejects an empty name\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "rejects an empty name" contradicts the criterion\n'
        'SUPERSEDED: "rejects an empty n…"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    kind, _, ids = stdout.partition(" ")
    assert (code, kind, shlex.split(ids)) == (0, "repair", ["rejects an empty name"])


def test_main_1957_prints_repair_without_the_other_recorded_case_when_a_two_case_record_and_a_superseded_cut_name_expands_to_the_second_recorded_case(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "  it('accepts a long name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    step = "foo accepts names, a repair with a two-case record and a cut recorded superseded"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text(
        "case: accepts a long name\ncase: rejects an empty name\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "accepts a long name" contradicts the criterion\n'
        'SUPERSEDED: "rejects an empty n…"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    kind, _, ids = stdout.partition(" ")
    assert (code, kind, shlex.split(ids)) == (0, "repair", ["accepts a long name"])


def test_main_1957_prints_revise_when_a_lone_superseded_cut_name_expands_to_a_recorded_case_and_the_wrong_test_names_no_case_that_routes(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    step = "foo accepts names, a lone cut recorded superseded"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: rejects an empty name\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "accepts a name" contradicts the criterion\n'
        'SUPERSEDED: "rejects an empty n…"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_5630_prints_each_superseded_title_with_spaces_as_one_shell_quoted_word(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "cart.test.js").write_text(
        "describe('cart', () => {\n"
        "  it('an empty cart answers zero', () => {});\n"
        "  it('a full cart answers the sum', () => {});\n"
        "  it('own new case', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "cart totals, two superseded titles with spaces")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'SUPERSEDED: "an empty cart answers zero"\n'
        'SUPERSEDED: "a full cart answers the sum"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "cart.test.js::own new case"], cwd=tmp_path)

    assert (code, shlex.split(stdout)) == (
        0, ["supersede", "cart.test.js::an empty cart answers zero", "cart.test.js::a full cart answers the sum"])


@pytest.mark.parametrize("title", ["keeps the contact's owner", "keeps the contact owner"])
def test_main_6119_prints_the_red_case_id_as_one_shell_quoted_word(run_cli, tmp_path, monkeypatch, title):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.test.ts").write_text("test('new rule', () => {});\n")
    (tmp_path / "src" / "b.test.ts").write_text('test("%s", () => {});\n' % title)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "s1")
    report = tmp_path / "green-report.txt"
    report.write_text('WRONG_TEST: "%s" contradicts the criterion\nCONTRADICTS: "%s"\n' % (title, title))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "src/a.test.ts::new rule"], cwd=tmp_path)

    kind, _, answer = stdout.partition(" ")
    assert (code, kind, shlex.split(answer)) == (0, "red", ["src/b.test.ts::%s" % title])

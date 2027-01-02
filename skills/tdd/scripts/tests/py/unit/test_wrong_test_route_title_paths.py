"""In-process cases for veri/wrong_test_route.py: a case named by a path and a title, an unresolved name, and a describe prefix."""
import importlib
import shlex

from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_2227_prints_red_over_the_title_when_a_superseded_line_names_a_js_ts_case_by_a_backticked_path_then_a_double_quoted_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a path-prefixed superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nSUPERSEDED: `foo.test.ts` "rejects an empty name"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_red_over_the_title_when_a_superseded_line_names_a_js_ts_case_by_a_backticked_path_then_a_curly_quoted_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a curly-quoted superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nSUPERSEDED: `foo.test.ts` “rejects an empty name”\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_red_over_the_title_when_a_superseded_line_names_a_js_ts_case_by_a_path_then_a_separator_then_an_unquoted_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a separator-form superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: foo.test.ts › rejects an empty name\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_red_over_the_title_when_a_superseded_line_names_a_js_ts_case_by_a_path_then_a_separator_then_a_double_quoted_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a quoted separator-form superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nSUPERSEDED: foo.test.ts › "rejects an empty name"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_revise_when_a_superseded_line_holds_only_a_backticked_test_file_path_and_names_no_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, a path-only superseded line")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: `foo.test.ts`\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_2227_prints_red_over_the_full_title_when_a_superseded_title_has_an_ellipsis_in_the_middle(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    full = "shows the earlier ocupación, deporte answer and sexo of the titular when a removed titular is added again"
    (tmp_path / "CotizadorPage.test.tsx").write_text(
        "describe('CotizadorPage', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % full)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "cotizador accepts names, a middle-ellipsis superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text(
        'SUITE: make test\nSUPERSEDED: `CotizadorPage.test.tsx` '
        '"shows the earlier ocupación, deporte answer and sexo … when a removed titular is added again"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "CotizadorPage.test.tsx::CotizadorPage accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red " + full + "\n")


def test_main_2227_prints_red_over_the_full_title_when_a_superseded_title_has_three_dots_in_the_middle(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    full = "shows the earlier ocupación, deporte answer and sexo of the titular when a removed titular is added again"
    (tmp_path / "CotizadorPage.test.tsx").write_text(
        "describe('CotizadorPage', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % full)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "cotizador accepts names, a three-dot superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text(
        'SUITE: make test\nSUPERSEDED: `CotizadorPage.test.tsx` '
        '"shows the earlier ocupación, deporte answer and sexo ... when a removed titular is added again"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "CotizadorPage.test.tsx::CotizadorPage accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red " + full + "\n")


def test_main_2227_prints_red_over_the_full_title_when_a_superseded_title_ends_in_an_ellipsis_prefix(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    full = "shows the earlier ocupación, deporte answer and sexo of the titular when a removed titular is added again"
    (tmp_path / "CotizadorPage.test.tsx").write_text(
        "describe('CotizadorPage', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('%s', () => {});\n"
        "});\n" % full)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "cotizador accepts names, a trailing-ellipsis superseded title")
    report = tmp_path / "green-report.txt"
    report.write_text(
        'SUITE: make test\nSUPERSEDED: `CotizadorPage.test.tsx` '
        '"shows the earlier ocupación, deporte answer and sexo …"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "CotizadorPage.test.tsx::CotizadorPage accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red " + full + "\n")


def test_main_2227_prints_red_over_the_title_when_a_wrong_test_line_names_a_js_ts_case_by_a_backticked_path_then_a_double_quoted_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: `foo.test.ts` "rejects an empty name"\n' + 'CONTRADICTS: `foo.test.ts` "rejects an empty name"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_red_over_the_title_when_a_wrong_test_line_names_a_js_ts_case_by_a_backticked_path_then_a_curly_quoted_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: `foo.test.ts` “rejects an empty name”\n' + 'CONTRADICTS: `foo.test.ts` “rejects an empty name”\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_red_over_the_title_when_a_wrong_test_line_names_a_js_ts_case_by_a_path_then_a_separator_then_an_unquoted_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: foo.test.ts › rejects an empty name\n' + 'CONTRADICTS: foo.test.ts › rejects an empty name\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2227_prints_red_over_the_title_when_a_wrong_test_line_names_a_js_ts_case_by_a_path_then_a_separator_then_a_double_quoted_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nWRONG_TEST: foo.test.ts › "rejects an empty name"\n' + 'CONTRADICTS: foo.test.ts › "rejects an empty name"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_2254_prints_red_over_the_full_name_when_a_lone_superseded_line_names_an_earlier_pytest_case_by_a_bare_name_cut_short_with_an_ellipsis(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    older = "test_take_without_pid_records_the_parent_process"
    (suite / "test_take.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % older)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s…\n" % older[:-8])

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_2254_prints_red_over_the_older_case_a_revise_green_report_names_only_on_a_superseded_line_as_a_node_id(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    older = "test_take_without_pid_records_the_parent_process"
    (suite / "test_take.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % older)
    report = tmp_path / "revise-green-report.txt"
    report.write_text(
        "OUTCOME: the revised green still fails the suite\n"
        "AGAINST_UNMODIFIED: N/A\n"
        "SUPERSEDED: tests/py/unit/test_take.py::%s asserts the old behaviour\n" % older)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def _main_2453(run_cli, tmp_path, monkeypatch, superseded, record=None):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "test_own.py").write_text("def test_own():\n    pass\n")
    (tmp_path / ".tdd").mkdir()
    step = "a step whose report carries one superseded line"
    monkeypatch.setenv("VERI_STEP", step)
    if record is not None:
        _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
        (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % record)
    report = tmp_path / "report.txt"
    report.write_text("SUPERSEDED:%s\n" % superseded)
    return run_cli(wrong_test_route, SPEC + [str(report), "test_own.py::test_own"], cwd=tmp_path)


def test_main_2453_writes_no_unresolved_line_for_a_superseded_case_the_step_itself_records(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _main_2453(
        run_cli, tmp_path, monkeypatch, ' "the_steps_own_case"', record="the_steps_own_case")

    assert (code, stdout, "no defined test case resolves" in stderr) == (3, "revise\n", False)


def test_main_2453_says_the_line_carried_no_case_name_when_the_superseded_body_yields_none(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _main_2453(run_cli, tmp_path, monkeypatch, "   ")

    assert (code, stdout, "no case name" in stderr, "no defined test case resolves" in stderr) == (
        3, "revise\n", True, False)


def test_main_2453_still_writes_the_unresolved_line_for_a_superseded_case_name_that_resolves_to_nothing(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _main_2453(run_cli, tmp_path, monkeypatch, ' "a_case_nobody_defines"')

    assert (code, "no defined test case resolves: SUPERSEDED: \"a_case_nobody_defines\"" in stderr) == (2, True)


def test_main_2596_prints_repair_for_a_wrong_test_naming_the_own_vitest_case_with_a_describe_prefix_when_the_record_names_it_by_title(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "src" / "services" / "mock"
    suite.mkdir(parents=True)
    title = "marks a within-limit applicant eligible"
    (suite / "underwriting.test.ts").write_text(
        'describe("mock underwriting", () => {\n  it("%s", () => {});\n});\n' % title)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh repairs a prefixed vitest case"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % title)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `mock underwriting > %s` uses ISO dates the code cannot parse\n" % title)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), title], cwd=tmp_path)

    kind, _, ids = stdout.partition(" ")
    assert (code, kind, shlex.split(ids)) == (0, "repair", [title])


def test_main_2596_prints_repair_with_the_bare_recorded_case_name_for_a_wrong_test_naming_the_own_vitest_case_under_nested_describes(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "src" / "services" / "mock"
    suite.mkdir(parents=True)
    title = "marks a within-limit applicant eligible"
    (suite / "underwriting.test.ts").write_text(
        'describe("mock", () => {\n  describe("underwriting", () => {\n'
        '    it("%s", () => {});\n  });\n});\n' % title)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh repairs a nested vitest case"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % title)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `mock > underwriting > %s` uses ISO dates the code cannot parse\n" % title)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), title], cwd=tmp_path)

    kind, _, ids = stdout.partition(" ")
    assert (code, kind, shlex.split(ids)) == (0, "repair", [title])


def test_main_2596_prints_repair_with_the_bare_recorded_case_name_for_a_wrong_test_naming_the_own_python_method_with_its_class_prefix_and_file_path(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests"
    suite.mkdir()
    case = "test_marks_a_within_limit_applicant_eligible"
    (suite / "test_thing.py").write_text(
        "class TestThing:\n    def %s(self):\n        assert True\n" % case)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh repairs a class-prefixed python method"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % case)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `tests/test_thing.py::TestThing::%s` uses ISO dates the code cannot parse\n" % case)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), case], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % case)


def test_main_2565_resolves_an_unquoted_superseded_line_naming_a_case_whose_own_title_begins_with_an_issue_reference_to_the_full_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    title = "#553 a peso of 70,5 is stored as 70.5"
    suite = tmp_path / "src" / "features"
    suite.mkdir(parents=True)
    (suite / "ValidationModal.app.test.tsx").write_text("it('%s', () => {});\n" % title)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\n" % title)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_other"], cwd=tmp_path)

    assert (code, bare_route(stdout), "no defined test case resolves:" in stderr) == (0, "red %s\n" % title, False)


def test_main_5381_resolves_a_superseded_line_naming_a_js_case_by_the_unescaped_spelling_of_its_escaped_quote_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    title = "after a further transfer, records one demerit against that transfer's previous owner only"
    suite = tmp_path / "t"
    suite.mkdir()
    (suite / "a.test.ts").write_text("it('%s', () => {});\n" % title.replace("'", "\\'"))
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\n" % title)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_other"], cwd=tmp_path)

    assert (code, bare_route(stdout), "no defined test case resolves:" in stderr) == (
        0, "red after a further transfer, records one demerit against that transfer\\'s previous owner only\n", False)

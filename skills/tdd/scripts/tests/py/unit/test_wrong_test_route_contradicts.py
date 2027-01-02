"""In-process cases for veri/wrong_test_route.py: CONTRADICTS lines, and a case defined in two files or in none."""
import importlib

from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_3007_criterion_2_a_contradicts_line_naming_an_existing_other_case_routes_red_when_the_wrong_test_prose_names_no_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the criterion asserts the opposite of an older case\n"
        "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_3007_criterion_1_a_wrong_test_naming_an_existing_other_case_with_no_contradicts_line_routes_repair_of_the_step_own_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_prints_the_open_step_with_its_checkbox_prefix"
    cited = "test_main_prints_the_text_and_one_newline"
    (suite / ("test_" + "next_unchecked" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (own, cited))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: next-unchecked prints no prefix; see %s\n" % cited)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_3007_criterion_3_a_case_on_both_lines_routes_red_by_the_contradicts_line_only_and_the_cited_case_is_not_listed(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_prints_the_open_step_with_its_checkbox_prefix"
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    cited = "test_main_prints_the_text_and_one_newline"
    (suite / ("test_" + "next_unchecked" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n\ndef %s():\n    pass\n" % (own, contradicted, cited))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s shows the correct output, so %s contradicts the criterion\n" % (cited, contradicted)
        + "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)
    assert cited not in stdout


def test_main_3007_criterion_9_a_contradicts_line_naming_a_js_ts_case_by_a_backticked_path_then_a_quoted_title_routes_red_over_the_title(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the criterion asserts the opposite of an older case\n"
        'CONTRADICTS: `foo.test.ts` "rejects an empty name"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


def test_main_3007_criterion_4_a_contradicts_line_naming_a_case_defined_nowhere_is_not_a_red_route_and_falls_to_revise_with_the_usual_empty_stderr(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_prints_the_open_step_with_its_checkbox_prefix"
    (suite / ("test_" + "next_unchecked" + ".py")).write_text("def %s():\n    pass\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the criterion asserts the opposite of an older case\n"
        "CONTRADICTS: test_main_a_case_nobody_defines\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_3007_criterion_4_a_contradicts_line_naming_the_step_own_case_routes_repair_of_the_own_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_prints_the_open_step_with_its_checkbox_prefix"
    (suite / ("test_" + "next_unchecked" + ".py")).write_text("def %s():\n    pass\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the expected output carries a prefix the script never prints\n"
        "CONTRADICTS: %s\n" % own)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_3917_exits_2_naming_the_case_and_both_files_for_a_contradicted_case_defined_in_two_test_files_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    for name in ("test_aaa.py", "test_zzz.py"):
        (suite / name).write_text("def test_a():\n    pass\n")
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, contradicted name ambiguous"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: test_a\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    lines = stderr.splitlines()
    assert (code, stdout, len(lines)) == (2, "", 1), stderr
    assert all(s in lines[0] for s in ("test_a", "tests/py/test_aaa.py", "tests/py/test_zzz.py")), stderr
    assert "TypeError" not in stderr


def test_main_4929_exits_2_with_a_stderr_reason_naming_a_superseded_case_defined_in_two_test_files(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    first, ghost = "test_main_prints_usage_on_no_arguments", "test_main_prints_usage_on_a_bad_flag"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n\ndef %s():\n    pass\n" % (first, added, ghost))
    (suite / "test_other.py").write_text("def %s():\n    pass\n" % ghost)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\nSUPERSEDED: %s\n" % (first, ghost))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout, ghost in stderr) == (2, "", True)


def test_main_4929_exits_2_with_a_stderr_reason_naming_a_contradicted_case_defined_in_two_test_files(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_usage_output_on_a_missing_argument_is_unchanged"
    for name in ("test_aaa.py", "test_zzz.py"):
        (suite / name).write_text("def %s():\n    pass\n" % contradicted)
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout, contradicted in stderr) == (2, "", True)


def test_main_4929_exits_2_with_a_stderr_reason_naming_a_contradicted_test_case_defined_in_no_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    ghost = "test_usage_output_on_a_missing_argument_is_unchanged"
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: %s\n" % ghost)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout, ghost in stderr) == (2, "", True)


def test_main_4929_exits_2_with_a_stderr_reason_naming_a_superseded_case_that_resolves_to_no_test_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added, ghost = "test_main_prints_the_usage_with_not_running", "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, superseded name unresolved"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\n" % ghost)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout, ghost in stderr) == (2, "", True)


def test_main_4929_routes_on_the_wrong_test_case_when_the_contradicts_line_quotes_only_prose(run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / "test_tick_ledger.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n\ndef test_each_listed_unit_is_ticked():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: test_each_listed_unit_is_ticked\n"
        "CONTRADICTS: the test's own docstring (\"with the uptime clock failing, exit 2\") and the ledger rule\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (0, "repair test_main_returns_zero\n")


def test_main_4929_exits_2_naming_a_test_spelled_contradicted_ghost_even_when_wrong_test_names_a_defined_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    ghost = "test_usage_output_on_a_missing_argument_is_unchanged"
    (suite / "test_tick_ledger.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n\ndef test_each_listed_unit_is_ticked():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\nWRONG_TEST: test_each_listed_unit_is_ticked\nCONTRADICTS: %s\n" % ghost)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout, ghost in stderr) == (2, "", True)


def test_main_4929_exits_2_naming_a_Test_class_spelled_contradicted_ghost_even_when_wrong_test_names_a_defined_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / "test_tick_ledger.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n\ndef test_each_listed_unit_is_ticked():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\nWRONG_TEST: test_each_listed_unit_is_ticked\nCONTRADICTS: TestFooBar\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout, stderr) == (2, "", "the contradicted case TestFooBar is defined in no test file\n")
